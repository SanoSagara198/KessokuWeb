from __future__ import annotations


import base64
import html
import io
import json
import os
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import streamlit as st
from kessoku_site.sections import section
from kessoku_site.art_cache import cache_art
from PIL import Image, ImageOps

from kessoku_site.icon_filter import filter_icon_url, icon_filter

ROOT = Path(__file__).parent / "myth_tcg_data"
STATIC_DIR = ROOT / "static"

DECK_SIZE = 20
MAX_COPIES = 2
OPENING_HAND = 5
VISIBLE_CIVS = ("Grecia", "Roma", "Persia", "Mesopotamia")

# Exact hex palette from ReplicatedStorage.CardRenderer.luau
CIV_COLORS = {
    "Egipto": "#174B90",
    "Maya": "#14715F",
    "China": "#A12644",
    "Nordicos": "#36547C",
    "Cartago": "#643478",
    "Inca": "#AF4923",
    "Japon": "#482B61",
    "Aksum": "#734629",
    "Jemer": "#306444",
    "Fiyi": "#115981",
    "Kush": "#804032",
    "Zimbabwe": "#764045",
    "Mesopotamia": "#A76B35",
    "Persia": "#37776D",
    "Grecia": "#3E78B8",
    "Roma": "#9A2E2A",
    "Equipable": "#B8863A",
    "Soporte": "#8C5BB8",
    "Objeto": "#4E9A6A",
    "Campo": "#3E9AA0",
}

CIV_THEME = {
    "Egipto": {"accent": "#174B90", "frame": "egipto.png", "pack": "egipto.png", "tag": "JUICIO"},
    "Maya": {"accent": "#14715F", "frame": "maya.png", "pack": "maya.png", "tag": "GEMELOS"},
    "China": {"accent": "#A12644", "frame": "china.png", "pack": "china.png", "tag": "TERRACOTA"},
    "Nordicos": {"accent": "#36547C", "frame": "nordicos.png", "pack": "nordicos.png", "tag": "PRESAGIO"},
    "Cartago": {"accent": "#643478", "frame": "cartago.png", "pack": "cartago.png", "tag": "PUERTO"},
    "Inca": {"accent": "#AF4923", "frame": "inca.png", "pack": "inca.png", "tag": "RELEVO"},
    "Japon": {"accent": "#482B61", "frame": "japon.png", "pack": "japon.png", "tag": "DUELO"},
    "Aksum": {"accent": "#734629", "frame": "aksum.png", "pack": "aksum.png", "tag": "ESTELAS"},
    "Jemer": {"accent": "#306444", "frame": "jemer.png", "pack": "jemer.png", "tag": "EMBALSE"},
    "Fiyi": {"accent": "#115981", "frame": "fiyi.png", "pack": "fiyi.png", "tag": "TRAVESÍA"},
    "Kush": {"accent": "#804032", "frame": "kush.png", "pack": "kush.png", "tag": "CARAVANA"},
    "Zimbabwe": {"accent": "#764045", "frame": "zimbabwe.png", "pack": "zimbabwe.png", "tag": "RECINTO"},
    "Grecia": {"accent": "#3E78B8", "frame": "grecia.png", "pack": "grecia.png", "tag": "OLYMPUS & AEGEAN"},
    "Roma": {"accent": "#9A2E2A", "frame": "roma.png", "pack": "roma.png", "tag": "LEGIONS & REPUBLIC"},
    "Persia": {"accent": "#37776D", "frame": "persia.png", "pack": "persia.png", "tag": "IMMORTALS & FIRE"},
    "Mesopotamia": {"accent": "#A76B35", "frame": "mesopotamia.png", "pack": "mesopotamia.png", "tag": "ZIGGURATS & BABYLON"},
}

ELEMENTS = {
    "Fuego": {"color": "#E8553A", "dark": False},
    "Agua": {"color": "#3A8EE8", "dark": False},
    "Flora": {"color": "#5BB04A", "dark": False},
    "Rayo": {"color": "#F2C230", "dark": True},
    "Tierra": {"color": "#B07A45", "dark": False},
    "Espiritu": {"color": "#9B6BD6", "dark": False},
    "Sombra": {"color": "#4A3466", "dark": False},
    "Metal": {"color": "#8E9AA6", "dark": False},
    "Dragon": {"color": "#C9A23A", "dark": False},
    "Incoloro": {"color": "#D9CFB8", "dark": True},
    "Soporte": {"color": "#B8BEC6", "dark": True},
    "Marcial": {"color": "#B3243E", "dark": False},
    "Bestia": {"color": "#9BB82C", "dark": True},
    "Arcano": {"color": "#E0407F", "dark": False},
    "Espectro": {"color": "#3F8F8C", "dark": False},
    "Hielo": {"color": "#7FD1E8", "dark": True},
    "Mortal": {"color": "#F08A3C", "dark": False},
    "Roca": {"color": "#7C7468", "dark": False},
    "Sagrado": {"color": "#F7C6DD", "dark": True},
    "Veneno": {"color": "#8E3FB0", "dark": False},
    "Psíquico": {"color": "#9B6BD6", "dark": False},
    "Físico": {"color": "#B3243E", "dark": False},
    "Viento": {"color": "#A9D8B8", "dark": True},
}

STAGE_LABEL = {"Basico": "BÁSICO", "Fase 1": "FASE 1", "Fase 2": "FASE 2"}
FACTION_LABEL = {
    "Dios": "DIOS",
    "Héroe": "HÉROE",
    "Monstruo": "MONSTRUO",
    "Soberano": "SOBERANO",
    "Espíritu": "ESPÍRITU",
    "Sabio": "SABIO",
    "Pueblo": "PUEBLO",
}


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    r = int(round(r1 + (r2 - r1) * t))
    g = int(round(g1 + (g2 - g1) * t))
    b = int(round(b1 + (b2 - b1) * t))
    return f"#{r:02X}{g:02X}{b:02X}"


