"""Learn to Play tutorials for Revenants, Aura! TCG and Myths & Legends.

Every rule below is taken from the games themselves (Rules.luau / Match.luau for
Myths & Legends, DeckRules.luau / Match.luau and GLOSSARY.md for Aura! TCG, the
training and match docs for Revenants). Change a lesson here when the game's rule
changes.

To add a tutorial video, set ``video`` on a lesson to a YouTube or MP4 URL. The
video then replaces the example card beside that lesson.
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Callable

import streamlit as st


@dataclass(frozen=True)
class Lesson:
    title: str
    summary: str
    points: tuple[str, ...]
    video: str = ""
    example: str = ""  # card id shown beside the lesson (Aura! TCG or Myths & Legends)
    caption: str = ""  # one line under the example card


REVENANTS_LESSONS: tuple[Lesson, ...] = (
    Lesson(
        "How to Win",
        "Two teams of five fight in a four-minute match.",
        (
            "The first team to reach 100 points wins.",
            "If the clock runs out first, the team with the higher score wins.",
            "Tied when time runs out? In overtime, get ahead and stay ahead for 10 seconds straight to win. If they tie it or pass you, the count starts over.",
        ),
    ),
    Lesson(
        "Move and Aim",
        "Movement and aim are separate, so you can run one way and aim another.",
        (
            "Every weapon projects an aim cone in the direction you aim.",
            "Put an enemy inside the cone and your operator fires on their own.",
            "Cone width and range change from weapon to weapon. Compare them in the Armory below.",
        ),
    ),
    Lesson(
        "Use the Cover",
        "Arenas such as Cargo Ship are full of physical cover.",
        (
            "Cover blocks shots, so break line of sight to win a duel you are losing.",
            "Cover never moves on its own. It only moves when something shoves it.",
            "Shoving cover changes the sight lines for both teams.",
        ),
    ),
    Lesson(
        "Build Three Loadouts",
        "Before the match you prepare three loadouts and can switch between them each time you respawn.",
        (
            "A loadout holds an operator, a main weapon, a secondary weapon and two specials.",
            "Operators differ in health, health recovery and evasion.",
            "Switch loadout on respawn to answer what the enemy team is doing.",
        ),
    ),
    Lesson(
        "Practice in Training",
        "Training runs the full 5v5 rules against bots, so you can practice any time.",
        (
            "Choose Training in the mode selector, then press the main button.",
            "You and four bots face a team of five bots.",
            "Same four-minute clock, 100-point target and overtime as a PvP match.",
        ),
    ),
    Lesson(
        "Earn and Upgrade",
        "Qualifying matches pay keys and silver, based on your kills and assists.",
        (
            "Every 100 keys opens a chest with silver, operator and weapon parts, and jigsaw pieces.",
            "At the Workbench, unlock operators with their parts and weapons with silver.",
            "The store offers three new deals every six hours.",
        ),
    ),
)


AURA_LESSONS: tuple[Lesson, ...] = (
    Lesson(
        "How to Win",
        "Each duelist starts with 20 Aura, the life force of the duel.",
        (
            "Bring your opponent's Aura to 0 to win.",
            "A duelist who has to pick a card from an empty deck also loses.",
            "Some cards gain Aura back, so every point matters.",
        ),
    ),
    Lesson(
        "Build a Deck",
        "A deck holds 40 to 200 cards, drawn from five Energy colors.",
        (
            "Up to 4 copies of any card. Natural Landscapes are unlimited.",
            "Each color has its Natural Landscape: Meadow (White), Archipelago (Blue), Marsh (Black), "
            "Highland (Red) and Woodland (Green).",
            "Use the Deck Builder below to try a list before you play it.",
        ),
        example="L-W",
        caption="Meadow, the Natural Landscape of White.",
    ),
    Lesson(
        "Your Opening Hand",
        "The duel starts with a hand of 7 cards.",
        (
            "Not happy with it? Mulligan for a fresh hand, one card smaller each time.",
            "A hand with 2 to 5 Landscapes is usually worth keeping.",
            "The duelist who goes first skips their first Pick.",
        ),
    ),
    Lesson(
        "A Round, Phase by Phase",
        "Duelists take turns called Rounds. The first duelist plays the odd Rounds, the second the even Rounds.",
        (
            "Straighten: straighten your Turned cards.",
            "Maintenance: effects that start the Round happen now.",
            "Pick: pick the top card of your deck.",
            "Main: establish a Landscape and play your cards.",
            "Fight: confront your opponent with your creatures.",
            "End of Round: effects that end the Round happen, then play passes.",
        ),
    ),
    Lesson(
        "Energy and Card Types",
        "Landscapes pay for everything. You can establish one Landscape per Round.",
        (
            "Turn a Landscape to add its Energy to your Energy pool.",
            "You invoke Creatures to fight for you, inscribe Seals that stay in play, "
            "and conjure Artifacts, the colorless tools.",
            "Interruptions and Wishes are Manifestations. You can manifest Interruptions in response; "
            "Make a Wish during your Main Phase while the Stack is empty.",
        ),
        example="A031",
        caption="Just Twist, an Interruption you can manifest during a fight.",
    ),
    Lesson(
        "Confront and Respond",
        "In the Fight phase you confront with your creatures, and your opponent chooses who responds.",
        (
            "Confronting usually Turns your creature.",
            "Fighting damage that no creature responds to hits your opponent's Aura.",
            "Abilities are written in plain English: an Airborne creature can only be responded to "
            "by Airborne creatures or creatures that can respond to them.",
        ),
        example="A002",
        caption="Pure Crane, an Airborne creature.",
    ),
)


MYTH_LESSONS: tuple[Lesson, ...] = (
    Lesson(
        "How to Win",
        "Duels are fast: the first duelist to reach 3 points wins.",
        (
            "Defeat an opposing creature to score 1 point, or 2 points if it is a MAX card.",
            "You also win if your opponent has no creatures left in play.",
            "Protect your MAX cards: losing one gives your opponent 2 points.",
        ),
    ),
    Lesson(
        "Read a Card",
        "Cards are printed in Spanish. This is what each part means.",
        (
            "PS: health points. When its damage reaches its PS, the creature is defeated.",
            "HABILIDAD: the creature's special ability.",
            "Each attack shows its Energy cost, its damage and its attack type.",
            "DÉBIL, RESISTE and INMUNE: the attack types this card is weak to, resists, or ignores.",
            "RETIRADA: the Energy you pay to send this creature back to your Bench.",
        ),
        example="GRC-050",
        caption="Odiseo MAX: a MAX card worth 2 points.",
    ),
    Lesson(
        "Build a Deck",
        "A deck is exactly 20 cards.",
        (
            "Up to 2 copies of any card, and no more than 1 Unique Relic.",
            "Creatures do the fighting. Soporte, Objeto, Equipable and Campo cards back them up.",
            "Equipable cards attach to one creature. A Campo changes the field for both duelists.",
        ),
    ),
    Lesson(
        "Set Up the Duel",
        "Each duelist draws 5 cards. The game reshuffles until your hand holds a Basic creature.",
        (
            "Choose one Basic creature as your Active.",
            "Put up to 3 more Basic creatures on your Bench.",
            "A coin flip decides who goes first.",
        ),
    ),
    Lesson(
        "Your Turn",
        "Each turn you draw a card and your Energy Zone gives you one Energy.",
        (
            "Attach that Energy to one of your creatures. The first duelist gets none on the first turn.",
            "Play Basic creatures to your Bench and play your cards, but only one Soporte per turn.",
            "Evolve a creature, though not on the first turn or on a creature that entered this turn.",
            "Retreat your Active once per turn by paying its Retreat cost.",
            "Attacking with your Active ends your turn.",
        ),
    ),
    Lesson(
        "Attack Types",
        "Every attack has one of 18 types, such as Fuego, Agua, Rayo, Sagrado or Arcano.",
        (
            "Weakness (DÉBIL) adds 20 damage. Resistance (RESISTE) takes 20 away.",
            "Immunity (INMUNE) cancels the damage completely.",
            "These matchups apply to the Active creature only. Damage to the Bench is plain.",
            "Between turns, Poison deals 10 damage and Burn deals 20.",
        ),
    ),
)


LESSONS: dict[str, tuple[Lesson, ...]] = {
    "revenants": REVENANTS_LESSONS,
    "aura": AURA_LESSONS,
    "myths": MYTH_LESSONS,
}


LEARN_CSS = """
<style>
.kl-anchor{position:relative; top:-110px; height:0; visibility:hidden;}
[class*="st-key-learn_"] [role="tablist"]{gap:.45rem; flex-wrap:wrap; border:0 !important; padding-bottom:.4rem;}
[class*="st-key-learn_"] [role="tab"]{
  padding:.55rem .95rem !important; border:1px solid rgba(255,255,255,.1) !important;
  border-radius:12px !important; background:rgba(255,255,255,.03) !important;
  height:auto !important; transition:border-color .15s ease, background .15s ease;
}
[class*="st-key-learn_"] [role="tab"] p{font-size:.8rem !important; font-weight:850 !important; letter-spacing:.04em;}
[class*="st-key-learn_"] [role="tab"]:hover{border-color:color-mix(in srgb, var(--kl-accent) 60%, transparent) !important;}
[class*="st-key-learn_"] [role="tab"][aria-selected="true"]{
  border-color:var(--kl-accent) !important; background:color-mix(in srgb, var(--kl-accent) 16%, transparent) !important;
}
[class*="st-key-learn_"] [role="tab"][aria-selected="true"] p{color:#F5F3EE !important;}
[class*="st-key-learn_"] [role="tab"]::after,
[class*="st-key-learn_"] div[data-baseweb="tab-highlight"],
[class*="st-key-learn_"] div[data-baseweb="tab-border"]{display:none !important;}
.kl-lesson{padding:.4rem 0 .2rem;}
.kl-kicker{font-size:.7rem; font-weight:900; letter-spacing:.16em; color:var(--kl-accent);}
.kl-title{margin:.35rem 0 .45rem; font-size:clamp(1.5rem,2.3vw,2.1rem); font-weight:950;
  letter-spacing:-.03em; color:#F5F3EE;}
.kl-summary{margin:0 0 1.1rem; color:#C8D0DC; font-size:clamp(1rem,1.15vw,1.12rem); line-height:1.55; max-width:62ch;}
.kl-lesson ol.kl-points{list-style:none; margin:0 !important; padding:0 !important; display:grid; gap:.6rem;}
.kl-lesson ol.kl-points li{margin:0 !important;}
.kl-points.wide{grid-template-columns:repeat(auto-fit,minmax(230px,1fr));}
.kl-points li{display:flex; gap:.8rem; align-items:flex-start; padding:.8rem .95rem;
  border:1px solid rgba(255,255,255,.08); border-left:3px solid var(--kl-accent);
  border-radius:12px; background:rgba(15,20,27,.6);}
.kl-num{flex:none; width:1.6rem; height:1.6rem; border-radius:50%; display:grid; place-items:center;
  font-size:.75rem; font-weight:900; color:#0B0E12; background:var(--kl-accent);}
.kl-points p{margin:0; color:#DCE2EA; font-size:.95rem; line-height:1.5;}
.kl-example{max-width:280px; margin:0 auto;}
.kl-caption{margin:.6rem auto 0; max-width:280px; text-align:center; color:#9AA4B2; font-size:.82rem; line-height:1.4;}
@media(max-width:767px){.kl-example,.kl-caption{max-width:220px;}}
</style>
"""


def _lesson_html(lesson: Lesson, index: int, total: int, wide: bool) -> str:
    points = "".join(
        f'<li><span class="kl-num">{n}</span><p>{html.escape(text)}</p></li>'
        for n, text in enumerate(lesson.points, start=1)
    )
    return (
        '<div class="kl-lesson">'
        f'<div class="kl-kicker">LESSON {index:02d} OF {total:02d}</div>'
        f'<h3 class="kl-title">{html.escape(lesson.title)}</h3>'
        f'<p class="kl-summary">{html.escape(lesson.summary)}</p>'
        f'<ol class="kl-points{" wide" if wide else ""}">{points}</ol>'
        '</div>'
    )


def anchor(anchor_id: str) -> None:
    """Invisible target for the hero's in-page links."""
    st.html(f'<div id="{html.escape(anchor_id, quote=True)}" class="kl-anchor"></div>')


def render_learn_to_play(
    game: str,
    accent: str,
    example_html: Callable[[str], str] | None = None,
) -> None:
    """Render the lesson tabs for ``game``: 'revenants', 'aura' or 'myths'.

    ``example_html`` turns a lesson's example card id into card markup; lessons
    without a video or example show their steps across the full width.
    """
    lessons = LESSONS[game]
    st.html(LEARN_CSS)
    with st.container(key=f"learn_{game}"):
        st.html(f"<style>.st-key-learn_{game}{{--kl-accent:{accent};}}</style>")
        tabs = st.tabs([f"{i} · {lesson.title}" for i, lesson in enumerate(lessons, start=1)])
        for i, (tab, lesson) in enumerate(zip(tabs, lessons), start=1):
            with tab:
                example = example_html(lesson.example) if (example_html and lesson.example and not lesson.video) else ""
                if lesson.video or example:
                    text_col, media_col = st.columns([1.35, 1], gap="large")
                    with text_col:
                        st.html(_lesson_html(lesson, i, len(lessons), wide=False))
                    with media_col:
                        if lesson.video:
                            st.video(lesson.video)
                        else:
                            caption = f'<p class="kl-caption">{html.escape(lesson.caption)}</p>' if lesson.caption else ""
                            st.html(f'<div class="kl-example">{example}</div>{caption}')
                else:
                    st.html(_lesson_html(lesson, i, len(lessons), wide=True))
