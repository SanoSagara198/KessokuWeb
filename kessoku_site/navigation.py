from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import streamlit as st


NAVIGATION_CSS = r"""
<style>
/* Native primary navigation. The widget key is exposed by Streamlit as a
   st-key-* class, which lets the navigation be styled without DOM mutation. */
[class*="st-key-main-nav-"] {
  position: sticky;
  top: 4.6rem;
  z-index: 49;
  padding: .55rem;
  margin: 0 0 1.15rem;
  border: 1px solid rgba(255,255,255,.14);
  border-radius: 20px;
  background: linear-gradient(135deg, rgba(14,16,22,.88), rgba(7,8,12,.92));
  -webkit-backdrop-filter: blur(26px) saturate(150%);
  backdrop-filter: blur(26px) saturate(150%);
  box-shadow: 0 18px 48px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.08);
  transition: box-shadow .3s ease, border-color .3s ease;
}

[class*="st-key-main-nav-"]:hover {
  border-color: rgba(255,255,255,.22);
  box-shadow: 0 22px 54px rgba(0,0,0,.46), inset 0 1px 0 rgba(255,255,255,.12);
}

[class*="st-key-main-nav-"] [data-testid="stPills"] > div {
  display: flex;
  flex-wrap: wrap;
  gap: .48rem;
  width: 100%;
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button {
  position: relative;
  overflow: hidden;
  flex: 1 1 10.5rem;
  min-height: 2.75rem;
  justify-content: center;
  border: 1px solid rgba(255,255,255,.11) !important;
  border-radius: 13px !important;
  background: linear-gradient(180deg, rgba(255,255,255,.045), rgba(255,255,255,.018)) !important;
  color: #cfd3d9 !important;
  font-size: .71rem !important;
  font-weight: 850 !important;
  letter-spacing: .085em !important;
  text-transform: uppercase;
  transition: transform .26s cubic-bezier(.22,1,.36,1),
              border-color .24s ease,
              background .24s ease,
              color .24s ease,
              box-shadow .26s cubic-bezier(.22,1,.36,1) !important;
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(110deg, transparent 25%, rgba(255,255,255,.14) 50%, transparent 75%);
  transform: translateX(-120%);
  transition: transform .55s cubic-bezier(.22,1,.36,1);
  pointer-events: none;
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button:hover {
  transform: translateY(-2px) scale(1.015);
  border-color: rgba(118,243,255,.45) !important;
  background: linear-gradient(180deg, rgba(255,255,255,.10), rgba(255,255,255,.04)) !important;
  color: #fff !important;
  box-shadow: 0 10px 24px rgba(0,0,0,.32), 0 0 16px rgba(118,243,255,.12);
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button:hover::after {
  transform: translateX(120%);
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button:active {
  transform: translateY(0) scale(.985);
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button[aria-pressed="true"] {
  border-color: #f4f2eb !important;
  background: linear-gradient(135deg, #ffffff 0%, #ebe7dc 100%) !important;
  color: #07080a !important;
  box-shadow: 0 10px 28px rgba(244,242,235,.22), 0 4px 12px rgba(0,0,0,.32);
  transform: translateY(-1px);
}

[class*="st-key-main-nav-"] [data-testid="stPills"] button:focus-visible {
  outline: 2px solid #76f3ff !important;
  outline-offset: 2px !important;
}

@media (max-width: 760px) {
  .k-topline {
    position: relative !important;
    top: auto !important;
    border-radius: 18px !important;
  }

  [class*="st-key-main-nav-"] {
    position: relative;
    top: auto;
    padding: .42rem;
    border-radius: 16px;
  }

  [class*="st-key-main-nav-"] [data-testid="stPills"] button {
    flex-basis: calc(50% - .25rem);
    min-width: 0;
    font-size: .64rem !important;
    letter-spacing: .045em !important;
  }
}

@media (max-width: 420px) {
  [class*="st-key-main-nav-"] [data-testid="stPills"] button {
    flex-basis: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  [class*="st-key-main-nav-"] [data-testid="stPills"] button {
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
    """Render Kessoku's primary navigation with Streamlit's native pills.

    This intentionally accepts the former streamlit-option-menu call shape so
    the site can migrate without coupling its route logic to a third-party
    frontend component. Decorative icon/style arguments are ignored; visual
    behavior is owned by the Kessoku design system above.
    """

    del icons, menu_icon, orientation, styles

    if not options:
        raise ValueError("Primary navigation requires at least one route.")
    if default_index < 0 or default_index >= len(options):
        raise ValueError("default_index is outside the navigation options.")

    st.markdown(NAVIGATION_CSS, unsafe_allow_html=True)
    default = options[default_index]
    selection = st.pills(
        menu_title or "Primary navigation",
        options,
        selection_mode="single",
        default=default,
        key=key,
        label_visibility="collapsed" if menu_title is None else "visible",
        width="stretch",
    )
    return selection or default
