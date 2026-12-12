from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st
from streamlit_option_menu import option_menu

from kessoku_site.aura_tcg import get_aura_stats, render_aura_tcg
from kessoku_site.auth import get_roblox_auth_url, handle_oauth_flow, login_as_demo
from kessoku_site.companion import render_player_companion, render_tcg_companion
from kessoku_site.heist_companion import render_heist_companion
from kessoku_site.myth_tcg import CIV_THEME, get_civ_pack_uri, load_myth_cards, render_myth_tcg_viewer
from kessoku_site.roblox_api import load_live_catalogs
from kessoku_site.studio_gadgets import (
    render_heist_factions_and_playstyles,
    render_revenants_armory_and_loadouts,
    render_revenants_mechanics_visualizer,
    render_revenants_operators_gadget,
)
from kessoku_site.theme import get_theme_css
from kessoku_site.vehicles import render_heist_vehicle_showroom

ROOT = Path(__file__).parent
LOGO_PATH = ROOT / "assets" / "kessoku_logo.png"

st.set_page_config(
    page_title="Kessoku Games — Revenants, Heist City, Aura TCG & Myths & Legends",
    page_icon=str(LOGO_PATH) if LOGO_PATH.is_file() else "K",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={"About": "Kessoku Games — Independent Roblox Game Studio."},
)

handle_oauth_flow()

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


def _render_topbar() -> None:
    uri = _logo_data_uri()
    logo_html = (
        f'<img src="{uri}" class="k-logo-img" alt="Kessoku Games"/>'
        if uri
        else '<div class="k-logo-img" style="background:#F45338;display:grid;place-items:center;font-weight:950;color:#F5F3EE;">KS</div>'
    )
    _html(
        f"""
        <div class="k-topline">
          <div class="k-brand">
            {logo_html}
            <div>
              <div class="k-word">KESSOKU GAMES</div>
              <div class="k-sub">INDEPENDENT ROBLOX STUDIO &bull; EST. 2022</div>
            </div>
          </div>
          <div class="k-live">
            <span class="k-dot"></span>
            <span>REVENANTS &bull; HEIST CITY &bull; AURA! TCG &bull; MYTHS &amp; LEGENDS</span>
          </div>
        </div>
        """
    )


def _render_section_head(kicker: str, title: str, subtitle: str = "") -> None:
    sub_html = f'<p class="k-sec-sub">{subtitle}</p>' if subtitle else ""
    _html(
        f"""
        <div class="k-sec-head">
          <div>
            <div class="k-sec-kicker">{kicker}</div>
            <h2 class="k-sec-title">{title}</h2>
          </div>
          {sub_html}
        </div>
        """
    )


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


def _render_footer() -> None:
    uri = _logo_data_uri()
    mini_logo = (
        f'<img src="{uri}" style="width:24px;height:24px;border-radius:6px;vertical-align:middle;margin-right:8px;" alt="KSSK"/>'
        if uri
        else ""
    )
    _html(
        f"""
        <div class="k-footer">
          <div>{mini_logo}<strong>KESSOKU GAMES</strong> &bull; Revenants &bull; Heist City &bull; Aura! TCG &bull; Myths &amp; Legends TCG &bull; @Sanosuke298 &amp; @UchihaGuts</div>
          <div>
            <a href="?view=Privacy" target="_self" style="margin-right:16px;text-decoration:none;color:#9AA4B2;">PRIVACY</a>
            <a href="?view=Terms" target="_self" style="text-decoration:none;color:#9AA4B2;">TERMS</a>
          </div>
        </div>
        """
    )


def route_from_query() -> str:
    route = st.query_params.get("view", "Home")
    if route in {"Super Soldiers", "Battle Builds", "Kessoku Companion"}:
        route = "Revenants"
    valid = {"Home", "Revenants", "Heist City", "Aura TCG", "Myths & Legends", "Privacy", "Terms"}
    return route if route in valid else "Home"


def set_route(route: str) -> None:
    st.query_params["view"] = route
    st.rerun()


def navigation() -> str:
    default = route_from_query()
    options = ["Home", "Revenants", "Heist City", "Aura TCG", "Myths & Legends"]
    default_index = options.index(default) if default in options else 0
    selected = option_menu(
        menu_title=None,
        options=options,
        icons=["house-fill", "crosshair", "car-front-fill", "lightning-charge-fill", "shield-shaded"],
        default_index=default_index,
        orientation="horizontal",
        styles={
            "container": {
                "padding": "4px!important",
                "background-color": "rgba(18,24,32,0.75)",
                "border": "1px solid rgba(255,255,255,0.10)",
                "border-radius": "16px",
                "margin-bottom": "1.1rem",
            },
            "icon": {"color": "#9AA4B2", "font-size": "15px"},
            "nav-link": {
                "font-size": "12.5px",
                "font-weight": "850",
                "letter-spacing": ".06em",
                "text-align": "center",
                "margin": "0 3px",
                "padding": "11px 12px",
                "border-radius": "12px",
                "background": "transparent",
                "color": "#D5DCE6",
            },
            "nav-link-selected": {
                "background-color": "#F45338",
                "color": "#0B0E12",
                "font-weight": "950",
            },
        },
    )
    if selected != default and default in options:
        st.query_params["view"] = selected
    return selected


# ==================== PLAYER COMPANION WIDGETS ====================

