"""Kessoku Companion for Revenants: a console-style menu over the signed-in player's profile.

The left menu switches between Profile, Loadouts, Operators, Armory, Store, Accolades and
Settings. Loadouts reuse the site's 3-row, 5-slot builder, seeded from the player's saved
loadouts, offering only owned and enabled gear, and saving back to PlayerDataStore.
"""
from __future__ import annotations

import html
import time
from datetime import datetime, timezone
from typing import Any

import streamlit as st

from kessoku_site.asset_picker import operator_image_by_number, weapon_image
from kessoku_site.auth import logout_user
from kessoku_site.console_menu import console_menu
from kessoku_site.countries import countries, country_name, flag_url
from kessoku_site.loadout_slots import current_loadout, loadout_row
from kessoku_site.roblox_api import (
    REVENANTS_LEGAL_MOODS,
    REVENANTS_LEGAL_THEMES,
    authored_weapons,
    fetch_operator_catalog,
    fetch_weapon_catalog,
    get_cached_game_profile,
    load_live_catalogs,
    revenants_owns,
    revenants_weapon_legality,
    save_revenants_player_edits,
)

ACCENT = "#F45338"
ROW_COLORS = ("#F45338", "#38BDF8", "#FFB84D")
SLOT_COLORS = {"Main": "#F45338", "Secondary": "#38BDF8", "Special": "#FFB84D"}
SHOP_WINDOW = 6 * 60 * 60
# Builder slot id -> (profile loadout key, weapon slot or "Operator")
LOADOUT_SLOTS = (("op", "Operator", "Operator"), ("main", "Main", "Main"), ("sec", "Secondary", "Secondary"),
                 ("sp1", "Special1", "Special"), ("sp2", "Special2", "Special"))

