# Kessoku Games — Official Website & Roblox Web Companion

The official studio hub, interactive game catalogs, card viewers, and Roblox OAuth 2.0 Web Companion for **Kessoku Games** (`https://k-games.streamlit.app/`) — featuring **Revenants** (5v5 Tactical Shooter), **Heist City** (Open-World Action Sandbox), **Aura! TCG** (Comic Trading Card Game), and **Myths & Legends TCG** (Mythological Card Battler).

## Current experience

### Global presentation

- Premium editorial dark-mode design system
- Sticky glass Kessoku identity surface
- Native query-backed navigation using `st.pills`
- Responsive desktop, tablet, and phone layouts
- Keyboard-visible focus states and reduced-motion support
- Cinematic campaign heroes with deterministic procedural fallbacks
- Hero metadata rails and project-signature panels
- Scroll-progress indicator and restrained studio marquee
- Public roadmap and development-signal cards
- Expanded studio footer with truthful public status and crawlable internal links
- Per-route SEO metadata (`kessoku_site/seo.py`), Open Graph & Twitter cards, Schema.org JSON-LD (`Organization`, `WebSite`, `VideoGame`, `BreadcrumbList`), `static/sitemap.xml`, `static/llms.txt`, and `noindex` isolation for `pages/HeistCity_Operations.py`

### Revenants

- Detailed 5v5 Tactical Arena, Solo Bot Facility, and Zombie Descent dossiers
- Player fantasy, objective, public facts, and five-stage tactical loops
- Interactive tactical-profile radar
- Combat-pressure laboratory with threat intensity and squad posture
- Expandable combat-system descriptions
- Public server-authority topology
- Dedicated campaign-media slots for the project hero and both operations

### Heist City

- Detailed Criminal, Police, and Vigilante alignment dossiers
- Progression, methods, consequences, and five-stage role loops
- Two-dimensional predictive pursuit visualization
- Actual NewCity atlas with layer controls, junction navigation, pan and zoom
- Threat/evidence/mobility response-doctrine simulator
- Complete 24-skill Hacking, Combat, Driving, and Intelligence catalog
- Interactive progression sunburst and category dossiers
- Campaign-media slots for the project hero and all three alignments

### Studio

- Six operating principles
- Public server-authority topology
- Detailed package-responsibility catalog
- Truthful contact and media policy
- Dedicated studio-manifesto campaign slot

## Python stack

- Streamlit
- streamlit-extras
- streamlit-lottie
- Plotly
- Altair
- NetworkX
- Pandas
- NumPy
- Pillow
- Pydantic

Each library has a narrow responsibility. Primary navigation uses native Streamlit pills through a local compatibility surface that preserves the stable route API.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Validate the repository

```bash
python scripts/validate_site.py
```

The validator checks Python syntax, deprecated Streamlit width usage, dependency cleanup, required files, media-manifest integrity, WebP payload validity, and the 1.5 MB media budget.

## Deploy

Streamlit Community Cloud should use:

- Branch: `main` (completed, validated changes are pushed automatically per `AGENTS.md`)
- Entry point: `app.py`
- Python: `3.12`

For preview testing, deploy `agent/pro-design-v2` as a separate temporary app.

## Repository structure

```text
app.py
assets/
  signal.json
  media/
    manifest.json
kessoku_site/
  campaign.py
  components.py
  content.py
  editorial.py
  media.py
  models.py
  navigation.py
  polish.py
  theme.py
  visuals.py
scripts/
  validate_site.py
docs/
  IMAGE_ASSET_PROMPTS.md
  IMAGE_SHOT_LIST.md
  KESSOKU_WEBSITE_V2.md
  KESSOKU_WEBSITE_V2_1_FEATURES.md
  KESSOKU_WEBSITE_V2_3_EDITORIAL.md
  MEDIA_INTEGRATION.md
```

## Media behavior

Approved WebP files are loaded from `assets/media/`. The runtime also supports connector-safe Base64 representations and deterministic procedural fallback art. Missing or malformed media does not prevent the application from starting.

Use the exact filenames and placement rules in `assets/media/manifest.json`. Generation direction, continuity requirements, crops, and rejection criteria are documented in `docs/IMAGE_ASSET_PROMPTS.md` and `docs/IMAGE_SHOT_LIST.md`.

## Public-data policy

Charts and simulators communicate design intent. They are not live telemetry, player counts, balance guarantees, or release promises. Structural counts across Revenants, Heist City, Aura! TCG, and Myths & Legends are sourced directly from the published catalogs.

## Public-link policy

Do not publish invented Roblox, Discord, YouTube, press, playtest, or contact destinations. Canonical links should be added only after they are confirmed.

## NewCity atlas

The Heist City page embeds the actual NewCity geometry snapshot captured on 28 October 2026, replacing the synthetic Pydeck grid. `assets/maps/newcity.svg` preserves the source atlas geometry; `assets/maps/atlas.html` provides responsive Kessoku styling, layer toggles, junction selection, pan, zoom and keyboard navigation. `kessoku_site/city_atlas.py` caches and embeds the self-contained viewer without external requests.

The snapshot is a geometric projection. Mesh bounds do not establish triangle surfaces or collision, and optional planning reservations do not represent installed landmarks. It is not live gameplay telemetry. Source: HeistCity-CityPlanner `NewCity/docs/evidence/asbuilt_20261028/index.html`. Refresh the geometry from a new documented capture rather than editing roads in the website.

## Persistent sign-in (optional)

Without an `[auth]` block, sign-in lasts only for the open tab. To keep players signed in for 30 days:

1. In the Roblox Creator Dashboard, add `https://k-games.streamlit.app/oauth2callback` to the OAuth app's redirect URLs (keep the existing one).
2. Add to the app's Streamlit secrets, keeping the current `roblox_*` keys (top-level keys must stay above the `[auth]` line):

```toml
[auth]
redirect_uri = "https://k-games.streamlit.app/oauth2callback"
cookie_secret = "<long random string>"

[auth.roblox]
client_id = "<Roblox OAuth client id>"
client_secret = "<Roblox OAuth client secret>"
server_metadata_url = "https://apis.roblox.com/oauth/.well-known/openid-configuration"
client_kwargs = { scope = "openid profile" }
```

Removing the `[auth]` block restores the previous sign-in.