def _render_revenants_companion_showcase(accent: str = "#F45338") -> None:
    """Explicit, highlighted showcase explaining what the Revenants Companion is, does, and why it's useful."""
    _html(
        f"""
        <div class="k-gadget" style="border:1px solid rgba(244,83,56,.38);border-top:4px solid {accent};background:linear-gradient(145deg, rgba(244,83,56,.10), rgba(14,19,26,.94) 55%);margin-bottom:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <span style="font-size:11px;font-weight:950;letter-spacing:.16em;color:{accent};">LIVE ROBLOX ACCOUNT INTEGRATION &bull; OFFICIAL WEB COMPANION</span>
            <span class="k-chip" style="border-color:#34D399;color:#34D399;">OAUTH 2.0 VERIFIED</span>
          </div>
          <h3 style="margin:8px 0 6px;font-size:28px;font-weight:950;color:#F5F3EE;">Revenants Live Player Companion</h3>
          <p style="margin:0 0 16px;font-size:14px;color:#CFD7E2;line-height:1.55;max-width:80ch;">
            Your out-of-game command center synced directly with your Roblox account. Sign in from any desktop or phone browser to inspect your real career record, review your 3 prepared loadouts, track operator &amp; weapon upgrade paths, and jump straight back into a 5v5 match.
          </p>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;">
            <div style="background:rgba(11,14,18,.65);border:1px solid rgba(255,255,255,.10);border-left:3px solid #F45338;border-radius:12px;padding:12px;">
              <div style="font-size:10px;font-weight:900;color:#F45338;letter-spacing:.1em;">01 &bull; CAREER TELEMETRY</div>
              <div style="font-size:14px;font-weight:900;color:#F5F3EE;margin:4px 0;">Real K/D &amp; Match History</div>
              <div style="font-size:11.5px;color:#9AA4B2;line-height:1.4;">Check eliminations, win rate, PvP streaks, and Zombie Descent high floors anywhere.</div>
            </div>
            <div style="background:rgba(11,14,18,.65);border:1px solid rgba(255,255,255,.10);border-left:3px solid #38BDF8;border-radius:12px;padding:12px;">
              <div style="font-size:10px;font-weight:900;color:#38BDF8;letter-spacing:.1em;">02 &bull; LOADOUT INSPECTOR</div>
              <div style="font-size:14px;font-weight:900;color:#F5F3EE;margin:4px 0;">All 3 Active Presets</div>
              <div style="font-size:11.5px;color:#9AA4B2;line-height:1.4;">Review your equipped Operators, Main/Secondary weapons, and Special gear before queuing.</div>
            </div>
            <div style="background:rgba(11,14,18,.65);border:1px solid rgba(255,255,255,.10);border-left:3px solid #FFB84D;border-radius:12px;padding:12px;">
              <div style="font-size:10px;font-weight:900;color:#FFB84D;letter-spacing:.1em;">03 &bull; PROGRESSION &amp; WALLET</div>
              <div style="font-size:14px;font-weight:900;color:#F5F3EE;margin:4px 0;">Plan Your Next Upgrade</div>
              <div style="font-size:11.5px;color:#9AA4B2;line-height:1.4;">Track earned currency, rank milestones, and unlock progress across all 15 operators.</div>
            </div>
            <div style="background:rgba(11,14,18,.65);border:1px solid rgba(255,255,255,.10);border-left:3px solid #34D399;border-radius:12px;padding:12px;">
              <div style="font-size:10px;font-weight:900;color:#34D399;letter-spacing:.1em;">04 &bull; INSTANT LAUNCH</div>
              <div style="font-size:14px;font-weight:900;color:#F5F3EE;margin:4px 0;">One-Click Roblox Join</div>
              <div style="font-size:11.5px;color:#9AA4B2;line-height:1.4;">Read-only OAuth sign-in keeps your account safe with a direct deep link into Revenants.</div>
            </div>
          </div>
        </div>
        """
    )


def _render_auth_box(game_key: str, accent: str) -> None:
    user = st.session_state.get("roblox_user")
    if user:
        if game_key == "heist_city":
            render_heist_companion(user)
        elif game_key == "aura_tcg":
            render_tcg_companion(user, "aura_tcg", "Aura! TCG", accent)
        elif game_key == "myth_tcg":
            render_tcg_companion(user, "myth_tcg", "Myths & Legends", accent)
        else:
            render_player_companion(user)
        return

    auth_copy = {
        "revenants": (
            "Connect Your Roblox Account to Revenants",
            "Authenticate with official Roblox OAuth 2.0 (read-only profile access) or open the live demo profile right now to explore career K/D, equipped 3-loadout presets, unlocked operators, and match stats.",
        ),
        "aura_tcg": (
            "Connect Your Roblox Account to Aura! TCG",
            "Authenticate with official Roblox OAuth 2.0 (read-only profile access) or launch a demo profile to sync your Roblox identity with your Aura! TCG decklists and Luau exports.",
        ),
        "myth_tcg": (
            "Connect Your Roblox Account to Myths & Legends",
            "Authenticate with official Roblox OAuth 2.0 (read-only profile access) or launch a demo profile to link your Roblox profile with your Myths & Legends collection and booster pulls.",
        ),
        "heist_city": (
            "Connect Your Roblox Account to Heist City",
            "Sign in with Roblox OAuth 2.0 or launch a demo profile to inspect your wallet, owned vehicle garage, skill allocations, and completed jobs.",
        ),
    }
    title, desc = auth_copy.get(game_key, auth_copy["revenants"])

    c1, c2 = st.columns([1.45, 0.95], gap="large")
    with c1:
        _html(
            f"""
            <div class="k-gadget" style="border-left:4px solid {accent};">
              <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:{accent};">KESSOKU COMPANION ACCESS</div>
              <h3 style="margin:6px 0 6px;font-size:22px;font-weight:950;color:#F5F3EE;">{title}</h3>
              <p style="margin:0;font-size:13px;color:#9AA4B2;line-height:1.5;">{desc}</p>
            </div>
            """
        )
    with c2:
        auth_url = get_roblox_auth_url()
        if auth_url:
            st.link_button("LOGIN WITH ROBLOX (OAUTH 2.0)", auth_url, width="stretch")
        else:
            st.caption("Official Roblox OAuth activates automatically when client credentials are configured.")
        if st.button("LAUNCH LIVE DEMO PROFILE →", key=f"demo_btn_{game_key}", width="stretch"):
            login_as_demo()
            st.rerun()


