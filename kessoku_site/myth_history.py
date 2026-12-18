"""Learn History: the stories behind Myths & Legends cards, one civilization at a time.

Each chapter retells one myth or period and shows the cards that belong to it.
Persian and Mesopotamian captions follow the ``lore`` notes on the cards themselves
(cards.json), which cite their sources; Greek and Roman captions follow the
classical sources named in each chapter. Historical figure IDs are mapped to
matching redesigned cards where available; captions remain when no match exists.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Any

import streamlit as st

from kessoku_site.myth_tcg import CIV_THEME, _render_card_html


@dataclass(frozen=True)
class Figure:
    card_id: str
    name: str      # English name for the surrounding history narrative
    caption: str


@dataclass(frozen=True)
class Chapter:
    era: str
    title: str
    story: str
    source: str
    figures: tuple[Figure, ...]


@dataclass(frozen=True)
class Civilization:
    key: str        # civ name as stored in cards.json
    label: str
    era: str
    intro: str
    chapters: tuple[Chapter, ...]


GREECE = Civilization(
    "Grecia",
    "Greece",
    "Myths sung from c. 700 BC · History to 480 BC",
    "Greek myth reached us through poets. Hesiod's Theogony told how the gods came to power, "
    "and Homer's Iliad and Odyssey told of the war at Troy and the long road home. "
    "These stories were performed at festivals and shaped how every Greek city pictured its gods.",
    (
        Chapter(
            "The Beginning",
            "From Chaos to Olympus",
            "Earth and Sky, Gaia and Uranus, were the parents of the Titans. Their son Cronos overthrew his father, "
            "then swallowed each of his own children so that none could do the same to him. "
            "Only Zeus was hidden away. He grew up, freed his brothers and sisters, and led them against the Titans.",
            "Hesiod, Theogony",
            (
                Figure("GRC-166", "Gaia", "Earth herself, mother of the Titans."),
                Figure("GRC-103", "Uranus", "The Sky, overthrown by his son Cronos."),
                Figure("GRC-111", "Cronos", "Swallowed his children to keep his throne."),
                Figure("GRC-172", "Zeus", "Freed his siblings and ruled from Mount Olympus."),
            ),
        ),
        Chapter(
            "The Age of Heroes",
            "The Labors of Heracles",
            "Driven mad by Hera, Heracles killed his own family. To atone, he served King Eurystheus "
            "and performed twelve labors, each meant to be impossible. "
            "The first was a lion no weapon could wound; the last was to bring back the guard dog of the underworld.",
            "Apollodorus, Library",
            (
                Figure("GRC-006", "Heracles", "Son of Zeus and the strongest of the heroes."),
                Figure("GRC-088", "Nemean Lion", "Strangled bare-handed; Heracles wore its hide as armor."),
                Figure("GRC-139", "Lernaean Hydra", "Two heads grew for every one cut off, until the wounds were burned shut."),
                Figure("GRC-064", "Cerberus", "The three-headed hound of Hades, captured in the final labor."),
            ),
        ),
        Chapter(
            "The Trojan War",
            "Ten Years at Troy",
            "The Trojan prince Paris carried Helen away from Sparta, and the Greek kings sailed to bring her back. "
            "The Iliad covers a few weeks in the tenth year of the siege: "
            "Achilles' anger, the death of his friend Patroclus, and his revenge on Hector.",
            "Homer, Iliad",
            (
                Figure("GRC-178", "Paris", "The Trojan prince whose choice of Aphrodite began the war."),
                Figure("GRC-008", "Achilles", "The greatest warrior among the Greeks at Troy."),
                Figure("GRC-010", "Hector", "Prince and defender of Troy, killed by Achilles."),
            ),
        ),
        Chapter(
            "After Troy",
            "The Long Road Home",
            "Odysseus needed ten more years to sail home to Ithaca. "
            "Monsters, witches and angry gods stood between him and his wife Penelope, "
            "and he lost every one of his ships and men along the way.",
            "Homer, Odyssey",
            (
                Figure("GRC-050", "Odysseus", "The clever king of Ithaca."),
                Figure("GRC-124", "Polyphemus", "The Cyclops tricked by a man who called himself 'Nobody'."),
                Figure("GRC-047", "Circe", "The sorceress who turned his crew into pigs."),
                Figure("GRC-078", "Scylla", "The many-headed monster of the strait, facing the whirlpool Charybdis."),
            ),
        ),
        Chapter(
            "480 BC",
            "Thermopylae",
            "When the Persian king Xerxes invaded Greece, King Leonidas of Sparta held the narrow pass of Thermopylae "
            "for three days. Told to hand over their weapons, the Spartans answered 'Come and take them': molon labe.",
            "Herodotus, Histories VII · Plutarch, Sayings of Spartans",
            (
                Figure("GRC-002", "Leonidas", "His card's ability is named for his reply: ¡Molon Labe!"),
                Figure("C14-113", "Xerxes I", "From the Persia set: the Great King who bridged the Hellespont."),
            ),
        ),
    ),
)


ROME = Civilization(
    "Roma",
    "Rome",
    "753 BC – AD 337",
    "Rome told its own beginning twice: as the city of Aeneas, a refugee from Troy, "
    "and as the city of Romulus, raised by a she-wolf. "
    "Virgil's Aeneid and Livy's history wrote these stories down in the age of Augustus.",
    (
        Chapter(
            "Religion",
            "Gods of the Hearth and the Capitol",
            "Roman religion began at home: Vesta's fire in the hearth, Janus watching every doorway. "
            "It rose to the great temple of Jupiter on the Capitoline Hill, "
            "where generals ended their triumphs.",
            "Ovid, Fasti · Livy",
            (
                Figure("C02-001", "Janus", "Two-faced god of doorways and beginnings; January is his month."),
                Figure("C02-002", "Vesta", "Goddess of the hearth, whose sacred fire the Vestals kept burning."),
                Figure("C02-019", "Jupiter Capitolinus", "'Best and Greatest', worshipped on the Capitoline Hill."),
                Figure("C02-022", "Mars Gradivus", "Mars 'who marches out', father of Romulus and Remus."),
            ),
        ),
        Chapter(
            "Legend",
            "The Aeneid",
            "Aeneas escaped burning Troy carrying his father on his back. "
            "His voyage west took him to Carthage and its queen Dido, down into the underworld, "
            "and finally to a war in Italy, where his descendants would one day found Rome.",
            "Virgil, Aeneid",
            (
                Figure("C02-049", "Aeneas", "The Trojan prince destined to found the Roman people."),
                Figure("C02-057", "Dido", "Queen of Carthage, abandoned when Aeneas sailed for Italy."),
                Figure("C02-056", "Cumaean Sibyl", "The prophetess who led Aeneas through the underworld."),
                Figure("C02-066", "Turnus", "King of the Rutuli and Aeneas's last rival."),
            ),
        ),
        Chapter(
            "753 BC",
            "The Founding of Rome",
            "The twins Romulus and Remus, sons of Mars, were left to die by the Tiber. "
            "A she-wolf nursed them and a shepherd raised them. Romulus founded the city and became its first king; "
            "his successor Numa gave Rome its priests and its calendar.",
            "Livy, History of Rome I",
            (
                Figure("C02-078", "She-wolf of the Tiber", "Nursed the abandoned twins in a cave below the Palatine."),
                Figure("C02-081", "Romulus", "Founder and first king of Rome."),
                Figure("C02-082", "Remus", "His twin, killed in their quarrel over the new city's walls."),
                Figure("C02-089", "Numa Pompilius", "The second king, who gave Rome its religion."),
            ),
        ),
        Chapter(
            "509 – 27 BC",
            "The Republic",
            "After driving out their last king, the Romans ruled themselves through elected magistrates and the Senate. "
            "The Republic told stories of citizens who saved it, and of the long wars, against Carthage "
            "and against its own slaves, that tested it.",
            "Livy · Plutarch",
            (
                Figure("C02-098", "Horatius Cocles", "Held the bridge alone against an Etruscan army."),
                Figure("C02-101", "Cincinnatus", "Left his plough to rule in a crisis, then went back to his farm."),
                Figure("C02-109", "Scipio Africanus", "Defeated Hannibal at Zama in 202 BC."),
                Figure("C02-115", "Spartacus", "The gladiator who led a great slave revolt, 73–71 BC."),
            ),
        ),
        Chapter(
            "27 BC – AD 180",
            "The Empire",
            "Julius Caesar's civil war ended the Republic. His heir Octavian, renamed Augustus, became the first emperor. "
            "Two centuries later Rome reached its greatest size and was ruled by a philosopher.",
            "Suetonius · Cassius Dio",
            (
                Figure("C02-119", "Julius Caesar", "Conqueror of Gaul, killed on the Ides of March, 44 BC."),
                Figure("C02-125", "Augustus", "The first emperor, who said he found Rome brick and left it marble."),
                Figure("C02-141", "Trajan", "Under him the empire reached its greatest extent."),
                Figure("C02-146", "Marcus Aurelius", "Wrote his Meditations while on campaign."),
            ),
        ),
    ),
)


PERSIA = Civilization(
    "Persia",
    "Persia",
    "550 BC – AD 651 · The Shahnameh, c. AD 1010",
    "Iran's past comes to us in two voices. The poet Ferdowsi's Shahnameh, the Book of Kings, tells of mythic shahs, "
    "demons and heroes. Greek historians and Persian inscriptions record the real empires, "
    "Achaemenid, Parthian and Sasanian, that ruled from the Aegean Sea to the Indus River.",
    (
        Chapter(
            "The Mythic Age",
            "The First Kings",
            "The Shahnameh begins with the first kings of the world, who taught people to live together, "
            "to clothe themselves and to write. Under Jamshid the world knew neither sickness nor death.",
            "Ferdowsi, Shahnameh",
            (
                Figure("C14-057", "Kayumars", "The first king of the world, who gathered people in the mountains."),
                Figure("C14-056", "Tahmuras", "Binder of demons, who spared their lives in exchange for writing."),
                Figure("C14-044", "Jamshid", "His crowning was the first Nowruz, the Persian New Year."),
            ),
        ),
        Chapter(
            "The Mythic Age",
            "The Serpent King and the Blacksmith",
            "The evil spirit Ahriman kissed the shoulders of King Zahhak, and two serpents grew there that had to be fed every day. "
            "A blacksmith named Kaveh raised his leather apron as a banner and the people rose up with the prince Fereydun.",
            "Ferdowsi, Shahnameh",
            (
                Figure("C14-045", "Zahhak", "The tyrant with two serpents growing from his shoulders."),
                Figure("C14-046", "Kaveh", "His apron became the royal banner, the Derafsh Kaviani."),
                Figure("C14-047", "Fereydun", "Defeated Zahhak and chained him inside Mount Damavand."),
            ),
        ),
        Chapter(
            "The Heroic Age",
            "Rostam and the Simurgh",
            "Zal was abandoned as a baby and raised by the Simurgh, a giant bird who left him feathers to call her in need. "
            "His son Rostam became Iran's greatest champion, and the saddest story in the book is his duel with a young warrior he did not know.",
            "Ferdowsi, Shahnameh",
            (
                Figure("C14-001", "Zal", "Abandoned on Mount Alborz and raised by the Simurgh."),
                Figure("C14-002", "Simurgh", "Healed Rostam and his horse Rakhsh with her feathers."),
                Figure("C14-004", "Rostam", "Passed the seven trials, the haft khan, with Rakhsh at his side."),
                Figure("C14-010", "Sohrab", "Killed in single combat by his father Rostam, who did not recognize him."),
            ),
        ),
        Chapter(
            "550 – 330 BC",
            "The Great Kings",
            "Cyrus the Great founded the Achaemenid Empire, the largest the world had yet seen. "
            "Darius organized it with roads and relay riders; Xerxes led it against Greece.",
            "Herodotus, Histories · Behistun inscription",
            (
                Figure("C14-109", "Cyrus II", "Took Babylon by diverting the Euphrates and marching up the riverbed."),
                Figure("C14-111", "Darius I", "Built the Royal Road and carved the Behistun inscription."),
                Figure("C14-113", "Xerxes I", "Bridged the Hellespont with boats to invade Greece."),
                Figure("C14-152", "Achaemenid Immortal", "Always ten thousand: each fallen soldier was replaced at once."),
            ),
        ),
        Chapter(
            "247 BC – AD 651",
            "Parthians and Sasanians",
            "After Alexander, Iranian dynasties rose again. Parthian horse archers stopped Rome in the east, "
            "and the Sasanian kings ruled a court famous for its law, its silk and its games.",
            "Plutarch, Crassus · Naqsh-e Rostam reliefs",
            (
                Figure("C14-132", "Surena", "At Carrhae (53 BC) his archers feigned retreat and shot back."),
                Figure("C14-137", "Ardashir I", "Shown receiving the ring of kingship from Ahura Mazda."),
                Figure("C14-145", "Khosrow I", "'The Just': reformed taxes; his vizier solved the riddle of chess."),
            ),
        ),
    ),
)


MESOPOTAMIA = Civilization(
    "Mesopotamia",
    "Mesopotamia",
    "c. 3000 – 539 BC",
    "Between the Tigris and Euphrates rivers, Sumerians, Akkadians, Babylonians and Assyrians "
    "wrote the world's oldest stories on tablets of clay. "
    "Many survive because scribes kept copying them for more than two thousand years.",
    (
        Chapter(
            "Creation",
            "Enuma Elish",
            "Before the world, there was Tiamat, the salt sea. When the young gods threatened her, "
            "she bred an army of monsters and gave command to Kingu. "
            "Marduk defeated her and built heaven and earth from her body.",
            "Enuma Elish I–IV",
            (
                Figure("C19-149", "Tiamat", "The primordial sea, mother of eleven monsters."),
                Figure("C19-162", "Kingu", "Commander of her army and keeper of the Tablet of Destinies."),
                Figure("C19-159", "Marduk", "Caught Tiamat in a net held by the four winds and split her in two."),
            ),
        ),
        Chapter(
            "The Epic",
            "Gilgamesh and Enkidu",
            "Gilgamesh, king of Uruk, was so overbearing that the gods made him an equal: Enkidu, a wild man of the steppe. "
            "Once friends, the two killed Humbaba, guardian of the Cedar Forest.",
            "Epic of Gilgamesh I–V",
            (
                Figure("C19-059", "Gilgamesh", "The king who killed the Bull of Heaven and then searched for eternal life."),
                Figure("C19-060", "Enkidu", "The wild man who freed animals from hunters' traps."),
                Figure("C19-117", "Shamhat", "Brought Enkidu from the steppe to the city of Uruk."),
                Figure("C19-004", "Humbaba", "Guardian of the Cedar Forest, armed with seven auras of terror."),
            ),
        ),
        Chapter(
            "The Epic",
            "The Flood",
            "Grieving for Enkidu, Gilgamesh went looking for the one man who had escaped death: Utnapishtim, "
            "who survived the flood the gods sent to destroy humankind.",
            "Epic of Gilgamesh IX–XI · Atrahasis",
            (
                Figure("C19-044", "Enlil", "Lord of the wind, who ordered the flood."),
                Figure("C19-031", "Enki", "God of fresh water, who warned of the flood through a reed wall."),
                Figure("C19-036", "Utnapishtim", "Survived the flood and sent out a dove, a swallow and a raven."),
                Figure("C19-037", "Urshanabi", "The ferryman who crossed the Waters of Death."),
            ),
        ),
        Chapter(
            "Myth",
            "Inanna's Descent",
            "Inanna, queen of heaven, went down into the underworld ruled by her sister Ereshkigal. "
            "At each of its seven gates she had to give up one of her garments, until she arrived with nothing.",
            "The Descent of Inanna",
            (
                Figure("C19-158", "Inanna", "Rescued from the underworld thanks to her servant Ninshubur."),
                Figure("C19-006", "Neti", "The gatekeeper who took a garment at every gate."),
                Figure("C19-049", "Ereshkigal", "Queen of the land of no return."),
                Figure("C19-053", "Dumuzi", "The shepherd god, Inanna's husband, taken below in her place."),
            ),
        ),
        Chapter(
            "c. 2300 – 562 BC",
            "Kings of Akkad, Babylon and Assyria",
            "Sargon of Akkad built the first empire, Hammurabi carved his laws in stone, "
            "and Assyrian and Babylonian kings filled their cities with libraries, gates and walls.",
            "Royal inscriptions · Code of Hammurabi",
            (
                Figure("C19-089", "Sargon of Akkad", "Conquered from the Lower Sea to the Upper Sea."),
                Figure("C19-083", "Hammurabi", "Received his laws from the sun god Shamash: 'an eye for an eye'."),
                Figure("C19-109", "Ashurbanipal", "Gathered the great library of Nineveh."),
                Figure("C19-176", "Nebuchadnezzar II", "Built Babylon's double walls and the Ishtar Gate."),
            ),
        ),
    ),
)


CIVILIZATIONS: tuple[Civilization, ...] = (GREECE, ROME, PERSIA, MESOPOTAMIA)


HISTORY_CSS = """
<style>
.mh-civ{display:grid; grid-template-columns:auto 1fr; gap:1.4rem; align-items:center;
  padding:1.4rem 1.6rem; margin:.4rem 0 1.4rem; border-radius:20px;
  border:1px solid color-mix(in srgb, var(--mh-accent) 45%, transparent);
  background:linear-gradient(120deg, color-mix(in srgb, var(--mh-accent) 18%, #0E1218), #0B0E13 70%);}
.mh-civ img{width:96px; filter:drop-shadow(0 10px 18px rgba(0,0,0,.5));}
.mh-civ-era{font-size:.72rem; font-weight:900; letter-spacing:.16em; color:var(--mh-accent-text);}
.mh-civ h3{margin:.3rem 0 .5rem; font-size:clamp(1.6rem,2.6vw,2.3rem); font-weight:950; color:#F5F3EE; letter-spacing:-.03em;}
.mh-civ p{margin:0; color:#C8D0DC; line-height:1.6; max-width:80ch; font-size:1rem;}
.mh-chapter{position:relative; padding:0 0 2.2rem 2.2rem; border-left:2px solid rgba(255,255,255,.1); margin-left:.6rem;}
.mh-chapter:last-child{border-left-color:transparent;}
.mh-dot{position:absolute; left:-.55rem; top:.1rem; width:1rem; height:1rem; border-radius:50%;
  background:var(--mh-accent); box-shadow:0 0 0 4px rgba(11,14,19,1), 0 0 18px var(--mh-accent);}
.mh-era{font-size:.72rem; font-weight:900; letter-spacing:.16em; color:var(--mh-accent-text);}
.mh-title{margin:.3rem 0 .45rem; font-size:clamp(1.3rem,1.9vw,1.75rem); font-weight:950; color:#F5F3EE;}
.mh-story{margin:0; color:#C8D0DC; line-height:1.6; max-width:78ch;}
.mh-source{margin:.5rem 0 1.1rem; color:#8D97A5; font-size:.8rem; font-style:italic;}
.mh-cards{display:grid; grid-template-columns:repeat(auto-fill,minmax(180px,220px)); gap:1.2rem;}
.mh-fig .cr-card{width:100% !important;}
.mh-fig-name{margin:.6rem 0 .15rem; font-weight:900; color:#F5F3EE; font-size:.95rem;}
.mh-fig-cap{margin:0; color:#AEB7C3; font-size:.85rem; line-height:1.45;}
@media(max-width:767px){
  .mh-civ{grid-template-columns:1fr; padding:1.1rem;}
  .mh-civ img{width:72px;}
  .mh-chapter{padding-left:1.3rem;}
  .mh-cards{grid-template-columns:repeat(2,1fr); gap:.8rem;}
}
</style>
"""


def _readable(accent: str) -> str:
    """Lighten dark civ accents so small text on the dark page stays legible."""
    return f"color-mix(in srgb, {accent} 55%, #F5F3EE)"


def _chapter_html(chapter: Chapter, by_id: dict[str, dict[str, Any]], links: dict[str, str]) -> str:
    figures = []
    for fig in chapter.figures:
        card = by_id.get(links.get(fig.card_id, ""))
        figures.append(
            '<div class="mh-fig">'
            f'{_render_card_html(card, large=False) if card else ""}'
            f'<div class="mh-fig-name">{html.escape(fig.name)}</div>'
            f'<p class="mh-fig-cap">{html.escape(fig.caption)}</p>'
            '</div>'
        )
    return (
        '<div class="mh-chapter"><span class="mh-dot"></span>'
        f'<div class="mh-era">{html.escape(chapter.era.upper())}</div>'
        f'<h4 class="mh-title">{html.escape(chapter.title)}</h4>'
        f'<p class="mh-story">{html.escape(chapter.story)}</p>'
        f'<p class="mh-source">Source: {html.escape(chapter.source)}</p>'
        f'<div class="mh-cards">{"".join(figures)}</div>'
        '</div>'
    )


@st.fragment
def render_learn_history(cards: list[dict[str, Any]], pack_uri_for) -> None:
    """Civilization picker plus a chapter timeline. Runs as a fragment so switching
    civilizations reruns only this section, not the whole page."""
    by_id = {str(c.get("id")): c for c in cards}
    links_path = Path(__file__).parent / "myth_tcg_data" / "history_card_links.json"
    links = json.loads(links_path.read_text(encoding="utf-8"))
    civs = [civ for civ in CIVILIZATIONS if any(c.get("civ") == civ.key for c in cards)]
    if not civs:
        return
    labels = [civ.label for civ in civs]
    choice = st.segmented_control(
        "Choose a civilization", labels, default=labels[0], key="myth_history_civ", width="stretch"
    ) or labels[0]
    civ = civs[labels.index(choice)]
    accent = CIV_THEME.get(civ.key, {}).get("accent", "#F59E0B")
    pack = pack_uri_for(civ.key)
    pack_html = f'<img src="{pack}" alt="{html.escape(civ.label)} booster pack">' if pack else "<span></span>"
    chapters = "".join(_chapter_html(ch, by_id, links) for ch in civ.chapters)
    st.html(
        HISTORY_CSS
        + f'<div style="--mh-accent:{accent};--mh-accent-text:{_readable(accent)};">'
        + '<div class="mh-civ">'
        + pack_html
        + f'<div><div class="mh-civ-era">{html.escape(civ.era.upper())}</div>'
        + f'<h3>{html.escape(civ.label)}</h3><p>{html.escape(civ.intro)}</p></div>'
        + '</div>'
        + chapters
        + '</div>'
    )
