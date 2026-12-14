"""Clickable image pickers for catalog items (weapons, operators) that replace dropdowns.

Item images are Studio captures produced by scripts/studio_capture and served by
Streamlit static serving from ./static/catalog (see .streamlit/config.toml).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import streamlit as st
from kessoku_site.display_names import display_name

_ROOT = Path(__file__).resolve().parents[1]
_STATIC = _ROOT / "static"
_CATALOG = _STATIC / "catalog"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "item"


@lru_cache(maxsize=4)
def _index(game: str) -> dict[str, dict[str, str]]:
    path = _CATALOG / game / "index.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def catalog_image_url(group: str, name: str, game: str = "revenants") -> str | None:
    """URL of the captured image for a weapon or operator, or None if it was not shot."""
    rel = _index(game).get(group, {}).get(name)
    if not rel:
        return None
    # Relative, so it resolves under Streamlit Cloud's /~/+/ app prefix as well as locally.
    return f"app/static/catalog/{game}/{rel}"


def weapon_image(name: str, game: str = "revenants") -> str | None:
    return catalog_image_url("weapons", name, game)


def vehicle_image(key: str) -> str | None:
    """Studio capture of a Heist City vehicle: catalog cars by HC_### id, other cars in
    ServerStorage.Vehicles (starter cars) by model name."""
    return catalog_image_url("vehicles", key, "heist_city")


def heist_weapon_image(name: str) -> str | None:
    """Heist City's own weapon model capture, else the Revenants model of the same name."""
    return catalog_image_url("weapons", name, "heist_city") or weapon_image(name)


def operator_image(name: str, game: str = "revenants") -> str | None:
    return catalog_image_url("operators", name, game)


def operator_image_by_number(number: Any, game: str = "revenants") -> str | None:
    """Image for an operator identified by its in-game number (operators_catalog.json)."""
    return catalog_image_url("operators_by_number", str(number), game)


_HTML = """
<div class="kp">
  <div class="kp-head"><span class="kp-label"></span><span class="kp-current"></span></div>
  <div class="kp-items" role="listbox"></div>
</div>
"""

_CSS = """
:host { display: block; }
.kp { --accent: #F45338; font-family: var(--st-font, sans-serif); color: #F5F3EE; }
.kp-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin: 0 0 6px; }
.kp-label { font-size: 12px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: #9AA4B2; }
.kp-current { font-size: 12px; font-weight: 800; color: var(--accent); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kp-items { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(var(--tile), 1fr)); }
.kp-strip .kp-items { display: flex; overflow-x: auto; scroll-snap-type: x proximity; padding-bottom: 6px; scrollbar-width: thin; }
.kp-strip .kp-tile { flex: 0 0 var(--tile); scroll-snap-align: start; }
.kp-tile {
  position: relative; display: flex; flex-direction: column; align-items: stretch; gap: 4px;
  padding: 6px 6px 7px; border-radius: 10px; cursor: pointer; text-align: left;
  background: linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.015));
  border: 1px solid rgba(255,255,255,.09); color: inherit; font: inherit;
  transition: border-color .12s, transform .12s, background .12s;
}
.kp-tile:hover { border-color: rgba(255,255,255,.28); transform: translateY(-1px); }
.kp-tile:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.kp-tile[aria-selected="true"] {
  border-color: var(--accent);
  background: linear-gradient(180deg, color-mix(in srgb, var(--accent) 22%, transparent), rgba(255,255,255,.02));
  box-shadow: 0 0 0 1px var(--accent) inset;
}
.kp-img { aspect-ratio: var(--ratio); display: grid; place-items: center; border-radius: 7px;
  background: radial-gradient(circle at 50% 45%, rgba(255,255,255,.10), rgba(0,0,0,0) 70%); overflow: hidden; }
.kp-img img { width: 100%; height: 100%; object-fit: contain; filter: drop-shadow(0 4px 6px rgba(0,0,0,.45)); }
.kp-img .kp-ph { font-size: 20px; font-weight: 900; color: rgba(255,255,255,.35); letter-spacing: .04em; }
.kp-title { font-size: 12px; font-weight: 800; line-height: 1.15; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kp-sub { font-size: 10px; font-weight: 700; letter-spacing: .05em; color: #9AA4B2; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
"""

