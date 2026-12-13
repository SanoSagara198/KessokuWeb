"""Shared look for the Kessoku Companion console menus (Revenants, Aura! TCG, Myths & Legends).

Provides the page CSS, a profile hero card with Refresh / Sign out in its top-right corner,
section headers and small HTML helpers. Each game sets its accent with page_css(accent).
"""
from __future__ import annotations

import html
from typing import Any, Callable

import streamlit as st

from kessoku_site.auth import logout_user

_CSS = """
<style>
.kc { color: #F5F3EE; }
.kc * { box-sizing: border-box; }
.kc-hero {
  position: relative; overflow: hidden; border-radius: 22px; padding: 22px 24px;
  display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 18px; align-items: center;
  background:
    radial-gradient(120% 140% at 0% 0%, color-mix(in srgb, var(--acc) 22%, transparent), transparent 55%),
    repeating-linear-gradient(0deg, rgba(255,255,255,.02) 0 1px, transparent 1px 4px),
    linear-gradient(135deg, #141922, #0B0E13);
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06), 0 22px 50px rgba(0,0,0,.35);
}
.kc-hero:after { content: ""; position: absolute; right: -60px; top: -60px; width: 220px; height: 220px;
  border: 2px solid color-mix(in srgb, var(--acc) 18%, transparent); transform: rotate(45deg); pointer-events: none; }
.kc-id { display: flex; gap: 18px; align-items: center; min-width: 0; }
.kc-ava { width: 92px; height: 92px; border-radius: 18px; object-fit: cover; flex: none;
  background: #1B212B; border: 2px solid var(--acc); box-shadow: 0 0 26px color-mix(in srgb, var(--acc) 35%, transparent); }
.kc-kicker { font-size: 10.5px; font-weight: 900; letter-spacing: .24em; color: var(--acc); }
.kc-name { font-size: clamp(26px, 3.2vw, 40px); font-weight: 950; line-height: 1.02; letter-spacing: .01em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin: 3px 0 4px; }
.kc-name .tag { font-size: .62em; vertical-align: .18em; margin-right: .3em; }
.kc-meta { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; font-size: 12.5px; color: #AEB7C2; }
.kc-flag { display: inline-flex; align-items: center; gap: 8px; font-weight: 800; color: #F5F3EE; }
.kc-flag img { width: 28px; height: 21px; border-radius: 4px; object-fit: cover; box-shadow: 0 0 0 1px rgba(255,255,255,.18); }
.kc-pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 10.5px; font-weight: 900; letter-spacing: .1em;
  border: 1px solid currentColor; }
.kc-hud { display: grid; grid-template-columns: repeat(5, minmax(86px, auto)); gap: 8px; }
.kc-hud div { padding: 9px 12px; border-radius: 12px; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.08);
  clip-path: polygon(0 0, 100% 0, 100% calc(100% - 9px), calc(100% - 9px) 100%, 0 100%); }
.kc-hud b { display: block; font-size: 20px; font-weight: 950; letter-spacing: .02em; font-variant-numeric: tabular-nums; }
.kc-hud span { font-size: 9.5px; font-weight: 900; letter-spacing: .18em; color: #8A94A1; }
.kc-head { margin: 2px 0 14px; padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,.08); }
.kc-crumb { font-size: 10.5px; font-weight: 900; letter-spacing: .22em; color: #7D8794; }
.kc-crumb em { font-style: normal; color: var(--acc); }
.kc-title { font-size: 30px; font-weight: 950; letter-spacing: .04em; text-transform: uppercase; margin: 2px 0 2px; }
.kc-desc { font-size: 13.5px; color: #AEB7C2; }
.kc-grid { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(var(--min, 150px), 1fr)); }
.kc-tile { position: relative; padding: 14px; border-radius: 14px; background: linear-gradient(180deg, rgba(255,255,255,.045), rgba(255,255,255,.015));
  border: 1px solid rgba(255,255,255,.08); overflow: hidden; }
.kc-tile:before { content: ""; position: absolute; left: 0; top: 0; right: 0; height: 2px; background: var(--c, var(--acc)); opacity: .9; }
.kc-tile .k { font-size: 9.5px; font-weight: 900; letter-spacing: .18em; color: #8A94A1; }
.kc-tile .v { font-size: 26px; font-weight: 950; margin-top: 4px; font-variant-numeric: tabular-nums; }
.kc-tile .s { font-size: 11.5px; color: #AEB7C2; margin-top: 2px; }
.kc-sub { font-size: 11px; font-weight: 900; letter-spacing: .2em; color: #8A94A1; margin: 18px 0 8px; display: flex; gap: 10px; align-items: center; }
.kc-sub:after { content: ""; flex: 1; height: 1px; background: rgba(255,255,255,.08); }
.kc-card { position: relative; border-radius: 14px; overflow: hidden; background: #121720; border: 1px solid rgba(255,255,255,.08);
  transition: transform .15s ease, border-color .15s ease; }
.kc-card:hover { transform: translateY(-2px); border-color: var(--c, var(--acc)); }
.kc-card .art { aspect-ratio: var(--ratio, 3 / 4); display: grid; place-items: center; overflow: hidden;
  background: radial-gradient(80% 70% at 50% 70%, color-mix(in srgb, var(--c, var(--acc)) 32%, transparent), transparent 70%), #0E1219; }
.kc-card .art img { width: 100%; height: 100%; object-fit: contain; }
.kc-card .body { padding: 9px 11px 11px; }
.kc-card .nm { font-size: 14px; font-weight: 950; letter-spacing: .03em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-card .cl { font-size: 10px; font-weight: 800; letter-spacing: .12em; color: #8A94A1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-card .row { display: flex; justify-content: space-between; align-items: center; margin-top: 7px; font-size: 11px; font-weight: 800; color: #C6CFD9; }
.kc-pips { display: flex; gap: 2px; margin-top: 6px; }
.kc-pips i { flex: 1; height: 4px; border-radius: 2px; background: rgba(255,255,255,.1); }
.kc-pips i.on { background: var(--c, var(--acc)); }
.kc-card.locked { opacity: .5; }
.kc-card.locked .art img { filter: grayscale(1) brightness(.6); }
.kc-badge { position: absolute; top: 8px; left: 8px; padding: 2px 7px; border-radius: 6px; font-size: 9px; font-weight: 950; letter-spacing: .12em;
  background: rgba(8,10,14,.82); color: #F5F3EE; border: 1px solid rgba(255,255,255,.14); }
.kc-badge.eq { background: var(--c, var(--acc)); color: #0B0E12; border-color: transparent; }
.kc-list { display: flex; flex-direction: column; gap: 6px; }
.kc-li { display: grid; grid-template-columns: 110px 1fr auto; gap: 10px; align-items: center; padding: 9px 12px; border-radius: 10px;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.06); font-size: 13px; }
.kc-li b { font-weight: 900; }
.kc-li .r { color: var(--c, #AEB7C2); font-size: 10.5px; font-weight: 950; letter-spacing: .14em; }
.kc-locked-row { display: flex; align-items: center; gap: 12px; padding: 16px 18px; margin: 0 0 12px; border-radius: 16px;
  border: 1px dashed rgba(255,255,255,.16); color: #7D8794; font-size: 13px; font-weight: 800; letter-spacing: .06em; }
.kc-locked-row b { color: #AEB7C2; font-weight: 950; letter-spacing: .12em; }
.kc-flagcard { display: flex; gap: 16px; align-items: center; padding: 14px 16px; border-radius: 14px; background: rgba(255,255,255,.035);
  border: 1px solid rgba(255,255,255,.09); }
.kc-flagcard img { width: 84px; height: 63px; border-radius: 8px; object-fit: cover; box-shadow: 0 0 0 1px rgba(255,255,255,.2), 0 8px 18px rgba(0,0,0,.35); }
.kc-flagcard .n { font-size: 22px; font-weight: 950; }
.kc-flagcard .c { font-size: 11px; font-weight: 900; letter-spacing: .2em; color: #8A94A1; }
.kc-offer .price { font-size: 16px; font-weight: 950; color: #FFD76A; }
.kc-offer .was { font-size: 11px; color: #7D8794; text-decoration: line-through; margin-left: 6px; }
@media (max-width: 900px) {
  .kc-hero { grid-template-columns: 1fr; }
  .kc-hud { grid-template-columns: repeat(2, 1fr); }
  .kc-hud div:last-child { grid-column: 1 / -1; }
  .kc-li { grid-template-columns: 1fr auto; } .kc-li .d { display: none; }
}
</style>
"""

