"""Public challenges and planning tools. No client entry awards progression."""
import json
from datetime import datetime, timezone
from math import comb

import streamlit as st

from . import aura_tcg, myth_tcg
from .city_atlas import render_city_atlas
from .navigation import GAMES, set_route
from .roblox_api import load_live_catalogs
from .vehicles import render_heist_vehicle_showroom

GROUP = "https://www.roblox.com/communities/35351759/Kessoku-Games"
CHALLENGES = (
    ("Finish a co-op session together.", "Try a different operator with a friend."),
    ("Find five landmarks on the city map.", "Compare two vehicles and choose one for a city tour."),
    ("Build a deck with common cards and basic lands.", "Test three opening hands with the same deck."),
    ("Build a deck from one civilization.", "Play a practice match with a new civilization."),
)


def community():
    st.title("Community")
    st.link_button("Join Kessoku on Roblox", GROUP)
    year, week, _ = datetime.now(timezone.utc).isocalendar()
    st.subheader(f"Weekly challenges · {year} / {week:02}")
    st.caption("Personal checklist for this session. No scores or rewards are submitted.")
    key = f"challenges_{year}_{week}"
    done = st.session_state.setdefault(key, set())
    for game, options in zip(GAMES, CHALLENGES):
        with st.container(border=True):
            st.subheader(game)
            if st.checkbox(options[week % len(options)], value=game in done, key=f"{key}_{game}"):
                done.add(game)
            else:
                done.discard(game)
            st.button("Explore " + game, on_click=set_route, args=(game,))
    st.progress(len(done)/4, text=f"{len(done)} of 4 complete")
    st.subheader("Prepare feedback")
    st.caption("Copy the summary to share with the Roblox community. Leave out personal details. Nothing is posted here.")
    game = st.selectbox("Where?", (*GAMES, "Website"))
    topic = st.radio("Topic", ["Bug", "Accessibility", "Balance", "Suggestion"], horizontal=True)
    notes = st.text_area("What happened? What would you change?", max_chars=800)
    if notes.strip():
        st.code(f"{game} / {topic}\n{notes.strip()}", language=None, wrap_lines=True)


def probability(size, copies, draws):
    return 1 - comb(size-copies, draws)/comb(size, draws)


def odds():
    size = st.number_input("Deck size", 1, 200, 40)
    copies = st.number_input("Matching cards", 0, size, min(size, 4))
    draws = st.number_input("Cards drawn", 1, size, min(size, 7))
    st.metric("Chance of drawing at least one match", f"{probability(size,copies,draws):.2%}")
    st.caption("Uniform shuffle without replacement, before mulligans.")
    st.line_chart({"Probability (%)": [100*probability(size,copies,i) for i in range(size+1)]},
                  x_label="Cards drawn", y_label="Chance (%)")


def parse_deck(raw, aura, catalog):
    data = json.loads(raw)
    if not isinstance(data, dict) or not data:
        raise ValueError("Use a nonempty JSON object of card IDs and quantities.")
    for card, count in data.items():
        if card not in catalog or type(count) is not int or count < 1:
            raise ValueError("Check the game, card IDs and positive integer quantities.")
    if aura:
        _, _, problems = aura_tcg.validate_deck(data, catalog)
        if problems:
            raise ValueError(problems[0])
    elif sum(data.values()) != myth_tcg.DECK_SIZE or max(data.values()) > myth_tcg.MAX_COPIES:
        raise ValueError("Use 20 cards and at most two copies of each.")
    return data


def exchange():
    game = st.radio("Game", GAMES[2:], horizontal=True)
    aura = game == GAMES[2]
    key = "deck_cards" if aura else "myth_deck"
    rows = aura_tcg.load_cards().to_dict("records") if aura else myth_tcg.load_myth_cards()
    catalog = {row["id"]: row for row in rows}
    current = st.session_state.get(key, {})
    if current:
        st.write("Current draft")
        st.code(json.dumps(current, sort_keys=True), language="json", wrap_lines=True)
    else:
        st.caption("Build a deck first or paste a complete list below.")
    st.button("Open builder", on_click=set_route, args=(game,))
    raw = st.text_area("Paste a deck to compare or remix (JSON)", key="exchange_"+key, max_chars=12000)
    if not raw.strip():
        return
    try:
        other = parse_deck(raw, aura, catalog)
    except (ValueError, RecursionError) as exc:
        st.error(str(exc))
        return
    st.dataframe([{"Card": catalog.get(cid, {}).get("name", cid), "Current": current.get(cid,0),
                   "Imported": other.get(cid,0), "Change": other.get(cid,0)-current.get(cid,0)}
                  for cid in sorted(current.keys() | other.keys())], hide_index=True)
    if st.button("Replace session draft with imported deck"):
        st.session_state[key] = other
        set_route(game)
        st.rerun()


def squad():
    ops = load_live_catalogs().get("revenants", {}).get("operators", [])
    if not ops:
        st.info("Operator catalog unavailable.")
        return
    selected = st.multiselect("Pick up to five operators", range(len(ops)), max_selections=5,
                              format_func=lambda i: ops[i]["name"])
    if selected:
        st.code("\n".join(f"{ops[i]['name']} — {ops[i]['classification']}" for i in selected), language=None)
        st.caption(f"{len(selected)}/5 slots · {len({ops[i]['classification'] for i in selected})} distinct roles")


def tools_page():
    st.title("Player tools")
    tools = {"Squad planner": squad, "City atlas": render_city_atlas, "Vehicle comparison": render_heist_vehicle_showroom,
             "Draw probability": odds, "Deck exchange": exchange}
    tool = st.selectbox("Choose a tool", list(tools))
    st.subheader(tool)
    tools[tool]()


def news():
    st.title("Studio news")
    st.subheader("Bring a deck to your next game")
    st.write("Open Deck exchange in Player tools to copy a draft from either card game. Send the list to a friend so they can compare it with their own and try a variation.")
    st.button("Player tools", on_click=set_route, args=("Tools",))
    st.subheader("Four games, four weekly challenges")
    st.write("Try one activity per game. Track your progress in Community during your visit.")
    st.button("View challenges", on_click=set_route, args=("Community",))
