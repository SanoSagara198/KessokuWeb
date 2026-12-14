"""Visitor-facing copy: how the Kessoku Companion helps in each game."""
import html

import streamlit as st

# game key -> (game, accent, headline, home summary, [(benefit, detail), ...])
GAMES = {
    "revenants": (
        "Revenants", "#F45338", "Walk into your next match ready",
        "Set up your three loadouts between matches, look back at how your last fights went, and check what the store is offering.",
        [
            ("Fix your loadouts before you queue", "Swap operators and weapons among the ones you own, at your own pace, and save. No rushing through menus while friends wait."),
            ("Learn from your matches", "Open your match history and see the scoreboard behind each win or loss, so you know what to try next."),
            ("Plan what to unlock", "Browse your operators and armory, and see your store offers and the time left before they change."),
        ],
    ),
    "heist_city": (
        "Heist City", "#FFB84D", "Keep your city life in order",
        "Check your cash, gang standing and garage, and pick the ride and gang you want before you hit the streets.",
        [
            ("Know where you stand", "See your wallet, job earnings and reputation with each gang at a glance."),
            ("Choose your ride ahead of time", "Look over your garage, check each car's condition, and set the one you want to drive."),
            ("No surprise fines", "Review your traffic fines and receipts, and update your alias or gang while you're at it."),
        ],
    ),
    "aura_tcg": (
        "Aura! TCG", "#F43F5E", "Build decks away from the table",
        "Browse the cards you own, build a deck on a big screen, and save it so it's ready for your next duel.",
        [
            ("See your whole collection", "Search and sort what you own, so you know which cards you can really play."),
            ("Build here, duel there", "Put a deck together in the Deck Builder, test opening hands, and save it straight to the game."),
            ("Track your progress", "Look over your duel record, recent matches and the packs waiting to be opened."),
        ],
    ),
    "myth_tcg": (
        "Myths & Legends TCG", "#F59E0B", "Show off your legend",
        "Review your collection and recent duels, see when your next free pack lands, and dress up your profile.",
        [
            ("Know your collection", "Browse your cards and saved civilization decks, and spot what you're still missing."),
            ("Make your profile yours", "Pick from the titles, banners, frames and showcase cards you've unlocked and preview the look live."),
            ("Never miss a pack", "See how many packs are waiting, when the next free one arrives, and how your last duels went."),
        ],
    ),
}

_CSS = """
<style>
.kcc-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:12px; margin-bottom:14px;}
.kcc-card {background:rgba(11,14,18,.65); border:1px solid rgba(255,255,255,.1); border-left:3px solid var(--c); border-radius:12px; padding:16px;}
.kcc-card .g {font-size:11px; font-weight:900; letter-spacing:.12em; color:var(--c); text-transform:uppercase;}
.kcc-card h3 {margin:6px 0 !important; padding:0 !important; font-size:18px !important; font-weight:900; color:#F5F3EE;}
.kcc-card p {margin:0; font-size:14px; color:#B8C1CE; line-height:1.55;}
.kcc-steps {margin:0 0 16px; font-size:16px; color:#CFD7E2; line-height:1.6; max-width:80ch;}
</style>
"""


def _card(accent: str, kicker: str, title: str, text: str) -> str:
    kick = f'<div class="g">{html.escape(kicker)}</div>' if kicker else ""
    return (f'<div class="kcc-card" style="--c:{accent}">{kick}<h3>{html.escape(title)}</h3>'
            f'<p>{html.escape(text)}</p></div>')


def render_companion_overview() -> None:
    """Home page: how it works, then one card per game."""
    cards = "".join(_card(accent, game, headline, summary) for game, accent, headline, summary, _ in GAMES.values())
    st.html(
        f"{_CSS}<p class=\"kcc-steps\"><strong>Sign in with Roblox once</strong>, pick a game, and your progress is waiting. "
        "Change what you want, save it, and you'll find it in the game next time you play. "
        "Curious first? Every game page has a demo profile you can explore.</p>"
        f'<div class="kcc-grid">{cards}</div>'
    )


def render_companion_benefits(game_key: str) -> None:
    """Game page: the most useful things the Companion does for that game."""
    _, accent, _, _, benefits = GAMES[game_key]
    st.html(_CSS + '<div class="kcc-grid">' + "".join(_card(accent, "", t, d) for t, d in benefits) + "</div>")
