"""Build web-sized high-res Aura card art from the game project's originals.

Writes one JPG per card to ``static/aura/art/<card id>.jpg``. Streamlit serves that
folder at ``/app/static/aura/art/`` (``enableStaticServing``), so browsers fetch
and cache the files and the server keeps nothing in memory.

For each card the script looks for the original in ``AuraMTG/assets`` and keeps it
only if it is the same picture as the site's current art (a small thumbnail
comparison). Cards without a matching original get their current site art, so
every card has a file.

    py -3 scripts/build_aura_art.py            # build missing or outdated files
    py -3 scripts/build_aura_art.py --force    # rebuild everything
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
GAME_ASSETS = ROOT.parent / "AuraMTG" / "assets"
SITE_ART = ROOT / "kessoku_site" / "aura_tcg_data" / "static"
OUT = ROOT / "static" / "aura" / "art"
WIDTH = 720
QUALITY = 80
MAX_DIFF = 6.0  # mean grey-level difference on a 64x86 thumbnail; same picture scores under 1

# Originals chosen on purpose although they differ from the site's earlier art.
OVERRIDES = {"A001": "gilded_scarab_art.png"}

# Game land art still uses the region names.
LAND_FILE = {"W": "sunfield", "U": "tidepool", "B": "gloomfen", "R": "cinderpeak", "G": "wildgrove"}

sys.path.insert(0, str(ROOT))


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def site_source(row) -> Path | None:
    """The file the site shows today (mirrors aura_tcg.card_art's lookup)."""
    from kessoku_site.aura_tcg import BASIC_ART_NAME

    if bool(row.get("basic", False)):
        set_name = str(row.get("set", "")).lower()
        folder = f"lands/{set_name}" if set_name in {"beta", "delta"} else "lands"
        name = BASIC_ART_NAME.get(str(row.get("produces", "")), str(row["name"]).lower())
        path = SITE_ART / folder / f"{name}_v{int(row.get('variant', 1) or 1)}.jpg"
        return path if path.is_file() else None
    card_id, slug = str(row["id"]), _slug(str(row["name"]))
    for rel in (f"card-art/{card_id}.jpg", f"card-art/{card_id}.png", f"card-art/{slug}.jpg"):
        if (SITE_ART / rel).is_file():
            return SITE_ART / rel
    return None


def game_candidates(row) -> list[Path]:
    card_id = str(row["id"])
    set_name = str(row.get("set", "")).lower()
    if bool(row.get("basic", False)):
        folder = GAME_ASSETS / "lands" / (set_name if set_name in {"beta", "delta"} else "")
        return [folder / f"{LAND_FILE[str(row['produces'])]}_v{int(row.get('variant', 1) or 1)}.jpg"]
    paths = [GAME_ASSETS / sub / f"{card_id}.{ext}" for sub in ("cards", "rares") for ext in ("jpg", "png")]
    paths += sorted((GAME_ASSETS / "card_art").glob(f"*/{card_id}-*.png"))
    paths += sorted(GAME_ASSETS.glob(f"{card_id}-*.png"), reverse=True)  # e.g. A035-...-v2 before A035-...
    paths.append(GAME_ASSETS / "lands" / "nonbasic" / set_name / f"{_slug(str(row['name']))}.jpg")
    return [p for p in paths if p.is_file()]


def _thumb(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("L").resize((64, 86))


def pick_source(row) -> tuple[Path | None, str]:
    override = OVERRIDES.get(str(row["id"]))
    if override and (GAME_ASSETS / override).is_file():
        return GAME_ASSETS / override, "original"
    current = site_source(row)
    if current is None:
        return None, "no art"
    ref = _thumb(current)
    best, best_diff = None, MAX_DIFF
    for cand in game_candidates(row):
        diff = ImageStat.Stat(ImageChops.difference(ref, _thumb(cand))).mean[0]
        if diff < best_diff:
            best, best_diff = cand, diff
    if best is None:
        return current, "site art (no matching original)"
    return best, "original"


def write_jpg(src: Path, dest: Path) -> None:
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > WIDTH:
            im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=QUALITY, optimize=True, progressive=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="rebuild every file")
    args = parser.parse_args()

    from kessoku_site.aura_tcg import load_cards

    df = load_cards()
    counts: dict[str, int] = {}
    fallbacks: list[str] = []
    for _, row in df.iterrows():
        src, kind = pick_source(row)
        counts[kind] = counts.get(kind, 0) + 1
        if src is None:
            continue
        if kind != "original":
            fallbacks.append(str(row["id"]))
        dest = OUT / f"{row['id']}.jpg"
        if args.force or not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
            write_jpg(src, dest)
    size = sum(p.stat().st_size for p in OUT.glob("*.jpg"))
    print(counts, f"{len(list(OUT.glob('*.jpg')))} files, {size / 1e6:.1f} MB")
    if fallbacks:
        print("site art used for:", ", ".join(fallbacks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
