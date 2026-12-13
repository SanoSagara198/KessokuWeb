"""Multi-select filter made of icon buttons with their names below, replacing dropdown and
segmented-bar filters in the Revenants, Aura! TCG and Myths & Legends browsers.

Clicking a button toggles it; any number can be on at once. With none on, the filter is
off and everything shows ("All" button). Icons come from static/filters (built by
scripts/build_filter_icons.py) or from the Studio catalog captures.
"""
from __future__ import annotations

from typing import Any

import streamlit as st


def filter_icon_url(game: str, name: str) -> str:
    """URL of an icon built into static/filters/{game}/{name}.webp (relative, like the catalog)."""
    return f"app/static/filters/{game}/{name}.webp"


_HTML = """
<div class="kf">
  <div class="kf-head"><span class="kf-label"></span><span class="kf-current"></span></div>
  <div class="kf-items" role="group"></div>
</div>
"""

_CSS = """
:host { display: block; }
.kf { --accent: #F45338; --size: 52px; font-family: var(--st-font, sans-serif); color: #F5F3EE;
      display: inline-block; max-width: 100%; vertical-align: top; }
.kf-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin: 0 0 6px; }
.kf-label { font-size: 12px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: #9AA4B2; }
.kf-current { font-size: 12px; font-weight: 800; color: var(--accent); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kf-items { display: flex; flex-wrap: wrap; gap: 6px; }
.kf-btn {
  position: relative; display: flex; flex-direction: column; align-items: center; gap: 4px;
  width: calc(var(--size) + 26px); padding: 6px 4px 6px; border-radius: 10px; cursor: pointer;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.08);
  color: inherit; font: inherit; transition: border-color .12s, background .12s, transform .12s, opacity .12s;
}
.kf-btn:hover { border-color: rgba(255,255,255,.28); transform: translateY(-1px); }
.kf-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.kf-btn[aria-pressed="true"] {
  border-color: var(--accent);
  background: linear-gradient(180deg, color-mix(in srgb, var(--accent) 24%, transparent), rgba(255,255,255,.02));
  box-shadow: 0 0 0 1px var(--accent) inset;
}
/* When some are on, the ones that are off fade so the selection reads at a glance. */
.kf-some .kf-btn[aria-pressed="false"] .kf-ico { opacity: .45; filter: grayscale(.6); }
.kf-ico {
  width: var(--size); height: var(--size); display: grid; place-items: center; border-radius: 50%;
  overflow: hidden; transition: opacity .12s, filter .12s;
}
.kf-ico img { width: 100%; height: 100%; object-fit: contain; filter: drop-shadow(0 2px 4px rgba(0,0,0,.45)); }
.kf-ico.kf-disc { box-shadow: inset 0 0 0 2px rgba(255,255,255,.22), 0 2px 6px rgba(0,0,0,.35); }
.kf-ico.kf-disc img { width: 62%; height: 62%; }
.kf-btn.kf-wide { width: calc(var(--size) * 1.5 + 20px); }
.kf-ico.kf-photo { width: calc(var(--size) * 1.5); border-radius: 8px; background: radial-gradient(circle at 50% 45%, rgba(255,255,255,.12), rgba(0,0,0,0) 72%); }
.kf-ico .kf-glyph { font-size: calc(var(--size) * .5); line-height: 1; }
.kf-ico .kf-all { font-size: calc(var(--size) * .26); font-weight: 950; letter-spacing: .06em; }
.kf-name { max-width: 100%; font-size: 11px; overflow-wrap: anywhere; font-weight: 800; line-height: 1.15; text-align: center;
  overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.kf-count { font-size: 10px; font-weight: 700; color: #9AA4B2; }
.kf-check { position: absolute; top: 4px; right: 4px; width: 16px; height: 16px; border-radius: 50%;
  display: none; place-items: center; font-size: 11px; font-weight: 900; color: #0B0E12; background: var(--accent); }
.kf-btn[aria-pressed="true"] .kf-check { display: grid; }
.kf-btn.kf-allbtn .kf-check { display: none; }
"""

