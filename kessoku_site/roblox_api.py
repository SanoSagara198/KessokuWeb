from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import streamlit as st

from kessoku_site.countries import country_codes

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "kessoku_site" / "data"

# Verified production Universe IDs for all 4 Kessoku Games experiences
REVENANTS_UNIVERSE_ID = "10781325054"
HEIST_UNIVERSE_ID = "10770291029"
AURA_UNIVERSE_ID = "10777820827"
MYTH_UNIVERSE_ID = "10778111850"

# Legal target catalogs (mirrored from server-authoritative Luau modules)
REVENANTS_LEGAL_MOODS = ("FOCUSED", "COMPETITIVE", "CHILL", "SQUAD_UP", "GRINDING", "TACTICAL")
REVENANTS_LEGAL_THEMES = ("CLASSIC", "MIDNIGHT", "TACTICAL", "HIGH_CONTRAST")
# Any ISO code in the game's CountryData (the game sets the flag from the player's Roblox country).
REVENANTS_LEGAL_FLAGS = country_codes()

# ShopCatalog.StarterKit: owned even before the profile records a level for them.
REVENANTS_STARTER_OPERATORS = frozenset({"1"})
REVENANTS_STARTER_WEAPONS = frozenset({"1911", "Frag Grenade"})
REVENANTS_LOADOUT_SLOTS = ("Operator", "Main", "Secondary", "Special1", "Special2", "Special3")

HEIST_LEGAL_GANGS = ("DARK_EYE", "BLINDSIGHT", "OBSESSIVES")
HEIST_LEGAL_ACCENTS = ("gold", "crimson", "cyan", "emerald", "violet", "amber", "slate")

AURA_BASIC_LANDS = {"L-W", "L-U", "L-B", "L-R", "L-G"}

# Myths & Legends ProfileOptions (exact mirror of ReplicatedStorage.MythTCG.ProfileOptions)
MYTH_TITLES: list[dict[str, Any]] = [
    {"id": "novato", "name": "Novato del Panteón"},
    {"id": "aprendiz", "name": "Aprendiz de Mitos", "need": {"played": 3}},
    {"id": "cazador", "name": "Cazador de Leyendas", "need": {"kos": 15}},
    {"id": "domador", "name": "Domador de Bestias", "need": {"wins": 5}},
    {"id": "estratega", "name": "Gran Estratega", "need": {"wins": 15}},
    {"id": "imparable", "name": "Imparable", "need": {"bestStreak": 5}},
    {"id": "devastador", "name": "Devastador", "need": {"damage": 5000}},
    {"id": "cronista", "name": "Cronista", "need": {"saved": 3}},
    {"id": "heroe", "name": "Héroe Épico", "need": {"level": 10}},
    {"id": "semidios", "name": "Semidiós", "need": {"level": 20}},
    {"id": "leyenda", "name": "Leyenda Viva", "need": {"wins": 50}},
]

MYTH_BANNERS: list[dict[str, Any]] = [
    {"id": "noche", "name": "Noche Arcana", "a": "2A1F3D", "b": "0A0810"},
    {"id": "ocaso", "name": "Ocaso", "a": "E8553A", "b": "3A0F1F"},
    {"id": "abismo", "name": "Abismo", "a": "3A8EE8", "b": "0B1530"},
    {"id": "bosque", "name": "Bosque Sagrado", "a": "5BB04A", "b": "0E2410", "need": {"played": 5}},
    {"id": "tormenta", "name": "Tormenta", "a": "F2C230", "b": "2B2440", "need": {"wins": 3}},
    {"id": "olimpo", "name": "Olimpo", "a": "F4EEE1", "b": "B88A2E", "need": {"wins": 10}},
    {"id": "inframundo", "name": "Inframundo", "a": "4A3466", "b": "000000", "need": {"kos": 30}},
    {"id": "aurora", "name": "Aurora", "a": "9B6BD6", "b": "3AE8C8", "need": {"level": 8}},
    {"id": "dragon", "name": "Fuego de Dragón", "a": "C9A23A", "b": "8A1C10", "need": {"bestStreak": 3}},
    {"id": "eclipse", "name": "Eclipse", "a": "111111", "b": "E8C766", "need": {"level": 15}},
]

MYTH_FRAMES: list[dict[str, Any]] = [
    {"id": "simple", "name": "Sencillo", "color": "4D4270", "thick": 2},
    {"id": "bronce", "name": "Bronce", "color": "B0703A", "thick": 3, "need": {"played": 3}},
    {"id": "plata", "name": "Plata", "color": "D6DCE4", "thick": 3, "need": {"wins": 5}},
    {"id": "oro", "name": "Oro", "color": "E8C766", "thick": 4, "need": {"wins": 15}},
    {"id": "rubi", "name": "Rubí", "color": "D9534F", "thick": 4, "need": {"kos": 40}},
    {"id": "esmeralda", "name": "Esmeralda", "color": "3ED27A", "thick": 4, "need": {"level": 12}},
    {"id": "mitico", "name": "Mítico", "color": "E8C766", "glow": "9B6BD6", "thick": 5, "need": {"level": 25}},
]

MYTH_MOTTOS: list[dict[str, Any]] = [
    {"id": "m1", "text": "Los mitos nunca mueren."},
    {"id": "m2", "text": "Que los dioses decidan."},
    {"id": "m3", "text": "Una carta más y es mía."},
    {"id": "m4", "text": "Forjado en el Olimpo.", "need": {"wins": 2}},
    {"id": "m5", "text": "Del caos nace la victoria.", "need": {"kos": 10}},
    {"id": "m6", "text": "Mi mazo, mi leyenda.", "need": {"played": 10}},
    {"id": "m7", "text": "Ni Hades me detiene.", "need": {"wins": 20}},
    {"id": "m8", "text": "Escribo mi propia epopeya.", "need": {"saved": 1}},
]

