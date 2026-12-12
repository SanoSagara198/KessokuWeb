"""Share catalog identifiers and quantities only. Private collection checks stay in session."""
import json
import re
from urllib.parse import urlencode

import streamlit as st

from . import aura_tcg, myth_tcg
from .navigation import GAMES, set_route
from .roblox_api import AURA_BASIC_LANDS, get_cached_game_profile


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


def share_url(deck, aura):
    # Stable card IDs keep links independent of catalog ordering.
    text = ",".join(f"{cid}:{deck[cid]}" for cid in sorted(deck))
    return "https://k-games.streamlit.app/?" + urlencode({
        "view": "Tools", "tool": "Deck exchange", "game": "aura" if aura else "myth",
        "deck": text,
    }, safe=",:")


def read_link(text, aura, catalog):
    deck = {}
    if len(text) > 4000:
        raise ValueError("Deck link is too long.")
    for pair in text.split(","):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}:[1-9][0-9]{0,2}", pair):
            raise ValueError("Malformed deck link.")
        cid, count = pair.split(":")
        if cid in deck:
            raise ValueError("Duplicate card in deck link.")
        deck[cid] = int(count)
    return parse_deck(json.dumps(deck), aura, catalog)


def shortages(deck, owned, aura):
    result = {}
    for cid, qty in deck.items():
        if aura and cid in AURA_BASIC_LANDS:
            continue
        count = owned.get(cid, 0)
        if type(count) not in (int, float) or count < 0 or not float(count).is_integer():
            raise ValueError("Unavailable card quantity")
        if count < qty:
            result[cid] = qty - int(count)
    return result


def collection_status(deck, aura, catalog):
    user = st.session_state.get("roblox_user") or {}
    uid = user.get("user_id")
    if not uid or user.get("is_demo"):
        st.caption("Sign in with Roblox to compare a deck with your own collection. Save the link before leaving.")
        return
    refresh = st.button("Refresh collection")
    profile, source = get_cached_game_profile("aura_tcg" if aura else "myth_tcg", uid, force_refresh=refresh)
    collection = profile.get("collection") if aura else profile
    owned = collection.get("cards" if aura else "civCards") if isinstance(collection, dict) else None
    if source != "live" or not isinstance(owned, dict):
        st.info("No live collection available to check.")
        return
    try:
        missing = shortages(deck, owned, aura)
    except ValueError:
        st.warning("Could not verify all card quantities.")
        return
    if missing:
        st.metric("Copies missing", sum(missing.values()))
        st.dataframe([{"Card": catalog[cid]["name"], "ID": cid, "Need": n}
                      for cid, n in missing.items()], hide_index=True)
        st.download_button("Download missing list", json.dumps(missing, indent=2),
                           file_name="missing-cards.json", mime="application/json")
    else:
        st.success("Your synced collection covers all required copies.")


def show_list(deck, current, aura, catalog):
    if aura and any(n > 4 and cid not in AURA_BASIC_LANDS for cid, n in deck.items()):
        st.warning("This draft exceeds the Roblox save limit for alternate land art. Use a standard basic land for extra copies.")
    st.caption("Anyone with this link can open the list. It includes only the game, card IDs and quantities.")
    st.code(share_url(deck, aura), language=None, wrap_lines=True)
    st.download_button("Download deck", json.dumps(deck, indent=2, sort_keys=True),
                       file_name="aura.json" if aura else "myths.json", mime="application/json")
    st.subheader(f"{sum(deck.values())} cards · {len(deck)} unique")
    rows = []
    for cid in sorted(current.keys() | deck.keys()):
        row = {"Card": catalog.get(cid, {}).get("name", cid), "ID": cid, "Copies": deck.get(cid, 0)}
        if current != deck and current:
            row.update({"Draft": current.get(cid, 0), "Change": deck.get(cid, 0) - current.get(cid, 0)})
        rows.append(row)
    st.dataframe(rows, hide_index=True)
    collection_status(deck, aura, catalog)


def exchange():
    code = st.query_params.get("game", "aura")
    game = st.radio("Game", GAMES[2:], horizontal=True, index=int(code == "myth"), key="exchange_game")
    aura = game == GAMES[2]
    selected_code = "aura" if aura else "myth"
    if code != selected_code:
        set_route("Tools", "Deck exchange", selected_code)
    key = "deck_cards" if aura else "myth_deck"
    rows = aura_tcg.load_cards().to_dict("records") if aura else myth_tcg.load_myth_cards()
    catalog = {row["id"]: row for row in rows}
    current = st.session_state.get(key, {})
    history = st.session_state.setdefault("versions_" + key, [])
    link = st.query_params.get("deck") if code == selected_code else None
    choices = (["Shared link"] if link else []) + ["Session draft", "Paste JSON"]
    if history:
        choices.append("Saved versions")
    mode = st.radio("Compare with your draft", choices, horizontal=True, key="source_" + key)
    st.button("Open builder", on_click=set_route, args=(game,))
    try:
        if mode == "Shared link":
            deck = read_link(link, aura, catalog)
        elif mode == "Paste JSON":
            raw = st.text_area("Paste a complete deck (JSON)", key="exchange_"+key, max_chars=12000)
            if not raw.strip():
                return
            deck = parse_deck(raw, aura, catalog)
        elif mode == "Saved versions":
            idx = st.selectbox("Version", list(reversed(range(len(history)))),
                               format_func=lambda i: f"Version {i+1} · {sum(history[i].values())} cards")
            deck = parse_deck(json.dumps(history[idx]), aura, catalog)
        else:
            if not current:
                st.info("Build a deck or paste a list to get started.")
                return
            st.code(json.dumps(current, sort_keys=True), language="json", wrap_lines=True)
            deck = parse_deck(json.dumps(current), aura, catalog)
    except (ValueError, RecursionError) as exc:
        st.error(str(exc))
        return
    show_list(deck, current, aura, catalog)
    if deck not in history and len(history) < 30:
        if st.button("Save version for this session"):
            history.append(deck.copy())
            st.rerun()
    st.caption(f"{len(history)}/30 versions in this session. Download a copy to keep it after closing the tab.")
    if current != deck and st.button("Replace session draft with this deck"):
        st.session_state[key] = deck.copy()
        set_route(game)
        st.rerun()