_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector(".kf");
  const list = parentElement.querySelector(".kf-items");
  if (!root || !list || !data) return;

  root.style.setProperty("--accent", data.accent || "#F45338");
  root.style.setProperty("--size", (data.size || 52) + "px");
  parentElement.querySelector(".kf-label").textContent = data.label || "";
  const options = data.options || [];

  const chosen = new Set((data.value || []).filter((id) => options.some((o) => o.id === id)));

  const paint = () => {
    for (const el of list.querySelectorAll(".kf-btn")) {
      const on = el.dataset.all ? chosen.size === 0 : chosen.has(el.dataset.id);
      el.setAttribute("aria-pressed", String(on));
    }
    root.classList.toggle("kf-some", chosen.size > 0);
    const names = options.filter((o) => chosen.has(o.id)).map((o) => o.title);
    parentElement.querySelector(".kf-current").textContent =
      names.length === 0 ? (data.allLabel || "All") : names.length <= 2 ? names.join(" + ") : names.length + " selected";
  };
  const commit = () => {
    paint();
    // Keep the caller's option order so the returned list is stable.
    setStateValue("value", options.filter((o) => chosen.has(o.id)).map((o) => o.id));
  };

  const sig = JSON.stringify([options, data.allLabel, data.showAll]);
  if (list.dataset.sig !== sig) {
    list.dataset.sig = sig;
    list.replaceChildren();
    const make = (opt, isAll) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "kf-btn" + (isAll ? " kf-allbtn" : "");
      if (isAll) btn.dataset.all = "1"; else btn.dataset.id = opt.id;
      btn.title = isAll ? "Show everything (clear this filter)" : opt.title + (opt.count != null ? " · " + opt.count : "");
      const ico = document.createElement("div");
      ico.className = "kf-ico";
      if (isAll) {
        ico.classList.add("kf-disc");
        ico.style.background = "rgba(255,255,255,.08)";
        const t = document.createElement("span");
        t.className = "kf-all";
        t.textContent = "ALL";
        ico.appendChild(t);
      } else if (opt.image) {
        if (opt.color) { ico.classList.add("kf-disc"); ico.style.background = opt.color; }
        else if (opt.photo) { ico.classList.add("kf-photo"); btn.classList.add("kf-wide"); }
        const img = document.createElement("img");
        img.src = opt.image; img.alt = ""; img.loading = "lazy"; img.decoding = "async";
        ico.appendChild(img);
      } else {
        ico.classList.add("kf-disc");
        ico.style.background = opt.color || "rgba(255,255,255,.08)";
        const g = document.createElement("span");
        g.className = "kf-glyph";
        g.textContent = opt.icon || (opt.title || "?").slice(0, 1).toUpperCase();
        ico.appendChild(g);
      }
      const name = document.createElement("div");
      name.className = "kf-name";
      name.textContent = isAll ? (data.allLabel || "All") : opt.title;
      const check = document.createElement("span");
      check.className = "kf-check";
      check.textContent = "✓";
      btn.append(check, ico, name);
      if (!isAll && opt.count != null) {
        const c = document.createElement("div");
        c.className = "kf-count";
        c.textContent = opt.count;
        btn.appendChild(c);
      }
      // Buttons outlive this render, so act on the latest render's state.
      btn.addEventListener("click", () => {
        const st = list._kf;
        if (isAll) {
          if (st.chosen.size === 0) return;
          st.chosen.clear();
        } else if (st.chosen.has(opt.id)) {
          st.chosen.delete(opt.id);
        } else {
          st.chosen.add(opt.id);
        }
        st.commit();
      });
      return btn;
    };
    if (data.showAll !== false) list.appendChild(make(null, true));
    for (const opt of options) list.appendChild(make(opt, false));
  }
  list._kf = { chosen, commit };
  paint();
}
"""

_FILTER = st.components.v2.component("kessoku_icon_filter", html=_HTML, css=_CSS, js=_JS)


def icon_filter(
    label: str,
    options: list[dict[str, Any]],
    *,
    key: str,
    default: list[str] | None = None,
    accent: str = "#F45338",
    size: int = 52,
    all_label: str = "All",
    show_all: bool = True,
) -> list[str]:
    """Render toggleable icon buttons and return the ids that are on ([] = no filter).

    options: [{"id": str, "title": str, "image": url?, "color": css?, "icon": emoji?,
               "photo": bool?, "count": int|str?}, ...]
      image + color -> a white glyph on a colored disc (e.g. element icons)
      image alone   -> the image fills the icon (photo=True gives it a soft square plate)
      icon + color  -> an emoji/text glyph on a colored disc
    """
    ids = [o["id"] for o in options]
    state = st.session_state.get(key) or {}
    value = state.get("value") if hasattr(state, "get") else None
    if value is None:
        value = list(default or [])
    value = [v for v in value if v in ids]
    result = _FILTER(
        key=key,
        data={
            "label": label,
            "options": options,
            "value": value,
            "accent": accent,
            "size": size,
            "allLabel": all_label,
            "showAll": show_all,
        },
        default={"value": value},
        on_value_change=lambda: None,
    )
    chosen = getattr(result, "value", None)
    if isinstance(chosen, list):
        return [v for v in ids if v in chosen]
    return value