MYTH_NAME_COLORS: list[dict[str, Any]] = [
    {"id": "blanco", "name": "Marfil", "color": "F4EEE1"},
    {"id": "dorado", "name": "Dorado", "color": "E8C766"},
    {"id": "celeste", "name": "Celeste", "color": "7FC4FF", "need": {"played": 2}},
    {"id": "jade", "name": "Jade", "color": "6CE0A0", "need": {"wins": 4}},
    {"id": "carmesi", "name": "Carmesí", "color": "FF6B6B", "need": {"kos": 20}},
    {"id": "violeta", "name": "Violeta", "color": "C49BFF", "need": {"level": 6}},
]

MYTH_ELEMENTS: tuple[str, ...] = (
    "Fuego", "Agua", "Flora", "Rayo", "Tierra",
    "Espiritu", "Sombra", "Metal", "Dragon", "Incoloro",
)

MYTH_NEED_LABELS: dict[str, str] = {
    "level": "Level {n}",
    "played": "{n} matches played",
    "wins": "{n} wins",
    "kos": "{n} creatures defeated",
    "damage": "{n:,} total damage",
    "bestStreak": "{n}-win streak",
    "saved": "{n} saved replays",
}


def myth_xp(stats: dict[str, Any] | None) -> int:
    s = stats or {}
    return int(s.get("played", 0)) * 20 + int(s.get("wins", 0)) * 40 + int(s.get("kos", 0)) * 5


def myth_level(stats: dict[str, Any] | None) -> tuple[int, int]:
    xp = myth_xp(stats)
    return int(math.floor(math.sqrt(xp / 50.0))) + 1, xp


def myth_unlocked(option: dict[str, Any], stats: dict[str, Any] | None) -> bool:
    need = option.get("need")
    if not need:
        return True
    s = stats or {}
    lvl, _ = myth_level(s)
    for k, target in need.items():
        val = lvl if k == "level" else int(s.get(k, 0))
        if val < int(target):
            return False
    return True


def myth_need_text(option: dict[str, Any]) -> str:
    need = option.get("need")
    if not need:
        return ""
    parts = [MYTH_NEED_LABELS.get(k, "{n}").format(n=v) for k, v in need.items()]
    return ", ".join(parts)


def _get_secrets() -> dict[str, str]:
    """Retrieve secrets safely from st.secrets or local .streamlit/secrets.toml."""
    out: dict[str, str] = {}
    keys = (
        "roblox_open_cloud_api_key",
        "roblox_revenants_api_key",
        "roblox_heist_api_key",
        "roblox_aura_api_key",
        "roblox_myth_api_key",
        "roblox_universe_id",
        "roblox_heist_universe_id",
        "roblox_aura_universe_id",
        "roblox_myth_universe_id",
        "roblox_client_id",
        "roblox_client_secret",
        "roblox_redirect_uri",
    )
    try:
        for key in keys:
            if key in st.secrets:
                out[key] = str(st.secrets[key])
    except Exception:
        pass

    secrets_file = ROOT / ".streamlit" / "secrets.toml"
    if secrets_file.is_file():
        for line in secrets_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k not in out:
                    out[k] = v
    return out


def _get_game_cloud_config(game_key: str) -> tuple[str, str]:
    """Return (universe_id, api_key) for the requested game."""
    sec = _get_secrets()
    default_key = sec.get("roblox_open_cloud_api_key", "")
    if game_key == "revenants":
        return (
            sec.get("roblox_universe_id", REVENANTS_UNIVERSE_ID),
            sec.get("roblox_revenants_api_key") or default_key,
        )
    if game_key == "heist_city":
        return (
            sec.get("roblox_heist_universe_id", HEIST_UNIVERSE_ID),
            sec.get("roblox_heist_api_key") or default_key,
        )
    if game_key == "aura_tcg":
        return (
            sec.get("roblox_aura_universe_id", AURA_UNIVERSE_ID),
            sec.get("roblox_aura_api_key") or default_key,
        )
    if game_key == "myth_tcg":
        return (
            sec.get("roblox_myth_universe_id", MYTH_UNIVERSE_ID),
            sec.get("roblox_myth_api_key") or default_key,
        )
    return ("", default_key)


