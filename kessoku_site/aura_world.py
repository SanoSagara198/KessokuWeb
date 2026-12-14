"""The World of Aura: the creation story and the regions of Aura! TCG, shown with cards.

Sources (sibling game project, C:/ROBLOX/Places/AuraMTG):
- The creation story is the first-time intro narration, ``docs/onboarding/narration_script.md``,
  quoted as written.
- Regions, the Lattice and the Confluence come from ``docs/LORE_BIBLE.md``.
Each region shows a banner and a few cards whose names and types fit it. Banners in
``aura_tcg_data/static/world/`` are landscape crops of the game's full-size art
(``AuraMTG/assets/lands/*_v1.jpg``; Ember Orrery and Starweave Binding from ``assets/rares``).
Confluence cards are only ones whose name prefix matches their color pair.
"""
from __future__ import annotations

import html
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from kessoku_site.aura_tcg import card_art, local_art_data, render_card_html


@dataclass(frozen=True)
class Beat:
    title: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Figure:
    card_id: str
    caption: str


@dataclass(frozen=True)
class Region:
    name: str
    kicker: str          # color or group label
    accent: str
    banner: str          # high-res banner under aura_tcg_data/static/world/
    place: str
    images: tuple[str, ...]
    voice: str
    figures: tuple[Figure, ...]
    pairs: tuple[tuple[str, str, str], ...] = ()   # Confluence only: (name, region a, region b)


CREATION: tuple[Beat, ...] = (
    Beat("The Spark", ("Silence. Nothing else.", "And then, a sudden spark ignited the whole universe.")),
    Beat("Light and Time", ("Two energies, light and time, started travelling, each to a different distance.",)),
    Beat("Darkness and Justice", (
        "From light, another entity emerged: light split, and so was born darkness.",
        "The same happened to time: it gained a companion, Justice.",
    )),
    Beat("Life", (
        "As light and time kept growing apart, a new energy, a combination of them all, was created: life.",
        "These five energies fuel the whole universe, in countless forms and shapes.",
    )),
    Beat("The Apprentice", (
        "In these times, only a few can harness their power.",
        "Marvelous manifestations, sudden invocations, powerful bindings.",
        "Are you capable of harnessing such power?",
    )),
)

PREMISE = (
    "Aura is the living current that runs through every body, field and machine. "
    "Duelists channel it through Manifestations: Mudra, the quick hand-signs, and Mantra, the slow chants. "
    "Seals are bindings that stay in the world once placed, and whatever loses its Aura falls into the Pit. "
    "It is a world of stone pagoda towns and lantern stairs, ruined temples, misty marsh towers, "
    "torii gates, lava ridges and standing stones: calm and ceremonial, with strong weather."
)

