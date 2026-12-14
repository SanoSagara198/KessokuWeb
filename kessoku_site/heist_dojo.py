"""Heist City combat and street-work sections.

`data/heist_dojo.json` is generated from the game's MeleeCatalog and MeleeSkillBindings.
"""
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

_DATA = Path(__file__).resolve().parent / "data" / "heist_dojo.json"

# How each style plays, read off its numbers in the game.
_TAGLINES = {
    "Basic": "Where everyone starts: a plain four-hit combo, a heavy strike and a guard.",
    "Boxing": "The fastest hands in the dojo, behind a high guard.",
    "Karate": "Long, clean strikes that send people flying.",
    "Muay Thai": "Knees, shins and elbows. Hits hard at every range of the fight.",
    "Sumo": "Slow to move, very hard to get through, and every shove counts.",
    "Taekwondo": "The longest reach and the quickest feet, with a lighter guard.",
    "Wrestling": "Get close, grab hold and put them on the floor.",
}

_PAGE = """
<style>
body{margin:0;font-family:"Source Sans Pro",system-ui,sans-serif;color:#C6CFD9}
.tabs{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}
button{font:inherit;font-weight:800;font-size:15px;color:#C6CFD9;background:#111821;cursor:pointer;
  border:1px solid rgba(255,255,255,.09);border-radius:10px;padding:11px 6px}
button[aria-pressed=true]{background:#FFB84D;border-color:#FFB84D;color:#0B0E12}
.body{display:grid;grid-template-columns:2fr 3fr;gap:14px;margin-top:14px}
.card{background:#111821;border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:18px}
h3{margin:0;font-size:28px;color:#F5F3EE}
.tag{margin:6px 0 16px;font-size:15px;line-height:1.45}
.stat{display:grid;grid-template-columns:92px 1fr 88px;gap:10px;align-items:center;font-size:13px;margin:9px 0}
.bar{height:8px;border-radius:8px;background:#222c39;overflow:hidden}
.bar i{display:block;height:100%;background:#FFB84D}
.stat b{color:#F5F3EE;text-align:right}
.moves{display:grid;gap:10px}
.move{display:grid;grid-template-columns:46px 1fr auto;gap:14px;align-items:center}
.key{width:46px;height:46px;border-radius:12px;display:grid;place-items:center;font-size:20px;
  font-weight:900;color:#0B0E12;background:#FFB84D}
.move h4{margin:0 0 5px;font-size:18px;color:#F5F3EE}
.chip{display:inline-block;font-size:11px;font-weight:700;border:1px solid #38465a;border-radius:99px;padding:2px 8px;margin:0 4px 2px 0}
.num{text-align:right;font-size:13px}.num b{display:block;font-size:22px;color:#F5F3EE;line-height:1.1}
.note{font-size:13px;color:#8d98a6;margin:12px 2px 0}
@media (max-width:760px){.body{grid-template-columns:1fr}}
</style>
<div class="tabs" id="tabs"></div>
<div class="body">
  <div class="card" id="about"></div>
  <div class="moves" id="moves"></div>
</div>
<p class="note">Numbers are the game's current tuning and may change while Heist City is in development.</p>
<script>
const styles = __STYLES__;
const tabs = document.getElementById("tabs");
const sum = a => a.reduce((x, y) => x + y, 0);
const bar = (label, value, max, text) =>
  `<div class="stat"><span>${label}</span><span class="bar"><i style="width:${Math.round(100 * value / max)}%"></i></span><b>${text}</b></div>`;
const move = (key, name, chips, dmg, small) =>
  `<div class="card move"><span class="key">${key}</span><div><h4>${name}</h4>${chips.map(c => `<span class="chip">${c}</span>`).join("")}</div>
   <div class="num"><b>${dmg}</b>${small}</div></div>`;
function show(i) {
  const s = styles[i];
  document.getElementById("about").innerHTML = `<h3>${s.name}</h3><p class="tag">${s.tag}</p>` +
    bar("Combo damage", sum(s.combo), 160, sum(s.combo)) +
    bar("Attack speed", 1 / s.cadence, 1 / .28, `${(1 / s.cadence).toFixed(1)} hits/s`) +
    bar("Reach", s.reach, 7, `${s.reach} studs`) +
    bar("Guard", s.guard, 100, `${s.guard}% blocked`) +
    bar("Footwork", s.speed, 8.5, `${s.speed} walk`);
  document.getElementById("moves").innerHTML = s.moves.length
    ? s.moves.map(m => move(m.key, m.name, [
        `${m.cd}s cooldown`, ...(m.guardBreak ? ["Guard break"] : []), ...(m.grab ? ["Grab"] : []), ...(m.dash ? ["Lunge"] : [])
      ], m.dmg, "damage")).join("")
    : move("&#9679;", "Four-hit combo", ["Left click", "Finisher knocks back"], sum(s.combo), "damage") +
      move("F", "Heavy strike", ["Breaks a guard"], s.heavy, "damage") +
      move("&#9679;", "Guard", ["Right click", "Time it right to parry"], `${s.guard}%`, "blocked");
  [...tabs.children].forEach((b, n) => b.setAttribute("aria-pressed", n === i));
  fit();
}
// The frame is same-origin, so it can size itself to its content at any screen width.
function fit() {
  const frame = window.frameElement;
  if (!frame || !document.body.offsetHeight) return;
  const height = `${document.body.offsetHeight + 4}px`;
  frame.style.height = height;
  // Streamlit reserves the original height on the wrapper as well.
  Object.assign(frame.parentElement.style, {height, flexBasis: height});
}
new ResizeObserver(fit).observe(document.body);
styles.forEach((s, i) => {
  const b = document.createElement("button");
  b.textContent = s.name;
  b.onclick = () => show(i);
  tabs.appendChild(b);
});
show(1);
</script>
"""