_CSS = """
<style>
.kc { --acc: #F45338; color: #F5F3EE; }
.kc * { box-sizing: border-box; }
.kc-hero {
  position: relative; overflow: hidden; border-radius: 22px; padding: 22px 24px;
  display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 18px; align-items: center;
  background:
    radial-gradient(120% 140% at 0% 0%, rgba(244,83,56,.22), transparent 55%),
    repeating-linear-gradient(0deg, rgba(255,255,255,.02) 0 1px, transparent 1px 4px),
    linear-gradient(135deg, #141922, #0B0E13);
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06), 0 22px 50px rgba(0,0,0,.35);
}
.kc-hero:after { content: ""; position: absolute; right: -60px; top: -60px; width: 220px; height: 220px;
  border: 2px solid rgba(244,83,56,.18); transform: rotate(45deg); pointer-events: none; }
.kc-id { display: flex; gap: 18px; align-items: center; min-width: 0; }
.kc-ava { width: 92px; height: 92px; border-radius: 18px; object-fit: cover; flex: none;
  background: #1B212B; border: 2px solid var(--acc); box-shadow: 0 0 26px rgba(244,83,56,.35); }
.kc-kicker { font-size: 10.5px; font-weight: 900; letter-spacing: .24em; color: var(--acc); }
.kc-name { font-size: clamp(26px, 3.2vw, 40px); font-weight: 950; line-height: 1.02; letter-spacing: .01em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin: 3px 0 4px; }
.kc-name .tag { font-size: .62em; vertical-align: .18em; margin-right: .3em; }
.kc-meta { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; font-size: 12.5px; color: #AEB7C2; }
.kc-flag { display: inline-flex; align-items: center; gap: 8px; font-weight: 800; color: #F5F3EE; }
.kc-flag img { width: 28px; height: 21px; border-radius: 4px; object-fit: cover; box-shadow: 0 0 0 1px rgba(255,255,255,.18); }
.kc-pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 10.5px; font-weight: 900; letter-spacing: .1em;
  border: 1px solid currentColor; }
.kc-hud { display: grid; grid-template-columns: repeat(4, minmax(92px, auto)); gap: 8px; }
.kc-hud div { padding: 9px 12px; border-radius: 12px; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.08);
  clip-path: polygon(0 0, 100% 0, 100% calc(100% - 9px), calc(100% - 9px) 100%, 0 100%); }
.kc-hud b { display: block; font-size: 20px; font-weight: 950; letter-spacing: .02em; font-variant-numeric: tabular-nums; }
.kc-hud span { font-size: 9.5px; font-weight: 900; letter-spacing: .18em; color: #8A94A1; }
.kc-head { margin: 2px 0 14px; padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,.08); }
.kc-crumb { font-size: 10.5px; font-weight: 900; letter-spacing: .22em; color: #7D8794; }
.kc-crumb em { font-style: normal; color: var(--acc); }
.kc-title { font-size: 30px; font-weight: 950; letter-spacing: .04em; text-transform: uppercase; margin: 2px 0 2px; }
.kc-desc { font-size: 13.5px; color: #AEB7C2; }
.kc-grid { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(var(--min, 150px), 1fr)); }
.kc-tile { position: relative; padding: 14px; border-radius: 14px; background: linear-gradient(180deg, rgba(255,255,255,.045), rgba(255,255,255,.015));
  border: 1px solid rgba(255,255,255,.08); overflow: hidden; }
.kc-tile:before { content: ""; position: absolute; left: 0; top: 0; right: 0; height: 2px; background: var(--c, var(--acc)); opacity: .9; }
.kc-tile .k { font-size: 9.5px; font-weight: 900; letter-spacing: .18em; color: #8A94A1; }
.kc-tile .v { font-size: 26px; font-weight: 950; margin-top: 4px; font-variant-numeric: tabular-nums; }
.kc-tile .s { font-size: 11.5px; color: #AEB7C2; margin-top: 2px; }
.kc-sub { font-size: 11px; font-weight: 900; letter-spacing: .2em; color: #8A94A1; margin: 18px 0 8px; display: flex; gap: 10px; align-items: center; }
.kc-sub:after { content: ""; flex: 1; height: 1px; background: rgba(255,255,255,.08); }
.kc-card { position: relative; border-radius: 14px; overflow: hidden; background: #121720; border: 1px solid rgba(255,255,255,.08);
  transition: transform .15s ease, border-color .15s ease; }
.kc-card:hover { transform: translateY(-2px); border-color: var(--c, var(--acc)); }
.kc-card .art { aspect-ratio: var(--ratio, 3 / 4); display: grid; place-items: center; overflow: hidden;
  background: radial-gradient(80% 70% at 50% 70%, color-mix(in srgb, var(--c, #F45338) 32%, transparent), transparent 70%), #0E1219; }
.kc-card .art img { width: 100%; height: 100%; object-fit: contain; }
.kc-card .body { padding: 9px 11px 11px; }
.kc-card .nm { font-size: 14px; font-weight: 950; letter-spacing: .03em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-card .cl { font-size: 10px; font-weight: 800; letter-spacing: .12em; color: #8A94A1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-card .row { display: flex; justify-content: space-between; align-items: center; margin-top: 7px; font-size: 11px; font-weight: 800; color: #C6CFD9; }
.kc-pips { display: flex; gap: 2px; margin-top: 6px; }
.kc-pips i { flex: 1; height: 4px; border-radius: 2px; background: rgba(255,255,255,.1); }
.kc-pips i.on { background: var(--c, var(--acc)); }
.kc-card.locked { opacity: .5; }
.kc-card.locked .art img { filter: grayscale(1) brightness(.6); }
.kc-badge { position: absolute; top: 8px; left: 8px; padding: 2px 7px; border-radius: 6px; font-size: 9px; font-weight: 950; letter-spacing: .12em;
  background: rgba(8,10,14,.82); color: #F5F3EE; border: 1px solid rgba(255,255,255,.14); }
.kc-badge.eq { background: var(--c, var(--acc)); color: #0B0E12; border-color: transparent; }
.kc-list { display: flex; flex-direction: column; gap: 6px; }
.kc-li { display: grid; grid-template-columns: 110px 1fr auto; gap: 10px; align-items: center; padding: 9px 12px; border-radius: 10px;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.06); font-size: 13px; }
.kc-li b { font-weight: 900; }
.kc-li .r { color: var(--c, #AEB7C2); font-size: 10.5px; font-weight: 950; letter-spacing: .14em; }
.kc-locked-row { display: flex; align-items: center; gap: 12px; padding: 16px 18px; margin: 0 0 12px; border-radius: 16px;
  border: 1px dashed rgba(255,255,255,.16); color: #7D8794; font-size: 13px; font-weight: 800; letter-spacing: .06em; }
.kc-locked-row b { color: #AEB7C2; font-weight: 950; letter-spacing: .12em; }
.kc-flagcard { display: flex; gap: 16px; align-items: center; padding: 14px 16px; border-radius: 14px; background: rgba(255,255,255,.035);
  border: 1px solid rgba(255,255,255,.09); }
.kc-flagcard img { width: 84px; height: 63px; border-radius: 8px; object-fit: cover; box-shadow: 0 0 0 1px rgba(255,255,255,.2), 0 8px 18px rgba(0,0,0,.35); }
.kc-flagcard .n { font-size: 22px; font-weight: 950; }
.kc-flagcard .c { font-size: 11px; font-weight: 900; letter-spacing: .2em; color: #8A94A1; }
.kc-offer .price { font-size: 16px; font-weight: 950; color: #FFD76A; }
.kc-offer .was { font-size: 11px; color: #7D8794; text-decoration: line-through; margin-left: 6px; }
@media (max-width: 900px) {
  .kc-hero { grid-template-columns: 1fr; }
  .kc-hud { grid-template-columns: repeat(2, 1fr); }
  .kc-li { grid-template-columns: 1fr auto; } .kc-li .d { display: none; }
}
</style>
"""

_BTN_CSS = """
<style>
[class*="st-key-kc_save_"] button { background: linear-gradient(90deg, #F45338, #FF8A4C) !important; color: #0B0E12 !important;
  font-weight: 950 !important; letter-spacing: .08em; border: 0 !important; }
[class*="st-key-kc_save_"] button:disabled { opacity: .45; }
</style>
"""