# Pixel-accurate CSS matching ReplicatedStorage/CardRenderer.luau (630 x 880 canvas, container-query scaled)
MYTH_CSS = """
<style>
@keyframes crCardEntry {
  0% { opacity: 0; transform: translateY(22px) scale(0.94); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes crHoloSweep {
  0% { transform: translateX(-140%) skewX(-24deg); opacity: 0; }
  35% { opacity: 0.58; }
  100% { transform: translateX(220%) skewX(-24deg); opacity: 0; }
}
@keyframes crMaxGlow {
  0%, 100% { box-shadow: 0 14px 34px rgba(0,0,0,.46), 0 0 18px rgba(230,195,92,.35); }
  50% { box-shadow: 0 18px 40px rgba(0,0,0,.55), 0 0 32px rgba(230,195,92,.72); }
}
.cr-card {
  position: relative;
  width: 100%;
  aspect-ratio: 630 / 880;
  container-type: inline-size;
  border-radius: 16px;
  overflow: hidden;
  background: linear-gradient(135deg, var(--cr-light), var(--cr-base) 50%, var(--cr-dark));
  border: var(--cr-stroke-w, 3px) solid var(--cr-stroke);
  box-shadow: 0 14px 34px rgba(0,0,0,.46);
  transition: transform .22s cubic-bezier(.2,.8,.25,1), box-shadow .22s ease;
  animation: crCardEntry .48s cubic-bezier(.2,.8,.25,1) both;
  animation-delay: var(--cr-delay, 0s);
  font-family: 'Montserrat', 'Segoe UI', system-ui, sans-serif;
  color: #2A2118;
  user-select: none;
}
.cr-card.is-max {
  animation: crCardEntry .48s cubic-bezier(.2,.8,.25,1) both, crMaxGlow 2.8s ease-in-out 0.6s infinite;
  animation-delay: var(--cr-delay, 0s), 0.6s;
}
.cr-card::after {
  content: "";
  position: absolute; inset: 0; z-index: 8; pointer-events: none;
  background: linear-gradient(108deg, transparent 28%, rgba(255,255,255,.36) 48%, rgba(230,195,92,.28) 55%, transparent 72%);
  transform: translateX(-140%) skewX(-24deg);
  opacity: 0;
}
.cr-card:hover {
  transform: translateY(-7px) scale(1.024);
  box-shadow: 0 24px 48px rgba(0,0,0,.64), 0 0 26px rgba(230,195,92,.28);
  z-index: 6;
}
.cr-card:hover::after {
  animation: crHoloSweep .82s ease forwards;
}
.ml-control-deck {
  background: linear-gradient(160deg, rgba(245,158,11,.09), rgba(16,22,30,.88) 55%);
  border: 1px solid rgba(255,255,255,.11);
  border-top: 3px solid #F59E0B;
  border-radius: 18px;
  padding: 12px 16px;
  margin-bottom: 12px;
  box-shadow: 0 12px 30px rgba(0,0,0,.28);
}
.cr-body-panel {
  position: absolute;
  left: 2.86%; top: 12.05%; width: 94.29%; height: 85.91%;
  border-radius: 2.86cqw;
  background: var(--cr-parchment);
  border: 0.48cqw solid var(--cr-panel-stroke);
  z-index: 1;
}
.cr-art {
  position: absolute;
  left: 4.76%; top: 13.41%; width: 90.48%; height: var(--cr-art-h, 36.14%);
  border-radius: 1.59cqw;
  border: 0.79cqw solid #E6C35C;
  overflow: hidden;
  background: linear-gradient(120deg, #FFFFFF, var(--cr-base));
  z-index: 2;
}
.cr-art img {
  width: 100%; height: 100%; object-fit: cover; display: block;
}
.cr-art-placeholder {
  width: 100%; height: 100%; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 2cqw; padding: 4cqw;
  text-align: center;
  background: linear-gradient(135deg, rgba(255,255,255,.35), rgba(0,0,0,.22));
}
.cr-art-placeholder-title {
  font-size: 5.2cqw; font-weight: 900; color: #FFFFFF;
  text-shadow: 0 0.4cqw 1cqw rgba(0,0,0,.55);
  line-height: 1.1;
}
.cr-civ-frame {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: fill !important; pointer-events: none; z-index: 4;
}
.cr-civ-logo {
  position: absolute; left: 2.86%; top: var(--cr-content-top, 50.68%); width: 94.28%; height: calc(97.9% - var(--cr-content-top, 50.68%));
  display: flex; align-items: center; justify-content: center;
  opacity: 0.16; mix-blend-mode: multiply; pointer-events: none; z-index: 2;
}
.cr-civ-logo img {
  width: 100%; height: 100%; object-fit: contain;
}
.cr-header {
  position: absolute;
  left: 5.2%; top: 3.2%; width: 89.6%; height: 8.2%;
  z-index: 5;
}
.cr-pill {
  position: absolute; right: 0; top: 0;
  display: inline-block;
  background: var(--cr-pill-bg);
  color: #FFFFFF;
  font-size: 2.1cqw; font-weight: 800; letter-spacing: .04em;
  padding: 0.45cqw 1.4cqw;
  border-radius: 99px;
  line-height: 1.15;
  white-space: nowrap; max-width: 45%; overflow: hidden; text-overflow: ellipsis;
}
.cr-evo {
  font-size: 2.0cqw; color: #FFFFFF; margin-top: 0.2cqw;
  text-shadow: 0 0.2cqw 0.5cqw rgba(0,0,0,.45);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 68%;
}
.cr-name-row {
  position: absolute; left: 0; top: 0.3cqw;
  width: 72%; height: 96%; display: flex; align-items: center; gap: 0.8cqw;
}
.cr-name {
  font-size: 5.6cqw; font-weight: 900; color: #FFFFFF; line-height: 1.02;
  text-shadow: 0 0.3cqw 0.8cqw rgba(0,0,0,.55);
  display: block; max-height: 11.8cqw;
  overflow: hidden;
  width: fit-content; max-width: 100%; flex: 0 1 auto;
}
.cr-max-badge {
  background: #E6C35C; color: #2A2118; border: 0.28cqw solid #2A2118;
  border-radius: 0.5cqw; padding: 0 1.2cqw; height: 6.8cqw;
  transform: skewX(-18deg);
  display: flex; align-items: center; justify-content: center;
  font-size: 2.9cqw; font-weight: 950; font-style: italic; flex-shrink: 0;
}
.cr-max-badge > span { transform: skewX(18deg); }
.cr-phase-wrap {
  position: relative; display: flex; align-items: center; flex-shrink: 0;
}
.cr-phase-badge {
  background: var(--cr-pill-bg); color: #FFFFFF; border: 0.25cqw solid rgba(255,255,255,0.45);
  border-radius: 0.6cqw; padding: 0 1.8cqw; height: 8.5cqw;
  transform: skewX(-18deg); position: relative; z-index: 2;
  display: flex; align-items: center; justify-content: center;
  font-size: 2.6cqw; font-weight: 800; flex-shrink: 0;
}
.cr-phase-badge.cr-phase-top { padding: 0 1.4cqw; font-size: 2.0cqw; background: var(--cr-dark); }
.cr-phase-badge > span { transform: skewX(18deg); }
.cr-phase-num {
  background: #FFFFFF; color: #2A2118; border-radius: 0.5cqw;
  height: 8.5cqw; padding: 0 1.2cqw 0 2.4cqw; margin-left: -1.8cqw;
  font-weight: 950; font-size: 3.6cqw; position: relative; z-index: 1;
  transform: skewX(-18deg); border: 0.2cqw solid rgba(0,0,0,0.25);
  display: flex; align-items: center; justify-content: center;
}
.cr-phase-num > i { font-style: normal; transform: skewX(18deg); }
.cr-hp-wrap {
  position: absolute; right: 0; bottom: 0;
  display: flex; align-items: baseline; gap: 0.7cqw;
  color: #FFFFFF; text-shadow: 0 0.3cqw 0.8cqw rgba(0,0,0,.55);
}
.cr-hp-lbl { font-size: 2.4cqw; font-weight: 800; }
.cr-hp-val { font-size: 6.0cqw; font-weight: 950; line-height: 0.95; }

.cr-content {
  position: absolute;
  left: 5.4%; top: var(--cr-content-top, 50.68%); width: 89.2%; height: var(--cr-content-h, 28.86%);
  display: flex; flex-direction: column; gap: 1.0cqw;
  overflow: hidden; z-index: 5;
}
.cr-hab {
  background: rgba(255, 246, 224, 0.80);
  border: 0.45cqw solid #C0392B;
  border-radius: 1.5cqw;
  padding: 1.1cqw 1.7cqw;
}
.cr-hab-head { display: flex; align-items: center; gap: 1.3cqw; margin-bottom: 0.5cqw; }
.cr-hab-tag {
  background: #C0392B; color: #FFFFFF; font-size: 2.1cqw; font-weight: 900;
  padding: 0.3cqw 1.1cqw; border-radius: 0.9cqw; letter-spacing: .04em; flex-shrink: 0;
}
.cr-hab-name {
  font-size: 3.3cqw; font-weight: 900; color: #A02A1E;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cr-hab-eff {
  font-size: 2.75cqw; line-height: 1.24; color: #2A2118; font-weight: 600;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.cr-atk {
  background: var(--atk-bg, rgba(255,255,255,.65));
  border: 0.45cqw solid var(--atk-bd, rgba(42,33,24,.35));
  border-radius: 1.5cqw;
  padding: 0.9cqw 1.4cqw;
}
.cr-atk-row {
  display: flex; align-items: center; justify-content: space-between; gap: 1.2cqw;
}
.cr-atk-cost { display: flex; align-items: center; gap: 0.45cqw; flex-shrink: 0; }
.cr-atk-name {
  flex: 1 1 auto; min-width: 0;
  font-size: 3.35cqw; font-weight: 900; color: #2A2118;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cr-atk-right { display: flex; align-items: center; gap: 1.1cqw; flex-shrink: 0; }
.cr-atk-dmg { font-size: 4.8cqw; font-weight: 950; color: #2A2118; line-height: 1; }
.cr-atk-eff {
  margin-top: 0.45cqw; font-size: 2.7cqw; line-height: 1.22; color: #2A2118; font-weight: 500;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.cr-trainer-eff {
  font-size: 3.5cqw; line-height: 1.32; color: #2A2118; font-weight: 600;
  padding: 1.2cqw 0.8cqw;
}

/* Energy / Attack Type Disc matching CardRenderer.Energy */
.cr-disc {
  display: inline-flex; align-items: center; justify-content: center;
  width: var(--d-sz, 4.8cqw); height: var(--d-sz, 4.8cqw);
  border-radius: 50%;
  background: linear-gradient(180deg, var(--d-col), var(--d-col-dk));
  border: 0.34cqw solid #FFFFFF;
  box-shadow: 0 0.25cqw 0.5cqw rgba(0,0,0,.28);
  flex-shrink: 0;
}
.cr-disc img {
  width: 62%; height: 62%; object-fit: contain; display: block;
}
.cr-disc.dark-glyph img {
  filter: brightness(0) saturate(100%) invert(11%) sepia(18%) saturate(850%) hue-rotate(350deg);
}

/* Civilizaciones 4-Box Matchup Footer matching CardRenderer.civFooter */
.cr-footer {
  position: absolute;
  left: 5.4%; bottom: 2.95%; width: 89.2%; height: 16.5%;
  display: flex; flex-direction: column; justify-content: flex-end; gap: 0.9cqw;
  z-index: 5;
}
.cr-mgrid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.25cqw;
  margin-top: 1.8cqw;
}
.cr-mbox {
  position: relative;
  height: 9.6cqw;
  background: rgba(42, 33, 24, 0.09);
  border: 0.32cqw solid rgba(42, 33, 24, 0.45);
  border-radius: 1.8cqw;
  display: flex; align-items: center; justify-content: center; flex-wrap: wrap;
  gap: 0.45cqw; padding: 2.2cqw 0.8cqw 0.8cqw;
}
.cr-mtab {
  position: absolute; top: 0; left: 50%; transform: translate(-50%, -50%);
  background: var(--cr-pill-bg);
  color: #FFFFFF; font-size: 1.85cqw; font-weight: 850; letter-spacing: .03em;
  padding: 0.35cqw 1.15cqw; border-radius: 99px;
  border: 0.28cqw solid rgba(255,255,255,.85);
  white-space: nowrap;
  text-shadow: 0 0.15cqw 0.3cqw rgba(0,0,0,.45);
}
.cr-mnone { font-size: 3.1cqw; font-weight: 800; color: rgba(42,33,24,.55); }
.cr-foot-id {
  font-size: 2.15cqw; font-weight: 800; color: #5A4A38; letter-spacing: .04em;
  display: flex; justify-content: space-between;
}
</style>
"""


