from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import streamlit as st

_ROUTE_BADGES: dict[str, str] = {
    "Home": "🏠  HOME",
    "Revenants": "🎯  REVENANTS",
    "Heist City": "🚗  HEIST CITY",
    "Aura TCG": "⚡  AURA! TCG",
    "Myths & Legends": "🏛️  MYTHS & LEGENDS",
}

NAVIGATION_CSS = r"""
<style>
[class*="st-key-main-nav-"] {
  position: sticky;
  top: 4.2rem;
  z-index: 49;
  padding: .42rem;
  margin: 0 0 1.25rem;
  border: 1px solid rgba(255,255,255,.09);
  border-radius: 14px;
  background: rgba(13, 16, 23, .90);
  -webkit-backdrop-filter: blur(20px) saturate(150%);
  backdrop-filter: blur(20px) saturate(150%);
  box-shadow: 0 14px 36px rgba(0,0,0,.42), inset 0 1px 0 rgba(255,255,255,.06);
}

[class*="st-key-main-nav-"] [data-testid="stHorizontalBlock"] {
  gap: .35rem !important;
  align-items: stretch !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"],
[class*="st-key-main-nav-"] button[kind="primary"] {
  min-height: 2.75rem !important;
  padding: .5rem .85rem !important;
  border-radius: 10px !important;
  font-size: .75rem !important;
  font-weight: 850 !important;
  letter-spacing: .09em !important;
  text-transform: uppercase !important;
  transition: background .18s ease, color .18s ease, border-color .18s ease, transform .15s ease !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"] {
  background: transparent !important;
  border: 1px solid transparent !important;
  color: #9AA4B2 !important;
  box-shadow: none !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"]:hover {
  background: rgba(255,255,255,.06) !important;
  border-color: rgba(255,255,255,.08) !important;
  color: #F5F3EE !important;
}

[class*="st-key-main-nav-"] button[kind="primary"] {
  background: linear-gradient(180deg, rgba(255,255,255,.10), rgba(255,255,255,.04)) !important;
  border: 1px solid rgba(255,255,255,.14) !important;
  border-bottom: 2.5px solid #F45338 !important;
  color: #F5F3EE !important;
  box-shadow: 0 6px 18px rgba(0,0,0,.30) !important;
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
    """Render Kessoku's primary navigation as real tab-style buttons."""
    del menu_title, icons, menu_icon, orientation, styles

    if not options:
        raise ValueError("Primary navigation requires at least one route.")
    if default_index < 0 or default_index >= len(options):
        raise ValueError("default_index is outside the navigation options.")

    nav_key = key or "main-nav-primary"
    default = options[default_index]

    sync_target = st.session_state.pop("_nav_sync_target", None)
    if sync_target in options:
        st.session_state[nav_key] = sync_target
    elif nav_key not in st.session_state or st.session_state[nav_key] not in options:
        st.session_state[nav_key] = default

    current = st.session_state[nav_key]
    st.markdown(NAVIGATION_CSS, unsafe_allow_html=True)

    with st.container(key=nav_key):
        cols = st.columns(len(options), gap="small")
        for idx, (col, opt) in enumerate(zip(cols, options)):
            is_active = opt == current
            with col:
                if st.button(
                    _ROUTE_BADGES.get(opt, opt.upper()),
                    key=f"{nav_key}_tab_{idx}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    if not is_active:
                        st.session_state[nav_key] = opt
                        st.rerun()

    return current
