"""Site header: the Kessoku logo (Home), and one tab per game."""
import re
from collections.abc import Sequence
from typing import Any, NamedTuple

import streamlit as st


class Game(NamedTuple):
    page: str
    label: str
    genre: str
    icon: str
    accent: str


# Accents match each game's hero and home card.
GAMES: tuple[Game, ...] = (
    Game("Revenants", "REVENANTS", "5v5 tactical shooter", ":material/my_location:", "#F45338"),
    Game("Heist City", "HEIST CITY", "Open-city crime", ":material/directions_car:", "#FFB84D"),
    Game("Aura TCG", "AURA! TCG", "Trading card game", ":material/bolt:", "#F43F5E"),
    Game("Myths & Legends", "MYTHS & LEGENDS TCG", "Tactical card game", ":material/shield:", "#F59E0B"),
)
HOME = "Home"
HOME_ACCENT = "#F45338"
NAV_KEY = "main-nav-primary"
LABELS = {game.page: game.label for game in GAMES}
ACCENTS = {game.page: game.accent for game in GAMES}

# Narrower than this, the tabs stack the icon above the name and drop the genre line.
COMPACT_MAX = 1240
# Narrower than this, the logo and account button lose their text.
LOGO_ONLY_MAX = 860
# Narrower than this, use smaller labels for phone screens.
ICONS_ONLY_MAX = 560

HEADER_CSS = """
<style>
/* Streamlit wraps the container in a box of its own height, so the wrapper is what sticks. */
[data-testid="stLayoutWrapper"]:has(> .st-key-site-header), .st-key-site-header:not([data-testid="stLayoutWrapper"] > *) {
 position:sticky; top:.45rem; z-index:999;
}
.st-key-site-header {
 container:site-header / inline-size; margin-bottom:.9rem;
 padding:8px 10px; border:1px solid rgba(255,255,255,.1); border-radius:18px;
 background:rgba(12,16,22,.86); backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
 box-shadow:inset 0 -2px 0 var(--nav-accent), 0 12px 34px rgba(0,0,0,.32);
}
/* Each keyed container sits in a Streamlit layout wrapper: the wrappers are the flex items. */
.st-key-site-header .st-key-header-row {gap:8px !important; flex-wrap:nowrap !important; row-gap:6px !important; align-items:center !important;}
.st-key-header-row > :has(> .st-key-header-brand-col) {flex:0 0 auto !important; width:auto !important; min-width:0 !important;}
.st-key-header-row > :has(> .st-key-header-tabs-col) {flex:1 1 0 !important; width:auto !important; min-width:0 !important;}
.st-key-header-row > :has(> .st-key-header-actions-col) {flex:0 0 auto !important; width:auto !important; min-width:0 !important;}
.st-key-site-header .st-key-header-actions-col {gap:8px !important; flex-wrap:nowrap !important; align-items:center !important;}
.st-key-header-actions-col button, .st-key-header-actions-col a {white-space:nowrap; min-height:46px !important;}
.st-key-header-actions-col .st-key-profile-menu [data-testid="stPopoverButton"] {min-height:50px !important; max-width:240px;}

/* Logo: the Home button */
.st-key-nav-home button {
 min-height:52px !important; padding:4px 12px 4px 4px !important; justify-content:flex-start !important;
 border:1px solid transparent !important; border-radius:13px !important; background:transparent !important;
 box-shadow:none !important; transform:none !important; gap:0 !important;
}
.st-key-nav-home button::before {
 content:""; width:42px; height:42px; flex:0 0 42px; margin-right:11px; border-radius:11px;
 background:#F45338 var(--k-logo) center/cover no-repeat;
 box-shadow:0 0 0 1px rgba(255,255,255,.16), 0 6px 18px rgba(244,83,56,.3);
}
.st-key-nav-home button p {
 text-align:left; font-size:.86rem !important; letter-spacing:.2em !important; font-weight:900 !important;
 color:#F5F3EE !important; white-space:nowrap; line-height:1.15;
}
.st-key-nav-home button p::after {
 content:"Est. 2022"; display:block; margin-top:3px;
 font-size:.6rem; letter-spacing:.12em; font-weight:600; color:#8E97A5; text-transform:uppercase;
}
.st-key-nav-home button:hover {background:rgba(255,255,255,.05) !important; border-color:rgba(255,255,255,.1) !important;}
.st-key-nav-home button[kind="primary"] {border-color:rgba(244,83,56,.45) !important; background:rgba(244,83,56,.08) !important;}

/* Game tabs */
.st-key-game-tabs {gap:6px !important; flex-wrap:nowrap !important;}
.st-key-game-tabs > div {flex:1 1 0 !important; min-width:0 !important; width:auto !important;}
.st-key-game-tabs .stButton > button {
 min-height:56px !important; padding:8px 12px !important; justify-content:flex-start !important; gap:10px !important;
 border:1px solid transparent !important; border-radius:12px !important; background:transparent !important;
 color:#c9d0db !important; box-shadow:none !important; transform:none !important;
 transition:background .16s ease,border-color .16s ease,color .16s ease !important;
}
.st-key-game-tabs .stButton > button [data-testid="stIconMaterial"] {font-size:24px !important; color:var(--tab-accent) !important; flex:none;}
.st-key-game-tabs .stButton > button p {
 text-align:left; color:#E8ECF2 !important; font-size:15px !important; font-weight:750 !important;
 font-family:"Source Sans", sans-serif !important; letter-spacing:-.055em !important; line-height:1.15; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
}
.st-key-game-tabs .stButton > button p::after {
 content:var(--tab-genre); display:block; margin-top:3px; font-size:11.5px; font-weight:600;
 font-family:"Source Sans", sans-serif; letter-spacing:.02em; color:#8792A2;
}
.st-key-game-tabs .stButton > button:hover {background:#1b222c !important; border-color:#323c4a !important;}
.st-key-game-tabs .stButton > button[kind="primary"] {
 background:color-mix(in srgb, var(--tab-accent) 17%, #11161e) !important;
 border-color:var(--tab-accent) !important;
 box-shadow:inset 0 -3px 0 var(--tab-accent) !important;
}
.st-key-game-tabs .stButton > button[kind="primary"] p {color:#fff !important;}
.st-key-game-tabs .stButton > button[kind="primary"] p::after {color:color-mix(in srgb, var(--tab-accent) 55%, #ffffff);}
.st-key-site-header button:focus-visible {outline:3px solid #ffbd9c !important; outline-offset:2px;}

/* One row at every width: logo, the four games, account button. Tabs shrink to fit. */
@container site-header (max-width:__COMPACT_MAX__px) {
 .st-key-game-tabs .stButton > button {min-height:54px !important; padding:5px 3px !important; justify-content:center !important;}
 .st-key-game-tabs .stButton > button > div > span {flex-direction:column !important; gap:2px !important; align-items:center !important;}
 .st-key-game-tabs .stButton > button [data-testid="stIconMaterial"] {font-size:21px !important; margin:0 !important;}
 .st-key-game-tabs .stButton > button p {text-align:center; font-size:12.5px !important; white-space:normal;}
 .st-key-game-tabs .stButton > button p::after {display:none;}
 .st-key-nav-home button p::after {display:none;}
 .st-key-nav-home button p {font-size:.72rem !important; letter-spacing:.1em !important;}
}
/* Narrow: the logo stands alone and the account button keeps only its icon. */
@container site-header (max-width:__LOGO_ONLY_MAX__px) {
 .st-key-nav-home button p {display:none;}
 .st-key-nav-home button {padding:3px !important; min-height:44px !important;}
 .st-key-nav-home button::before {width:36px; height:36px; flex-basis:36px; margin-right:0;}
 .st-key-header-actions-col button, .st-key-header-actions-col a {padding:6px 9px !important; min-height:42px !important;}
 .st-key-roblox-login [data-testid="stPopoverButton"] p {display:none;}
 .st-key-roblox-login [data-testid="stPopoverButton"]::before {margin-right:0 !important;}
 .st-key-header-actions-col .st-key-profile-menu [data-testid="stPopoverButton"] p {display:none;}
}
/* Phones: keep game names visible beneath their icons. */
@container site-header (max-width:__ICONS_ONLY_MAX__px) {
 .st-key-site-header .st-key-header-row, .st-key-game-tabs {gap:3px !important;}
 .st-key-game-tabs .stButton > button {min-height:44px !important; min-width:0 !important;}
 .st-key-game-tabs .stButton > button p {font-size:9px !important; line-height:1.05; overflow-wrap:anywhere;}
}
@media (max-width:640px) {
 [data-testid="stLayoutWrapper"]:has(> .st-key-site-header) {top:.3rem;}
 .st-key-site-header {padding:6px 8px;}
}
</style>
""".replace("__COMPACT_MAX__", str(COMPACT_MAX)).replace("__LOGO_ONLY_MAX__", str(LOGO_ONLY_MAX)).replace("__ICONS_ONLY_MAX__", str(ICONS_ONLY_MAX))


