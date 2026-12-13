"""Country codes and names from the game's CountryData, with bundled flag images.

The game sets each player's flag automatically from their Roblox country (any ISO code
in CountryData), so the Companion offers the same list. Flags are 4:3 SVGs from
flag-icons (MIT) in static/flags/.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_DATA = Path(__file__).resolve().parent / "data" / "countries.json"
_FLAGS = _ROOT / "static" / "flags"


@lru_cache(maxsize=1)
def countries() -> tuple[tuple[str, str], ...]:
    """(code, name) pairs sorted by name."""
    try:
        rows = json.loads(_DATA.read_text(encoding="utf-8")).get("countries", [])
    except (OSError, ValueError):
        rows = []
    pairs = {(str(r["code"]).upper(), str(r["name"])) for r in rows if r.get("code") and r.get("name")}
    return tuple(sorted(pairs, key=lambda p: p[1]))


@lru_cache(maxsize=1)
def _names() -> dict[str, str]:
    out = dict(countries())
    out.setdefault("UN", "United Nations")
    return out


def country_codes() -> tuple[str, ...]:
    return tuple(code for code, _ in countries())


def country_name(code: str | None) -> str:
    code = str(code or "").upper()
    return _names().get(code, code or "Unknown")


def flag_url(code: str | None) -> str:
    """Relative URL of the flag SVG for an ISO code, or "" when none is bundled."""
    code = str(code or "").lower()
    if len(code) == 2 and (_FLAGS / f"{code}.svg").is_file():
        return f"app/static/flags/{code}.svg"
    return ""
