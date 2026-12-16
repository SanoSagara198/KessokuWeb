"""Kessoku Companion console menus for the two card games, Aura! TCG and Myths & Legends.

Both share one layout (Profile, Duels, Collection, Decks, Packs, then customisation and
settings) on the console shell used by Revenants, with game-specific data adapters:
Aura reads AuraPlayerProfile / AuraCollection / AuraDecks / AuraChallengeProgress,
Myths reads MythPlayer_v1 (stats, look, civCards, civDecks, matches).
"""
from __future__ import annotations

import base64
import io
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import streamlit as st
from kessoku_site.art_cache import cache_art
from PIL import Image, ImageOps

from kessoku_site.console_menu import console_menu
from kessoku_site.console_shell import esc, hero, page_css, section_head, sub_head, to_int
from kessoku_site.roblox_api import (
    MYTH_BANNERS,
    MYTH_ELEMENTS,
    MYTH_FRAMES,
    MYTH_MOTTOS,
    MYTH_NAME_COLORS,
    MYTH_TITLES,
    get_cached_game_profile,
    myth_level,
    myth_need_text,
    myth_unlocked,
    save_aura_player_deck,
    save_aura_player_edits,
    save_myth_player_edits,
)

_ROOT = Path(__file__).resolve().parent
AURA_STATIC = _ROOT / "aura_tcg_data" / "static"
MYTH_STATIC = _ROOT / "myth_tcg_data" / "static"

_TCG_CSS = """
<style>
.kc-cardgrid { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr)); }
.kc-tcg { position: relative; border-radius: 12px; overflow: hidden; background: #10141C; border: 1px solid rgba(255,255,255,.08);
  transition: transform .15s ease, border-color .15s ease, box-shadow .15s ease; }
.kc-tcg:hover { transform: translateY(-3px); border-color: var(--c); box-shadow: 0 10px 24px color-mix(in srgb, var(--c) 30%, transparent); }
.kc-tcg .art { aspect-ratio: 4 / 3; background: radial-gradient(80% 80% at 50% 40%, color-mix(in srgb, var(--c) 35%, transparent), #0B0E14); }
.kc-tcg .art img { width: 100%; height: 100%; object-fit: cover; display: block; }
.kc-tcg .art:empty { display: grid; place-items: center; }
.kc-tcg .art:empty::after { content: "✦"; font-size: 30px; color: color-mix(in srgb, var(--c) 70%, #fff); opacity: .55; }
.kc-tcg .body { padding: 7px 9px 9px; border-top: 2px solid var(--c); }
.kc-tcg .nm { font-size: 12.5px; font-weight: 900; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-tcg .cl { font-size: 9.5px; font-weight: 800; letter-spacing: .1em; color: #8A94A1; text-transform: uppercase;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-tcg .qty { position: absolute; top: 6px; right: 6px; padding: 1px 7px; border-radius: 99px; font-size: 11px; font-weight: 950;
  background: rgba(6,8,12,.82); border: 1px solid rgba(255,255,255,.18); }
.kc-bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,.08); overflow: hidden; margin-top: 8px; }
.kc-bar i { display: block; height: 100%; background: var(--c, var(--acc)); border-radius: 99px; }
.kc-deck { display: grid; grid-template-columns: 170px 1fr; gap: 14px; align-items: center; padding: 12px; border-radius: 14px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--c) 12%, transparent), rgba(255,255,255,.02)); border: 1px solid rgba(255,255,255,.08);
  margin-bottom: 8px; }
.kc-fan { position: relative; height: 86px; }
.kc-fan img { position: absolute; top: 6px; width: 64px; height: 76px; object-fit: cover; border-radius: 7px; border: 2px solid #0B0E14;
  box-shadow: 0 6px 14px rgba(0,0,0,.45); }
.kc-deck .nm { font-size: 17px; font-weight: 950; }
.kc-deck .meta { font-size: 12px; color: #AEB7C2; margin-top: 3px; }
.kc-chip { display: inline-block; margin: 6px 6px 0 0; padding: 2px 8px; border-radius: 99px; font-size: 10.5px; font-weight: 900;
  letter-spacing: .06em; background: color-mix(in srgb, var(--c, #AEB7C2) 18%, transparent); color: var(--c, #C6CFD9);
  border: 1px solid color-mix(in srgb, var(--c, #AEB7C2) 40%, transparent); }
.kc-duel { display: grid; grid-template-columns: 92px 1fr auto; gap: 12px; align-items: center; padding: 10px 12px; border-radius: 12px;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.07); border-left: 3px solid var(--c); margin-bottom: 6px; font-size: 13px; }
.kc-duel .r { font-size: 11px; font-weight: 950; letter-spacing: .14em; color: var(--c); }
.kc-duel .s { font-size: 11.5px; color: #8A94A1; }
.kc-pack { text-align: center; }
.kc-pack img { height: 120px; object-fit: contain; filter: drop-shadow(0 10px 18px rgba(0,0,0,.5)); }
.kc-preview { border-radius: 18px; padding: 18px 20px; display: flex; gap: 16px; align-items: center; box-shadow: 0 16px 36px rgba(0,0,0,.4); }
.kc-preview .av { width: 72px; height: 72px; border-radius: 50%; background: rgba(0,0,0,.35); display: grid; place-items: center;
  font-weight: 950; font-size: 22px; flex: none; }
.kc-preview .nm { font-size: 24px; font-weight: 950; text-shadow: 0 2px 6px rgba(0,0,0,.6); }
.kc-preview .tt { font-size: 11px; font-weight: 900; letter-spacing: .16em; color: #F5F3EE; opacity: .85; }
.kc-preview .mt { font-size: 13px; font-style: italic; color: #E8ECF2; margin-top: 3px; text-shadow: 0 1px 4px rgba(0,0,0,.6); }
.kc-lock { display: flex; justify-content: space-between; gap: 10px; padding: 7px 10px; border-radius: 9px; font-size: 12.5px;
  background: rgba(255,255,255,.025); border: 1px dashed rgba(255,255,255,.12); color: #8A94A1; margin-bottom: 5px; }
.kc-lock b { color: #C6CFD9; }
@media (max-width: 900px) { .kc-deck { grid-template-columns: 1fr; } .kc-duel { grid-template-columns: 1fr auto; } .kc-duel .d { display: none; } }
</style>
"""