def _html(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def _file_stamp(p: Path) -> tuple[int, int]:
    """(mtime_ns, size) of a file, or (0, 0). Passed into the cached loaders so a file that
    changes on disk (e.g. a new deploy) gets a fresh cache entry instead of the stale one."""
    try:
        st_ = p.stat()
        return st_.st_mtime_ns, st_.st_size
    except OSError:
        return 0, 0


@st.cache_data(show_spinner=False)
def _load_myth_cards_cached(stamp: tuple[int, int]) -> list[dict[str, Any]]:
    path = ROOT / "redesigned.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def load_myth_cards(preview: bool = False, language: str = "en") -> list[dict[str, Any]]:
    """Adapt the bilingual redesigned source without assigning legacy artwork to new IDs."""
    language = language if language in {"en", "es"} else "en"
    result = []
    assignments_path = ROOT / "art_assignments.json"
    assignments = json.loads(assignments_path.read_text(encoding="utf-8")) if assignments_path.is_file() else {}
    matchups_path = ROOT / "matchups.json"
    matchups = json.loads(matchups_path.read_text(encoding="utf-8")) if matchups_path.is_file() else {}
    for source in _load_myth_cards_cached(_file_stamp(ROOT / "redesigned.json")):
        civ = source.get("procedencia")
        if civ not in CIV_THEME or ((civ in VISIBLE_CIVS) == preview):
            continue
        text = source.get(language) or {}
        creature = source.get("categoria") == "Criatura"
        stage = {"Básico": "Basico", "Fase 1": "Fase 1", "Fase 2": "Fase 2"}.get(source.get("etapa"), "Basico")
        card = {"id": source["id"], "civ": civ, "cat": source.get("categoria"),
                "name": text.get("nombre", ""), "lore": text.get("lore", ""),
                "episode": text.get("episodio", ""), "art_file": assignments.get(source["id"], ""), "sec": source.get("seccion") or "",
                "stage": stage, "max": bool(source.get("EX")), "badge": "EX",
                "hp": source.get("PS") or 0, "ret": source.get("retirada") or 0,
                "pts": source.get("puntos") or 0, "lang": language, "redesigned": True,
                "category_label": source.get("categoria_en") if language == "en" else source.get("categoria"),
                "civ_label": text.get("civilizacion", civ), "eff": text.get("efecto", "")}
        if creature:
            type_keys = {"Fire": "Fuego", "Ice": "Hielo", "Leaf": "Flora", "Lightning": "Rayo", "Metal": "Metal", "Psychic": "Psíquico", "Physical": "Físico", "Rock": "Roca", "Shadow": "Sombra", "Water": "Agua", "Wind": "Viento"}
            if source["id"] in matchups:
                card.update({key: [type_keys.get(t, t) for t in values] for key, values in matchups[source["id"]].items()})
                card["matchups_available"] = True
            card["atks"] = [{"n": text.get("accion", ""), "e": text.get("efecto", ""),
                             "d": source.get("dano") or 0, "t": source.get("seccion"),
                             "cost": {"Incoloro": source.get("energia") or 0}}]
            if stage != "Basico":
                card["evo"] = card["name"]
        result.append(card)
    return result


@cache_art
def _myth_asset_b64_cached(rel_path: str, stamp: tuple[int, int]) -> str:
    p = (STATIC_DIR / rel_path).resolve()
    if not p.is_file():
        return ""
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}.get(p.suffix.lower(), "image/png")
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def _myth_asset_b64(rel_path: str) -> str:
    return _myth_asset_b64_cached(rel_path, _file_stamp((STATIC_DIR / rel_path).resolve()))


@cache_art
def _myth_thumbnail_cached(rel_path: str, stamp: tuple[int, int], max_size: int) -> str:
    """Compact artwork for small cards; originals remain available for inspection."""
    path = (STATIC_DIR / rel_path).resolve()
    if not path.is_file():
        return ""
    try:
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source)
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            if image.mode not in ("RGB", "RGBA"):
                image = image.convert("RGBA" if "transparency" in image.info else "RGB")
            output = io.BytesIO()
            image.save(output, format="WEBP", quality=82, method=4)
        return "data:image/webp;base64," + base64.b64encode(output.getvalue()).decode("ascii")
    except (OSError, ValueError):
        return _myth_asset_b64(rel_path)


# Static, high-res card art and frames built by scripts/build_myth_art.py. Streamlit
# serves ./static at /app/static, so cards reference these files by URL: browsers
# download and cache them and the server holds no image data in memory.
_STATIC_MYTHS = Path(__file__).resolve().parents[1] / "static" / "myths"
_static_index: dict[str, tuple[int | None, dict[str, int]]] = {}


