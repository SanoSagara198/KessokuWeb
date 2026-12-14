from __future__ import annotations

import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from pydantic import BaseModel, ConfigDict

from kessoku_site.asset_picker import vehicle_image
from kessoku_site.display_names import display_name
from kessoku_site.roblox_api import load_live_catalogs


class VehicleSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    category: str
    rarity: str
    seats: int
    max_speed: int
    acceleration: int
    braking: int
    grip: int
    emergency: bool = False
    visual_pass: bool = False


RARITY_COLORS = {
    "COMMON": "#9AA4B2",
    "UNCOMMON": "#34D399",
    "RARE": "#38BDF8",
    "EPIC": "#C084FC",
    "LEGENDARY": "#FFB84D",
}


def _load_authored_vehicles() -> tuple[VehicleSpec, ...]:
    catalogs = load_live_catalogs()
    raw = catalogs.get("heist_city", {}).get("vehicles", [])
    specs: list[VehicleSpec] = []
    for item in raw:
        specs.append(
            VehicleSpec(
                id=str(item.get("id", "")),
                name=display_name(str(item.get("name", ""))),
                category=str(item.get("class", "Vehicle")),
                rarity=str(item.get("rarity", "COMMON")).upper(),
                seats=int(item.get("seats", 1) or 1),
                max_speed=int(item.get("maxSpeed", 100) or 100),
                acceleration=int(item.get("acceleration", 15) or 15),
                braking=int(item.get("braking", 25) or 25),
                grip=int(item.get("grip", 40) or 40),
                emergency=bool(item.get("emergency", False)),
                visual_pass=bool(item.get("visualPass", False)),
            )
        )
    return tuple(specs)


HEIST_VEHICLES: tuple[VehicleSpec, ...] = _load_authored_vehicles()

# Showroom-only: captured cars outside the HC_ fleet, one entry per car with its colours.
# Rebuild with scripts/build_heist_extra_fleet.py.
EXTRA_FLEET: list[dict] = json.loads(
    (Path(__file__).parent / "data" / "heist_extra_fleet.json").read_text(encoding="utf-8")
)
# Blocky placeholder models, left out of the showroom: armored truck, bank truck, Daewoo tipper,
# forklift, food truck, Saveiro, police sedan, Mack chassis, Etios and city taxi.
LOW_POLY = {f"HC_{n:03d}" for n in (1, 2, 24, 28, 32, 43, 45, 52, 57, 71)}
SHOWROOM_FLEET = tuple(v for v in HEIST_VEHICLES if v.id not in LOW_POLY)
# Their captures come out see-through or patchy.
BAD_PICTURE = {"Oshkosh JLTV", "Lenco Bearcat"}
SHOWROOM_EXTRA = tuple(car for car in EXTRA_FLEET if car["name"] not in BAD_PICTURE)
SHOWROOM_COUNT = len(SHOWROOM_FLEET) + len(SHOWROOM_EXTRA)