# --------------------------------------------------------------------------- art

@cache_art
def _thumb_cached(path: str, stamp: int, size: int) -> str:
    try:
        with Image.open(path) as src:
            img = ImageOps.exif_transpose(src)
            img.thumbnail((size, size), Image.Resampling.LANCZOS)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            out = io.BytesIO()
            img.save(out, format="WEBP", quality=80, method=4)
        return "data:image/webp;base64," + base64.b64encode(out.getvalue()).decode("ascii")
    except (OSError, ValueError):
        return ""


def thumb(path: Path | None, size: int = 220) -> str:
    if not path or not path.is_file():
        return ""
    return _thumb_cached(str(path), path.stat().st_mtime_ns, size)


# --------------------------------------------------------------------------- game adapters

@dataclass
class Card:
    id: str
    name: str
    group: str          # set (Aura) or civilisation (Myths)
    kind: str           # rarity (Aura) or category (Myths)
    art: Path | None


@dataclass
class Game:
    key: str
    title: str
    accent: str
    groups: dict[str, str]              # group -> colour, in display order
    cards: dict[str, Card] = field(default_factory=dict)


@st.cache_resource(show_spinner=False)
def _aura_game() -> Game:
    import re

    from kessoku_site.aura_tcg import load_released_aura_cards

    df = load_released_aura_cards()
    cards: dict[str, Card] = {}
    for row in df.to_dict("records"):
        cid = str(row["id"])
        if bool(row.get("basic")):
            name = str(row["name"]).lower()
            variant = int(row.get("variant") or 1)
            set_name = str(row.get("set", "")).lower()
            folder = f"lands/{set_name}" if set_name in {"beta", "delta"} else "lands"
            candidates = [f"{folder}/{name}_v{variant}.jpg"]
        else:
            slug = re.sub(r"[^a-z0-9]+", "_", str(row.get("name", "")).lower()).strip("_")
            candidates = [f"card-art/{cid}.jpg", f"card-art/{cid}.png", f"card-art/{slug}.jpg", f"rares/{cid}.jpg", f"rares/{cid}.png"]
        art = next((AURA_STATIC / c for c in candidates if (AURA_STATIC / c).is_file()), None)
        cards[cid] = Card(cid, str(row["name"]), str(row.get("set") or ""), str(row.get("rarity") or "common"), art)
    return Game("aura_tcg", "AURA! TCG", "#F43F5E",
                {"Alpha": "#F43F5E", "Beta": "#38BDF8", "Delta": "#A78BFA", "Core": "#AEB7C2"}, cards)


@st.cache_resource(show_spinner=False)
def _myth_game() -> Game:
    from kessoku_site.myth_tcg import CIV_THEME, load_myth_cards

    cards: dict[str, Card] = {}
    for c in load_myth_cards():
        art = MYTH_STATIC / "card-art" / c["art_file"] if c.get("art_file") else None
        cards[str(c["id"])] = Card(str(c["id"]), str(c.get("name") or c["id"]), str(c.get("civ") or ""), str(c.get("cat") or ""), art)
    groups = {civ: theme["accent"] for civ, theme in CIV_THEME.items() if any(card.group == civ for card in cards.values())}
    return Game("myth_tcg", "MYTHS & LEGENDS TCG", "#F59E0B", groups, cards)


RARITY_COLORS = {"common": "#AEB7C2", "uncommon": "#38BDF8", "rare": "#FFB84D"}


def _card_tile(card: Card | None, cid: str, qty: int, game: Game) -> str:
    color = game.groups.get(card.group, game.accent) if card else "#AEB7C2"
    img = thumb(card.art) if card else ""
    art = f'<img src="{img}" alt="" loading="lazy" />' if img else ""
    name = card.name if card else cid
    sub = f"{card.group} · {card.kind}" if card else "Unknown card"
    return (
        f'<div class="kc-tcg" style="--c:{color}" title="{esc(name)}"><span class="qty">×{qty}</span><div class="art">{art}</div>'
        f'<div class="body"><div class="nm">{esc(name)}</div><div class="cl">{esc(sub)}</div></div></div>'
    )


def _fan(game: Game, ids: list[str]) -> str:
    imgs = []
    for n, cid in enumerate(ids[:5]):
        card = game.cards.get(cid)
        src = thumb(card.art, 160) if card else ""
        if src:
            imgs.append(f'<img src="{src}" alt="" style="left:{n * 24}px;transform:rotate({(n - 2) * 5}deg)" />')
    return '<div class="kc-fan">' + "".join(imgs) + "</div>"


