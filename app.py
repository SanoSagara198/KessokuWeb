from __future__ import annotations

import base64
import json
import random
import re
import html
from urllib.parse import urlparse
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from kessoku_site.aura_tcg import get_aura_stats, render_aura_tcg
from kessoku_site.expansion_preview import render_preview_teaser, render_preview_page
from kessoku_site.auth import (
    get_roblox_auth_url,
    handle_oauth_flow,
    login_button,
    logout_user,
    persistent_login_enabled,
    restore_return_page,
    return_page_script,
    sync_persistent_session,
)
from kessoku_site.companion import render_player_companion, render_tcg_companion
from kessoku_site.heist_companion import render_heist_companion
from kessoku_site.companion_copy import render_companion_benefits, render_companion_overview
from kessoku_site.sections import heading, section
from kessoku_site.heist_city_tour import render_heist_city_tour
from kessoku_site.heist_dojo import render_heist_dojo, render_heist_street_work
from kessoku_site.learn import anchor as learn_anchor, render_learn_to_play
from kessoku_site.navigation import GAMES, header_css, render_game_tabs, render_home_button
from kessoku_site.myth_tcg import CIV_THEME, get_civ_pack_uri, load_myth_cards, render_myth_tcg_viewer
from kessoku_site.myth_history import render_learn_history
from kessoku_site.aura_world import render_world_intro, render_world_regions
from kessoku_site.roblox_api import authored_weapons, load_live_catalogs
from kessoku_site.seo import (
    ROBLOX_COMMUNITY_URL,
    get_page_seo,
    inject_seo_head,
    resolve_route,
    route_href,
)
from kessoku_site.studio_gadgets import (
    render_heist_factions_and_playstyles,
    render_revenants_armory_and_loadouts,
    render_revenants_mechanics_visualizer,
    render_revenants_operators_gadget,
)
from kessoku_site.theme import get_theme_css
from kessoku_site.vehicles import SHOWROOM_COUNT, render_heist_vehicle_showroom

ROOT = Path(__file__).parent
LOGO_PATH = ROOT / "assets" / "kessoku_logo.png"
LABELS_TITLE = {"Revenants": "Revenants", "Heist City": "Heist City", "Aura TCG": "Aura! TCG", "Myths & Legends": "Myths & Legends TCG"}

_INITIAL_ROUTE = resolve_route(st.query_params.get("view"))
_INITIAL_SEO = get_page_seo(_INITIAL_ROUTE)

st.set_page_config(
    page_title=_INITIAL_SEO.title,
    page_icon=str(LOGO_PATH) if LOGO_PATH.is_file() else "K",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={"About": "Kessoku Games — Roblox Games (Revenants, Heist City, Aura! TCG & Myths & Legends TCG)."},
)

handle_oauth_flow()
sync_persistent_session()
restore_return_page()

if "theme" not in st.session_state:
    st.session_state.theme = "coral"

st.markdown(get_theme_css(st.session_state.theme), unsafe_allow_html=True)