_PAGE = """
<style>
body{margin:0;font-family:"Source Sans Pro",system-ui,sans-serif;color:#C6CFD9}
button,input,select{font:inherit;color:inherit}
.show{display:grid;grid-template-columns:1fr;border:1px solid rgba(255,255,255,.09);border-radius:18px;overflow:hidden;background:#10161f}
.stage{position:relative;min-height:360px;display:flex;align-items:center;justify-content:center;padding:54px 24px 30px;
  background:radial-gradient(ellipse 60% 14% at 50% 80%,rgba(255,184,77,.22),transparent 70%),
  radial-gradient(circle at 50% 30%,#2b3646,#0c1118 72%)}
.stage img{max-width:100%;max-height:320px;filter:drop-shadow(0 18px 14px rgba(0,0,0,.65));animation:in .35s ease-out}
@keyframes in{from{opacity:0;transform:translateX(24px)}}
.rarity{position:absolute;left:18px;top:16px;font-size:12px;font-weight:900;letter-spacing:.14em;border:1px solid;border-radius:99px;padding:3px 12px}
.arrow{position:absolute;top:50%;width:40px;height:40px;margin-top:-20px;border-radius:50%;cursor:pointer;
  background:rgba(12,17,24,.75);border:1px solid rgba(255,255,255,.14);font-size:20px}
.prev{left:12px}.next{right:12px}
.info{padding:22px 24px}
.cls{font-size:12px;font-weight:900;letter-spacing:.14em;color:#8d98a6}
.dots{position:absolute;left:0;right:0;bottom:14px;display:flex;justify-content:center;gap:10px}
.dots button{width:24px;height:24px;border-radius:50%;cursor:pointer;border:2px solid rgba(255,255,255,.35)}
.dots button[aria-pressed=true]{outline:2px solid #FFB84D;outline-offset:2px}
h3{margin:4px 0 10px;font-size:30px;line-height:1.1;color:#F5F3EE}
.chip{display:inline-block;font-size:12px;font-weight:700;border:1px solid #38465a;border-radius:99px;padding:2px 10px;margin:0 5px 5px 0}
.stat{margin-top:14px;font-size:12px;font-weight:800;letter-spacing:.1em}
.stat div{display:flex;justify-content:space-between;margin-bottom:5px}
.stat b{font-size:17px;letter-spacing:0;color:#F5F3EE}
.stat b em{font-style:normal;color:#38BDF8}
.bar{display:block;height:7px;border-radius:7px;background:#222c39;overflow:hidden}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#ff8a3d,#FFB84D);transition:width .3s}
.bar.other{height:4px;margin-top:3px}.bar.other i{background:#38BDF8}
.pin{margin-top:18px;cursor:pointer;background:none;border:1px solid #38BDF8;color:#38BDF8;border-radius:10px;padding:8px 14px;font-weight:800}
.filters{display:flex;gap:8px;margin:14px 0 10px}
.filters select,.filters input{flex:1;min-width:0;background:#111821;border:1px solid rgba(255,255,255,.14);border-radius:10px;padding:9px 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;max-height:420px;overflow-y:auto;scrollbar-color:#3a4554 transparent}
.car{cursor:pointer;text-align:left;background:#111821;border:1px solid rgba(255,255,255,.07);border-bottom:3px solid var(--r);border-radius:12px;padding:8px}
.car:hover{background:#18212d}
.car[aria-pressed=true]{border-color:#FFB84D;background:#1b2330}
.car img{width:100%;height:84px;object-fit:contain}
.car span{display:block;font-size:13px;font-weight:700;color:#F5F3EE;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.none{padding:20px}
.story{padding:4px 2px 12px}
.story h3{font-size:21px;margin:0 0 8px}
.story h4{margin:16px 0 6px;font-size:17px;color:#FFB84D}
.story p{margin:0 0 10px;font-size:14px;line-height:1.5}
.story b{color:#F5F3EE}
@media (min-width:860px){
  .wrap{display:grid;grid-template-columns:280px 1fr;gap:12px}
  .story{grid-column:1/-1}
  .menu{display:flex;flex-direction:column;height:720px}
  .filters{margin:0 0 10px}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr));overflow-x:hidden;align-content:start;max-height:none;flex:1;min-height:0}
  .show{order:2;display:flex;flex-direction:column;height:718px}
  .stage{flex:1;min-height:0}
  .info{display:grid;grid-template-columns:1fr 1fr;gap:0 24px;padding:16px 22px}
  .info .cls,.info h3,.info .chips,.info .pin{grid-column:1/-1}
  .pin{justify-self:start;margin-top:12px}
}
@media (min-width:1100px){
  .wrap{grid-template-columns:250px 280px minmax(0,1fr)}
  .story{grid-column:auto}
}
@media (max-width:859px){.show{grid-template-columns:1fr}.stage{min-height:240px}}
</style>
<div class="wrap">
<div class="story">
  <h3>Find the car that matches your style</h3>
  <p>In Heist City your ride says who you are: a classic sedan, a muscle car, a pickup, a bus or a
  Formula 1 machine. The one you want may not come cheap.</p>
  <h4>Which path will you take?</h4>
  <p><b>Earn it honestly.</b> Deliver packages, drive passengers and run errands until you can afford it.</p>
  <p><b>Or take it.</b> Find it out on the streets and make it your own, if you can get away with it.</p>
</div>
<div class="menu">
<div class="filters" id="filters"></div>
<div class="grid" id="grid"></div>
</div>
<div class="show">
  <div class="stage"><span class="rarity" id="rarity"></span><img id="photo" alt="">
    <div class="dots" id="dots"></div>
    <button class="arrow prev" id="prev" aria-label="Previous car">&#8249;</button>
    <button class="arrow next" id="next" aria-label="Next car">&#8250;</button></div>
  <div class="info" id="info"></div>
</div>
</div>
<script>
const cars = __CARS__, colors = __COLORS__;
const $ = id => document.getElementById(id);
const stats = [["TOP SPEED", "speed"], ["ACCELERATION", "accel"], ["BRAKING", "brake"], ["GRIP", "grip"]];
const top_ = Object.fromEntries(stats.map(([, k]) => [k, Math.max(...cars.map(c => c[k] || 0))]));
const swatch = {beige:"#d9c7a0", blue:"#2f7fd6", orange:"#f08a24", black:"#15171a", "green camo":"#5c6b3c",
  pink:"#ee7fb4", "white camo":"#cfd3d6", white:"#f4f4f2", bronze:"#a9743f", aqua:"#35c4c4", red:"#d0342c",
  green:"#2f9e56", yellow:"#f2c230"};
let shade = 0;
let cls = "All", query = "", current = cars[0], pinned = null;
const list = () => cars.filter(c => (cls === "All" || c.cls === cls) &&
  `${c.name} ${c.cls}`.toLowerCase().includes(query));
function stage() {
  const c = current, other = pinned && pinned !== c ? pinned : null;
  $("rarity").hidden = !c.rarity;
  $("rarity").textContent = c.rarity || "";
  $("rarity").style.color = colors[c.rarity] || "#FFB84D";
  if (shade >= c.imgs.length) shade = 0;
  $("dots").replaceChildren(...(c.imgs.length < 2 ? [] : c.imgs.map((v, i) => {
    const d = document.createElement("button");
    d.style.background = swatch[v.colour]; d.title = v.colour; d.setAttribute("aria-label", v.colour);
    d.setAttribute("aria-pressed", i === shade);
    d.onclick = () => { shade = i; stage(); };
    return d;
  })));
  const photo = $("photo");
  photo.replaceWith(Object.assign(photo.cloneNode(), {src: c.imgs[shade].src, alt: c.name}));
  $("info").innerHTML = `<div class="cls">${c.cls.toUpperCase()}</div><h3>${c.name}</h3>
    <div class="chips">${c.seats ? `<span class="chip">${c.seats} seat${c.seats === 1 ? "" : "s"}</span>` : ""}${c.emergency ? '<span class="chip">Sirens</span>' : ""}</div>` +
    (c.speed ? stats : []).map(([label, k]) => `<div class="stat"><div><span>${label}</span><b>${c[k]}${other ? ` <em>/ ${other[k] || "-"}</em>` : ""}</b></div>
      <span class="bar"><i style="width:${100 * c[k] / top_[k]}%"></i></span>
      ${other ? `<span class="bar other"><i style="width:${100 * (other[k] || 0) / top_[k]}%"></i></span>` : ""}</div>`).join("") +
    `<button class="pin" id="pin">${pinned ? `Stop comparing with ${pinned.name}` : "Compare with another car"}</button>`;
  $("pin").onclick = () => { pinned = pinned ? null : current; stage(); };
  [...$("grid").children].forEach(b => b.setAttribute("aria-pressed", b.dataset.id === c.id));
}
function grid() {
  const rows = list();
  $("grid").innerHTML = rows.length ? "" : '<div class="none">No cars match.</div>';
  rows.forEach(c => {
    const b = document.createElement("button");
    b.className = "car"; b.dataset.id = c.id; b.style.setProperty("--r", colors[c.rarity] || "#FFB84D");
    b.innerHTML = `<img src="${c.imgs[0].src}" alt="" loading="lazy"><span>${c.name}</span>`;
    b.onclick = () => { current = c; shade = 0; stage(); };
    $("grid").appendChild(b);
  });
  if (rows.length && !rows.includes(current)) current = rows[0];
  stage();
}
function step(by) {
  const rows = list();
  if (!rows.length) return;
  current = rows[(rows.indexOf(current) + by + rows.length) % rows.length];
  shade = 0;
  stage();
}
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
const picker = document.createElement("select");
picker.setAttribute("aria-label", "Vehicle class");
["All", ...[...new Set(cars.map(c => c.cls))].sort()].forEach(name => {
  const count = name === "All" ? cars.length : cars.filter(c => c.cls === name).length;
  picker.add(new Option(`${name === "All" ? "All classes" : name} (${count})`, name));
});
picker.onchange = () => { cls = picker.value; grid(); };
$("filters").appendChild(picker);
const search = Object.assign(document.createElement("input"), {placeholder: "Search cars", type: "search"});
search.oninput = () => { query = search.value.trim().toLowerCase(); grid(); };
$("filters").appendChild(search);
grid();
// Size the same-origin frame and Streamlit's wrapper to the content at any width.
function fit() {
  const frame = window.frameElement;
  if (!frame) return;
  const height = `${document.body.offsetHeight + 4}px`;
  if (frame.style.height === height && frame.parentElement.style.height === height) return;
  frame.style.height = height;
  Object.assign(frame.parentElement.style, {height, flexBasis: height});
}
new ResizeObserver(fit).observe(document.body);
// Observers pause in background tabs and Streamlit can redraw the wrapper.
setInterval(fit, 500);
</script>
"""


def render_heist_vehicle_showroom(accent: str = "#FFB84D") -> None:
    """Showroom for Heist City's authored fleet: stage, comparison and filterable grid."""
    if not HEIST_VEHICLES:
        st.info("No authored vehicles loaded.")
        return
    cars = [
        {"id": v.id, "name": v.name, "cls": v.category, "rarity": v.rarity, "seats": v.seats,
         "speed": v.max_speed, "accel": v.acceleration, "brake": v.braking, "grip": v.grip,
         "emergency": v.emergency, "imgs": [{"src": vehicle_image(v.id) or ""}]}
        for v in SHOWROOM_FLEET
    ]
    cars += [
        {**car, "imgs": [{"src": vehicle_image(v["key"]) or "", "colour": v["colour"]} for v in car["variants"]]}
        for car in SHOWROOM_EXTRA
    ]
    # "</" is escaped so a name can never close the script block.
    data = json.dumps(cars).replace("</", "<\\/")
    components.html(_PAGE.replace("__CARS__", data).replace("__COLORS__", json.dumps(RARITY_COLORS)), height=900)
