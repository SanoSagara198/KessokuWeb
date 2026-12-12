"""Build the small icons used by the multi-select filter buttons (kessoku_site/icon_filter.py).

Sources are the game art already bundled with the site; output goes to static/filters,
which Streamlit serves at app/static/filters. Re-run after changing any source icon:

    py -3 scripts/build_filter_icons.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
AURA = ROOT / "kessoku_site" / "aura_tcg_data" / "static"
MYTH = ROOT / "kessoku_site" / "myth_tcg_data" / "static"
OUT = ROOT / "static" / "filters"
SIZE = 96


def _save(im: Image.Image, game: str, name: str) -> None:
    dest = OUT / game / f"{name}.webp"
    dest.parent.mkdir(parents=True, exist_ok=True)
    im = im.convert("RGBA")
    im.thumbnail((SIZE, SIZE), Image.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    canvas.save(dest, "WEBP", quality=90, method=6)


def _circle(im: Image.Image, box: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Crop to a square (or box) and mask it to a circle with a thin light ring."""
    im = im.convert("RGBA")
    if box:
        im = im.crop(box)
    side = min(im.size)
    left, top = (im.width - side) // 2, (im.height - side) // 2
    im = im.crop((left, top, left + side, top + side)).resize((256, 256), Image.LANCZOS)
    mask = Image.new("L", (256, 256), 0)
    ImageDraw.Draw(mask).ellipse((4, 4, 252, 252), fill=255)
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    ImageDraw.Draw(out).ellipse((4, 4, 252, 252), outline=(245, 243, 238, 200), width=6)
    return out


def _multicolor() -> Image.Image:
    colors = ["#f5e6a8", "#2563eb", "#5b21b6", "#dc2626", "#16a34a"]
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for n, c in enumerate(colors):
        d.pieslice((8, 8, 248, 248), -90 + n * 72, -90 + (n + 1) * 72, fill=c)
    d.ellipse((8, 8, 248, 248), outline=(245, 243, 238, 220), width=8)
    return im


def build_aura() -> None:
    icons = AURA / "icons"
    for set_name in ("Alpha", "Beta", "Delta"):
        _save(Image.open(icons / f"set_{set_name}_rare.png"), "aura", f"set-{set_name.lower()}")
    _save(_circle(Image.open(AURA / "lands" / "sunfield_v1.jpg")), "aura", "set-core")
    for rarity in ("common", "uncommon", "rare"):
        _save(Image.open(icons / f"set_Delta_{rarity}.png"), "aura", f"rarity-{rarity}")
    for sym, name in (("W", "white"), ("U", "blue"), ("B", "black"), ("R", "red"), ("G", "green")):
        _save(Image.open(icons / f"sigil_{sym}.png"), "aura", f"color-{name}")
    _save(_multicolor(), "aura", "color-multicolor")
    _save(Image.open(icons / "sigil_generic.png"), "aura", "color-artifact")
    _save(_circle(Image.open(AURA / "lands" / "wildgrove_v1.jpg")), "aura", "color-land")


def build_myth() -> None:
    for png in sorted((MYTH / "element-icons" / "png").glob("*.png")):
        _save(Image.open(png), "myth", f"element-{png.stem.lower()}")
    for png in sorted((MYTH / "packs" / "civ" / "png").glob("*.png")):
        pack = Image.open(png)
        # The civilization emblem sits in the middle of the pack art.
        w, h = pack.size
        box = (int(w * 0.14), int(h * 0.22), int(w * 0.86), int(h * 0.22) + int(w * 0.72))
        _save(_circle(pack, box), "myth", f"civ-{png.stem.lower()}")


if __name__ == "__main__":
    build_aura()
    build_myth()
    files = sorted(OUT.rglob("*.webp"))
    print(f"{len(files)} icons, {sum(f.stat().st_size for f in files) // 1024} KB in {OUT.relative_to(ROOT)}")
