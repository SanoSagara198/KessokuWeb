"""One loadout as a row of slots (operator, main, secondary, two specials).

Clicking a slot opens its options in a panel beneath the row; picking one fills the slot
and closes the panel. Clicking anywhere else, or pressing Escape, closes it without a
change. Opening and closing happen in the browser; only a pick reruns the script.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

_HTML = """
<div class="lo">
  <div class="lo-head"><span class="lo-label"></span><span class="lo-summary"></span></div>
  <div class="lo-slots" role="group"></div>
  <div class="lo-panel" hidden>
    <div class="lo-panel-head"><span class="lo-panel-title"></span><button type="button" class="lo-clear">Clear slot</button></div>
    <div class="lo-options" role="listbox"></div>
  </div>
</div>
"""

_CSS = """
:host { display: block; }
.lo {
  --accent: #F45338; font-family: var(--st-font, sans-serif); color: #F5F3EE;
  border: 1px solid rgba(255,255,255,.1); border-top: 4px solid var(--accent); border-radius: 20px;
  padding: 14px 16px 16px; background: linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.01));
}
.lo-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; margin: 0 0 10px; }
.lo-label { font-size: 20px; font-weight: 950; letter-spacing: .02em; }
.lo-summary { font-size: 12px; font-weight: 850; color: #C6CFD9; letter-spacing: .04em; }
.lo-slots { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.lo-slot {
  position: relative; display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
  gap: 4px; min-height: 132px; padding: 8px 8px 9px; border-radius: 14px; cursor: pointer;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.1);
  color: inherit; font: inherit; text-align: center; transition: border-color .12s, background .12s, transform .12s;
}
.lo-slot:hover { border-color: rgba(255,255,255,.3); transform: translateY(-1px); }
.lo-slot:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.lo-slot.lo-empty { border-style: dashed; border-color: color-mix(in srgb, var(--accent) 45%, transparent); justify-content: center; }
.lo-slot[aria-expanded="true"] {
  border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent) inset;
  background: linear-gradient(180deg, color-mix(in srgb, var(--accent) 20%, transparent), rgba(255,255,255,.02));
}
.lo-plus { width: 38px; height: 38px; border-radius: 50%; display: grid; place-items: center;
  font-size: 22px; font-weight: 700; color: var(--accent); border: 1px solid color-mix(in srgb, var(--accent) 55%, transparent); }
.lo-slot img { width: 100%; height: 76px; object-fit: contain; filter: drop-shadow(0 4px 8px rgba(0,0,0,.5)); }
.lo-kind { font-size: 10px; font-weight: 900; letter-spacing: .12em; color: var(--accent); text-transform: uppercase; }
.lo-name { font-size: 12px; font-weight: 900; line-height: 1.15; max-width: 100%;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lo-panel { margin-top: 12px; padding: 12px; border-radius: 14px; background: rgba(8,10,14,.6);
  border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent); }