def _load_local_json(filename: str) -> dict[str, Any] | None:
    """Load cached local verified snapshot JSON from data directory."""
    path = DATA_DIR / filename
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _get_datastore_entry_with_version(
    universe_id: str,
    datastore_name: str,
    entry_key: str,
    api_key: str | None,
) -> tuple[dict[str, Any] | None, str | None, int | None]:
    """Fetch a Standard DataStore entry along with its version header and HTTP status."""
    if not (api_key and universe_id and entry_key):
        return None, None, None
    qs = urllib.parse.urlencode({"datastoreName": datastore_name, "entryKey": entry_key})
    url = (
        f"https://apis.roblox.com/datastores/v1/universes/{universe_id}/"
        f"standard-datastores/datastore/entries/entry?{qs}"
    )
    req = urllib.request.Request(url, headers={"x-api-key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            version = resp.headers.get("roblox-entry-version")
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict):
                return data, version, resp.status
            return None, version, resp.status
    except urllib.error.HTTPError as e:
        return None, None, e.code
    except Exception:
        return None, None, None


def _set_datastore_entry(
    universe_id: str,
    datastore_name: str,
    entry_key: str,
    payload: dict[str, Any],
    api_key: str | None,
    match_version: str | None = None,
) -> tuple[bool, str]:
    """Write a JSON dict to a Roblox Standard DataStore with MD5 checksum validation."""
    if not (api_key and universe_id and entry_key):
        return False, "Missing Open Cloud API credentials for this universe."

    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    md5_b64 = base64.b64encode(hashlib.md5(body).digest()).decode("ascii")

    params: dict[str, str] = {"datastoreName": datastore_name, "entryKey": entry_key}
    if match_version:
        params["matchVersion"] = match_version
    url = (
        f"https://apis.roblox.com/datastores/v1/universes/{universe_id}/"
        f"standard-datastores/datastore/entries/entry?{urllib.parse.urlencode(params)}"
    )
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "content-md5": md5_b64,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                return True, "Saved directly to Roblox DataStore."
            return False, f"Unexpected HTTP {resp.status} from Roblox Open Cloud."
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")[:220]
        if e.code == 412:
            return False, "Your profile changed in-game while you were editing. Click Refresh Sync and try again."
        if e.code in (401, 403):
            return False, "Open Cloud API key does not have write permission for this universe."
        return False, f"Roblox DataStore write failed (HTTP {e.code}): {err_body}"
    except Exception as e:
        return False, f"Network error while saving to Roblox DataStore: {e}"


def _clean_safe_text(raw: str, min_len: int, max_len: int) -> tuple[str | None, str | None]:
    """Validate and normalize player-authored display strings (matches Luau checkName rules)."""
    if not isinstance(raw, str):
        return None, "Text must be a valid string."
    cleaned = re.sub(r"\s+", " ", raw.strip())
    if len(cleaned) < min_len or len(cleaned) > max_len:
        return None, f"Must be between {min_len} and {max_len} characters."
    if any(ord(ch) < 32 or ch in "<>" for ch in cleaned):
        return None, "Contains disallowed control or bracket characters (<, >)."
    return cleaned, None


@st.cache_data(show_spinner=False)
def load_live_catalogs() -> dict[str, Any]:
    """Load the authored live-Studio game catalogs (Revenants + Heist City)."""
    return _load_local_json("live_catalogs.json") or {}


def authored_weapons(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    """Weapons the game's AuthoredWeaponConfigOverridesV1 catalog has enabled (Enabled ~= false)."""
    return [w for w in catalog.get("weapons", []) if w.get("enabled", True) is not False]


@st.cache_data(ttl=300, show_spinner=False)
def fetch_weapon_catalog() -> tuple[dict[str, Any], str]:
    """Fetch live authored weapon configs from Open Cloud with local snapshot fallback."""
    universe_id, api_key = _get_game_cloud_config("revenants")
    data, _, _ = _get_datastore_entry_with_version(
        universe_id, "AuthoredWeaponConfigOverridesV1", "global", api_key
    )
    if data:
        return data, "live"
    cached = _load_local_json("weapons_catalog.json")
    if cached:
        return cached, "snapshot"
    return {}, "none"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_operator_catalog() -> tuple[dict[str, Any], str]:
    """Fetch live authored operator catalog from Open Cloud with local snapshot fallback."""
    universe_id, api_key = _get_game_cloud_config("revenants")
    data, _, _ = _get_datastore_entry_with_version(
        universe_id, "AuthoredOperatorCatalogV1", "global", api_key
    )
    if data:
        return data, "live"
    cached = _load_local_json("operators_catalog.json")
    if cached:
        return cached, "snapshot"
    return {}, "none"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_player_profile(user_id: str | int) -> tuple[dict[str, Any], str]:
    """Fetch live Revenants player profile from PlayerDataStore with snapshot fallback."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("revenants")
    data, _, _ = _get_datastore_entry_with_version(universe_id, "PlayerDataStore", uid_str, api_key)
    if data:
        return data, "live"

    cached = _load_local_json(f"player_{uid_str}.json")
    if cached:
        return cached, "snapshot"

    default_cached = _load_local_json("player_2725352577.json")
    if default_cached and (uid_str in {"2725352577", "demo", "0"} or not uid_str):
        return default_cached, "snapshot"

    return {}, "none"


@st.cache_data(ttl=300, show_spinner=False)
def _normalize_revenants_match(entry: dict[str, Any], uid_str: str) -> dict[str, Any]:
    """Compact one PlayerHistoryStore entry: match facts plus scoreboard rows
    [name, team, isBot, kills, deaths, assists, damage, isMe] (both row formats the game has used)."""
    if "rows" in entry:  # already compact (local snapshot)
        return entry

    def n(x: Any) -> int:
        try:
            return int(round(float(x)))
        except (TypeError, ValueError):
            return 0

    sb = entry.get("scoreboard") if isinstance(entry.get("scoreboard"), dict) else {}
    ps = entry.get("playerSummary") if isinstance(entry.get("playerSummary"), dict) else {}
    rw = entry.get("rewards") if isinstance(entry.get("rewards"), dict) else {}
    me = f"P_{uid_str}"
    rows = []
    for r in entry.get("scoreboardRows") or []:
        if isinstance(r, list) and len(r) >= 9:
            rows.append([str(r[1]), str(r[2]), 1 if r[3] else 0, n(r[4]), n(r[5]), n(r[6]), n(r[8]), 1 if r[0] == me else 0])
        elif isinstance(r, dict):
            rows.append([str(r.get("displayName") or ""), str(r.get("team") or ""), 1 if r.get("isBot") else 0, n(r.get("kills")),
                         n(r.get("deaths")), n(r.get("assists")), n(r.get("damage")), 1 if r.get("entityId") == me else 0])
    out: dict[str, Any] = {
        "id": entry.get("matchId"), "at": n(entry.get("endedAt")), "mode": str(entry.get("mode")), "kind": entry.get("resultKind"),
        "cond": entry.get("finalCondition"), "secs": n(entry.get("playSeconds")), "dmg": n(entry.get("damage")),
        "gold": n(rw.get("gold")), "keys": n(rw.get("keys")), "xp": n(rw.get("xp")),
        "a": n(sb.get("scoreA")), "b": n(sb.get("scoreB")), "win": sb.get("winner"), "team": ps.get("team"), "rows": rows,
    }
    if entry.get("rankDelta") is not None:
        out["rank"] = n(entry.get("rankDelta"))
    for key, src in (("k", "kills"), ("d", "deaths"), ("as", "assists")):
        if ps.get(src) is not None:
            out[key] = n(ps.get(src))
    return out


@st.cache_data(ttl=300, show_spinner=False)
def fetch_revenants_match_history(user_id: str | int) -> tuple[list[dict[str, Any]], str]:
    """Recent Revenants matches (newest first) from PlayerHistoryStore, with snapshot fallback."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("revenants")
    data, _, _ = _get_datastore_entry_with_version(universe_id, "PlayerHistoryStore", uid_str, api_key)
    source = "live"
    if not (isinstance(data, dict) and isinstance(data.get("entries"), list)):
        data = _load_local_json(f"player_history_{uid_str}.json")
        source = "snapshot"
    if not (isinstance(data, dict) and isinstance(data.get("entries"), list)):
        return [], "none"
    entries = [_normalize_revenants_match(e, uid_str) for e in data["entries"] if isinstance(e, dict)]
    entries.sort(key=lambda e: -int(e.get("at") or 0))
    return entries, source


def fetch_heist_player_profile(user_id: str | int) -> tuple[dict[str, Any], str]:
    """Fetch live Heist City player profile from PlayerProgress_v1 with snapshot fallback."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("heist_city")
    data, _, _ = _get_datastore_entry_with_version(universe_id, "PlayerProgress_v1", f"u{uid_str}", api_key)
    if data:
        return data, "live"

    cached = _load_local_json(f"heist_player_{uid_str}.json")
    if cached:
        return cached, "snapshot"

    default_cached = _load_local_json("heist_player_2725352577.json")
    if default_cached and (uid_str in {"2725352577", "demo", "0"} or not uid_str):
        return default_cached, "snapshot"

    return {}, "none"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_aura_player_profile(user_id: str | int) -> tuple[dict[str, Any], str]:
    """Fetch live Aura! TCG player bundle (Profile + Collection + Decks) from Open Cloud."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("aura_tcg")
    entry_key = f"u{uid_str}"

    profile_data, _, _ = _get_datastore_entry_with_version(universe_id, "AuraPlayerProfile_v1", entry_key, api_key)
    collection_data, _, _ = _get_datastore_entry_with_version(universe_id, "AuraCollection_v1", entry_key, api_key)
    decks_data, _, _ = _get_datastore_entry_with_version(universe_id, "AuraDecks_v1", entry_key, api_key)
    # Duel record written by the game's match completion path (AuraProgress).
    progress_data, _, _ = _get_datastore_entry_with_version(universe_id, "AuraChallengeProgress_v1", entry_key, api_key)

    if any(x is not None for x in (profile_data, collection_data, decks_data, progress_data)):
        return {
            "profile": profile_data or {},
            "collection": collection_data or {},
            "decks": decks_data or {},
            "progress": progress_data or {},
        }, "live"

    cached = _load_local_json(f"aura_player_{uid_str}.json")
    if cached:
        return cached, "snapshot"
    return {}, "none"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_myth_player_profile(user_id: str | int) -> tuple[dict[str, Any], str]:
    """Fetch live Myths & Legends player profile from MythPlayer_v1."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("myth_tcg")
    data, _, _ = _get_datastore_entry_with_version(universe_id, "MythPlayer_v1", f"u{uid_str}", api_key)
    if data:
        return data, "live"

    cached = _load_local_json(f"myth_player_{uid_str}.json")
    if cached:
        return cached, "snapshot"
    return {}, "none"


def invalidate_game_profile_cache(game_key: str, user_id: str | int) -> None:
    """Clear both session cache and Streamlit data cache for a game so fresh data is loaded."""
    uid_str = str(user_id).strip()
    cache = st.session_state.get("kessoku_player_cache")
    if isinstance(cache, dict):
        cache.pop(f"{game_key}:{uid_str}", None)
    if game_key == "revenants":
        fetch_player_profile.clear()
    elif game_key == "heist_city":
        fetch_heist_player_profile.clear()
    elif game_key == "aura_tcg":
        fetch_aura_player_profile.clear()
    elif game_key == "myth_tcg":
        fetch_myth_player_profile.clear()


def get_cached_game_profile(
    game_key: str,
    user_id: str | int,
    force_refresh: bool = False,
) -> tuple[dict[str, Any], str]:
    """Session-cached per-game player profile lookup so opening a game doesn't re-hit APIs."""
    uid_str = str(user_id).strip()
    cache_key = f"{game_key}:{uid_str}"
    cache: dict[str, tuple[dict[str, Any], str]] = st.session_state.setdefault("kessoku_player_cache", {})

    if force_refresh:
        invalidate_game_profile_cache(game_key, uid_str)
    elif cache_key in cache:
        return cache[cache_key]

    if game_key == "revenants":
        result = fetch_player_profile(uid_str)
    elif game_key == "heist_city":
        result = fetch_heist_player_profile(uid_str)
    elif game_key == "aura_tcg":
        result = fetch_aura_player_profile(uid_str)
    elif game_key == "myth_tcg":
        result = fetch_myth_player_profile(uid_str)
    else:
        result = ({}, "none")

    cache[cache_key] = result
    return result


def _update_session_cache(game_key: str, user_id: str | int, data: dict[str, Any], source: str = "live") -> None:
    uid_str = str(user_id).strip()
    cache: dict[str, tuple[dict[str, Any], str]] = st.session_state.setdefault("kessoku_player_cache", {})
    cache[f"{game_key}:{uid_str}"] = (data, source)


# ==================== VALIDATED LIVE DATASTORE WRITERS ====================

def revenants_owns(profile: dict[str, Any], kind: str, item_id: str) -> bool:
    """Mirror of ProgressionSchema.Owns: a recorded level >= 0 is owned, -1 is locked, and an
    id with no recorded level is owned only if it is in the starter kit."""
    is_op = kind == "Operator"
    levels = profile.get("OperatorLevels" if is_op else "WeaponLevels")
    if not isinstance(levels, dict):
        return False
    level = levels.get(str(item_id))
    if level is None:
        return str(item_id) in (REVENANTS_STARTER_OPERATORS if is_op else REVENANTS_STARTER_WEAPONS)
    try:
        return float(level) >= 0
    except (TypeError, ValueError):
        return False


def revenants_weapon_legality(weapons_catalog: dict[str, Any] | None = None, source: str = "") -> dict[str, dict[str, Any]]:
    """{weapon id: {"Slot", "number"}} for weapons the game currently has enabled.

    Uses the live AuthoredWeaponConfigOverridesV1 payload when it was read live (it carries
    Enabled), otherwise the site's authored snapshot. "number" is the weapon's 1-based
    position in its slot's enabled list sorted by id, matching the game's catalog buckets.
    """
    slots: dict[str, list[str]] = {"Main": [], "Secondary": [], "Special": []}
    if source == "live" and isinstance(weapons_catalog, dict):
        for name, meta in weapons_catalog.items():
            if str(name).startswith("__") or not isinstance(meta, dict) or meta.get("Enabled") is False:
                continue
            slot = str(meta.get("Slot", ""))
            if slot in slots:
                slots[slot].append(str(name))
    else:
        rev = load_live_catalogs().get("revenants", {})
        for w in rev.get("weapons", []):
            if w.get("enabled", True) is not False and w.get("slot") in slots:
                slots[w["slot"]].append(str(w["name"]))
    out: dict[str, dict[str, Any]] = {}
    for slot, names in slots.items():
        for index, name in enumerate(sorted(set(names)), start=1):
            out[name] = {"Slot": slot, "number": index}
    return out


def save_revenants_player_edits(
    user_id: str | int,
    edits: dict[str, Any],
    operators_catalog: dict[str, Any],
    weapons_catalog: dict[str, Any],
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate legal targets and write Revenants profile & loadout edits back to PlayerDataStore."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("revenants")
    live, version, status = _get_datastore_entry_with_version(universe_id, "PlayerDataStore", uid_str, api_key)
    if live is None:
        return False, f"Could not load your live Revenants record before saving (HTTP {status}).", None

    updated = copy.deepcopy(live)

    # 1. Display Name
    if "displayName" in edits:
        clean_name, err = _clean_safe_text(edits["displayName"], 3, 20)
        if err:
            return False, f"Display Name: {err}", None
        updated["displayName"] = clean_name
        if isinstance(updated.get("PublicIdentity"), dict):
            updated["PublicIdentity"]["displayName"] = clean_name

    # 2. Country Flag
    if "flag" in edits:
        flag_val = str(edits["flag"]).strip().upper()
        allowed_flags = set(REVENANTS_LEGAL_FLAGS) | {str(live.get("flag", "UN")).upper()}
        if not re.fullmatch(r"[A-Z]{2}", flag_val) or flag_val not in allowed_flags:
            return False, "Country Flag must be a valid 2-letter legal code.", None
        updated["flag"] = flag_val

    # 3. Account & Audio Settings
    settings = updated.setdefault("Settings", {})
    acct = settings.setdefault("account", {})
    audio = settings.setdefault("audio", {})

    if "profileMood" in edits:
        mood = str(edits["profileMood"]).strip().upper()
        legal_moods = set(REVENANTS_LEGAL_MOODS) | {str(acct.get("profileMood", "FOCUSED")).upper()}
        if mood not in legal_moods:
            return False, f"Illegal profile mood target: {mood}.", None
        acct["profileMood"] = mood

    if "themePreset" in edits:
        theme = str(edits["themePreset"]).strip().upper()
        legal_themes = set(REVENANTS_LEGAL_THEMES) | {str(acct.get("themePreset", "CLASSIC")).upper()}
        if theme not in legal_themes:
            return False, f"Illegal theme preset target: {theme}.", None
        acct["themePreset"] = theme

    if "playerNameColor" in edits:
        color = str(edits["playerNameColor"]).strip().upper()
        if not re.fullmatch(r"#[0-9A-F]{6}", color):
            return False, "Name color must be a valid #RRGGBB hex color.", None
        acct["playerNameColor"] = color

    for bool_field in (
        "allowClanInvites", "allowSquadInvites", "showCountryFlag",
        "showOnlineStatus", "showTitle", "streamSafeMode",
        "reducedMotion", "highContrast", "inboxPopups",
    ):
        if bool_field in edits:
            acct[bool_field] = bool(edits[bool_field])

    for vol_field in ("masterVolume", "musicVolume", "uiVolume"):
        if vol_field in edits:
            audio[vol_field] = max(0, min(100, int(edits[vol_field])))

    # 4. Loadout edits: "loadout_edit" (one) or "loadout_edits" (several, written together so
    #    gear can move between loadouts in one save). Only owned, enabled gear is accepted.
    lo_edits = []
    if isinstance(edits.get("loadout_edit"), dict):
        lo_edits.append(edits["loadout_edit"])
    if isinstance(edits.get("loadout_edits"), list):
        lo_edits.extend(le for le in edits["loadout_edits"] if isinstance(le, dict))
    if lo_edits:
        loadouts = updated.get("PlayerLoadouts")
        unlocked_slots = int(updated.get("LoadoutsUnlocked", len(loadouts) if isinstance(loadouts, list) else 0))
        ops_list = operators_catalog.get("operators", []) if isinstance(operators_catalog, dict) else []
        ops_by_id = {str(o.get("id")): o for o in ops_list if isinstance(o, dict) and o.get("id") is not None}
        # weapons_catalog here is revenants_weapon_legality(): enabled weapons with slot and number.
        legal = weapons_catalog if isinstance(weapons_catalog, dict) else {}
        usable = min(len(loadouts), unlocked_slots) if isinstance(loadouts, list) else 0

        for le in lo_edits:
            slot_idx = int(le.get("slot_index", -1))
            if slot_idx < 0 or slot_idx >= usable:
                return False, "Selected loadout slot is locked or invalid.", None
            target_lo = loadouts[slot_idx]
            if not isinstance(target_lo, dict):
                target_lo = loadouts[slot_idx] = {}
            if "DisplayName" in le:
                lo_name, err = _clean_safe_text(le["DisplayName"], 1, 24)
                if err:
                    return False, f"Loadout {slot_idx + 1} name: {err}", None
                target_lo["DisplayName"] = lo_name

            if le.get("operator_id") is not None:
                op_id = str(le["operator_id"])
                if op_id not in ops_by_id:
                    return False, f"Operator #{op_id} is not in the current operator catalog.", None
                if not revenants_owns(updated, "Operator", op_id):
                    return False, f"{ops_by_id[op_id].get('titleName') or 'That operator'} is not unlocked on your account.", None
                op_meta = ops_by_id[op_id]
                op_ref: dict[str, Any] = {
                    "category": "Operator",
                    "id": op_id,
                    "number": int(op_meta.get("number") or (int(op_id) if op_id.isdigit() else 1)),
                }
                if op_meta.get("titleName"):
                    op_ref["TitleName"] = str(op_meta["titleName"])
                target_lo["Operator"] = op_ref

            for slot_key, cat in (("Main", "Main"), ("Secondary", "Secondary"), ("Special1", "Special"), ("Special2", "Special")):
                if le.get(slot_key):
                    w_name = str(le[slot_key])
                    meta = legal.get(w_name)
                    if not meta or meta.get("Slot") != cat:
                        return False, f"'{w_name}' is not an enabled {cat} weapon in the game right now.", None
                    if not revenants_owns(updated, "Weapon", w_name):
                        return False, f"'{w_name}' is not unlocked on your account.", None
                    target_lo[slot_key] = {"category": cat, "id": w_name, "number": int(meta["number"])}

            sp1 = (target_lo.get("Special1") or {}).get("id")
            sp2 = (target_lo.get("Special2") or {}).get("id")
            if sp1 and sp2 and sp1 == sp2:
                return False, f"Loadout {slot_idx + 1}: Special 1 and Special 2 must be different.", None

        # The game never lets one operator or weapon sit in two loadouts at once.
        seen: dict[tuple[str, str], int] = {}
        for idx in range(usable):
            lo = loadouts[idx] if isinstance(loadouts[idx], dict) else {}
            for slot_key in REVENANTS_LOADOUT_SLOTS:
                ref = lo.get(slot_key)
                if not isinstance(ref, dict) or ref.get("category") in (None, "Empty") or not ref.get("id"):
                    continue
                k = (str(ref["category"]), str(ref["id"]))
                if k in seen and seen[k] != idx:
                    name = ref.get("TitleName") or ref["id"]
                    return False, f"{name} can't be in Loadout {seen[k] + 1} and Loadout {idx + 1} at the same time.", None
                seen.setdefault(k, idx)

    if isinstance(updated.get("__revision"), int):
        updated["__revision"] = updated["__revision"] + 1

    ok, msg = _set_datastore_entry(
        universe_id, "PlayerDataStore", uid_str, updated, api_key, match_version=version
    )
    if ok:
        fetch_player_profile.clear()
        _update_session_cache("revenants", uid_str, updated, "live")
        return True, msg, updated
    return False, msg, None


def save_heist_player_edits(
    user_id: str | int,
    edits: dict[str, Any],
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate legal targets and write Heist City profile edits back to PlayerProgress_v1."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("heist_city")
    entry_key = f"u{uid_str}"
    live, version, status = _get_datastore_entry_with_version(universe_id, "PlayerProgress_v1", entry_key, api_key)
    if live is None:
        return False, f"Could not load your live Heist City record before saving (HTTP {status}).", None

    updated = copy.deepcopy(live)
    prof = updated.setdefault("profile", {})
    ident = prof.setdefault("identity", {})
    settings = prof.setdefault("settings", {})
    vehicles = prof.setdefault("vehicles", {})

    # 1. Alias (0-20 safe chars)
    if "alias" in edits:
        raw_alias = str(edits["alias"]).strip()
        if raw_alias == "":
            ident["alias"] = ""
        else:
            clean_alias, err = _clean_safe_text(raw_alias, 2, 20)
            if err:
                return False, f"Street Alias: {err}", None
            ident["alias"] = clean_alias

    # 2. Identity Accent
    if "accent" in edits:
        accent = str(edits["accent"]).strip().lower()
        legal_accents = set(HEIST_LEGAL_ACCENTS) | {str(ident.get("accent", "gold")).lower()}
        if accent not in legal_accents:
            return False, f"Illegal accent target: {accent}.", None
        ident["accent"] = accent

    # 3. Active Gang
    if "activeGang" in edits:
        gang = str(edits["activeGang"]).strip().upper()
        if gang not in HEIST_LEGAL_GANGS:
            return False, f"Illegal gang target: {gang}. Must be one of {', '.join(HEIST_LEGAL_GANGS)}.", None
        updated["activeGang"] = gang

    # 4. Active Vehicle (must be owned & not impounded)
    if "activeVehicleId" in edits and edits["activeVehicleId"]:
        target_vid = str(edits["activeVehicleId"])
        owned_list = vehicles.get("owned", []) if isinstance(vehicles.get("owned"), list) else []
        valid_ids = {
            str(v.get("id")) for v in owned_list
            if isinstance(v, dict) and v.get("id") and not v.get("impounded", False)
        }
        if target_vid not in valid_ids:
            return False, "Selected vehicle is not owned by your account or is currently impounded.", None
        vehicles["activeVehicleId"] = target_vid

    # 5. Settings
    if "effectsVolume" in edits:
        settings["effectsVolume"] = max(0, min(100, int(edits["effectsVolume"])))
    if "drivingMouseSensitivity" in edits:
        settings["drivingMouseSensitivity"] = max(20, min(200, int(edits["drivingMouseSensitivity"])))
    for gfx_key in ("graphicsBloom", "graphicsOutlines", "graphicsLighting", "graphicsDepthOfField"):
        if gfx_key in edits:
            settings[gfx_key] = bool(edits[gfx_key])

    if isinstance(updated.get("__revision"), int):
        updated["__revision"] = updated["__revision"] + 1

    ok, msg = _set_datastore_entry(
        universe_id, "PlayerProgress_v1", entry_key, updated, api_key, match_version=version
    )
    if ok:
        fetch_heist_player_profile.clear()
        _update_session_cache("heist_city", uid_str, updated, "live")
        return True, msg, updated
    return False, msg, None


def save_aura_player_edits(
    user_id: str | int,
    profile_edits: dict[str, Any],
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate legal targets and save Aura! TCG profile edits to AuraPlayerProfile_v1."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("aura_tcg")
    entry_key = f"u{uid_str}"

    live, version, status = _get_datastore_entry_with_version(
        universe_id, "AuraPlayerProfile_v1", entry_key, api_key
    )
    if live is None and status not in (404,):
        return False, f"Could not load your live Aura! TCG profile (HTTP {status}).", None

    updated = copy.deepcopy(live) if isinstance(live, dict) else {
        "onboarded": True,
        "displayName": "Duelist",
        "slang": False,
        "simpleTurns": True,
    }

    if "displayName" in profile_edits:
        clean_name, err = _clean_safe_text(profile_edits["displayName"], 3, 20)
        if err:
            return False, f"Display Name: {err}", None
        updated["displayName"] = clean_name
    if "simpleTurns" in profile_edits:
        updated["simpleTurns"] = bool(profile_edits["simpleTurns"])
    if "slang" in profile_edits:
        updated["slang"] = bool(profile_edits["slang"])
    updated["onboarded"] = True

    ok, msg = _set_datastore_entry(
        universe_id, "AuraPlayerProfile_v1", entry_key, updated, api_key, match_version=version
    )
    if ok:
        fetch_aura_player_profile.clear()
        bundle, _ = get_cached_game_profile("aura_tcg", uid_str, force_refresh=False)
        new_bundle = copy.deepcopy(bundle) if isinstance(bundle, dict) else {}
        new_bundle["profile"] = updated
        _update_session_cache("aura_tcg", uid_str, new_bundle, "live")
        return True, msg, new_bundle
    return False, msg, None


def save_aura_player_deck(
    user_id: str | int,
    deck_name: str,
    cards_map: dict[str, int],
    valid_card_ids: set[str],
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate deck legality (owned cards + 40-200 size + max 4 copies) and save to AuraDecks_v1."""
    uid_str = str(user_id).strip()
    clean_name, err = _clean_safe_text(deck_name, 1, 32)
    if err or not clean_name:
        return False, f"Deck Name: {err}", None

    universe_id, api_key = _get_game_cloud_config("aura_tcg")
    entry_key = f"u{uid_str}"

    collection, _, col_status = _get_datastore_entry_with_version(
        universe_id, "AuraCollection_v1", entry_key, api_key
    )
    owned_cards = (collection or {}).get("cards", {}) if isinstance(collection, dict) else {}
    if collection is None and col_status not in (404,):
        return False, f"Could not verify your owned Aura! TCG collection (HTTP {col_status}).", None

    clean_cards: dict[str, int] = {}
    total_cards = 0
    for cid, raw_cnt in cards_map.items():
        if cid not in valid_card_ids:
            return False, f"Unknown card ID '{cid}' is not in the Aura! TCG database.", None
        cnt = int(raw_cnt)
        if cnt <= 0:
            continue
        if cid not in AURA_BASIC_LANDS:
            if cnt > 4:
                return False, f"Card '{cid}' exceeds the legal 4-copy limit.", None
            owned_cnt = int(owned_cards.get(cid, 0))
            if cnt > owned_cnt:
                return False, f"Card '{cid}' requires {cnt} copies, but you own {owned_cnt} in Roblox.", None
        clean_cards[cid] = cnt
        total_cards += cnt

    if total_cards < 40 or total_cards > 200:
        return False, f"Aura! TCG decks must have 40 to 200 cards (yours has {total_cards}).", None

    live_decks, version, d_status = _get_datastore_entry_with_version(
        universe_id, "AuraDecks_v1", entry_key, api_key
    )
    if live_decks is None and d_status not in (404,):
        return False, f"Could not load your saved Aura! TCG decks (HTTP {d_status}).", None

    updated_decks = copy.deepcopy(live_decks) if isinstance(live_decks, dict) else {}
    updated_decks[clean_name] = {
        "name": clean_name,
        "cards": clean_cards,
        "legal": True,
    }

    ok, msg = _set_datastore_entry(
        universe_id, "AuraDecks_v1", entry_key, updated_decks, api_key, match_version=version
    )
    if ok:
        fetch_aura_player_profile.clear()
        bundle, _ = get_cached_game_profile("aura_tcg", uid_str, force_refresh=False)
        new_bundle = copy.deepcopy(bundle) if isinstance(bundle, dict) else {}
        new_bundle["decks"] = updated_decks
        _update_session_cache("aura_tcg", uid_str, new_bundle, "live")
        return True, msg, new_bundle
    return False, msg, None


def save_myth_player_edits(
    user_id: str | int,
    look_edits: dict[str, Any],
    settings_edits: dict[str, Any] | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate strictly against ProfileOptions unlock rules & owned cards, then save to MythPlayer_v1."""
    uid_str = str(user_id).strip()
    universe_id, api_key = _get_game_cloud_config("myth_tcg")
    entry_key = f"u{uid_str}"

    live, version, status = _get_datastore_entry_with_version(
        universe_id, "MythPlayer_v1", entry_key, api_key
    )
    if live is None:
        return False, f"Could not load your live Myths & Legends profile before saving (HTTP {status}).", None

    updated = copy.deepcopy(live)
    stats = updated.get("stats", {}) if isinstance(updated.get("stats"), dict) else {}
    civ_cards = updated.get("civCards", {}) if isinstance(updated.get("civCards"), dict) else {}
    look = updated.setdefault("look", {})

    def _check_unlocked(catalog: list[dict[str, Any]], target_id: str, label: str) -> str | None:
        opt = next((o for o in catalog if o["id"] == target_id), None)
        if opt is None:
            return f"Unknown {label} target '{target_id}'."
        if not myth_unlocked(opt, stats):
            return f"{label} '{opt.get('name', opt.get('text', target_id))}' is still locked ({myth_need_text(opt)})."
        return None

    for field, catalog, label in (
        ("title", MYTH_TITLES, "Title"),
        ("banner", MYTH_BANNERS, "Banner"),
        ("frame", MYTH_FRAMES, "Frame"),
        ("motto", MYTH_MOTTOS, "Motto"),
        ("nameColor", MYTH_NAME_COLORS, "Name Color"),
    ):
        if field in look_edits and look_edits[field]:
            val = str(look_edits[field])
            err = _check_unlocked(catalog, val, label)
            if err:
                return False, err, None
            look[field] = val

    if "element" in look_edits and look_edits["element"]:
        elem = str(look_edits["element"])
        if elem not in MYTH_ELEMENTS:
            return False, f"Illegal element target: {elem}.", None
        look["element"] = elem

    if "emblem" in look_edits:
        emblem = look_edits["emblem"]
        if not emblem:
            look.pop("emblem", None)
        else:
            emb_id = str(emblem)
            if int(civ_cards.get(emb_id, 0)) <= 0:
                return False, f"Emblem card '{emb_id}' is not owned in your Civilizaciones collection.", None
            look["emblem"] = emb_id

    if "showcase" in look_edits and isinstance(look_edits["showcase"], list):
        clean_showcase: list[Any] = []
        for slot_val in look_edits["showcase"][:3]:
            if not slot_val:
                clean_showcase.append(False)
            else:
                cid = str(slot_val)
                if int(civ_cards.get(cid, 0)) <= 0:
                    return False, f"Showcase card '{cid}' is not owned in your collection.", None
                clean_showcase.append(cid)
        while len(clean_showcase) < 3:
            clean_showcase.append(False)
        look["showcase"] = clean_showcase

    if isinstance(settings_edits, dict):
        s_obj = updated.setdefault("settings", {"sfx": 1.0, "music": 0.7, "muted": False})
        if "sfx" in settings_edits:
            s_obj["sfx"] = round(max(0.0, min(1.0, float(settings_edits["sfx"]))), 2)
        if "music" in settings_edits:
            s_obj["music"] = round(max(0.0, min(1.0, float(settings_edits["music"]))), 2)
        if "muted" in settings_edits:
            s_obj["muted"] = bool(settings_edits["muted"])

    ok, msg = _set_datastore_entry(
        universe_id, "MythPlayer_v1", entry_key, updated, api_key, match_version=version
    )
    if ok:
        fetch_myth_player_profile.clear()
        _update_session_cache("myth_tcg", uid_str, updated, "live")
        return True, msg, updated
    return False, msg, None
