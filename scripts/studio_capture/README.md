# Studio catalog capture

Photographs catalog assets straight from Roblox Studio and turns them into transparent WebP
images for the site (`kessoku_site/asset_picker.py`):

- Revenants weapons and operator rigs -> `static/catalog/revenants/{weapons,operators}/`
- Heist City weapons and catalog vehicles -> `static/catalog/heist_city/{weapons,vehicles}/`

Each folder has an `index.json` mapping catalog names (operator numbers, vehicle `HC_###` ids)
to files. Streamlit serves `static/` at `app/static/`.

## How it works

- `stage.luau` builds a temporary photo stage far from the map: an unlit backdrop, a
  key/fill/rim/kicker spotlight rig, and a camera that frames each model (longest axis
  horizontal for weapons, three-quarter front view for rigs, front three-quarter from slightly
above for vehicles). Bloom, depth of field and
  atmosphere haze are switched off while it runs and everything is restored afterwards.
- Each item is held on a white and then a black backdrop. `matte.py` recovers a clean alpha
  channel from that pair (difference matting), so edges, glass and thin parts cut out cleanly.
- `wincap.py` grabs the Studio window with `PrintWindow`, so Studio can sit behind other
  windows, but it must not be minimised and nobody should click in its viewport during a run.

## Running a capture

Open the game's place in Studio (Edit mode), then with the Roblox Studio MCP. Every
`capture_catalog.py` command takes `--game revenants` (default) or `--game heist_city`:

1. Install the stage: run the contents of `stage.luau` with `execute_luau`.
2. Get the item list: `py -3 scripts/studio_capture/capture_catalog.py items ["Name,Name"]`.
3. Start the watcher: `py -3 -u scripts/studio_capture/capture_catalog.py watch` (background) and wait for its `ready` line.
4. Start the run: `execute_luau` with `return _G.KessokuStage("run", ITEMS, {holdW = 1.5, holdB = 1.0})`.
   For big batches of vehicles, first set `_G.KessokuStageLib.preload = function() end`:
   `ContentProvider:PreloadAsync` can hang for minutes on large models.
5. When the watcher prints `done`, write the images:
   `py -3 scripts/studio_capture/capture_catalog.py process ["Name,Name"]`.

Pass the same comma-separated names to `items` and `process` to reshoot only some items.
Per-item camera fixes (flip side, roll, upright view, visible-only bounds, explicit size for
SpecialMesh parts, fill) live in `REVENANTS_OVERRIDES` / `HEIST_OVERRIDES` in
`capture_catalog.py`.