def _key(surface: str, page: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", page.lower()).strip("-")
    return f"{NAV_KEY}_{surface}_{slug}"


def _choose(page: str) -> None:
    st.query_params["view"] = page
    st.query_params.pop("preview", None)


def header_css(current: str, logo_uri: str) -> str:
    """CSS for the header, with the current game's accent and each tab's genre line."""
    accent = ACCENTS.get(current, HOME_ACCENT)
    tab_rules = "".join(
        f".st-key-site-header .st-key-{_key('desktop', game.page)} button"
        f'{{--tab-accent:{game.accent};--tab-genre:"{game.genre}";}}'
        for game in GAMES
    )
    logo = f'url("{logo_uri}")' if logo_uri else "none"
    root = f":root{{--nav-accent:{accent};--k-logo:{logo};}}"
    return HEADER_CSS.replace("</style>", f"{root}{tab_rules}</style>")


def render_home_button(current: str) -> None:
    st.button(
        "KESSOKU GAMES",
        key="nav-home",
        help="Home",
        type="primary" if current == HOME else "secondary",
        on_click=_choose,
        args=(HOME,),
    )


def _tab(game: Game, current: str, surface: str, *, icon: bool) -> None:
    st.button(
        game.label,
        key=_key(surface, game.page),
        icon=game.icon if icon else None,
        type="primary" if game.page == current else "secondary",
        width="stretch",
        on_click=_choose,
        args=(game.page,),
    )


def render_game_tabs(current: str) -> None:
    with st.container(key="game-tabs", horizontal=True, wrap=False, gap="small"):
        for game in GAMES:
            _tab(game, current, "desktop", icon=True)
