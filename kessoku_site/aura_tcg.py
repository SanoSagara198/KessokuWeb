from __future__ import annotations


import base64
import html
import json
import math
import os
import random
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st
from kessoku_site.sections import section
from kessoku_site.art_cache import cache_art

from kessoku_site.icon_filter import filter_icon_url, icon_filter


ROOT = Path(__file__).parent / 'aura_tcg_data'
# Streamlit Cloud can keep a running server with static serving disabled after a deploy.
# Use the versioned public repository assets so the hosted and local views agree.
ASSET_BASE = "https://raw.githubusercontent.com/SanoSagara198/aura-tcg-viewer/9e8ca434c22fed899acc0385468d15639e8a91bb/static/"
RELEASED_SETS = ("Alpha", "Beta", "Delta", "Core")
PREVIEW_SETS = ("Chi", "Psi", "Omega")

CSV_FILES = [
    ("Alpha", "A", ROOT / "aura_alpha_set.csv"),
    ("Beta", "B", ROOT / "aura_beta_set.csv"),
    ("Delta", "D", ROOT / "aura_delta_set.csv"),
    ("Chi", "CHI", ROOT / "aura_chi_set.csv"),
    ("Psi", "PSI", ROOT / "aura_psi_set.csv"),
    ("Omega", "OME", ROOT / "aura_omega_set.csv"),
]

# Exact Basic Lands from src/shared/BasicLands.luau (unlimited copies in any deck)
BASIC_LANDS = [
    {
        "id": "L-W", "set": "Core", "set_number": 1, "name": "Meadow", "color": "Land",
        "rarity": "common", "energy_cost": "", "card_type": "Natural Landscape — Meadow",
        "power": "", "toughness": "", "rules_text": "{TURN}: Add {W} to your Energy pool.",
        "flavor_text": "Where the dawn first touches the world.", "basic": True, "produces": "W",
    },
    {
        "id": "L-U", "set": "Core", "set_number": 2, "name": "Archipelago", "color": "Land",
        "rarity": "common", "energy_cost": "", "card_type": "Natural Landscape — Archipelago",
        "power": "", "toughness": "", "rules_text": "{TURN}: Add {U} to your Energy pool.",
        "flavor_text": "Every current remembers where it came from.", "basic": True, "produces": "U",
    },
    {
        "id": "L-B", "set": "Core", "set_number": 3, "name": "Marsh", "color": "Land",
        "rarity": "common", "energy_cost": "", "card_type": "Natural Landscape — Marsh",
        "power": "", "toughness": "", "rules_text": "{TURN}: Add {B} to your Energy pool.",
        "flavor_text": "Nothing sinks here that doesn't come back changed.", "basic": True, "produces": "B",
    },
    {
        "id": "L-R", "set": "Core", "set_number": 4, "name": "Highland", "color": "Land",
        "rarity": "common", "energy_cost": "", "card_type": "Natural Landscape — Highland",
        "power": "", "toughness": "", "rules_text": "{TURN}: Add {R} to your Energy pool.",
        "flavor_text": "The mountain never stopped burning; it just learned patience.", "basic": True, "produces": "R",
    },
    {
        "id": "L-G", "set": "Core", "set_number": 5, "name": "Woodland", "color": "Land",
        "rarity": "common", "energy_cost": "", "card_type": "Natural Landscape — Woodland",
        "power": "", "toughness": "", "rules_text": "{TURN}: Add {G} to your Energy pool.",
        "flavor_text": "Roots older than any kingdom.", "basic": True, "produces": "G",
    },
]

COLOR_TO_BASIC_ID = {
    "White": "L-W",
    "Blue": "L-U",
    "Black": "L-B",
    "Red": "L-R",
    "Green": "L-G",
}

COLOR_CHIP_STYLE = {
    "White": ("#f5e6a8", "#ffffff"),
    "Blue": ("#2563eb", "#ffffff"),
    "Black": ("#4c1d95", "#ffffff"),
    "Red": ("#dc2626", "#ffffff"),
    "Green": ("#16a34a", "#ffffff"),
    "Multicolor": ("linear-gradient(135deg, #fde047, #ec4899)", "#ffffff"),
    "Artifact": ("#64748b", "#ffffff"),
    "Land": ("#b45309", "#ffffff"),
}

COLOR_SOLID_HEX = {
    "White": "#f5e6a8",
    "Blue": "#2563eb",
    "Black": "#5b21b6",
    "Red": "#dc2626",
    "Green": "#16a34a",
    "Multicolor": "#ec4899",
    "Artifact": "#64748b",
    "Land": "#b45309",
}

COLOR_CARD_TONE = {
    "White": ("#fff6cc", "#eab308"),
    "Blue": ("#38bdf8", "#1d4ed8"),
    "Black": ("#7c3aed", "#2e1065"),
    "Red": ("#fb7185", "#dc2626"),
    "Green": ("#4ade80", "#15803d"),
    "Artifact": ("#cbd5e1", "#475569"),
    "Land": ("#fdba74", "#9a3412"),
}

SYM_TO_COLOR = {"W": "White", "U": "Blue", "B": "Black", "R": "Red", "G": "Green"}

MIN_DECK = 40
MAX_DECK = 200
MAX_COPIES = 4
OPENING_HAND = 7

@st.cache_data(show_spinner=False)
def build_ui_texture_css() -> str:
    """Base64-encode the Roblox 9-slice and softbrush UI PNGs from assets/ into CSS custom properties."""
    assets_dir = ROOT / "assets"
    files = {
        "--tex-frame-9slice": "brush_frame_9slice.png",
        "--tex-header-brush": "brush_header_banner.png",
        "--tex-rules-wash": "brush_rules_wash_v2.png",
        "--tex-aura-burst": "brush_aura_burst.png",
        "--tex-halftone": "comic_halftone_overlay.png",
    }
    decls: list[str] = []
    for var_name, filename in files.items():
        path = assets_dir / filename
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            decls.append(f'{var_name}: url("data:image/png;base64,{b64}");')
        else:
            decls.append(f"{var_name}: none;")
    return "<style>:root { " + " ".join(decls) + " }</style>"


