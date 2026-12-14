"""Heist City's landmarks: a rotatable 3D viewer with a picture picker.

Models and pictures come from the game's Blender landmark sources; `views.json` holds the
camera angle that faces each building's principal facade.
"""
import json
from pathlib import Path

import streamlit.components.v1 as components

_DIR = Path(__file__).resolve().parents[1] / "static" / "catalog" / "heist_city" / "landmarks"
# Relative, so it resolves under Streamlit Cloud's /~/+/ app prefix as well as locally.
_BASE = "app/static/catalog/heist_city/landmarks"
_VIEWER_JS = "https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"

LANDMARKS = {
    "catedral_laplata": "Catedral de La Plata",
    "palacio_municipal": "Palacio Municipal",
    "casa_de_gobierno": "Casa de Gobierno",
    "legislatura": "Legislatura",
    "teatro_argentino": "Teatro Argentino",
    "pasaje_dardo_rocha": "Pasaje Dardo Rocha",
    "museo_la_plata": "Museo de La Plata",
    "estacion_la_plata": "Estación La Plata",
    "estacion_provincial": "Estación Provincial",
    "palacio_justicia": "Palacio de Justicia",
    "palacio_educacion": "Palacio de Educación",
    "palacio_campodonico": "Palacio Campodónico",
    "palacio_lopez_merino": "Palacio López Merino",
    "ministerio_seguridad": "Ministerio de Seguridad",
    "ministerio_salud": "Ministerio de Salud",
    "ministerio_infraestructura": "Ministerio de Infraestructura",
    "banco_provincia": "Banco Provincia",
    "banco_nacion": "Banco Nación",
    "basilica_san_ponciano": "Basílica San Ponciano",
    "colegio_nacional": "Colegio Nacional",
    "coliseo_podesta": "Coliseo Podestá",
    "club_universitario": "Club Universitario",
    "estadio_maradona": "Estadio Diego A. Maradona",
    "estadio_del_bosque": "Estadio del Bosque",
    "planetario_observatorio": "Planetario y Observatorio",
    "hospital_sor_maria_ludovica": "Hospital Sor María Ludovica",
    "edificio_tres_pitones": "Edificio Tres Pitones",
    "casa_curutchet": "Casa Curutchet",
    "talleres_ferroviarios_tolosa": "Talleres de Tolosa",
    "usina_hidraulica_saavedra": "Usina Saavedra",
}

_PAGE = """
<script type="module" src="__JS__"></script>
<style>
body{margin:0;font-family:"Source Sans Pro",system-ui,sans-serif;color:#F5F3EE}
.stage{position:relative;height:440px;border-radius:14px;border:1px solid rgba(255,184,77,.3);
  background:radial-gradient(circle at 50% 35%,#3a4a63,#0d1117 75%)}
model-viewer{width:100%;height:100%}
.name{position:absolute;left:16px;top:12px;font-size:22px;font-weight:800;pointer-events:none}
.hint{position:absolute;right:14px;bottom:10px;font-size:13px;color:#9aa5b1;pointer-events:none}
.strip{display:grid;grid-auto-flow:column;grid-template-rows:1fr 1fr;grid-auto-columns:148px;
  gap:8px;overflow-x:auto;padding:12px 0 8px;scrollbar-color:#3a4554 transparent}
button{font:inherit;color:#C6CFD9;background:#111821;border:1px solid rgba(255,255,255,.08);
  border-radius:10px;padding:6px;cursor:pointer}
button img{width:100%;display:block}
button span{display:block;font-size:12px;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
button[aria-pressed=true]{border-color:#FFB84D;color:#FFB84D}
@media (min-width:860px){
  .wrap{display:grid;grid-template-columns:320px 1fr;gap:12px}
  .stage{order:2;height:620px}
  .strip{grid-auto-flow:row;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:none;grid-auto-columns:auto;
    align-content:start;height:622px;overflow-y:auto;overflow-x:hidden;padding:0 4px 0 0}
}
</style>
<div class="wrap">
<div class="stage">
  <model-viewer id="view" camera-controls touch-action="pan-y" interaction-prompt="none"
    shadow-intensity="1" shadow-softness="0.8" exposure="0.95" tone-mapping="neutral" auto-rotate auto-rotate-delay="4000" rotation-per-second="8deg" environment-image="neutral"></model-viewer>
  <div class="name" id="name"></div>
  <div class="hint">Drag to rotate &middot; scroll to zoom</div>
</div>
<div class="strip" id="strip"></div>
</div>
<script>
function fit() {
  const frame = window.frameElement;
  if (!frame || !document.body.offsetHeight) return;
  const height = `${document.body.offsetHeight + 4}px`;
  if (frame.style.height === height && frame.parentElement.style.height === height) return;
  frame.style.height = height;
  Object.assign(frame.parentElement.style, {height, flexBasis: height});
}
new ResizeObserver(fit).observe(document.body);
setInterval(fit, 500);
const base = "__BASE__", items = __ITEMS__;
const view = document.getElementById("view"), strip = document.getElementById("strip");
function show(i) {
  const [slug, title, theta, phi] = items[i];
  view.cameraOrbit = `${theta}deg ${phi}deg auto`;
  view.alt = `3D model of ${title}`;
  view.poster = `${base}/${slug}.webp`;
  view.src = `${base}/${slug}.glb`;
  view.jumpCameraToGoal?.();
  document.getElementById("name").textContent = title;
  [...strip.children].forEach((b, n) => b.setAttribute("aria-pressed", n === i));
}
items.forEach(([slug, title], i) => {
  const b = document.createElement("button");
  b.innerHTML = `<img src="${base}/${slug}.webp" alt="" loading="lazy"><span>${title}</span>`;
  b.title = title;
  b.onclick = () => show(i);
  strip.appendChild(b);
});
customElements.whenDefined("model-viewer").then(() => show(0));
</script>
"""


def render_heist_city_tour() -> None:
    views = json.loads((_DIR / "views.json").read_text(encoding="utf-8"))
    items = [[slug, title, *views[slug]] for slug, title in LANDMARKS.items()]
    page = (_PAGE.replace("__JS__", _VIEWER_JS).replace("__BASE__", _BASE)
            .replace("__ITEMS__", json.dumps(items, ensure_ascii=False)))
    components.html(page, height=715)
