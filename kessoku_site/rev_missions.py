"""Revenants missions: a read-only view of the daily, weekly and monthly sets saved in the profile.

Templates and period rules mirror the game's MissionCatalog and MissionService
(AnimeSoldiers). The game draws a new set when the player next joins and pays
rewards on claim, so the website neither generates nor claims missions.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Any

import streamlit as st

from kessoku_site.console_shell import esc, section_head, sub_head, to_int

DAY = 86400

# template id -> (kind, target, gold, keys, text)
TEMPLATES: dict[str, tuple[str, int, int, int, str]] = {
    "d_win": ("WIN", 1, 1500, 2, "Win {n} match"),
    "d_play": ("PLAY", 3, 1200, 1, "Finish {n} matches"),
    "d_kills": ("KILLS", 12, 1500, 2, "Get {n} kills"),
    "d_pkills": ("PLAYER_KILLS", 2, 1800, 2, "Defeat {n} enemy players"),
    "d_assists": ("ASSISTS", 6, 1200, 1, "Get {n} assists"),
    "d_damage": ("DAMAGE", 6000, 1300, 1, "Deal {n} damage"),
    "d_weapon": ("WEAPON_KILLS", 6, 1600, 2, "Get {n} kills with the {p}"),
    "d_op": ("OPERATOR_PLAY", 2, 1400, 1, "Finish {n} matches as {p}"),
    "w_win": ("WIN", 7, 7000, 8, "Win {n} matches"),
    "w_play": ("PLAY", 15, 6000, 6, "Finish {n} matches"),
    "w_kills": ("KILLS", 70, 7000, 8, "Get {n} kills"),
    "w_pkills": ("PLAYER_KILLS", 12, 8000, 10, "Defeat {n} enemy players"),
    "w_damage": ("DAMAGE", 35000, 6000, 6, "Deal {n} damage"),
    "w_weapon": ("WEAPON_KILLS", 30, 7000, 8, "Get {n} kills with the {p}"),
    "w_op": ("OPERATOR_WIN", 4, 7500, 8, "Win {n} matches as {p}"),
    "m_win": ("WIN", 30, 25000, 25, "Win {n} matches"),
    "m_play": ("PLAY", 60, 20000, 20, "Finish {n} matches"),
    "m_kills": ("KILLS", 300, 22000, 22, "Get {n} kills"),
    "m_pkills": ("PLAYER_KILLS", 50, 25000, 25, "Defeat {n} enemy players"),
    "m_assists": ("ASSISTS", 120, 18000, 18, "Get {n} assists"),
    "m_weapon": ("WEAPON_KILLS", 120, 22000, 22, "Get {n} kills with the {p}"),
    "m_op": ("OPERATOR_WIN", 15, 22000, 22, "Win {n} matches as {p}"),
}

PERIODS = (("daily", "DAILY", "#F45338"), ("weekly", "WEEKLY", "#38BDF8"), ("monthly", "MONTHLY", "#FFB84D"))

_CSS = """<style>
.kc-bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,.08); overflow: hidden; margin-top: 8px; }
.kc-bar i { display: block; height: 100%; background: var(--c, var(--acc)); border-radius: 99px; }
</style>"""


def offset_minutes(profile: dict[str, Any]) -> int:
    """The player's calendar offset: the chosen time zone, else the one their device reported."""
    settings = profile.get("Settings") if isinstance(profile.get("Settings"), dict) else {}
    language = settings.get("language") if isinstance(settings.get("language"), dict) else {}
    zone = re.fullmatch(r"UTC([+-])(\d\d):(\d\d)", str(language.get("timeZone") or ""))
    if zone:
        minutes = (int(zone[2]) * 60 + int(zone[3])) * (-1 if zone[1] == "-" else 1)
    else:
        minutes = to_int(language.get("deviceUtcOffsetMinutes"))
    return max(-720, min(840, minutes))


def window(period: str, now: int, offset: int) -> tuple[int, int]:
    """(period index, UTC timestamp the period ends), as MissionService.Window computes them."""
    shifted = now + offset * 60
    day = shifted // DAY
    if period == "daily":
        return day, (day + 1) * DAY - offset * 60
    if period == "weekly":
        start = day - (day + 3) % 7  # weeks start on Monday; day 0 was a Thursday
        return start, (start + 7) * DAY - offset * 60
    date = datetime.fromtimestamp(shifted, tz=timezone.utc)
    year, month = (date.year + 1, 1) if date.month == 12 else (date.year, date.month + 1)
    following = int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp())
    return date.year * 12 + date.month - 1, following - offset * 60


