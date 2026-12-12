"""Primary game navigation."""
from collections.abc import Sequence
from typing import Any

import streamlit as st

LABELS = {"Aura TCG": "Aura! TCG"}

NAVIGATION_CSS = """
<style>
.st-key-game-tabs {
 background: #101218;
 border-bottom: 1px solid #45424a;
}
.st-key-game-tabs > [data-testid="stHorizontalBlock"] {gap:0}
.st-key-game-tabs button, .st-key-game-tabs button:hover {
 position: relative;
 min-height: 54px;
 border: 0 !important;
 border-radius: 0 !important;
 background: transparent !important;
 color: #bfc0c8 !important;
 box-shadow: none !important;
 transform: none !important;
 padding: 8px 12px !important;
}
.st-key-game-tabs [data-testid="stColumn"] + [data-testid="stColumn"] {
 border-left: 1px solid #2c2e36;
}
.st-key-game-tabs button p {
 font-weight: 800;
 font-size: clamp(.8rem, 1.6vw, 1rem);
 letter-spacing: .02em !important;
}
.st-key-game-tabs button:hover {color:#fff !important;background:#21232b !important}
.st-key-game-tabs button[kind="primary"] {
 color:#fff !important;
 background:#28232a !important;
 clip-path:polygon(12px 0, calc(100% - 12px) 0, 100% 12px, 100% 100%, 0 100%, 0 12px);
 box-shadow: inset 0 3px #ff684a !important;
}
.st-key-game-tabs button:focus-visible, .st-key-mobile-game-tabs button:focus-visible {
 outline:2px solid #ffb29e !important;
 outline-offset:-5px;
}
.st-key-mobile-game-tabs {display:none !important}
@media (max-width:760px) {
 .st-key-game-tabs {display:none !important}
 .st-key-mobile-game-tabs {display:flex !important;border-bottom:1px solid #45424a}
 .st-key-mobile-game-tabs [data-testid="stPopoverButton"] {
  min-height:48px;
  border-radius:8px 8px 0 0 !important;
  border-top:3px solid #ff684a !important;
  background:#28232a !important;
 }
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
        with st.popover(LABELS.get(current, current), key=f"game_menu_{current}"):
            for page in options:
                tab(page, "mobile")

    return current