def _ago(ts: int) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%d %b %Y")


def _countdown(ts: int) -> str:
    left = max(0, int(ts) - int(time.time()))
    return f"{left // 3600} h {left % 3600 // 60:02d} min"


# --------------------------------------------------------------------------- shared page

def render_tcg_console(user_info: dict[str, Any], game_key: str, accent: str) -> None:
    user_id = str(user_info.get("user_id") or "2725352577").strip() or "2725352577"
    username = user_info.get("username", "KessokuDev")
    display_name = user_info.get("display_name", username)
    avatar_url = user_info.get("avatar_url")
    is_demo = bool(user_info.get("is_demo", False))

    data, source = get_cached_game_profile(game_key, user_id)
    data = data if isinstance(data, dict) else {}
    game = _aura_game() if game_key == "aura_tcg" else _myth_game()
    game.accent = accent or game.accent
    view = _AuraView(data) if game_key == "aura_tcg" else _MythView(data)

    page_css(game.accent)
    st.html(_TCG_CSS)
    hero(
        view.hero_html(game, source, username, display_name, avatar_url, is_demo),
        on_refresh=lambda: get_cached_game_profile(game_key, user_id, force_refresh=True),
    )
    if not data:
        st.info(f"No {game.title.title()} record found for this account yet. Play a match in the game and it will show up here.")

    items = view.menu(game)
    st.space("small")
    menu_col, body_col = st.columns([1, 3.3], gap="medium")
    with menu_col:
        section = console_menu(items, key=f"kc_menu_{game_key}", title="MAIN MENU", accent=game.accent)
    with body_col:
        handler: Callable[..., None] = getattr(view, f"render_{section}", view.render_profile)
        handler(game, user_id=user_id, display_name=display_name, is_demo=is_demo)


def _hero_shell(game: Game, kicker: str, name_html: str, meta: list[str], hud: list[tuple[str, str]],
                avatar_url: str | None, style: str = "", ava_style: str = "") -> str:
    ava = (f'<img class="kc-ava" src="{esc(avatar_url)}" alt="" style="{ava_style}" />' if avatar_url
           else f'<div class="kc-ava" style="{ava_style}"></div>')
    return f"""
    <div class="kc kc-hero" style="{style}">
      <div class="kc-id">{ava}
        <div style="min-width:0">
          <div class="kc-kicker">KESSOKU COMPANION · {esc(kicker)}</div>
          <div class="kc-name">{name_html}</div>
          <div class="kc-meta">{''.join(meta)}</div>
        </div>
      </div>
      <div class="kc-hud">{''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k, v in hud)}</div>
    </div>"""


def _pills(source: str, is_demo: bool, username: str) -> list[str]:
    src = ('<span class="kc-pill" style="color:#34D399">● LIVE</span>' if source == "live"
           else '<span class="kc-pill" style="color:#FFB84D">SNAPSHOT</span>' if source == "snapshot"
           else '<span class="kc-pill" style="color:#AEB7C2">NEW PLAYER</span>')
    mode = ('<span class="kc-pill" style="color:#FFB84D">DEMO · READ-ONLY</span>' if is_demo
            else '<span class="kc-pill" style="color:#76F3FF">SIGNED IN</span>')
    return [f"<span>@{esc(username)}</span>", src, mode]


def _tiles(tiles: list[tuple[str, str, str, str]], min_w: int = 160) -> None:
    st.html(
        f'<div class="kc kc-grid" style="--min:{min_w}px">'
        + "".join(f'<div class="kc-tile" style="--c:{c}"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{esc(s)}</div></div>'
                  for k, v, s, c in tiles)
        + "</div>"
    )


def _render_collection(game: Game, owned: dict[str, int], key: str) -> None:
    owned = {str(k): to_int(v) for k, v in owned.items() if to_int(v) > 0}
    totals: dict[str, int] = {}
    have: dict[str, int] = {}
    for card in game.cards.values():
        totals[card.group] = totals.get(card.group, 0) + 1
        if card.id in owned:
            have[card.group] = have.get(card.group, 0) + 1
    groups = [g for g in game.groups if totals.get(g) and g != "Core"]  # Core = basic lands, always available
    section_head("COLLECTION", f"Collection · {len(owned):,} cards",
                 f"{sum(owned.values()):,} copies in total. Completion by {'set' if game.key == 'aura_tcg' else 'civilisation'} below.")
    tiles = []
    for g in groups:
        pct = have.get(g, 0) / totals[g] * 100
        tiles.append(
            f'<div class="kc-tile" style="--c:{game.groups[g]}"><div class="k">{esc(g.upper())}</div>'
            f'<div class="v">{have.get(g, 0)}<span style="font-size:14px;color:#8A94A1"> / {totals[g]}</span></div>'
            f'<div class="kc-bar" style="--c:{game.groups[g]}"><i style="width:{pct:.1f}%"></i></div><div class="s">{pct:.0f}% complete</div></div>'
        )
    st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(tiles) + "</div>")
    if not owned:
        st.caption("No cards yet. Open packs in the game to start your collection.")
        return

    sub_head("YOUR CARDS")
    c1, c2, c3 = st.columns([2.2, 1.2, 1.4])
    with c1:
        pick = st.segmented_control("Filter", ["All", *groups], default="All", key=f"{key}_grp", label_visibility="collapsed")
    with c2:
        order = st.selectbox("Sort", ["Most copies", "Name", "Number"], key=f"{key}_sort", label_visibility="collapsed")
    with c3:
        query = st.text_input("Search", key=f"{key}_q", placeholder="Search by name", label_visibility="collapsed")
    rows = [(cid, n, game.cards.get(cid)) for cid, n in owned.items()]
    if pick and pick != "All":
        rows = [r for r in rows if r[2] and r[2].group == pick]
    if query:
        q = query.lower().strip()
        rows = [r for r in rows if q in (r[2].name.lower() if r[2] else r[0].lower())]
    if order == "Name":
        rows.sort(key=lambda r: (r[2].name if r[2] else r[0]))
    elif order == "Number":
        rows.sort(key=lambda r: r[0])
    else:
        rows.sort(key=lambda r: (-r[1], r[2].name if r[2] else r[0]))
    limit_key = f"{key}_limit"
    limit = st.session_state.get(limit_key, 36)
    st.html('<div class="kc kc-cardgrid">' + "".join(_card_tile(c, cid, n, game) for cid, n, c in rows[:limit]) + "</div>")
    if len(rows) > limit:
        if st.button(f"Show more ({len(rows) - limit} left)", key=f"{key}_more"):
            st.session_state[limit_key] = limit + 36
            st.rerun()
    elif not rows:
        st.caption("No cards match.")


