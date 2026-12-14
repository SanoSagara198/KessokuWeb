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

# slug: (title, built, architecture, about). Facts are about the real buildings.
LANDMARKS = {
    "catedral_laplata": (
        "Catedral de La Plata", "First stone 1884; towers completed around 2000", "Neo-Gothic",
        "Pedro Benoit's design looks to the great Gothic cathedrals of Europe, such as Amiens and Cologne: "
        "pointed arches, a rose window and tall spires, all in exposed brick."),
    "palacio_municipal": (
        "Palacio Municipal", "1880s", "German Renaissance",
        "The city hall, designed by German architect Hubert Stier. It faces the cathedral across Plaza "
        "Moreno, at the very centre of the city plan."),
    "casa_de_gobierno": (
        "Casa de Gobierno", "1880s", "Flemish Renaissance",
        "Seat of the Buenos Aires provincial government, by Belgian architect Julio Dormal, with steep "
        "slate roofs and a richly worked central block."),
    "legislatura": (
        "Legislatura", "1880s", "German Renaissance with a neoclassical portico",
        "Home of the provincial legislature, from a design by the Hannover architects Heine and Hagemann."),
    "museo_la_plata": (
        "Museo de La Plata", "Opened in the 1880s", "Neoclassical",
        "A natural history museum in the Paseo del Bosque, founded by Francisco P. Moreno. A columned "
        "Greek-style entrance leads into long curved galleries."),
    "estacion_la_plata": (
        "Estación La Plata", "Opened 1906", "French-influenced academicism",
        "The city's main railway terminus, known for its great dome and its long, symmetrical front."),
    "estacion_provincial": (
        "Estación Provincial", "Early 20th century", "Railway architecture in brick",
        "Terminus of the old Provincial Railway in the Meridiano V neighbourhood. Trains no longer call; "
        "the building is now a cultural centre."),
    "palacio_educacion": (
        "Palacio de Educación", "Founding-era institutional building", "Academic classicism",
        "Offices of the province's education authority: an orderly, symmetrical palace in the style the "
        "new capital chose for its public buildings."),
    "estadio_maradona": (
        "Estadio Diego A. Maradona", "Opened 2003; roof finished 2011", "Contemporary tensile structure",
        "Roberto Ferreira's design joins two overlapping circles around the pitch under a light fabric "
        "roof hung from masts and cables."),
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
.story h3{margin:0 0 8px;font-size:21px;line-height:1.2}
.story p{margin:0 0 10px;font-size:14px;line-height:1.5;color:#C6CFD9}
.story h4{margin:16px 0 4px;font-size:17px;color:#FFB84D}
.story dt{font-size:11px;font-weight:900;letter-spacing:.12em;color:#8d98a6}
.story dd{margin:0 0 8px;font-size:14px}
.story{padding:4px 2px 12px}
@media (min-width:860px){
  .wrap{display:grid;grid-template-columns:230px 1fr;gap:12px}
  .story{grid-column:1/-1}
  .stage{order:3;height:620px}
  .strip{grid-auto-flow:row;grid-template-columns:minmax(0,1fr);grid-template-rows:none;grid-auto-columns:auto;
    align-content:start;height:622px;overflow-y:auto;overflow-x:hidden;padding:0 4px 0 0}
}
@media (min-width:1100px){
  .wrap{grid-template-columns:260px 230px minmax(0,1fr)}
  .story{grid-column:auto;height:622px;overflow-y:auto}
}
</style>
<div class="wrap">
<div class="story">
  <h3>Discover these iconic places from La Plata</h3>
  <p>A planned city, founded in 1882 by Dardo Rocha and laid out by Pedro Benoit: a square grid cut by
  diagonals, with its public palaces built to impress. Heist City is modelled on it.</p>
  <h4 id="title"></h4>
  <dl><dt>BUILT</dt><dd id="built"></dd><dt>ARCHITECTURE</dt><dd id="style"></dd></dl>
  <p id="about"></p>
</div>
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
  const [slug, title, built, style, about, theta, phi] = items[i];
  for (const [id, text] of [["title", title], ["built", built], ["style", style], ["about", about]])
    document.getElementById(id).textContent = text;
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
    items = [[slug, *facts, *views[slug]] for slug, facts in LANDMARKS.items()]
    page = (_PAGE.replace("__JS__", _VIEWER_JS).replace("__BASE__", _BASE)
            .replace("__ITEMS__", json.dumps(items, ensure_ascii=False)))
    components.html(page, height=715)