def _static_url(kind: str, filename: str) -> str:
    """URL for static/myths/<kind>/<filename>, or "" if it has not been built."""
    folder = _STATIC_MYTHS / kind
    try:
        stamp = folder.stat().st_mtime_ns
    except OSError:
        return ""
    cached = _static_index.get(kind)
    if cached is None or cached[0] != stamp:
        files = {e.name: e.stat().st_mtime_ns // 1_000_000_000 for e in os.scandir(folder) if e.is_file()}
        _static_index[kind] = cached = (stamp, files)
    version = cached[1].get(filename)
    return f"app/static/myths/{kind}/{filename}?v={version}" if version is not None else ""


_ART_PREFIX_FALLBACK = {"GRE-": "GRC-", "ROM-": "C02-", "MES-": "C19-", "PER-": "C14-"}


def _art_url(art_file: str) -> str:
    stem = Path(art_file).stem
    url = _static_url("art", f"{stem}.jpg")
    if url:
        return url
    for new_p, old_p in _ART_PREFIX_FALLBACK.items():
        if stem.startswith(new_p):
            url = _static_url("art", f"{old_p}{stem[len(new_p):]}.jpg")
            if url:
                return url
    return ""


def _myth_thumbnail(rel_path: str, max_size: int = 512) -> str:
    return _myth_thumbnail_cached(rel_path, _file_stamp((STATIC_DIR / rel_path).resolve()), max_size)


def get_civ_pack_uri(civ_name: str) -> str:
    theme = CIV_THEME.get(civ_name)
    if not theme:
        return ""
    return _myth_asset_b64(f"packs/civ/png/{theme['pack']}")


def _energy_disc(el_name: str | None, size_cqw: float = 4.8) -> str:
    key = str(el_name or "Incoloro")
    info = ELEMENTS.get(key, ELEMENTS["Incoloro"])
    col = info["color"]
    col_dk = _lerp_hex(col, "#000000", 0.22)
    src = _myth_asset_b64(f"element-icons/svg/{key}.svg") or _myth_asset_b64(f"element-icons/png/{key}.png")
    dark_cls = " dark-glyph" if info["dark"] else ""
    img_tag = f'<img src="{src}" alt="{html.escape(key)}"/>' if src else html.escape(key[:2])
    return (
        f'<span class="cr-disc{dark_cls}" style="--d-sz:{size_cqw:.2f}cqw;--d-col:{col};--d-col-dk:{col_dk};" '
        f'title="{html.escape(key)}">{img_tag}</span>'
    )


def _format_energy_text(text: str) -> str:
    escaped = html.escape(text)
    disc = _energy_disc("Incoloro", 2.9)
    # Replace "1E", "+2E" -> "1 [disc]" matching CardRenderer.EnergyText
    escaped = re.sub(r"([+\-(]*\d+)E(\b|[.,;)])", lambda m: f"{m.group(1)}{disc}{m.group(2)}", escaped)
    return escaped


def _cost_order(cost: dict[str, Any] | None) -> list[str]:
    if not isinstance(cost, dict):
        return []
    out: list[str] = []
    for k, v in cost.items():
        n = int(v) if isinstance(v, (int, float)) else 1
        out.extend([str(k)] * min(n, 4))
    out.sort(key=lambda x: (1 if x == "Incoloro" else 0, x))
    return out


@st.cache_data(show_spinner=False)
def _civ_logo_b64(logo_file: str) -> str:
    p = Path(__file__).resolve().parent.parent / "static" / "civ-logos" / logo_file
    if not p.is_file():
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def _render_card_html(card: dict[str, Any], large: bool = False, delay_s: float = 0.0) -> str:
    civ = str(card.get("civ") or "Grecia")
    cat = str(card.get("cat") or "Criatura")
    is_creature = cat in {"Criatura", "Fosil"}

    # Exact CardRenderer.Render color selection
    base_col = CIV_COLORS.get(civ if is_creature else cat, CIV_COLORS.get(civ, "#3E78B8"))
    light_col = _lerp_hex(base_col, "#FFFFFF", 0.25)
    dark_col = _lerp_hex(base_col, "#000000", 0.40)
    parchment = _lerp_hex(base_col, "#FFFFFF", 0.84)
    panel_stroke = _lerp_hex(base_col, "#000000", 0.30)
    pill_bg = _lerp_hex(base_col, "#000000", 0.45)

    lang = card.get("lang", "en")
    is_max = bool(card.get("max")) or ("MAX" in str(card.get("name", "")))
    stroke_col = "#E6C35C" if is_max else _lerp_hex(base_col, "#000000", 0.55)
    stroke_w = "4px" if is_max else "3px"

    # Frame overlay (full opacity 1.0 just like CardRenderer.CivFrames)
    theme = CIV_THEME.get(civ, CIV_THEME["Grecia"])
    frame_src = _static_url("frames", theme["frame"]) or (_myth_asset_b64 if large else _myth_thumbnail)(f"card-frames/png/{theme['frame']}")
    logo_map = {

        "Grecia": "greece_emblem.jpg", "Roma": "rome_emblem.jpg", "Mesopotamia": "mesopotamia_emblem.jpg",
        "Persia": "persia_emblem.jpg", "Egipto": "egypt_emblem.jpg", "Maya": "maya_emblem.jpg",
        "China": "china_emblem.jpg", "Nordicos": "norse_emblem.jpg", "Inca": "inca_emblem.jpg",
        "Japon": "japan_emblem.jpg", "Aksum": "aksum_emblem.jpg", "Zimbabwe": "zimbabwe_emblem.jpg",
    }
    logo_file = logo_map.get(civ, "")
    logo_src = _civ_logo_b64(logo_file) if logo_file else ""
    logo_scale = ' style="transform:scale(1.28)"' if civ == "Persia" else ""
    logo_html = f'<div class="cr-civ-logo"><img src="{logo_src}" alt=""{logo_scale}></div>' if logo_src else ""
    frame_html = f'<img src="{frame_src}" class="cr-civ-frame" alt=""/>' if frame_src else ""

    # Header: stage/faction pill + evolvesFrom + name + MAX badge + PS HP
    facs = card.get("fac") or []
    fac_suffix = (" · " + " · ".join(FACTION_LABEL.get(f, str(f).upper()) for f in facs)) if facs else ""
    if cat == "Fosil":
        pill_txt = "FÓSIL"
    elif is_creature:
        pill_txt = STAGE_LABEL.get(str(card.get("stage") or "Basico"), "BÁSICO") + fac_suffix
    else:
        pill_txt = cat.upper()

    evo_html = (
        f'<div class="cr-evo">{"Evolves from" if lang == "en" else "Evoluciona de"} <b>{html.escape(str(card["evo"]))}</b></div>'
        if is_creature and card.get("evo")
        else ""
    )
    name = html.escape(str(card.get("name") or card.get("id")))
    max_badge = '<span class="cr-max-badge">MAX</span>' if is_max else ""
    hp_html = (
        f'<div class="cr-hp-wrap"><span class="cr-hp-lbl">{"HP" if lang == "en" else "PS"}</span><span class="cr-hp-val">{int(card["hp"])}</span></div>'
        if is_creature and card.get("hp")
        else ""
    )

    # Art window (318/880 = 36.14% for creatures, 390/880 = 44.32% for trainers)
    art_h = "36.14%" if is_creature else "44.32%"
    content_top = "50.68%" if is_creature else "58.86%"
    content_h = "29.5%" if is_creature else "28.5%"

    art_file = card.get("art_file") or ""
    art_src = (_art_url(art_file) or (_myth_asset_b64 if large else _myth_thumbnail)(f"card-art/{art_file}")) if art_file else ""
    if art_src:
        art_inner = f'<img src="{art_src}" alt="{name}" loading="lazy"/>'
    else:
        sec_disc = _energy_disc(card.get("sec") or ("Soporte" if not is_creature else "Incoloro"), 15.0)
        art_inner = (
            f'<div class="cr-art-placeholder">'
            f'{sec_disc}'
            f'<div class="cr-art-placeholder-title">{name}</div>'
            f'</div>'
        )

    # Content area: Ability + Type-tinted Attacks (creatures) OR Effect text (trainers)
    content_parts: list[str] = []
    if is_creature:
        hab = card.get("hab")
        if isinstance(hab, dict) and (hab.get("Nombre") or hab.get("Efecto")):
            h_name = html.escape(str(hab.get("Nombre") or ""))
            h_eff = _format_energy_text(str(hab.get("Efecto") or ""))
            content_parts.append(
                f'<div class="cr-hab">'
                f'<div class="cr-hab-head"><span class="cr-hab-tag">HABILIDAD</span><span class="cr-hab-name">{h_name}</span></div>'
                f'<div class="cr-hab-eff">{h_eff}</div>'
                f'</div>'
            )
        for a in (card.get("atks") or [])[:2]:
            atk_type = a.get("t")
            t_info = ELEMENTS.get(str(atk_type)) if atk_type else None
            atk_bg = _lerp_hex(t_info["color"], "#FFFFFF", 0.82) if t_info else "rgba(255,255,255,0.65)"
            atk_bd = _lerp_hex(t_info["color"], "#000000", 0.12) if t_info else "rgba(42,33,24,0.35)"

            costs = _cost_order(a.get("cost"))
            cost_html = "".join(_energy_disc(c, 4.4) for c in costs) if costs else '<span style="font-size:3.2cqw;font-weight:800;">—</span>'
            type_badge = _energy_disc(atk_type, 4.9) if atk_type else ""
            dmg_val = a.get("d")
            dmg_str = f"{int(dmg_val)}" if isinstance(dmg_val, (int, float)) and dmg_val > 0 else ""
            eff_str = _format_energy_text(str(a.get("e") or ""))
            eff_div = f'<div class="cr-atk-eff">{eff_str}</div>' if eff_str else ""

            content_parts.append(
                f'<div class="cr-atk" style="--atk-bg:{atk_bg};--atk-bd:{atk_bd};">'
                f'<div class="cr-atk-row">'
                f'<span class="cr-atk-cost">{cost_html}</span>'
                f'<span class="cr-atk-name">{html.escape(str(a.get("n") or "Ataque"))}</span>'
                f'<span class="cr-atk-right">{type_badge}<span class="cr-atk-dmg">{dmg_str}</span></span>'
                f'</div>{eff_div}</div>'
            )
    else:
        eff_txt = _format_energy_text(str(card.get("eff") or ""))
        content_parts.append(f'<div class="cr-trainer-eff">{eff_txt}</div>')

    # Footer: Exact 4-Box Civilizaciones Matchup Footer for Creatures
    if is_creature:
        def _mbox(title: str, items: list[str], unknown: bool = False) -> str:
            if unknown:
                inner = '<span class="cr-mnone">?</span>'
            elif not items:
                inner = '<span class="cr-mnone">—</span>'
            else:
                inner = "".join(_energy_disc(x, 3.35) for x in items[:6])
            return f'<div class="cr-mbox" title="{html.escape(("Data unavailable" if lang == "en" else "Datos no disponibles") if unknown else title)}"><span class="cr-mtab">{title}</span>{inner}</div>'

        unknown = bool(card.get("redesigned") and not card.get("matchups_available"))
        ret_n = int(card.get("ret") or 0)
        ret_list = ["Incoloro"] * min(ret_n, 4)
        footer_inner = (
            f'<div class="cr-mgrid">'
            f'{_mbox("WEAK +20" if lang == "en" else "DÉBIL +20", card.get("weak") or [], unknown)}'
            f'{_mbox("RESIST −20" if lang == "en" else "RESISTE −20", card.get("res") or [], unknown)}'
            f'{_mbox("IMMUNE" if lang == "en" else "INMUNE", card.get("imm") or [], unknown)}'
            f'{_mbox("RETREAT" if lang == "en" else "RETIRADA", ret_list)}'
            f'</div>'
        )
    else:
        footer_inner = ""

    cid_esc = html.escape(str(card.get("id", "")))
    civ_esc = html.escape(str(card.get("civ_label") or civ).upper())
    extra_style = "max-width:570px;margin:0 auto 48px;" if large else ""
    max_cls = " is-max" if is_max else ""

    raw_name = str(card.get("name") or "")
    if max_badge:
        raw_name = re.sub(r"\s+(MAX|EX)$", "", raw_name, flags=re.IGNORECASE)
    name_esc = html.escape(raw_name)
    max_badge_html = f'<span class="cr-max-badge"><span>{html.escape(card.get("badge", "MAX"))}</span></span>' if max_badge else ""
    phase_txt = ({"Basico": "BASIC", "Fase 1": "STAGE 1", "Fase 2": "STAGE 2"} if lang == "en" else STAGE_LABEL).get(card.get("stage"), "BASIC" if lang == "en" else "BÁSICO")
    _pm = re.match(r"^(.*?)\s+(\d+)$", phase_txt)
    if _pm:
        phase_badge_html = f'<span class="cr-phase-wrap"><span class="cr-phase-badge cr-phase-top"><span>{html.escape(_pm.group(1))}</span></span><span class="cr-phase-num"><i>{html.escape(_pm.group(2))}</i></span></span>' if is_creature else ""
    else:
        phase_badge_html = f'<span class="cr-phase-badge"><span>{html.escape(phase_txt)}</span></span>' if is_creature else ""
    stars_html = "★" * int(card.get("rarity") or 1)
    return (
        f'<div class="cr-card{max_cls}" style="--cr-base:{base_col};--cr-light:{light_col};--cr-dark:{dark_col};'
        f'--cr-parchment:{parchment};--cr-panel-stroke:{panel_stroke};--cr-pill-bg:{pill_bg};'
        f'--cr-stroke:{stroke_col};--cr-stroke-w:{stroke_w};--cr-delay:{delay_s:.2f}s;'
        f'--cr-art-h:{art_h};--cr-content-top:{content_top};--cr-content-h:{content_h};{extra_style}">'
        f'<div class="cr-body-panel"></div>'
        f'<div class="cr-art">{art_inner}</div>'
        f'{logo_html}'
        f'{frame_html}'
        f'<div class="cr-header">'
        f'<div class="cr-pill">{html.escape(str(card.get("category_label") or cat).upper())}</div>'
        f'<div class="cr-name-row">{phase_badge_html}<span class="cr-name">{name_esc}</span>{max_badge_html}</div>'
        f'{hp_html}'
        f'</div>'
        f'<div class="cr-content">{"".join(content_parts)}</div>'
        f'<div class="cr-footer">{footer_inner}'
        f'<div class="cr-foot-id"><span>{cid_esc} &nbsp;&middot;&nbsp; {civ_esc}</span><span>{stars_html}</span></div>'
        f'</div>'
        f'</div>'
    )


@st.dialog("Myths & Legends TCG — Card Inspector", width="large")
def _inspect_myth_dialog(card: dict[str, Any]) -> None:
    civ = str(card.get("civ") or "Grecia")
    accent = CIV_COLORS.get(civ, "#F59E0B")
    art_file = card.get("art_file") or ""
    art = (_art_url(art_file) or _myth_thumbnail(f"card-art/{art_file}", 1000)) if art_file else ""
    backdrop = f'url("{art}")' if art else "none"
    art_only = st.session_state.get(f"myth_inspector_art_{card['id']}", False)
    overlay = "transparent" if art_only else "linear-gradient(90deg,rgba(15,14,17,.94),rgba(15,14,17,.84))"
    _html(f"""
    <style>
    [data-testid="stDialog"]:has(.myth-inspector-marker) > div:has([role="dialog"]) {{width:min(calc(100vw - 104px),1400px) !important; max-width:calc(100% - 104px) !important; overflow:visible !important;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] {{position:relative; width:100% !important; max-width:100% !important; max-height:none !important; overflow:visible !important; background:#141316; isolation:isolate;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"]::before {{content:""; position:absolute; inset:0; border-radius:inherit; z-index:-1; background:{backdrop} center 30% / cover; pointer-events:none;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"]::after {{content:""; position:absolute; inset:0; border-radius:inherit; z-index:-1; background:{overlay}; pointer-events:none;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) .myth-inspector-card {{opacity:{0 if art_only else 1}; pointer-events:{'none' if art_only else 'auto'};}}
    @media (orientation: portrait) {{ [data-testid="stDialog"]:has(.myth-inspector-marker) [data-testid="stHorizontalBlock"]:has(.myth-inspector-card) {{position:relative;}} [data-testid="stDialog"]:has(.myth-inspector-marker) [data-testid="stColumn"]:has(.myth-details) {{position:{'absolute' if art_only else 'relative'}; top:{'16px' if art_only else 'auto'}; width:100% !important;}} }}
    [data-testid="stDialog"]:has(.myth-inspector-marker) .st-key-myth_art_toggle {{position:sticky; bottom:0; margin-left:auto; width:max-content; z-index:3;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] > h2[slot="title"] {{position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] > button[aria-label="Close"] {{top:0; right:-48px; width:36px; height:36px; color:#fff; background:linear-gradient(145deg,#ff7181,#e82546 48%,#a50d29); border:2px solid #08080b; border-radius:8px; box-shadow:inset 0 1px 0 #ffadb5,inset 0 -3px 0 #79091e,0 3px 7px #0009; z-index:2;}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] > button[aria-label="Close"] svg {{width:22px; height:22px; filter:drop-shadow(1px 0 0 #000) drop-shadow(-1px 0 0 #000) drop-shadow(0 1px 0 #000) drop-shadow(0 -1px 0 #000);}}
    [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] > h2[slot="title"] + div {{max-height:calc(100dvh - 64px); min-height:min(700px,calc(100dvh - 64px)); overflow-y:auto; overflow-x:hidden;}}
    .myth-details {{color:#f5f3ee; font-size:clamp(21px,1.6vw,26px); overflow-wrap:anywhere;}}
    .myth-kicker {{font-size:clamp(19px,1.5vw,23px); font-weight:900; letter-spacing:.1em; color:{accent}; border-bottom:4px solid {accent}; padding-bottom:14px;}}
    .myth-details h2 {{font-size:clamp(36px,3.4vw,52px); line-height:1.1; margin:14px 0;}}
    .myth-chips {{display:flex; flex-wrap:wrap; gap:8px; margin-bottom:20px;}}
    .myth-chips .k-chip {{font-size:clamp(17px,1.25vw,20px) !important; padding:8px 12px !important;}}
    .myth-section {{margin:15px 0; padding:12px 14px; background:rgba(15,14,17,.55); border-left:3px solid {accent}; border-radius:0 8px 8px 0; line-height:1.5;}}
    .myth-attack-head,.myth-icons {{display:flex; align-items:center; flex-wrap:wrap; gap:6px;}}
    .myth-details .cr-disc {{--d-sz:40px !important; flex:none;}}
    .myth-matchups {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin:18px 0;}}
    .myth-matchup {{padding:10px; background:rgba(15,14,17,.65); border:1px solid #ffffff25; border-radius:8px;}}
    .myth-matchup-label {{font-size:16px; font-weight:900; letter-spacing:.06em; color:#c9c1b9; margin-bottom:8px;}}
    @media(max-width:767px) {{
      [data-testid="stDialog"]:has(.myth-inspector-marker) > div:has([role="dialog"]) {{width:calc(100vw - 32px) !important; max-width:calc(100% - 32px) !important;}}
      [data-testid="stDialog"]:has(.myth-inspector-marker) [role="dialog"] > button[aria-label="Close"] {{top:-42px; right:0;}}
      .myth-matchups {{grid-template-columns:1fr;}}
    }}
    </style><span class="myth-inspector-marker"></span>
    """)
    st.markdown(MYTH_CSS, unsafe_allow_html=True)
    left, right = st.columns([1.05, 1.15], gap="small")
    with left:
        _html('<div class="myth-inspector-card">' + _render_card_html(card, large=True) + '</div>')
    with right:
        esc = lambda value: html.escape(str(value))
        facs = ", ".join(card.get("fac") or [])
        lang = card.get("lang", "en")
        stage_labels = {"Basico": "Basic", "Fase 1": "Stage 1", "Fase 2": "Stage 2"} if lang == "en" else {"Basico": "Básico", "Fase 1": "Fase 1", "Fase 2": "Fase 2"}
        chips = [esc(stage_labels.get(card.get("stage"), card.get("category_label") or ""))] if card.get("cat") == "Criatura" else [esc(card.get("category_label") or "")]
        if card.get("hp"):
            chips.append(f'{"HP" if lang == "en" else "PS"}: {int(card["hp"])}')
        if facs:
            chips.append(f'FACTION: {esc(facs)}')
        if card.get("evo"):
            chips.append(f'{"EVOLVES FROM" if lang == "en" else "EVOLUCIONA DE"}: {esc(card["evo"])}')
        if card.get("pts"):
            chips.append(f'{"KO POINTS" if lang == "en" else "PUNTOS POR DERROTA"}: {int(card["pts"])}')
        details = [f'<div class="myth-kicker">{esc(card.get("id", ""))} &bull; {esc(str(card.get("civ_label") or civ).upper())} &bull; {esc(str(card.get("category_label") or card.get("cat") or "").upper())}</div>', f'<h2>{esc(card.get("name") or "")}</h2><p>{esc(card.get("episode") or "")}</p>', '<div class="myth-chips">' + ''.join(f'<span class="k-chip">{chip}</span>' for chip in chips) + '</div>']
        hab = card.get("hab")
        if isinstance(hab, dict) and (hab.get("Nombre") or hab.get("Efecto")):
            details.append(f'<div class="myth-section"><strong>Ability — {esc(hab.get("Nombre") or "")}</strong><br>{esc(hab.get("Efecto") or "")}</div>')
        for attack in card.get("atks") or []:
            costs = ''.join(_energy_disc(cost) for cost in _cost_order(attack.get("cost")))
            atype = _energy_disc(attack.get("t")) if attack.get("t") else ""
            damage = f'<strong>{int(attack["d"])} {"DMG" if lang == "en" else "DAÑO"}</strong>' if isinstance(attack.get("d"), (int, float)) and attack["d"] > 0 else ""
            details.append(f'<div class="myth-section"><div class="myth-attack-head">{costs} <strong>{esc(attack.get("n") or "Attack")}</strong> {atype} {damage}</div>{esc(attack.get("e") or "Direct strike.")}</div>')
        if card.get("eff") and card.get("cat") != "Criatura":
            details.append(f'<div class="myth-section"><strong>{"Card Effect" if lang == "en" else "Efecto"}</strong><br>{esc(card["eff"])}</div>')
        if card.get("cat") in {"Criatura", "Fosil"}:
            boxes = []
            matchup_labels = (("WEAK (+20)", "weak"), ("RESIST (−20)", "res"), ("IMMUNE", "imm")) if lang == "en" else (("DÉBIL (+20)", "weak"), ("RESISTE (−20)", "res"), ("INMUNE", "imm"))
            for label, key in matchup_labels:
                unknown = card.get("redesigned") and not card.get("matchups_available")
                icons = ("?" if unknown else (''.join(_energy_disc(item) for item in card.get(key) or []) or '—'))
                boxes.append(f'<div class="myth-matchup"><div class="myth-matchup-label">{label}</div><div class="myth-icons">{icons}</div></div>')
            details.append('<div class="myth-matchups">' + ''.join(boxes) + '</div>')
            if unknown:
                details.append('<p>' + ('Matchup data unavailable.' if lang == 'en' else 'Datos de enfrentamiento no disponibles.') + '</p>')
            details.append(f'<p>{"Retreat cost" if lang == "en" else "Coste de retirada"}: {int(card.get("ret") or 0)}</p>')
        if card.get("lore"):
            details.append(f'<p>📜 {"History" if lang == "en" else "Historia"}: {esc(card["lore"])}</p>')
        _html('<div class="myth-details">' + ''.join(details) + '</div>')

        if civ in VISIBLE_CIVS:
            st.divider()
            deck = st.session_state.setdefault("myth_deck", {})
            cur_qty = deck.get(card["id"], 0)
            total = sum(deck.values())
            b1, b2 = st.columns(2, gap="small")
            with b1:
                if st.button(f"+ ADD TO 20-CARD DECK ({cur_qty}/{MAX_COPIES})", key=f"dlg_add_{card['id']}", width="stretch"):
                    if cur_qty < MAX_COPIES and total < DECK_SIZE:
                        deck[card["id"]] = cur_qty + 1
                        st.rerun()
                    else:
                        st.warning(f"Deck limit reached (max {MAX_COPIES} copies / {DECK_SIZE} total).")
            with b2:
                if cur_qty > 0 and st.button("− REMOVE FROM DECK", key=f"dlg_rem_{card['id']}", width="stretch"):
                    if cur_qty <= 1:
                        deck.pop(card["id"], None)
                    else:
                        deck[card["id"]] = cur_qty - 1
                    st.rerun()

    if st.button("Show card" if art_only else "Show art", key="myth_art_toggle", disabled=not bool(art)):
        st.session_state[f"myth_inspector_art_{card['id']}"] = not art_only
        st.rerun(scope="fragment")


def render_myth_tcg_viewer(preview: bool = False) -> None:
    """Interactive Card Previewer & 20-Card Deck Builder matching Roblox Studio CardRenderer."""
    st.markdown(MYTH_CSS, unsafe_allow_html=True)
    scope = "preview_" if preview else ""
    language = (st.radio("Card language", ["English", "Español"], horizontal=True, key=scope + "myth_card_language")
                if preview else st.session_state.get("myth_card_language", "English"))
    cards = load_myth_cards(preview=preview, language="es" if language == "Español" else "en")
    civ_options = tuple(civ for civ in (("Inca",) + tuple(c for c in CIV_THEME if c != "Inca") if preview else VISIBLE_CIVS) if any(card.get("civ") == civ for card in cards))
    if not cards:
        st.info("Myths & Legends TCG card catalog not loaded.")
        return

    if "myth_deck" not in st.session_state:
        st.session_state.myth_deck = {}
    if "myth_hand" not in st.session_state:
        st.session_state.myth_hand = []

    id_map = {c["id"]: c for c in cards}
    if not preview:
        st.session_state.myth_deck = {cid: qty for cid, qty in st.session_state.myth_deck.items() if cid in id_map}
        st.session_state.myth_hand = [cid for cid in st.session_state.myth_hand if cid in id_map]

    # ==================== SECTION 1: BOOSTER PACK OPENING TRIAL ====================
    with section('myth_booster_pack_trial', '01 • BOOSTER PACK TRIAL', 'Open a 5-Card Civilization Booster', 'Pick an ancient empire and rip open a foil booster to preview live pulls with authentic Roblox card frames & artwork.'):
        with st.container():
            _html(
                """
                <style>
                @keyframes mlPackFloat {
                  0%, 100% { transform: translateY(0) rotate(-1.5deg); }
                  50% { transform: translateY(-9px) rotate(1.5deg); }
                }
                @keyframes mlGoldHalo {
                  0%, 100% { box-shadow: 0 0 22px rgba(230,195,92,.55), 0 0 42px rgba(245,158,11,.35); }
                  50% { box-shadow: 0 0 38px rgba(230,195,92,.95), 0 0 68px rgba(245,158,11,.6); }
                }
                .ml-pack-stage {
                  display: flex; align-items: center; justify-content: center; gap: 28px; flex-wrap: wrap;
                  padding: 20px 24px; border-radius: 22px; margin-bottom: 18px;
                  background: radial-gradient(circle at 25% 50%, rgba(245,158,11,.20), rgba(14,18,26,.92) 65%);
                  border: 1px solid rgba(255,255,255,.12);
                }
                .ml-pack-img {
                  width: min(340px, 65vw); border-radius: 14px;
                  box-shadow: 0 22px 48px rgba(0,0,0,.65), 0 0 28px rgba(245,158,11,.32);
                  animation: mlPackFloat 3.4s ease-in-out infinite;
                  transition:filter .2s ease;
                }
                .ml-pack-img:hover {filter:brightness(1.15) drop-shadow(0 0 18px rgba(245,158,11,.65)); animation-play-state:paused;}
                .ml-pull-wrap {
                  opacity: 0;
                  animation: var(--reveal-animation) 0.72s cubic-bezier(.22,.82,.26,1) forwards;
                  animation-delay: var(--delay, 0s);
                  border-radius: 16px;
                }
                .ml-pull-wrap.is-hit .cr-card {
                  animation: mlGoldHalo 2.4s ease-in-out 1s infinite;
                }
                .ml-pull-badge {
                  display: inline-block; font-size: 10px; font-weight: 900; letter-spacing: .12em;
                  padding: 3px 9px; border-radius: 99px; margin-bottom: 7px;
                }
                </style>
                """
            )

            if scope + "myth_pack_ids" not in st.session_state:
                st.session_state[scope + "myth_pack_ids"] = []
            if scope + "myth_pack_nonce" not in st.session_state:
                st.session_state[scope + "myth_pack_nonce"] = 0

            pack_civs = list(civ_options)
            if st.session_state.get(scope + "ml_pack_civ") not in pack_civs:
                st.session_state[scope + "ml_pack_civ"] = pack_civs[0]

            mp1, mp2, mp3 = st.columns([1.3, 1.0, 1.0], gap="medium")
            with mp1:
                if preview:
                    pack_civ = st.selectbox("Choose Civilization Booster", pack_civs, key=scope + "ml_pack_civ")
                else:
                    pack_civ = st.segmented_control(
                        "Choose Civilization Booster",
                        pack_civs,
                        key=scope + "ml_pack_civ",
                    ) or pack_civs[0]
            if st.session_state.get(scope + "myth_revealed_civ") != pack_civ:
                st.session_state[scope + "myth_pack_ids"] = []
                st.session_state[scope + "myth_revealed_civ"] = pack_civ
            with mp2:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                rip_myth = st.button(f"✨ OPEN {pack_civ.upper()} BOOSTER (5 CARDS)", key=scope + "ml_rip_btn", width="stretch")
            with mp3:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if not preview and st.session_state[scope + "myth_pack_ids"] and st.button("➕ ADD PULLED CARDS TO DECK", key=scope + "ml_add_pack_btn", width="stretch"):
                    for cid in st.session_state[scope + "myth_pack_ids"]:
                        cur = st.session_state.myth_deck.get(cid, 0)
                        if cur < MAX_COPIES and sum(st.session_state.myth_deck.values()) < DECK_SIZE:
                            st.session_state.myth_deck[cid] = cur + 1
                    st.toast("Added pulled cards to your 20-card deck!")
                    st.rerun()

            pack_uri = get_civ_pack_uri(pack_civ)
            civ_accent = CIV_COLORS.get(pack_civ, "#F59E0B")

            if rip_myth or (not preview and st.session_state.pop("myth_open_requested", False)):
                pool = [c for c in cards if c.get("civ") == pack_civ]
                hits = [c for c in pool if c.get("max") or c.get("hab") or (c.get("hp") or 0) >= 130]
                normal = [c for c in pool if c not in hits]
                picks: list[dict[str, Any]] = []
                if len(normal) >= 4:
                    picks.extend(random.sample(normal, 4))
                else:
                    picks.extend(random.sample(pool, min(4, len(pool))))
                hit_candidates = [c for c in hits if c not in picks] or [c for c in pool if c not in picks]
                if hit_candidates:
                    picks.append(random.choice(hit_candidates))
                st.session_state[scope + "myth_pack_ids"] = [c["id"] for c in picks]
                st.session_state[scope + "myth_pack_nonce"] += 1

            if not st.session_state[scope + "myth_pack_ids"]:
                pack_img = f'<img src="{pack_uri}" class="ml-pack-img" alt="{pack_civ} Booster"/>' if pack_uri else ""
                if preview and not pack_uri:
                    from kessoku_site.expansion_preview import placeholder_pack
                    pack_img = placeholder_pack(pack_civ, civ_accent, "MYTHS & LEGENDS")
                _html(
                    f"""
                    <div class="ml-pack-stage">
                      {pack_img}
                      <div style="max-width:460px;">
                        <div style="font-size:11px;font-weight:900;letter-spacing:.16em;color:{civ_accent};">CIVILIZACIONES &bull; SOBRE · 5 CARTAS</div>
                        <h3 style="margin:6px 0 8px;font-size:28px;font-weight:950;color:#F5F3EE;">Test-Open a {pack_civ} Booster Pack</h3>
                        <p style="margin:0;font-size:13.5px;color:#C8D0DC;line-height:1.55;">
                          Rip open a 5-card <strong>{pack_civ}</strong> booster featuring authentic card frames, available mythology artwork, attack-type badges, and a guaranteed high-tier centerpiece in slot #5.
                        </p>
                      </div>
                    </div>
                    """
                )
            else:
                nonce = st.session_state[scope + "myth_pack_nonce"]
                mini_pack = f'<img src="{pack_uri}" style="width:86px;border-radius:10px;box-shadow:0 12px 26px rgba(0,0,0,.6);" alt="{pack_civ}"/>' if pack_uri else ""
                _html(
                    f"""
                    <style>
                    @keyframes mlCardDeal{nonce} {{
                      0% {{ opacity:0; transform:perspective(950px) translateY(38px) rotateY(170deg) scale(.8); filter:brightness(1.75); }}
                      65% {{ opacity:1; transform:perspective(950px) translateY(-6px) rotateY(-8deg) scale(1.03); filter:brightness(1.16); }}
                      100% {{ opacity:1; transform:perspective(950px) translateY(0) rotateY(0) scale(1); filter:brightness(1); }}
                    }}
                    </style>
                    <div class="ml-pack-stage" style="padding:14px 20px;">
                      {mini_pack}
                      <div>
                        <div style="font-size:11px;font-weight:900;letter-spacing:.15em;color:#E6C35C;">BOOSTER #{nonce} OPENED &bull; {pack_civ.upper()} (5 CARDS)</div>
                        <div style="font-size:20px;font-weight:950;color:#F5F3EE;margin-top:2px;">Click INSPECT on any pulled card to enlarge its full lore &amp; matchups!</div>
                      </div>
                    </div>
                    """
                )
                pulled = [id_map[cid] for cid in st.session_state[scope + "myth_pack_ids"] if cid in id_map]
                pcols = st.columns(min(5, len(pulled)), gap="small")
                for idx, c in enumerate(pulled):
                    is_hit = (idx == len(pulled) - 1)
                    hit_cls = " is-hit" if is_hit else ""
                    b_style = "background:linear-gradient(90deg,#E6C35C,#F59E0B);color:#0B0E12;" if is_hit else "background:rgba(255,255,255,.10);color:#E2E8F0;"
                    b_txt = "★ FEATURED HIT ★" if is_hit else f"CARD #{idx+1}"
                    with pcols[idx]:
                        _html(
                            f'<div class="ml-pull-wrap{hit_cls}" style="--delay:{idx * 0.14:.2f}s;--reveal-animation:mlCardDeal{nonce};">'
                            f'<div style="text-align:center;"><span class="ml-pull-badge" style="{b_style}">{b_txt}</span></div>'
                            f'{_render_card_html(c, large=False)}'
                            f'</div>'
                        )
                        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
                        if st.button("🔍 INSPECT", key=f"{scope}ml_pk_in_{nonce}_{idx}_{c['id']}", width="stretch"):
                            _inspect_myth_dialog(c)


    # ==================== SECTION 2: CARD GALLERY ====================
    with section('myth_card_gallery', '02 • CARD GALLERY', f'Explore All {len(cards):,} Cards', 'Filter by civilization, category, attack type, or rarity — click INSPECT on any card for full attacks, matchups & lore.'):
        st.caption("A ? on a card means its matchup data has not been specified yet. A dash means the corresponding matchup is explicitly empty.")
        with st.container():
            _html(
                f"""
                <div class="ml-control-deck">
                  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <span style="font-size:11px;font-weight:900;letter-spacing:.15em;color:#F59E0B;">🏛️ CIVILIZACIONES CARD BROWSER &bull; HOVER FOR HOLO FOIL &bull; CLICK INSPECT FOR FULL DETAILS</span>
                    <span style="font-size:11px;color:#9AA4B2;font-weight:700;">{" &middot; ".join(html.escape(civ.upper()) for civ in civ_options)}</span>
                  </div>
                </div>
                """
            )
            q = st.text_input("Search Cards", placeholder="Leónidas, Hércules, Tritón, Escipión, Fuego...", key=scope + "ml_search")
            # Multi-select icon filters: any number on at once, none on = no filter.
            civ_counts = Counter(str(c.get("civ") or "") for c in cards)
            cat_counts = Counter(str(c.get("cat") or "") for c in cards)
            sec_counts = Counter(str(c.get("sec") or "") for c in cards)
            accent_f = "#F59E0B"
            f2, f3 = st.columns([1.0, 1.25], gap="medium")
            with f2:
                sel_civs = icon_filter(
                    "Civilization",
                    [
                        {"id": cv, "title": cv, "image": filter_icon_url("myth", f"civ-{cv.lower()}"), "count": civ_counts.get(cv, 0)}
                        for cv in civ_options
                    ],
                    key=scope + "ml_civ_icons",
                    accent=accent_f,
                )
            with f3:
                cat_glyph = {"Criatura": "🐉", "Soporte": "✨", "Equipable": "🗡️", "Campo": "🏛️", "Objeto": "🏺"}
                all_cats = sorted(k for k in cat_counts if k)
                sel_cats = icon_filter(
                    "Category",
                    [
                        {"id": ct, "title": ct, "icon": cat_glyph.get(ct, "◆"), "color": CIV_COLORS.get(ct, "#7C2D12"), "count": cat_counts.get(ct, 0)}
                        for ct in all_cats
                    ],
                    key=scope + "ml_cat_icons",
                    accent=accent_f,
                )
            all_secs = sorted(k for k in sec_counts if k)
            sel_secs = icon_filter(
                "Attack Type",
                [
                    {
                        "id": sc,
                        "title": sc,
                        "image": filter_icon_url("myth", f"element-{sc.lower()}"),
                        "color": ELEMENTS.get(sc, ELEMENTS["Incoloro"])["color"],
                        "count": sec_counts.get(sc, 0),
                    }
                    for sc in all_secs
                ],
                key=scope + "ml_sec_icons",
                accent=accent_f,
                size=44,
            )

            # Civilizaciones packs distinguish standard and MAX cards.
            def card_rarity(card):
                return "EX" if card.get("max") else "Standard"

            rarity_counts = Counter(map(card_rarity, cards))
            sel_rarities = icon_filter(
                "Rarity",
                [
                    {"id": tier, "title": tier, "icon": glyph, "color": color, "count": rarity_counts[tier]}
                    for tier, glyph, color in [("Standard", "◆", "#94A3B8"), ("EX", "★", accent_f)]
                ],
                key=scope + "ml_rarity_icons",
                accent=accent_f,
            )

            o1, o2 = st.columns(2, gap="small")
            with o1:
                sort_by = st.selectbox("Sort By", ["ID", "HP (High → Low)", "Name (A–Z)"], key=scope + "ml_sort")
            with o2:
                page_size = st.select_slider("Cards Per Page", options=[8, 12, 16, 24], value=12, key=scope + "ml_psize")

            filt = list(cards)
            if sel_civs:
                filt = [c for c in filt if c.get("civ") in sel_civs]
            if sel_cats:
                filt = [c for c in filt if c.get("cat") in sel_cats]
            if sel_secs:
                filt = [c for c in filt if c.get("sec") in sel_secs]
            if sel_rarities:
                filt = [c for c in filt if card_rarity(c) in sel_rarities]
            if q.strip():
                ql = q.strip().lower()
                filt = [
                    c for c in filt
                    if ql in str(c.get("name", "")).lower()
                    or ql in str(c.get("id", "")).lower()
                    or ql in str(c.get("eff", "")).lower()
                    or ql in str(c.get("lore", "")).lower()
                    or any(ql in str(a.get("n", "")).lower() or ql in str(a.get("e", "")).lower() for a in (c.get("atks") or []))
                ]

            if sort_by == "HP (High → Low)":
                filt.sort(key=lambda c: -(int(c.get("hp") or 0)))
            elif sort_by == "Name (A–Z)":
                filt.sort(key=lambda c: str(c.get("name", "")))
            else:
                filt.sort(key=lambda c: str(c.get("id", "")))

            if not filt:
                st.warning("No cards match those filters.")
            else:
                total_pages = max(1, (len(filt) + page_size - 1) // page_size)
                p1, p2 = st.container(), st.container()
                with p1:
                    st.caption(f"Showing {len(filt):,} cards · Click **INSPECT** on any card to open the full-size Card Inspector modal.")
                with p2:
                    page = st.pills("Choose a page", options=list(range(1, total_pages + 1)), default=1, key=scope + "ml_gallery_page") or 1

                start = (page - 1) * page_size
                chunk = filt[start : start + page_size]

                cols = st.columns(4, gap="medium")
                for idx, c in enumerate(chunk):
                    with cols[idx % 4]:
                        _html(_render_card_html(c, large=False, delay_s=(idx % 8) * 0.05))
                        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
                        if preview:
                            if st.button("🔍 INSPECT", key=f"{scope}inspect_myth_{c['id']}", width="stretch"):
                                _inspect_myth_dialog(c)
                            continue
                        b1, b2 = st.columns([1.15, 0.85], gap="small")
                        with b1:
                            if st.button("🔍 INSPECT", key=f"{scope}card_inspect_myth_{c['id']}", width="stretch"):
                                _inspect_myth_dialog(c)
                        with b2:
                            qty = st.session_state.myth_deck.get(c["id"], 0)
                            lbl = f"＋ Add ({qty})" if qty else "＋ Add"
                            if st.button(lbl, key=f"{scope}card_add_myth_{c['id']}", width="stretch"):
                                if qty < MAX_COPIES and sum(st.session_state.myth_deck.values()) < DECK_SIZE:
                                    st.session_state.myth_deck[c["id"]] = qty + 1
                                    st.rerun()


    if preview:
        return

    # ==================== SECTION 3: 20-CARD DECK EDITOR ====================
    with section('myth_deck_editor', '03 • DECK EDITOR', f'20-Card Deck Builder ({sum(st.session_state.myth_deck.values())}/{DECK_SIZE})', 'Auto-build a civilization starter, fine-tune up to 2 copies per card, and test your 5-card opening hand.'):
        with st.container():
            deck: dict[str, int] = st.session_state.myth_deck
            total_cards = sum(deck.values())

            d1, d2, d3 = st.columns([1.2, 0.9, 0.9], gap="small")
            with d1:
                if st.session_state.get("ml_auto_civ") not in VISIBLE_CIVS:
                    st.session_state.ml_auto_civ = "Grecia"
                auto_civ = st.selectbox("Quick-Build Civilization Starter (20 cards)", list(VISIBLE_CIVS), key="ml_auto_civ")
            with d2:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if st.button("⚡ AUTO-BUILD 20-CARD DECK", key="ml_auto_btn", width="stretch"):
                    pool = [c for c in cards if c.get("civ") == auto_civ and not c.get("evo")]
                    if len(pool) < 10:
                        pool = [c for c in cards if c.get("civ") == auto_civ]
                    creatures = [c for c in pool if c.get("cat") == "Criatura"]
                    trainers = [c for c in pool if c.get("cat") != "Criatura"]
                    random.shuffle(creatures)
                    random.shuffle(trainers)
                    new_deck: dict[str, int] = {}
                    for c in creatures[:6] + trainers[:4]:
                        if sum(new_deck.values()) + 2 <= DECK_SIZE:
                            new_deck[c["id"]] = 2
                    st.session_state.myth_deck = new_deck
                    st.session_state.myth_hand = []
                    st.rerun()
            with d3:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if st.button("🗑️ CLEAR DECK", key="ml_clear_btn", width="stretch"):
                    st.session_state.myth_deck = {}
                    st.session_state.myth_hand = []
                    st.rerun()

            if total_cards == 0:
                st.info("Your 20-card deck is empty. Click **AUTO-BUILD 20-CARD DECK** above or add cards from the Card Previewer.")
            else:
                left, right = st.columns([1.1, 0.9], gap="large")
                with left:
                    for cid, qty in sorted(deck.items()):
                        c = id_map.get(cid)
                        if not c:
                            continue
                        r1, r2, r3 = st.columns([2.2, 0.6, 0.6])
                        with r1:
                            st.markdown(f"**{qty}× {c['name']}** · `{c['id']}` ({c['civ']} · {c.get('cat')})")
                        with r2:
                            if st.button("+", key=f"ml_dk_p_{cid}", width="stretch") and qty < MAX_COPIES and total_cards < DECK_SIZE:
                                deck[cid] = qty + 1
                                st.rerun()
                        with r3:
                            if st.button("−", key=f"ml_dk_m_{cid}", width="stretch"):
                                if qty <= 1:
                                    deck.pop(cid, None)
                                else:
                                    deck[cid] = qty - 1
                                st.rerun()

                with right:
                    cat_counts = Counter()
                    for cid, qty in deck.items():
                        c = id_map.get(cid)
                        if c:
                            cat_counts[c.get("cat", "Other")] += qty
                    fig = go.Figure(
                        go.Pie(
                            labels=list(cat_counts.keys()),
                            values=list(cat_counts.values()),
                            hole=0.55,
                            marker=dict(colors=["#3E78B8", "#37776D", "#A76B35", "#9A2E2A", "#E6C35C"]),
                        )
                    )
                    fig.update_layout(
                        title=dict(text=f"DECK COMPOSITION ({total_cards}/{DECK_SIZE})", font=dict(size=12, color="#9AA4B2")),
                        paper_bgcolor="rgba(0,0,0,0)",
                        legend=dict(font=dict(color="#F5F3EE")),
                        margin=dict(l=10, r=10, t=38, b=10),
                        height=280,
                    )
                    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

                    if st.button(f"🃏 DRAW {OPENING_HAND}-CARD OPENING HAND", key="ml_draw_hand", width="stretch"):
                        flat = [cid for cid, qty in deck.items() for _ in range(qty)]
                        random.shuffle(flat)
                        st.session_state.myth_hand = flat[:OPENING_HAND]

                    if st.session_state.myth_hand:
                        st.markdown("##### Opening Hand (5 Cards)")
                        hcols = st.columns(min(5, len(st.session_state.myth_hand)), gap="small")
                        for idx, cid in enumerate(st.session_state.myth_hand):
                            c = id_map.get(cid)
                            if c:
                                with hcols[idx]:
                                    _html(_render_card_html(c, large=False))
