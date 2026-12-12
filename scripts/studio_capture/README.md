# Studio catalog capture

Photographs Revenants weapons and operator rigs straight from Roblox Studio and turns them
into transparent WebP images for the site's image pickers (`kessoku_site/asset_picker.py`).
Output goes to `static/catalog/revenants/{weapons,operators}/` with an `index.json` that maps
catalog names (and operator numbers) to files. Streamlit serves `static/` at `/app/static/`.

## How it works

- `stage.luau` builds a temporary photo stage far from the map: an unlit backdrop, a
  key/fill/rim/kicker spotlight rig, and a camera that frames each model (longest axis
  horizontal for weapons, three-quarter front view for rigs). Bloom, depth of field and
  atmosphere haze are switched off while it runs and everything is restored afterwards.
- Each item is held on a white and then a black backdrop. `matte.py` recovers a clean alpha
  channel from that pair (difference matting), so edges, glass and thin parts cut out cleanly.
- `wincap.py` grabs the Studio window with `PrintWindow`, so Studio can sit behind other
  windows, but it must not be minimised and nobody should click in its viewport during a run.

## Running a capture

Open the REVENANTS place in Studio (Edit mode), then with the Roblox Studio MCP:

1. Install the stage: run the contents of `stage.luau` with `execute_luau`.
2. Get the item list: `py -3 scripts/studio_capture/capture_catalog.py items ["Name,Name"]`.
3. Start the watcher: `py -3 -u scripts/studio_capture/capture_catalog.py watch` (background) and wait for its `ready` line.
4. Start the run: `execute_luau` with `task.wait(3) return _G.KessokuStage("run", ITEMS, {holdW = 1.5, holdB = 1.0})`.
5. When the watcher prints `done`, write the images:
   `py -3 scripts/studio_capture/capture_catalog.py process ["Name,Name"]`.

Pass the same comma-separated names to `items` and `process` to reshoot only some items.
Per-item camera fixes (flip side, upright view, visible-only bounds, explicit size for
SpecialMesh parts) live in `OVERRIDES` in `capture_catalog.py`.