REGIONS: tuple[Region, ...] = (
    Region(
        "Sunfield", "WHITE · MEADOW LANDSCAPES", "#FFF2B0", "world/sunfield.jpg",
        "Temple towns, harbors and sunlit ruins, kept by knights and templars sworn to oaths.",
        ("Bellwings", "Temple bells", "Banners", "Cranes", "Lanterns", "Lilies"),
        "Vows and duty. Light that arrives late, but arrives.",
        (
            Figure("A022", "The temple towns are kept by templars who answer to their oaths before anything else."),
            Figure("D022", "Bellwings, the temple birds, are the most familiar sight over Sunfield's roofs."),
            Figure("A011", "Cranes keep to the harbors and the sunlit ruins."),
            Figure("A051", "A banner carries the vow of whoever raised it."),
        ),
    ),
    Region(
        "Tidepool", "BLUE · ARCHIPELAGO LANDSCAPES", "#58CAFF", "world/tidepool.jpg",
        "Mist lakes, glasshouses and snow coves, home to scholars who pull cards from still water.",
        ("Creatures of water", "Herons", "Lotus", "Floating cards", "Mirrors"),
        "Patience, memory and order. Sentences that end quietly.",
        (
            Figure("A077", "Great shapes move under the mist lakes, seen only when the water allows it."),
            Figure("A059", "Herons wade the still shallows where the scholars read."),
            Figure("A109", "Tidepool's glasshouses keep whatever the water has shown."),
            Figure("D077", "Nothing escapes a scholar who has had time to watch it."),
        ),
    ),
    Region(
        "Gloomfen", "BLACK · MARSH LANDSCAPES", "#C88AFF", "world/gloomfen.jpg",
        "Marsh towers lit by green fire, mills and graveyards; the country of hexers, liches and ferrymen.",
        ("Violet smoke", "Ravens", "Caimans", "Circles of names", "The Pit"),
        "Price and loss. Everything is counted, and everything is repaid.",
        (
            Figure("A132", "Hexers keep the marsh towers and their green fire."),
            Figure("A125", "In Gloomfen a life is a debt, and liches are the ones who kept collecting."),
            Figure("D112", "Ravens circle the mills and the graveyards."),
            Figure("B111", "Caimans own the dark water between the towers."),
        ),
    ),
    Region(
        "Cinderpeak", "RED · HIGHLAND LANDSCAPES", "#FF684D", "world/cinderpeak.jpg",
        "Volcano ridges, forges and storm ledges, where fire-callers and hunting packs live.",
        ("Hounds", "Firebirds", "Lava flows", "Lightning on anvils"),
        "Short, hot and impatient. Hours that grow angrier at odd Rounds.",
        (
            Figure("A166", "Fire-callers work the ledges where the storms break."),
            Figure("A173", "Hunting packs of hounds run the volcano slopes."),
            Figure("B187", "Firebirds rise out of the lava flows."),
            Figure("A213", "On Cinderpeak a storm gives no warning before it breaks."),
        ),
    ),
    Region(
        "Wildgrove", "GREEN · WOODLAND LANDSCAPES", "#7CF48A", "world/wildgrove.jpg",
        "Ancient forest, moss shrines and sapling spirits, watched over by wardens and trackers.",
        ("Stags", "Bears", "Living briars", "Green lanterns"),
        "Growth and roots. Patience, with teeth.",
        (
            Figure("B235", "Spirits tend the moss shrines deep in the old forest."),
            Figure("A221", "Every great tree of Wildgrove began as a sapling that waited."),
            Figure("A235", "Bears and stags are the forest's oldest wardens."),
            Figure("A242", "Living briars close the paths that trackers have not learned."),
        ),
    ),
    Region(
        "The Lattice", "ARTIFACTS", "#C6D6E5", "world/lattice.jpg",
        "A guild of brass-wrights whose orreries, cisterns, lanterns and clockwork guardians sit in the ruins of every region.",
        ("Harmonic", "Runic", "Kinetic", "Cogwork", "Opal", "Gilded"),
        "Neither good nor evil. Only faithful.",
        (
            Figure("A276", "Clockwork guardians still walk the ruins they were built to protect."),
            Figure("D305", "Lattice orreries keep turning long after their makers are gone."),
            Figure("A309", "Their cisterns stand in towns that no longer remember who built them."),
            Figure("B282", "A sentinel does what it was told, for as long as it was told."),
        ),
    ),
    Region(
        "The Confluence", "MULTICOLOR", "#F6D46B", "world/confluence.jpg",
        "The places where two regions meet. Each meeting has its own name, and its cards carry it.",
        (),
        "Two currents in one place.",
        (
            Figure("D246", "Starweave: where Sunfield meets Tidepool."),
            Figure("D247", "Tidebound: where Tidepool meets Gloomfen."),
            Figure("D248", "Duskbloom: where Gloomfen meets Cinderpeak."),
            Figure("D244", "Dawnbreak: where Cinderpeak meets Sunfield."),
        ),
        pairs=(
            ("Twilight", "Sunfield", "Gloomfen"),
            ("Stormglass", "Tidepool", "Cinderpeak"),
            ("Mossgrave", "Gloomfen", "Wildgrove"),
            ("Dawnbreak", "Cinderpeak", "Sunfield"),
            ("Tidegrove", "Wildgrove", "Tidepool"),
            ("Starweave", "Sunfield", "Tidepool"),
            ("Tidebound", "Tidepool", "Gloomfen"),
            ("Duskbloom", "Gloomfen", "Cinderpeak"),
            ("Stormforge", "Cinderpeak", "Wildgrove"),
            ("Dawngrove", "Wildgrove", "Sunfield"),
        ),
    ),
)