def period_state(profile: dict[str, Any], period: str, now: int) -> tuple[list[dict[str, Any]], bool, int]:
    """(saved entries, whether that set has ended, seconds left in the current period)."""
    missions = profile.get("Missions") if isinstance(profile.get("Missions"), dict) else {}
    periods = missions.get("periods") if isinstance(missions.get("periods"), dict) else {}
    saved = periods.get(period) if isinstance(periods.get(period), dict) else {}
    entries = [e for e in (saved.get("entries") or []) if isinstance(e, dict) and e.get("template") in TEMPLATES]
    index, ends = window(period, now, offset_minutes(profile))
    ended = bool(entries) and to_int(saved.get("index"), -1) < index
    return entries, ended, max(0, ends - now)


def claimable(profile: dict[str, Any], now: int | None = None) -> int:
    now = int(time.time()) if now is None else now
    total = 0
    for period, _, _ in PERIODS:
        entries, ended, _ = period_state(profile, period, now)
        if not ended:
            total += sum(1 for e in entries if not e.get("claimed") and to_int(e.get("progress")) >= TEMPLATES[e["template"]][1])
    return total


def _left(seconds: int) -> str:
    days, hours, minutes = seconds // DAY, seconds % DAY // 3600, seconds % 3600 // 60
    return f"{days}d {hours}h" if days else f"{hours}h {minutes:02d}m"


def _param_name(kind: str, param: str, operators: list[dict[str, Any]]) -> str:
    # Operator ids arrive as "14" or "Operator_14"; weapon ids can be numbers too ("1911").
    match = re.fullmatch(r"(?:Operator_)?(\d+)", param) if kind.startswith("OPERATOR") else None
    if not match:
        return param or "?"
    return next((str(o["name"]) for o in operators if to_int(o.get("number")) == int(match[1])), param.replace("_", " "))


def _card(entry: dict[str, Any], color: str, ended: bool, operators: list[dict[str, Any]]) -> str:
    kind, target, gold, keys, text = TEMPLATES[entry["template"]]
    progress = max(0, min(target, to_int(entry.get("progress"))))
    pct = int(progress / target * 100)
    done = progress >= target
    if entry.get("claimed"):
        state, color = "✓ CLAIMED", "#34D399"
    elif done:
        state, color = ("NOT CLAIMED", "#8A94A1") if ended else ("★ CLAIM IN GAME", "#8CFFAA")
    else:
        state = f"{pct}%"
    title = text.format(n=f"{target:,}", p=_param_name(kind, str(entry.get("param") or ""), operators))
    return (
        f'<div class="kc-tile" style="--c:{color};opacity:{.55 if ended else 1}">'
        f'<div class="k">{state}</div><div class="v" style="font-size:17px;line-height:1.3">{esc(title)}</div>'
        f'<div class="s">{progress:,} / {target:,} · +{gold:,} gold · +{keys} {"key" if keys == 1 else "keys"}</div>'
        f'<div class="kc-bar" style="--c:{color}"><i style="width:{pct}%"></i></div></div>'
    )


def render_missions(profile: dict[str, Any], operators: list[dict[str, Any]]) -> None:
    ready = claimable(profile)
    section_head(
        "MISSIONS", "Missions",
        f"{ready} ready to claim in the game." if ready else "Daily, weekly and monthly goals. Rewards are claimed in the game.",
    )
    st.html(_CSS)
    now = int(time.time())
    for period, label, color in PERIODS:
        entries, ended, left = period_state(profile, period, now)
        if not entries:
            sub_head(label)
            st.caption("No missions saved yet. Join Revenants to receive your set.")
            continue
        if ended:
            sub_head(f"{label} · LAST SET, ENDED")
            st.caption("A new set is waiting. Join Revenants to receive it.")
        else:
            sub_head(f"{label} · RESETS IN {_left(left)}")
        st.html(
            '<div class="kc kc-grid" style="--min:220px">'
            + "".join(_card(e, color, ended, operators) for e in entries)
            + "</div>"
        )