def _e(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _section_head(crumb: str, title: str, desc: str) -> None:
    st.html(
        f'<div class="kc kc-head"><div class="kc-crumb">COMPANION <em>›</em> {_e(crumb)}</div>'
        f'<div class="kc-title">{_e(title)}</div><div class="kc-desc">{_e(desc)}</div></div>'
    )


def _sub(label: str) -> None:
    st.html(f'<div class="kc kc-sub">{_e(label)}</div>')


def _pips(level: int, color: str = "") -> str:
    style = f' style="--c:{color}"' if color else ""
    return f'<div class="kc-pips"{style}>' + "".join(f'<i class="{"on" if i < level else ""}"></i>' for i in range(10)) + "</div>"


def _flag_html(code: str, size_class: str = "kc-flag") -> str:
    url = flag_url(code)
    img = f'<img src="{url}" alt="" />' if url else ""
    return f'<span class="{size_class}">{img}{_e(country_name(code))}</span>'


# --------------------------------------------------------------------------- data

def _catalog() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rev = load_live_catalogs().get("revenants", {})
    ops = sorted(rev.get("operators", []), key=lambda o: _int(o.get("number")))
    return ops, authored_weapons(rev)


def _loadout_defaults(profile: dict[str, Any]) -> list[dict[str, str]]:
    out = []
    for lo in (profile.get("PlayerLoadouts") or [])[:3]:
        picks: dict[str, str] = {}
        if isinstance(lo, dict):
            for sid, pkey, _ in LOADOUT_SLOTS:
                ref = lo.get(pkey)
                if isinstance(ref, dict) and ref.get("category") not in (None, "Empty") and ref.get("id"):
                    picks[sid] = str(ref["id"])
        out.append(picks)
    while len(out) < 3:
        out.append({})
    return out


def _equipped(profile: dict[str, Any]) -> dict[str, int]:
    """{item id: loadout number} for the saved loadouts."""
    eq: dict[str, int] = {}
    for i, picks in enumerate(_loadout_defaults(profile)):
        for item in picks.values():
            eq.setdefault(item, i + 1)
    return eq


# --------------------------------------------------------------------------- page

def render_player_companion(user_info: dict[str, Any]) -> None:
    """Console-style Revenants companion for the signed-in (or demo) player."""
    user_id = str(user_info.get("user_id") or "2725352577").strip() or "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    profile, source = get_cached_game_profile("revenants", user_id)
    st.html(_CSS + _BTN_CSS)
    _render_hero(profile or {}, source, user_id, username, display_name, avatar_url, is_demo)

    spacer, b_ref, b_out = st.columns([4, 1.1, 1])
    with b_ref:
        if st.button("↻ Refresh", key="comp_refresh_btn", width="stretch"):
            get_cached_game_profile("revenants", user_id, force_refresh=True)
            st.rerun()
    with b_out:
        if st.button("Sign out", key="comp_logout_btn", width="stretch"):
            logout_user()

    if not profile:
        st.error(f"Couldn't read the Revenants profile for user {user_id}.")
        return

    ops, weapons = _catalog()
    owned_ops = sum(1 for o in ops if revenants_owns(profile, "Operator", str(o["number"])))
    owned_w = sum(1 for w in weapons if revenants_owns(profile, "Weapon", w["name"]))
    unlocked = min(3, _int(profile.get("LoadoutsUnlocked"), 3))
    window = int(time.time() // SHOP_WINDOW)
    left = (window + 1) * SHOP_WINDOW - int(time.time())

    items = [
        {"id": "profile", "label": "Profile", "sub": "Career & identity", "icon": "👤"},
        {"id": "loadouts", "label": "Loadouts", "sub": "Edit & save to the game", "icon": "🎯", "badge": f"{unlocked}/3"},
        {"id": "operators", "label": "Operators", "sub": "Ranks & health", "icon": "🧬", "badge": f"{owned_ops}/{len(ops)}"},
        {"id": "armory", "label": "Armory", "sub": "Weapons & levels", "icon": "🔫", "badge": f"{owned_w}/{len(weapons)}"},
        {"id": "store", "label": "Store", "sub": "Rotates every 6 hours", "icon": "🛒", "badge": f"{left // 3600}h {left % 3600 // 60:02d}m"},
        {"id": "accolades", "label": "Accolades", "sub": "Career medals", "icon": "🎖"},
        {"id": "settings", "label": "Settings", "sub": "Flag, name & audio", "icon": "⚙"},
    ]

    st.space("small")
    menu_col, body_col = st.columns([1, 3.3], gap="medium")
    with menu_col:
        section = console_menu(items, key="kc_menu", title="MAIN MENU", accent=ACCENT)
    with body_col:
        if section == "loadouts":
            _render_loadouts(profile, user_id, ops, weapons, source, is_demo, unlocked)
        elif section == "operators":
            _render_operators(profile, ops)
        elif section == "armory":
            _render_armory(profile, weapons)
        elif section == "store":
            _render_store(profile, window, left)
        elif section == "accolades":
            _render_accolades(profile)
        elif section == "settings":
            _render_settings(profile, user_id, display_name, is_demo)
        else:
            _render_profile(profile)


def _render_hero(profile, source, user_id, username, display_name, avatar_url, is_demo) -> None:
    ident = profile.get("PublicIdentity") if isinstance(profile.get("PublicIdentity"), dict) else {}
    clan = profile.get("clanInfo") if isinstance(profile.get("clanInfo"), dict) else {}
    tag = clan.get("Tag") or ident.get("clanTag") or ""
    tag_color = ident.get("clanColor") or "#F86174"
    name = profile.get("displayName") or display_name
    rank = profile.get("Rank") if isinstance(profile.get("Rank"), dict) else {}
    flag = str(profile.get("flag") or "UN").upper()
    live = source == "live"
    src_pill = (
        '<span class="kc-pill" style="color:#34D399">● LIVE</span>' if live
        else '<span class="kc-pill" style="color:#FFB84D">SNAPSHOT</span>'
    )
    mode_pill = (
        '<span class="kc-pill" style="color:#FFB84D">DEMO · READ-ONLY</span>' if is_demo
        else '<span class="kc-pill" style="color:#76F3FF">SIGNED IN</span>'
    )
    avatar = avatar_url or ""
    ava = f'<img class="kc-ava" src="{_e(avatar)}" alt="" />' if avatar else '<div class="kc-ava"></div>'
    tag_html = f'<span class="tag" style="color:{_e(tag_color)}">[{_e(tag)}]</span>' if tag else ""
    hud = [
        ("RANK", f"{_int(rank.get('Current')):,}"),
        ("GOLD", f"{_int(profile.get('currency')):,}"),
        ("PARTS", f"{_int(profile.get('JigsawPieces')):,}"),
        ("KEYS", f"{_int(profile.get('Keys')):,}"),
    ]
    st.html(
        f"""
        <div class="kc kc-hero">
          <div class="kc-id">
            {ava}
            <div style="min-width:0">
              <div class="kc-kicker">KESSOKU COMPANION · REVENANTS</div>
              <div class="kc-name">{tag_html}{_e(name)}</div>
              <div class="kc-meta">{_flag_html(flag)}<span>@{_e(username)}</span>{src_pill}{mode_pill}</div>
            </div>
          </div>
          <div class="kc-hud">{''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k, v in hud)}</div>
        </div>
        """
    )


# --------------------------------------------------------------------------- sections

def _render_profile(profile: dict[str, Any]) -> None:
    _section_head("PROFILE", "Service record", "Your career in Revenants, as the game last saved it.")
    c = profile.get("CareerStats") if isinstance(profile.get("CareerStats"), dict) else {}
    kills, deaths = _int(c.get("kills")), max(1, _int(c.get("deaths"), 1))
    played, won = _int(c.get("matchesPlayed")), _int(c.get("matchesWon"))
    tiles = [
        ("KILLS", f"{kills:,}", f"{_int(c.get('assists')):,} assists", "#F45338"),
        ("K / D", f"{kills / deaths:.2f}", f"{_int(c.get('deaths')):,} deaths", "#F45338"),
        ("WINS", f"{won:,}", f"{won / max(1, played) * 100:.0f}% of {played:,} matches", "#38BDF8"),
        ("DAMAGE", f"{_int(c.get('damageDealt')):,}", "total dealt", "#38BDF8"),
        ("BOUNTY", f"{_int(c.get('bounty')):,}", "current", "#FFB84D"),
        ("MATCH TIME", f"{_int(c.get('totalMatchSeconds')) // 3600:,} h", f"{_int(c.get('totalMatchSeconds')) // 60 % 60} min more", "#FFB84D"),
        ("XP EARNED", f"{_int(c.get('xpEarned')):,}", "career", "#8CFFAA"),
        ("KEYS EARNED", f"{_int(c.get('keysEarned')):,}", "career", "#8CFFAA"),
    ]
    st.html(
        '<div class="kc kc-grid" style="--min:160px">'
        + "".join(
            f'<div class="kc-tile" style="--c:{col}"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{_e(s)}</div></div>'
            for k, v, s, col in tiles
        )
        + "</div>"
    )

    ident = profile.get("PublicIdentity") if isinstance(profile.get("PublicIdentity"), dict) else {}
    clan = profile.get("clanInfo") if isinstance(profile.get("clanInfo"), dict) else {}
    flag = str(profile.get("flag") or "UN").upper()
    _sub("IDENTITY")
    flag_img = f'<img src="{flag_url(flag)}" alt="" />' if flag_url(flag) else ""
    st.html(
        f"""
        <div class="kc kc-grid" style="--min:230px">
          <div class="kc-flagcard">{flag_img}<div><div class="c">COUNTRY · {_e(flag)}</div><div class="n">{_e(country_name(flag))}</div></div></div>
          <div class="kc-tile" style="--c:{_e(ident.get('clanColor') or '#F86174')}"><div class="k">CLAN</div>
            <div class="v" style="font-size:22px">{_e('[' + clan['Tag'] + ']') if clan.get('Tag') else 'No clan'}</div>
            <div class="s">{_e(str(clan.get('rank') or '').replace('ViceCaptain', 'Vice Captain'))}</div></div>
          <div class="kc-tile" style="--c:#AEB7C2"><div class="k">FACTION</div>
            <div class="v" style="font-size:22px">{_e(profile.get('faction') or 'Independent')}</div><div class="s">&nbsp;</div></div>
        </div>
        """
    )

    chests = profile.get("RewardChest") if isinstance(profile.get("RewardChest"), dict) else {}
    history = [h for h in (chests.get("history") or []) if isinstance(h, dict)]
    _sub(f"RECENT CHESTS · {_int(chests.get('totalChestsOpened')):,} OPENED")
    if not history:
        st.caption("No chests opened yet.")
        return
    rarity_color = {"Common": "#AEB7C2", "Rare": "#38BDF8", "Epic": "#C084FC", "Legendary": "#FFB84D"}
    rows = []
    for h in sorted(history, key=lambda h: _int(h.get("openedAt")), reverse=True)[:6]:
        when = datetime.fromtimestamp(_int(h.get("openedAt")), tz=timezone.utc).strftime("%d %b %Y")
        items = ", ".join(str(i.get("id") or i.get("name") or "") for i in (h.get("itemRewards") or []) if isinstance(i, dict))
        rar = str(h.get("rarity") or "Common")
        rows.append(
            f'<div class="kc-li" style="--c:{rarity_color.get(rar, "#AEB7C2")}"><span class="r">{_e(rar.upper())}</span>'
            f'<span class="d"><b>+{_int(h.get("goldGranted")):,} gold</b>{" · " + _e(items) if items else ""}</span><span>{when}</span></div>'
        )
    st.html('<div class="kc kc-list">' + "".join(rows) + "</div>")


def _render_loadouts(profile, user_id, ops, weapons, source, is_demo, unlocked) -> None:
    _section_head("LOADOUTS", "Loadouts", "Pick a slot to swap gear. Only gear you own shows up, and each item can sit in one loadout at a time.")
    weapons_catalog, w_source = fetch_weapon_catalog()
    operators_catalog, _ = fetch_operator_catalog()
    legal = revenants_weapon_legality(weapons_catalog, w_source)
    weapons = [w for w in weapons if w["name"] in legal] or weapons

    ver = st.session_state.get("kc_lo_ver", 0)
    keys = [f"kc_lo_{user_id}_{i}_v{ver}" for i in range(3)]
    defaults = _loadout_defaults(profile)
    saved_lo = (profile.get("PlayerLoadouts") or [])[:3]

    op_meta = {str(o["number"]): o for o in ops}
    w_meta = {w["name"]: w for w in weapons}
    by_sub = lambda ws: sorted(ws, key=lambda w: (str(w.get("sub", "")), w["name"]))

    def _op_opts() -> list[dict[str, Any]]:
        return [
            {"id": str(o["number"]), "title": o["name"], "subtitle": str(o.get("classification") or ""),
             "image": operator_image_by_number(o["number"]),
             **({} if revenants_owns(profile, "Operator", str(o["number"])) else {"disabled": "Locked"})}
            for o in ops
        ]

    def _w_opts(slot: str) -> list[dict[str, Any]]:
        return [
            {"id": w["name"], "title": w["name"], "subtitle": str(w.get("sub") or ""), "image": weapon_image(w["name"]),
             **({} if revenants_owns(profile, "Weapon", w["name"]) else {"disabled": "Locked"})}
            for w in by_sub([w for w in weapons if w.get("slot") == slot])
        ]

    base_slots = [
        {"id": "op", "title": "Operator", "ratio": "3 / 4", "options": _op_opts()},
        {"id": "main", "title": "Main", "ratio": "16 / 9", "options": _w_opts("Main")},
        {"id": "sec", "title": "Secondary", "ratio": "16 / 9", "options": _w_opts("Secondary")},
        {"id": "sp1", "title": "Special 1", "ratio": "4 / 3", "group": "special", "options": _w_opts("Special")},
        {"id": "sp2", "title": "Special 2", "ratio": "4 / 3", "group": "special", "options": _w_opts("Special")},
    ]
    current = [current_loadout(keys[i], base_slots, defaults[i]) for i in range(3)]

    def _name(i: int) -> str:
        lo = saved_lo[i] if i < len(saved_lo) and isinstance(saved_lo[i], dict) else {}
        return str(lo.get("DisplayName") or f"Loadout {i + 1}")

    def _summary(picks: dict[str, str]) -> str:
        parts = []
        if picks.get("op") in op_meta:
            o = op_meta[picks["op"]]
            lvl = max(0, _int((profile.get("OperatorLevels") or {}).get(picks["op"])))
            parts.append(f"❤ {int(o['hp']) + int(o.get('hpPerLevel', 0)) * lvl:,} HP")
        if picks.get("main") in w_meta:
            parts.append(f"💥 {int(w_meta[picks['main']]['dmg']):,} DMG")
        parts.append(f"{len(picks)}/5 SLOTS" if len(picks) < 5 else "READY")
        return "  ·  ".join(parts)

    rows_out: list[dict[str, str]] = []
    for i in range(3):
        if i >= unlocked:
            st.html(f'<div class="kc kc-locked-row">🔒 <b>LOADOUT {i + 1}</b> Locked. Unlock it in the game to edit it here.</div>')
            rows_out.append({})
            continue
        taken = {}
        for j in range(unlocked):
            if j != i:
                for item in current[j].values():
                    taken.setdefault(item, f"Loadout {j + 1}")
        slots = []
        for s in base_slots:
            opts = []
            for o in s["options"]:
                if "disabled" not in o and o["id"] in taken:
                    o = {**o, "disabled": f"In {taken[o['id']]}"}
                opts.append(o)
            slots.append({**s, "options": opts})
        picks = loadout_row(
            f"{_name(i).upper()}", slots, key=keys[i], accent=ROW_COLORS[i],
            summary=_summary(current[i]), default=defaults[i],
        )
        rows_out.append(picks)

    _sub("NAMES & SAVE")
    name_cols = st.columns(max(1, unlocked))
    names = []
    for i in range(unlocked):
        with name_cols[i]:
            names.append(st.text_input(f"Loadout {i + 1} name", value=_name(i), max_chars=24, key=f"kc_lo_name_{user_id}_{i}_v{ver}"))

    changed = [i for i in range(unlocked) if rows_out[i] != defaults[i] or names[i].strip() != _name(i)]
    incomplete = [i + 1 for i in changed if len(rows_out[i]) < 5]
    status = (
        "No changes yet." if not changed
        else f"Unsaved changes in loadout {', '.join(str(i + 1) for i in changed)}."
        + (f" Fill all five slots in loadout {', '.join(map(str, incomplete))} before saving." if incomplete else "")
    )
    st.caption(status)
    c_save, c_undo, _ = st.columns([1.4, 1, 2.2])
    with c_save:
        save = st.button("SAVE TO ROBLOX", key="kc_save_loadouts", width="stretch",
                         disabled=is_demo or not changed or bool(incomplete))
    with c_undo:
        if st.button("Undo changes", key="kc_undo_loadouts", width="stretch", disabled=not changed):
            st.session_state["kc_lo_ver"] = ver + 1
            st.rerun()
    if is_demo:
        st.caption("Demo profile: saving needs a Roblox sign-in.")
    if save and not is_demo:
        edits = [
            {"slot_index": i, "DisplayName": names[i].strip() or _name(i), "operator_id": rows_out[i]["op"],
             "Main": rows_out[i]["main"], "Secondary": rows_out[i]["sec"],
             "Special1": rows_out[i]["sp1"], "Special2": rows_out[i]["sp2"]}
            for i in changed
        ]
        ok, msg, _ = save_revenants_player_edits(user_id, {"loadout_edits": edits}, operators_catalog, legal)
        if ok:
            st.session_state["kc_lo_ver"] = ver + 1
            st.toast("Loadouts saved. They load the next time you join a match.")
            st.rerun()
        else:
            st.error(msg)


def _render_operators(profile: dict[str, Any], ops: list[dict[str, Any]]) -> None:
    levels = profile.get("OperatorLevels") if isinstance(profile.get("OperatorLevels"), dict) else {}
    eq = _equipped(profile)
    owned = [o for o in ops if revenants_owns(profile, "Operator", str(o["number"]))]
    _section_head("OPERATORS", f"Operators · {len(owned)}/{len(ops)}", "Every operator you've unlocked, with its rank and current health.")
    cards = []
    for o in ops:
        oid = str(o["number"])
        own = revenants_owns(profile, "Operator", oid)
        lvl = max(0, _int(levels.get(oid)))
        hp = int(o["hp"]) + int(o.get("hpPerLevel", 0)) * lvl
        img = operator_image_by_number(o["number"]) or ""
        badge = (f'<span class="kc-badge eq">LOADOUT {eq[oid]}</span>' if oid in eq
                 else ('' if own else '<span class="kc-badge">🔒 LOCKED</span>'))
        cards.append(
            f'<div class="kc-card {"" if own else "locked"}" style="--c:{_e(o.get("accent") or ACCENT)}">{badge}'
            f'<div class="art"><img src="{_e(img)}" alt="" loading="lazy" /></div>'
            f'<div class="body"><div class="nm">{_e(o["name"])}</div><div class="cl">{_e(o.get("classification") or "")}</div>'
            f'<div class="row"><span>{"RANK " + str(lvl) + "/10" if own else "—"}</span><span>❤ {hp:,}</span></div>'
            f'{_pips(lvl if own else 0, _e(o.get("accent") or ACCENT))}</div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(cards) + "</div>")


def _render_armory(profile: dict[str, Any], weapons: list[dict[str, Any]]) -> None:
    levels = profile.get("WeaponLevels") if isinstance(profile.get("WeaponLevels"), dict) else {}
    eq = _equipped(profile)
    owned_n = sum(1 for w in weapons if revenants_owns(profile, "Weapon", w["name"]))
    _section_head("ARMORY", f"Armory · {owned_n}/{len(weapons)}", "Your weapons by slot, with their Workbench level. Locked ones can be bought or found in chests.")
    for slot, label in (("Main", "MAIN WEAPONS"), ("Secondary", "SECONDARY WEAPONS"), ("Special", "SPECIALS")):
        group = sorted((w for w in weapons if w.get("slot") == slot), key=lambda w: (str(w.get("sub", "")), w["name"]))
        n_own = sum(1 for w in group if revenants_owns(profile, "Weapon", w["name"]))
        _sub(f"{label} · {n_own}/{len(group)}")
        col = SLOT_COLORS[slot]
        cards = []
        for w in group:
            own = revenants_owns(profile, "Weapon", w["name"])
            lvl = max(0, _int(levels.get(w["name"])))
            badge = (f'<span class="kc-badge eq">LOADOUT {eq[w["name"]]}</span>' if w["name"] in eq
                     else ('' if own else '<span class="kc-badge">🔒 LOCKED</span>'))
            cards.append(
                f'<div class="kc-card {"" if own else "locked"}" style="--c:{col};--ratio:16 / 9">{badge}'
                f'<div class="art"><img src="{_e(weapon_image(w["name"]) or "")}" alt="" loading="lazy" /></div>'
                f'<div class="body"><div class="nm">{_e(w["name"])}</div><div class="cl">{_e(w.get("sub") or "")}</div>'
                f'<div class="row"><span>{"LV " + str(lvl) if own else "—"}</span><span>💥 {_int(w.get("dmg")):,}</span></div>'
                f'{_pips(lvl if own else 0, col)}</div></div>'
            )
        st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(cards) + "</div>")


def _render_store(profile: dict[str, Any], window: int, left: int) -> None:
    shop = profile.get("Shop") if isinstance(profile.get("Shop"), dict) else {}
    offers = [o for o in (shop.get("offers") or []) if isinstance(o, dict)]
    fresh = _int(shop.get("window"), -1) == window
    _section_head(
        "STORE", "Store",
        f"Your personal offers change every 6 hours. Next rotation in {left // 3600} h {left % 3600 // 60:02d} min."
        + ("" if fresh else " These are the offers from your last visit; join the game to roll the new ones."),
    )
    if not offers:
        st.info("No store offers saved on your profile yet. They appear after you open the store in the game.")
        return
    crates = {"crate_mixed": ("Mixed crate", "🎁", "#C084FC"), "crate_keys": ("Key crate", "🗝", "#FFB84D"),
              "crate_jigsaw": ("Parts crate", "🧩", "#8CFFAA")}
    cards = []
    for o in sorted(offers, key=lambda o: not o.get("featured")):
        oid = str(o.get("id") or "")
        kind = str(o.get("kind") or "")
        price, base = _int(o.get("price")), _int(o.get("basePrice"))
        if kind == "Crate":
            name, icon, col = crates.get(oid, (oid.replace("crate_", "").replace("_", " ").title() + " crate", "🎁", "#C084FC"))
            art = f'<span style="font-size:54px;filter:drop-shadow(0 6px 14px rgba(0,0,0,.5))">{icon}</span>'
            sub = "CRATE"
        else:
            name, col = oid, SLOT_COLORS.get(str(o.get("slot")), ACCENT)
            img = weapon_image(oid) if kind == "Weapon" else operator_image_by_number(oid)
            art = f'<img src="{_e(img or "")}" alt="" />'
            sub = str(o.get("slot") or kind).upper()
        badge = ('<span class="kc-badge eq">✓ PURCHASED</span>' if o.get("purchased")
                 else ('<span class="kc-badge eq" style="--c:#FFD76A">★ FEATURED</span>' if o.get("featured") else ""))
        was = f'<span class="was">{base:,}</span>' if base > price else ""
        cards.append(
            f'<div class="kc-card kc-offer" style="--c:{col};--ratio:16 / 9">{badge}<div class="art">{art}</div>'
            f'<div class="body"><div class="nm">{_e(name)}</div><div class="cl">{_e(sub)}</div>'
            f'<div class="row"><span class="price">🪙 {price:,}{was}</span></div></div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:190px">' + "".join(cards) + "</div>")
    st.caption("Buying happens in the game. The site only shows your current offers.")


def _render_accolades(profile: dict[str, Any]) -> None:
    c = profile.get("CareerStats") if isinstance(profile.get("CareerStats"), dict) else {}
    kills, deaths = _int(c.get("kills")), max(1, _int(c.get("deaths"), 1))
    won = _int(c.get("matchesWon"))
    medals = [
        ("ELIMINATOR", "750 kills", kills, 750, "#F45338"),
        ("SHARPSHOOTER", "K/D of 2.50", round(kills / deaths, 2), 2.5, "#F45338"),
        ("VICTOR", "100 match wins", won, 100, "#38BDF8"),
        ("FINANCIER", "10,000,000 gold", _int(profile.get("currency")), 10_000_000, "#FFD76A"),
        ("ENGINEER", "5,000 parts", _int(profile.get("JigsawPieces")), 5000, "#8CFFAA"),
        ("KEYMASTER", "50 keys", _int(profile.get("Keys")), 50, "#FFB84D"),
    ]
    done = sum(1 for m in medals if m[2] >= m[3])
    _section_head("ACCOLADES", f"Accolades · {done}/{len(medals)}", "Medals earned from your saved career numbers.")
    cards = []
    for title, need, have, goal, col in medals:
        ok = have >= goal
        pct = min(100, int(have / goal * 100)) if goal else 0
        have_txt = f"{have:,.2f}" if isinstance(have, float) else f"{have:,}"
        cards.append(
            f'<div class="kc-tile" style="--c:{col if ok else "rgba(255,255,255,.15)"}">'
            f'<div class="k">{"★ EARNED" if ok else f"{pct}%"}</div><div class="v" style="font-size:20px">{title}</div>'
            f'<div class="s">{_e(need)} · you have {have_txt}</div>'
            f'<div class="kc-pips" style="--c:{col}"><i class="on" style="flex:{pct}"></i><i style="flex:{100 - pct}"></i></div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:200px">' + "".join(cards) + "</div>")
    st.html(
        '<div class="kc" style="margin-top:16px"><a href="https://www.roblox.com/games/113021875210494" target="_blank" rel="noopener" '
        'style="display:inline-block;background:#F45338;color:#0B0E12;font-weight:950;letter-spacing:.08em;padding:11px 20px;'
        'border-radius:10px;text-decoration:none">PLAY REVENANTS ON ROBLOX ↗</a></div>'
    )


def _render_settings(profile: dict[str, Any], user_id: str, display_name: str, is_demo: bool) -> None:
    _section_head("SETTINGS", "Settings", "Change how you appear in the game. Changes apply the next time you join.")
    settings = profile.get("Settings") if isinstance(profile.get("Settings"), dict) else {}
    acct = settings.get("account") if isinstance(settings.get("account"), dict) else {}
    audio = settings.get("audio") if isinstance(settings.get("audio"), dict) else {}
    k = f"kc_set_{user_id}_"

    _sub("COUNTRY FLAG")
    cur_flag = str(profile.get("flag") or "US").upper()
    codes = [c for c, _ in countries()]
    if cur_flag not in codes:
        codes.insert(0, cur_flag)
    f_left, f_right = st.columns([1.3, 1])
    with f_left:
        new_flag = st.selectbox(
            "Country", options=codes, index=codes.index(cur_flag), key=k + "flag",
            format_func=lambda c: f"{country_name(c)}  ·  {c}",
        )
        show_flag = st.toggle("Show my flag to other players", value=bool(acct.get("showCountryFlag", True)), key=k + "showflag")
    with f_right:
        img = f'<img src="{flag_url(new_flag)}" alt="" />' if flag_url(new_flag) else ""
        st.html(f'<div class="kc kc-flagcard">{img}<div><div class="c">PREVIEW · {_e(new_flag)}</div><div class="n">{_e(country_name(new_flag))}</div></div></div>')

    _sub("IDENTITY")
    i1, i2 = st.columns([2, 1])
    with i1:
        new_name = st.text_input("Display name (3–20 characters)", value=str(profile.get("displayName") or display_name), max_chars=20, key=k + "name")
    with i2:
        cur_color = str(acct.get("playerNameColor") or "#FFFFFF")
        new_color = st.color_picker("Name colour", value=cur_color if len(cur_color) == 7 and cur_color.startswith("#") else "#FFFFFF", key=k + "color")
    m1, m2 = st.columns(2)

    def _opt(cur: str, legal: tuple[str, ...]) -> list[str]:
        opts = list(legal)
        if cur and cur not in opts:
            opts.insert(0, cur)
        return opts

    with m1:
        mood_cur = str(acct.get("profileMood") or "FOCUSED").upper()
        moods = _opt(mood_cur, REVENANTS_LEGAL_MOODS)
        new_mood = st.selectbox("Profile mood", moods, index=moods.index(mood_cur), key=k + "mood")
    with m2:
        theme_cur = str(acct.get("themePreset") or "CLASSIC").upper()
        themes = _opt(theme_cur, REVENANTS_LEGAL_THEMES)
        new_theme = st.selectbox("Menu theme", themes, index=themes.index(theme_cur), key=k + "theme")

    _sub("PRIVACY & ACCESSIBILITY")
    toggles = [
        ("allowClanInvites", "Clan invites", True), ("allowSquadInvites", "Squad invites", True),
        ("showOnlineStatus", "Show online status", True), ("showTitle", "Show title", True),
        ("streamSafeMode", "Stream-safe mode", False), ("inboxPopups", "Inbox pop-ups", True),
        ("reducedMotion", "Reduced motion", False), ("highContrast", "High contrast", False),
    ]
    t_cols = st.columns(2)
    flags = {}
    for n, (field, label, dflt) in enumerate(toggles):
        with t_cols[n % 2]:
            flags[field] = st.toggle(label, value=bool(acct.get(field, dflt)), key=k + field)

    _sub("AUDIO")
    a1, a2, a3 = st.columns(3)
    with a1:
        master = st.slider("Master", 0, 100, _int(audio.get("masterVolume"), 90), key=k + "master")
    with a2:
        music = st.slider("Music", 0, 100, _int(audio.get("musicVolume"), 65), key=k + "music")
    with a3:
        ui = st.slider("Interface", 0, 100, _int(audio.get("uiVolume"), 80), key=k + "ui")

    st.space("small")
    if st.button("SAVE SETTINGS TO ROBLOX", key="kc_save_settings", disabled=is_demo):
        ok, msg, _ = save_revenants_player_edits(
            user_id,
            {"displayName": new_name, "flag": new_flag, "playerNameColor": new_color, "profileMood": new_mood,
             "themePreset": new_theme, "showCountryFlag": show_flag, **flags,
             "masterVolume": master, "musicVolume": music, "uiVolume": ui},
            fetch_operator_catalog()[0],
            {},
        )
        if ok:
            st.toast("Settings saved.")
            st.rerun()
        else:
            st.error(msg)
    if is_demo:
        st.caption("Demo profile: saving needs a Roblox sign-in.")