_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector(".kp");
  const list = parentElement.querySelector(".kp-items");
  if (!root || !list || !data) return;

  root.style.setProperty("--accent", data.accent || "#F45338");
  root.style.setProperty("--tile", (data.tile || 120) + "px");
  root.style.setProperty("--ratio", data.ratio || "4 / 3");
  root.classList.toggle("kp-strip", data.layout === "strip");
  parentElement.querySelector(".kp-label").textContent = data.label || "";

  const selected = data.value;
  const current = (data.options || []).find((o) => o.id === selected);
  parentElement.querySelector(".kp-current").textContent = current ? current.title : "";

  const sig = JSON.stringify([data.options, data.layout]);
  if (list.dataset.sig !== sig) {
    list.dataset.sig = sig;
    list.replaceChildren();
    for (const opt of data.options || []) {
      const tile = document.createElement("button");
      tile.type = "button";
      tile.className = "kp-tile";
      tile.dataset.id = opt.id;
      tile.setAttribute("role", "option");
      tile.title = opt.subtitle ? opt.title + " · " + opt.subtitle : opt.title;
      const box = document.createElement("div");
      box.className = "kp-img";
      if (opt.image) {
        const img = document.createElement("img");
        img.src = opt.image;
        img.alt = opt.title;
        img.loading = "lazy";
        img.decoding = "async";
        box.appendChild(img);
      } else {
        const ph = document.createElement("span");
        ph.className = "kp-ph";
        ph.textContent = (opt.title || "?").slice(0, 3).toUpperCase();
        box.appendChild(ph);
      }
      const t = document.createElement("div");
      t.className = "kp-title";
      t.textContent = opt.title;
      tile.append(box, t);
      if (opt.subtitle) {
        const s = document.createElement("div");
        s.className = "kp-sub";
        s.textContent = opt.subtitle;
        tile.appendChild(s);
      }
      tile.addEventListener("click", () => {
        if (tile.getAttribute("aria-selected") === "true") return;
        for (const el of list.querySelectorAll(".kp-tile")) {
          el.setAttribute("aria-selected", String(el === tile));
        }
        list.dataset.scrolled = opt.id; // the user can already see it; don't jump the strip
        setStateValue("value", opt.id);
      });
      list.appendChild(tile);
    }
  }

  let selectedTile = null;
  for (const el of list.querySelectorAll(".kp-tile")) {
    const on = el.dataset.id === selected;
    el.setAttribute("aria-selected", String(on));
    if (on) selectedTile = el;
  }
  // Strips scroll the selected tile into view. A strip inside a hidden tab has no width
  // yet, so retry when it is laid out.
  const reveal = () => {
    const sel = list.querySelector('.kp-tile[aria-selected="true"]');
    if (!sel || data.layout !== "strip" || list.clientWidth === 0) return;
    if (list.dataset.scrolled === sel.dataset.id) return;
    list.dataset.scrolled = sel.dataset.id;
    list.scrollLeft = Math.max(0, sel.offsetLeft - list.offsetLeft - (list.clientWidth - sel.offsetWidth) / 2);
  };
  if (selectedTile && data.layout === "strip") {
    if (!list._kpObserver && typeof ResizeObserver !== "undefined") {
      list._kpObserver = new ResizeObserver(() => reveal());
      list._kpObserver.observe(list);
    }
    requestAnimationFrame(reveal);
  }
  return () => {
    if (list._kpObserver) {
      list._kpObserver.disconnect();
      list._kpObserver = null;
    }
  };
}
"""

_PICKER = st.components.v2.component("kessoku_asset_picker", html=_HTML, css=_CSS, js=_JS)


def image_picker(
    label: str,
    options: list[dict[str, Any]],
    *,
    default: str | None = None,
    key: str,
    layout: str = "grid",
    tile: int = 120,
    ratio: str = "4 / 3",
    accent: str = "#F45338",
) -> str:
    """Render clickable image tiles and return the selected option id.

    options: [{"id": str, "title": str, "subtitle": str?, "image": url?}, ...]
    layout: "grid" wraps tiles into rows; "strip" keeps one horizontally scrolling row.
    """
    ids = [o["id"] for o in options]
    if not ids:
        return ""
    fallback = default if default in ids else ids[0]
    state = st.session_state.get(key) or {}
    value = state.get("value") if hasattr(state, "get") else None
    if value not in ids:
        value = fallback
    result = _PICKER(
        key=key,
        data={
            "label": label,
            "options": options,
            "value": value,
            "layout": layout,
            "tile": tile,
            "ratio": ratio,
            "accent": accent,
        },
        default={"value": value},
        on_value_change=lambda: None,
    )
    chosen = getattr(result, "value", None)
    return chosen if chosen in ids else value


def weapon_options(weapons: list[dict[str, Any]], game: str = "revenants", sub_key: str = "sub") -> list[dict[str, Any]]:
    return [
        {"id": w["name"], "title": display_name(w["name"]), "subtitle": str(w.get(sub_key) or ""), "image": weapon_image(w["name"], game)}
        for w in weapons
    ]


def operator_options(operators: list[dict[str, Any]], game: str = "revenants") -> list[dict[str, Any]]:
    return [
        {
            "id": o["name"],
            "title": o["name"],
            "subtitle": str(o.get("classification") or ""),
            "image": operator_image(o["name"], game),
        }
        for o in operators
    ]