def _html(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _logo_data_uri() -> str:
    if LOGO_PATH.is_file():
        b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return ""


def _render_topbar(current_view: str) -> None:
    """One sticky header: logo (Home), game tabs, and the account buttons."""
    st.html('<style>[data-testid="stHeader"] {pointer-events:none}</style>' + header_css(current_view, _logo_data_uri()))
    with st.container(key="site-header"):
        with st.container(key="header-row", horizontal=True, wrap=False, vertical_alignment="center", gap="small"):
            with st.container(key="header-brand-col", width="content"):
                render_home_button(current_view)
            with st.container(key="header-tabs-col"):
                render_game_tabs(current_view)
            with st.container(key="header-actions-col", width="content", horizontal=True, wrap=False, vertical_alignment="center", gap="small"):
                _render_account_buttons()


ACCOUNT_MENU_KEY = "account_menu"
ACCOUNT_MENU_CSS = """
<style>
[data-testid="stPopoverBody"]:has([class*="st-key-acct-"]) {
  width:min(340px, calc(100vw - 24px)); padding:16px; border-radius:18px;
  border:1px solid rgba(255,255,255,.12); background:#12161d; box-shadow:0 24px 60px rgba(0,0,0,.55);
}
#companion {scroll-margin-top:96px;}
.k-acct-title {font-size:1.05rem; font-weight:900; color:#F5F3EE; line-height:1.3;}
.k-acct-text {font-size:.82rem; color:#9AA4B2; line-height:1.45; margin-top:6px;}
.k-acct-legal, .k-acct-legal a {font-size:.72rem; color:#8792A2;}
.k-acct-id {display:flex; align-items:center; gap:12px; padding-bottom:12px; border-bottom:1px solid rgba(255,255,255,.1);}
.k-acct-id img, .k-acct-id i {width:52px; height:52px; flex:none; border-radius:50%; background:#373943;}
.k-acct-id div {min-width:0;}
.k-acct-id b, .k-acct-id span {display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
.k-acct-id b {font-size:1rem; color:#F5F3EE;}
.k-acct-id span {font-size:.78rem; color:#9AA4B2;}
.k-acct-label {font-size:.66rem; letter-spacing:.16em; font-weight:900; color:#8792A2;}
.st-key-acct-links {gap:4px !important;}
.st-key-acct-links button {
  justify-content:flex-start !important; min-height:42px !important; border-radius:10px !important;
  border:1px solid transparent !important; background:transparent !important;
}
.st-key-acct-links button > div {justify-content:flex-start !important;}
.st-key-acct-links button:hover {background:#1b222c !important; border-color:#323c4a !important;}
.st-key-acct-links button[kind="primary"] {background:#1b222c !important; border-color:var(--nav-accent) !important;}
.st-key-acct-links button p {color:#E8ECF2 !important;}
.st-key-acct-guest [data-testid="stLinkButton"] a, .st-key-login_header button {min-height:46px; border-radius:12px; background:#F45338 !important; border-color:#F45338 !important;}
.st-key-acct-guest [data-testid="stLinkButton"] a p, .st-key-login_header button p {color:#0B0E12; font-weight:900;}
.st-key-roblox-login [data-testid="stPopoverButton"] {min-height:46px;}
.st-key-roblox-login [data-testid="stPopoverButton"]::before {
  content:""; width:15px; height:15px; flex:none; margin-right:9px; background:currentColor; transform:rotate(15deg);
  mask:linear-gradient(#000 0 0) center/5px 5px no-repeat,linear-gradient(#000 0 0); mask-composite:exclude;
}
</style>
"""


def _open_companion(route: str) -> None:
    """Go to a game's Companion without a page reload, which would drop the sign-in."""
    st.query_params["view"] = route
    st.query_params.pop("preview", None)
    st.session_state["_jump_companion"] = True
    st.session_state[ACCOUNT_MENU_KEY] = False


def _render_account_buttons() -> None:
    st.html(ACCOUNT_MENU_CSS)
    user = st.session_state.get("roblox_user")
    current_view = route_from_query()
    if not user:
        persistent = persistent_login_enabled()
        auth_url = "" if persistent else get_roblox_auth_url(return_view=current_view)
        if not (persistent or auth_url):
            return
        note = (
            "You stay signed in on this browser for 30 days, until you sign out."
            if persistent
            else "Roblox opens in a new tab and brings you back to this page."
        )
        with st.container(key="roblox-login"):
            with st.popover("Log in with Roblox", width="stretch", key=ACCOUNT_MENU_KEY, on_change="rerun"):
                with st.container(key="acct-guest"):
                    st.html(
                        '<div class="k-acct-title">Log in using your Roblox Account</div>'
                        '<div class="k-acct-text">See your progress, matches and collection in every Kessoku game. '
                        f"You sign in on Roblox, so we never see your password. {note}</div>"
                    )
                    if persistent:
                        login_button("Continue with Roblox", "login_header")
                    else:
                        st.link_button("Continue with Roblox", auth_url, width="stretch")
                    st.html(
                        f'<div class="k-acct-legal">By signing in you accept our '
                        f'<a href="{route_href("Terms")}" target="_blank">Terms of Use</a> and '
                        f'<a href="{route_href("Privacy")}" target="_blank">Privacy Policy</a>.</div>'
                    )
        return

    username = str(user.get("username") or "Robloxian")
    display_name = str(user.get("display_name") or username)
    avatar_url = str(user.get("avatar_url") or "")
    parsed_avatar = urlparse(avatar_url)
    if parsed_avatar.scheme != "https" or not parsed_avatar.netloc:
        avatar_url = ""
    avatar_background = f"url({json.dumps(avatar_url)})" if avatar_url else "none"
    st.html(f"""
    <style>
    .st-key-profile-menu [data-testid="stPopoverButton"] {{
      min-height:50px; border:1px solid rgba(255,255,255,.14); border-radius:14px;
      background:#181a20; padding:6px 10px; color:#f5f3ee;
    }}
    .st-key-profile-menu [data-testid="stPopoverButton"]:hover {{background:#22242b; border-color:rgba(255,120,80,.65);}}
    .st-key-profile-menu [data-testid="stPopoverButton"]::before {{
      content:""; width:34px; height:34px; flex:0 0 34px; border-radius:50%; margin-right:8px;
      background:#373943 {avatar_background} center / cover no-repeat;
    }}
    .st-key-profile-menu [data-testid="stPopoverButton"] p {{
      overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:14px; font-weight:700;
    }}
    </style>
    """)
    with st.container(key="profile-menu"):
        with st.popover(display_name, width="stretch", key=ACCOUNT_MENU_KEY, on_change="rerun"):
            with st.container(key="acct-user"):
                image = f'<img src="{html.escape(avatar_url, quote=True)}" alt="">' if avatar_url else "<i></i>"
                kind = "Test profile" if user.get("is_demo") else "Signed in with Roblox"
                st.html(
                    f'<div class="k-acct-id">{image}<div><b>{html.escape(display_name)}</b>'
                    f"<span>@{html.escape(username)}</span><span>{kind}</span></div></div>"
                    '<div class="k-acct-label" style="margin-top:12px">YOUR COMPANIONS</div>'
                )
                with st.container(key="acct-links"):
                    for game in GAMES:
                        st.button(
                            LABELS_TITLE[game.page],
                            key=f"acct_go_{game.page}",
                            icon=game.icon,
                            width="stretch",
                            type="primary" if game.page == current_view else "secondary",
                            on_click=_open_companion,
                            args=(game.page,),
                        )
                if st.button("Sign out", key="header_logout", icon=":material/logout:", width="stretch"):
                    logout_user()


def _render_kpis(items: list[tuple[str, str, str, str]]) -> None:
    cards = [
        f'<div class="k-kpi" style="--accent:{color};">'
        f'<div class="k-kpi-val">{val}</div>'
        f'<div class="k-kpi-lbl">{lbl}</div>'
        f'<div class="k-kpi-sub">{sub}</div>'
        f'</div>'
        for val, lbl, sub, color in items
    ]
    st.markdown(f'<div class="k-kpi-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _seo_stats() -> dict[str, int]:
    catalogs = load_live_catalogs()
    rev = catalogs.get("revenants", {})
    hc = catalogs.get("heist_city", {})
    aura = get_aura_stats()
    myth_cards = load_myth_cards()
    myth_civs = sum(1 for civ in CIV_THEME if any(c.get("civ") == civ for c in myth_cards))
    return {
        "rev_operators": len(rev.get("operators", [])),
        "rev_weapons": len(authored_weapons(rev)),
        "hc_vehicles": len(hc.get("vehicles", [])),
        "hc_skills": len(hc.get("skills", [])),
        "hc_martial": len(hc.get("martial_styles", [])),
        "aura_total": int(aura.get("total", 0)),
        "myth_total": len(myth_cards),
        "myth_civs": myth_civs,
    }


def _render_breadcrumbs(current_view: str, label: str) -> None:
    if current_view == "Home":
        return
    st.html(
        f"""
        <nav class="k-breadcrumbs" aria-label="Breadcrumb">
          <a href="{route_href('Home')}" target="_self">Home</a>
          <span class="k-crumb-sep" aria-hidden="true">/</span>
          <span aria-current="page">{html.escape(label)}</span>
        </nav>
        """
    )


def _render_footer(current_view: str = "Home") -> None:
    uri = _logo_data_uri()
    mini_logo = (
        f'<img src="{uri}" class="k-footer-logo" alt="Kessoku Games logo" width="84" height="84"/>'
        if uri
        else ""
    )

    def _nav_link(route: str, text: str) -> str:
        cur = ' aria-current="page"' if current_view == route else ""
        return f'<li><a href="{route_href(route)}" target="_self"{cur}>{html.escape(text)}</a></li>'

    site_links = "".join(
        [
            _nav_link("Revenants", "Revenants"),
            _nav_link("Heist City", "Heist City"),
            _nav_link("Aura TCG", "Aura! TCG"),
            _nav_link("Myths & Legends", "Myths & Legends TCG"),
        ]
    )
    studio_links = _nav_link("Home", "Home") + (
        f'<li><a href="{ROBLOX_COMMUNITY_URL}" target="_blank" rel="noopener">Community</a></li>'
    )
    legal_links = "".join(
        [
            _nav_link("Privacy", "Privacy"),
            _nav_link("Terms", "Terms"),
            '<li><a href="./app/static/sitemap.xml" target="_blank" rel="noopener">Sitemap</a></li>',
        ]
    )
    st.html(
        f"""
        <footer class="k-footer" role="contentinfo">
          <div class="k-footer-brand">
            {mini_logo}
            <div class="k-footer-brand-text">
              <div class="k-footer-brand-row">KESSOKU GAMES</div>
              <ul class="k-footer-links">{studio_links}</ul>
            </div>
          </div>
          <nav aria-label="Kessoku Games worlds">
            <div class="k-footer-col-title">Our Games</div>
            <ul class="k-footer-links">{site_links}</ul>
          </nav>
          <nav aria-label="Policies">
            <div class="k-footer-col-title">Legal</div>
            <ul class="k-footer-links">{legal_links}</ul>
          </nav>
        </footer>
        """
    )


def route_from_query() -> str:
    return resolve_route(st.query_params.get("view"))


def set_route(route: str) -> None:
    st.query_params["view"] = route
    st.query_params.pop("preview", None)
    st.session_state["_nav_sync_target"] = route
    st.rerun()


# ==================== PLAYER COMPANION WIDGETS ====================

def _render_auth_box(game_key: str, accent: str) -> None:
    user = st.session_state.get("roblox_user")
    if user:
        if game_key == "heist_city":
            render_heist_companion(user)
        elif game_key == "aura_tcg":
            render_tcg_companion(user, "aura_tcg", "Aura! TCG", accent)
        elif game_key == "myth_tcg":
            render_tcg_companion(user, "myth_tcg", "Myths & Legends TCG", accent)
        else:
            render_player_companion(user)
        return

    auth_err = st.session_state.get("auth_error")
    if auth_err:
        st.error(auth_err)

    view_for_game = {
        "revenants": "Revenants",
        "heist_city": "Heist City",
        "aura_tcg": "Aura TCG",
        "myth_tcg": "Myths & Legends",
    }.get(game_key, "Home")

    render_companion_benefits(game_key)

    c1, c2 = st.columns([1.45, 0.95], gap="large", vertical_alignment="center")
    with c1:
        st.markdown(
            "**Sign in with Roblox to see your own progress.** You sign in on Roblox, so we never see your password."
        )
    with c2:
        persistent = persistent_login_enabled()
        auth_url = "" if persistent else get_roblox_auth_url(return_view=view_for_game, companion=True)
        if persistent or auth_url:
            if persistent:
                login_button("LOG IN WITH ROBLOX (OAUTH 2.0)", f"login_companion_{game_key}")
            else:
                st.link_button("LOG IN WITH ROBLOX (OAUTH 2.0)", auth_url, width="stretch")
            st.caption(
                f"By signing in you accept our [Terms of Use]({route_href('Terms')}) "
                f"and [Privacy Policy]({route_href('Privacy')})."
            )
        else:
            st.caption("Official Roblox OAuth activates automatically when client credentials are configured.")


# ==================== PAGE: HOME ====================

def home_page() -> None:
    from kessoku_site.asset_picker import operator_image, vehicle_image
    from kessoku_site.aura_tcg import inject_aura_styles, load_cards, render_card_html
    from kessoku_site.myth_tcg import MYTH_CSS, _render_card_html

    catalogs = load_live_catalogs()
    rev = catalogs.get("revenants", {})
    hc = catalogs.get("heist_city", {})
    aura = get_aura_stats()
    myth_cards = load_myth_cards()
    uri = _logo_data_uri()

    logo_block = (
        f'<div style="display:flex;justify-content:center;align-items:center;">'
        f'<img src="{uri}" style="width:min(240px, 60vw);border-radius:36px;box-shadow:0 28px 70px rgba(244,83,56,.38), 0 0 0 2px rgba(255,255,255,.15);" alt="Kessoku Games Logo"/>'
        f'</div>'
        if uri
        else ""
    )

    operator_art = [(operator_image(op["name"]), f"Revenants operator {op['name']}") for op in rev.get("operators", [])]
    # The cathedral stands behind the two cars and hides part of the bus.
    city = "app/static/catalog/heist_city/home_"
    vehicle_art = '<div class="home-game-art home-scene-art">' + "".join(
        f'<img class="{slot}" src="{city}{slot}.webp" alt="{alt}" loading="lazy">'
        for slot, alt in [
            ("cathedral", "Catedral de La Plata in Heist City"),
            ("bus", "Heist City Daewoo bus"),
            ("corolla", "Heist City 2021 Toyota Corolla"),
            ("ferrari", "Heist City Ferrari 458"),
        ]
    ) + "</div>"
    def photo_strip(images):
        return '<div class="home-game-art home-game-photos">' + "".join(
            f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}" loading="lazy">'
            for src, alt in [(image, label) for image, label in images if image][:3]
        ) + "</div>"

    land_ids = ("L-W", "L-U", "L-B", "L-R", "L-G")
    lands = load_cards()
    land_rows = {row["id"]: row for _, row in lands[lands["id"].isin(land_ids)].iterrows()}
    land_art = '<div class="home-game-art home-game-cards home-aura-fan">' + "".join(
        '<div>' + render_card_html(land_rows[cid], False, "home_" + cid, compact=True, show_inspect=False) + '</div>'
        for cid in land_ids if cid in land_rows
    ) + '</div>'

    illustrated = [card for card in myth_cards if card.get("art_file")]
    rare = [card for card in illustrated if str(card.get("rarity", "")).lower() in
            {"mythic", "legend", "legendary", "rare", "epic"}]
    if len(rare) < 4:
        rare = [card for card in illustrated if " MAX" in str(card.get("name", "")).upper()]
    pool = rare if len(rare) >= 4 else illustrated
    chosen = random.Random(2026).sample(pool, min(4, len(pool)))
    myth_art = '<div class="home-game-art home-game-cards home-myth-fan">' + "".join(
        '<div>' + _render_card_html(card, large=False) + '</div>' for card in chosen
    ) + '</div>'
    inject_aura_styles()
    st.markdown(MYTH_CSS, unsafe_allow_html=True)
    st.html("""
    <style>
    [class*="st-key-home-tile-"] {position:relative}
    [class*="st-key-home-tile-"] [data-testid="stElementContainer"]:has(.stButton) {
      position:absolute; inset:0; z-index:5; width:100%; height:100%;
    }
    [class*="st-key-home-tile-"] .stButton {height:100%}
    [class*="st-key-home-tile-"] .stButton button {
      width:100%; height:100%; opacity:0; cursor:pointer;
    }
    [class*="st-key-home-tile-"]:has(button:focus-visible) .k-game-card {
      outline:3px solid #ffb297; outline-offset:3px;
    }
    [class*="st-key-home-tile-"]:hover .k-game-card,
    [class*="st-key-home-tile-"]:has(button:focus-visible) .k-game-card {
      border-color:var(--accent); box-shadow:0 22px 55px rgba(0,0,0,.48),0 0 30px var(--soft);
      transform:translateY(-5px);
    }
    .k-game-card {background:radial-gradient(ellipse at 80% 55%,var(--soft),transparent 60%),#0d1017;
      min-height:390px; display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr);
      align-items:center; gap:12px}
    .k-game-card > .k-game-metrics {grid-column:1 / -1}
    .k-game-card .k-game-title {font-size:clamp(1.6rem,2.5vw,2.6rem)}
    @media(max-width:600px) {
      .k-game-card {grid-template-columns:1fr; gap:0}
      .k-game-card > .k-game-metrics {grid-column:auto}
    }
    .st-key-home-tile-aura .k-game-card {
      font-family:"Chakra Petch","Segoe UI",sans-serif;
    }
    .st-key-home-tile-aura .k-game-title,
    .st-key-home-tile-aura .k-game-copy,
    .st-key-home-tile-aura .k-game-tag {
      font-family:"Chakra Petch","Segoe UI",sans-serif;
    }
    .home-game-art {
      position:relative; width:100%; height:235px; margin:0;
      overflow:visible; display:block; z-index:1; pointer-events:none;
    }
    .home-game-art > * {
      position:absolute; left:50%; bottom:12px; margin:0;
      transform-origin:50% 110%; z-index:var(--fan-z,1);
      transform:translateX(calc(-50% + var(--fan-x,0px)))
                translateY(var(--fan-y,0px)) rotate(var(--fan-angle,0deg));
      transition:transform .35s cubic-bezier(.2,.82,.25,1), filter .35s ease;
      filter:drop-shadow(0 12px 14px rgba(0,0,0,.55));
    }
    .home-game-cards > div {width:36%; max-width:145px}
    .home-game-cards .cr-card, .home-game-cards .aura-card-wrap {width:100%!important; animation:none!important}
    .home-aura-fan > :nth-child(1) {--fan-x:-62%; --fan-y:20px; --fan-angle:-24deg; --fan-z:1}
    .home-aura-fan > :nth-child(2) {--fan-x:-31%; --fan-y:6px; --fan-angle:-12deg; --fan-z:2}
    .home-aura-fan > :nth-child(3) {--fan-x:0%; --fan-y:0px; --fan-angle:0deg; --fan-z:3}
    .home-aura-fan > :nth-child(4) {--fan-x:31%; --fan-y:6px; --fan-angle:12deg; --fan-z:4}
    .home-aura-fan > :nth-child(5) {--fan-x:62%; --fan-y:20px; --fan-angle:24deg; --fan-z:5}
    .home-myth-fan > :nth-child(1) {--fan-x:-48%; --fan-y:15px; --fan-angle:-18deg; --fan-z:1}
    .home-myth-fan > :nth-child(2) {--fan-x:-16%; --fan-y:1px; --fan-angle:-6deg; --fan-z:2}
    .home-myth-fan > :nth-child(3) {--fan-x:16%; --fan-y:1px; --fan-angle:6deg; --fan-z:3}
    .home-myth-fan > :nth-child(4) {--fan-x:48%; --fan-y:15px; --fan-angle:18deg; --fan-z:4}
    .home-game-photos img {width:46%; height:82%; object-fit:contain}
    .home-game-photos > :nth-child(1) {--fan-x:-52%; --fan-y:12px; --fan-z:1}
    .home-game-photos > :nth-child(2) {--fan-x:0%; --fan-y:0px; --fan-z:3}
    .home-game-photos > :nth-child(3) {--fan-x:52%; --fan-y:12px; --fan-z:2}
    /* Back to front: bus, cathedral, then the two cars side by side. */
    /* The scene is one fixed-ratio box; every picture is placed inside it in percentages,
       so it scales as a whole and can never reach the text. Back to front: bus,
       cathedral, Ferrari, Corolla. --fan-x:50% cancels the fan's centring. */
    .home-game-art.home-scene-art {height:auto; aspect-ratio:300/262; max-width:330px; justify-self:center}
    .home-scene-art > img {height:auto; --fan-x:50%}
    .home-scene-art > .bus {left:1%; width:50%; bottom:16%; z-index:1}
    .home-scene-art > .cathedral {left:34%; width:60%; bottom:9%; z-index:2}
    .home-scene-art > .ferrari {left:28%; width:43%; bottom:9%; z-index:3}
    .home-scene-art > .corolla {left:55%; width:42%; bottom:1%; z-index:4}
    .k-game-card.home-scene {grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr)}
    /* Cards too narrow for two columns stack, so art never sits against the copy. */
    [class*="st-key-home-tile-"] {container-type:inline-size}
    @container (max-width:440px) {
      .k-game-card, .k-game-card.home-scene {grid-template-columns:minmax(0,1fr)}
      .k-game-card > .k-game-metrics {grid-column:auto}
    }
    @media(max-width:600px){.k-game-card.home-scene{grid-template-columns:minmax(0,1fr)}}
    [class*="st-key-home-tile-"]:hover .home-game-art > *,
    [class*="st-key-home-tile-"]:has(button:focus-visible) .home-game-art > * {
      transform:translateX(calc(-50% + var(--fan-x,0px)))
                translateY(calc(var(--fan-y,0px) - 18px))
                rotate(calc(var(--fan-angle,0deg) * .65)) scale(1.06);
      filter:drop-shadow(0 20px 20px rgba(0,0,0,.65));
    }
    @media(prefers-reduced-motion:reduce) {
      .home-game-art > *, .k-game-card {transition:none!important}
      [class*="st-key-home-tile-"]:hover .home-game-art > *,
      [class*="st-key-home-tile-"]:has(button:focus-visible) .home-game-art > * {
        transform:translateX(calc(-50% + var(--fan-x,0px)))
                  translateY(var(--fan-y,0px)) rotate(var(--fan-angle,0deg));
      }
    }
    @media(max-width:600px){.home-game-art{height:175px}.home-game-cards > div{width:32%}}
    [data-testid="stMain"] :is(.k-sec-head,.k-hero,.kcc-grid,.kcc-steps,.k-accent-card,.k-footer),
    [data-testid="stMain"] :is(.k-sec-head,.k-hero,.kcc-grid,.kcc-steps,.k-accent-card,.k-footer) * {
      font-family:"Source Sans",sans-serif !important;
    }
    @media(max-width:980px),(orientation:portrait){.home-hero .home-logo{order:-1}}
    @media(max-width:640px){.home-hero .k-display{font-size:7.6vw !important}}
    </style>
    """)
    _html(
        f"""
        <div class="k-hero home-hero" style="--hero-accent:#F45338;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">KESSOKU GAMES</div>
            <h1 class="k-display">WE BUILD THE GAMES<br>WE WANT TO PLAY</h1>
            <p class="k-lede">Only on Roblox.</p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>3</strong> ACTIVE WORLDS</span>
              <span class="k-badge"><strong>KESSOKU</strong> COMPANION</span>
              <span class="k-badge"><strong>MOBILE &bull; PC &bull; CONSOLE &bull; VR</strong></span>
            </div>
            <div class="k-learn-row k-home-play">
              <a class="k-community-cta" href="https://www.roblox.com/communities/35351759/Kessoku-Games" target="_blank" rel="noopener">JOIN THE KESSOKU COMMUNITY ON ROBLOX ↗</a>
            </div>
          </div>
          <div class="home-logo">{logo_block}</div>
        </div>
        """
    )

    # 4-GAME PORTFOLIO (2x2 BIG VISUAL CARDS)
    heading("", "OUR GAMES")

    r1_c1, r1_c2 = st.columns(2, gap="medium")
    with r1_c1, st.container(key="home-tile-rev"):
        _html(
            f"""
            <div class="k-game-card" style="--accent:#F45338;--soft:rgba(244,83,56,.14);">
              <div class="k-game-orb"></div>
              <div>
                <div class="k-game-top">
                  <span>5V5 TACTICAL SHOOTER</span>
                  <span class="k-status-pill">PLAYABLE ALPHA</span>
                </div>
                <h3 class="k-game-title">REVENANTS</h3>
                <div class="k-game-tag">Accessible controls. Competitive depth.</div>
                <p class="k-game-copy">4-minute 5v5 top-down battles, directional firing cone, 3 adaptive loadouts, physics cover, 10-floor Zombie Descent, and Kessoku Companion live sync.</p>
              </div>
              {photo_strip(operator_art)}
              <div class="k-game-metrics">
                <span class="k-chip">5v5 PVP</span>
                <span class="k-chip">15 OPERATORS</span>
                <span class="k-chip">{len(authored_weapons(rev))} WEAPONS</span>
                <span class="k-chip">KESSOKU COMPANION</span>
              </div>
            </div>
            """
        )
        if st.button("Open Revenants", key="home_tile_rev", width="stretch"):
            set_route("Revenants")

    with r1_c2, st.container(key="home-tile-heist"):
        _html(
            f"""
            <div class="k-game-card home-scene" style="--accent:#FFB84D;--soft:rgba(255,184,77,.14);">
              <div class="k-game-orb"></div>
              <div>
                <div class="k-game-top">
                  <span>SYSTEMIC OPEN WORLD</span>
                  <span class="k-status-pill">UNDER DEVELOPMENT</span>
                </div>
                <h3 class="k-game-title">HEIST CITY</h3>
                <div class="k-game-tag">Every street takes a side.</div>
                <p class="k-game-copy">Drive {SHOWROOM_COUNT} vehicles, master 6 martial arts disciplines, specialize across 24 skills, and run jobs for Dark Eye, Blindsight, or Obsessives.</p>
              </div>
              {vehicle_art}
              <div class="k-game-metrics">
                <span class="k-chip">{SHOWROOM_COUNT} VEHICLES</span>
                <span class="k-chip">3 FACTIONS</span>
                <span class="k-chip">6 MARTIAL ARTS</span>
                <span class="k-chip">24 SKILLS</span>
              </div>
            </div>
            """
        )
        if st.button("Open Heist City", key="home_tile_heist", width="stretch"):
            set_route("Heist City")

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    r2_c1, r2_c2 = st.columns(2, gap="medium")
    with r2_c1, st.container(key="home-tile-aura"):
        _html(
            f"""
            <div class="k-game-card" style="--accent:#F43F5E;--soft:rgba(244,63,94,.14);">
              <div class="k-game-orb"></div>
              <div>
                <div class="k-game-top">
                  <span>COMIC TRADING CARD GAME</span>
                  <span class="k-status-pill">PLAYABLE ALPHA</span>
                </div>
                <h3 class="k-game-title">AURA! TCG</h3>
                <div class="k-game-tag">Every draw shifts momentum.</div>
                <p class="k-game-copy">Build 40–200 card decks across {aura['total']:,} cards across Alpha, Beta, Delta, Chi, Psi, and Omega with Energy curves, opening-hand testing, and Roblox Luau export.</p>
              </div>
              {land_art}
              <div class="k-game-metrics">
                <span class="k-chip">{aura['total']:,} FULL-ART CARDS</span>
                <span class="k-chip">5 ENERGY COLORS</span>
                <span class="k-chip">DECK EDITOR</span>
                <span class="k-chip">HAND SIM</span>
              </div>
            </div>
            """
        )
        if st.button("Open Aura TCG", key="home_tile_aura", width="stretch"):
            set_route("Aura TCG")

    with r2_c2, st.container(key="home-tile-myth"):
        _html(
            f"""
            <div class="k-game-card" style="--accent:#F59E0B;--soft:rgba(245,158,11,.14);">
              <div class="k-game-orb"></div>
              <div>
                <div class="k-game-top">
                  <span>MYTHOLOGICAL CARD BATTLER</span>
                  <span class="k-status-pill">PLAYABLE ALPHA</span>
                </div>
                <h3 class="k-game-title">MYTHS &amp; LEGENDS TCG</h3>
                <div class="k-game-tag">Sixteen civilizations. One tactical arena.</div>
                <p class="k-game-copy">Fast 20-card tactical duels: {len(myth_cards):,} cards from Greece, Rome, Persia and Mesopotamia, with 18 attack types, evolutions, and Unique Relics.</p>
              </div>
              {myth_art}
              <div class="k-game-metrics">
                <span class="k-chip">{len(myth_cards):,} CARDS</span>
                <span class="k-chip">4 CIVILIZATIONS</span>
                <span class="k-chip">20-CARD DECKS</span>
                <span class="k-chip">FIRST TO 3 PTS</span>
              </div>
            </div>
            """
        )
        if st.button("Open Myths & Legends TCG", key="home_tile_myth", width="stretch"):
            set_route("Myths & Legends")

    # KESSOKU COMPANION SPOTLIGHT ON HOME
    heading("CONNECTED EXPERIENCE", "Kessoku Companion", "Your games, between sessions: check your progress and get set up from your phone or computer.")
    render_companion_overview()

    # Studio Principles
    heading("KESSOKU GAMES", "What You Can Expect", "Four things we care about in every game we make, since 2022.")

    t1, t2, t3, t4 = st.columns(4, gap="medium")
    studio_cards = [
        ("#F45338", "BUILT TO LAST", "Your Progress Matters", "We build the multiplayer and saving behind each game ourselves, so what you earn stays yours to play with."),
        ("#FFB84D", "MADE TO BE PLAYED", "Easy to Start, Deep to Master", "Clear rules from your first match, with plenty of room to get better. We keep tuning balance through playtests."),
        ("#34D399", "FAIR PLAY", "Earned by Playing", "No rarity power locks. Every operator, weapon, and upgrade is earnable through gameplay."),
        ("#38BDF8", "RESPECT", "Skill Comes First", "Stylized action that is easy to read, and competition designed to reward how you play."),
    ]
    for col, (c_hex, kicker, title, desc) in zip((t1, t2, t3, t4), studio_cards):
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{c_hex};">
                  <div style="font-size:10px;font-weight:900;letter-spacing:.14em;color:{c_hex};">{kicker}</div>
                  <h3 style="margin:6px 0 6px;font-size:22px;font-weight:950;color:#F5F3EE;">{title}</h3>
                  <p style="margin:0;font-size:12px;color:#9AA4B2;line-height:1.5;">{desc}</p>
                </div>
                """
            )

    # Community Section
    _html(
        """
        <div class="k-hero" style="--hero-accent:#38BDF8;padding:26px 28px;margin-top:28px;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">KESSOKU GAMES &bull; ROBLOX COMMUNITY</div>
            <h3 style="margin:8px 0 10px;font-size:28px;font-weight:950;color:#F5F3EE;">Join the Kessoku Games Community</h3>
            <p class="k-lede" style="margin-bottom:0;">
              Every playtest, balance suggestion, decklist, and bug report helps us build better games. Join our official Roblox group to stay connected, share feedback, and be part of what comes next.
            </p>
          </div>
          <div style="display:flex;align-items:center;justify-content:flex-end;">
            <a href="https://www.roblox.com/communities/35351759/Kessoku-Games" target="_blank" rel="noopener" style="display:inline-block;text-align:center;padding:14px 24px;border-radius:12px;background:#38BDF8;color:#0B0E12;font-weight:950;font-size:13px;letter-spacing:.08em;text-decoration:none;white-space:nowrap;">
              JOIN ROBLOX COMMUNITY ↗
            </a>
          </div>
        </div>
        """
    )


# ==================== PAGE: REVENANTS ====================

def _choose_revenants_squad(names: list[str], size: int = 5) -> list[str]:
    """Pick a random squad on page entry and keep it stable during widget reruns."""
    key = "_rev_hero_squad"
    squad = st.session_state.get(key) or []
    entering = st.session_state.get("_hero_art_active_view") != "Revenants"
    if entering or len(squad) != min(size, len(names)) or any(name not in names for name in squad):
        st.session_state[key] = random.sample(names, min(size, len(names)))
    st.session_state["_hero_art_active_view"] = "Revenants"
    return st.session_state[key]


_REV_HERO_CSS = """
<style>
.rev-hero { grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); gap:1.5rem; min-height:0; }
.rev-hero .rev-copy { position:relative; z-index:3; max-width:660px; }
.rev-hero .k-hero-bar { flex-wrap:wrap; }
/* One line on landscape screens; the mode tag drops below the name on vertical ones. */
.rev-title { white-space:nowrap; }
.rev-tags { white-space:nowrap; font-size:.5em; margin-left:.1em; }
.rev-mode { color:#F45338; letter-spacing:-.03em; }
.rev-tags .rev-mode + .rev-mode { margin-left:.15em; }
.rev-status {
  padding:.28rem .62rem; border-radius:99px; background:#F45338; color:#0B0E12;
  font-size:.62rem; letter-spacing:.1em;
}
.rev-cta {
  display:inline-block; margin-top:1.45rem; padding:13px 26px; border-radius:14px;
  background:linear-gradient(90deg,#F45338,#FF8A4C); color:#0B0E12 !important;
  font-weight:950; font-size:13px; letter-spacing:.12em; text-decoration:none;
  box-shadow:0 12px 30px rgba(244,83,56,.42);
  transition:transform .18s ease, box-shadow .18s ease;
}
.rev-cta:hover, .rev-cta:focus-visible {
  transform:translateY(-2px); box-shadow:0 18px 40px rgba(244,83,56,.6);
}
.rev-squad {
  --pad:clamp(2rem,4.2vw,3.8rem);
  --w:clamp(130px,15vw,230px);
  position:relative; align-self:stretch; min-height:400px;
  margin:calc(-1 * var(--pad)) 0 calc(-1 * var(--pad)) 2.5rem;
}
.rev-squad:before {
  content:""; position:absolute; left:50%; bottom:70px; width:min(560px,110%); height:420px;
  transform:translateX(-50%); z-index:0; pointer-events:none;
  background:radial-gradient(ellipse at 50% 60%, rgba(244,83,56,.42), rgba(244,83,56,.08) 45%, transparent 68%);
}
.rev-floor {
  position:absolute; left:-12%; right:-12%; bottom:4px; height:360px; z-index:0;
  transform:perspective(620px) rotateX(62deg); transform-origin:50% 100%;
  opacity:.8; pointer-events:none;
  background-image:
    linear-gradient(rgba(244,83,56,.38) 1px, transparent 1px),
    linear-gradient(90deg, rgba(244,83,56,.38) 1px, transparent 1px);
  background-size:5% 10%;
  -webkit-mask-image:radial-gradient(ellipse at 50% 72%, #000 25%, transparent 70%);
  mask-image:radial-gradient(ellipse at 50% 72%, #000 25%, transparent 70%);
}
.rev-floor i {
  position:absolute; background:rgba(244,83,56,.3); border:1px solid rgba(255,138,76,.7);
}
.rev-floor b {
  position:absolute; left:34.5%; top:19%; width:31%; height:62%;
  border:1px dashed rgba(245,243,238,.4); border-radius:50%;
}
.rev-op {
  position:absolute; left:50%; bottom:46px; width:var(--w); z-index:var(--z);
  transform:translateX(calc(-50% + var(--x))) translateY(var(--y)) scale(var(--s));
  transform-origin:50% 100%;
  filter:brightness(var(--b)) drop-shadow(0 18px 16px rgba(0,0,0,.6));
  transition:transform .3s cubic-bezier(.2,.82,.25,1), filter .3s ease;
  animation:revRise .7s cubic-bezier(.2,.82,.25,1) both; animation-delay:var(--d);
}
.rev-op img { display:block; width:100%; height:auto; pointer-events:none; user-select:none; }
.rev-op:after {
  content:""; position:absolute; left:14%; right:14%; bottom:14px; height:18px; z-index:-1;
  border-radius:50%; background:radial-gradient(ellipse, rgba(0,0,0,.65), transparent 70%);
}
.rev-op:hover {
  z-index:10;
  transform:translateX(calc(-50% + var(--x))) translateY(calc(var(--y) - 16px)) scale(calc(var(--s) * 1.06));
  filter:brightness(1.06) drop-shadow(0 0 16px var(--glow)) drop-shadow(0 18px 16px rgba(0,0,0,.6));
}
.rev-op-tag {
  position:absolute; left:50%; bottom:-18px; transform:translateX(-50%);
  white-space:nowrap; opacity:0; transition:opacity .2s ease;
  padding:3px 10px; border-radius:99px; border:1px solid var(--glow);
  background:rgba(11,14,20,.88); color:#F5F3EE;
  font-size:10px; font-weight:900; letter-spacing:.12em; text-transform:uppercase;
}
.rev-op-tag small { color:#9AA4B2; font-weight:800; margin-left:6px; }
.rev-op:hover .rev-op-tag { opacity:1; }
.rev-op:nth-child(2) { --x:0%;    --y:0px;   --s:1;   --z:5; --b:1;   --d:.05s; }
.rev-op:nth-child(3) { --x:-56%;  --y:-8px;  --s:.9;  --z:4; --b:.88; --d:.15s; }
.rev-op:nth-child(4) { --x:56%;   --y:-8px;  --s:.9;  --z:4; --b:.88; --d:.2s; }
.rev-op:nth-child(5) { --x:-108%; --y:-16px; --s:.8;  --z:3; --b:.74; --d:.3s; }
.rev-op:nth-child(6) { --x:108%;  --y:-16px; --s:.8;  --z:3; --b:.74; --d:.35s; }
@keyframes revRise { from { opacity:0; translate:0 26px; } to { opacity:1; translate:0 0; } }
@media (max-width:980px), (orientation:portrait) {
  .rev-hero { grid-template-columns:1fr; gap:0; }
  .rev-title { white-space:normal; }
  .rev-tags { display:block; font-size:1em; margin-left:0; }
  .rev-mode { letter-spacing:inherit; }
  .rev-squad { min-height:300px; margin:0 calc(-1 * var(--pad)) calc(-1 * var(--pad)); --w:clamp(96px,24vw,170px); }
  .rev-squad:before { height:300px; bottom:40px; }
  .rev-op { bottom:30px; }
}
@media (prefers-reduced-motion:reduce) {
  .rev-op, .rev-cta { animation:none !important; transition:none !important; }
}
</style>
"""

# Faint top-down arena laid flat under the squad: cover blocks and a sightline ring.
# Plain elements, because st.html strips inline SVG.
_REV_FLOOR_HTML = '<div class="rev-floor" aria-hidden="true">' + "".join(
    f'<i style="left:{x}%;top:{y}%;width:{w}%;height:{h}%;"></i>'
    for x, y, w, h in ((17, 20, 12, 8), (71, 20, 12, 8), (44, 42, 12, 16), (10, 64, 4, 20),
                       (86, 64, 4, 20), (30, 75, 10, 7), (60, 75, 10, 7))
) + '<b></b></div>'


def _render_revenants_hero(operators: list[dict]) -> None:
    from kessoku_site.asset_picker import operator_image

    images = {op["name"]: operator_image(op["name"]) for op in operators}
    by_name = {op["name"]: op for op in operators if images.get(op["name"])}
    squad = _choose_revenants_squad(sorted(by_name))
    squad_html = "".join(
        f'<div class="rev-op" style="--glow:{html.escape(str(by_name[name].get("accent") or "#F45338"), quote=True)};">'
        f'<img src="{html.escape(images[name], quote=True)}" alt="{html.escape(name, quote=True)}" loading="eager">'
        f'<span class="rev-op-tag">{html.escape(name)}'
        f'<small>{html.escape(str(by_name[name].get("classification") or ""))}</small></span>'
        f'</div>'
        for name in squad
    )
    st.html(
        _REV_HERO_CSS
        + f"""
        <div class="k-hero rev-hero" style="--hero-accent:#F45338;">
          <div class="k-hero-glow"></div>
          <div class="rev-copy">
            <div class="k-hero-bar">5V5 TACTICAL SHOOTER &bull; KESSOKU GAMES <span class="rev-status">PLAYABLE ALPHA</span></div>
            <h1 class="k-display rev-title">REVENANTS <span class="rev-tags"><span class="rev-mode">[5v5]</span> <span class="rev-mode">[PVP]</span></span></h1>
            <p class="k-lede">
              Be reborn as a mighty hero from the past and save a world on the brink of destruction.
              Gather your strength with friends and new allies, plan your resources, and equip yourself for battle.
              Death is just another beginning.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>5v5</strong> TEAM COMBAT</span>
              <span class="k-badge"><strong>4:00</strong> MATCHES</span>
              <span class="k-badge"><strong>3</strong> LOADOUTS</span>
            </div>
            <div class="k-cta-row">
              <a class="rev-cta" href="https://www.roblox.com/games/113021875210494" target="_blank" rel="noopener">
                PLAY REVENANTS ON ROBLOX ↗
              </a>
              <div class="k-learn-row">
                <a class="k-learn-link" href="#learn-to-play">LEARN TO PLAY ↓</a>
              </div>
            </div>
          </div>
          <div class="rev-squad" aria-label="Random five-operator squad">
            {_REV_FLOOR_HTML}
            {squad_html}
          </div>
        </div>
        """
    )


def _render_accent_cards(cards: list[tuple[str, str, str, str]]) -> None:
    for col, (tag, title, desc, col_hex) in zip(st.columns(len(cards), gap="medium"), cards):
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{col_hex};">
                  <div style="font-size:10px;font-weight:900;letter-spacing:.14em;color:{col_hex};">{tag}</div>
                  <h3 style="margin:6px 0 6px;font-size:22px;font-weight:950;color:#F5F3EE;">{title}</h3>
                  <p style="margin:0;font-size:13px;color:#C6CFD9;line-height:1.5;">{desc}</p>
                </div>
                """
            )


def revenants_page() -> None:
    rev = load_live_catalogs().get("revenants", {})
    operators = rev.get("operators", [])
    weapons = authored_weapons(rev)
    slots = {slot: sum(1 for w in weapons if w.get("slot") == slot) for slot in ("Main", "Secondary", "Special")}

    _render_revenants_hero(operators)

    _render_kpis(
        [
            (str(len(operators)), "AUTHORED OPERATORS", "Distinct historical identities & HP profiles", "#F45338"),
            (str(len(weapons)), "AUTHORED WEAPONS",
             f"{slots['Main']} Main · {slots['Secondary']} Secondary · {slots['Special']} Special", "#38BDF8"),
            ("3 SLOTS", "ADAPTIVE LOADOUTS", "Switch tactical specialization on respawn", "#FFB84D"),
            ("3 MODES", "PVP · TRAINING · CO-OP", "Competitive 5v5, bot practice & Zombie Descent", "#34D399"),
        ]
    )

    # 1. Modes & Core Loop — what the game is, first.
    with section('four_minute_tactical_action', "MODES & LOOP", "Four-Minute Tactical Action", "Fast rounds designed for meaningful decisions on every platform."):
        _render_accent_cards(
            [
                ("FLAGSHIP / PVP", "5v5 Team Combat",
                 "4-minute competitive arena matches on physics-driven maps like Cargo Ship. First to 100 points or highest score wins. A tie goes to overtime, where a team wins by holding the lead for 10 seconds straight.",
                 "#F45338"),
                ("PRACTICE / SOLO", "Training Arena",
                 "The full 5v5 ruleset against AI bots. Test all three loadouts, aiming cones, and movement routes anytime.",
                 "#38BDF8"),
                ("CO-OP / PVE &bull; IN DEVELOPMENT", "Zombie Descent",
                 "Squads of up to three descend ten floors of escalating infected waves, with boss fights on floors 5 and 10 and teammate revives.",
                 "#34D399"),
            ]
        )

        loop_steps = [
            ("01", "Prepare", "Configure three tactical loadouts."),
            ("02", "Matchmake", "Queue with your squad into a 5v5 match."),
            ("03", "Compete", "Move, aim & read shifting terrain."),
            ("04", "Adapt", "Swap loadouts as combat evolves."),
            ("05", "Earn", "Earn keys & silver from kills and assists."),
            ("06", "Progress", "Open chests, collect parts & upgrade gear."),
        ]
        step_html = "".join(
            f'<div class="k-loop-step" style="--accent:#F45338;"><div class="k-loop-num">{n}</div><div class="k-loop-title">{t}</div><div class="k-loop-desc">{d}</div></div>'
            for n, t, d in loop_steps
        )
        st.markdown(f'<div class="k-loop-grid">{step_html}</div>', unsafe_allow_html=True)

    # Learn to Play: step-by-step lessons (videos can be attached in kessoku_site/learn.py).
    learn_anchor("learn-to-play")
    with section('your_first_match', "LEARN TO PLAY", "Your First Match", "Six short lessons, from the win condition to upgrading your gear."):
        render_learn_to_play("revenants", "#F45338")

    # 2. Interactive Mechanics & Physics Battlefield
    with section('movement_is_the_expression_of_skill', "CORE GAMEPLAY", "Movement Is the Expression of Skill", "Test the auto-aim cone and see how movable cover transforms arenas."):
        render_revenants_mechanics_visualizer("#F45338")

    # 3. Interactive Operator Roster & Stat Comparator
    with section('operators', "ROSTER", f"{len(operators)} Operators", "Choose who to incarnate for a distinctive gameplay advantage. Make way to victory on your own style."):
        render_revenants_operators_gadget("#F45338")

    # 4. Interactive Weapon Armory & 3-Loadout Builder
    with section('the_armory', "ARMORY & LOADOUTS", "The Armory", "Make the weapons fit your strategy."):
        render_revenants_armory_and_loadouts("#F45338")

    # 6. Kessoku Companion — after the showcase, as on Aura! TCG.
    learn_anchor("companion")
    with section('revenants_command_center', "KESSOKU COMPANION", "Revenants Companion", "Set up your loadouts and review your matches before you jump back in."):
        _render_auth_box("revenants", "#F45338")


# ==================== PAGE: HEIST CITY ====================

def heist_city_page() -> None:
    hc = load_live_catalogs().get("heist_city", {})
    n_skills = len(hc.get("skills", []))
    n_martial = len(hc.get("martial_styles", []))

    # st.html (not st.markdown) so Streamlit's heading styles don't shrink the .k-display title.
    st.html(
        f"""
        <div class="k-hero" style="--hero-accent:#FFB84D;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">HEIST CITY &bull; KESSOKU GAMES</div>
            <h1 class="k-display">HEIST CITY</h1>
            <p class="k-lede">
              Every street takes a side. An open city modelled on La Plata. Drive it, fight through it, run jobs or take a gang's contract.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{SHOWROOM_COUNT}</strong> VEHICLES</span>
              <span class="k-badge"><strong>3</strong> GANG FACTIONS</span>
              <span class="k-badge"><strong>{n_martial}</strong> MARTIAL ARTS</span>
              <span class="k-badge"><strong>{n_skills}</strong> SKILLS</span>
            </div>
          </div>
          <div class="k-gadget" style="border-top:4px solid #FFB84D;text-align:center;">
            <img src="app/static/catalog/heist_city/landmarks/catedral_laplata.webp" alt="La Plata Cathedral in Heist City" style="width:100%;max-height:300px;object-fit:contain;">
            <div style="padding:10px 16px;border-radius:12px;background:rgba(255,184,77,0.16);border:1px solid rgba(255,184,77,0.45);color:#FFB84D;font-weight:950;font-size:12px;letter-spacing:.1em;">
              🚧 UNDER CONSTRUCTION — STILL IN DEVELOPMENT
            </div>
          </div>
        </div>
        """
    )

    with section('explore_la_plata', "THE CITY", "Landmarks of La Plata", "Turn each building around in 3D."):
        render_heist_city_tour()

    with section('authored_vehicles', "GARAGE SHOWROOM", f"{SHOWROOM_COUNT} Vehicles", "Browse the fleet and put any two cars head to head."):
        render_heist_vehicle_showroom("#FFB84D")

    with section('street_work', "WORK THE STREETS", "Crews and Jobs", "Run contracts for a gang, or earn it driving and delivering."):
        render_heist_street_work(hc.get("factions", []))

    with section('the_dojo', "COMBAT AND PROGRESSION", "The Dojo", "Fighting styles, skills and the city's weapons."):
        t_styles, t_skills, t_arsenal = st.tabs(["🥋 MARTIAL ARTS", "🧬 SKILL TREE", "🔫 ARSENAL"])
        with t_styles:
            render_heist_dojo()
        render_heist_factions_and_playstyles("#FFB84D", tabs=(t_skills, t_arsenal))

    learn_anchor("companion")
    with section('heist_city_companion', "KESSOKU COMPANION", "Heist City Companion", "Check your cash, gang standing and garage before you hit the streets."):
        _render_auth_box("heist_city", "#FFB84D")


def _choose_page_art(view: str, candidates: list[str]) -> str:
    """Keep artwork stable during widget reruns and rotate it on page entry."""
    if not candidates:
        return ""
    art_key = f"_hero_art_{view}"
    if st.session_state.get("_hero_art_active_view") != view or st.session_state.get(art_key) not in candidates:
        previous = st.session_state.get(art_key)
        choices = [candidate for candidate in candidates if candidate != previous] or candidates
        st.session_state[art_key] = random.choice(choices)
    st.session_state["_hero_art_active_view"] = view
    return st.session_state[art_key]


# ==================== PAGE: AURA! TCG ====================

def aura_tcg_page() -> None:
    from kessoku_site.aura_tcg import card_art, inject_aura_styles, load_released_aura_cards, render_card_html

    inject_aura_styles()
    stats = get_aura_stats()
    df_aura = load_released_aura_cards()
    aura_static = ROOT / "kessoku_site" / "aura_tcg_data" / "static"
    def has_aura_art(row):
        card_id = str(row["id"])
        slug = re.sub(r"[^a-z0-9]+", "_", str(row.get("name", "")).lower()).strip("_")
        names = [f"card-art/{card_id}.jpg", f"card-art/{card_id}.png",
                 f"card-art/{slug}.jpg", f"rares/{card_id}.jpg", f"rares/{card_id}.png"]
        if bool(row.get("basic", False)):
            set_name = str(row.get("set", "")).lower()
            directory = f"lands/{set_name}" if set_name in {"beta", "delta"} else "lands"
            names = [f"{directory}/{str(row['name']).lower()}_v{int(row.get('variant', 1) or 1)}.jpg"]
        return any((aura_static / name).is_file() for name in names)
    aura_candidates = [str(row["id"]) for _, row in df_aura.iterrows() if has_aura_art(row)]
    entering_aura = st.session_state.get("_hero_art_active_view") != "Aura TCG"
    aura_art_id = _choose_page_art("Aura TCG", aura_candidates)
    aura_art_row = df_aura[df_aura["id"] == aura_art_id]
    aura_background = card_art(aura_art_row.iloc[0]) if not aura_art_row.empty else ""
    land_ids = ["L-W", "L-U", "L-B", "L-R", "L-G"]
    land_rows = {}
    for lid in land_ids:
        color = lid[-1]
        candidates = df_aura[(df_aura["basic"] == True) & (df_aura["produces"] == color) & (df_aura["set"].isin(["Alpha", "Beta", "Delta"]))]
        choices = [str(row["id"]) for _, row in candidates.iterrows() if has_aura_art(row)]
        key = f"_aura_fan_land_{color}"
        previous = st.session_state.get(key)
        if choices and (entering_aura or previous not in choices):
            st.session_state[key] = random.choice([choice for choice in choices if choice != previous] or choices)
        selected = candidates[candidates["id"] == st.session_state.get(key)]
        if not selected.empty:
            land_rows[lid] = selected.iloc[0]
    fan_poses = [
        (-24, 48, -110, 1),
        (-12, 16, -55, 2),
        (0, 0, 0, 3),
        (12, 16, 55, 4),
        (24, 48, 110, 5),
    ]
    fan_glows = {"L-W": "#fff2b0", "L-U": "#58caff", "L-B": "#c88aff", "L-R": "#ff684d", "L-G": "#7cf48a"}
    fan_cards_html = []
    for idx, lid in enumerate(land_ids):
        if lid in land_rows:
            deg, dy, dx, z = fan_poses[idx]
            card_markup = render_card_html(land_rows[lid], False, f"hero_land_{lid}", compact=True, show_inspect=False)
            fan_cards_html.append(
                f'<div class="aura-fan-card" style="--deg:{deg}deg;--dy:{dy}px;--dx:{dx}px;--z:{z};--fan-glow:{fan_glows[lid]};">'
                f'{card_markup}</div>'
            )

    st.html(
        f"""
        <style>
        .aura-hero-fan-banner {{
          position: relative;
          min-height: 510px;
          border-radius: 28px;
          border: 1px solid rgba(255,255,255,.11);
          overflow: hidden;
          padding: clamp(2rem, 4.2vw, 3.8rem);
          background-image:
            linear-gradient(90deg, rgba(11,14,20,.96), rgba(11,14,20,.7) 50%, rgba(11,14,20,.28)),
            url("{aura_background}");
          background-color: #111520;
          background-size: cover;
          background-position: center 40%;
          box-shadow: 0 28px 72px rgba(0,0,0,.48);
          margin-bottom: 1.25rem;
          display: flex;
          align-items: center;
        }}
        .aura-hero-scrim {{
          position: absolute; inset: 0; z-index: 4; pointer-events: none;
          background: linear-gradient(95deg, rgba(11,14,20,.96) 0%, rgba(11,14,20,.88) 38%, rgba(11,14,20,.38) 60%, rgba(11,14,20,.08) 100%);
        }}
        .aura-hero-copy {{
          position: relative; z-index: 10; max-width: 540px;
        }}
        .aura-hero-cta {{
          display: inline-block; margin-top: 1.45rem;
          padding: 13px 26px; border-radius: 14px;
          background: linear-gradient(90deg, #F43F5E, #FF6B4A);
          color: #0B0E12 !important; font-weight: 950; font-size: 13px;
          letter-spacing: .12em; text-decoration: none;
          box-shadow: 0 12px 30px rgba(244,63,94,.42);
          transition: transform .18s ease, box-shadow .18s ease;
        }}
        .aura-hero-cta:hover {{
          transform: translateY(-2px);
          box-shadow: 0 18px 40px rgba(244,63,94,.6);
        }}
        .aura-hand-fan {{
          position: absolute;
          right: clamp(2%, 6vw, 8%);
          bottom: -24px;
          width: clamp(460px, 52vw, 720px);
          height: 450px;
          z-index: 5;
          display: flex;
          justify-content: center;
          align-items: flex-end;
          pointer-events: none;
        }}
        .aura-fan-card {{
          position: absolute;
          bottom: 24px;
          width: clamp(175px, 16.5vw, 232px);
          transform-origin: 50% 118%;
          transform: translateX(var(--dx)) translateY(var(--dy)) rotate(var(--deg));
          z-index: var(--z);
          pointer-events: auto;
          filter: drop-shadow(0 22px 36px rgba(0,0,0,.68));
          transition: transform .28s cubic-bezier(.2,.82,.25,1), filter .25s ease, z-index 0s;
        }}
        .aura-fan-card .aura-card-wrap {{
          animation: none !important;
        }}
        .aura-fan-card:hover {{
          transform: translateX(var(--dx)) translateY(calc(var(--dy) - 34px)) rotate(calc(var(--deg) * 0.45)) scale(1.11);
          z-index: 30 !important;
          filter: drop-shadow(0 0 20px var(--fan-glow)) drop-shadow(0 12px 32px var(--fan-glow));
        }}
        .aura-fan-card:hover .aura-card-wrap {{
          transform: none !important;
          filter: none !important;
        }}
        @media (max-width: 980px) {{
          .aura-hero-fan-banner {{ min-height: 620px; align-items: flex-start; }}
          .aura-hand-fan {{ right: 50%; transform: translateX(50%); width: 100%; height: 290px; bottom: -10px; }}
          .aura-fan-card {{ width: 135px; }}
        }}
        </style>
        <div class="aura-hero-fan-banner" style="--hero-accent:#F43F5E;">
          <div class="aura-hand-fan">{"".join(fan_cards_html)}</div>
          <div class="aura-hero-scrim"></div>
          <div class="aura-hero-copy">
            <div class="k-hero-bar">AURA! TCG &bull; KESSOKU GAMES</div>
            <h1 class="k-display">AURA! TCG</h1>
            <p class="k-lede">
              Every draw shifts the momentum. A bold comic-styled trading card game with {stats['total']:,} cards across Alpha, Beta, Delta, Chi, Psi, and Omega, five Energy colors, and deck-list export.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{stats['total']:,}</strong> FULL-ART CARDS</span>
              <span class="k-badge"><strong>5</strong> ENERGY COLORS</span>
              <span class="k-badge"><strong>40–200</strong> DECK SIZE</span>
              <span class="k-badge"><strong>7-CARD</strong> OPENING HAND</span>
            </div>
            <div class="k-cta-row">
            <a class="aura-hero-cta" href="https://www.roblox.com/games/109976441791380/Aura-TCG" target="_blank" rel="noopener">
              PLAY AURA! TCG ON ROBLOX ↗
            </a>
            <div class="k-learn-row">
              <a class="k-learn-link" href="#world-of-aura">THE WORLD OF AURA ↓</a>
              <a class="k-learn-link" href="#learn-to-play">LEARN TO PLAY ↓</a>
            </div>
            </div>
          </div>
        </div>
        """
    )

    _render_kpis(
        [
            (f"{stats['total']:,}", "TOTAL CARDS", "Full custom artwork across every set", "#F43F5E"),
            (str(stats["alpha"]), "ALPHA SET", "Foundational archetypes & staple spells", "#FDE047"),
            (str(stats["beta"]), "BETA SET", "Expanded synergies & multicolor combos", "#38BDF8"),
            (str(stats["delta"]), "DELTA SET", "High-impact rares & tactical tech cards", "#A855F7"),
        ]
    )

    p1, p2, p3 = st.columns(3, gap="medium")
    pillars = [
        ("#F43F5E", "DECKBUILDING RULES", "40–200 Card Decks", "Up to 4 copies of any card, unlimited Natural Landscapes, and multicolor Energy balance."),
        ("#FFB84D", "HAND SIMULATOR", "Test Opening 7 Cards", "Draw realistic opening hands, test mulligans, and inspect Energy curves before entering a match."),
        ("#38BDF8", "ROBLOX READY", "One-Click Deck Export", "Build and validate your deck right here, then export directly into Roblox-compatible Luau tables."),
    ]
    for col, (c_hex, kicker, title, desc) in zip((p1, p2, p3), pillars):
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{c_hex};">
                  <div style="font-size:clamp(13px, .85vw, 16px);font-weight:900;letter-spacing:.14em;color:{c_hex};">{kicker}</div>
                  <h3 style="margin:6px 0 6px;font-size:clamp(23px, 1.5vw, 29px);font-weight:950;color:#F5F3EE;">{title}</h3>
                  <p style="margin:0;font-size:clamp(16px, 1.05vw, 20px);color:#C6CFD9;line-height:1.5;">{desc}</p>
                </div>
                """
            )

    aura_by_id = {str(row["id"]): row for _, row in df_aura.iterrows()}

    def _aura_example(card_id: str) -> str:
        row = aura_by_id.get(card_id)
        if row is None:
            return ""
        return render_card_html(row, False, f"learn_{card_id}", compact=True, show_inspect=False)

    learn_anchor("world-of-aura")
    with section('five_energies_one_world', "THE WORLD OF AURA", "Five Energies, One World", "How the universe began, and the lands its duelists come from."):
        render_world_intro()
        render_world_regions(df_aura)

    learn_anchor("learn-to-play")
    with section('your_first_duel', "LEARN TO PLAY", "Your First Duel", "Six short lessons, from winning a duel to reading a fight."):
        render_learn_to_play("aura", "#F43F5E", _aura_example)

    render_preview_teaser('aura')

    with section('three_collectible_sets', "EXPANSION BOOSTERS", "Three Collectible Sets", "Each expansion brings distinct color identities, mechanics, and full-art collectibles."):
        ap1, ap2, ap3 = st.columns(3, gap="medium")
        aura_packs = [
            ("Alpha", "pack_alpha.png", "#F43F5E", "1ST EDITION", stats.get("alpha", 0), "Foundational set introducing the five Energy colors and core combat keywords."),
            ("Beta", "pack_beta.png", "#38BDF8", "EXPANSION II", stats.get("beta", 0), "Expands multicolor synergies, tactical instants, and arena control tools."),
            ("Delta", "pack_delta.png", "#FFB84D", "EXPANSION III", stats.get("delta", 0), "High-impact artifacts, late-game finishers, and combo enablers."),
        ]
        from kessoku_site.aura_tcg import local_art_data as _aura_art_data
        for col, (set_name, pack_file, p_accent, p_tag, p_count, p_blurb) in zip((ap1, ap2, ap3), aura_packs):
            pack_uri = _aura_art_data(f"packs/{pack_file}")
            with col:
                if pack_uri:
                    st.html(f"""<style>
                    [class*="st-key-aura_feature_pack_{set_name}"] button {{
                      width:100%; height:clamp(300px, 29vw, 440px); border:0 !important;
                      background:transparent url("{pack_uri}") center/contain no-repeat !important;
                      filter:drop-shadow(0 14px 24px {p_accent}66);
                      transition:transform .22s ease, filter .22s ease; cursor:pointer;
                    }}
                    [class*="st-key-aura_feature_pack_{set_name}"] button:hover,
                    [class*="st-key-aura_feature_pack_{set_name}"] button:focus-visible {{
                      background:transparent url("{pack_uri}") center/contain no-repeat !important;
                      border-color:transparent !important;
                      transform:translateY(-10px) rotate(-3deg) scale(1.05) !important;
                      filter:drop-shadow(0 20px 30px {p_accent}bb);
                    }}
                    [class*="st-key-aura_feature_pack_{set_name}"] button:active {{
                      background:transparent url("{pack_uri}") center/contain no-repeat !important;
                      transform:scale(.97) !important;
                    }}
                    [class*="st-key-aura_feature_pack_{set_name}"] button p {{
                      position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%);
                    }}
                    </style>""")
                    if st.button(f"Open {set_name} booster pack", key=f"aura_feature_pack_{set_name}", width="stretch"):
                        st.session_state.aura_pack_set = set_name
                        st.session_state.aura_open_requested = True
                        st.toast(f"{set_name} pack opened! See your cards in Booster Pack Trial below.")
                _html(
                    f"""
                    <div class="k-accent-card" style="--accent:{p_accent};text-align:center;">
                      <div style="font-size:clamp(13px, .85vw, 16px);font-weight:900;letter-spacing:.10em;color:{p_accent};">{p_tag} · CLICK PACK TO OPEN</div>
                      <h3 style="margin:6px 0 4px;font-size:clamp(24px, 1.65vw, 32px);font-weight:950;color:#F5F3EE;">{set_name.upper()}</h3>
                      <div style="font-size:clamp(15px, 1vw, 19px);font-weight:800;color:{p_accent};margin-bottom:10px;">{p_count} cards</div>
                      <p style="margin:0;font-size:clamp(16px, 1.05vw, 20px);color:#C6CFD9;line-height:1.5;">{p_blurb}</p>
                    </div>
                    """
                )

    render_aura_tcg()
    learn_anchor("companion")
    with section('aura_tcg_companion', "KESSOKU COMPANION", "Aura! TCG Companion", "Build your next deck here and find it waiting in the game."):
        _render_auth_box("aura_tcg", "#F43F5E")


# ==================== PAGE: MYTHS & LEGENDS TCG ====================

def myth_tcg_page() -> None:
    import random as _rand
    from kessoku_site import myth_tcg as _myth_mod
    from kessoku_site.myth_tcg import _render_card_html as _render_myth_card_html, _myth_thumbnail, STATIC_DIR
    # getattr: Streamlit Cloud can rerun a new app.py against a not-yet-reloaded module.
    _art_url = getattr(_myth_mod, "_art_url", lambda _name: "")
    cards = load_myth_cards()
    by_civ = {c: sum(1 for x in cards if x.get("civ") == c) for c in CIV_THEME}
    n_art = sum(1 for x in cards if x.get("art_file"))
    myth_candidates = [str(card["art_file"]) for card in cards
                       if card.get("art_file") and (STATIC_DIR / "card-art" / card["art_file"]).is_file()]
    myth_art_file = _choose_page_art("Myths & Legends", myth_candidates)
    myth_background = (_art_url(myth_art_file) or _myth_thumbnail(f"card-art/{myth_art_file}", 1440)) if myth_art_file else ""

    high_pool = [c for c in cards if str(c.get("rarity", "")).lower() in {"mythic", "legend", "legendary", "rare", "epic"} and c.get("art_file")]
    if len(high_pool) < 5:
        high_pool = [c for c in cards if c.get("art_file")] or cards
    hero_cards = _rand.sample(high_pool, min(5, len(high_pool)))
    fan_poses = [(-24, 48, -110, 1), (-12, 16, -55, 2), (0, 0, 0, 3), (12, 16, 55, 4), (24, 48, 110, 5)]
    fan_cards_html = "".join(
        f'<div class="aura-fan-card" style="--deg:{deg}deg;--dy:{dy}px;--dx:{dx}px;--z:{z};">'
        f'{_render_myth_card_html(mc, large=False)}</div>'
        for mc, (deg, dy, dx, z) in zip(hero_cards, fan_poses)
    )

    st.html(
        f"""
        <style>
        .myth-hero {{
          background-image: linear-gradient(90deg, rgba(11,14,20,.96), rgba(11,14,20,.72) 50%, rgba(11,14,20,.32)),
            url("{myth_background}");
          background-color:#111520;
          background-size:cover;
          background-position:center;
        }}
        .myth-fan-stage {{
          position: relative;
          height: 360px;
          display: flex;
          align-items: center;
          justify-content: center;
        }}
        .myth-fan-stage .aura-fan-card {{
          position: absolute;
          width: 195px;
          aspect-ratio: 5 / 7;
          z-index: var(--z, 1);
          transform: translate(var(--dx, 0px), var(--dy, 0px)) rotate(var(--deg, 0deg));
          transition: transform .25s ease, z-index .25s ease;
          filter: drop-shadow(0 18px 32px rgba(0,0,0,.55));
        }}
        .myth-fan-stage .aura-fan-card:hover {{
          z-index: 20;
          transform: translate(var(--dx, 0px), calc(var(--dy, 0px) - 14px)) rotate(0deg) scale(1.06);
        }}
        .myth-fan-stage .cr-card {{
          width: 100% !important;
          height: 100% !important;
        }}
        </style>
        <div class="k-hero myth-hero" style="--hero-accent:#F59E0B;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">MYTHS &amp; LEGENDS TCG &bull; KESSOKU GAMES</div>
            <h1 class="k-display">MYTHS &amp; LEGENDS TCG</h1>
            <p class="k-lede">
              Sixteen civilizations collide in fast 20-card tactical duels. Command deities, heroes, and relics from around the world — first to 3 victory points takes the battlefield.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{len(cards):,}</strong> CARDS</span>
              <span class="k-badge"><strong>{sum(1 for count in by_civ.values() if count)}</strong> CIVILIZATIONS</span>
              <span class="k-badge"><strong>20-CARD</strong> DECKS</span>
              <span class="k-badge"><strong>FIRST TO 3</strong> POINTS</span>
            </div>
            <div class="k-cta-row" style="margin-top:1.5rem;">
              <a href="https://www.roblox.com/games/102297758969472" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:8px;padding:13px 24px;border-radius:14px;background:linear-gradient(135deg,#F59E0B,#D97706);color:#0B0E12;font-weight:950;font-size:13px;letter-spacing:.1em;text-decoration:none;box-shadow:0 12px 30px rgba(245,158,11,.35);">
                PLAY MYTHS &amp; LEGENDS TCG ON ROBLOX ↗
              </a>
              <div class="k-learn-row">
                <a class="k-learn-link" href="#learn-to-play">LEARN TO PLAY ↓</a>
                <a class="k-learn-link" href="#learn-history">LEARN HISTORY ↓</a>
              </div>
            </div>
          </div>
          <div class="myth-fan-stage">
            {fan_cards_html}
          </div>
        </div>
        """
    )

    _render_kpis(
        [
            (str(by_civ["Grecia"]), "GRECIA CARDS", "Olympian gods, heroes & Aegean myths", "#38BDF8"),
            (str(by_civ["Persia"]), "PERSIA CARDS", "Immortals, fire temples & royal legions", "#F59E0B"),
            (str(by_civ["Mesopotamia"]), "MESOPOTAMIA CARDS", "Ziggurats, ancient kings & primordial beasts", "#A855F7"),
            (str(by_civ["Roma"]), "ROMA CARDS", "Republic tacticians, legions & warcraft", "#EF4444"),
        ]
    )

    render_preview_teaser("myths")

    # Civilization boosters
    civ_blurbs = [
        ("Grecia", "Mythic deities, naval titans, and philosophical supports shaped by Olympus."),
        ("Roma", "Disciplined legions, fortified camps, and relentless martial tempo."),
        ("Persia", "Sacred flames, gilded artifacts, and high-synergy imperial units."),
        ("Mesopotamia", "Cradle-of-civilization relics, arcane spirits, and towering guardians."),
    ]
    civ_blurbs.extend((key, theme["tag"]) for key, theme in CIV_THEME.items() if key not in dict(civ_blurbs))
    civ_blurbs = [(name, blurb) for name, blurb in civ_blurbs if by_civ[name] > 0]
    for i, (civ_name, blurb) in enumerate(civ_blurbs):
        if i % 4 == 0:
            columns = st.columns(4, gap="medium")
        col = columns[i % 4]
        th = CIV_THEME[civ_name]
        art_c = sum(1 for x in cards if x.get("civ") == civ_name and x.get("art_file"))
        pack_uri = get_civ_pack_uri(civ_name)
        with col:
            if pack_uri:
                st.html(f"""<style>
                [class*="st-key-myth_feature_pack_{civ_name}"] button {{
                  width:100%; height:clamp(300px, 25vw, 440px); border:0 !important;
                  background:transparent url("{pack_uri}") center/contain no-repeat !important;
                  filter:drop-shadow(0 14px 24px {th['accent']}66);
                  transition:transform .22s ease, filter .22s ease; cursor:pointer;
                }}
                [class*="st-key-myth_feature_pack_{civ_name}"] button:hover,
                [class*="st-key-myth_feature_pack_{civ_name}"] button:focus-visible {{
                  background:transparent url("{pack_uri}") center/contain no-repeat !important;
                  border-color:transparent !important; transform:translateY(-10px) rotate(-3deg) scale(1.05) !important;
                  filter:drop-shadow(0 20px 30px {th['accent']}bb);
                }}
                [class*="st-key-myth_feature_pack_{civ_name}"] button:active {{
                  background:transparent url("{pack_uri}") center/contain no-repeat !important;
                  transform:scale(.97) !important;
                }}
                [class*="st-key-myth_feature_pack_{civ_name}"] button p {{
                  position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%);
                }}
                </style>""")
                if st.button(f"Open {civ_name} booster pack", key=f"myth_feature_pack_{civ_name}", width="stretch"):
                    st.session_state.ml_pack_civ = civ_name
                    st.session_state.myth_open_requested = True
                    st.toast(f"{civ_name} pack opened! See your cards in Booster Pack Trial below.")
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{th['accent']};text-align:center;">
                  <div style="font-size:clamp(13px, .85vw, 16px);font-weight:900;letter-spacing:.10em;color:{th['accent']};">{th['tag']} · CLICK PACK TO OPEN</div>
                  <h3 style="margin:6px 0 4px;font-size:clamp(24px, 1.65vw, 32px);font-weight:950;color:#F5F3EE;">{civ_name.upper()}</h3>
                  <div style="font-size:clamp(15px, 1vw, 19px);font-weight:800;color:{th['accent']};margin-bottom:10px;">{by_civ[civ_name]} cards &bull; {art_c} illustrated</div>
                  <p style="margin:0;font-size:clamp(16px, 1.05vw, 20px);color:#C6CFD9;line-height:1.5;">{blurb}</p>
                </div>
                """
            )

    myth_by_id = {str(c.get("id")): c for c in cards}

    def _myth_example(card_id: str) -> str:
        card = myth_by_id.get(card_id)
        return _render_myth_card_html(card, large=False) if card else ""

    learn_anchor("learn-to-play")
    with section('your_first_duel', "LEARN TO PLAY", "Your First Duel", "Six short lessons, from scoring points to attack matchups."):
        render_learn_to_play("myths", "#F59E0B", _myth_example)

    learn_anchor("learn-history")
    with section('the_stories_behind_the_cards', "LEARN HISTORY", "The Stories Behind the Cards", "Every civilization's myths and kings, told chapter by chapter with the cards that carry them."):
        render_learn_history(cards, get_civ_pack_uri)

    with section('mythic_rare_highlights', "FEATURED HIGH-RARITY CARDS", "Mythic & Rare Highlights", "Four high-rarity cards sampled from across the collection."):
        import random as _rand
        from kessoku_site.myth_tcg import _render_card_html as _render_myth_card_html
        high_pool = [c for c in cards if str(c.get("rarity", "")).lower() in {"mythic", "legend", "legendary", "rare", "epic"} and c.get("art_file")]
        if len(high_pool) < 4:
            high_pool = [c for c in cards if c.get("art_file")] or cards
        featured_myth = _rand.sample(high_pool, min(4, len(high_pool)))
        mf_cols = st.columns(4, gap="medium")
        for col, mc in zip(mf_cols, featured_myth):
            with col:
                _html(_render_myth_card_html(mc, large=False))

    render_myth_tcg_viewer()
    learn_anchor("companion")
    with section('myths_legends_companion', "KESSOKU COMPANION", "Myths & Legends TCG Companion", "Follow your duels, watch for free packs, and make your profile your own."):
        _render_auth_box("myth_tcg", "#F59E0B")


# ==================== LEGAL PAGES ====================

def _legal_page(filename: str) -> None:
    st.markdown((ROOT / "docs" / filename).read_text(encoding="utf-8"))
    if st.button("← Back to Home"):
        set_route("Home")


def privacy_page() -> None:
    _legal_page("PRIVACY.md")


def terms_page() -> None:
    _legal_page("TERMS.md")


# ==================== MAIN ROUTER ====================

current_view = route_from_query()
page_seo = get_page_seo(current_view, _seo_stats())
inject_seo_head(page_seo)
_render_topbar(current_view)
_render_breadcrumbs(current_view, page_seo.breadcrumb_label)
previous_view = st.session_state.get("_scroll_route")
scroll_route = (current_view, st.query_params.get("preview"))
st.session_state["_scroll_route"] = scroll_route
jump_companion = st.session_state.pop("_jump_companion", False)
if previous_view is not None and previous_view != scroll_route and not jump_companion:
    # Change the HTML on every transition so Streamlit executes the script again.
    st.session_state["_scroll_reset_sequence"] = st.session_state.get("_scroll_reset_sequence", 0) + 1
    scroll_reset_sequence = st.session_state["_scroll_reset_sequence"]
    st.html(f"<script>/* scroll reset {scroll_reset_sequence} */" + """
      (() => {
      const page = document;
      const scrollToTop = () => {
        page.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], [data-testid="stMainBlockContainer"]').forEach(el => {
          el.scrollTop = 0;
          for (let parent = el.parentElement; parent; parent = parent.parentElement) parent.scrollTop = 0;
        });
        page.documentElement.scrollTop = 0;
        page.body.scrollTop = 0;
        window.scrollTo(0, 0);
      };
      scrollToTop();
      [50, 150, 350, 700].forEach(delay => setTimeout(scrollToTop, delay));
      })();
    </script>""", unsafe_allow_javascript=True)
if current_view not in {"Revenants", "Aura TCG", "Myths & Legends"}:
    st.session_state["_hero_art_active_view"] = current_view
if current_view == "Privacy":
    privacy_page()
elif current_view == "Terms":
    terms_page()
else:
    view = current_view
    if view == "Home":
        home_page()
    elif view == "Revenants":
        revenants_page()
    elif view == "Heist City":
        heist_city_page()
    elif view == "Aura TCG":
        if st.query_params.get("preview") == "aura":
            render_preview_page("aura")
        else:
            aura_tcg_page()
    elif view == "Myths & Legends":
        if st.query_params.get("preview") == "myths":
            render_preview_page("myths")
        else:
            myth_tcg_page()
    else:
        home_page()

_render_footer(current_view)
return_page_script()

if jump_companion:
    st.session_state["_jump_sequence"] = st.session_state.get("_jump_sequence", 0) + 1
    st.html(f"<script>/* companion {st.session_state['_jump_sequence']} */" + """
      (() => {
        const go = () => document.getElementById('companion')?.scrollIntoView({block: 'start'});
        [100, 500, 1200, 2500].forEach(delay => setTimeout(go, delay));
      })();
    </script>""", unsafe_allow_javascript=True)