_REGION_ACCENT = {r.name: r.accent for r in REGIONS}


WORLD_CSS = """
<style>
.aw-premise{margin:0 0 1.6rem; max-width:88ch; color:#C8D0DC; line-height:1.65; font-size:1.02rem;}
.aw-creation{display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.9rem; margin:0 0 2.2rem; counter-reset:beat;}
.aw-beat{position:relative; padding:1.1rem 1.1rem 1.2rem; border-radius:16px;
  border:1px solid rgba(255,255,255,.09);
  background:linear-gradient(160deg, rgba(244,63,94,.10), rgba(11,14,19,.9) 60%);}
.aw-beat:nth-child(2){background:linear-gradient(160deg, rgba(255,242,176,.12), rgba(11,14,19,.9) 60%);}
.aw-beat:nth-child(3){background:linear-gradient(160deg, rgba(200,138,255,.13), rgba(11,14,19,.9) 60%);}
.aw-beat:nth-child(4){background:linear-gradient(160deg, rgba(124,244,138,.12), rgba(11,14,19,.9) 60%);}
.aw-beat:nth-child(5){background:linear-gradient(160deg, rgba(88,202,255,.12), rgba(11,14,19,.9) 60%);}
.aw-beat-num{font-size:.72rem; font-weight:900; letter-spacing:.16em; color:#F7A1B1;}
.aw-beat h4{margin:.35rem 0 .55rem; font-size:1.15rem; font-weight:950; color:#F5F3EE;}
.aw-beat p{margin:0 0 .4rem; color:#C8D0DC; font-size:.92rem; line-height:1.5;}
.aw-beat p:last-child{margin-bottom:0;}
.aw-region{display:grid; grid-template-columns:minmax(0,1.05fr) minmax(0,1fr); gap:0; overflow:hidden;
  margin:.4rem 0 1.4rem; border-radius:20px;
  border:1px solid color-mix(in srgb, var(--aw-accent) 40%, transparent);
  background:linear-gradient(120deg, color-mix(in srgb, var(--aw-accent) 12%, #0E1218), #0B0E13 75%);}
.aw-banner{position:relative; min-height:280px; background-size:cover; background-position:center;}
.aw-banner::after{content:""; position:absolute; inset:0;
  background:linear-gradient(90deg, transparent 55%, rgba(11,14,19,.85));}
.aw-body{padding:1.5rem 1.7rem;}
.aw-kicker{font-size:.72rem; font-weight:900; letter-spacing:.16em; color:var(--aw-accent);}
.aw-body h3{margin:.3rem 0 .55rem; font-size:clamp(1.6rem,2.6vw,2.3rem); font-weight:950; color:#F5F3EE; letter-spacing:-.03em;}
.aw-place{margin:0 0 .9rem; color:#C8D0DC; line-height:1.6; font-size:1rem;}
.aw-chips{display:flex; flex-wrap:wrap; gap:.4rem; margin:0 0 1rem;}
.aw-chip{padding:.28rem .65rem; border-radius:999px; font-size:.8rem; font-weight:800; color:#E7ECF2;
  border:1px solid color-mix(in srgb, var(--aw-accent) 35%, transparent);
  background:color-mix(in srgb, var(--aw-accent) 10%, transparent);}
.aw-chip i{display:inline-block; width:.6rem; height:.6rem; border-radius:50%; margin-right:.2rem; vertical-align:-.02rem;}
.aw-voice{margin:0; padding-left:.9rem; border-left:3px solid var(--aw-accent); color:#F5F3EE; font-style:italic; font-size:1.02rem;}
.aw-cards{display:grid; grid-template-columns:repeat(auto-fill,minmax(180px,220px)); gap:1.2rem;}
.aw-fig-name{margin:.6rem 0 .15rem; font-weight:900; color:#F5F3EE; font-size:.95rem;}
.aw-fig-cap{margin:0; color:#AEB7C3; font-size:.85rem; line-height:1.45;}
@media(max-width:1100px){.aw-creation{grid-template-columns:repeat(2,minmax(0,1fr));} .aw-beat:last-child{grid-column:1/-1;}}
@media(max-width:767px){
  .aw-creation{grid-template-columns:1fr;}
  .aw-region{grid-template-columns:1fr;}
  .aw-banner{min-height:170px;}
  .aw-banner::after{background:linear-gradient(180deg, transparent 55%, rgba(11,14,19,.85));}
  .aw-body{padding:1.1rem;}
  .aw-cards{grid-template-columns:repeat(2,1fr); gap:.8rem;}
}
</style>
"""