def _deck_row(game: Game, name: str, counts: dict[str, int], badge: str, badge_color: str) -> str:
    total = sum(counts.values())
    by_group: dict[str, int] = {}
    for cid, n in counts.items():
        card = game.cards.get(cid)
        if card:
            by_group[card.group] = by_group.get(card.group, 0) + n
    main = max(by_group, key=by_group.get) if by_group else ""
    color = game.groups.get(main, game.accent)
    top = [cid for cid, _ in sorted(counts.items(), key=lambda kv: -kv[1])]
    chips = "".join(f'<span class="kc-chip" style="--c:{game.groups.get(g, "#AEB7C2")}">{esc(g)} · {n}</span>'
                    for g, n in sorted(by_group.items(), key=lambda kv: -kv[1]))
    return (
        f'<div class="kc kc-deck" style="--c:{color}">{_fan(game, top)}<div>'
        f'<div class="nm">{esc(name)}</div><div class="meta">{total} cards · {len(counts)} different</div>'
        f'<span class="kc-chip" style="--c:{badge_color}">{esc(badge)}</span>{chips}</div></div>'
    )


# --------------------------------------------------------------------------- Aura! TCG

class _AuraView:
    def __init__(self, data: dict[str, Any]) -> None:
        self.prof = data.get("profile") if isinstance(data.get("profile"), dict) else {}
        self.col = data.get("collection") if isinstance(data.get("collection"), dict) else {}
        decks = data.get("decks") if isinstance(data.get("decks"), dict) else {}
        self.decks = {k: v for k, v in decks.items() if isinstance(v, dict) and not str(k).startswith("__")}
        self.prog = data.get("progress") if isinstance(data.get("progress"), dict) else {}
        self.cards = self.col.get("cards") if isinstance(self.col.get("cards"), dict) else {}

    def hero_html(self, game, source, username, display_name, avatar_url, is_demo) -> str:
        p = self.prog
        played = to_int(p.get("wins")) + to_int(p.get("losses")) + to_int(p.get("draws"))
        hud = [
            ("WINS", f"{to_int(p.get('wins')):,}"),
            ("WIN RATE", f"{to_int(p.get('wins')) / played * 100:.0f}%" if played else "—"),
            ("BEST STREAK", f"{to_int(p.get('best')):,}"),
            ("CARDS", f"{len([1 for v in self.cards.values() if to_int(v) > 0]):,}"),
            ("DECKS", f"{len(self.decks):,}"),
        ]
        name = self.prof.get("displayName") or display_name
        return _hero_shell(game, game.title, esc(name), _pills(source, is_demo, username), hud, avatar_url)

    def menu(self, game) -> list[dict[str, Any]]:
        packs = sum(to_int(v) for v in (self.col.get("packs") or {}).values()) if isinstance(self.col.get("packs"), dict) else 0
        played = sum(to_int(self.prog.get(k)) for k in ("wins", "losses", "draws"))
        return [
            {"id": "profile", "label": "Profile", "sub": "Duel record", "icon": "👤"},
            {"id": "duels", "label": "Duels", "sub": "Recent matches", "icon": "⚔", "badge": played or ""},
            {"id": "collection", "label": "Collection", "sub": "Cards by set", "icon": "🃏", "badge": len(self.cards) or ""},
            {"id": "decks", "label": "Decks", "sub": "Saved in the game", "icon": "📚", "badge": len(self.decks) or ""},
            {"id": "packs", "label": "Packs", "sub": "Packs & wildcards", "icon": "🎁", "badge": packs or ""},
            {"id": "settings", "label": "Settings", "sub": "Name & play style", "icon": "⚙"},
        ]

    def render_profile(self, game, **_):
        p = self.prog
        played = sum(to_int(p.get(k)) for k in ("wins", "losses", "draws"))
        secs = to_int(p.get("seconds"))
        section_head("PROFILE", "Duel record", "Your Aura! TCG challenge results, as the game saved them.")
        _tiles([
            ("WINS", f"{to_int(p.get('wins')):,}", f"{to_int(p.get('wins')) / played * 100:.0f}% of {played} duels" if played else "no duels yet", game.accent),
            ("LOSSES", f"{to_int(p.get('losses')):,}", f"{to_int(p.get('draws'))} draws", game.accent),
            ("STREAK", f"{to_int(p.get('streak')):,}", f"best {to_int(p.get('best'))}", "#FFB84D"),
            ("DAMAGE", f"{to_int(p.get('damage')):,}", "dealt in duels", "#FFB84D"),
            ("CARDS CAST", f"{to_int(p.get('cardsCast')):,}", f"{to_int(p.get('lands')):,} lands played", "#38BDF8"),
            ("ROUNDS", f"{to_int(p.get('rounds')):,}", f"{secs // 3600} h {secs // 60 % 60} min played", "#38BDF8"),
        ])
        sub_head("PREFERENCES")
        _tiles([
            ("IN-GAME NAME", esc(self.prof.get("displayName") or "—"), "shown to other players", "#AEB7C2"),
            ("TURN PROMPTS", "Simple" if self.prof.get("simpleTurns", True) else "Full", "turn guidance", "#AEB7C2"),
            ("NARRATOR", "Street slang" if self.prof.get("slang") else "Standard", "voice flavour", "#AEB7C2"),
        ], 200)

    def render_duels(self, game, **_):
        recent = [r for r in (self.prog.get("recent") or []) if isinstance(r, dict)]
        section_head("DUELS", "Recent duels", "Your last challenge matches, newest first.")
        if not recent:
            st.caption("No duels recorded yet.")
            return
        colors = {"VICTORY": "#34D399", "DEFEAT": "#F43F5E", "DRAW": "#AEB7C2"}
        rows = []
        for r in recent[:30]:
            res = str(r.get("result") or "")
            rows.append(
                f'<div class="kc-duel" style="--c:{colors.get(res, "#AEB7C2")}"><span class="r">{esc(res)}</span>'
                f'<span><b>vs {esc(r.get("opponent") or "Rival")}</b><div class="s">{esc(r.get("youDeck") or "")} vs {esc(r.get("oppDeck") or "")}'
                f' · {to_int(r.get("rounds"))} rounds · {to_int(r.get("damage"))} damage</div></span>'
                f'<span class="s d">{_ago(to_int(r.get("at")))}</span></div>'
            )
        st.html('<div class="kc">' + "".join(rows) + "</div>")

    def render_collection(self, game, **_):
        _render_collection(game, self.cards, "kc_aura_col")

    def render_decks(self, game, user_id, is_demo, **_):
        section_head("DECKS", f"Decks · {len(self.decks)}", "Decks saved in the game. Open one in the site's Deck Builder to tweak it.")
        if not self.decks:
            st.caption("No saved decks yet.")
        for key, d in self.decks.items():
            counts = {str(k): to_int(v) for k, v in (d.get("cards") or {}).items() if to_int(v) > 0}
            legal = bool(d.get("legal"))
            c1, c2 = st.columns([4, 1.2], vertical_alignment="center")
            with c1:
                st.html(_deck_row(game, str(d.get("name") or key), counts, "LEGAL" if legal else "DRAFT", "#34D399" if legal else "#FFB84D"))
            with c2:
                if st.button("Open in builder", key=f"kc_aura_open_{key}", width="stretch"):
                    st.session_state["deck_cards"] = counts
                    st.session_state["deck_name"] = str(d.get("name") or key)
                    st.session_state["deck_view_mode"] = "🃏 My Deck Gallery"
                    st.toast(f"Loaded '{d.get('name') or key}' into the Deck Builder above.")
                    st.rerun()

        builder = st.session_state.get("deck_cards")
        if isinstance(builder, dict) and builder:
            sub_head("SEND THE BUILDER DECK TO THE GAME")
            total = sum(to_int(v) for v in builder.values())
            st.caption(f"The Deck Builder holds {total} cards. A deck needs 40–200 cards, at most 4 copies of each non-basic card, all from your collection.")
            n1, n2 = st.columns([3, 1.3], vertical_alignment="bottom")
            with n1:
                name = st.text_input("Deck name", value=str(st.session_state.get("deck_name", "Kessoku Web Deck")), max_chars=32, key=f"kc_aura_sync_{user_id}")
            with n2:
                if st.button("SAVE TO ROBLOX", key="kc_save_aura_deck", disabled=is_demo, width="stretch"):
                    ok, msg, _ = save_aura_player_deck(user_id, name, builder, set(game.cards))
                    (st.toast if ok else st.error)(msg)
                    if ok:
                        st.rerun()
            if is_demo:
                st.caption("Demo profile: saving needs a Roblox sign-in.")

    def render_packs(self, game, **_):
        packs = self.col.get("packs") if isinstance(self.col.get("packs"), dict) else {}
        wild = self.col.get("wildcards") if isinstance(self.col.get("wildcards"), dict) else {}
        opened = self.col.get("opened") if isinstance(self.col.get("opened"), dict) else {}
        section_head("PACKS", f"Packs · {sum(to_int(v) for v in packs.values())} to open", "Open packs in the game. Wildcards turn into any card of their rarity.")
        sets = [s for s in game.groups if s != "Core"]
        _tiles([(s.upper(), f"{to_int(packs.get(s.lower(), packs.get(s))):,}", f"{to_int(opened.get(s.lower(), opened.get(s))):,} opened so far", game.groups[s]) for s in sets])
        sub_head("WILDCARDS")
        _tiles([(r.upper(), f"{to_int(wild.get(r)):,}", "wildcards", RARITY_COLORS[r]) for r in ("common", "uncommon", "rare")])

    def render_settings(self, game, user_id, display_name, is_demo, **_):
        section_head("SETTINGS", "Settings", "Your in-game name and how turns are explained to you.")
        k = f"kc_aura_set_{user_id}_"
        name = st.text_input("In-game name (3–20 characters)", value=str(self.prof.get("displayName") or display_name), max_chars=20, key=k + "name")
        simple = st.toggle("Simple turn prompts", value=bool(self.prof.get("simpleTurns", True)), key=k + "simple")
        slang = st.toggle("Street-slang narrator", value=bool(self.prof.get("slang", False)), key=k + "slang")
        if st.button("SAVE SETTINGS TO ROBLOX", key="kc_save_aura_settings", disabled=is_demo):
            ok, msg, _ = save_aura_player_edits(user_id, {"displayName": name, "simpleTurns": simple, "slang": slang})
            (st.toast if ok else st.error)(msg)
            if ok:
                st.rerun()
        if is_demo:
            st.caption("Demo profile: saving needs a Roblox sign-in.")


