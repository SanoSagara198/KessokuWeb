"""Build web-sized Myths & Legends card art and frames for static serving.

Writes ``static/myths/art/<art file stem>.jpg`` (960px wide) for every card with art,
and copies the civilization frames to ``static/myths/frames/``. Streamlit serves
./static at ``/app/static/``, so cards reference these by URL: browsers download
and cache them and the server keeps no image data in memory.

    py -3 scripts/build_myth_art.py            # build missing or outdated files
    py -3 scripts/build_myth_art.py --force    # rebuild everything
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "kessoku_site" / "myth_tcg_data" / "static"
OUT = ROOT / "static" / "myths"
WIDTH = 960
QUALITY = 80


def _stale(src: Path, dest: Path, force: bool) -> bool:
    return force or not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    data = json.loads((ROOT / "kessoku_site" / "myth_tcg_data" / "cards.json").read_text(encoding="utf-8"))
    cards = data if isinstance(data, list) else data.get("cards", [])
    art_files = sorted({c["art_file"] for c in cards if c.get("art_file")})
    built = 0
    for name in art_files:
        src = SRC / "card-art" / name
        if not src.is_file():
            continue
        dest = OUT / "art" / f"{Path(name).stem}.jpg"
        if _stale(src, dest, args.force):
            with Image.open(src) as im:
                im = im.convert("RGB")
                if im.width > WIDTH:
                    im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
                dest.parent.mkdir(parents=True, exist_ok=True)
                im.save(dest, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            built += 1
    for frame in (SRC / "card-frames" / "png").glob("*.png"):
        dest = OUT / "frames" / frame.name
        if _stale(frame, dest, args.force):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(frame, dest)
    files = list((OUT / "art").glob("*.jpg"))
    print(f"built {built}; {len(files)} art files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