COMIC_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bangers&family=Barlow+Condensed:ital,wght@0,600;0,700;0,800;1,700&family=Chakra+Petch:ital,wght@0,500;0,600;0,700;1,600&family=Comic+Neue:ital,wght@0,700;1,700&family=Montserrat:wght@500;700;800;900&family=Oswald:wght@400;500;700&family=Merriweather:ital@1&display=swap');
:root { --ink: #0a0b10; --paper: #fffdf4; --yellow: #ffe24a; }
.stApp {
  background-color: #11131b;
  background-image: radial-gradient(rgba(255, 226, 74, 0.06) 1.5px, transparent 1.5px), radial-gradient(circle at top, #1f2538 0%, #0d0f17 65%);
  background-size: 18px 18px, 100% 100%;
  font-family: 'Chakra Petch', 'Segoe UI', system-ui, sans-serif;
}
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  color: #0a0b10 !important; font-weight: 800 !important;
  border: 2.5px solid #0a0b10 !important; box-shadow: 3px 3px 0 #0a0b10 !important;
}
button[kind="primary"] *, button[data-testid="stBaseButton-primary"] * { color: #0a0b10 !important; }
/* ==================== LEGIBLE COLOR-CODED MULTISELECT CHIPS (BaseWeb + React Aria) ==================== */
[data-tag], [data-baseweb="tag"] {
  background: #263047 !important;
  background-color: #263047 !important;
  border: 2px solid #0a0b10 !important;
  box-shadow: 2px 2px 0 #0a0b10 !important;
  color: #ffffff !important;
  font-weight: 800 !important;
}
[data-tag] *, [data-baseweb="tag"] * {
  color: #ffffff !important;
  fill: #ffffff !important;
  text-shadow: -1.3px -1.3px 0 #000, 1.3px -1.3px 0 #000, -1.3px 1.3px 0 #000, 1.3px 1.3px 0 #000, 0 1.8px 0 #000 !important;
}
[data-tag][aria-label="White"],      [data-tag]:has([title="White"]),      [data-baseweb="tag"]:has([title="White"]),      [data-baseweb="tag"][aria-label^="White,"]      { background: #f5e6a8 !important; }
[data-tag][aria-label="Blue"],       [data-tag]:has([title="Blue"]),       [data-baseweb="tag"]:has([title="Blue"]),       [data-baseweb="tag"][aria-label^="Blue,"]       { background: #2563eb !important; }
[data-tag][aria-label="Black"],      [data-tag]:has([title="Black"]),      [data-baseweb="tag"]:has([title="Black"]),      [data-baseweb="tag"][aria-label^="Black,"]      { background: #4c1d95 !important; }
[data-tag][aria-label="Red"],        [data-tag]:has([title="Red"]),        [data-baseweb="tag"]:has([title="Red"]),        [data-baseweb="tag"][aria-label^="Red,"]        { background: #dc2626 !important; }
[data-tag][aria-label="Green"],      [data-tag]:has([title="Green"]),      [data-baseweb="tag"]:has([title="Green"]),      [data-baseweb="tag"][aria-label^="Green,"]      { background: #16a34a !important; }
[data-tag][aria-label="Artifact"],   [data-tag]:has([title="Artifact"]),   [data-baseweb="tag"]:has([title="Artifact"]),   [data-baseweb="tag"][aria-label^="Artifact,"]   { background: #64748b !important; }
[data-tag][aria-label="Land"],       [data-tag]:has([title="Land"]),       [data-baseweb="tag"]:has([title="Land"]),       [data-baseweb="tag"][aria-label^="Land,"]       { background: #b45309 !important; }
[data-tag][aria-label="Multicolor"], [data-tag]:has([title="Multicolor"]), [data-baseweb="tag"]:has([title="Multicolor"]), [data-baseweb="tag"][aria-label^="Multicolor,"] { background: linear-gradient(135deg, #fde047, #ec4899) !important; }
[data-tag][aria-label="common"],     [data-tag]:has([title="common"]),     [data-baseweb="tag"]:has([title="common"]),     [data-baseweb="tag"][aria-label^="common,"]     { background: #334155 !important; }
[data-tag][aria-label="uncommon"],   [data-tag]:has([title="uncommon"]),   [data-baseweb="tag"]:has([title="uncommon"]),   [data-baseweb="tag"][aria-label^="uncommon,"]   { background: #0284c7 !important; }
[data-tag][aria-label="rare"],       [data-tag]:has([title="rare"]),       [data-baseweb="tag"]:has([title="rare"]),       [data-baseweb="tag"][aria-label^="rare,"]       { background: #d97706 !important; }
.selected-filter-pane {
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 14px;
  border-radius: 10px; border: 3.5px solid #0a0b10; box-shadow: 5px 5px 0 #0a0b10;
  margin: 4px 0 14px;
}
.selected-filter-title {
  font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 0.92rem;
  letter-spacing: 0.08em; text-transform: uppercase; color: #ffffff; margin-right: 4px;
  text-shadow: -1.4px -1.4px 0 #000, 1.4px -1.4px 0 #000, -1.4px 1.4px 0 #000, 1.4px 1.4px 0 #000, 0 2px 0 #000;
}
.color-summary-bar {
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 4px 0 12px;
}
.color-pill-stat {
  display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px;
  border-radius: 6px; border: 2.5px solid #0a0b10; box-shadow: 2.5px 2.5px 0 #0a0b10;
  font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 0.88rem;
  letter-spacing: 0.05em; text-transform: uppercase; color: #ffffff;
  text-shadow: -1.3px -1.3px 0 #000, 1.3px -1.3px 0 #000, -1.3px 1.3px 0 #000, 1.3px 1.3px 0 #000, 0 2px 0 #000;
}
.aura-banner {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px;
  background: #1a1e2b; border: 4px solid var(--ink); box-shadow: 6px 6px 0 var(--ink);
  border-radius: 10px; padding: 14px 20px; margin-bottom: 18px;
}
.aura-banner-left { display: flex; align-items: center; gap: 16px; }
.aura-logo {
  font-family: 'Bangers', Impact, sans-serif; font-size: 2.2rem; letter-spacing: 0.08em;
  color: var(--yellow); background: #e11d48; padding: 4px 16px 2px;
  border: 3px solid var(--ink); box-shadow: 4px 4px 0 var(--ink);
  transform: skewX(-7deg) rotate(-1.5deg); text-shadow: 2px 2px 0 var(--ink); line-height: 1.05;
}
.aura-title h1 {
  font-family: 'Barlow Condensed', sans-serif; font-size: 1.45rem; font-weight: 800;
  text-transform: uppercase; letter-spacing: 0.08em; color: #f3f5fa; margin: 0; line-height: 1.15;
}
.aura-title p { font-size: 0.86rem; color: #a6afc4; margin: 3px 0 0; }
.aura-tip {
  background: var(--yellow); color: var(--ink); border: 2.5px solid var(--ink);
  box-shadow: 3px 3px 0 var(--ink); font-family: 'Barlow Condensed', sans-serif;
  font-weight: 800; font-size: 0.85rem; letter-spacing: 0.06em; text-transform: uppercase;
  padding: 5px 12px; transform: skewX(-5deg);
}
.aura-grid {
  width: 100%; display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr));
  gap: 1.85rem 1.45rem; padding: 10px 4px 28px;
}
.card-scene {
  display: block; perspective: 1100px; min-height: 422px; cursor: pointer; user-select: none;
}
.flip-chk { display: none !important; }
.card-flipper {
  position: relative; width: 100%; height: 100%; min-height: 422px;
  transform-style: preserve-3d; transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}
.flip-chk:checked ~ .card-flipper { transform: rotateY(180deg); }
.card-scene:hover .card-flipper { transform: translate(-3px, -5px); }
.card-scene:hover .flip-chk:checked ~ .card-flipper { transform: translate(-3px, -5px) rotateY(180deg); }
.card-face {
  position: relative; width: 100%; min-height: 422px;
  backface-visibility: hidden; -webkit-backface-visibility: hidden;
  border-radius: 12px; border: 4px solid var(--ink); box-shadow: 7px 8px 0 var(--ink);
  transition: box-shadow 0.14s ease;
  display: flex; flex-direction: column; overflow: visible; box-sizing: border-box;
}
.card-scene.compact, .card-scene.compact .card-flipper, .card-scene.compact .card-face {
  min-height: 358px;
}
.card-scene.compact .art-panel { height: 112px; }
.card-scene.compact .card-name { font-size: 1.12rem; }
.card-scene.compact .rules-lines { font-size: 0.77rem; line-height: 1.26; }
.card-scene.compact .flavor-caption { font-size: 0.7rem; }
.card-scene.compact .back-logo { font-size: 2.6rem; }
.card-scene:hover .card-face { box-shadow: 11px 13px 0 var(--ink); }
.card-front {
  --c-bg1: #fff3b0; --c-bg2: #f4c430; --c-art1: #fef08a; --c-art2: #d97706;
  --c-tag-bg: #ffe24a; --c-tag-ink: #0a0b10; --c-dot: rgba(10, 11, 16, 0.14);
  padding: 10px 10px 12px; background-color: var(--c-bg1);
  background-image: radial-gradient(var(--c-dot) 1.6px, transparent 1.6px), linear-gradient(155deg, var(--c-bg1) 0%, var(--c-bg2) 100%);
  background-size: 9px 9px, 100% 100%; color: var(--ink);
}
.card-front.White      { --c-bg1: #fff6cc; --c-bg2: #eab308; --c-art1: #fef9c3; --c-art2: #ca8a04; --c-tag-bg: #ffe24a; }
.card-front.Blue       { --c-bg1: #38bdf8; --c-bg2: #1d4ed8; --c-art1: #7dd3fc; --c-art2: #1e3a8a; --c-tag-bg: #ffe24a; --c-dot: rgba(255,255,255,0.16); }
.card-front.Black      { --c-bg1: #7c3aed; --c-bg2: #2e1065; --c-art1: #a78bfa; --c-art2: #1e1b4b; --c-tag-bg: #e879f9; --c-dot: rgba(255,255,255,0.14); }
.card-front.Red        { --c-bg1: #fb7185; --c-bg2: #dc2626; --c-art1: #fdba74; --c-art2: #991b1b; --c-tag-bg: #ffe24a; --c-dot: rgba(10,11,16,0.16); }
.card-front.Green      { --c-bg1: #4ade80; --c-bg2: #15803d; --c-art1: #bef264; --c-art2: #14532d; --c-tag-bg: #ffe24a; --c-dot: rgba(10,11,16,0.16); }
.card-front.Artifact   { --c-bg1: #cbd5e1; --c-bg2: #475569; --c-art1: #e2e8f0; --c-art2: #334155; --c-tag-bg: #38bdf8; --c-dot: rgba(10,11,16,0.15); }
.card-front.Land       { --c-bg1: #fdba74; --c-bg2: #9a3412; --c-art1: #fde68a; --c-art2: #78350f; --c-tag-bg: #fef08a; --c-dot: rgba(10,11,16,0.16); }
.card-front.Multicolor { --c-bg1: #fde047; --c-bg2: #ec4899; --c-art1: #f9a8d4; --c-art2: #7e22ce; --c-tag-bg: #ffe24a; --c-dot: rgba(255,255,255,0.2); }
.card-front.rarity-rare::before {
  content: ""; position: absolute; inset: 3px; border-radius: 7px;
  border: 2.5px dashed rgba(255, 250, 205, 0.72); pointer-events: none; z-index: 5;
}
/* Roblox 9-slice softbrush perimeter & comic halftone layers */
.brush-halftone {
  position: absolute; inset: 0; border-radius: 10px; pointer-events: none; z-index: 1;
  background-image: var(--tex-halftone); background-size: 100% 100%; background-repeat: no-repeat;
  opacity: 0.28;
}
.brush-frame-9slice {
  position: absolute; inset: -3px; pointer-events: none; z-index: 6;
  border-style: solid; border-width: 24px;
  border-image-source: var(--tex-frame-9slice);
  border-image-slice: 56;
  border-image-repeat: stretch;
  filter: drop-shadow(0 0 2px rgba(0, 0, 0, 0.45));
}
.comic-header { display: flex; align-items: center; gap: 7px; margin-bottom: 8px; position: relative; z-index: 3; }
.energy-burst {
  display: inline-flex; align-items: center; gap: 3px; background: var(--ink);
  border: 2.5px solid var(--ink); box-shadow: 3px 3px 0 rgba(0, 0, 0, 0.45);
  padding: 3px 5px; border-radius: 8px; transform: rotate(-3deg); flex-shrink: 0;
}
.energy-burst.empty { display: none; }
.pip {
  display: inline-flex; align-items: center; justify-content: center; width: 21px; height: 21px;
  border-radius: 50%; font-family: 'Barlow Condensed', Impact, sans-serif; font-size: 0.84rem; font-weight: 800;
  border: 2px solid var(--ink); box-shadow: inset -1px -2px 0 rgba(0, 0, 0, 0.28), inset 1px 1px 0 rgba(255, 255, 255, 0.55);
  line-height: 1; color: #ffffff;
  text-shadow: -1.1px -1.1px 0 #000, 1.1px -1.1px 0 #000, -1.1px 1.1px 0 #000, 1.1px 1.1px 0 #000;
}
.pip-W { background: #f5e6a8; }
.pip-U { background: #2563eb; }
.pip-B { background: #6d28d9; }
.pip-R { background: #dc2626; }
.pip-G { background: #16a34a; }
.pip-N { background: #94a3b8; }
.pip-T { background: #f59e0b; font-size: 0.78rem; }
.title-plate {
  flex: 1; min-width: 0; background: transparent;
  background-image: var(--tex-header-brush); background-size: 100% 100%; background-repeat: no-repeat;
  border: none; outline: none; box-shadow: none;
  padding: 6px 14px 5px; transform: skewX(-4deg);
  filter: drop-shadow(2px 3px 0 rgba(0, 0, 0, 0.45));
}
.card-name {
  display: block; font-family: 'Bangers', Impact, sans-serif; font-size: 1.28rem;
  letter-spacing: 0.055em; line-height: 1.05; color: #ffffff;
  text-shadow: -1.5px -1.5px 0 #000, 1.5px -1.5px 0 #000, -1.5px 1.5px 0 #000, 1.5px 1.5px 0 #000, 2px 2px 0 #000;
  transform: skewX(6deg); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.art-panel {
  position: relative; z-index: 2; height: 146px; border: 3px solid var(--ink); border-radius: 6px;
  background: var(--tex-aura-burst) center/135% 135% no-repeat, repeating-conic-gradient(from 0deg at 50% 48%, rgba(255, 255, 255, 0.16) 0deg 8deg, transparent 8deg 18deg), radial-gradient(circle at 50% 48%, var(--c-art1) 0%, var(--c-art2) 78%, #090b12 100%);
  overflow: hidden; box-shadow: inset 0 0 0 2px rgba(255, 255, 255, 0.25);
  display: flex; align-items: center; justify-content: center; margin-bottom: -14px;
  clip-path: polygon(0 0, 100% 0, 100% 89%, 0 100%);
}
.art-burst {
  width: 82px; height: 82px; background: rgba(255, 255, 255, 0.24);
  border: 3px solid rgba(10, 11, 16, 0.65); transform: rotate(45deg);
  display: flex; align-items: center; justify-content: center; box-shadow: 4px 4px 0 rgba(10, 11, 16, 0.35);
}
.art-burst span {
  transform: rotate(-45deg); font-family: 'Bangers', sans-serif; font-size: 0.96rem;
  letter-spacing: 0.08em; color: #ffffff; text-align: center; line-height: 1.05;
  text-shadow: -1.3px -1.3px 0 #000, 1.3px -1.3px 0 #000, -1.3px 1.3px 0 #000, 1.3px 1.3px 0 #000;
}
.annex-stamp {
  position: absolute; top: 7px; right: 7px; width: 26px; height: 26px; border-radius: 50%;
  background: var(--yellow); color: var(--ink); border: 2.5px solid var(--ink);
  box-shadow: 2px 2px 0 var(--ink); font-family: 'Bangers', sans-serif; font-size: 1rem;
  display: flex; align-items: center; justify-content: center; z-index: 2;
}
.deck-count-pill {
  position: absolute; top: 7px; left: 7px; padding: 2px 8px; border-radius: 999px;
  background: #16a34a; color: #ffffff; border: 2.5px solid var(--ink);
  box-shadow: 2px 2px 0 var(--ink); font-family: 'Barlow Condensed', sans-serif;
  font-weight: 800; font-size: 0.8rem; letter-spacing: 0.04em; z-index: 2;
  text-shadow: -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000, 1px 1px 0 #000;
}
.comic-type-strip {
  position: relative; z-index: 4; display: flex; justify-content: space-between; align-items: center; gap: 6px;
  margin: 0 4px 8px; padding: 4px 9px; background: var(--c-tag-bg); color: var(--c-tag-ink);
  border: 3px solid var(--ink); box-shadow: 4px 4px 0 var(--ink); transform: skewX(-6deg) rotate(-1deg);
}
.comic-type-strip > * { transform: skewX(6deg); }
.type-text { font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; }
.rarity-stamp {
  font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 0.72rem;
  letter-spacing: 0.07em; text-transform: uppercase; padding: 1px 7px;
  border: 2px solid var(--ink); border-radius: 3px; box-shadow: 2px 2px 0 var(--ink); color: #ffffff;
  text-shadow: -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000, 1px 1px 0 #000;
}
.rarity-stamp.common   { background: #334155; }
.rarity-stamp.uncommon { background: #0284c7; }
.rarity-stamp.rare     { background: #d97706; }
.comic-rules-box {
  position: relative; z-index: 3; flex: 1; background-color: transparent;
  background-image: var(--tex-rules-wash);
  background-size: 100% 100%; background-repeat: no-repeat;
  border: none; border-radius: 6px;
  box-shadow: none; padding: 13px 14px 12px;
  display: flex; flex-direction: column; justify-content: space-between; gap: 7px; color: #14161f;
}
.rules-lines {
  font-family: 'Comic Neue', 'Chakra Petch', sans-serif; font-size: 0.83rem; font-weight: 700;
  line-height: 1.32; display: flex; flex-direction: column; gap: 5px;
}
.rules-lines p { margin: 0; color: #14161f; }
.rules-lines .pip { width: 17px; height: 17px; font-size: 0.68rem; vertical-align: -2px; margin: 0 1px; }
.rules-lines .kw { font-family: 'Barlow Condensed', sans-serif; text-transform: uppercase; letter-spacing: 0.03em; color: #b91c1c; font-weight: 800; }
.rules-lines .rem { font-weight: 700; color: #475569; font-style: italic; }
.flavor-caption {
  background: #fef08a; border: 2px solid var(--ink); box-shadow: 2px 2px 0 var(--ink);
  padding: 4px 7px; font-family: 'Comic Neue', serif; font-style: italic; font-weight: 700;
  font-size: 0.74rem; line-height: 1.25; color: #1c1917; transform: rotate(-0.6deg);
}
.comic-footer { display: flex; justify-content: space-between; align-items: flex-end; margin-top: 8px; gap: 8px; position: relative; z-index: 4; }
.issue-stamp {
  background: var(--ink); color: #ffffff; font-family: 'Barlow Condensed', sans-serif;
  font-weight: 800; font-size: 0.74rem; letter-spacing: 0.08em; text-transform: uppercase;
  padding: 3px 8px; border-radius: 3px; border: 2px solid rgba(255, 255, 255, 0.35); box-shadow: 2px 2px 0 rgba(0, 0, 0, 0.5);
}
.stat-cluster { display: flex; align-items: center; gap: 5px; margin-bottom: -4px; margin-right: -2px; }
.stat-badge {
  display: inline-flex; flex-direction: column; align-items: center; justify-content: center;
  min-width: 38px; padding: 2px 7px 1px; border: 3px solid var(--ink);
  box-shadow: 3px 3px 0 var(--ink); line-height: 1; transform: skewX(-7deg); color: #ffffff;
  text-shadow: -1.3px -1.3px 0 #000, 1.3px -1.3px 0 #000, -1.3px 1.3px 0 #000, 1.3px 1.3px 0 #000;
}
.stat-badge .lbl { font-family: 'Barlow Condensed', sans-serif; font-size: 0.56rem; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; transform: skewX(7deg); }
.stat-badge .val { font-family: 'Bangers', Impact, sans-serif; font-size: 1.32rem; letter-spacing: 0.04em; transform: skewX(7deg); }
.stat-pow { background: #ef4444; }
.stat-tgh { background: #0ea5e9; }
.card-back {
  position: absolute; inset: 0; transform: rotateY(180deg); background-color: #13182b;
  background-image: repeating-conic-gradient(from 8deg at 50% 50%, rgba(255, 226, 74, 0.1) 0deg 9deg, transparent 9deg 20deg), radial-gradient(rgba(255, 255, 255, 0.11) 1.5px, transparent 1.5px), radial-gradient(circle at 50% 50%, #2b3564 0%, #0f1324 72%);
  background-size: 100% 100%, 10px 10px, 100% 100%; padding: 14px; align-items: center; justify-content: space-between; overflow: hidden;
}
.back-inner {
  width: 100%; height: 100%; border: 3.5px solid var(--yellow); outline: 3px solid var(--ink);
  border-radius: 6px; display: flex; flex-direction: column; align-items: center; justify-content: space-between; padding: 16px 12px;
}
.back-issue {
  background: var(--yellow); color: var(--ink); border: 2.5px solid var(--ink);
  box-shadow: 3px 3px 0 var(--ink); font-family: 'Barlow Condensed', sans-serif;
  font-weight: 800; font-size: 0.78rem; letter-spacing: 0.1em; padding: 2px 10px; transform: skewX(-6deg);
}
.back-emblem { display: flex; flex-direction: column; align-items: center; gap: 14px; }
.back-logo {
  font-family: 'Bangers', Impact, sans-serif; font-size: 3.3rem; letter-spacing: 0.08em;
  color: var(--yellow); -webkit-text-stroke: 2.5px var(--ink);
  text-shadow: 5px 5px 0 #e11d48, 8px 8px 0 var(--ink); transform: rotate(-6deg) skewX(-6deg); line-height: 1;
}
.back-wheel {
  display: flex; gap: 8px; background: rgba(10, 11, 16, 0.78); border: 3px solid var(--ink);
  box-shadow: 4px 4px 0 var(--ink); padding: 7px 11px; border-radius: 999px; transform: rotate(-2deg);
}
.back-wheel .pip { width: 24px; height: 24px; font-size: 0.85rem; }
.back-tagline {
  background: #e11d48; color: #ffffff; border: 2.5px solid var(--ink);
  box-shadow: 3px 3px 0 var(--ink); font-family: 'Barlow Condensed', sans-serif;
  font-weight: 800; font-size: 0.8rem; letter-spacing: 0.12em; padding: 3px 12px; transform: skewX(-6deg);
}

.aura-card-scene, .aura-card-scene.compact {position:relative;width:100%;aspect-ratio:5/7;min-height:0;container-type:inline-size}
.aura-card-scene .card-flipper, .aura-card-scene.compact .card-flipper {width:100%;height:100%;min-height:0}
.aura-card-scene .card-face, .aura-card-scene.compact .card-face {position:absolute;inset:0;width:100%;height:100%;min-height:0;border:0;border-radius:4%;overflow:hidden;box-shadow:0 4px 15px #0009}
.aura-front {--glow:#f2c65c;--a:#fff3cf;--b:#c99a3a;--accent:#9a5b00;background:#0e0e12;color:#161210}
.aura-Blue {--glow:#5cb8f2;--a:#cdebff;--b:#1d4f8f;--accent:#1c5fa8}.aura-Black {--glow:#b07ce8;--a:#6b5a7e;--b:#15101c;--accent:#6a2fa0}.aura-Red {--glow:#ff7a45;--a:#ffc9a8;--b:#8f2410;--accent:#b3300f}.aura-Green {--glow:#7fd86a;--a:#d8f5c8;--b:#235a22;--accent:#2f7a26}.aura-Multicolor {--glow:#f5d36b;--a:#ffe9a6;--b:#7a3d8f;--accent:#8a5a00}.aura-Artifact {--glow:#b8c4cf;--a:#e3e8ee;--b:#4b5663;--accent:#4b5663}.aura-Land {--glow:#c9a77a;--a:#eadbc2;--b:#5a4630;--accent:#6e5332}
.aura-art,.aura-art-placeholder {position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.aura-art-placeholder {display:grid;place-items:center;background:radial-gradient(circle at 50% 37%,var(--a),var(--b))}.aura-art-placeholder span {color:#fff6;font:italic 800 9cqw 'Barlow Condensed',sans-serif}.aura-art-shade {position:absolute;inset:45% 0 0;background:linear-gradient(transparent,#1a120699);pointer-events:none}.aura-frame {position:absolute;inset:0;border:1.7cqw solid transparent;border-image:url('/app/static/brush_frame_9slice.png') 32 fill / 2.8cqw / 0 stretch;pointer-events:none}
.aura-name {position:absolute;left:2.3%;top:2%;width:70%;height:9%;background:#17120e url('/app/static/brush_header_banner.png') center/100% 100%;background-blend-mode:multiply;color:#ffe9a6;font:4.8cqw Bangers,cursive;display:flex;align-items:center;padding:0 5%;box-sizing:border-box;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-shadow:1px 2px #161210}.aura-costs {position:absolute;right:1%;top:1%;height:11%;display:flex;align-items:center}.aura-cost {display:grid;place-items:center;width:8.5cqw;height:8.5cqw;background:#fff4d6 url('/app/static/brush_aura_burst.png') center/100% 100%;color:#161210;font:5cqw Bangers,cursive;border-radius:50%}
.aura-type {position:absolute;top:51.4%;left:3.3%;width:93.4%;height:6.7%;background:url('/app/static/brush_header_banner.png') center/100% 100%,#fef8e8;display:flex;align-items:center;justify-content:space-between;padding:0 5%;box-sizing:border-box;gap:2%;font:700 2.8cqw Arial,sans-serif}.aura-type span {overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.aura-type b {background:#161210;color:var(--glow);padding:1% 2%;font:800 2.3cqw Arial,sans-serif;white-space:nowrap}
.aura-rules {position:absolute;top:58.7%;left:2.7%;width:94.6%;height:30%;background:url('/app/static/brush_rules_wash.png') center/100% 100%;display:flex;align-items:center;justify-content:center}.aura-rules-content {width:82%;max-height:84%;overflow:hidden;font:500 2.7cqw/1.2 Arial,sans-serif;color:#161210}.aura-rules-content p {margin:0 0 .25em;font:inherit;line-height:inherit;color:inherit}.aura-rules-content .pip {display:inline;font:inherit;padding:0;border:0;background:none;box-shadow:none}.aura-rules-content .rem {font-size:.85em;font-style:italic;color:#6b5d48}.aura-rules-content .kw {color:var(--accent);font-weight:800}.aura-flavor {font:italic 2.2cqw/1.15 Georgia,serif;color:#645646;margin-top:.45em}
.aura-footer {position:absolute;left:3%;top:90%;width:68%;height:7.4%;box-sizing:border-box;padding:2% 5%;background:#17120e url('/app/static/brush_header_banner.png') center/100% 100%;background-blend-mode:multiply;color:#ffe9a6;font:800 2.1cqw Arial,sans-serif;display:flex;justify-content:space-between}.aura-stats {position:absolute;right:1%;bottom:1%;width:24%;height:14%;display:grid;place-items:center;background:url('/app/static/brush_aura_burst.png') center/contain no-repeat;color:#161210;font:7cqw Bangers,cursive}.aura-qty {position:absolute;right:2%;top:15%;background:#161210;color:#ffe9a6;border-radius:1em;padding:.2em .5em;font:800 3cqw Arial,sans-serif}.aura-basic .aura-type {top:82.5%}.aura-basic .aura-rules {top:69%;height:13%}.aura-back {transform:rotateY(180deg);background:#0e0e12}

/* Roblox CardBuilder: painted masks keep the original texture's feathered alpha. */
.aura-card-wrap {position:relative;min-width:0}
.aura-name,.aura-footer,.aura-type {background:none;isolation:isolate}
.aura-name::before,.aura-footer::before,.aura-type::before,.aura-rules::before,.aura-stats::before,.aura-cost::before {content:"";position:absolute;inset:0;z-index:-1;background:var(--paint,#161210);-webkit-mask: url('/app/static/brush_header_banner.png') center/100% 100% no-repeat;mask:url('/app/static/brush_header_banner.png') center/100% 100% no-repeat;filter:drop-shadow(0 1px 2px var(--glow))}
.aura-name {width:calc(97% - var(--pip-size)*.55);max-width:93%;padding-left:6%;font-size:6.6cqw}
.aura-name span {overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.aura-footer {font-family:Montserrat,sans-serif}
.aura-type {--paint:#fef8e8;font-family:Montserrat,sans-serif}.aura-type b {color:var(--rarity,#c9ced6)}
.aura-front.rarity-common {--rarity:#c9ced6}.aura-front.rarity-uncommon {--rarity:#6fe0d6}.aura-front.rarity-rare {--rarity:#ffd25c}.aura-front.rarity-mythic {--rarity:#ff8a3d}.aura-front.rarity-basic {--rarity:#eadbc2}
.aura-halftone {position:absolute;inset:0;background:url('/app/static/comic_halftone_overlay.png') center/cover;opacity:.45;pointer-events:none}.aura-basic .aura-halftone {opacity:.12}
.aura-frame {filter:drop-shadow(0 0 2px var(--glow));border-image-slice:32 fill}
.aura-art-placeholder {background:linear-gradient(115deg,var(--a),var(--b))}.aura-art-placeholder i {position:absolute;width:74%;aspect-ratio:1;top:13%;left:13%;background:var(--a);opacity:.45;-webkit-mask:url('/app/static/brush_aura_burst.png') center/contain no-repeat;mask:url('/app/static/brush_aura_burst.png') center/contain no-repeat}.aura-art-placeholder span {position:absolute;top:29%;width:90%;text-align:center;color:var(--a);opacity:.55}
.aura-costs {z-index:3;gap:0}.aura-cost {position:relative;isolation:isolate;width:var(--pip-size);height:var(--pip-size);margin-left:calc(var(--pip-size)*-.16);background:none;font-size:calc(var(--pip-size)*.38);color:var(--pip-ink,#3a342c)}.aura-cost::before {--paint:var(--pip-fill,#e6e2da);-webkit-mask-image:url('/app/static/brush_aura_burst.png');mask-image:url('/app/static/brush_aura_burst.png')}.aura-cost.pip-W {--pip-fill:#fff4d6;--pip-ink:#9a5b00}.aura-cost.pip-U {--pip-fill:#cdebff;--pip-ink:#1c5fa8}.aura-cost.pip-B {--pip-fill:#d9cde6;--pip-ink:#3a1f57}.aura-cost.pip-R {--pip-fill:#ffd2bd;--pip-ink:#b3300f}.aura-cost.pip-G {--pip-fill:#d3f2c4;--pip-ink:#2f7a26}
.aura-rules {isolation:isolate;background:none}.aura-rules::before {--paint:#fef8e8;-webkit-mask-image:url('/app/static/brush_rules_wash.png');mask-image:url('/app/static/brush_rules_wash.png');filter:drop-shadow(0 0 3px var(--glow))}.aura-rules-content {font-family:Montserrat,sans-serif;line-height:1.12;max-height:90%}.aura-flavor {font-family:Merriweather,serif}.aura-divider {height:1px;background:linear-gradient(90deg,transparent,var(--glow),transparent);margin:.4em 0}
.aura-stats {isolation:isolate;background:none;font-size:8.3cqw}.aura-stats::before {--paint:#ffe7a3;-webkit-mask-image:url('/app/static/brush_aura_burst.png');mask-image:url('/app/static/brush_aura_burst.png')}
.aura-inspect-toggle {position:absolute;opacity:0;pointer-events:none}.aura-inspect-button {position:absolute;right:2.5%;top:12.5%;z-index:6;padding:.3em .65em;border-radius:.3em;background:#17120ee8;color:#fff1be;font:700 11px Montserrat,sans-serif;cursor:pointer;opacity:.9;border:1px solid rgba(255,233,166,0.35)}.aura-inspect-button:hover,.aura-inspect-button:focus {opacity:1;background:#6a4b1c}.aura-inspect-overlay {display:none;position:fixed;inset:0;z-index:999999;justify-content:center;align-items:center}.aura-inspect-toggle:checked ~ .aura-inspect-overlay {display:flex}.aura-inspect-dismiss {position:absolute;inset:0;background:#07060beb;cursor:pointer}.aura-inspect-panel {position:relative;height:min(88vh,850px);aspect-ratio:5/7;max-width:90vw}.aura-inspect-card {position:relative;width:100%;height:100%;container-type:inline-size}.aura-inspect-card .card-face {position:absolute;inset:0;width:100%;height:100%;min-height:0;border:0;border-radius:4.3%;overflow:hidden}.aura-inspect-close {position:absolute;z-index:5;right:0;top:-2.5em;color:#fff;background:#302724;padding:.4em .8em;border-radius:.3em;cursor:pointer;font:700 14px Montserrat,sans-serif}.aura-inspect-face .aura-type {top:39.7%}.aura-inspect-face .aura-rules {top:46.6%;height:41.8%}.aura-inspect-face.aura-basic .aura-type {top:82.5%}.aura-inspect-face.aura-basic .aura-rules {top:69%;height:13%}

/* The frame plate is sliced at the same 32 px insets as CardBuilder. */
.aura-frame {z-index:2; box-sizing:border-box; border:6cqw solid transparent; border-image-source:url('/app/static/brush_frame_9slice.png'); border-image-slice:32; border-image-width:1; border-image-outset:0; border-image-repeat:stretch; filter:sepia(.55) drop-shadow(0 0 .55cqw var(--glow));}
.aura-name,.aura-type,.aura-footer,.aura-costs,.aura-stats {z-index:4}
.aura-name {width:var(--name-width);max-width:93.3%;font-size:var(--name-size)}
.aura-type {overflow:visible}
.aura-type b {position:relative;isolation:isolate;display:flex;align-items:center;justify-content:center;background:none;width:31%;height:73%;padding:0 2%;box-sizing:border-box;font:800 3.3cqw Montserrat,sans-serif;color:var(--rarity,#c9ced6);overflow:visible}
.aura-type b::before {content:"";position:absolute;inset:0;z-index:-1;background:#161210;-webkit-mask:url('/app/static/brush_header_banner.png') center/100% 100% no-repeat;mask:url('/app/static/brush_header_banner.png') center/100% 100% no-repeat;filter:drop-shadow(.3cqw .3cqw .1cqw #0009)}
.aura-rules-content .pip {display:inline;width:auto;height:auto;min-width:0;margin:0;padding:0;vertical-align:baseline;line-height:inherit;border-radius:0;transform:none}
.aura-rules-content .pip {text-shadow:none;color:var(--accent);font-weight:800}
.aura-rules-content .pip::before {content:"("}.aura-rules-content .pip::after {content:")"}
.aura-rules-content .pip-W {color:#9a5b00}.aura-rules-content .pip-U {color:#1c5fa8}.aura-rules-content .pip-B {color:#3a1f57}.aura-rules-content .pip-R {color:#b3300f}.aura-rules-content .pip-G {color:#2f7a26}.aura-rules-content .pip-N {color:#3a342c}
.aura-inspect-face .aura-rules-content {overflow-y:auto;scrollbar-width:thin}

/* Studio CardBuilder: 750 x 1050, with measurements expressed in card widths. */
.aura-front:not(.aura-basic) .aura-name {left:2.4%;top:2%;height:9.43%;padding-left:5.33%;}
.aura-front:not(.aura-basic) .aura-costs {right:2.13%;top:2.29%;height:10.93cqw;align-items:start}
.aura-front:not(.aura-basic) .aura-cost {width:10.93cqw;height:10.93cqw;margin-left:-1.6cqw;background:none}
.aura-front:not(.aura-basic) .aura-cost:first-child {margin-left:0}
.aura-front:not(.aura-basic) .aura-cost::before {display:none}
.aura-cost img {width:100%;height:100%;object-fit:contain}.aura-cost-value {position:absolute;inset:0;display:grid;place-items:center;font:5.33cqw Bangers,cursive;color:#3a342c}
.aura-front:not(.aura-basic) .aura-type {left:3.33%;top:53.71%;width:93.33%;height:6.67%;padding:0 14% 0 6%;--paint:#17120e;color:#ffe9a6;font-family:Montserrat,sans-serif;font-size:var(--type-size);font-weight:700;justify-content:start}
.aura-front:not(.aura-basic) .aura-medallion {position:absolute;z-index:5;left:82.4%;top:52.29%;width:13.33%;aspect-ratio:1;border-radius:50%;background:#1b1610;border:.4cqw solid var(--glow);box-sizing:border-box;display:grid;place-items:center}
.aura-medallion img {width:70%;height:70%;object-fit:contain}
.aura-front:not(.aura-basic) .aura-rules {left:2.67%;top:57.14%;width:94.67%;height:32.38%;justify-content:flex-start}
.aura-front:not(.aura-basic) .aura-rules-content {margin-left:7.04%;width:var(--rules-width);max-height:78.24%;font-family:Oswald,sans-serif;font-weight:400;line-height:1.12}
.aura-front:not(.aura-basic) .aura-flavor {font-family:Merriweather,serif;line-height:1.15}
.aura-front:not(.aura-basic) .aura-footer {left:2.4%;top:91.05%;width:72%;height:6.29%;padding:0 6% 0 11%;font-size:3.33cqw;align-items:center}
.aura-front:not(.aura-basic) .aura-footer span:last-child {font-size:3.07cqw}
.aura-front:not(.aura-basic) .aura-stats {right:2.13%;bottom:1.33%;width:20%;height:14.29%;font-size:7.6cqw}
.aura-front:not(.aura-basic).aura-inspect-face .aura-type {top:53.71%}
.aura-front:not(.aura-basic).aura-inspect-face .aura-rules {top:57.14%;height:32.38%}

/* Studio uses the soft v2 wash, not the header's brush texture. */
.aura-front:not(.aura-basic) .aura-rules::before {-webkit-mask-image:var(--tex-rules-wash);mask-image:var(--tex-rules-wash);filter:drop-shadow(0 0 1cqw var(--glow))}
.aura-front:not(.aura-basic) .aura-rules-content {position:absolute;left:7.04%;top:16%;margin:0;width:var(--rules-width);height:74%;max-height:none;display:flex;flex-direction:column;justify-content:flex-start;overflow:hidden}
.aura-rules-content p, .aura-rules-content .aura-flavor, .aura-rules-content .aura-divider {flex:none}.aura-rules-content p {margin:0 0 .8cqw}
.aura-front:not(.aura-basic) .aura-rules-content {overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;overflow-wrap:anywhere}
.aura-rules-content .inline-symbol {display:inline-block;position:relative;width:1.15em;height:1.15em;vertical-align:-.22em;white-space:nowrap}
.aura-rules-content .inline-symbol img {display:block;width:100%;height:100%;object-fit:contain}
.inline-symbol-value {position:absolute;inset:0;display:grid;place-items:center;font:700 .7em Bangers,cursive;color:#3a342c}
.aura-front:not(.aura-basic) .aura-stats {color:white;-webkit-text-stroke:.53cqw #000;paint-order:stroke fill;text-shadow:none}
.aura-front:not(.aura-basic) .aura-footer {padding:0;display:block}
.aura-footer-icon {position:absolute;left:6.67%;top:22.73%;width:6.67%;height:54.55%;object-fit:contain}
.aura-front:not(.aura-basic) .aura-footer span:first-of-type {position:absolute;left:15.19%;top:0;width:51.85%;height:100%;display:flex;align-items:center;white-space:nowrap}
.aura-front:not(.aura-basic) .aura-footer span:last-child {position:absolute;left:67.04%;top:0;width:24.07%;height:100%;display:flex;align-items:center;justify-content:flex-end;white-space:nowrap}


.aura-basic .aura-halftone,.aura-basic .aura-frame {display:none}
.aura-basic {border: .7cqw solid #8a6a3e!important;box-sizing:border-box}
.aura-basic .aura-name {left:3.2%;top:88.95%;width:93.6%;height:7.05%;padding-left:3.5%;background:#0e0e12b8;border:.4cqw solid var(--glow);border-radius:1.8cqw;box-sizing:border-box;font-size:8cqw}
.aura-basic .aura-name::before,.aura-basic .aura-type::before,.aura-basic .aura-rules::before {display:none}
.aura-basic .aura-type,.aura-inspect-face.aura-basic .aura-type {left:25%;top:86.1%;width:50%;height:3.62%;padding:0;justify-content:center;background:#0e0e12e8;border:.25cqw solid var(--glow);border-radius:1cqw;color:#fff6da;font:900 2.93cqw Montserrat,sans-serif}
.aura-basic .aura-type b {display:none}
.aura-basic .aura-rules,.aura-inspect-face.aura-basic .aura-rules {left:5.33%;top:78.1%;width:89.33%;height:6.67%;background:none;color:white;text-align:center}
.aura-basic .aura-rules-content {width:100%;max-height:100%;font-family:Oswald,sans-serif;color:white;text-shadow:0 1px 2px #000}
.aura-basic .aura-rules-content .pip {color:#fff6da;text-shadow:0 1px 3px #000}
.aura-basic .aura-footer {left:0;top:96.76%;width:100%;height:2.48%;padding:0;justify-content:center;background:none;font:700 1.73cqw Montserrat,sans-serif;color:#cbbfa6}
.aura-basic .aura-footer::before {display:none}
.aura-land-sigil {position:absolute;z-index:3;left:41.47%;top:65.71%;width:17.07%;height:12.19%;object-fit:contain}
.aura-land-badge {position:absolute;z-index:3;left:2.93%;top:1.9%;width:10.67%;aspect-ratio:1;padding:1.6%;box-sizing:border-box;border-radius:50%;background:#0e0e128c}
.aura-land-badge img {width:100%;height:100%;object-fit:contain}


</style>"""


def energy_value(cost: str) -> int:
    if not cost:
        return 0
    total = 0
    for token in re.findall(r"\{([^}]+)\}", str(cost)):
        total += int(token) if token.isdigit() else 1
    return total


def safe_int(val: str) -> int:
    s = str(val).strip()
    return int(s) if s.lstrip("-").isdigit() else -1


# Display names for internal category keys. Keys stay "Land" so filters, CSS and
# deck logic keep working; players see the game's current term.
CATEGORY_LABEL = {"Land": "Landscape", "Mudra": "Interruption", "Mantra": "Wish"}


def public_aura_text(value: str) -> str:
    """Display current AURA terminology while accepting legacy catalogue rows."""
    text = str(value)
    for old, new in (("Mudras", "Interruptions"), ("Mudra", "Interruption"),
                     ("Mantras", "Wishes"), ("Mantra", "Wish")):
        text = re.sub(r"\b" + old + r"\b", new, text)
    for old, new in (
        ("a Interruption", "an Interruption"),
        ("manifest a Wish", "make a Wish"),
        ("manifests a Wish", "makes a Wish"),
        ("manifested a Wish", "made a Wish"),
        ("manifesting this Wish", "making this Wish"),
        ("manifest this Wish", "make this Wish"),
        ("manifest target Wish card", "make target Wish card"),
        ("manifest Wish cards", "make Wish cards"),
        ("manifest Red Wish cards", "make Red Wish cards"),
        ("Wish manifested", "Wish made"),
        ("Whenever you play a Wish", "Whenever you make a Wish"),
        ("Whenever an opponent plays a Wish", "Whenever an opponent makes a Wish"),
    ):
        text = text.replace(old, new)
    return text


def card_category(card_type: str) -> str:
    t = str(card_type)
    if "Land" in t:
        return "Land"
    if "Creature" in t or "Casting" in t:
        return "Creature"
    if "Mudra" in t or "Interruption" in t:
        return "Mudra"
    if "Mantra" in t or "Wish" in t:
        return "Mantra"
    if "Seal" in t:
        return "Seal"
    if "Artifact" in t:
        return "Artifact"
    return "Other"


def extract_colors(color_field: str, energy_cost: str) -> list[str]:
    """Return every color a card belongs to. Multicolor cards count as all of their component colors simultaneously."""
    c = str(color_field).strip()
    if c != "Multicolor":
        return [c] if c else []
    found: list[str] = []
    for sym in re.findall(r"\{([WUBRG])\}", str(energy_cost)):
        cname = SYM_TO_COLOR[sym]
        if cname not in found:
            found.append(cname)
    found.append("Multicolor")
    return found


def load_cards() -> pd.DataFrame:
    """All Aura cards. Cached per version of the card files, so a deploy that
    updates a CSV is picked up without restarting the app."""
    sources = [path for _, _, path in CSV_FILES] + [ROOT / "basic_lands.json"]
    signature = tuple((path.name, path.stat().st_mtime_ns) for path in sources)
    return _load_cards(signature)


@st.cache_data(show_spinner=False, max_entries=2)
def _load_cards(signature: tuple) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for set_name, prefix, path in CSV_FILES:
        if path.exists():
            df = pd.read_csv(path, dtype=str, encoding="utf-8-sig").fillna("")
            if "set" not in df.columns:
                df.insert(0, "set", set_name)
            if len(df) != 350 or not df["set"].eq(set_name).all():
                raise ValueError(f"Invalid numbered catalogue for {set_name}")
            nums = list(range(1, len(df) + 1))
            if not {"id", "collector_number"}.issubset(df.columns):
                raise ValueError(f"Missing stable IDs or collector numbers for {set_name}")
            df["set_number"] = pd.to_numeric(df["collector_number"], errors="raise").astype(int)
            if sorted(df["set_number"].tolist()) != nums or set(df["id"]) != {f"{prefix}{n:03d}" for n in nums}:
                raise ValueError(f"Invalid collector sequence or stable IDs for {set_name}")
            df = df.sort_values("set_number", kind="stable")
            df["basic"] = False
            df["produces"] = ""
            frames.append(df)

    basic_df = pd.DataFrame(json.loads((ROOT / "basic_lands.json").read_text(encoding="utf-8")))
    frames.append(basic_df)

    all_df = pd.concat(frames, ignore_index=True)
    if all_df["id"].duplicated().any():
        raise ValueError("Duplicate Aura card IDs")
    all_df["variant"] = all_df["variant"].fillna(0)
    all_df["collector_number"] = all_df["set_number"].astype(int)
    prefixes = {name: prefix for name, prefix, _ in CSV_FILES}
    all_df["collector_label"] = [f"{prefixes.get(sn, sn)} #{int(n):03d}" if not basic else "" for sn, n, basic in zip(all_df["set"], all_df["set_number"], all_df["basic"])]
    all_df["energy_value"] = all_df["energy_cost"].map(energy_value)
    all_df["atk_num"] = all_df["power"].map(safe_int)
    for column in ("card_type", "rules_text"):
        all_df[column] = all_df[column].map(public_aura_text)
    all_df["base_type"] = all_df["card_type"].map(lambda t: str(t).split("—")[0].strip())
    all_df["category"] = all_df["card_type"].map(card_category)
    all_df["color_list"] = [
        extract_colors(c, cost) for c, cost in zip(all_df["color"], all_df["energy_cost"])
    ]
    return all_df


def interleave_by_color(df: pd.DataFrame, colors: list[str]) -> pd.DataFrame:
    """Round-robin interleave rows across selected colors so multi-color queries show all chosen colors on page 1."""
    seen: set[int] = set()
    buckets: list[list[int]] = []
    for c in colors:
        idxs = [i for i, cl in zip(df.index, df["color_list"]) if c in cl]
        if idxs:
            buckets.append(idxs)
    if len(buckets) <= 1:
        return df
    ordered: list[int] = []
    max_len = max(len(b) for b in buckets)
    for i in range(max_len):
        for b in buckets:
            if i < len(b) and b[i] not in seen:
                ordered.append(b[i])
                seen.add(b[i])
    for i in df.index:
        if i not in seen:
            ordered.append(i)
    return df.loc[ordered]


def symbol_asset(sym: str) -> tuple[str, bool]:
    """Use the same baked symbols as CardBuilder, with a blank-gem fallback."""
    if sym == "TURN":
        return local_art_data("icons/symbol_turn.png"), False
    if sym in {"W", "U", "B", "R", "G"}:
        return local_art_data(f"icons/sigil_{sym}.png"), False
    if sym in {str(n) for n in range(13)} | {"X"}:
        return local_art_data(f"icons/sigil_n{sym}.png"), False
    return local_art_data("icons/sigil_generic.png"), True


def render_pips(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        sym = m.group(1)
        src, fallback = symbol_asset(sym)
        label = "Turn" if sym == "TURN" else f"{sym} Energy"
        value = f'<span class="inline-symbol-value">{html.escape(sym)}</span>' if fallback else ""
        return f'<span class="inline-symbol" role="img" aria-label="{html.escape(label, quote=True)}"><img src="{src}" alt="">{value}</span>'
    return re.sub(r"\{([^}]+)\}", repl, text) if text else ""


PRINTED_KEYWORDS = frozenset({
    "Airborne",
    "Speedblitz",
    "On Sight",
    "Ten Toes",
    "Skycheck",
    "Walk Down",
    "One-Shot",
    "Heavy Aura",
    "Unbothered",
    "Pop Out",
    "Aura Drain",
    "Deals fighting damage before other creatures",
    "This creature deals fighting damage before other creatures",
    "Can confront and Turn on the Round it comes into play",
    "This creature can confront and Turn on the Round it comes into play",
    "Confronting does not cause this creature to Turn",
    "Can respond to Airborne creatures",
    "This creature can respond to Airborne creatures",
    "Extra fighting damage beyond a responder's defense hits the responding player",
    "Any damage this deals to a creature sends it to the Pit",
    "Damage this deals also gains you that much Aura",
    "Must be responded to by two or more creatures",
    "Can be played any time you could play an Interruption",
    "Cannot be targeted by opponents' Techniques or abilities",
    "This creature cannot be targeted by opponents' Techniques or abilities",
    "This creature deals fighting damage in both fighting damage phases",
})


def render_rules(raw: str) -> str:
    if not raw or not str(raw).strip():
        return ""
    paragraphs: list[str] = []
    for line in str(raw).splitlines():
        line = line.strip()
        if not line:
            continue
        escaped = html.escape(line)
        if line.removesuffix(".") in PRINTED_KEYWORDS:
            paragraphs.append(f'<p><span class="kw">{escaped}</span></p>')
            continue
        with_pips = render_pips(escaped)
        styled = re.sub(
            r'^([A-Za-z][A-Za-z0-9 \-]+?(?:\s+<span class="pip[^"]*">[^<]+</span>)*)\s+(\([^)]+\)\.?)',
            r'<span class="kw">\1</span> <span class="rem">\2</span>',
            with_pips,
        )
        paragraphs.append(f"<p>{styled}</p>")
    return "".join(paragraphs)


def local_art_data(relative_path: str) -> str:
    """Embed bundled art and refresh the cached data when its file changes."""
    path = (ROOT / "static" / relative_path).resolve()
    if not path.is_file():
        return ""
    return _cached_art_data(str(path), path.stat().st_mtime_ns)


@cache_art
def _cached_art_data(path_string: str, modified_ns: int) -> str:
    path = Path(path_string)
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


BASIC_ART_NAME = {"W": "meadow", "U": "archipelago", "B": "marsh", "R": "highland", "G": "woodland"}


# High-res card art, built by scripts/build_aura_art.py. Streamlit serves ./static at
# /app/static, so cards reference these files by URL: browsers download and cache
# them, and the server holds no image data in memory.
STATIC_ART_DIR = Path(__file__).resolve().parents[1] / "static" / "aura" / "art"
STATIC_ART_URL = "app/static/aura/art"


def _static_art_index() -> dict[str, int]:
    """Card id -> file version for the high-res art, re-read when the folder changes."""
    global _art_index, _art_index_stamp
    try:
        stamp = STATIC_ART_DIR.stat().st_mtime_ns
    except OSError:
        return {}
    if stamp != _art_index_stamp:
        _art_index = {
            entry.name[:-4]: entry.stat().st_mtime_ns // 1_000_000_000
            for entry in os.scandir(STATIC_ART_DIR)
            if entry.name.endswith(".jpg")
        }
        _art_index_stamp = stamp
    return _art_index


_art_index: dict[str, int] = {}
_art_index_stamp: int | None = None


def card_art(row: pd.Series) -> str:
    card_id = str(row["id"])
    version = _static_art_index().get(card_id)
    if version is not None:
        return f"{STATIC_ART_URL}/{card_id}.jpg?v={version}"
    if bool(row.get("basic", False)):
        # Art files are named for the Natural Landscape each symbol produces.
        name = BASIC_ART_NAME.get(str(row.get("produces", "")), str(row["name"]).lower())
        variant = int(row.get("variant", 1) or 1)
        set_name = str(row.get("set", "")).lower()
        directory = f"lands/{set_name}" if set_name in {"beta", "delta"} else "lands"
        return local_art_data(f"{directory}/{name}_v{variant}.jpg")
    slug = re.sub(r"[^a-z0-9]+", "_", str(row.get("name", "")).lower()).strip("_")
    for candidate in (
        f"card-art/{card_id}.jpg",
        f"card-art/{card_id}.png",
        f"card-art/{slug}.jpg",
        f"rares/{card_id}.jpg",
        f"rares/{card_id}.png",
    ):
        art = local_art_data(candidate)
        if art:
            return art
    return ""


def load_released_aura_cards() -> pd.DataFrame:
    df = load_cards()
    return df[df["set"].isin(RELEASED_SETS)].copy()


def get_aura_stats() -> dict[str, int]:
    df = load_released_aura_cards()
    sets = df["set"].value_counts().to_dict() if not df.empty else {}
    return {
        "total": int(len(df)),
        "alpha": int(sets.get("Alpha", 0)),
        "beta": int(sets.get("Beta", 0)),
        "delta": int(sets.get("Delta", 0)),
        "chi": int(sets.get("Chi", 0)),
        "psi": int(sets.get("Psi", 0)),
        "omega": int(sets.get("Omega", 0)),
        "core": int(sets.get("Core", 0)),
    }


def render_card_html(row: pd.Series, flip_all: bool, uid: str, in_deck_qty: int = 0, compact: bool = False, show_inspect: bool = True, color_glow: bool = False) -> str:
    name = html.escape(str(row["name"]))
    color = html.escape(str(row["color"]))
    basic = bool(row.get("basic", False))
    card_type_str = str(row["card_type"])
    is_land = basic or ("Land" in card_type_str)
    art = card_art(row)
    subtype = card_type_str.split("—")[-1].strip().upper()
    art_alt = html.escape(f"{row['name']} — Aura! TCG card art", quote=True)
    art_html = f'<div class="aura-art-placeholder"><i></i><span>{html.escape(subtype)}</span></div><img class="aura-art" src="{html.escape(art, quote=True)}" alt="{art_alt}" loading="lazy">' if art else f'<div class="aura-art-placeholder"><i></i><span>{html.escape(subtype)}</span></div>'
    tokens = re.findall(r"\{([^}]+)\}", str(row["energy_cost"]))
    pip_size = 82 / 750 * 100
    def cost_icon(token: str) -> str:
        src, fallback = symbol_asset(token)
        value = html.escape(token) if fallback else ""
        return f'<span class="aura-cost" role="img" aria-label="{html.escape(token, quote=True)} Energy"><img src="{src}" alt=""><span class="aura-cost-value">{value}</span></span>'
    pips = "".join(cost_icon(t) for t in tokens)
    row_width = (len(tokens) - 1) * 70 + 82 if tokens else 0
    gx0 = 734 - row_width
    name_w = min(700, (gx0 if tokens else 734) - 22 + 34)
    name_width = name_w / 750 * 100
    name_size = max(25, min(62, int((name_w - 80) / max(len(str(row["name"])) * .51, 1)))) / 750 * 100
    raw = str(row["rules_text"])
    flavor = str(row["flavor_text"]).strip()
    n = len(raw) + (0 if is_land else len(flavor) * .7) + raw.count("\n") * 24
    body_px, flavor_px = next((body, fl) for limit, body, fl in [(110,43,25), (190,38,23), (280,32,21), (380,28,19), (float("inf"),23,16)] if n < limit)
    flavor_divider = '<div class="aura-divider"></div>' if raw.strip() else ""
    flavor_html = f'{flavor_divider}<div class="aura-flavor" style="font-size:{flavor_px / 750 * 100:.2f}cqw">“{html.escape(flavor)}”</div>' if flavor and not is_land else ""
    power = str(row["power"]).strip()
    stats = f'<div class="aura-stats"><span>{html.escape(power)}/{html.escape(str(row["toughness"]))}</span></div>' if power else ""
    number = f'{int(row["set_number"]):03d}/350' if not basic else ""
    qty = f'<div class="aura-qty">×{in_deck_qty}</div>' if in_deck_qty else ""
    checked = "checked" if flip_all else ""
    rarity = "basic" if basic else str(row["rarity"]).lower()
    is_foil = rarity in {"rare", "mythic"} and not (is_land and not basic)
    safe_uid = html.escape(uid, quote=True)

    # Land palette override for Basic Lands (CardBuilder.GetPalette)
    land_color_cls = color
    if basic and row.get("produces"):
        land_color_cls = SYM_TO_COLOR.get(str(row.get("produces")), color)

    glow_colors = {"White": "#fff2b0", "Blue": "#58caff", "Black": "#c88aff", "Red": "#ff684d", "Green": "#7cf48a", "Multicolor": "#f6d46b", "Artifact": "#c6d6e5", "Land": "#d5b48a"}
    glow_color = glow_colors.get(land_color_cls if basic else str(row.get("color", "")), "#d5b48a")

    def face(inspect: bool = False) -> str:
        rules = re.sub(r"\(([^()]*)\)", lambda m: m.group(1) if re.match(r"\s*[+-]\d+\s*/\s*[+-]\d+", m.group(1)) else "", raw) if inspect else raw
        rules = re.sub(r" +([.,;:])", r"\1", rules)
        set_name = str(row["set"])
        icon_set = "Alpha" if set_name == "Core" else set_name
        icon_rarity = "common" if basic else rarity if rarity in {"common", "uncommon", "rare"} else "rare"
        icon = local_art_data(f"icons/set_{icon_set}_{icon_rarity}.png")
        icon_html = f'<img src="{icon}" alt="{html.escape(rarity)}">' if icon else f'<span style="font-weight:900;font-size:3.4cqw;color:var(--rarity,#fff)">{html.escape(set_name[:3].upper())}</span>'
        type_label = html.escape(card_type_str.upper()).replace(" — ", " · ")

        # Latest CardBuilder.luau buildV8 full-art layout for ALL Lands (Basic & Non-Basic)
        if is_land:
            entry_turned = ""
            m_turn = re.search(r"\b(This (?:landscape|land) (?:(?:comes into play|pulls up|enters(?: the battlefield| play)?) (?:turned|tapped)))\.", rules, re.IGNORECASE)
            if m_turn:
                entry_turned = m_turn.group(0)
                rules = (rules[:m_turn.start()] + rules[m_turn.end():]).strip()

            # Parse produced Energy sigils from "Add {...} to your Energy pool" or basic produces
            produced: list[str] = []
            for clause in re.findall(r"Add (.*?) to your Energy pool", rules):
                for sym in re.findall(r"\{(\w+)\}", clause):
                    if sym not in produced:
                        produced.append(sym)
            if not produced and row.get("produces"):
                produced = [str(row.get("produces"))]

            # Keep longer rules readable, with scrolling as a fallback for unusually long cards.
            land_text_length = len(rules)
            land_text_size = max(2.5, min(4.4, 4.4 * (180 / max(land_text_length, 180)) ** 0.5))
            sigil_size = 18.13 if len(produced) <= 1 else 14.93
            sigils_html = []
            for sym in produced[:3]:
                s_src, s_fb = symbol_asset(sym)
                s_val = f'<span class="v8-sigil-val">{html.escape("◇" if sym == "C" else sym)}</span>' if s_fb else ""
                sigils_html.append(f'<div class="v8-sigil" style="width:{sigil_size:.2f}cqw;height:{sigil_size:.2f}cqw;"><img src="{s_src}" alt="{html.escape(sym)}">{s_val}</div>')

            v8_name_size = max(27, min(60, int(650 / max(len(str(row["name"])) * .51, 1)))) / 750 * 100
            entry_div = f'<div class="v8-entry-rule">{html.escape(entry_turned)}</div>' if entry_turned else ""
            collector_txt = f"{html.escape(set_name.upper())} · {number}" if number else html.escape(set_name.upper())
            return (
                f'<article class="card-face aura-front aura-v8-land aura-{html.escape(land_color_cls)} rarity-{html.escape(rarity)}{" aura-inspect-face" if inspect else ""}">'
                f'{art_html}'
                f'<div class="v8-land-sweep"></div>'
                f'<div class="v8-top-shade"></div><div class="v8-low-shade"></div>'
                f'<div class="v8-gold-rim"></div><div class="v8-inner-rim"></div>'
                f'<div class="v8-set-badge">{icon_html}</div>'
                f'{entry_div}'
                f'<div class="v8-sigils">{"".join(sigils_html)}</div>'
                f'<div class="v8-rules" tabindex="0" aria-label="Card rules" style="font-size:{land_text_size:.2f}cqw">{render_rules(rules)}</div>'
                f'<div class="v8-type-tab">{type_label}</div>'
                f'<div class="v8-name-bar"><span style="font-size:{v8_name_size:.2f}cqw">{name.upper()}</span></div>'
                f'<div class="v8-collector">{collector_txt}</div>'
                f'{qty}</article>'
            )

        # Latest CardBuilder.Build layout for Creatures, Mudras, Mantras, Seals & Artifacts
        length = len(rules) + (len(flavor) * .7 if flavor else 0)
        body = next(body for limit, body in [(110,43), (190,38), (280,32), (380,28), (float("inf"),23)] if length < limit)
        text_size = (body + (2 if inspect else 0)) / 750 * 100
        # Account for both flavor and explicit line breaks, which character counts alone miss.
        text_load = len(rules) + len(flavor) * .7 + rules.count("\n") * 35
        text_size *= min(1.0, (220 / max(text_load, 220)) ** 0.35)
        type_size = max(15, min(32, int(540 / max(len(card_type_str) * .63, 1)))) / 750 * 100
        rules_width = (532 if power else 612) / 710 * 100
        medallion = f'<div class="aura-medallion">{icon_html}</div>'
        footer_icon = f'<img class="aura-footer-icon" src="{icon}" alt="">' if icon else ""
        foil_layer = '<div class="aura-rainbow-foil"></div>' if is_foil else ""
        return (
            f'<article class="card-face aura-front aura-{color} rarity-{html.escape(rarity)}{" aura-foil-rare" if is_foil else ""}{" aura-inspect-face" if inspect else ""}" style="--pip-size:{pip_size:.2f}cqw;--name-width:{name_width:.2f}%;--name-size:{name_size:.2f}cqw;--type-size:{type_size:.2f}cqw;--rules-width:{rules_width:.2f}%">'
            f'{art_html}<div class="aura-halftone"></div><div class="aura-art-shade"></div>{foil_layer}<div class="aura-frame"></div>'
            f'<div class="aura-name"><span>{name}</span></div><div class="aura-costs">{pips}</div>'
            f'<div class="aura-type"><span>{type_label}</span></div>{medallion}'
            f'<div class="aura-rules"><div class="aura-rules-content" tabindex="0" aria-label="Card rules and flavor" style="font-size:{text_size:.2f}cqw">{render_rules(rules)}{flavor_html}</div></div>'
            f'<div class="aura-footer">{footer_icon}<span>{html.escape(set_name.upper())} · 1ST ED.</span><span>{number}</span></div>{stats}{qty}</article>'
        )
    inspect_html = (
        f'<input class="aura-inspect-toggle" type="checkbox" id="inspect_{safe_uid}">'
        f'<label class="aura-inspect-button" for="inspect_{safe_uid}">🔍 Inspect</label>'
        f'<div class="aura-inspect-overlay"><label class="aura-inspect-dismiss" for="inspect_{safe_uid}" aria-label="Close inspection"></label>'
        f'<div class="aura-inspect-panel"><label class="aura-inspect-close" for="inspect_{safe_uid}">Close ✕</label>'
        f'<div class="aura-inspect-card">{face(True)}</div></div></div>'
        if show_inspect
        else ""
    )
    return (
        f'<div class="aura-card-wrap{" aura-color-glow" if color_glow else ""}" style="--card-glow:{glow_color};"><label class="card-scene aura-card-scene{" compact" if compact else ""}" for="{safe_uid}">'
        f'<input class="flip-chk" type="checkbox" id="{safe_uid}" {checked}><div class="card-flipper">{face()}'
        '<div class="card-face aura-back" role="img" aria-label="Aura card back"></div></div></label>'
        f'{inspect_html}</div>'
    )


def validate_deck(deck_cards: dict[str, int], id_map: dict[str, pd.Series]) -> tuple[bool, int, list[str]]:
    problems: list[str] = []
    total = 0
    for cid, count in deck_cards.items():
        if cid not in id_map:
            problems.append(f"Unknown card ID: {cid}")
            continue
        card = id_map[cid]
        if count < 1:
            problems.append(f"Invalid count for {card['name']}: {count}")
            continue
        if not bool(card["basic"]) and count > MAX_COPIES:
            problems.append(f"{card['name']} ({cid}): max {MAX_COPIES} copies (has {count})")
        total += count
    if total < MIN_DECK:
        problems.append(f"Deck needs at least {MIN_DECK} cards (currently {total}).")
    if total > MAX_DECK:
        problems.append(f"Deck can have at most {MAX_DECK} cards (currently {total}).")
    return len(problems) == 0, total, problems


def auto_generate_deck(
    all_df: pd.DataFrame,
    colors: list[str],
    sets: list[str],
    target_size: int,
    archetype: str,
    seed: int | None = None,
) -> dict[str, int]:
    rng = random.Random(seed)
    chosen_colors = [c for c in colors if c in COLOR_TO_BASIC_ID]
    if not chosen_colors:
        chosen_colors = ["White", "Blue"]

    pool = all_df[~all_df["basic"]].copy()
    if sets:
        pool = pool[pool["set"].isin(sets)]

    allowed_colors = set(chosen_colors) | {"Artifact"}
    pool = pool[
        pool["color_list"].map(
            lambda cl: len([c for c in cl if c != "Multicolor"]) > 0
            and all(c in allowed_colors for c in cl if c != "Multicolor")
        )
    ]

    # Split ratios by archetype
    if archetype == "Aggro (Low Curve)":
        land_ratio, creature_ratio, max_mv = 0.35, 0.45, 4
    elif archetype == "Control (Interruption / Wish / Seal)":
        land_ratio, creature_ratio, max_mv = 0.42, 0.22, 6
    elif archetype == "Midrange":
        land_ratio, creature_ratio, max_mv = 0.40, 0.38, 6
    else:  # Balanced
        land_ratio, creature_ratio, max_mv = 0.38, 0.37, 5

    land_target = round(target_size * land_ratio)
    nonland_target = target_size - land_target
    creature_target = round(nonland_target * creature_ratio / max(1e-6, (1 - land_ratio)))
    spell_target = nonland_target - creature_target

    creatures = pool[(pool["category"] == "Creature") & (pool["energy_value"] <= max_mv)]
    if len(creatures) < 8:
        creatures = pool[pool["category"] == "Creature"]
    spells = pool[pool["category"].isin(["Mudra", "Mantra", "Seal", "Artifact"])]

    deck: dict[str, int] = {}

    # Authentic multi-cost energy curve buckets (1-drop through 5+ drop)
    if archetype == "Aggro (Low Curve)":
        curve_weights = {1: 0.34, 2: 0.36, 3: 0.22, 4: 0.08}
    elif archetype == "Control (Interruption / Wish / Seal)":
        curve_weights = {1: 0.14, 2: 0.28, 3: 0.26, 4: 0.18, 5: 0.14}
    elif archetype == "Midrange":
        curve_weights = {1: 0.14, 2: 0.26, 3: 0.26, 4: 0.20, 5: 0.14}
    else:  # Balanced
        curve_weights = {1: 0.20, 2: 0.30, 3: 0.25, 4: 0.15, 5: 0.10}

    def pick_cards(sub_df: pd.DataFrame, need: int) -> None:
        if sub_df.empty or need <= 0:
            return
        added = 0
        # First pass: fill each energy-cost curve bucket
        for cost_slot, weight in curve_weights.items():
            slot_need = max(2, round(need * weight))
            if cost_slot >= 5:
                slot_df = sub_df[sub_df["energy_value"] >= 5]
            else:
                slot_df = sub_df[sub_df["energy_value"] == cost_slot]
            recs = list(slot_df.to_dict("records"))
            rng.shuffle(recs)
            slot_added = 0
            for rec in recs:
                if slot_added >= slot_need or added >= need:
                    break
                cid = rec["id"]
                if cid in deck:
                    continue
                copies = 2 if rec["rarity"] == "rare" else rng.choice([2, 3, 4])
                copies = min(copies, MAX_COPIES, slot_need - slot_added, need - added)
                if copies > 0:
                    deck[cid] = copies
                    slot_added += copies
                    added += copies
        # Second pass: top up any remainder across the full sub_df
        if added < need:
            recs = list(sub_df.to_dict("records"))
            rng.shuffle(recs)
            for rec in recs:
                if added >= need:
                    break
                cid = rec["id"]
                if cid in deck:
                    continue
                copies = 2 if rec["rarity"] == "rare" else rng.choice([2, 3])
                copies = min(copies, MAX_COPIES, need - added)
                if copies > 0:
                    deck[cid] = copies
                    added += copies

    pick_cards(creatures, creature_target)
    pick_cards(spells, spell_target)

    # Top up any remaining nonland slots from combined pool
    current_nonland = sum(deck.values())
    if current_nonland < nonland_target:
        pick_cards(pool[pool["category"] != "Land"], nonland_target - current_nonland)

    # Distribute Basic Lands proportional to colored pip symbols in the deck
    id_lookup = {row["id"]: row for _, row in all_df.iterrows()}
    sym_counts = Counter()
    sym_to_color = {"W": "White", "U": "Blue", "B": "Black", "R": "Red", "G": "Green"}
    for cid, cnt in deck.items():
        cost = str(id_lookup[cid]["energy_cost"])
        for sym in re.findall(r"\{([WUBRG])\}", cost):
            if sym_to_color[sym] in chosen_colors:
                sym_counts[sym_to_color[sym]] += cnt

    total_syms = sum(sym_counts.values())
    lands_added = 0
    for idx, col in enumerate(chosen_colors):
        lid = COLOR_TO_BASIC_ID[col]
        if idx == len(chosen_colors) - 1:
            qty = max(1, land_target - lands_added)
        elif total_syms > 0:
            qty = max(1, round(land_target * (sym_counts[col] / total_syms)))
        else:
            qty = max(1, land_target // len(chosen_colors))
        qty = min(qty, max(0, land_target - lands_added))
        if qty > 0:
            deck[lid] = qty
            lands_added += qty

    return deck


def deck_to_luau(deck_name: str, deck_cards: dict[str, int]) -> str:
    safe_name = deck_name.replace("\\", "\\\\").replace('"', '\\"')
    lines = [
        "-- Aura TCG deck list; verify IDs and revised rules against the live game before use",
        "return {",
        f'\tname = "{safe_name}",',
        "\tcards = {",
    ]
    for cid in sorted(deck_cards.keys()):
        lines.append(f'\t\t["{cid}"] = {deck_cards[cid]},')
    lines.append("\t},")
    lines.append("}")
    return "\n".join(lines)


KESSOKU_AURA_FX_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&display=swap');
@keyframes auraBrowserDeal {
  0% { opacity: 0; transform: translateY(20px) scale(0.95); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes auraHoloSweep {
  0% { transform: translateX(-140%) skewX(-24deg); opacity: 0; }
  30% { opacity: 0.55; }
  100% { transform: translateX(220%) skewX(-24deg); opacity: 0; }
}
@keyframes auraLandRay {
  0%, 100% { transform: translateX(-110%) rotate(25deg); opacity: 0; }
  50% { transform: translateX(110%) rotate(25deg); opacity: 0.22; }
}
@keyframes auraFoilDrift {
  0%, 100% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
}
/* Full-bleed edge-to-edge artwork on every card & Inspect zoom (beats Streamlit img defaults) */
.aura-front .aura-art,
.aura-v8-land .aura-art,
.aura-inspect-card .aura-art {
  position: absolute !important;
  inset: 0 !important;
  width: 100% !important;
  height: 100% !important;
  max-width: none !important;
  max-height: none !important;
  object-fit: cover !important;
  display: block !important;
}
/* Crisp inline Energy & Turn symbols everywhere (including v8 full-art lands) */
.inline-symbol {
  display: inline-block !important;
  position: relative !important;
  width: 1.15em !important;
  height: 1.15em !important;
  vertical-align: -0.22em !important;
  white-space: nowrap;
  margin: 0 0.06em;
}
.inline-symbol img {
  display: block !important;
  width: 100% !important;
  height: 100% !important;
  max-width: none !important;
  max-height: none !important;
  object-fit: contain !important;
}
/* Latest CardBuilder.luau: Oswald rules text + white P/T with crisp black outline + Rare Rainbow Foil */
.aura-rules-content { font-family: 'Oswald', 'Barlow Condensed', sans-serif !important; font-weight: 600 !important; letter-spacing: 0.01em; }
.aura-stats { color: #FFFFFF !important; }
.aura-stats span {
  color: #FFFFFF !important;
  -webkit-text-stroke: 0.52cqw #000000;
  paint-order: stroke fill;
  text-shadow: 0 0.4cqw 0.7cqw rgba(0,0,0,.95), -0.35cqw -0.35cqw 0 #000, 0.35cqw -0.35cqw 0 #000, -0.35cqw 0.35cqw 0 #000, 0.35cqw 0.35cqw 0 #000 !important;
}
.aura-rainbow-foil {
  position: absolute; inset: 0; z-index: 4; pointer-events: none;
  background: linear-gradient(125deg, transparent 15%, rgba(255,138,216,.24) 32%, rgba(255,211,110,.24) 44%, rgba(141,255,176,.22) 55%, rgba(122,223,255,.24) 66%, rgba(180,140,255,.24) 78%, transparent 92%);
  background-size: 220% 220%;
  mix-blend-mode: screen;
  opacity: 0.55;
  animation: auraFoilDrift 5.5s ease-in-out infinite;
}
/* Latest CardBuilder.luau buildV8 Full-Art Land Layout (Basic & Dual/Special Lands) */
.aura-v8-land { background: #0E0E12 !important; }
.v8-land-sweep {
  position: absolute; inset: -20%; z-index: 2; pointer-events: none;
  background: linear-gradient(90deg, transparent, var(--glow, #FFD97A), transparent);
  animation: auraLandRay 7s ease-in-out infinite;
}
.v8-top-shade {
  position: absolute; left: 0; top: 0; width: 100%; height: 22.86%; z-index: 3; pointer-events: none;
  background: linear-gradient(180deg, rgba(11,9,16,.52), transparent);
}
.v8-low-shade {
  position: absolute; left: 0; top: 51.4%; width: 100%; height: 48.6%; z-index: 3; pointer-events: none;
  background: linear-gradient(180deg, transparent 0%, rgba(11,9,16,.62) 38%, rgba(11,9,16,.92) 100%);
}
.v8-gold-rim {
  position: absolute; inset: 0.93% 0.93% 0.67% 0.93%; z-index: 9; pointer-events: none;
  border-radius: 3.4cqw; border: 0.95cqw solid #C9A04E;
}
.v8-inner-rim {
  position: absolute; inset: 1.87% 1.87% 1.33% 1.87%; z-index: 9; pointer-events: none;
  border-radius: 2.9cqw; border: 0.28cqw solid var(--glow, #F2C65C); opacity: 0.78;
}
.v8-set-badge {
  position: absolute; left: 2.93%; top: 1.9%; width: 10.67%; aspect-ratio: 1; z-index: 10;
  border-radius: 50%; background: rgba(11,9,16,.68); border: 0.26cqw solid rgba(255,255,255,.24);
  display: grid; place-items: center;
}
.v8-set-badge img { width: 70% !important; height: 70% !important; object-fit: contain !important; }
.v8-entry-rule {
  position: absolute; left: 5.33%; right: 5.33%; top: 41.5%; z-index: 10;
  text-align: center; font-family: 'Oswald', sans-serif; font-size: 4.3cqw; font-weight: 600;
  color: #FFFFFF; text-shadow: 0 0.35cqw 0.8cqw #000, 0 0 0.4cqw #000;
}
.v8-sigils {
  position: absolute; left: 0; right: 0; top: 50.5%; z-index: 10;
  display: flex; justify-content: center; align-items: center; gap: 3.5cqw;
}
.v8-sigil {
  position: relative; display: grid; place-items: center;
  filter: drop-shadow(0 0 2.6cqw var(--glow, #F2C65C));
}
.v8-sigil img { width: 100% !important; height: 100% !important; object-fit: contain !important; }
.v8-sigil-val {
  position: absolute; font-family: 'Bangers', cursive; font-size: 7.5cqw; color: #3A342C;
}
.v8-rules {
  position: absolute; left: 5.33%; right: 5.33%; top: 69.2%; bottom: 16%; z-index: 10;
  display: block; text-align: center;
  font-family: 'Oswald', sans-serif; font-size: 4.4cqw; font-weight: 600; line-height: 1.2;
  color: #FFFFFF; text-shadow: 0 0.35cqw 0.85cqw #000, 0 0 0.35cqw #000; overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; overflow-wrap: anywhere;
}
.v8-rules p { margin: 0 0 0.25em; color: #FFFFFF !important; font: inherit !important; }
.v8-rules .kw { color: #FFD97A !important; }
.v8-rules .rem { color: #D8CCB4 !important; font-size: 0.84em; }
.v8-type-tab {
  position: absolute; left: 50%; top: 85.5%; transform: translateX(-50%); z-index: 12;
  padding: 0.65cqw 3.2cqw; border-radius: 1.5cqw;
  background: rgba(11,9,16,.94); border: 0.3cqw solid var(--glow, #F2C65C);
  color: #FFF6DA; font-family: 'Montserrat', sans-serif; font-size: 2.6cqw; font-weight: 900;
  letter-spacing: 0.06em; white-space: nowrap; max-width: 74%; overflow: hidden; text-overflow: ellipsis;
}
.v8-name-bar {
  position: absolute; left: 3.2%; right: 3.2%; top: 88.8%; height: 7.2%; z-index: 11;
  border-radius: 2.2cqw; background: rgba(11,9,16,.78); border: 0.42cqw solid var(--glow, #F2C65C);
  display: flex; align-items: center; justify-content: center; padding: 0 3.5%;
}
.v8-name-bar span {
  font-family: 'Bangers', Impact, sans-serif; color: #FFECAE; letter-spacing: 0.04em;
  text-shadow: 0 0.35cqw 0.7cqw #000; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.v8-collector {
  position: absolute; left: 0; right: 0; bottom: 0.7%; z-index: 11;
  text-align: center; font-family: 'Montserrat', sans-serif; font-size: 1.85cqw; font-weight: 800;
  letter-spacing: 0.1em; color: #CBBFA6;
}
/* Hover lift on wrapper so Inspect button rides WITH the card and ALWAYS stays clickable above it */
.aura-card-wrap {
  animation: auraBrowserDeal .46s cubic-bezier(.2,.8,.25,1) both;
  transition: transform .22s cubic-bezier(.2,.8,.25,1), filter .22s ease;
}
.aura-card-wrap:hover {
  transform: translateY(-7px) scale(1.022);
  filter: drop-shadow(0 18px 28px rgba(244,63,94,.28));
  z-index: 12;
}
.aura-card-wrap.aura-color-glow {
  filter:drop-shadow(0 0 9px var(--card-glow));
}
.aura-card-wrap.aura-color-glow:hover {
  filter:drop-shadow(0 0 14px var(--card-glow)) drop-shadow(0 6px 20px var(--card-glow));
}
.aura-inspector-card .aura-card-wrap.aura-color-glow:hover {transform:none;}
.aura-card-wrap:has(.aura-inspect-toggle:checked) {
  animation: none !important;
  transform: none !important;
  filter: none !important;
  z-index: 999999 !important;
}
.aura-card-scene { transition: none !important; }
.aura-card-scene:hover { transform: none !important; filter: none !important; z-index: auto !important; }
.aura-inspect-button {
  position: absolute !important;
  right: 8px !important;
  top: 10px !important;
  z-index: 40 !important;
  pointer-events: auto !important;
  padding: 5px 10px !important;
  border-radius: 99px !important;
  background: rgba(11,14,18,.92) !important;
  border: 1.5px solid #FDE047 !important;
  color: #FFF6DA !important;
  font: 800 11px Montserrat, sans-serif !important;
  letter-spacing: .05em !important;
  text-transform: uppercase;
  box-shadow: 0 4px 14px rgba(0,0,0,.65) !important;
  opacity: 0.92 !important;
  transition: transform .15s ease, background .15s ease, opacity .15s ease !important;
}
.aura-inspect-button:hover {
  opacity: 1 !important;
  background: #F43F5E !important;
  border-color: #FFFFFF !important;
  color: #FFFFFF !important;
  transform: scale(1.06);
}
.aura-card-face::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 14;
  pointer-events: none;
  background: linear-gradient(108deg, transparent 30%, rgba(255,255,255,.32) 48%, rgba(253,224,71,.24) 54%, transparent 70%);
  transform: translateX(-140%) skewX(-24deg);
  opacity: 0;
}
.aura-card-wrap:hover .aura-card-face::after {
  animation: auraHoloSweep .85s ease forwards;
}
.aura-control-deck {
  background: linear-gradient(160deg, rgba(244,63,94,.08), rgba(16,22,30,.88) 55%);
  border: 1px solid rgba(255,255,255,.11);
  border-top: 3px solid #F43F5E;
  border-radius: 18px;
  padding: 14px 16px 6px;
  margin-bottom: 14px;
  box-shadow: 0 12px 30px rgba(0,0,0,.28);
}
</style>"""


def inject_aura_styles() -> None:
    back_src = local_art_data("aura_card_back_upright.png") or f"{ASSET_BASE}aura_card_back_upright.png"
    border_svg_b64 = "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA3NTAgMTA1MCIgd2lkdGg9Ijc1MCIgaGVpZ2h0PSIxMDUwIiBmaWxsPSJub25lIj4NCiAgPGRlZnM+DQogICAgPCEtLSBBbnRpcXVlIEdvbGQgTWV0YWxsaWMgR3JhZGllbnQgLS0+DQogICAgPGxpbmVhckdyYWRpZW50IGlkPSJnb2xkTWFpbiIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+DQogICAgICA8c3RvcCBvZmZzZXQ9IjAlIiBzdG9wLWNvbG9yPSIjZmZmMmJkIiAvPg0KICAgICAgPHN0b3Agb2Zmc2V0PSIyMiUiIHN0b3AtY29sb3I9IiNkOGIyNDMiIC8+DQogICAgICA8c3RvcCBvZmZzZXQ9IjUwJSIgc3RvcC1jb2xvcj0iIzhiNjkxYyIgLz4NCiAgICAgIDxzdG9wIG9mZnNldD0iNzYlIiBzdG9wLWNvbG9yPSIjZjNkNjdlIiAvPg0KICAgICAgPHN0b3Agb2Zmc2V0PSIxMDAlIiBzdG9wLWNvbG9yPSIjYTg4MDIyIiAvPg0KICAgIDwvbGluZWFyR3JhZGllbnQ+DQoNCiAgICA8bGluZWFyR3JhZGllbnQgaWQ9ImdvbGRTb2Z0IiB4MT0iMCUiIHkxPSIxMDAlIiB4Mj0iMTAwJSIgeTI9IjAlIj4NCiAgICAgIDxzdG9wIG9mZnNldD0iMCUiIHN0b3AtY29sb3I9IiM4YjY5MWMiIC8+DQogICAgICA8c3RvcCBvZmZzZXQ9IjQ1JSIgc3RvcC1jb2xvcj0iI2YzZDY3ZSIgLz4NCiAgICAgIDxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2E4ODAyMiIgLz4NCiAgICA8L2xpbmVhckdyYWRpZW50Pg0KDQogICAgPHJhZGlhbEdyYWRpZW50IGlkPSJwZWFybEdlbSIgY3g9IjM1JSIgY3k9IjMwJSIgcj0iNzAlIj4NCiAgICAgIDxzdG9wIG9mZnNldD0iMCUiIHN0b3AtY29sb3I9IiNmZmZkZjciIC8+DQogICAgICA8c3RvcCBvZmZzZXQ9IjU1JSIgc3RvcC1jb2xvcj0iI2U4ZGNjMCIgLz4NCiAgICAgIDxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iIzhiNzM0NCIgLz4NCiAgICA8L3JhZGlhbEdyYWRpZW50Pg0KDQogICAgPCEtLSBTdWJ0bGUgR29sZCBEcm9wIFNoYWRvdyBmb3IgRGVwdGggLS0+DQogICAgPGZpbHRlciBpZD0iYmV2ZWxTaGFkb3ciIHg9Ii0xMCUiIHk9Ii0xMCUiIHdpZHRoPSIxMjAlIiBoZWlnaHQ9IjEyMCUiPg0KICAgICAgPGZlRHJvcFNoYWRvdyBkeD0iMCIgZHk9IjIiIHN0ZERldmlhdGlvbj0iMi41IiBmbG9vZC1jb2xvcj0iIzA0MDYwYyIgZmxvb2Qtb3BhY2l0eT0iMC44NSIgLz4NCiAgICA8L2ZpbHRlcj4NCiAgPC9kZWZzPg0KDQogIDwhLS0gMS4gT1VURVIgT0JTSURJQU4gUklNICYgUFJJTUFSWSBHT0xEIEZSQU1FUyAtLT4NCiAgPHJlY3QgeD0iNCIgeT0iNCIgd2lkdGg9Ijc0MiIgaGVpZ2h0PSIxMDQyIiByeD0iMzAiIHN0cm9rZT0iIzA4MGExMiIgc3Ryb2tlLXdpZHRoPSI4IiAvPg0KICA8cmVjdCB4PSIxNCIgeT0iMTQiIHdpZHRoPSI3MjIiIGhlaWdodD0iMTAyMiIgcng9IjI0IiBzdHJva2U9InVybCgjZ29sZE1haW4pIiBzdHJva2Utd2lkdGg9IjMiIC8+DQogIDxyZWN0IHg9IjIyIiB5PSIyMiIgd2lkdGg9IjcwNiIgaGVpZ2h0PSIxMDA2IiByeD0iMTkiIHN0cm9rZT0iIzA4MGExMiIgc3Ryb2tlLXdpZHRoPSIzIiAvPg0KICA8cmVjdCB4PSIyNiIgeT0iMjYiIHdpZHRoPSI2OTgiIGhlaWdodD0iOTk4IiByeD0iMTciIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iNC41IiBmaWx0ZXI9InVybCgjYmV2ZWxTaGFkb3cpIiAvPg0KDQogIDwhLS0gMi4gUkVDRVNTRUQgQkVBREVEICYgSEFJUkxJTkUgSU5ORVIgVFJJTSAtLT4NCiAgPHJlY3QgeD0iMzYiIHk9IjM2IiB3aWR0aD0iNjc4IiBoZWlnaHQ9Ijk3OCIgcng9IjEzIiBzdHJva2U9InVybCgjZ29sZFNvZnQpIiBzdHJva2Utd2lkdGg9IjEuMiIgb3BhY2l0eT0iMC44NSIgLz4NCiAgPHJlY3QgeD0iNDIiIHk9IjQyIiB3aWR0aD0iNjY2IiBoZWlnaHQ9Ijk2NiIgcng9IjEwIiBzdHJva2U9InVybCgjZ29sZE1haW4pIiBzdHJva2Utd2lkdGg9IjEuNSIgc3Ryb2tlLWRhc2hhcnJheT0iMiA3IiBzdHJva2UtbGluZWNhcD0icm91bmQiIG9wYWNpdHk9IjAuNyIgLz4NCiAgPHJlY3QgeD0iNDgiIHk9IjQ4IiB3aWR0aD0iNjU0IiBoZWlnaHQ9Ijk1NCIgcng9IjgiIHN0cm9rZT0idXJsKCNnb2xkU29mdCkiIHN0cm9rZS13aWR0aD0iMSIgb3BhY2l0eT0iMC41IiAvPg0KDQogIDwhLS0gMy4gT1JOQVRFIFNZTU1FVFJJQ0FMIENPUk5FUiBGSUxJR1JFRSAtLT4NCiAgPGcgaWQ9Im9ybmF0ZUNvcm5lciIgZmlsdGVyPSJ1cmwoI2JldmVsU2hhZG93KSI+DQogICAgPCEtLSBDb3JuZXIgQmFja2luZyBQbGF0ZSAtLT4NCiAgICA8cGF0aCBkPSJNIDI2IDE1NiBMIDI2IDQ0IFEgMjYgMjYgNDQgMjYgTCAxNTYgMjYgTCAxMzggNDIgTCA0MiA0MiBMIDQyIDEzOCBaIiBmaWxsPSIjMGQxMTFmIiBmaWxsLW9wYWNpdHk9IjAuNzUiIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iMiIgLz4NCg0KICAgIDwhLS0gUHJpbWFyeSBTd2VlcGluZyBTY3JvbGx3b3JrIC0tPg0KICAgIDxwYXRoIGQ9Ik0gNDIgMTQ2IEMgNDIgOTYsIDU2IDY4LCA4NCA1MiBDIDEwMiA0MiwgMTI2IDQyLCAxNDYgNDIiIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iMi41IiBzdHJva2UtbGluZWNhcD0icm91bmQiIC8+DQogICAgPHBhdGggZD0iTSA1MiAxMjQgQyA1MiA4OCwgNjggNjgsIDkyIDU4IEMgMTA2IDUyLCAxMjAgNTIsIDEyNCA1MiIgc3Ryb2tlPSJ1cmwoI2dvbGRTb2Z0KSIgc3Ryb2tlLXdpZHRoPSIxLjYiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgLz4NCg0KICAgIDwhLS0gSW5uZXIgRmxvdXJpc2ggQ3VybHMgLS0+DQogICAgPHBhdGggZD0iTSA0OCA5NiBDIDY0IDk2LCA3NCA4NCwgNjggNzIgQyA2MyA2MywgNTIgNjgsIDU2IDc2IiBzdHJva2U9InVybCgjZ29sZE1haW4pIiBzdHJva2Utd2lkdGg9IjEuOCIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiAvPg0KICAgIDxwYXRoIGQ9Ik0gOTYgNDggQyA5NiA2NCwgODQgNzQsIDcyIDY4IEMgNjMgNjMsIDY4IDUyLCA3NiA1NiIgc3Ryb2tlPSJ1cmwoI2dvbGRNYWluKSIgc3Ryb2tlLXdpZHRoPSIxLjgiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgLz4NCg0KICAgIDwhLS0gRGlhZ29uYWwgU3BlYXIgJiBEaWFtb25kIC0tPg0KICAgIDxwYXRoIGQ9Ik0gNDIgNDIgTCA4OCA4OCIgc3Ryb2tlPSJ1cmwoI2dvbGRNYWluKSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIC8+DQogICAgPHBvbHlnb24gcG9pbnRzPSI4OCw3NCAxMDIsODggODgsMTAyIDc0LDg4IiBmaWxsPSIjMGQxMTFmIiBzdHJva2U9InVybCgjZ29sZE1haW4pIiBzdHJva2Utd2lkdGg9IjIiIC8+DQogICAgPHBvbHlnb24gcG9pbnRzPSI4OCw4MCA5Niw4OCA4OCw5NiA4MCw4OCIgZmlsbD0idXJsKCNnb2xkTWFpbikiIC8+DQoNCiAgICA8IS0tIENvcm5lciBQZWFybCAvIENhYm9jaG9uIC0tPg0KICAgIDxjaXJjbGUgY3g9IjU0IiBjeT0iNTQiIHI9IjkiIGZpbGw9IiMwODBhMTIiIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iMi4yIiAvPg0KICAgIDxjaXJjbGUgY3g9IjU0IiBjeT0iNTQiIHI9IjYiIGZpbGw9InVybCgjcGVhcmxHZW0pIiAvPg0KDQogICAgPCEtLSBTZWNvbmRhcnkgQWNjZW50IFBlYXJscyAtLT4NCiAgICA8Y2lyY2xlIGN4PSIxMTgiIGN5PSI0MCIgcj0iMy41IiBmaWxsPSJ1cmwoI3BlYXJsR2VtKSIgc3Ryb2tlPSIjMDgwYTEyIiBzdHJva2Utd2lkdGg9IjEiIC8+DQogICAgPGNpcmNsZSBjeD0iNDAiIGN5PSIxMTgiIHI9IjMuNSIgZmlsbD0idXJsKCNwZWFybEdlbSkiIHN0cm9rZT0iIzA4MGExMiIgc3Ryb2tlLXdpZHRoPSIxIiAvPg0KICA8L2c+DQoNCiAgPCEtLSBNaXJyb3IgQ29ybmVyIEZpbGlncmVlIHRvIFJlbWFpbmluZyAzIENvcm5lcnMgLS0+DQogIDxnIHRyYW5zZm9ybT0idHJhbnNsYXRlKDc1MCwgMCkgc2NhbGUoLTEsIDEpIj48dXNlIGhyZWY9IiNvcm5hdGVDb3JuZXIiIC8+PC9nPg0KICA8ZyB0cmFuc2Zvcm09InRyYW5zbGF0ZSgwLCAxMDUwKSBzY2FsZSgxLCAtMSkiPjx1c2UgaHJlZj0iI29ybmF0ZUNvcm5lciIgLz48L2c+DQogIDxnIHRyYW5zZm9ybT0idHJhbnNsYXRlKDc1MCwgMTA1MCkgc2NhbGUoLTEsIC0xKSI+PHVzZSBocmVmPSIjb3JuYXRlQ29ybmVyIiAvPjwvZz4NCg0KICA8IS0tIDQuIFRPUCAmIEJPVFRPTSBNSURQT0lOVCBNRURBTExJT05TIC0tPg0KICA8ZyBpZD0ibWlkVG9wQm90dG9tIiBmaWx0ZXI9InVybCgjYmV2ZWxTaGFkb3cpIj4NCiAgICA8cGF0aCBkPSJNIDMxNSAyNiBRIDM0NSAyNiAzNjAgNDQgTCAzNzUgNTYgTCAzOTAgNDQgUSA0MDUgMjYgNDM1IDI2IiBmaWxsPSIjMGQxMTFmIiBmaWxsLW9wYWNpdHk9IjAuODUiIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iMi4yIiAvPg0KICAgIDxwYXRoIGQ9Ik0gMzMyIDMyIEMgMzQ4IDMyLCAzNTYgNDAsIDM2NiA0MiIgc3Ryb2tlPSJ1cmwoI2dvbGRTb2Z0KSIgc3Ryb2tlLXdpZHRoPSIxLjQiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgLz4NCiAgICA8cGF0aCBkPSJNIDQxOCAzMiBDIDQwMiAzMiwgMzk0IDQwLCAzODQgNDIiIHN0cm9rZT0idXJsKCNnb2xkU29mdCkiIHN0cm9rZS13aWR0aD0iMS40IiBzdHJva2UtbGluZWNhcD0icm91bmQiIC8+DQogICAgPHBvbHlnb24gcG9pbnRzPSIzNzUsMTggMzg2LDMyIDM3NSw0NiAzNjQsMzIiIGZpbGw9IiMwZDExMWYiIHN0cm9rZT0idXJsKCNnb2xkTWFpbikiIHN0cm9rZS13aWR0aD0iMiIgLz4NCiAgICA8Y2lyY2xlIGN4PSIzNzUiIGN5PSIzMiIgcj0iNSIgZmlsbD0idXJsKCNwZWFybEdlbSkiIC8+DQogIDwvZz4NCiAgPGcgdHJhbnNmb3JtPSJ0cmFuc2xhdGUoMCwgMTA1MCkgc2NhbGUoMSwgLTEpIj48dXNlIGhyZWY9IiNtaWRUb3BCb3R0b20iIC8+PC9nPg0KDQogIDwhLS0gNS4gTEVGVCAmIFJJR0hUIE1JRFBPSU5UIE1FREFMTElPTlMgLS0+DQogIDxnIGlkPSJtaWRMZWZ0UmlnaHQiIGZpbHRlcj0idXJsKCNiZXZlbFNoYWRvdykiPg0KICAgIDxwYXRoIGQ9Ik0gMjYgNDY1IFEgMjYgNDk1IDQ0IDUxMCBMIDU2IDUyNSBMIDQ0IDU0MCBRIDI2IDU1NSAyNiA1ODUiIGZpbGw9IiMwZDExMWYiIGZpbGwtb3BhY2l0eT0iMC44NSIgc3Ryb2tlPSJ1cmwoI2dvbGRNYWluKSIgc3Ryb2tlLXdpZHRoPSIyLjIiIC8+DQogICAgPHBhdGggZD0iTSAzMiA0ODIgQyAzMiA0OTgsIDQwIDUwNiwgNDIgNTE2IiBzdHJva2U9InVybCgjZ29sZFNvZnQpIiBzdHJva2Utd2lkdGg9IjEuNCIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiAvPg0KICAgIDxwYXRoIGQ9Ik0gMzIgNTY4IEMgMzIgNTUyLCA0MCA1NDQsIDQyIDUzNCIgc3Ryb2tlPSJ1cmwoI2dvbGRTb2Z0KSIgc3Ryb2tlLXdpZHRoPSIxLjQiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgLz4NCiAgICA8cG9seWdvbiBwb2ludHM9IjE4LDUyNSAzMiw1MTQgNDYsNTI1IDMyLDUzNiIgZmlsbD0iIzBkMTExZiIgc3Ryb2tlPSJ1cmwoI2dvbGRNYWluKSIgc3Ryb2tlLXdpZHRoPSIyIiAvPg0KICAgIDxjaXJjbGUgY3g9IjMyIiBjeT0iNTI1IiByPSI1IiBmaWxsPSJ1cmwoI3BlYXJsR2VtKSIgLz4NCiAgPC9nPg0KICA8ZyB0cmFuc2Zvcm09InRyYW5zbGF0ZSg3NTAsIDApIHNjYWxlKC0xLCAxKSI+PHVzZSBocmVmPSIjbWlkTGVmdFJpZ2h0IiAvPjwvZz4NCjwvc3ZnPg0K"
    back_css = (
        f'<style>'
        f'.card-face.aura-back {{ position: relative; overflow: hidden; background: #090b12 url("{back_src}") center/cover no-repeat; }}'
        f'.card-face.aura-back::after {{ content: ""; position: absolute; inset: 0; background: url("data:image/svg+xml;base64,{border_svg_b64}") center/100% 100% no-repeat; pointer-events: none; }}'
        f'</style>'
    )
    st.html(back_css + build_ui_texture_css() + COMIC_CSS.replace("/app/static/", ASSET_BASE) + KESSOKU_AURA_FX_CSS)


@st.dialog("Aura! TCG — Card Inspector", width="large")
def inspect_card_dialog(card_id: str) -> None:
    """Large view of one card plus its details (used by the booster pull Inspect buttons)."""
    df = load_cards()
    match = df[df["id"] == card_id]
    if match.empty:
        st.warning("That card could not be found.")
        return
    row = match.iloc[0]
    def esc(key: str) -> str:
        return html.escape(str(row.get(key, "") or ""))

    chips = [
        f'<span class="k-chip">{esc("set")} SET</span>',
        f'<span class="k-chip">{esc("rarity").upper() or "BASIC"}</span>',
        f'<span class="k-chip">{esc("color").upper()}</span>',
    ]
    if not bool(row.get("basic", False)):
        chips.append(f'<span class="k-chip">{esc("collector_label")}</span>')
    cost = render_pips(esc("energy_cost")) if str(row.get("energy_cost", "")).strip() else ""
    if str(row.get("power", "")).strip():
        chips.append(f'<span class="k-chip">P/T {esc("power")}/{esc("toughness")}</span>')
    rules = render_pips(esc("rules_text")).replace("\n", "<br>")
    flavor = esc("flavor_text")
    card = render_card_html(row, False, f"dlg_{card_id}", show_inspect=False, color_glow=True)
    st.html(
        f"""<style>
        [data-testid="stDialog"]:has(.aura-inspector-layout) > div:has([role="dialog"]) {{
          width:min(calc(100vw - 104px), 1500px) !important; max-width:calc(100% - 104px) !important; overflow:visible !important;
        }}
        [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] {{
          width:100% !important; max-width:100% !important; box-sizing:border-box;
          max-height:none !important; overflow:visible !important;
        }}
        [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] > h2[slot="title"] {{
          position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap;
        }}
        [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] > button[aria-label="Close"] {{
          top:0; right:-48px; width:36px; height:36px; color:#fff; background:linear-gradient(145deg, #ff7181 0%, #e82546 48%, #a50d29 100%); border:2px solid #08080b; border-radius:8px; box-shadow:inset 0 1px 0 #ffadb5, inset 0 -3px 0 #79091e, 0 3px 7px #0009; z-index:2;
        }}
        [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] > button[aria-label="Close"] svg {{width:22px; height:22px; overflow:visible; filter:drop-shadow(1px 0 0 #000) drop-shadow(-1px 0 0 #000) drop-shadow(0 1px 0 #000) drop-shadow(0 -1px 0 #000);}}
        [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] > h2[slot="title"] + div {{
          max-height:calc(100dvh - 96px); overflow-y:auto; overflow-x:hidden;
        }}
        .aura-inspector-layout {{display:grid; grid-template-columns:minmax(0, 1fr) minmax(0, 1.15fr); gap:clamp(20px, 3vw, 48px); width:100%; min-width:0;}}
        .aura-inspector-card {{position:relative; width:min(100%, 560px, max(180px, calc((100dvh - 190px) * 5 / 7))); min-width:0; margin:0 auto;}}
        .aura-art-toggle {{position:absolute; width:1px; height:1px; opacity:0;}}
        .aura-art-toggle-button {{display:table; position:relative; z-index:30; margin-top:auto; align-self:flex-start; white-space:nowrap; cursor:pointer; padding:10px 13px; border:1px solid #f2cc77; border-radius:9px; background:rgba(12,14,20,.92); color:#fff4d1; font:800 clamp(11px,1vw,15px) Montserrat,sans-serif; letter-spacing:.04em; box-shadow:0 3px 12px #0009;}}
        .aura-art-toggle-button:hover {{background:#6a4b1c;}}
        .aura-inspector-layout:has(.aura-art-toggle:focus-visible) .aura-art-toggle-button {{outline:3px solid #fff; outline-offset:3px;}}
        .aura-art-toggle:checked ~ .aura-card-wrap .aura-front > :not(.aura-art):not(.aura-art-placeholder):not(.aura-frame):not(.v8-gold-rim):not(.v8-inner-rim) {{display:none !important;}}
        .aura-art-toggle-button .art-show-card, .aura-inspector-layout:has(.aura-art-toggle:checked) .aura-art-toggle-button .art-show-full {{display:none;}}
        .aura-inspector-layout:has(.aura-art-toggle:checked) .aura-art-toggle-button .art-show-card {{display:inline;}}
        .aura-inspector-card .aura-rules-content {{overflow-y:auto !important; scrollbar-width:thin; overscroll-behavior:contain;}}
        .aura-inspector-details {{display:flex; flex-direction:column; align-items:stretch; min-width:0; max-width:100%; overflow-wrap:anywhere; color:#F5F3EE;}}
        .aura-inspector-details .inspector-chips {{display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px;}}
        .aura-inspector-details .k-chip {{font-size:clamp(16px, 1.2vw, 19px) !important; padding:9px 14px !important;}}
        .aura-inspector-details .inspector-kicker {{font-size:clamp(16px, 1.2vw, 19px); font-weight:900; letter-spacing:.1em; color:#F43F5E; border-bottom:4px solid #F43F5E; padding-bottom:16px;}}
        .aura-inspector-title {{display:flex; align-items:flex-start; justify-content:space-between; gap:12px; margin:10px 0 18px; font-size:clamp(36px, 3.5vw, 54px); line-height:1.1;}}
        .aura-inspector-details h2 {{font-size:inherit !important; line-height:inherit; margin:0; min-width:0;}}
        .aura-inspector-cost {{display:flex; flex-wrap:wrap; justify-content:flex-end; flex-shrink:0; gap:2px;}}
        .aura-inspector-cost .inline-symbol {{width:1em; height:1em; font-size:inherit;}}
        .aura-inspector-details .inspector-rules {{font-size:clamp(24px, 2.1vw, 32px) !important; line-height:1.55 !important; white-space:normal;}}
        .aura-inspector-details .inspector-flavor {{font-size:clamp(21px, 1.7vw, 26px) !important; line-height:1.5; font-style:italic; color:#AEB7C2;}}
        @media (max-width: 700px) {{
          [data-testid="stDialog"]:has(.aura-inspector-layout) > div:has([role="dialog"]) {{width:calc(100vw - 32px) !important; max-width:calc(100% - 32px) !important;}}
          [data-testid="stDialog"]:has(.aura-inspector-layout) [role="dialog"] > button[aria-label="Close"] {{top:-42px; right:0;}}
          .aura-inspector-layout {{grid-template-columns:minmax(0, 1fr);}}
          .aura-art-toggle-button {{margin-top:16px;}}
        }}
        </style>
        <div class="aura-inspector-layout">
          <div class="aura-inspector-card">
            <input class="aura-art-toggle" type="checkbox" id="aura-show-full-art" aria-label="Show full art">
            {card}
          </div>
          <div class="aura-inspector-details">
            <div class="inspector-kicker">{html.escape(card_id)} &bull; {esc("card_type").upper()}</div>
            <div class="aura-inspector-title"><h2>{esc("name")}</h2>{f'<div class="aura-inspector-cost">{cost}</div>' if cost else ""}</div>
            <div class="inspector-chips">{''.join(chips)}</div>
            {f'<p class="inspector-rules">{rules}</p>' if rules else ''}
            {f'<p class="inspector-flavor">{flavor}</p>' if flavor else ''}
            <label class="aura-art-toggle-button" for="aura-show-full-art"><span class="art-show-full">SHOW FULL ART</span><span class="art-show-card">SHOW CARD</span></label>
          </div>
        </div>"""
    )



def render_aura_tcg(preview: bool = False) -> None:
    # ==================== INIT STATE & LOAD DATA ====================
    inject_aura_styles()
    scope = "preview_" if preview else ""
    set_options = PREVIEW_SETS if preview else RELEASED_SETS
    df = load_cards() if preview else load_released_aura_cards()
    df = df[df["set"].isin(set_options)].copy()
    id_map = {row["id"]: row for _, row in df.iterrows()}

    st.caption("Upcoming cards are work in progress; artwork and balance may change. Preview packs are simulations only." if preview else "Web packs and decks are simulations; revised card behaviors are not yet certified for live Roblox matches.")

    if "deck_name" not in st.session_state:
        st.session_state.deck_name = "My Aura Deck"
    if "deck_cards" not in st.session_state:
        st.session_state.deck_cards = {}
    if "test_hand" not in st.session_state:
        st.session_state.test_hand = []

    if not preview:
        st.session_state.deck_cards = {cid: qty for cid, qty in st.session_state.deck_cards.items() if cid in id_map}
        st.session_state.test_hand = [cid for cid in st.session_state.test_hand if cid in id_map]

    # ==================== SECTION 1: BOOSTER PACK OPENING TRIAL ====================
    with section('aura_booster_pack_trial', '01 • BOOSTER PACK TRIAL', 'Open a 7-Card Aura! Booster Pack', 'Choose an expansion and simulate opening a pack — 4 Commons, 2 Uncommons, and 1 Guaranteed Rare Foil.'):
        with st.container():
            st.html(
                """<style>
                @keyframes auraPackFloat {
                  0%, 100% { transform: translateY(0) rotate(-1.5deg); }
                  50% { transform: translateY(-9px) rotate(1.5deg); }
                }
                @keyframes auraCardReveal {
                  0% { opacity: 0; transform: perspective(900px) translateY(34px) rotateY(165deg) scale(0.82); filter: brightness(1.7); }
                  65% { opacity: 1; transform: perspective(900px) translateY(-6px) rotateY(-8deg) scale(1.03); filter: brightness(1.18); }
                  100% { opacity: 1; transform: perspective(900px) translateY(0) rotateY(0deg) scale(1); filter: brightness(1); }
                }
                @keyframes auraRarePulse {
                  0%, 100% { box-shadow: 0 0 22px rgba(250, 204, 21, 0.55), 0 0 44px rgba(244, 63, 94, 0.35); }
                  50% { box-shadow: 0 0 38px rgba(250, 204, 21, 0.9), 0 0 68px rgba(244, 63, 94, 0.6); }
                }
                .aura-pack-stage {
                  display: flex; align-items: center; justify-content: center; gap: 28px; flex-wrap: wrap;
                  padding: 20px 24px; border-radius: 22px; margin-bottom: 18px;
                  background: radial-gradient(circle at 25% 50%, rgba(244,63,94,.20), rgba(14,18,26,.92) 65%);
                  border: 1px solid rgba(255,255,255,.12);
                }
                .aura-pack-foil {
                  width: min(340px, 65vw); border-radius: 14px;
                  box-shadow: 0 22px 48px rgba(0,0,0,.65), 0 0 30px rgba(244,63,94,.32);
                  animation: auraPackFloat 3.4s ease-in-out infinite;
                  transition:filter .2s ease;
                }
                .aura-pack-foil:hover {filter:brightness(1.15) drop-shadow(0 0 18px rgba(244,63,94,.65)); animation-play-state:paused;}
                .aura-pull-slot {
                  opacity: 0;
                  animation: auraCardReveal 0.72s cubic-bezier(.22,.82,.26,1) forwards;
                  animation-delay: var(--delay, 0s);
                  border-radius: 14px;
                  position: relative;
                }
                .aura-pull-slot.is-rare {
                  border-radius: 14px;
                  animation: auraCardReveal 0.85s cubic-bezier(.22,.82,.26,1) forwards, auraRarePulse 2.4s ease-in-out 1.1s infinite;
                  animation-delay: var(--delay, 0.72s), 1.4s;
                }
                .aura-pull-tag {
                  text-align: center; font-size: 10px; font-weight: 900; letter-spacing: .12em;
                  padding: 3px 8px; border-radius: 99px; margin-bottom: 6px; display: inline-block;
                }
                </style>"""
            )

            if scope + "aura_pack_cards" not in st.session_state:
                st.session_state[scope + "aura_pack_cards"] = []
            if scope + "aura_pack_nonce" not in st.session_state:
                st.session_state[scope + "aura_pack_nonce"] = 0

            pack_options = [name for name in set_options if name != "Core"]
            if st.session_state.get(scope + "aura_pack_set") not in pack_options:
                st.session_state[scope + "aura_pack_set"] = pack_options[0]
            pk_c1, pk_c2, pk_c3 = st.columns([1.2, 1.0, 1.0], gap="medium")
            with pk_c1:
                pack_set = st.selectbox(
                    "Choose Booster Set",
                    pack_options,
                    index=0,
                    key=scope + "aura_pack_set",
                ) or set_options[0]
            if st.session_state.get(scope + "aura_revealed_set") != pack_set:
                st.session_state[scope + "aura_pack_cards"] = []
                st.session_state[scope + "aura_revealed_set"] = pack_set
            with pk_c2:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                rip_pack = st.button(f"⚡ RIP {pack_set.upper()} BOOSTER PACK (7 CARDS)", key=scope + "aura_rip_pack_btn", width="stretch")
            with pk_c3:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if not preview and st.session_state[scope + "aura_pack_cards"] and st.button("➕ ADD ALL 7 PULLED CARDS TO DECK", key=scope + "aura_add_all_pack", width="stretch"):
                    for cid in st.session_state[scope + "aura_pack_cards"]:
                        cur = st.session_state.deck_cards.get(cid, 0)
                        if cur < MAX_COPIES and sum(st.session_state.deck_cards.values()) < MAX_DECK:
                            st.session_state.deck_cards[cid] = cur + 1
                    st.toast("Added pulled booster cards to your deck!")
                    st.rerun()

            pack_img_uri = local_art_data(f"packs/pack_{pack_set.lower()}.png")
            pack_img_tag = f'<img src="{pack_img_uri}" class="aura-pack-foil" alt="{pack_set} Booster Pack"/>' if pack_img_uri else ""

            if preview and not pack_img_uri:
                from kessoku_site.expansion_preview import placeholder_pack
                pack_img_tag = placeholder_pack(pack_set, "#F43F5E", "AURA!")

            if rip_pack or (not preview and st.session_state.pop("aura_open_requested", False)):
                set_df = df[(df["set"] == pack_set) & (~df["basic"])]
                commons = set_df[set_df["rarity"].str.lower() == "common"]["id"].tolist()
                uncommons = set_df[set_df["rarity"].str.lower() == "uncommon"]["id"].tolist()
                rares = set_df[set_df["rarity"].str.lower().isin(["rare", "mythic", "legendary"])]["id"].tolist()
                pulls: list[str] = []
                if len(commons) >= 4:
                    pulls.extend(random.sample(commons, 4))
                if len(uncommons) >= 2:
                    pulls.extend(random.sample(uncommons, 2))
                if rares:
                    pulls.append(random.choice(rares))
                elif len(set_df) > 0:
                    pulls.append(random.choice(set_df["id"].tolist()))
                st.session_state[scope + "aura_pack_cards"] = pulls
                st.session_state[scope + "aura_pack_nonce"] += 1

            if not st.session_state[scope + "aura_pack_cards"]:
                st.html(
                    f"""<div class="aura-pack-stage">
                      {pack_img_tag}
                      <div style="max-width:460px;">
                        <div style="font-size:11px;font-weight:900;letter-spacing:.16em;color:#F43F5E;">AURA! TCG BOOSTER SIMULATOR</div>
                        <h3 style="margin:6px 0 8px;font-size:28px;font-weight:950;color:#F5F3EE;">Test-Open a {pack_set} Booster Pack</h3>
                        <p style="margin:0;font-size:13.5px;color:#C8D0DC;line-height:1.55;">
                          Every 7-card booster contains <strong>4 Commons</strong>, <strong>2 Uncommons</strong>, and <strong>1 Guaranteed Rare Centerpiece</strong> — rendered live with comic card frames, energy sigils, and available artwork.
                        </p>
                      </div>
                    </div>"""
                )
            else:
                nonce = st.session_state[scope + "aura_pack_nonce"]
                mini_pack_tag = f'<img src="{pack_img_uri}" style="width:92px;border-radius:10px;box-shadow:0 12px 26px rgba(0,0,0,.6);" alt="{pack_set} Pack"/>' if pack_img_uri else ""
                st.html(
                    f"""<div class="aura-pack-stage" style="padding:14px 20px;">
                      {mini_pack_tag}
                      <div>
                        <div style="font-size:11px;font-weight:900;letter-spacing:.15em;color:#FDE047;">PACK #{nonce} OPENED &bull; {pack_set.upper()} EDITION</div>
                        <div style="font-size:20px;font-weight:950;color:#F5F3EE;margin-top:2px;">7 Cards Revealed — Click any card to flip or inspect!</div>
                      </div>
                    </div>"""
                )
                pulled_rows = [id_map[cid] for cid in st.session_state[scope + "aura_pack_cards"] if cid in id_map]
                row1 = st.columns(4, gap="medium")
                for idx, r in enumerate(pulled_rows[:4]):
                    with row1[idx]:
                        uid = f"pk_{nonce}_{idx}_{r['id']}"
                        card_markup = render_card_html(r, False, uid, in_deck_qty=0 if preview else st.session_state.deck_cards.get(r["id"], 0), show_inspect=False)
                        st.html(
                            f'<div class="aura-pull-slot" style="--delay:{idx * 0.12:.2f}s;">'
                            f'<div style="text-align:center;"><span class="aura-pull-tag" style="background:rgba(148,163,184,.2);color:#E2E8F0;">COMMON #{idx+1}</span></div>'
                            f'{card_markup}</div>'
                        )
                        if st.button(f"🔍 Inspect · {r['name'][:16]}", key=f"{scope}pk_insp_{nonce}_{idx}", width="stretch"):
                            inspect_card_dialog(r["id"])

                if len(pulled_rows) > 4:
                    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
                    row2 = st.columns(3, gap="medium")
                    for j, r in enumerate(pulled_rows[4:7]):
                        idx = 4 + j
                        is_rare = (j == len(pulled_rows[4:7]) - 1)
                        rar_cls = " is-rare" if is_rare else ""
                        badge_style = "background:linear-gradient(90deg,#FDE047,#F43F5E);color:#0B0E12;" if is_rare else "background:rgba(56,189,248,.22);color:#7DD3FC;"
                        badge_lbl = f"★ GUARANTEED {str(r['rarity']).upper()} ★" if is_rare else f"UNCOMMON #{j+1}"
                        with row2[j]:
                            uid = f"pk_{nonce}_{idx}_{r['id']}"
                            card_markup = render_card_html(r, False, uid, in_deck_qty=0 if preview else st.session_state.deck_cards.get(r["id"], 0), show_inspect=False)
                            st.html(
                                f'<div class="aura-pull-slot{rar_cls}" style="--delay:{idx * 0.14:.2f}s;">'
                                f'<div style="text-align:center;"><span class="aura-pull-tag" style="{badge_style}">{badge_lbl}</span></div>'
                                f'{card_markup}</div>'
                            )
                            if st.button(f"🔍 Inspect · {r['name'][:18]}", key=f"{scope}pk_insp_{nonce}_{idx}", width="stretch"):
                                inspect_card_dialog(r["id"])


        def adjust_deck_card(cid: str, delta: int) -> None:
            cur = st.session_state.deck_cards.get(cid, 0)
            card = id_map[cid]
            cap = MAX_DECK if bool(card["basic"]) else MAX_COPIES
            nxt = max(0, min(cap, cur + delta))
            if nxt == 0:
                st.session_state.deck_cards.pop(cid, None)
            else:
                st.session_state.deck_cards[cid] = nxt

        def render_interactive_card_grid(
            cards_df: pd.DataFrame,
            key_prefix: str,
            cols_per_row: int = 4,
            flip_cards: bool = False,
        ) -> None:
            """Render cards in a visual grid with instant 1-tap Add / Remove deck controls under each card."""
            records = [row for _, row in cards_df.iterrows()]
            for row_start in range(0, len(records), cols_per_row):
                batch = records[row_start : row_start + cols_per_row]
                cols = st.columns(cols_per_row, gap="medium")
                for col_idx, row in enumerate(batch):
                    cid = str(row["id"])
                    is_basic = bool(row["basic"])
                    cap = MAX_DECK if is_basic else MAX_COPIES
                    qty = 0 if preview else st.session_state.deck_cards.get(cid, 0)
                    with cols[col_idx]:
                        st.html(
                            render_card_html(
                                row,
                                flip_all=flip_cards,
                                uid=f"{key_prefix}_{cid}_{row_start + col_idx}",
                                in_deck_qty=qty,
                                compact=True,
                                show_inspect=False,
                                color_glow=True,
                            )
                        )
                        if preview:
                            if st.button("🔍 Inspect", key=f"{scope}inspect_{key_prefix}_{cid}_{row_start + col_idx}", width="stretch"):
                                inspect_card_dialog(cid)
                            continue
                        inspect_col, add_col = st.columns(2, gap="small")
                        with inspect_col:
                            if st.button("🔍 Inspect", key=f"{scope}card_inspect_{key_prefix}_{cid}_{row_start + col_idx}", width="stretch"):
                                inspect_card_dialog(cid)
                        with add_col:
                            st.button(
                                f"＋ Add ({qty})" if qty else "＋ Add",
                                key=f"{scope}card_add_{key_prefix}_{cid}_{row_start + col_idx}",
                                on_click=adjust_deck_card,
                                args=(cid, 1),
                                disabled=(qty >= cap),
                                width="stretch",
                                help=f"Add 1 copy of {row['name']}",
                            )
                        if qty:
                            limit_txt = "∞" if is_basic else str(cap)
                            st.button(
                                f"− Remove · {qty} / {limit_txt}",
                                key=f"{scope}card_remove_{key_prefix}_{cid}_{row_start + col_idx}",
                                on_click=adjust_deck_card,
                                args=(cid, -1),
                                width="stretch",
                                help="Remove 1 copy",
                            )

    # ==================== SECTION 2: CARD GALLERY ====================
    with section('aura_card_gallery', '02 • CARD GALLERY', f'Browse All {len(df):,} Cards', 'Filter by set, Energy color, type, or rarity — click any card to flip or inspect enlarged artwork.'):
        # ==================== INLINE KESSOKU GLASS CONTROL DECK ====================
        st.html(
            f"""<div class="aura-control-deck">
              <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:4px;">
                <span style="font-size:11px;font-weight:900;letter-spacing:.15em;color:#F43F5E;">⚡ CARD BROWSER CONTROLS &bull; CLICK ANY CARD TO FLIP &bull; HOVER FOR HOLO FOIL</span>
                <span style="font-size:11px;color:#9AA4B2;font-weight:700;">{" &middot; ".join(name.upper() for name in set_options)}</span>
              </div>
            </div>"""
        )
        color_options = ["White", "Blue", "Black", "Red", "Green", "Multicolor", "Artifact", "Land"]
        fc1, fc6, fc7, fc8 = st.columns([1.6, 1.25, 0.9, 0.7], gap="small")
        with fc1:
            search = st.text_input("Search Cards", placeholder="Name, ID, collector number, type, rules...", key=scope + "aura_f_search")
        with fc6:
            sort_choice = st.selectbox(
                "Sort By",
                ["Set Order (Sequential)", "Set Order (Color Mix)", "Energy: Low → High", "Energy: High → Low", "Name: A → Z", "ATK: High → Low"],
                key=scope + "aura_f_sort",
            )
        with fc7:
            page_size = st.select_slider("Cards / Page", options=[16, 24, 48, 96], value=24, key=scope + "aura_f_psize")
        with fc8:
            st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
            flip_all = st.toggle("Card Backs", value=False, key=scope + "aura_f_flip")

        # Multi-select icon filters: any number on at once, none on = no filter.
        set_counts = df["set"].value_counts().to_dict()
        rarity_counts = df["rarity"].str.lower().value_counts().to_dict()
        type_counts = df["category"].value_counts().to_dict()
        color_counts = Counter(c for cl in df["color_list"] for c in cl)
        accent_f = "#F43F5E"
        fr1, fr2 = st.columns([1.0, 1.0], gap="medium")
        with fr1:
            selected_sets = icon_filter(
                "Sets",
                [
                    {"id": sn, "title": sn, "count": set_counts.get(sn, 0), **({"icon": sn[:3].upper(), "color": "#654A76"} if sn in {"Chi", "Psi", "Omega"} else {"image": filter_icon_url("aura", f"set-{sn.lower()}")})}
                    for sn in set_options
                ],
                key=scope + "aura_f_sets_icons",
                accent=accent_f,
            )
        with fr2:
            selected_rarities = icon_filter(
                "Rarities",
                [
                    {"id": r, "title": r.title(), "count": rarity_counts.get(r, 0), **({"icon": "M", "color": "#A65C32"} if r == "mythic" else {"image": filter_icon_url("aura", f"rarity-{r}")})}
                    for r in ["common", "uncommon", "rare", "mythic"]
                ],
                key=scope + "aura_f_rarities_icons",
                accent=accent_f,
            )
        selected_colors = icon_filter(
            "Energy Colors",
            [
                {"id": c, "title": CATEGORY_LABEL.get(c, c), "image": filter_icon_url("aura", f"color-{c.lower()}"), "count": color_counts.get(c, 0)}
                for c in color_options
            ],
            key=scope + "aura_f_colors_icons",
            accent=accent_f,
        )
        type_glyph = {"Creature": "🐉", "Mudra": "⚡", "Mantra": "✨", "Seal": "📜", "Artifact": "⚱️", "Land": "⛰️"}
        type_color = {"Creature": "#7C2D12", "Mudra": "#1E3A8A", "Mantra": "#4C1D95", "Seal": "#713F12", "Artifact": "#334155", "Land": "#14532D"}
        selected_types = icon_filter(
            "Card Types",
            [
                {"id": t, "title": CATEGORY_LABEL.get(t, t), "icon": type_glyph[t], "color": type_color[t], "count": type_counts.get(t, 0)}
                for t in ["Creature", "Mudra", "Mantra", "Seal", "Artifact", "Land"]
            ],
            key=scope + "aura_f_types_icons",
            accent=accent_f,
        )

        # ==================== APPLY MULTI-FILTERS ====================
        filtered = df.copy()
        if selected_sets:
            filtered = filtered[filtered["set"].isin(selected_sets)]
        if selected_colors:
            sel_set = set(selected_colors)
            filtered = filtered[filtered["color_list"].map(lambda cl: bool(sel_set.intersection(cl)))]
        if selected_types:
            filtered = filtered[filtered["category"].isin(selected_types)]
        if selected_rarities:
            filtered = filtered[filtered["rarity"].str.lower().isin(selected_rarities)]

        if selected_colors:
            hexes = [COLOR_SOLID_HEX.get(c, "#263047") for c in selected_colors]
            pane_bg = hexes[0] if len(hexes) == 1 else f"linear-gradient(135deg, {', '.join(hexes)})"
        else:
            pane_bg = "#1a1e2b"
        if search.strip():
            q = search.strip()
            mask = (
                filtered["name"].str.contains(q, case=False, regex=False, na=False)
                | filtered["id"].str.contains(q, case=False, regex=False, na=False)
                | filtered["collector_label"].str.contains(q, case=False, regex=False, na=False)
                | filtered["card_type"].str.contains(q, case=False, regex=False, na=False)
                | filtered["rules_text"].str.contains(q, case=False, regex=False, na=False)
                | filtered["flavor_text"].str.contains(q, case=False, regex=False, na=False)
            )
            filtered = filtered[mask]

        if sort_choice == "Set Order (Color Mix)":
            mix_colors = selected_colors if len(selected_colors) > 1 else []
            if mix_colors:
                filtered = interleave_by_color(filtered, mix_colors)
        elif sort_choice == "Energy: Low → High":
            filtered = filtered.sort_values(["energy_value", "name"], ascending=[True, True])
        elif sort_choice == "Energy: High → Low":
            filtered = filtered.sort_values(["energy_value", "name"], ascending=[False, True])
        elif sort_choice == "Name: A → Z":
            filtered = filtered.sort_values("name", ascending=True)
        elif sort_choice == "ATK: High → Low":
            filtered = filtered.sort_values(["atk_num", "name"], ascending=[False, True])

        total_shown = len(filtered)
        deck_total = sum(st.session_state.deck_cards.values())

        export_cols = [
            "id", "set", "collector_number", "name", "color", "rarity", "energy_cost",
            "card_type", "power", "toughness", "rules_text", "flavor_text",
        ]

        st.caption(f"Showing **{total_shown:,}** of **{len(df):,}** cards" + ("" if preview else f" · Current Deck: **{deck_total}** cards"))

        with st.container():
            if total_shown == 0:
                st.info("No cards match your current filters.")
            else:
                # Selected Filter Pane with selected color(s) as background + black-outlined labels!
                pills = []
                for col_name in color_options:
                    cnt = int(filtered["color_list"].map(lambda cl, cn=col_name: cn in cl).sum())
                    if cnt > 0:
                        bg, _ = COLOR_CHIP_STYLE[col_name]
                        pills.append(f'<span class="color-pill-stat" style="background:{bg};">{col_name}: {cnt}</span>')
                filter_label = (
                    f"ACTIVE COLORS ({' + '.join(selected_colors)})"
                    if selected_colors else "ALL COLORS"
                )
                st.html(
                    f'<div class="selected-filter-pane" style="background:{pane_bg};">'
                    f'<span class="selected-filter-title">{html.escape(filter_label)}:</span>'
                    f'{"".join(pills)}</div>'
                )

                total_pages = max(1, math.ceil(total_shown / page_size))
                col_info, col_page = st.container(), st.container()
                with col_page:
                    page_num = st.pills("Choose a page", options=list(range(1, total_pages + 1)), default=1, key=scope + "aura_gallery_page") or 1
                start = (page_num - 1) * page_size
                end = min(start + page_size, total_shown)
                with col_info:
                    st.markdown(
                        f"**Cards {start + 1}–{end}** of **{total_shown:,}** matching cards · "
                        f"Page **{page_num}** / **{total_pages}**"
                    )

                page_df = filtered.iloc[start:end]
                render_interactive_card_grid(
                    page_df,
                    key_prefix=f"gal_p{page_num}",
                    cols_per_row=4,
                    flip_cards=flip_all,
                )

    if preview:
        return

    # ==================== SECTION 3: DECK EDITOR & ANALYTICS ====================
    with section('aura_deck_editor', '03 • DECK EDITOR', 'Deck Builder, Hand Simulator & Analytics', 'Construct 40–200 card decks, test 7-card opening hands, inspect curves, and export deck lists.'):
        tab_deck, tab_analytics = st.tabs([
            "🛠️ Deck Editor",
            "📊 Set Analytics",
        ])

        if "deck_view_mode" not in st.session_state or st.session_state.deck_view_mode == "➕ Tap Cards to Add":
            st.session_state.deck_view_mode = "🃏 My Deck Gallery"

        with tab_deck:
            is_valid, total_cards, problems = validate_deck(st.session_state.deck_cards, id_map)

            top_left, top_right = st.columns([2, 3])
            with top_left:
                st.session_state.deck_name = st.text_input("Deck Name", value=st.session_state.deck_name)
            with top_right:
                if is_valid:
                    st.success(f"✅ Deck meets catalogue construction rules — **{total_cards}** cards (Rules: {MIN_DECK}–{MAX_DECK} cards, max {MAX_COPIES} per non-basic)")
                else:
                    st.warning(f"⚠️ **{total_cards}** / {MIN_DECK} min cards — " + " · ".join(problems[:3]))

            # --- Auto-Generate Balanced Deck Bar ---
            with st.expander("⚡ Auto-Generate a Theorycraft Deck", expanded=(total_cards == 0)):
                g1, g2, g3, g4 = st.columns([2, 1.4, 1.1, 1.3])
                with g1:
                    gen_colors = st.multiselect(
                        "Deck Colors",
                        ["White", "Blue", "Black", "Red", "Green"],
                        default=[c for c in selected_colors if c in COLOR_TO_BASIC_ID] or ["White", "Blue"],
                        key="gen_colors",
                    )
                with g2:
                    gen_archetype = st.selectbox(
                        "Archetype",
                        ["Balanced", "Aggro (Low Curve)", "Midrange", "Control (Interruption / Wish / Seal)"],
                        key="gen_arch",
                    )
                with g3:
                    gen_size = st.selectbox("Deck Size", [40, 60], index=1, key="gen_size")
                with g4:
                    gen_sets = st.multiselect(
                        "Pool Sets",
                        pack_options,
                        default=[s for s in selected_sets if s in pack_options] or pack_options,
                        key="gen_sets",
                    )

                b_gen, b_clear, b_hand = st.columns([1.4, 1, 1.4])
                with b_gen:
                    if st.button("⚡ Auto-Generate Deck", type="primary", width="stretch"):
                        st.session_state.deck_cards = auto_generate_deck(
                            df, gen_colors, gen_sets, int(gen_size), gen_archetype
                        )
                        st.session_state.deck_name = f"{'/'.join(gen_colors or ['White', 'Blue'])} {gen_archetype.split(' ')[0]}"
                        st.session_state.test_hand = []
                        st.session_state.deck_view_mode = "🃏 My Deck Gallery"
                        st.rerun()
                with b_clear:
                    if st.button("🗑️ Clear Deck", width="stretch"):
                        st.session_state.deck_cards = {}
                        st.session_state.test_hand = []
                        st.rerun()
                with b_hand:
                    if st.button(f"🎲 Pick {OPENING_HAND}-Card Hand", width="stretch", disabled=(total_cards < OPENING_HAND)):
                        expanded = [cid for cid, qty in st.session_state.deck_cards.items() for _ in range(qty)]
                        random.shuffle(expanded)
                        st.session_state.test_hand = expanded[:OPENING_HAND]
                        st.session_state.deck_view_mode = "🃏 My Deck Gallery"

            # --- Quick-Add Basic Lands Strip (always available without duplicating the full card gallery) ---
            st.markdown("##### 🌿 Quick-Add Natural Landscapes (+2 per tap · Unlimited) &nbsp;·&nbsp; <span style='font-size:12px;color:#9AA4B2;font-weight:600;'>Tap ➕ on any card in Section 02 (Card Gallery) above to add cards here</span>", unsafe_allow_html=True)
            land_cols = st.columns(5)
            for col_widget, (cname, lid) in zip(land_cols, COLOR_TO_BASIC_ID.items()):
                land_card = id_map[lid]
                l_qty = st.session_state.deck_cards.get(lid, 0)
                with col_widget:
                    st.button(
                        f"➕ {land_card['name']} ({l_qty})",
                        key=f"quickland_{lid}",
                        on_click=adjust_deck_card,
                        args=(lid, 2),
                        width="stretch",
                    )

            # --- Deck Editor Visual Mode Switcher (NO duplicate card album) ---
            v_col, c_col = st.columns([3.2, 1])
            with v_col:
                view_options = ["🃏 My Deck Gallery", "📊 Curve, Table & Export"]
                cur_idx = view_options.index(st.session_state.deck_view_mode) if st.session_state.deck_view_mode in view_options else 0
                chosen_view = st.radio(
                    "Deck Editor View",
                    options=view_options,
                    index=cur_idx,
                    horizontal=True,
                    label_visibility="collapsed",
                )
                st.session_state.deck_view_mode = chosen_view
            with c_col:
                grid_cols = st.select_slider("Cards / Row", options=[2, 3, 4], value=4, key="deck_grid_cols")

            # ==================== MODE 1: MY DECK VISUAL COMIC GALLERY ====================
            if chosen_view == "🃏 My Deck Gallery":
                if not st.session_state.deck_cards:
                    st.info("Your deck is empty! Tap **➕** on cards in **02 • Card Gallery** above, tap a Natural Landscape button, or click **⚡ Auto-Generate Deck**.")
                else:
                    # Build ordered dataframe of chosen cards
                    chosen_ids = [cid for cid in st.session_state.deck_cards if cid in id_map]
                    deck_cards_df = pd.DataFrame([id_map[cid] for cid in chosen_ids])
                    deck_cards_df["qty"] = deck_cards_df["id"].map(st.session_state.deck_cards)

                    # Summary metrics bar + Quick Export right on top of the visual deck gallery!
                    n_creatures = int(deck_cards_df[deck_cards_df["category"] == "Creature"]["qty"].sum())
                    n_spells = int(deck_cards_df[deck_cards_df["category"].isin(["Mudra", "Mantra", "Seal", "Artifact"])]["qty"].sum())
                    n_lands = int(deck_cards_df[deck_cards_df["category"] == "Land"]["qty"].sum())
                    nonland_df = deck_cards_df[deck_cards_df["category"] != "Land"]
                    avg_cost = (
                        (nonland_df["energy_value"] * nonland_df["qty"]).sum() / nonland_df["qty"].sum()
                        if nonland_df["qty"].sum() > 0 else 0.0
                    )
                    dm1, dm2, dm3, dm4, dm5 = st.columns([1, 1, 1, 1, 1.3])
                    dm1.metric("Total Cards", total_cards)
                    dm2.metric("Creatures", n_creatures)
                    dm3.metric("Non-Creature", n_spells)
                    dm4.metric("Landscapes", n_lands)
                    dm5.metric("Avg Energy Cost", f"{avg_cost:.2f}")

                    # Render chosen cards grouped cleanly by role in full Comic Edition gallery!
                    groups = [
                        ("⚔️ Creatures", deck_cards_df[deck_cards_df["category"] == "Creature"]),
                        ("⚡ Manifestations, Seals & Artifacts (Interruption · Wish · Seal · Artifact)", deck_cards_df[deck_cards_df["category"].isin(["Mudra", "Mantra", "Seal", "Artifact"])]),
                        ("🌿 Landscapes", deck_cards_df[deck_cards_df["category"] == "Land"]),
                    ]
                    for grp_title, grp_df in groups:
                        if grp_df.empty:
                            continue
                        grp_total = int(grp_df["qty"].sum())
                        grp_sorted = grp_df.sort_values(["energy_value", "name"])
                        st.markdown(f"#### {grp_title} ({grp_total} cards · {len(grp_sorted)} unique)")
                        render_interactive_card_grid(
                            grp_sorted,
                            key_prefix=f"deck_{grp_title[:4]}",
                            cols_per_row=grid_cols,
                            flip_cards=flip_all,
                        )

                # Opening 7-Card Hand Simulator Preview (also visual comic cards!)
                if st.session_state.test_hand:
                    st.divider()
                    st.markdown(f"#### 🎲 Opening {OPENING_HAND}-Card Hand Preview")
                    hand_html = "".join(
                        render_card_html(id_map[cid], flip_all=False, uid=f"hand_{i}")
                        for i, cid in enumerate(st.session_state.test_hand)
                        if cid in id_map
                    )
                    st.html(f'<div class="aura-grid">{hand_html}</div>')

            # ==================== MODE 3: CURVE, EDITABLE TABLE, IMPORT & EXPORT ====================
            else:
                ex_left, ex_right = st.columns([1.45, 1.25])
                with ex_left:
                    st.markdown(f"#### 📜 Decklist Table — {st.session_state.deck_name} ({total_cards} cards)")
                    if not st.session_state.deck_cards:
                        st.info("Your deck is empty. Auto-generate a deck or tap cards in **➕ Tap Cards to Add**.")
                    else:
                        deck_rows = []
                        for cid, qty in st.session_state.deck_cards.items():
                            if cid in id_map:
                                c = id_map[cid]
                                deck_rows.append({
                                    "Qty": qty,
                                    "ID": cid,
                                    "Name": c["name"],
                                    "Color": CATEGORY_LABEL.get(c["color"], c["color"]),
                                    "Cost": c["energy_cost"],
                                    "Energy": int(c["energy_value"]),
                                    "Type": CATEGORY_LABEL.get(c["category"], c["category"]),
                                    "Rarity": c["rarity"],
                                })
                        deck_df = pd.DataFrame(deck_rows).sort_values(["Type", "Energy", "Name"])
                        edited_df = st.data_editor(
                            deck_df[["Qty", "ID", "Name", "Color", "Cost", "Type", "Rarity"]],
                            column_config={
                                "Qty": st.column_config.NumberColumn("Qty", min_value=0, max_value=60, step=1),
                                "ID": st.column_config.TextColumn("ID", disabled=True),
                                "Name": st.column_config.TextColumn("Name", disabled=True),
                                "Color": st.column_config.TextColumn("Color", disabled=True),
                                "Cost": st.column_config.TextColumn("Cost", disabled=True),
                                "Type": st.column_config.TextColumn("Type", disabled=True),
                                "Rarity": st.column_config.TextColumn("Rarity", disabled=True),
                            },
                            width="stretch",
                            hide_index=True,
                            height=380,
                            key="deck_table_editor",
                        )
                        if st.button("💾 Apply Quantity Changes (set Qty=0 to remove)", width="stretch"):
                            updated: dict[str, int] = {}
                            for _, erow in edited_df.iterrows():
                                q_new = int(erow["Qty"])
                                cid = str(erow["ID"])
                                if q_new > 0:
                                    cap = MAX_DECK if bool(id_map[cid]["basic"]) else MAX_COPIES
                                    updated[cid] = min(q_new, cap)
                            st.session_state.deck_cards = updated
                            st.rerun()

                with ex_right:
                    if st.session_state.deck_cards:
                        nonland_df = deck_df[deck_df["Type"] != CATEGORY_LABEL["Land"]]
                        st.markdown("#### 📈 Non-Landscape Energy Curve")
                        if nonland_df["Qty"].sum() > 0:
                            curve_series = nonland_df.groupby("Energy")["Qty"].sum().sort_index()
                            st.bar_chart(curve_series, height=220)

                        st.markdown("#### 💾 Export Deck")
                        ex1, ex2, ex3 = st.columns(3)
                        safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", st.session_state.deck_name).strip("_") or "aura_deck"
                        luau_src = deck_to_luau(st.session_state.deck_name, st.session_state.deck_cards)
                        json_src = json.dumps({"name": st.session_state.deck_name, "cards": st.session_state.deck_cards}, indent=2)
                        full_csv_rows = []
                        for cid, qty in st.session_state.deck_cards.items():
                            if cid in id_map:
                                rec = id_map[cid][export_cols].to_dict()
                                rec["count"] = qty
                                full_csv_rows.append(rec)
                        csv_src = pd.DataFrame(full_csv_rows).to_csv(index=False)

                        with ex1:
                            st.download_button("🎮 Luau list", data=luau_src.encode("utf-8"), file_name=f"{safe_slug}.luau", mime="text/plain", width="stretch")
                        with ex2:
                            st.download_button("📄 JSON", data=json_src.encode("utf-8"), file_name=f"{safe_slug}.json", mime="application/json", width="stretch")
                        with ex3:
                            st.download_button("📊 CSV", data=csv_src.encode("utf-8"), file_name=f"{safe_slug}.csv", mime="text/csv", width="stretch")

                    st.markdown("#### 📤 Import Saved Deck (JSON)")
                    uploaded = st.file_uploader("Load saved deck .json", type=["json"], label_visibility="collapsed")
                    if uploaded is not None:
                        try:
                            payload = json.load(uploaded)
                            if isinstance(payload, dict) and isinstance(payload.get("cards"), dict):
                                valid_cards = {k: int(v) for k, v in payload["cards"].items() if k in id_map and int(v) > 0}
                                if st.button("Apply Imported Deck", width="stretch"):
                                    st.session_state.deck_name = str(payload.get("name", "Imported Deck"))
                                    st.session_state.deck_cards = valid_cards
                                    st.session_state.deck_view_mode = "🃏 My Deck Gallery"
                                    st.rerun()
                            else:
                                st.error('JSON must contain `{ "name": ..., "cards": { "A001": 4 } }`.')
                        except Exception as exc:
                            st.error(f"Could not parse JSON: {exc}")

        # -------------------- TAB 3: SET ANALYTICS --------------------
        with tab_analytics:
            if total_shown == 0:
                st.info("No cards to analyze for the current filter.")
            else:
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Matching Cards", f"{total_shown:,}")
                m2.metric("Avg Energy Cost", f"{filtered['energy_value'].mean():.2f}")
                m3.metric("Rares", int((filtered["rarity"].str.lower() == "rare").sum()))
                m4.metric("Creatures", int((filtered["category"] == "Creature").sum()))

                c1, c2 = st.columns(2)
                with c1:
                    st.subheader("Energy Cost Curve")
                    st.bar_chart(filtered["energy_value"].value_counts().sort_index())
                with c2:
                    st.subheader("Color Distribution")
                    st.bar_chart(filtered["color"].replace(CATEGORY_LABEL).value_counts())

                c3, c4 = st.columns(2)
                with c3:
                    st.subheader("Card Categories")
                    st.bar_chart(filtered["category"].replace(CATEGORY_LABEL).value_counts())
                with c4:
                    st.subheader("Rarity Breakdown")
                    st.bar_chart(filtered["rarity"].str.capitalize().value_counts())
