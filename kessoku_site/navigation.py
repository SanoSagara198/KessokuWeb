"""Primary game navigation."""
from collections.abc import Sequence
from typing import Any

import streamlit as st

LABELS = {"Aura TCG": "Aura! TCG"}

NAVIGATION_CSS = """
<style>
.st-key-game-tabs {
 padding:8px; border:1px solid rgba(255,255,255,.1); border-radius:18px;
 background:linear-gradient(120deg,#161c25,#0d1118); box-shadow:0 12px 34px rgba(0,0,0,.24);
}
.st-key-game-tabs > [data-testid="stHorizontalBlock"] {gap:8px !important; flex-wrap:nowrap !important;}
.st-key-game-tabs [data-testid="stColumn"] {min-width:0 !important;}
.st-key-game-tabs .stButton > button {
 min-height:64px !important; border:1px solid transparent !important; border-radius:12px !important;
 background:transparent !important; color:#c9d0db !important; box-shadow:none !important;
 transform:none !important; padding:12px 14px !important; transition:background .18s ease,color .18s ease,border-color .18s ease !important;
}
.st-key-game-tabs .stButton > button p {color:inherit !important; font-size:clamp(15px,1.05vw,19px) !important; font-weight:750 !important; letter-spacing:.01em !important;}
.st-key-game-tabs .stButton > button:hover {color:#fff !important; background:#252e3a !important; border-color:#3f4a59 !important;}
.st-key-game-tabs .stButton > button[kind="primary"] {
 color:#fff !important; background:linear-gradient(135deg,#8c312b,#dc593e) !important;
 border-color:#ff9578 !important; box-shadow:0 6px 18px rgba(244,83,56,.25) !important;
}
.st-key-game-tabs .stButton > button[kind="primary"] * {color:#fff !important;}
.st-key-game-tabs .stButton > button:focus-visible, .st-key-mobile-game-tabs button:focus-visible {
 outline:3px solid #ffbd9c !important; outline-offset:2px;
}
.st-key-mobile-game-tabs {display:none !important;}
@media (max-width:760px), (orientation:portrait) {
 .st-key-game-tabs {display:none !important;}
 .st-key-mobile-game-tabs {display:block !important;}
 .st-key-mobile-game-tabs [data-testid="stPopover"] {width:100%;}
 .st-key-mobile-game-tabs [data-testid="stPopoverButton"] {
  width:100% !important; min-height:60px !important; padding:12px 18px !important;
  border-radius:14px !important; border:1px solid #f38a70 !important;
  background:linear-gradient(120deg,#432927,#231e26) !important; color:#fff !important;
  box-shadow:inset 4px 0 #ff7658,0 8px 24px rgba(0,0,0,.25) !important;
 }
 .st-key-mobile-game-tabs [data-testid="stPopoverButton"] p {font-size:18px !important; font-weight:800 !important; color:#fff !important;}
 [data-testid="stPopoverBody"]:has([class*="st-key-main-nav-primary_mobile_"]) {min-width:min(92vw, 360px);}
 [class*="st-key-main-nav-primary_mobile_"] button {min-height:52px !important; font-size:16px !important; border-radius:10px !important;}
 [data-testid="stPopoverBody"] [class*="st-key-main-nav-primary_mobile_"] button[kind="primary"] {
  background:linear-gradient(135deg,#8c312b,#dc593e) !important; border-color:#ff9578 !important; color:#fff !important;
 }
 [data-testid="stPopoverBody"] [class*="st-key-main-nav-primary_mobile_"] button[kind="primary"] * {color:#fff !important;}
}
</style>
"""


def option_menu(
    menu_title: str | None,
    options: Sequence[str],
    icons: Sequence[str] | None = None,
    menu_icon: str | None = None,
    default_index: int = 0,
    orientation: str = "vertical",
    styles: dict[str, Any] | None = None,
    key: str | None = None,
    **_: Any,
) -> str:
    """Render the game tabs and the corresponding mobile menu."""
    nav_key = key or "main-nav-primary"
    current = options[default_index]
    st.session_state.pop("_nav_sync_target", None)
    st.html(NAVIGATION_CSS)

    def choose(page: str) -> None:
        st.query_params["view"] = page

    def tab(page: str, surface: str) -> None:
        st.button(
            LABELS.get(page, page),
            key=f"{nav_key}_{surface}_{page}",
            type="primary" if page == current else "secondary",
            width="stretch",
            on_click=choose,
            args=(page,),
        )

    with st.container(key="game-tabs"):
        for column, page in zip(st.columns(len(options), gap=None), options):
            with column:
                tab(page, "desktop")
    with st.container(key="mobile-game-tabs"):
        with st.popover(f"Explore · {LABELS.get(current, current)}", key=f"game_menu_{current}"):
            for page in options:
                tab(page, "mobile")

    return current