def render_world_intro() -> None:
    """The premise and the five-beat creation story."""
    beats = "".join(
        '<div class="aw-beat">'
        f'<div class="aw-beat-num">{i:02d}</div>'
        f'<h4>{html.escape(beat.title)}</h4>'
        + "".join(f"<p>{html.escape(line)}</p>" for line in beat.lines)
        + "</div>"
        for i, beat in enumerate(CREATION, start=1)
    )
    st.html(WORLD_CSS + f'<p class="aw-premise">{html.escape(PREMISE)}</p><div class="aw-creation">{beats}</div>')




def _chips(region: Region) -> str:
    if region.pairs:
        return "".join(
            f'<span class="aw-chip"><i style="background:{_REGION_ACCENT[a]}"></i>'
            f'<i style="background:{_REGION_ACCENT[b]}"></i> {html.escape(name)}</span>'
            for name, a, b in region.pairs
        )
    return "".join(f'<span class="aw-chip">{html.escape(img)}</span>' for img in region.images)


@st.fragment
def render_world_regions(df: pd.DataFrame) -> None:
    """Region picker plus the chosen region's panel and cards. Runs as a fragment so
    switching regions reruns only this section."""
    by_id = {str(row["id"]): row for _, row in df.iterrows()}
    labels = [r.name for r in REGIONS]
    choice = st.segmented_control(
        "Choose a region", labels, default=labels[0], key="aura_world_region", width="stretch"
    ) or labels[0]
    region = REGIONS[labels.index(choice)]

    figures = []
    for fig in region.figures:
        row = by_id.get(fig.card_id)
        if row is None or not card_art(row):
            continue
        card = render_card_html(row, False, f"world_{fig.card_id}", compact=True, show_inspect=False)
        figures.append(
            '<div class="aw-fig">'
            f"{card}"
            f'<div class="aw-fig-name">{html.escape(str(row["name"]))}</div>'
            f'<p class="aw-fig-cap">{html.escape(fig.caption)}</p>'
            "</div>"
        )

    banner = local_art_data(region.banner)
    banner_html = (
        f'<div class="aw-banner" role="img" aria-label="{html.escape(region.name)}" '
        f"style=\"background-image:url('{banner}');\"></div>"
        if banner else '<div class="aw-banner"></div>'
    )
    st.html(
        WORLD_CSS
        + f'<div style="--aw-accent:{region.accent};">'
        + '<div class="aw-region">'
        + banner_html
        + '<div class="aw-body">'
        + f'<div class="aw-kicker">{html.escape(region.kicker)}</div>'
        + f"<h3>{html.escape(region.name)}</h3>"
        + f'<p class="aw-place">{html.escape(region.place)}</p>'
        + f'<div class="aw-chips">{_chips(region)}</div>'
        + f'<p class="aw-voice">{html.escape(region.voice)}</p>'
        + "</div></div>"
        + f'<div class="aw-cards">{"".join(figures)}</div>'
        + "</div>"
    )
