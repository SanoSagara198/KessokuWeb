"""Entry points for the Kessoku Companion of each game.

Revenants lives in rev_companion; Aura! TCG and Myths & Legends share tcg_companion.
"""
from __future__ import annotations

from typing import Any

from kessoku_site.rev_companion import render_player_companion  # noqa: F401  (re-exported for app.py)
from kessoku_site.tcg_companion import render_tcg_console


def render_tcg_companion(user_info: dict[str, Any], game_key: str, game_title: str, accent: str) -> None:
    """Console-style companion for Aura! TCG or Myths & Legends."""
    del game_title
    render_tcg_console(user_info, game_key, accent)