_CSS = """
<style>
.hc-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:0 0 6px}
.hc-box{background:#111821;border:1px solid rgba(255,255,255,.08);border-top:3px solid var(--c,#FFB84D);border-radius:14px;padding:16px}
.hc-box small{display:block;font-weight:900;letter-spacing:.12em;color:var(--c,#FFB84D)}
.hc-box h4{margin:4px 0 6px;padding:0;font-size:22px;color:#F5F3EE}
.hc-box p{margin:0;font-size:15px;line-height:1.45;color:#C6CFD9}
.hc-head{font-size:13px;font-weight:900;letter-spacing:.14em;color:#FFB84D;margin:16px 0 8px}
.hc-box kbd{display:inline-block;background:#222c39;border-radius:6px;padding:1px 8px;margin-right:6px;color:#F5F3EE;font-weight:800}
</style>
"""


def _boxes(rows: list[tuple[str, str, str, str]]) -> str:
    return '<div class="hc-row">' + "".join(
        f'<div class="hc-box" style="--c:{color}"><small>{kicker}</small><h4>{title}</h4><p>{text}</p></div>'
        for color, kicker, title, text in rows
    ) + "</div>"


def render_heist_street_work(factions: list[dict]) -> None:
    contracts = {"DARK_EYE": "VEHICLE HEIST", "BLINDSIGHT": "TARGET", "OBSESSIVES": "INTEL DROP"}
    crews = [(f["accent"], f"CONTRACT: {contracts[f['id']]}", f["name"],
              f"<i>&ldquo;{f['motto']}&rdquo;</i><br>{f['description']}") for f in factions]
    jobs = [
        ("#38BDF8", "5 MINUTES", "Courier", "Pick up a delivery and get it across town to the right address."),
        ("#34D399", "10 MINUTES", "Rideshare", "Take a ride offer before it expires, then drive your passengers where they want to go."),
        ("#A78BFA", "6 MINUTES", "Errands", "Run a task around the city against the clock."),
    ]
    st.html(
        f'{_CSS}<div class="hc-head">GANG CONTRACTS</div>{_boxes(crews)}'
        f'<div class="hc-head">HONEST WORK</div>{_boxes(jobs)}'
    )


def render_heist_dojo() -> None:
    styles = json.loads(_DATA.read_text(encoding="utf-8"))
    for style in styles:
        style["tag"] = _TAGLINES[style["name"] if style["id"] != "Basic" else "Basic"]
    components.html(_PAGE.replace("__STYLES__", json.dumps(styles)), height=440)
    st.html(
        _CSS
        + '<div class="hc-head">HOW TO LEARN A STYLE</div>'
        + _boxes([
            ("#FFB84D", "STEP 1", "Foundations", "Unlock Fast Takedown, then spend 1 point on Martial Foundations to learn to guard."),
            ("#FFB84D", "STEP 2", "Pick a style", "2 points teaches and equips Boxing, Karate, Muay Thai, Sumo, Taekwondo or Wrestling."),
            ("#FFB84D", "STEP 3", "Signature moves", "Learn them in order: Q for 1 point, E for 2, R for 3."),
        ])
        + '<div class="hc-head">CONTROLS</div>'
        + _boxes([
            ("#38BDF8", "KEYBOARD AND MOUSE", "Fight", "<kbd>1</kbd> martial mode<br><kbd>Left click</kbd> combo "
             "<kbd>Right click</kbd> guard<br><kbd>F</kbd> heavy strike<br><kbd>Q</kbd><kbd>E</kbd><kbd>R</kbd> signature moves"),
            ("#38BDF8", "CONTROLLER", "Fight", "<kbd>D-pad left</kbd> martial mode<br><kbd>RT</kbd> combo "
             "<kbd>LT</kbd> guard<br><kbd>Y</kbd> heavy strike<br><kbd>LB</kbd><kbd>RB</kbd><kbd>B</kbd> signature moves"),
        ])
    )
