"""Regression checks for the public expansion preview split.

Run from the repository root: python scripts/test_expansion_previews.py
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest
from kessoku_site.aura_tcg import PREVIEW_SETS, RELEASED_SETS, load_cards, load_released_aura_cards, public_aura_text, card_category, CATEGORY_LABEL
from kessoku_site.expansion_preview import RELEASE_UTC, countdown_parts
from kessoku_site.myth_tcg import CIV_THEME, VISIBLE_CIVS, load_myth_cards


def test_catalogues():
    all_aura = load_cards()
    released = load_released_aura_cards()
    upcoming = all_aura[all_aura["set"].isin(PREVIEW_SETS)]
    assert set(released["set"]) == set(RELEASED_SETS)
    assert set(upcoming["set"]) == set(PREVIEW_SETS)
    assert len(upcoming) == 1050
    assert set(released["id"]).isdisjoint(upcoming["id"])
    assert len(released) + len(upcoming) == len(all_aura)
    for name in PREVIEW_SETS:
        rarities = upcoming[upcoming["set"] == name]["rarity"].str.lower().value_counts()
        assert rarities.get("common", 0) >= 4
        assert rarities.get("uncommon", 0) >= 2
        assert rarities.get("rare", 0) + rarities.get("mythic", 0) >= 1
    released_myth = load_myth_cards()
    preview_myth = load_myth_cards(preview=True)
    assert {card["civ"] for card in released_myth} == set(VISIBLE_CIVS)
    assert {card["civ"] for card in preview_myth} == {"Inca", "Maya", "China", "Nordicos", "Cartago", "Japon", "Egipto"}
    assert len(preview_myth) == 1890
    spanish = load_myth_cards(language="es")
    assert [c["id"] for c in spanish] == [c["id"] for c in released_myth]
    assert any(a["name"] != b["name"] for a, b in zip(released_myth, spanish))
    assert {card["id"] for card in released_myth}.isdisjoint(card["id"] for card in preview_myth)


def test_aura_terminology():
    assert public_aura_text("Whenever you manifest a Mantra, Pick a card.") == "Whenever you make a Wish, Pick a card."
    assert public_aura_text("Cancel target Mudra.") == "Cancel target Interruption."
    assert public_aura_text("As an additional cost to manifest this Mantra, sacrifice a creature.") == "As an additional cost to make this Wish, sacrifice a creature."
    assert card_category("Interruption") == card_category("Mudra")
    assert card_category("Wish") == card_category("Mantra")
    assert CATEGORY_LABEL[card_category("Interruption")] == "Interruption"
    assert CATEGORY_LABEL[card_category("Wish")] == "Wish"
    df = load_cards()
    assert not df["card_type"].str.contains(r"\b(?:Mudra|Mantra)\b", regex=True).any()
    assert not df["rules_text"].str.contains(r"\b(?:Mudras?|Mantras?)\b", regex=True).any()
    assert {"Interruption", "Wish"} <= set(df["base_type"])


def test_countdown():
    utc = timezone.utc
    assert countdown_parts(datetime(2026, 12, 1, tzinfo=utc)) == (1, 0, 0, 0, 0)
    assert countdown_parts(datetime(2026, 12, 16, tzinfo=utc)) == (0, 16, 0, 0, 0)
    assert countdown_parts(datetime(2026, 12, 31, 23, 59, 59, tzinfo=utc)) == (0, 0, 0, 0, 1)
    assert countdown_parts(datetime(2026, 12, 30, 21, 58, 57, tzinfo=utc)) == (0, 1, 2, 1, 3)
    assert countdown_parts(RELEASE_UTC) == (0, 0, 0, 0, 0)
    assert countdown_parts(datetime(2027, 1, 2, tzinfo=utc)) == (0, 0, 0, 0, 0)


def test_preview_routes():
    for view, game, selector, expected, open_key, state_key, size, valid_ids in (
        ("Aura TCG", "aura", "preview_aura_pack_set", "Chi", "preview_aura_rip_pack_btn",
         "preview_aura_pack_cards", 7, set(load_cards().loc[lambda df: df["set"] == "Chi", "id"])),
        ("Myths & Legends", "myths", "preview_ml_pack_civ", "Inca", "preview_ml_rip_btn",
         "preview_myth_pack_ids", 5, {c["id"] for c in load_myth_cards(preview=True) if c["civ"] == "Inca"}),
    ):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        at.query_params["view"] = view
        at.query_params["preview"] = game
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        assert at.selectbox(key=selector).value == expected
        at.button(key=open_key).click().run()
        assert not at.exception, [e.value for e in at.exception]
        pulls = at.session_state[state_key]
        assert len(pulls) == size and set(pulls) <= valid_ids
        at.button(key=f"close-preview-{game}").click().run()
        assert not at.exception, [e.value for e in at.exception]
        assert "preview" not in at.query_params
        assert any(b.key == f"open-preview-{game}" for b in at.button)


if __name__ == "__main__":
    test_catalogues()
    test_aura_terminology()
    test_countdown()
    test_preview_routes()
    print("Expansion preview checks passed.")
