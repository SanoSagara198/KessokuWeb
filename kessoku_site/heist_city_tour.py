"""Studio photographs of Heist City's La Plata map, numbered to match the top-down view."""
import streamlit as st

# Relative, so it resolves under Streamlit Cloud's /~/+/ app prefix as well as locally.
_BASE = "app/static/catalog/heist_city/city"

# Card order matches the numbers drawn on map.webp.
PLACES = (
    ("plaza-moreno", "Plaza Moreno", "The octagonal heart of the city, and where you spawn."),
    ("catedral", "Catedral", "Twin spires in red brick, facing the plaza."),
    ("palacio-municipal", "Palacio Municipal", "City hall and its clock tower."),
    ("legislatura", "Legislatura", "The provincial legislature."),
    ("casa-de-gobierno", "Casa de Gobierno", "The seat of the provincial government."),
    ("teatro-argentino", "Teatro Argentino", "The stepped concrete theatre behind the cathedral."),
    ("pasaje-dardo-rocha", "Pasaje Dardo Rocha", "A landmark hall with its own forecourt."),
    ("museo-de-la-plata", "Museo de La Plata", "The museum in the park."),
    ("plaza-san-martin", "Plaza San Martín", "Diagonal paths around the mounted statue."),
    ("train-station", "Train Station", "Glass-vaulted platforms and a domed head house."),
    ("freeway", "Freeway", "The elevated road along the north edge."),
    ("fuel-station", "Fuel Station", "Pumps under a red canopy, with a café next door."),
)

_CSS = """
<style>
.hc-tour{display:grid;grid-template-columns:minmax(320px,2fr) 3fr;gap:18px;align-items:start}
.hc-map{position:sticky;top:96px;width:100%;border-radius:14px;border:1px solid rgba(255,184,77,.3)}
.hc-places{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.hc-place{margin:0;border-radius:14px;overflow:hidden;background:#111821;border:1px solid rgba(255,255,255,.08)}
.hc-place a,.hc-place img{display:block;width:100%}
.hc-place figcaption{padding:10px 12px;font-size:14px;color:#C6CFD9;line-height:1.4}
.hc-place b{display:block;color:#F5F3EE;font-size:16px}
.hc-place i{font-style:normal;color:#FFB84D;margin-right:6px}
@media (max-width:800px){.hc-tour{grid-template-columns:1fr}.hc-map{position:static}}
</style>
"""


def render_heist_city_tour() -> None:
    cards = "".join(
        f'<figure class="hc-place"><a href="{_BASE}/{slug}.webp" target="_blank" rel="noopener">'
        f'<img src="{_BASE}/{slug}.webp" alt="{name} in Heist City" loading="lazy"></a>'
        f"<figcaption><b><i>{n}</i>{name}</b>{text}</figcaption></figure>"
        for n, (slug, name, text) in enumerate(PLACES, 1)
    )
    st.html(
        f'{_CSS}<div class="hc-tour"><img class="hc-map" src="{_BASE}/map.webp" '
        f'alt="Top-down map of Heist City with numbered landmarks"><div class="hc-places">{cards}</div></div>'
    )
