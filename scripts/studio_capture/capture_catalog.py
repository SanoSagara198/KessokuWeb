"""Batch-photograph catalog assets (weapons, operators, vehicles) from Roblox Studio.

Workflow (Studio open on the game's place, Edit mode, nobody touching it). Every command
takes an optional `--game revenants|heist_city` (default revenants):

  1. py -3 capture_catalog.py items            -> prints the Lua ITEMS table for stage.luau
  2. py -3 capture_catalog.py watch            -> start in the background before step 3
  3. execute_luau: _G.KessokuStage("run", ITEMS, {holdW = 1.3, holdB = 0.9})
  4. py -3 capture_catalog.py process          -> writes transparent WebP files + index

The stage shows a magenta card, then each item on a white then a black backdrop, then a
magenta card. `watch` keeps the last frame of every white/black hold and stops at the
closing magenta card; `process` pairs them up in item order and computes the alpha.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import matte  # noqa: E402
import wincap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "kessoku_site" / "data" / "live_catalogs.json"
RAW = Path(__file__).parent / "_raw"

# Studio window title fragment and output folder per game.
GAMES = {
    "revenants": {"window": "REVENANTS", "out": ROOT / "static" / "catalog" / "revenants"},
    "heist_city": {"window": "HeistCity", "out": ROOT / "static" / "catalog" / "heist_city"},
}
GAME = "revenants"
if "--game" in sys.argv:
    _i = sys.argv.index("--game")
    GAME = sys.argv[_i + 1]
    del sys.argv[_i : _i + 2]
OUT = GAMES[GAME]["out"]
WINDOW = GAMES[GAME]["window"]
GROUPS = {"weapon": "weapons", "operator": "operators", "vehicle": "vehicles"}

# Per-item camera tweaks found while reviewing the contact sheet, per game.
HEIST_OVERRIDES: dict[str, dict] = {
    "1911": {"roll": 180, "flip": True},  # authored upside down, like the Revenants copy
    "P08": {"roll": 180, "flip": True},
    "Gas Grenade": {"flip": True},  # label text read mirrored from the default side
    "Turret": {"upright": True},  # side view instead of top-down
    "Railgun": {"fit": "visible"},  # invisible emitter parts made it shoot from above
    "HC_001": {"fill": 0.62},  # tall roof antenna: leave headroom so it is not cropped
}
REVENANTS_OVERRIDES: dict[str, dict] = {
    "Gas Grenade": {"flip": True},  # label text read mirrored from the default side
    "Claymore": {"flip": True},  # show the front face
    "Turret": {"upright": True},  # side view instead of top-down
    "AspisShield": {"flip": True, "roll": -90},  # face (not the grips), lambda pointing up
    # Authored upside down: roll upright, then view the other side so the muzzle points right.
    "1911": {"roll": 180, "flip": True},
    "P08": {"roll": 180, "flip": True},
    "Shield": {"upright": True, "yaw": 24, "tilt": -6},  # riot shield stands upright
    "Python .357": {"fit": "visible"},  # invisible helper parts inflate the bounds
    # Headgear meshes reach past the rig's bounding box; frame them taller.
    "Aztec": {"extent": [4.3, 6.4, 1.4]},
    "Samurai": {"extent": [4.4, 6.6, 1.3]},
    "Legion Shield": {"extent": [2.9, 4.7, 0.8], "upright": True, "yaw": 22, "tilt": -6},  # FileMesh scale is not in Part.Size
}


def slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "item"


def items() -> list[dict]:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    if GAME == "heist_city":
        hc = data["heist_city"]
        out = [{"kind": "weapon", "name": w["id"], "folder": "ReplicatedStorage.Assets.WeaponModels"} for w in hc["weapons"]]
        out += [{"kind": "vehicle", "name": v["id"], "folder": "ServerStorage.Vehicles"} for v in hc["vehicles"]]
        # Non-catalog cars in ServerStorage.Vehicles (starter cars etc.) that players can own;
        # keyed by model name so the Companion garage can show them.
        extra = json.loads((Path(__file__).parent / "heist_extra_vehicles.json").read_text(encoding="utf-8"))
        out += [{"kind": "vehicle", "name": n, "folder": "ServerStorage.Vehicles", "extra": True} for n in extra]
        overrides = HEIST_OVERRIDES
    else:
        rev = data["revenants"]
        out = [{"kind": "weapon", "name": w["name"]} for w in rev["weapons"]]
        out += [{"kind": "operator", "name": o["name"], "number": o["number"]} for o in rev["operators"]]
        overrides = REVENANTS_OVERRIDES
    for it in out:
        it.update(overrides.get(it["name"], {}))
    if len(sys.argv) > 2:  # optional subset: names separated by commas, or @extra / @catalog
        if sys.argv[2] == "@extra":
            out = [it for it in out if it.get("extra")]
        elif sys.argv[2] == "@catalog":
            out = [it for it in out if not it.get("extra")]
        else:
            wanted = {n.strip() for n in sys.argv[2].split(",")}
            out = [it for it in out if it["name"] in wanted]
    return out


def lua_items(lst: list[dict]) -> str:
    def val(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return repr(v)
        if isinstance(v, (list, tuple)):
            return "{" + ", ".join(val(x) for x in v) + "}"
        return json.dumps(v)

    rows = ["{" + ", ".join(f"{k} = {val(v)}" for k, v in it.items()) + "}" for it in lst]
    return "{\n" + ",\n".join(rows) + "\n}"


def watch(timeout: float = 900) -> None:
    RAW.mkdir(exist_ok=True)
    for f in RAW.glob("*.png"):
        f.unlink()
    hwnd = wincap.find_window(WINDOW)
    wincap.capture(hwnd)  # warm up before announcing readiness
    print("ready: start the Studio run now", flush=True)
    started = False
    seg_phase, seg_frame, seg_len = None, None, 0
    saved = 0
    t0 = time.time()
    while time.time() - t0 < timeout:
        win = wincap.capture(hwnd)
        ph = matte.backdrop_phase(win)
        if ph == "?":
            time.sleep(0.05)
            continue
        if ph != seg_phase:
            print(f"{time.time() - t0:6.2f}s {seg_phase}->{ph} (len {seg_len})", flush=True)
            if started and seg_phase in ("W", "B") and seg_len >= 2:
                seg_frame.crop(matte.subject_box(seg_frame.size)).save(RAW / f"{saved:04d}_{seg_phase}.png")
                saved += 1
            if ph == "M" and started and saved:
                print(f"done: {saved} frames")
                return
            if ph == "M":
                started = True
            seg_phase, seg_len = ph, 0
        seg_frame, seg_len = win, seg_len + 1
        time.sleep(0.05)
    print(f"timeout after {saved} frames")


def process() -> None:
    lst = items()
    frames = sorted(RAW.glob("*.png"))
    phases = [f.stem.split("_")[1] for f in frames]
    # Pair each white frame with the black one after it. A hold the watcher missed (e.g. a
    # subject covering the sampled corner) leaves a lone frame: skip that item, keep the rest.
    pairs: list[tuple[Path, Path] | None] = []
    k = 0
    while k < len(frames):
        if phases[k] == "W" and k + 1 < len(frames) and phases[k + 1] == "B":
            pairs.append((frames[k], frames[k + 1]))
            k += 2
        else:
            pairs.append(None)
            k += 1
    if len(pairs) != len(lst):
        raise SystemExit(f"frame sequence mismatch: {len(pairs)} holds for {len(lst)} items ({''.join(phases[:40])}...)")
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    for it, pair in zip(lst, pairs):
        if pair is None:
            print(f"{it['name']:<22} SKIPPED (frame missed; reshoot it)")
            continue
        w = Image.open(pair[0]).convert("RGB")
        b = Image.open(pair[1]).convert("RGB")
        img = matte.matte_crops(w, b)
        group = GROUPS[it["kind"]]
        dest = OUT / group / f"{slug(it['name'])}.webp"
        dest.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest, "WEBP", quality=90, method=4)
        index.setdefault(group, {})[it["name"]] = f"{group}/{dest.name}"
        if it.get("number") is not None:
            index.setdefault("operators_by_number", {})[str(it["number"])] = f"{group}/{dest.name}"
        print(f"{it['name']:<22} {img.size[0]}x{img.size[1]} {dest.stat().st_size // 1024} KB")
    index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def contact_sheet(path: str) -> None:
    files = sorted(OUT.glob("*/*.webp"))
    cell, cols = 220, 8
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (14, 17, 21, 255))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA")
        im.thumbnail((cell - 20, cell - 40))
        x, y = (i % cols) * cell, (i // cols) * cell
        sheet.alpha_composite(im, (x + (cell - im.width) // 2, y + (cell - 30 - im.height) // 2))
        from PIL import ImageDraw

        ImageDraw.Draw(sheet).text((x + 6, y + cell - 22), f.stem[:28], fill=(200, 200, 200, 255))
    sheet.convert("RGB").save(path)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "items":
        print(lua_items(items()))
    elif cmd == "watch":
        watch()
    elif cmd == "process":
        process()
    elif cmd == "sheet":
        contact_sheet(sys.argv[2])
