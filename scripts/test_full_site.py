"""Route smoke tests and session-only player tools."""
import json
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kessoku_site.hub import probability
from kessoku_site.deck_exchange import parse_deck
from kessoku_site.navigation import PAGES


def test_full_site():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    for page in (*PAGES, "Battle Builds"):
        app.query_params["view"] = page
        app.run()
        assert not app.exception, (page, [err.value for err in app.exception])
        expected = "Revenants" if page == "Battle Builds" else page
        assert app.button(key="brand")
        if expected == "Tools":
            for tool in app.selectbox[0].options:
                app.selectbox[0].select(tool).run()
                assert not app.exception, tool
                assert app.subheader[0].value == tool
        if expected == "Community":
            app.checkbox[0].check().run()
            assert len(app.checkbox) == 4 and app.checkbox[0].value
        print("Rendered", page)
    app.query_params["view"] = "Profile"
    app.run()
    app.button(key="demo_btn_revenants").click().run()
    assert not app.exception and app.session_state["roblox_user"]["is_demo"]
    app.selectbox[0].select("Heist City").run()
    assert not app.exception
    print("Demo profiles rendered")


def test_exchange():
    assert probability(20, 1, 5) == 0.25
    assert probability(40, 4, 40) == 1
    assert probability(40, 0, 7) == 0
    deck = {str(i): 2 for i in range(10)}
    catalog = dict.fromkeys(deck, {})
    assert parse_deck(json.dumps(deck), False, catalog) == deck
    assert parse_deck('{"land":40}', True, {"land": {"basic": True}}) == {"land": 40}
    for bad in [{}, [], {"unknown": 20}, {**deck, "1": True}, {**deck, "1": 3, "2": 1}]:
        try:
            parse_deck(json.dumps(bad), False, catalog)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    test_exchange()
    test_full_site()
