"""End-to-end smoke test of every site view, signed out and signed in with the demo profile.

Run with the project venv:  .venv/Scripts/python.exe scripts/test_full_site.py
(test_full_site() is also pytest-style, if pytest is installed).
"""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP_PY = str(ROOT / "app.py")
TIMEOUT = 120  # the catalog pages build large grids; the first run also warms caches

DEMO_USER_ID = "2725352577"

# view query value -> (game_key used for widget keys, Sign Out button key once signed in)
GAMES = {
    "Revenants": ("revenants", "comp_logout_btn"),
    "Heist City": ("heist_city", f"logout_heist_{DEMO_USER_ID}"),
    "Aura TCG": ("aura_tcg", f"logout_aura_{DEMO_USER_ID}"),
    "Myths & Legends": ("myth_tcg", f"logout_myth_{DEMO_USER_ID}"),
}


def _no_exceptions(at: AppTest, what: str) -> None:
    assert len(at.exception) == 0, f"{what} exceptions: {[e.value for e in at.exception]}"


def _has_button(at: AppTest, key: str) -> bool:
    try:
        at.button(key=key)
        return True
    except KeyError:
        return False


NAV_KEY = "main-nav-primary"  # legacy nav state key; the header now follows ?view= alone


def _show(at: AppTest, view: str) -> AppTest:
    # The nav bar keeps its last value between reruns and wins over ?view=, as it does in a
    # browser tab, so switch both, the way clicking a nav item would.
    at.query_params["view"] = view
    if view in GAMES or view == "Home":
        at.session_state[NAV_KEY] = view
    return at.run(timeout=TIMEOUT)


def test_full_site():
    print("=" * 60)
    print("KESSOKU GAMES END-TO-END AUTOMATED VERIFICATION SUITE")
    print("=" * 60)

    # 1. Home, in both languages
    print("\n[1/5] Home view...")
    at = AppTest.from_file(APP_PY, default_timeout=TIMEOUT)
    _show(at, "Home")
    _no_exceptions(at, "Home")
    assert _has_button(at, "header_test_profile"), "Header should offer the test profile button"
    at.session_state["lang"] = "ES"
    at.run(timeout=TIMEOUT)
    _no_exceptions(at, "Home (ES)")
    at.session_state["lang"] = "EN"
    print("  [PASS] Home rendered in EN and ES.")

    # 2. Every game page signed out, each offering its demo login
    print("\n[2/5] Game pages, signed out...")
    for view, (game_key, _) in GAMES.items():
        _show(at, view)
        _no_exceptions(at, f"{view} (signed out)")
        assert _has_button(at, f"demo_btn_{game_key}"), f"{view} should show its demo login button"
        print(f"  [PASS] {view} rendered with its demo login button.")

    # 3. Demo login from the Revenants page
    print("\n[3/5] Demo login...")
    _show(at, "Revenants")
    at.button(key="demo_btn_revenants").click().run(timeout=TIMEOUT)
    _no_exceptions(at, "Demo login")
    user = at.session_state["roblox_user"]
    assert user and user.get("user_id") == DEMO_USER_ID, f"Expected demo user {DEMO_USER_ID}, got {user}"
    assert user.get("is_demo"), "Demo profile should be flagged read-only (is_demo)"
    print(f"  [PASS] Signed in as @{user.get('username')} (ID {user.get('user_id')}).")

    # 4. Every game's Companion with the demo profile
    print("\n[4/5] Game Companions, signed in...")
    for view, (_, logout_key) in GAMES.items():
        _show(at, view)
        _no_exceptions(at, f"{view} Companion")
        assert _has_button(at, logout_key), f"{view} should render its Companion (no '{logout_key}' button)"
        print(f"  [PASS] {view} Companion rendered.")

    # 5. Legal pages
    print("\n[5/5] Legal pages...")
    for view in ("Privacy", "Terms"):
        _show(at, view)
        _no_exceptions(at, view)
        print(f"  [PASS] {view} rendered.")

    print("\n" + "=" * 60)
    print("ALL SITE VIEWS VERIFIED WITH ZERO EXCEPTIONS")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_full_site()
    except AssertionError as exc:
        print(f"\n[FAIL] {exc}")
        sys.exit(1)