_BTN_CSS = """
<style>
[class*="st-key-kc_save_"] button { background: linear-gradient(90deg, var(--acc), color-mix(in srgb, var(--acc) 60%, #FFB84D)) !important; color: #0B0E12 !important;
  font-weight: 950 !important; letter-spacing: .08em; border: 0 !important; }
[class*="st-key-kc_save_"] button:disabled { opacity: .45; }
</style>
"""


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def to_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def section_head(crumb: str, title: str, desc: str) -> None:
    st.html(
        f'<div class="kc kc-head"><div class="kc-crumb">COMPANION <em>›</em> {esc(crumb)}</div>'
        f'<div class="kc-title">{esc(title)}</div><div class="kc-desc">{esc(desc)}</div></div>'
    )


def sub_head(label: str) -> None:
    st.html(f'<div class="kc kc-sub">{esc(label)}</div>')


def pips(level: int, color: str = "") -> str:
    style = f' style="--c:{color}"' if color else ""
    return f'<div class="kc-pips"{style}>' + "".join(f'<i class="{"on" if i < level else ""}"></i>' for i in range(10)) + "</div>"



_HERO_ACTIONS_CSS = """
<style>
.st-key-kc_hero_wrap { position: relative; }
.st-key-kc_hero_actions { position: absolute !important; top: 16px; right: 18px; z-index: 3; width: auto !important; }
.st-key-kc_hero_actions button { min-height: 32px !important; padding: 3px 14px !important; border-radius: 99px !important;
  background: rgba(6,8,12,.55) !important; border: 1px solid rgba(255,255,255,.16) !important; color: #E6E9EE !important;
  font-size: 12px !important; font-weight: 900 !important; letter-spacing: .08em; backdrop-filter: blur(6px); }
.st-key-kc_hero_actions button:hover { border-color: var(--acc) !important; color: #fff !important; }
.st-key-kc_hero_actions button p { font-size: 12px !important; font-weight: 900 !important; }
.kc-hero .kc-hud { margin-top: 40px; }
@media (max-width: 900px) {
  .kc-hero { padding-top: 62px; }
  .kc-hero .kc-hud { margin-top: 0; }
  .st-key-kc_hero_actions { top: 14px; right: 14px; }
}
</style>
"""


def page_css(accent: str) -> None:
    """Inject the companion CSS with this game's accent colour."""
    st.html(f"<style>.kc, [class*=\"st-key-kc_\"] {{ --acc: {accent}; }}</style>" + _CSS + _BTN_CSS + _HERO_ACTIONS_CSS)


def hero(hero_html: str, *, on_refresh: Callable[[], None]) -> None:
    """Render the profile card with Refresh and Sign out in its top-right corner."""
    with st.container(key="kc_hero_wrap", gap=None):
        st.html(hero_html)
        with st.container(key="kc_hero_actions", horizontal=True, width="content", gap="small"):
            if st.button("↻ Refresh", key="kc_hero_refresh"):
                on_refresh()
                st.rerun()
            if st.button("Sign out", key="kc_hero_logout"):
                logout_user()
