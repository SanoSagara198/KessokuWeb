"""Console-game style vertical menu for the Kessoku Companion.

A column of large, angled menu entries: the selected one is lit in the accent colour with
a marker. Click an entry, or focus the menu and use the arrow keys and Enter. Returns the
selected entry's id.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

_HTML = """
<nav class="cm" aria-label="Companion menu">
  <div class="cm-title"></div>
  <div class="cm-items" role="tablist" aria-orientation="vertical"></div>
  <div class="cm-hint"><kbd>&#9650;</kbd><kbd>&#9660;</kbd> NAVIGATE <kbd>&#9166;</kbd> SELECT</div>
</nav>
"""

_CSS = """
:host { display: block; }
.cm {
  --accent: #F45338; font-family: var(--st-font, sans-serif); color: #F5F3EE;
  padding: 14px 0 12px; border-radius: 18px; position: relative; overflow: hidden;
  background:
    repeating-linear-gradient(0deg, rgba(255,255,255,.018) 0 1px, transparent 1px 3px),
    linear-gradient(180deg, rgba(20,24,32,.92), rgba(10,12,17,.96));
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.05), 0 18px 40px rgba(0,0,0,.35);
}
.cm:before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: linear-gradient(180deg, var(--accent), transparent 70%);
}
.cm-title { padding: 0 18px 10px; font-size: 10px; font-weight: 900; letter-spacing: .24em; color: #7D8794; }
.cm-items { display: flex; flex-direction: column; gap: 3px; padding: 0 10px; outline: none; }
.cm-item {
  position: relative; display: grid; grid-template-columns: 30px 1fr auto; align-items: center; gap: 10px;
  width: 100%; padding: 11px 12px 11px 10px; border: 0; cursor: pointer; text-align: left;
  color: #AEB7C2; background: transparent; font: inherit;
  clip-path: polygon(0 0, calc(100% - 12px) 0, 100% 50%, calc(100% - 12px) 100%, 0 100%);
  transition: background .15s ease, color .15s ease, padding .15s ease;
}
.cm-item:hover { color: #F5F3EE; background: rgba(255,255,255,.05); }
.cm-item:focus-visible { outline: none; background: rgba(255,255,255,.08); color: #F5F3EE; }
.cm-item[aria-selected="true"] {
  color: #0B0E12; padding-left: 16px;
  background: linear-gradient(90deg, var(--accent), color-mix(in srgb, var(--accent) 72%, #FFB84D));
  box-shadow: 0 0 24px color-mix(in srgb, var(--accent) 45%, transparent);
}
.cm-ico {
  width: 30px; height: 30px; display: grid; place-items: center; border-radius: 8px; font-size: 15px;
  background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.08);
}
.cm-item[aria-selected="true"] .cm-ico { background: rgba(11,14,18,.18); border-color: rgba(11,14,18,.25); }
.cm-text { min-width: 0; }
.cm-label { display: block; font-size: 15px; font-weight: 950; letter-spacing: .08em; text-transform: uppercase; line-height: 1.1; }
.cm-sub { display: block; margin-top: 2px; font-size: 10.5px; font-weight: 700; letter-spacing: .04em; opacity: .72;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cm-badge { font-size: 10px; font-weight: 900; letter-spacing: .08em; padding: 2px 7px; border-radius: 99px;
  background: rgba(255,255,255,.08); color: #C6CFD9; }
.cm-item[aria-selected="true"] .cm-badge { background: rgba(11,14,18,.2); color: #0B0E12; }
.cm-hint { margin: 12px 18px 0; padding-top: 10px; border-top: 1px solid rgba(255,255,255,.07);
  font-size: 9.5px; font-weight: 800; letter-spacing: .14em; color: #66707C; }
.cm-hint kbd { display: inline-block; min-width: 16px; padding: 1px 4px; margin-right: 3px; border-radius: 4px;
  font: inherit; text-align: center; color: #AEB7C2; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.1); }
@media (max-width: 760px) {
  .cm { padding: 8px 0; }
  .cm-items { flex-direction: row; overflow-x: auto; gap: 6px; padding: 0 8px; scrollbar-width: none; }
  .cm-item { grid-template-columns: auto; justify-items: center; min-width: 92px; padding: 8px 10px; clip-path: none; border-radius: 10px; }
  .cm-item[aria-selected="true"] { padding-left: 10px; }
  .cm-text { text-align: center; } .cm-sub, .cm-badge, .cm-hint, .cm-title { display: none; }
  .cm-label { font-size: 11px; }
}
"""

_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector(".cm");
  const list = parentElement.querySelector(".cm-items");
  if (!root || !list || !data) return;
  root.style.setProperty("--accent", data.accent || "#F45338");
  parentElement.querySelector(".cm-title").textContent = data.title || "";
  const items = data.items || [];
  let current = items.some((i) => i.id === data.value) ? data.value : (items[0] || {}).id;

  const choose = (id) => {
    if (id === current) return;
    current = id; paint(); setStateValue("value", id);
  };
  const paint = () => {
    for (const el of list.querySelectorAll(".cm-item")) {
      const on = el.dataset.id === current;
      el.setAttribute("aria-selected", String(on));
      el.tabIndex = on ? 0 : -1;
    }
  };

  const sig = JSON.stringify(items);
  if (list.dataset.sig !== sig) {
    list.dataset.sig = sig;
    list.replaceChildren();
    for (const it of items) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "cm-item"; b.dataset.id = it.id; b.setAttribute("role", "tab");
      const ico = document.createElement("span"); ico.className = "cm-ico"; ico.textContent = it.icon || "";
      const tx = document.createElement("span"); tx.className = "cm-text";
      const lb = document.createElement("span"); lb.className = "cm-label"; lb.textContent = it.label;
      tx.appendChild(lb);
      if (it.sub) { const sb = document.createElement("span"); sb.className = "cm-sub"; sb.textContent = it.sub; tx.appendChild(sb); }
      b.append(ico, tx);
      if (it.badge != null && it.badge !== "") {
        const bd = document.createElement("span"); bd.className = "cm-badge"; bd.textContent = it.badge; b.appendChild(bd);
      }
      b.addEventListener("click", () => list._cm.choose(it.id));
      list.appendChild(b);
    }
    list.addEventListener("keydown", (e) => {
      const ids = (list._cm.items || []).map((i) => i.id);
      const btns = [...list.querySelectorAll(".cm-item")];
      const at = btns.indexOf(e.target.closest ? e.target.closest(".cm-item") : null);
      if (at < 0) return;
      let next = -1;
      if (e.key === "ArrowDown" || e.key === "ArrowRight") next = (at + 1) % btns.length;
      else if (e.key === "ArrowUp" || e.key === "ArrowLeft") next = (at - 1 + btns.length) % btns.length;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = btns.length - 1;
      if (next >= 0) { e.preventDefault(); btns[next].focus(); }
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); list._cm.choose(ids[at]); }
    });
  }
  list._cm = { choose, items };
  paint();
}
"""

_MENU = st.components.v2.component("kessoku_console_menu", html=_HTML, css=_CSS, js=_JS)


def console_menu(
    items: list[dict[str, Any]],
    *,
    key: str,
    title: str = "",
    accent: str = "#F45338",
    default: str | None = None,
) -> str:
    """Render the menu and return the selected item id.

    items: [{"id": str, "label": str, "sub"?: str, "icon"?: str, "badge"?: str|int}, ...]
    """
    ids = [i["id"] for i in items]
    state = st.session_state.get(key) or {}
    value = state.get("value") if hasattr(state, "get") else None
    if value not in ids:
        value = default if default in ids else (ids[0] if ids else "")
    result = _MENU(
        key=key,
        data={"items": items, "value": value, "title": title, "accent": accent},
        default={"value": value},
        on_value_change=lambda: None,
    )
    chosen = getattr(result, "value", None)
    return chosen if chosen in ids else value