.lo-panel[hidden] { display: none; }
.lo-panel-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 10px; }
.lo-panel-title { font-size: 11px; font-weight: 900; letter-spacing: .14em; color: #9AA4B2; text-transform: uppercase; }
.lo-clear { font: inherit; font-size: 11px; font-weight: 850; letter-spacing: .08em; color: #C6CFD9; cursor: pointer;
  padding: 5px 10px; border-radius: 99px; background: transparent; border: 1px solid rgba(255,255,255,.18); }
.lo-clear:hover { border-color: var(--accent); color: #F5F3EE; }
.lo-clear[hidden] { display: none; }
.lo-options { display: grid; grid-template-columns: repeat(auto-fill, minmax(108px, 1fr)); gap: 8px; }
.lo-opt {
  display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 6px 6px 7px; border-radius: 12px;
  background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.08); color: inherit; font: inherit;
  cursor: pointer; text-align: center; transition: border-color .12s, transform .12s;
}
.lo-opt:hover { border-color: rgba(255,255,255,.3); transform: translateY(-1px); }
.lo-opt:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.lo-opt[aria-selected="true"] { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent) inset; }
.lo-opt { position: relative; }
.lo-opt:disabled { opacity: .42; cursor: not-allowed; transform: none; }
.lo-opt:disabled img { filter: grayscale(1); }
.lo-tag { position: absolute; top: 5px; left: 5px; right: 5px; padding: 2px 4px; border-radius: 6px;
  background: rgba(8,10,14,.85); color: #F5F3EE; font-size: 9px; font-weight: 900; letter-spacing: .08em;
  text-transform: uppercase; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lo-opt img { width: 100%; object-fit: contain; }
.lo-opt .lo-name { font-size: 11px; }
.lo-sub { font-size: 9.5px; font-weight: 800; letter-spacing: .08em; color: #9AA4B2; text-transform: uppercase;
  max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
@media (max-width: 700px) {
  .lo-slots { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
"""

_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector(".lo");
  if (!root || !data) return;
  const slotsEl = root.querySelector(".lo-slots"), panel = root.querySelector(".lo-panel");
  const optsEl = root.querySelector(".lo-options"), clearBtn = root.querySelector(".lo-clear");
  root.style.setProperty("--accent", data.accent || "#F45338");
  root.querySelector(".lo-label").textContent = data.label || "";
  root.querySelector(".lo-summary").textContent = data.summary || "";

  const slots = data.slots || [];
  const value = Object.assign({}, data.value || {});
  const optionOf = (slot, id) => (slot.options || []).find((o) => o.id === id);
  // Slots in the same group (the two specials) cannot hold the same item.
  const takenBy = (slot, id) => slots.find((s) => s !== slot && s.group && s.group === slot.group && value[s.id] === id);

  const commit = () => setStateValue("value", Object.assign({}, value));

  const close = () => {
    root._openId = null;
    panel.hidden = true;
    for (const b of slotsEl.querySelectorAll(".lo-slot")) b.setAttribute("aria-expanded", "false");
  };

  const open = (slot) => {
    root._openId = slot.id;
    for (const b of slotsEl.querySelectorAll(".lo-slot")) b.setAttribute("aria-expanded", String(b.dataset.id === slot.id));
    root.querySelector(".lo-panel-title").textContent = "Choose " + slot.title;
    clearBtn.hidden = !value[slot.id];
    optsEl.replaceChildren();
    for (const opt of slot.options || []) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "lo-opt"; b.setAttribute("role", "option");
      b.setAttribute("aria-selected", String(value[slot.id] === opt.id));
      const other = takenBy(slot, opt.id);
      const why = other ? "In " + other.title : (opt.disabled || "");
      if (why && value[slot.id] !== opt.id) {
        b.disabled = true; b.title = opt.title + " — " + why;
        const tag = document.createElement("span"); tag.className = "lo-tag"; tag.textContent = why;
        b.appendChild(tag);
      } else b.title = opt.title + (opt.subtitle ? " · " + opt.subtitle : "");
      if (opt.image) {
        const img = document.createElement("img");
        img.src = opt.image; img.alt = ""; img.loading = "lazy"; img.decoding = "async";
        img.style.aspectRatio = slot.ratio || "16 / 9";
        b.appendChild(img);
      }
      const n = document.createElement("div"); n.className = "lo-name"; n.textContent = opt.title;
      const s = document.createElement("div"); s.className = "lo-sub"; s.textContent = opt.subtitle || "";
      b.append(n, s);
      b.addEventListener("click", () => {
        value[slot.id] = opt.id;
        close(); paint(); commit();
      });
      optsEl.appendChild(b);
    }
    panel.hidden = false;
  };

  const paint = () => {
    slotsEl.replaceChildren();
    for (const slot of slots) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "lo-slot"; b.dataset.id = slot.id;
      b.setAttribute("aria-haspopup", "listbox");
      b.setAttribute("aria-expanded", String(root._openId === slot.id));
      const opt = optionOf(slot, value[slot.id]);
      if (opt) {
        b.title = slot.title + ": " + opt.title + " (click to change)";
        if (opt.image) { const img = document.createElement("img"); img.src = opt.image; img.alt = ""; b.appendChild(img); }
        const k = document.createElement("div"); k.className = "lo-kind"; k.textContent = slot.title;
        const n = document.createElement("div"); n.className = "lo-name"; n.textContent = opt.title;
        b.append(k, n);
      } else {
        b.classList.add("lo-empty");
        b.title = "Choose " + slot.title;
        const p = document.createElement("div"); p.className = "lo-plus"; p.textContent = "+";
        const k = document.createElement("div"); k.className = "lo-kind"; k.textContent = slot.title;
        b.append(p, k);
      }
      b.addEventListener("click", () => {
        if (root._openId === slot.id) close(); else open(slot);
      });
      slotsEl.appendChild(b);
    }
  };

  clearBtn.onclick = () => {
    const id = root._openId;
    if (!id) return;
    delete value[id];
    close(); paint(); commit();
  };

  // Clicking anywhere outside this loadout (or pressing Escape) closes its options.
  root._close = close;
  if (!root._outsideBound) {
    root._outsideBound = true;
    document.addEventListener("click", (e) => {
      if (root._openId && !e.composedPath().includes(root)) root._close();
    });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && root._openId) root._close(); });
  }

  paint();
  const still = slots.find((s) => s.id === root._openId);
  if (still) open(still); else close();
}
"""

_LOADOUT = st.components.v2.component("kessoku_loadout_row", html=_HTML, css=_CSS, js=_JS)


def loadout_row(
    label: str,
    slots: list[dict[str, Any]],
    *,
    key: str,
    accent: str = "#F45338",
    summary: str = "",
    default: dict[str, str] | None = None,
) -> dict[str, str]:
    """Render one loadout row and return {slot_id: option_id} for the filled slots.

    slots: [{"id": str, "title": str, "ratio": css?, "group": str?,
             "options": [{"id", "title", "subtitle"?, "image"?, "disabled"?: reason}, ...]}, ...]
    Slots sharing a "group" may not hold the same option; an option with a "disabled" reason
    can't be picked (it shows the reason). default seeds the row until the user changes it.
    """
    value = current_loadout(key, slots, default)
    result = _LOADOUT(
        key=key,
        data={"label": label, "accent": accent, "summary": summary, "slots": slots, "value": value},
        default={"value": value},
        on_value_change=lambda: None,
    )
    chosen = getattr(result, "value", None)
    return _clean(chosen, slots) if isinstance(chosen, dict) else value


def current_loadout(key: str, slots: list[dict[str, Any]], default: dict[str, str] | None = None) -> dict[str, str]:
    """The loadout's current picks before rendering (lets callers summarise it in the row header)."""
    state = st.session_state.get(key) or {}
    value = state.get("value") if hasattr(state, "get") else None
    if isinstance(value, dict):
        return _clean(value, slots)
    return _clean(default, slots) if isinstance(default, dict) else {}


def reset_loadout(key: str) -> None:
    """Drop a row's edits so it shows its default again (call from a button's on_click)."""
    st.session_state.pop(key, None)


def _clean(value: dict[str, Any], slots: list[dict[str, Any]]) -> dict[str, str]:
    out: dict[str, str] = {}
    for slot in slots:
        pick = value.get(slot["id"])
        if pick and any(o["id"] == pick for o in slot.get("options", [])):
            out[slot["id"]] = pick
    return out
