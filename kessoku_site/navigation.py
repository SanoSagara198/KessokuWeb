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
@keyframes kNavAmbient {
  0%   { background-position: 0% 50%; }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

@keyframes kActiveGlow {
  0%, 100% { box-shadow: 0 10px 26px rgba(244,83,56,.34), 0 0 0 1px rgba(255,168,128,.45); }
  50%      { box-shadow: 0 14px 34px rgba(244,83,56,.54), 0 0 0 1px rgba(255,204,166,.78); }
}

[class*="st-key-main-nav-"] {
  position: relative;
  z-index: 49;
  padding: .58rem;
  margin: 0 0 1.3rem;
  border: 1px solid rgba(255,255,255,.14);
  border-radius: 20px;
  background: linear-gradient(135deg, rgba(16,20,28,.92) 0%, rgba(10,12,18,.96) 55%, rgba(22,16,26,.92) 100%);
  -webkit-backdrop-filter: blur(26px) saturate(165%);
  backdrop-filter: blur(26px) saturate(165%);
  box-shadow: 0 18px 48px rgba(0,0,0,.46), inset 0 1px 0 rgba(255,255,255,.10);
  overflow: hidden;
  transition: box-shadow .3s ease, border-color .3s ease;
}

[class*="st-key-main-nav-"]::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2.5px;
  background: linear-gradient(90deg, #F45338, #FFB84D, #38BDF8, #F43F5E, #F59E0B, #F45338);
  background-size: 260% 100%;
  animation: kNavAmbient 7s linear infinite;
  opacity: .92;
  pointer-events: none;
}

[class*="st-key-main-nav-"]:hover {
  border-color: rgba(255,255,255,.22);
  box-shadow: 0 22px 56px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.14), 0 0 26px rgba(244,83,56,.14);
}

[class*="st-key-main-nav-"] [data-testid="stHorizontalBlock"] {
  gap: .5rem !important;
  align-items: stretch !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"],
[class*="st-key-main-nav-"] button[kind="primary"] {
  position: relative !important;
  overflow: hidden !important;
  min-height: 2.95rem !important;
  padding: .55rem .45rem !important;
  border-radius: 13px !important;
  font-size: .72rem !important;
  font-weight: 900 !important;
  letter-spacing: .065em !important;
  text-transform: uppercase !important;
  white-space: nowrap !important;
  transition: transform .26s cubic-bezier(.22,1,.36,1),
              background .24s ease,
              color .24s ease,
              border-color .24s ease,
              box-shadow .28s cubic-bezier(.22,1,.36,1) !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"]::after,
[class*="st-key-main-nav-"] button[kind="primary"]::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(110deg, transparent 20%, rgba(255,255,255,.26) 50%, transparent 80%);
  transform: translateX(-135%);
  transition: transform .58s cubic-bezier(.22,1,.36,1);
  pointer-events: none;
}

[class*="st-key-main-nav-"] button[kind="secondary"] {
  background: linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.018)) !important;
  border: 1px solid rgba(255,255,255,.11) !important;
  color: #D5DCE6 !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06) !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"]:hover {
  transform: translateY(-2.5px) scale(1.018) !important;
  background: linear-gradient(180deg, rgba(255,255,255,.14), rgba(255,255,255,.05)) !important;
  border-color: rgba(255,184,77,.62) !important;
  color: #FFFFFF !important;
  box-shadow: 0 12px 26px rgba(0,0,0,.38), 0 0 20px rgba(244,83,56,.22) !important;
}

[class*="st-key-main-nav-"] button[kind="secondary"]:hover::after,
[class*="st-key-main-nav-"] button[kind="primary"]:hover::after {
  transform: translateX(135%);
}

[class*="st-key-main-nav-"] button[kind="secondary"]:active,
[class*="st-key-main-nav-"] button[kind="primary"]:active {
  transform: translateY(0) scale(.98) !important;
}

[class*="st-key-main-nav-"] button[kind="primary"] {
  background: linear-gradient(135deg, #F45338 0%, #FF7849 52%, #FFB84D 100%) !important;
  border: 1px solid rgba(255,205,168,.85) !important;
  color: #0B0E12 !important;
  font-weight: 950 !important;
  transform: translateY(-1.5px) !important;
  animation: kActiveGlow 3s ease-in-out infinite !important;
}

[class*="st-key-main-nav-"] button[kind="primary"] p {
  color: #0B0E12 !important;
  font-weight: 950 !important;
}

[class*="st-key-main-nav-"] button:focus:not(:focus-visible) {
  outline: none !important;
}

@media (prefers-reduced-motion: reduce) {
  [class*="st-key-main-nav-"]::before,
  [class*="st-key-main-nav-"] button[kind="secondary"],
  [class*="st-key-main-nav-"] button[kind="primary"] {
    animation: none !important;
    transition: none !important;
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
    """Render Kessoku's animated glassmorphic primary navigation as real tab buttons."""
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
                    width="stretch",
                ):
                    if not is_active:
                        st.session_state[nav_key] = opt
                        st.query_params["view"] = opt
                        st.rerun()

    return current