# --------------------------------------------------------------------------- Myths & Legends

def _opt(catalog: list[dict[str, Any]], oid: Any) -> dict[str, Any]:
    return next((o for o in catalog if o["id"] == oid), catalog[0])


class _MythView:
    CIV_PACK_CAP = 2
    REGEN_HOURS = 12

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        self.look = data.get("look") if isinstance(data.get("look"), dict) else {}
        self.settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
        self.cards = data.get("civCards") if isinstance(data.get("civCards"), dict) else {}
        self.decks = [d for d in (data.get("civDecks") or []) if isinstance(d, dict)]
        self.matches = [m for m in (data.get("matches") or []) if isinstance(m, dict)]

    def _preview(self, look: dict[str, Any], name: str) -> str:
        banner, frame = _opt(MYTH_BANNERS, look.get("banner")), _opt(MYTH_FRAMES, look.get("frame"))
        title, motto = _opt(MYTH_TITLES, look.get("title")), _opt(MYTH_MOTTOS, look.get("motto"))
        color = _opt(MYTH_NAME_COLORS, look.get("nameColor"))
        glow = f"0 0 18px #{frame['glow']}" if frame.get("glow") else "none"
        return (
            f'<div class="kc kc-preview" style="background:linear-gradient(120deg,#{banner["a"]},#{banner["b"]});'
            f'border:{frame["thick"]}px solid #{frame["color"]}">'
            f'<div class="av" style="border:{frame["thick"]}px solid #{frame["color"]};box-shadow:{glow}">{esc(name[:2].upper())}</div>'
            f'<div><div class="tt">{esc(title["name"].upper())}</div><div class="nm" style="color:#{color["color"]}">{esc(name)}</div>'
            f'<div class="mt">“{esc(motto["text"])}”</div></div></div>'
        )

    def hero_html(self, game, source, username, display_name, avatar_url, is_demo) -> str:
        lvl, xp = myth_level(self.stats)
        banner, frame = _opt(MYTH_BANNERS, self.look.get("banner")), _opt(MYTH_FRAMES, self.look.get("frame"))
        title, color = _opt(MYTH_TITLES, self.look.get("title")), _opt(MYTH_NAME_COLORS, self.look.get("nameColor"))
        hud = [
            ("LEVEL", f"{lvl}"),
            ("WINS", f"{to_int(self.stats.get('wins')):,}"),
            ("KOs", f"{to_int(self.stats.get('kos')):,}"),
            ("CARDS", f"{len(self.cards):,}"),
            ("PACKS", f"{to_int(self.data.get('civPacks')):,}"),
        ]
        style = (f"background:linear-gradient(110deg, #{banner['a']}cc, #{banner['b']}ee), linear-gradient(135deg,#141922,#0B0E13);"
                 f"border:{frame['thick']}px solid #{frame['color']}")
        name_html = (f'<span style="color:#{color["color"]}">{esc(display_name)}</span>'
                     f'<span class="tag" style="color:#F5F3EE;margin-left:.4em;margin-right:0">· {esc(title["name"])}</span>')
        meta = _pills(source, is_demo, username)
        meta.insert(1, f'<span class="kc-pill" style="color:#F5F3EE">{esc(str(self.look.get("element") or "Fuego").upper())}</span>')
        return _hero_shell(game, f"{game.title} · {xp:,} XP", name_html, meta, hud, avatar_url,
                           style=style, ava_style=f"border-color:#{frame['color']}")

    def menu(self, game) -> list[dict[str, Any]]:
        unlocked = sum(1 for cat in (MYTH_TITLES, MYTH_BANNERS, MYTH_FRAMES, MYTH_MOTTOS, MYTH_NAME_COLORS) for o in cat if myth_unlocked(o, self.stats))
        total = sum(len(c) for c in (MYTH_TITLES, MYTH_BANNERS, MYTH_FRAMES, MYTH_MOTTOS, MYTH_NAME_COLORS))
        return [
            {"id": "profile", "label": "Profile", "sub": "Duel record", "icon": "👤"},
            {"id": "duels", "label": "Duels", "sub": "Recent matches", "icon": "⚔", "badge": to_int(self.stats.get("played")) or ""},
            {"id": "collection", "label": "Collection", "sub": "Cards by civilisation", "icon": "🃏", "badge": len(self.cards) or ""},
            {"id": "decks", "label": "Decks", "sub": "Saved in the game", "icon": "📚", "badge": len(self.decks) or ""},
            {"id": "packs", "label": "Packs", "sub": "Civilisation packs", "icon": "🎁", "badge": to_int(self.data.get("civPacks")) or ""},
            {"id": "customize", "label": "Customize", "sub": "Banner, frame & title", "icon": "🎨", "badge": f"{unlocked}/{total}"},
            {"id": "settings", "label": "Settings", "sub": "Audio", "icon": "⚙"},
        ]

    def render_profile(self, game, display_name, **_):
        s = self.stats
        lvl, xp = myth_level(s)
        played = to_int(s.get("played"))
        section_head("PROFILE", "Duel record", "Your Myths & Legends TCG results, as the game saved them.")
        _tiles([
            ("LEVEL", f"{lvl}", f"{xp:,} XP", game.accent),
            ("WINS", f"{to_int(s.get('wins')):,}", f"{to_int(s.get('wins')) / played * 100:.0f}% of {played} duels" if played else "no duels yet", game.accent),
            ("LOSSES", f"{to_int(s.get('losses')):,}", f"{to_int(s.get('draws'))} draws", "#F43F5E"),
            ("KOs", f"{to_int(s.get('kos')):,}", f"{to_int(s.get('lost')):,} creatures lost", "#F43F5E"),
            ("DAMAGE", f"{to_int(s.get('damage')):,}", f"{to_int(s.get('turns')):,} turns played", "#38BDF8"),
            ("BEST STREAK", f"{to_int(s.get('bestStreak')):,}", f"current {to_int(s.get('streak'))}", "#38BDF8"),
            ("REPLAYS SAVED", f"{to_int(s.get('saved')):,}", "kept to rewatch", "#8CFFAA"),
        ])
        sub_head("YOUR BANNER")
        st.html(self._preview(self.look, display_name))

    def render_duels(self, game, **_):
        section_head("DUELS", "Recent duels", "Your last matches, newest first.")
        if not self.matches:
            st.caption("No duels recorded yet.")
            return
        colors = {"win": "#34D399", "loss": "#F43F5E", "draw": "#AEB7C2"}
        labels = {"win": "VICTORY", "loss": "DEFEAT", "draw": "DRAW"}
        reasons = {"rendición": "by surrender", "puntos": "on points", "mazo": "deck out"}
        rows = []
        for m in sorted(self.matches, key=lambda m: -to_int(m.get("date")))[:30]:
            res = str(m.get("result") or "")
            names = m.get("names") if isinstance(m.get("names"), list) else []
            decks = m.get("decks") if isinstance(m.get("decks"), dict) else {}
            pts = m.get("points") if isinstance(m.get("points"), list) else [0, 0]
            secs = to_int(m.get("seconds"))
            rows.append(
                f'<div class="kc-duel" style="--c:{colors.get(res, "#AEB7C2")}"><span class="r">{labels.get(res, res.upper())}</span>'
                f'<span><b>vs {esc(names[1] if len(names) > 1 else "Rival")}</b> · {to_int(pts[0]) if pts else 0}–{to_int(pts[1]) if len(pts) > 1 else 0} '
                f'{esc(reasons.get(str(m.get("reason")), str(m.get("reason") or "")))}'
                f'<div class="s">{esc(decks.get("1") or "")} · {to_int(m.get("turns"))} turns · {secs // 60}:{secs % 60:02d}</div></span>'
                f'<span class="s d">{_ago(to_int(m.get("date")))}</span></div>'
            )
        st.html('<div class="kc">' + "".join(rows) + "</div>")

    def render_collection(self, game, **_):
        _render_collection(game, self.cards, "kc_myth_col")

    def render_decks(self, game, **_):
        section_head("DECKS", f"Decks · {len(self.decks)}", "Civilisation decks saved in the game.")
        if not self.decks:
            st.caption("No saved decks yet. Build one in the game and it will show up here.")
            return
        for n, d in enumerate(self.decks, start=1):
            ids = d.get("cards") if isinstance(d.get("cards"), list) else []
            counts: dict[str, int] = {}
            for cid in ids:
                counts[str(cid)] = counts.get(str(cid), 0) + 1
            valid = d.get("valid", True) is not False
            st.html(_deck_row(game, str(d.get("name") or f"Mazo {n}"), counts, "READY" if valid else "INCOMPLETE", "#34D399" if valid else "#FFB84D"))

    def render_packs(self, game, **_):
        from kessoku_site.myth_tcg import CIV_THEME

        civ_packs = to_int(self.data.get("civPacks"))
        regen = to_int(self.data.get("civRegenAt"))
        section_head("PACKS", f"Packs · {civ_packs} to open",
                     f"A free pack arrives every {self.REGEN_HOURS} hours while you hold fewer than {self.CIV_PACK_CAP}. Open them in the game.")
        if civ_packs < self.CIV_PACK_CAP and regen:
            st.caption(f"Next free pack in {_countdown(regen)}.")
        cards = []
        for civ, theme in CIV_THEME.items():
            img = thumb(MYTH_STATIC / "packs" / "civ" / "png" / theme["pack"], 260)
            cards.append(
                f'<div class="kc-tile kc-pack" style="--c:{theme["accent"]}">{f"<img src={chr(34)}{img}{chr(34)} alt={chr(34)}{chr(34)} />" if img else ""}'
                f'<div class="k" style="margin-top:6px">{esc(civ.upper())}</div><div class="s">{esc(theme["tag"].title())}</div></div>'
            )
        st.html('<div class="kc kc-grid" style="--min:150px">' + "".join(cards) + "</div>")
        st.caption(f"You have {civ_packs} pack{'s' if civ_packs != 1 else ''} waiting. Each one gives 5 cards from the civilisation you pick when you open it in the game.")

    def render_customize(self, game, user_id, display_name, is_demo, **_):
        section_head("CUSTOMIZE", "Customize", "Pick from what you've unlocked. The banner below updates as you choose.")
        k = f"kc_myth_look_{user_id}_"
        owned = sorted(cid for cid, n in self.cards.items() if to_int(n) > 0)

        def pick(label, catalog, field_name, text_key="name"):
            opts = [o for o in catalog if myth_unlocked(o, self.stats)]
            ids = [o["id"] for o in opts]
            cur = self.look.get(field_name) if self.look.get(field_name) in ids else ids[0]
            names = {o["id"]: o[text_key] for o in opts}
            return st.selectbox(label, ids, index=ids.index(cur), format_func=lambda x: names[x], key=k + field_name)

        c1, c2, c3 = st.columns(3)
        with c1:
            title = pick("Title", MYTH_TITLES, "title")
            banner = pick("Banner", MYTH_BANNERS, "banner")
        with c2:
            frame = pick("Frame", MYTH_FRAMES, "frame")
            color = pick("Name colour", MYTH_NAME_COLORS, "nameColor")
        with c3:
            motto = pick("Motto", MYTH_MOTTOS, "motto", "text")
            el_cur = self.look.get("element") if self.look.get("element") in MYTH_ELEMENTS else MYTH_ELEMENTS[0]
            element = st.selectbox("Favourite element", list(MYTH_ELEMENTS), index=list(MYTH_ELEMENTS).index(el_cur), key=k + "element")
        look = {"title": title, "banner": banner, "frame": frame, "nameColor": color, "motto": motto, "element": element}
        st.html(self._preview(look, display_name))

        sub_head("EMBLEM & SHOWCASE · CARDS YOU OWN")
        label = lambda cid: (game.cards[cid].name + f" · {cid}") if cid in game.cards else (cid or "None")
        opts = [""] + owned
        cur_em = str(self.look.get("emblem") or "")
        show = self.look.get("showcase") if isinstance(self.look.get("showcase"), list) else []
        s_cols = st.columns(4)
        with s_cols[0]:
            emblem = st.selectbox("Emblem", opts, index=opts.index(cur_em) if cur_em in opts else 0,
                                  format_func=lambda x: label(x) if x else "None", key=k + "emblem")
        showcase = []
        for i in range(3):
            cur = show[i] if i < len(show) and isinstance(show[i], str) and show[i] in opts else ""
            with s_cols[i + 1]:
                showcase.append(st.selectbox(f"Showcase {i + 1}", opts, index=opts.index(cur),
                                             format_func=lambda x: label(x) if x else "Empty", key=k + f"show{i}"))
        picked = [c for c in [emblem, *showcase] if c]
        if picked:
            st.html('<div class="kc kc-cardgrid" style="grid-template-columns:repeat(auto-fill,minmax(120px,160px))">'
                    + "".join(_card_tile(game.cards.get(c), c, to_int(self.cards.get(c)), game) for c in picked) + "</div>")

        if st.button("SAVE LOOK TO ROBLOX", key="kc_save_myth_look", disabled=is_demo):
            ok, msg, _ = save_myth_player_edits(user_id, {**look, "emblem": emblem or None, "showcase": [x or False for x in showcase]})
            (st.toast if ok else st.error)(msg)
            if ok:
                st.rerun()
        if is_demo:
            st.caption("Demo profile: saving needs a Roblox sign-in.")

        locked = [(cat_name, o) for cat_name, cat in (("Title", MYTH_TITLES), ("Banner", MYTH_BANNERS), ("Frame", MYTH_FRAMES),
                                                     ("Motto", MYTH_MOTTOS), ("Name colour", MYTH_NAME_COLORS))
                  for o in cat if not myth_unlocked(o, self.stats)]
        if locked:
            sub_head(f"STILL LOCKED · {len(locked)}")
            st.html('<div class="kc">' + "".join(
                f'<div class="kc-lock"><span>🔒 <b>{esc(o.get("name") or o.get("text"))}</b> · {esc(cat_name)}</span><span>{esc(myth_need_text(o))}</span></div>'
                for cat_name, o in locked) + "</div>")

    def render_settings(self, game, user_id, is_demo, **_):
        section_head("SETTINGS", "Settings", "Sound levels for the game.")
        k = f"kc_myth_set_{user_id}_"
        sfx = st.slider("Effects", 0.0, 1.0, float(self.settings.get("sfx", 1.0)), 0.05, key=k + "sfx")
        music = st.slider("Music", 0.0, 1.0, float(self.settings.get("music", 0.7)), 0.05, key=k + "music")
        muted = st.toggle("Mute everything", value=bool(self.settings.get("muted", False)), key=k + "muted")
        if st.button("SAVE SETTINGS TO ROBLOX", key="kc_save_myth_settings", disabled=is_demo):
            ok, msg, _ = save_myth_player_edits(user_id, {}, {"sfx": sfx, "music": music, "muted": muted})
            (st.toast if ok else st.error)(msg)
            if ok:
                st.rerun()
        if is_demo:
            st.caption("Demo profile: saving needs a Roblox sign-in.")
