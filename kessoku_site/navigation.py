"""Shared site navigation. Native buttons preserve the active Companion session."""
import streamlit as st

GAMES = ("Revenants", "Heist City", "Aura TCG", "Myths & Legends")
PAGES = ("Home", *GAMES, "Community", "Tools", "News", "Studio", "Profile", "Privacy", "Terms")

STYLE = """
<style>
[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none!important}
.st-key-masthead {
 position:sticky!important;top:0;z-index:90;background:#0c0e12;
 border-bottom:1px solid #292d33;padding:10px 0;margin-bottom:14px;
}
.st-key-masthead button, .st-key-masthead button:hover {
 border:0!important;border-radius:0!important;background:none!important;
 color:#bbc1cb!important;box-shadow:none!important;transform:none!important;
 min-height:44px!important;padding:5px 10px!important;
}
.st-key-masthead button p {font-size:15px!important;letter-spacing:normal!important;text-transform:none!important}
.st-key-masthead button:hover,.st-key-masthead button[kind=primary] {
 color:white!important;box-shadow:inset 0 -2px #ff654a!important;
}
.st-key-masthead button:focus-visible {outline:2px solid #ffa994!important}
.st-key-masthead .st-key-brand button p {font-weight:900!important;letter-spacing:.1em!important}
.st-key-compact {display:none!important}
.k-hero,.k-game-card,.aura-hero-fan-banner {border-radius:14px!important;box-shadow:none!important}
@media(max-width:840px){
 .st-key-wide{display:none!important}
 .st-key-compact{display:flex!important}
 .k-hero,.aura-hero-fan-banner{padding:22px!important;min-height:auto!important}
 .aura-hero-fan-banner .aura-hand-fan{display:none!important}
 .k-hero a,.aura-hero-fan-banner a{white-space:normal!important;padding:12px!important;font-size:12px!important}
 .k-hero-badges{gap:6px!important}
 .k-hero .k-badge{font-size:11px!important;padding:6px!important}
 .k-hero>div{min-width:0}
}
</style>
"""


def set_route(page, tool=None, game=None):
    params = {"view": page}
    if tool:
        params["tool"] = tool
    if game:
        params["game"] = game
    st.query_params.from_dict(params)


def masthead(current, logo):
    st.html(STYLE)
    user = st.session_state.get("roblox_user") or {}

    def link(page, key, label=None):
        st.button(label or page, key=key, on_click=set_route, args=(page,),
                  type="primary" if current == page and page != "Home" else "secondary")

    with st.container(key="masthead", horizontal=True, vertical_alignment="center", gap=None):
        if logo:
            st.image(logo, width=36)
        link("Home", "brand", "KESSOKU")
        with st.container(key="wide", horizontal=True, vertical_alignment="center", width="content"):
            with st.popover(current if current in GAMES else "Games", key="games_"+current):
                for game in GAMES:
                    link(game, "game_"+game)
            for page in ("Community", "Tools", "News", "Studio"):
                link(page, "wide_"+page)
        link("Profile", "account", "Profile" if user else "Sign in")
        with st.container(key="compact", width="content"):
            with st.popover("Menu", key="menu_"+current):
                for page in (*GAMES, "Community", "Tools", "News", "Studio"):
                    link(page, "mobile_"+page)