# ==================== PAGE: HOME ====================

def home_page() -> None:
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

    _html(
        f"""
        <div class="k-hero" style="--hero-accent:#F45338;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">KESSOKU GAMES &bull; ROBLOX STUDIO</div>
            <h1 class="k-display">PLAY BOLD.<br>COMPETE FAIR.</h1>
            <p class="k-lede">
              An independent Roblox studio building competitive tactical action, living open-world cities, and two distinct trading card games — backed by live Roblox Web Companion tools.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>4</strong> ACTIVE WORLDS</span>
              <span class="k-badge"><strong>LIVE</strong> ROBLOX COMPANION</span>
              <span class="k-badge"><strong>MOBILE &bull; PC &bull; CONSOLE</strong></span>
              <span class="k-badge"><strong>NO PAYWALLS</strong></span>
            </div>
          </div>
          <div>{logo_block}</div>
        </div>
        """
    )

    _render_kpis(
        [
            (f"{len(rev.get('operators', []))} / {len(rev.get('weapons', []))}", "REVENANTS ROSTER", "Authored operators & tactical weapons", "#F45338"),
            (str(len(hc.get("vehicles", []))), "HEIST CITY FLEET", "Authored cars, 3 factions & 6 martial arts", "#FFB84D"),
            (f"{aura['total']:,}", "AURA! TCG CARDS", "Alpha, Beta, Delta & Core — all with art", "#F43F5E"),
            (f"{len(myth_cards):,}", "MYTHS & LEGENDS", "Grecia, Roma, Persia & Mesopotamia cards", "#F59E0B"),
        ]
    )

    # EXPLICIT REVENANTS COMPANION SPOTLIGHT ON HOME
    _render_section_head(
        "CONNECTED EXPERIENCE",
        "Revenants Live Web Companion",
        "Stay connected to your Roblox progression outside the game — inspect real stats, loadouts, and upgrades from any browser.",
    )
    _render_revenants_companion_showcase("#F45338")
    comp_c1, comp_c2 = st.columns([1.2, 1.0], gap="medium")
    with comp_c1:
        if st.button("OPEN REVENANTS & LIVE COMPANION →", key="home_jump_companion", width="stretch"):
            set_route("Revenants")
    with comp_c2:
        if st.button("TRY COMPANION WITH DEMO PROFILE →", key="home_demo_companion", width="stretch"):
            login_as_demo()
            set_route("Revenants")

    # 4-GAME PORTFOLIO (2x2 BIG VISUAL CARDS)
    _render_section_head("OUR GAMES", "Four Original Roblox Worlds", "Explore live rosters, vehicle showrooms, full-art card viewers, and interactive deck builders.")

    r1_c1, r1_c2 = st.columns(2, gap="medium")
    with r1_c1:
        _html(
            """
            <div class="k-game-card" style="--accent:#F45338;--soft:rgba(244,83,56,.14);">
              <div class="k-game-orb"></div>
              <div class="k-game-num">01</div>
              <div>
                <div class="k-game-top">
                  <span>5V5 TACTICAL SHOOTER</span>
                  <span class="k-status-pill">CLOSED BETA</span>
                </div>
                <h3 class="k-game-title">REVENANTS</h3>
                <div class="k-game-tag">Accessible controls. Competitive depth.</div>
                <p class="k-game-copy">4-minute 5v5 top-down battles, directional firing cone, 3 adaptive loadouts, physics cover, 10-floor Zombie Descent, and live Roblox Web Companion.</p>
              </div>
              <div class="k-game-metrics">
                <span class="k-chip">5v5 PVP</span>
                <span class="k-chip">15 OPERATORS</span>
                <span class="k-chip">60 WEAPONS</span>
                <span class="k-chip">WEB COMPANION</span>
              </div>
            </div>
            """
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("EXPLORE REVENANTS →", key="home_open_rev", width="stretch"):
            set_route("Revenants")

    with r1_c2:
        _html(
            """
            <div class="k-game-card" style="--accent:#FFB84D;--soft:rgba(255,184,77,.14);">
              <div class="k-game-orb"></div>
              <div class="k-game-num">02</div>
              <div>
                <div class="k-game-top">
                  <span>SYSTEMIC OPEN WORLD</span>
                  <span class="k-status-pill">UNDER DEVELOPMENT</span>
                </div>
                <h3 class="k-game-title">HEIST CITY</h3>
                <div class="k-game-tag">Every street takes a side.</div>
                <p class="k-game-copy">Drive 71 authored vehicles, master 6 martial arts disciplines, specialize across 24 skills, and run jobs for Dark Eye, Blindsight, or Obsessives.</p>
              </div>
              <div class="k-game-metrics">
                <span class="k-chip">71 CARS</span>
                <span class="k-chip">3 FACTIONS</span>
                <span class="k-chip">6 MARTIAL ARTS</span>
                <span class="k-chip">24 SKILLS</span>
              </div>
            </div>
            """
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("ENTER HEIST CITY →", key="home_open_hc", width="stretch"):
            set_route("Heist City")

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    r2_c1, r2_c2 = st.columns(2, gap="medium")
    with r2_c1:
        _html(
            f"""
            <div class="k-game-card" style="--accent:#F43F5E;--soft:rgba(244,63,94,.14);">
              <div class="k-game-orb"></div>
              <div class="k-game-num">03</div>
              <div>
                <div class="k-game-top">
                  <span>COMIC TRADING CARD GAME</span>
                  <span class="k-status-pill">PLAYABLE ALPHA</span>
                </div>
                <h3 class="k-game-title">AURA! TCG</h3>
                <div class="k-game-tag">Every draw shifts momentum.</div>
                <p class="k-game-copy">Build 40–200 card decks across {aura['total']:,} full-art cards in Alpha, Beta, and Delta sets with Energy curves, opening-hand testing, and Roblox Luau export.</p>
              </div>
              <div class="k-game-metrics">
                <span class="k-chip">{aura['total']:,} FULL-ART CARDS</span>
                <span class="k-chip">5 ENERGY COLORS</span>
                <span class="k-chip">DECK EDITOR</span>
                <span class="k-chip">HAND SIM</span>
              </div>
            </div>
            """
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("OPEN AURA! TCG →", key="home_open_aura", width="stretch"):
            set_route("Aura TCG")

    with r2_c2:
        _html(
            f"""
            <div class="k-game-card" style="--accent:#F59E0B;--soft:rgba(245,158,11,.14);">
              <div class="k-game-orb"></div>
              <div class="k-game-num">04</div>
              <div>
                <div class="k-game-top">
                  <span>MYTHOLOGICAL CARD BATTLER</span>
                  <span class="k-status-pill">CIVILIZATIONS ALPHA</span>
                </div>
                <h3 class="k-game-title">MYTHS &amp; LEGENDS</h3>
                <div class="k-game-tag">Four ancient empires. One tactical arena.</div>
                <p class="k-game-copy">Fast 20-card tactical duels across {len(myth_cards):,} cards from Grecia, Roma, Persia, and Mesopotamia with 18 attack types, evolutions, and Unique Relics.</p>
              </div>
              <div class="k-game-metrics">
                <span class="k-chip">{len(myth_cards):,} CARDS</span>
                <span class="k-chip">4 CIVILIZATIONS</span>
                <span class="k-chip">20-CARD DECKS</span>
                <span class="k-chip">FIRST TO 3 PTS</span>
              </div>
            </div>
            """
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("OPEN MYTHS & LEGENDS →", key="home_open_myth", width="stretch"):
            set_route("Myths & Legends")

    # Studio Principles
    _render_section_head("KESSOKU GAMES", "Studio Principles", "Developing original Roblox experiences since 2022.")

    t1, t2, t3, t4 = st.columns(4, gap="medium")
    studio_cards = [
        ("#F45338", "ENGINEERING", "Systems & Netcode", "Gameplay engineering, Luau architecture, multiplayer systems, persistence & technical production."),
        ("#FFB84D", "DESIGN & UX", "Combat & Worldcraft", "Game design, combat balance, playtesting, user experience & interface direction."),
        ("#34D399", "FAIR PLAY", "Zero Paywalls", "No rarity power locks. Every operator, weapon, and upgrade is earnable through gameplay."),
        ("#38BDF8", "SAFE BY DESIGN", "Respectful Play", "Clean atmospheric presentation, minimal stylized UI feedback, built for competitive integrity."),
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
    _render_section_head("COMMUNITY", "Built Together With Our Players", "Our community is the heart of Kessoku Games — your feedback, matches, and ideas shape every update.")
    _html(
        """
        <div class="k-hero" style="--hero-accent:#38BDF8;padding:26px 28px;margin-top:4px;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">KESSOKU GAMES &bull; ROBLOX COMMUNITY</div>
            <h2 style="margin:8px 0 10px;font-size:28px;font-weight:950;color:#F5F3EE;">Join the Kessoku Games Community</h2>
            <p class="k-lede" style="margin-bottom:0;">
              Every playtest, balance suggestion, decklist, and bug report helps us build better games. Join our official Roblox group to stay connected, share feedback, and be part of what comes next.
            </p>
          </div>
          <div style="display:flex;align-items:center;justify-content:flex-end;">
            <a href="https://www.roblox.com/communities/35351759/Kessoku-Games" target="_blank" style="display:inline-block;text-align:center;padding:14px 24px;border-radius:12px;background:#38BDF8;color:#0B0E12;font-weight:950;font-size:13px;letter-spacing:.08em;text-decoration:none;white-space:nowrap;">
              JOIN ROBLOX COMMUNITY ↗
            </a>
          </div>
        </div>
        """
    )


# ==================== PAGE: REVENANTS ====================

def revenants_page() -> None:
    rev = load_live_catalogs().get("revenants", {})
    n_ops = len(rev.get("operators", []))
    n_weps = len(rev.get("weapons", []))

    _html(
        f"""
        <div class="k-hero" style="--hero-accent:#F45338;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">REVENANTS [5V5] &bull; KESSOKU GAMES</div>
            <h1 class="k-display">REVENANTS</h1>
            <p class="k-lede">
              Accessible controls. Competitive depth. A mobile-first top-down tactical shooter built around movement, three adaptive loadouts, physics-driven battlegrounds, and a live Roblox Web Companion.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>5v5</strong> TEAM COMBAT</span>
              <span class="k-badge"><strong>4:00</strong> MATCH LENGTH</span>
              <span class="k-badge"><strong>4–6</strong> ACTION BUTTONS</span>
              <span class="k-badge"><strong>MOBILE &bull; PC &bull; CONSOLE</strong></span>
            </div>
          </div>
          <div class="k-gadget" style="border-top:4px solid #F45338;">
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#F45338;margin-bottom:10px;">TWO CONNECTED EXPERIENCES</div>
            <div style="display:grid;gap:10px;">
              <div style="padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.08);">
                <div style="font-size:13px;font-weight:900;color:#F5F3EE;">01 / Main Menu Player Hub</div>
                <div style="font-size:11px;color:#9AA4B2;">Configure 3 loadouts, squads, friends, clans &amp; profile.</div>
              </div>
              <div style="padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.08);">
                <div style="font-size:13px;font-weight:900;color:#F5F3EE;">02 / Battlefield Arena</div>
                <div style="font-size:11px;color:#9AA4B2;">Reserved 5v5 sessions with AI fill &amp; seamless reconnect.</div>
              </div>
            </div>
            <div style="margin-top:14px;">
              <a href="https://www.roblox.com/games/113021875210494" target="_blank" style="display:block;text-align:center;padding:10px 16px;border-radius:12px;background:#F45338;color:#0B0E12;font-weight:950;font-size:12px;letter-spacing:.1em;text-decoration:none;">
                PLAY ON ROBLOX ↗
              </a>
            </div>
          </div>
        </div>
        """
    )

    _render_kpis(
        [
            (str(n_ops), "AUTHORED OPERATORS", "Distinct historical identities & HP profiles", "#F45338"),
            (str(n_weps), "AUTHORED WEAPONS", "15 Main · 27 Secondary · 18 Special", "#38BDF8"),
            ("3 SLOTS", "ADAPTIVE LOADOUTS", "Switch tactical specialization on respawn", "#FFB84D"),
            ("LIVE SYNC", "ROBLOX WEB COMPANION", "OAuth 2.0 career stats & loadout tracker", "#34D399"),
        ]
    )

    # HIGHLIGHTED FLAGSHIP FEATURE: LIVE ROBLOX WEB COMPANION
    _render_section_head(
        "OFFICIAL WEB COMPANION",
        "Your Live Revenants Command Center",
        "Connect your Roblox account to inspect real career telemetry, review all 3 loadouts, and plan upgrades from any browser.",
    )
    _render_revenants_companion_showcase("#F45338")
    _render_auth_box("revenants", "#F45338")

    # 1. Interactive 15-Operator Roster & Stat Comparator
    _render_section_head("ROSTER", "15 Authored Operators", "Compare live Rank 1–10 health scaling and passive recovery across every operator.")
    render_revenants_operators_gadget("#F45338")

    # 2. Interactive 60-Weapon Armory & 3-Loadout Builder
    _render_section_head("ARMORY & LOADOUTS", "60 Weapons. 3 Adaptive Loadouts.", "Inspect real weapon telemetry and assemble three in-match loadout presets.")
    render_revenants_armory_and_loadouts("#F45338")

    # 3. Interactive Mechanics & Physics Battlefield
    _render_section_head("CORE GAMEPLAY", "Movement Is the Expression of Skill", "Test the directional aiming cone and see how movable cover transforms arenas.")
    render_revenants_mechanics_visualizer("#F45338")

    # 4. Modes & Core Loop
    _render_section_head("MODES & LOOP", "Four-Minute Tactical Action", "Fast rounds designed for meaningful decisions on every platform.")

    m1, m2, m3 = st.columns(3, gap="medium")
    modes_data = [
        ("FLAGSHIP / PVP", "5v5 Team Combat", "4-minute competitive arena matches on physics-driven maps like Cargo Ship. First to 100 points or highest score wins.", "#F45338"),
        ("PRACTICE / SOLO", "Training Arena", "Full 5v5 combat ruleset against AI bots. Test all three loadouts, aiming cones, and movement routes anytime.", "#38BDF8"),
        ("CO-OP / PVE", "Zombie Descent", "Ten-floor survival descent built on the shared combat engine against escalating AI-controlled waves.", "#34D399"),
    ]
    for col, (tag, title, desc, col_hex) in zip((m1, m2, m3), modes_data):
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

    loop_steps = [
        ("01", "Prepare", "Configure three tactical loadouts."),
        ("02", "Matchmake", "Enter a reserved 5v5 session."),
        ("03", "Compete", "Move, aim & read shifting terrain."),
        ("04", "Adapt", "Swap loadouts as combat evolves."),
        ("05", "Earn", "Finish matches & earn currency."),
        ("06", "Progress", "Upgrade gear & unlock operators."),
    ]
    step_html = "".join(
        f'<div class="k-loop-step" style="--accent:#F45338;"><div class="k-loop-num">{n}</div><div class="k-loop-title">{t}</div><div class="k-loop-desc">{d}</div></div>'
        for n, t, d in loop_steps
    )
    st.markdown(f'<div class="k-loop-grid">{step_html}</div>', unsafe_allow_html=True)


# ==================== PAGE: HEIST CITY ====================

def heist_city_page() -> None:
    hc = load_live_catalogs().get("heist_city", {})
    n_cars = len(hc.get("vehicles", []))
    n_vp = sum(1 for v in hc.get("vehicles", []) if v.get("visualPass"))
    n_skills = len(hc.get("skills", []))
    n_martial = len(hc.get("martial_styles", []))

    _html(
        f"""
        <div class="k-hero" style="--hero-accent:#FFB84D;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">HEIST CITY &bull; KESSOKU GAMES</div>
            <h1 class="k-display">HEIST CITY</h1>
            <p class="k-lede">
              Every street takes a side. A living urban sandbox of high-speed chases, authored vehicles, gang contracts, martial arts combat, and city-wide hacking.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{n_cars}</strong> AUTHORED CARS</span>
              <span class="k-badge"><strong>3</strong> GANG FACTIONS</span>
              <span class="k-badge"><strong>{n_martial}</strong> MARTIAL ARTS</span>
              <span class="k-badge"><strong>{n_skills}</strong> SKILLS</span>
            </div>
          </div>
          <div class="k-gadget" style="border-top:4px solid #FFB84D;">
            <div style="font-size:11px;font-weight:900;letter-spacing:.14em;color:#FFB84D;margin-bottom:10px;">URBAN SANDBOX PILLARS</div>
            <div style="display:grid;gap:8px;font-size:12px;color:#C6CFD9;">
              <div>🚗 <strong style="color:#F5F3EE;">Authored Fleet</strong> — Exotics, Muscle, Classics, Compacts &amp; Emergency rigs.</div>
              <div>🥋 <strong style="color:#F5F3EE;">Martial Combat</strong> — 6 fighting disciplines with Q / E / R signature moves.</div>
              <div>📡 <strong style="color:#F5F3EE;">City Systems</strong> — Cameras, signals, ATMs, pursuits &amp; gang contracts.</div>
            </div>
            <div style="margin-top:14px;">
              <div style="display:block;text-align:center;padding:10px 16px;border-radius:12px;background:rgba(255,184,77,0.16);border:1px solid rgba(255,184,77,0.45);color:#FFB84D;font-weight:950;font-size:12px;letter-spacing:.1em;">
                🚧 UNDER CONSTRUCTION — STILL IN DEVELOPMENT
              </div>
            </div>
          </div>
        </div>
        """
    )

    _render_kpis(
        [
            (str(n_cars), "AUTHORED VEHICLES", f"{n_vp} Visual-Pass verified + full urban fleet", "#FFB84D"),
            ("3", "GANG FACTIONS", "Dark Eye · Blindsight · Obsessives", "#9B30C3"),
            (str(n_martial), "MARTIAL ARTS", "Boxing, Karate, Muay Thai, Sumo, TKD, Wrestling", "#F45338"),
            (str(n_skills), "PROGRESSION SKILLS", "Hacking, Combat, Driving & Intelligence", "#38BDF8"),
        ]
    )

    _render_section_head("GARAGE SHOWROOM", f"{n_cars} Authored Vehicles", "Compare real top speed, acceleration, braking, grip, and seating head-to-head.")
    render_heist_vehicle_showroom("#FFB84D")

    _render_section_head("FACTIONS & PLAYSTYLES", "Choose Your Crew & Combat Style", "Explore the 3 gang factions, 6 martial arts disciplines, 24 skills, and 60 city weapons.")
    render_heist_factions_and_playstyles("#FFB84D")

    _render_section_head("COMPANION", "Heist City Player Profile", "Inspect your wallet, garage fleet, skill allocations, and completed jobs.")
    _render_auth_box("heist_city", "#FFB84D")


# ==================== PAGE: AURA! TCG ====================

def aura_tcg_page() -> None:
    from kessoku_site.aura_tcg import inject_aura_styles, load_cards, render_card_html

    inject_aura_styles()
    stats = get_aura_stats()
    df_aura = load_cards()
    land_ids = ["L-W", "L-U", "L-B", "L-R", "L-G"]
    land_rows = {r["id"]: r for _, r in df_aura[df_aura["id"].isin(land_ids)].iterrows()}
    fan_poses = [
        (-24, 48, -110, 1),
        (-12, 16, -55, 2),
        (0, 0, 0, 3),
        (12, 16, 55, 4),
        (24, 48, 110, 5),
    ]
    fan_cards_html = []
    for idx, lid in enumerate(land_ids):
        if lid in land_rows:
            deg, dy, dx, z = fan_poses[idx]
            card_markup = render_card_html(land_rows[lid], False, f"hero_land_{lid}", compact=True, show_inspect=False)
            fan_cards_html.append(
                f'<div class="aura-fan-card" style="--deg:{deg}deg;--dy:{dy}px;--dx:{dx}px;--z:{z};">'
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
          background:
            radial-gradient(circle at 74% 48%, rgba(244,63,94,.24), transparent 36rem),
            radial-gradient(circle at 58% 82%, rgba(253,224,71,.12), transparent 28rem),
            linear-gradient(115deg, #0D1017 0%, #111520 52%, #19131F 100%);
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
          filter: drop-shadow(0 28px 48px rgba(244,63,94,.5));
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
              Every draw shifts the momentum. A bold comic-styled trading card game with {stats['total']:,} full-art cards across Alpha, Beta, and Delta sets, five Energy colors, and instant Roblox deck export.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{stats['total']:,}</strong> FULL-ART CARDS</span>
              <span class="k-badge"><strong>5</strong> ENERGY COLORS</span>
              <span class="k-badge"><strong>40–200</strong> DECK SIZE</span>
              <span class="k-badge"><strong>7-CARD</strong> OPENING HAND</span>
            </div>
            <a class="aura-hero-cta" href="https://www.roblox.com/games/109976441791380/Aura-TCG" target="_blank">
              PLAY AURA! TCG ON ROBLOX ↗
            </a>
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
        ("#F43F5E", "DECKBUILDING RULES", "40–200 Card Decks", "Up to 4 copies of any non-basic card, unlimited Basic Lands, and multicolor Energy balance."),
        ("#FFB84D", "HAND SIMULATOR", "Test Opening 7 Cards", "Draw realistic opening hands, test mulligans, and inspect Energy curves before entering a match."),
        ("#38BDF8", "ROBLOX READY", "One-Click Deck Export", "Build and validate your deck right here, then export directly into Roblox-compatible Luau tables."),
    ]
    for col, (c_hex, kicker, title, desc) in zip((p1, p2, p3), pillars):
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{c_hex};">
                  <div style="font-size:10px;font-weight:900;letter-spacing:.14em;color:{c_hex};">{kicker}</div>
                  <h3 style="margin:6px 0 6px;font-size:21px;font-weight:950;color:#F5F3EE;">{title}</h3>
                  <p style="margin:0;font-size:12.5px;color:#C6CFD9;line-height:1.5;">{desc}</p>
                </div>
                """
            )

    _render_section_head("EXPANSION BOOSTERS", "Three Collectible Sets", "Each expansion brings distinct color identities, mechanics, and full-art collectibles.")
    ap1, ap2, ap3 = st.columns(3, gap="medium")
    aura_packs = [
        ("Alpha", "pack_alpha.png", "#F43F5E", "1ST EDITION", stats.get("alpha", 0), "Foundational set introducing the five Energy colors and core combat keywords."),
        ("Beta", "pack_beta.png", "#38BDF8", "EXPANSION II", stats.get("beta", 0), "Expands multicolor synergies, tactical instants, and arena control tools."),
        ("Delta", "pack_delta.png", "#FFB84D", "EXPANSION III", stats.get("delta", 0), "High-impact artifacts, late-game finishers, and combo enablers."),
    ]
    for col, (set_name, pack_file, p_accent, p_tag, p_count, p_blurb) in zip((ap1, ap2, ap3), aura_packs):
        pack_uri = local_art_data(f"packs/{pack_file}") if "local_art_data" in dir() else ""
        from kessoku_site.aura_tcg import local_art_data as _aura_art_data
        pack_uri = _aura_art_data(f"packs/{pack_file}")
        pack_img = (
            f'<img src="{pack_uri}" alt="{set_name} Booster" '
            f'style="width:130px;height:180px;object-fit:contain;margin:0 auto 10px;display:block;'
            f'filter:drop-shadow(0 10px 22px {p_accent}44);">'
            if pack_uri else ""
        )
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{p_accent};text-align:center;">
                  {pack_img}
                  <div style="font-size:10px;font-weight:900;letter-spacing:.14em;color:{p_accent};">{p_tag}</div>
                  <h3 style="margin:6px 0 4px;font-size:22px;font-weight:950;color:#F5F3EE;">{set_name.upper()}</h3>
                  <div style="font-size:11px;font-weight:800;color:{p_accent};margin-bottom:6px;">{p_count} cards</div>
                  <p style="margin:0;font-size:12px;color:#9AA4B2;line-height:1.45;">{p_blurb}</p>
                </div>
                """
            )

    _render_auth_box("aura_tcg", "#F43F5E")
    render_aura_tcg()


# ==================== PAGE: MYTHS & LEGENDS TCG ====================

def myth_tcg_page() -> None:
    import random as _rand
    from kessoku_site.myth_tcg import _render_card_html as _render_myth_card_html, inject_myth_styles as _inject_myth_styles

    _inject_myth_styles()
    cards = load_myth_cards()
    by_civ = {c: sum(1 for x in cards if x.get("civ") == c) for c in ("Grecia", "Persia", "Mesopotamia", "Roma")}
    n_art = sum(1 for x in cards if x.get("art_file"))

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
        <div class="k-hero" style="--hero-accent:#F59E0B;">
          <div class="k-hero-glow"></div>
          <div>
            <div class="k-hero-bar">MYTHS &amp; LEGENDS TCG &bull; KESSOKU GAMES</div>
            <h1 class="k-display">MYTHS &amp; LEGENDS</h1>
            <p class="k-lede">
              Four ancient empires collide in fast 20-card tactical duels. Command deities, heroes, and relics from Grecia, Roma, Persia, and Mesopotamia — first to 3 victory points takes the battlefield.
            </p>
            <div class="k-hero-badges">
              <span class="k-badge"><strong>{len(cards):,}</strong> CARDS</span>
              <span class="k-badge"><strong>4</strong> ANCIENT EMPIRES</span>
              <span class="k-badge"><strong>20-CARD</strong> DECKS</span>
              <span class="k-badge"><strong>FIRST TO 3</strong> POINTS</span>
            </div>
            <div style="margin-top:1.5rem;">
              <a href="https://www.roblox.com/games/102297758969472" target="_blank" style="display:inline-flex;align-items:center;gap:8px;padding:13px 24px;border-radius:14px;background:linear-gradient(135deg,#F59E0B,#D97706);color:#0B0E12;font-weight:950;font-size:13px;letter-spacing:.1em;text-decoration:none;box-shadow:0 12px 30px rgba(245,158,11,.35);">
                PLAY MYTHS &amp; LEGENDS ON ROBLOX ↗
              </a>
            </div>
          </div>
          <div style="position:relative;height:360px;display:flex;align-items:center;justify-content:center;">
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

    # 4 Civilization Cards with Official Booster Pack Art
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    civ_blurbs = [
        ("Grecia", "Mythic deities, naval titans, and philosophical supports shaped by Olympus."),
        ("Roma", "Disciplined legions, fortified camps, and relentless martial tempo."),
        ("Persia", "Sacred flames, gilded artifacts, and high-synergy imperial units."),
        ("Mesopotamia", "Cradle-of-civilization relics, arcane spirits, and towering guardians."),
    ]
    for col, (civ_name, blurb) in zip((c1, c2, c3, c4), civ_blurbs):
        th = CIV_THEME[civ_name]
        art_c = sum(1 for x in cards if x.get("civ") == civ_name and x.get("art_file"))
        pack_uri = get_civ_pack_uri(civ_name)
        pack_img = (
            f'<div style="display:flex;justify-content:center;margin-bottom:12px;">'
            f'<img src="{pack_uri}" style="width:140px;border-radius:10px;box-shadow:0 12px 28px rgba(0,0,0,.55);" alt="{civ_name} Pack"/>'
            f'</div>'
            if pack_uri
            else ""
        )
        with col:
            _html(
                f"""
                <div class="k-accent-card" style="--accent:{th['accent']};text-align:center;">
                  {pack_img}
                  <div style="font-size:10px;font-weight:900;letter-spacing:.14em;color:{th['accent']};">{th['tag']}</div>
                  <h3 style="margin:6px 0 4px;font-size:22px;font-weight:950;color:#F5F3EE;">{civ_name.upper()}</h3>
                  <div style="font-size:11px;font-weight:800;color:{th['accent']};margin-bottom:6px;">{by_civ[civ_name]} cards &bull; {art_c} illustrated</div>
                  <p style="margin:0;font-size:12px;color:#9AA4B2;line-height:1.45;">{blurb}</p>
                </div>
                """
            )

    _render_section_head("FEATURED HIGH-RARITY CARDS", "Mythic & Rare Highlights", "Four high-rarity cards sampled from across the four ancient empires.")
    import random as _rand
    from kessoku_site.myth_tcg import _render_card_html as _render_myth_card_html, inject_myth_styles as _inject_myth_styles
    _inject_myth_styles()
    high_pool = [c for c in cards if str(c.get("rarity", "")).lower() in {"mythic", "legend", "legendary", "rare", "epic"} and c.get("art_file")]
    if len(high_pool) < 4:
        high_pool = [c for c in cards if c.get("art_file")] or cards
    featured_myth = _rand.sample(high_pool, min(4, len(high_pool)))
    mf_cols = st.columns(4, gap="medium")
    for col, mc in zip(mf_cols, featured_myth):
        with col:
            _html(_render_myth_card_html(mc, large=False))

    _render_auth_box("myth_tcg", "#F59E0B")
    render_myth_tcg_viewer()


# ==================== LEGAL PAGES ====================

def privacy_page() -> None:
    st.markdown("## Privacy Policy — Kessoku Games")
    st.markdown(
        "Kessoku Games uses official Roblox OAuth 2.0 solely to display your player profile and in-game progression inside the companion view. "
        "We do not collect passwords, sell data, or track users outside active session state."
    )
    if st.button("← Back to Home"):
        set_route("Home")


def terms_page() -> None:
    st.markdown("## Terms of Use — Kessoku Games")
    st.markdown(
        "This website is the official portfolio and companion hub for Kessoku Games (Revenants, Heist City, Aura! TCG, and Myths & Legends TCG). "
        "All game assets, rosters, and card catalogs reflect active development builds on Roblox."
    )
    if st.button("← Back to Home"):
        set_route("Home")


# ==================== MAIN ROUTER ====================

_render_topbar()

current_view = route_from_query()
if current_view == "Privacy":
    privacy_page()
elif current_view == "Terms":
    terms_page()
else:
    view = navigation()
    if view == "Home":
        home_page()
    elif view == "Revenants":
        revenants_page()
    elif view == "Heist City":
        heist_city_page()
    elif view == "Aura TCG":
        aura_tcg_page()
    elif view == "Myths & Legends":
        myth_tcg_page()
    else:
        home_page()

_render_footer()
