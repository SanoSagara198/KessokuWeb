"""Animated Revenants gameplay demos drawn on a canvas inside a component iframe.

Streamlit widgets rerun the script on every change, so continuous motion (the
auto-aim sweep, shots, drifting cover) runs as client-side JavaScript instead.
"""
from __future__ import annotations

import json

import streamlit.components.v1 as components

_BASE_CSS = """
<style>
  html, body { margin:0; padding:0; height:100%; background:transparent; overflow:hidden; }
  canvas { display:block; width:100%; height:100%; border-radius:12px; }
</style>
"""

# Shared helpers: hi-DPI canvas sizing and pausing while scrolled off screen.
_BASE_JS = """
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
let W = 0, H = 0;
function resize() {
  const dpr = window.devicePixelRatio || 1;
  W = cv.clientWidth; H = cv.clientHeight;
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
new ResizeObserver(resize).observe(cv); resize();
let visible = true;
new IntersectionObserver(e => { visible = e[0].isIntersecting; }).observe(cv);
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const rand = (a, b) => a + Math.random() * (b - a);
function grid(step, color) {
  ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath();
  for (let x = step; x < W; x += step) { ctx.moveTo(x + .5, 0); ctx.lineTo(x + .5, H); }
  for (let y = step; y < H; y += step) { ctx.moveTo(0, y + .5); ctx.lineTo(W, y + .5); }
  ctx.stroke();
}
function run(step) {
  let last = performance.now();
  function frame(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (visible && W > 0) step(reduced ? 0 : dt);
    if (!reduced) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
"""

_AIM_JS = """
const TEAL = '79,216,232', RED = '#F45338';
const HALF = 30 * Math.PI / 180;          // 60-degree weapon cone
const SWEEP = 60 * Math.PI / 180;         // idle scan limit either side
let aim = 0, sweepDir = 1, lock = null, fireTimer = 0, flash = 0;
const bullets = [], bursts = [];
function spawn(t) {
  // Respawn away from the current aim so the sweep visibly hunts for it.
  let a, tries = 0;
  do { a = rand(-1.25, 1.25); tries++; } while (Math.abs(a - aim) < HALF * 1.3 && tries < 12);
  const d = rand(.45, .9);
  Object.assign(t, { x: Math.sin(a) * d, y: Math.cos(a) * d, vx: rand(-.09, .09), vy: rand(-.06, .06),
                     hp: 6, alive: true, respawn: 0, hit: 0 });
}
const targets = [{}, {}, {}].map(t => (spawn(t), t));
const angleOf = t => Math.atan2(t.x, t.y);
const distOf = t => Math.hypot(t.x, t.y);
const inRange = t => t.alive && distOf(t) <= .97;
const inCone = t => inRange(t) && Math.abs(angleOf(t) - aim) <= HALF;

function update(dt) {
  for (const t of targets) {
    if (!t.alive) { t.respawn -= dt; if (t.respawn <= 0) spawn(t); continue; }
    t.x += t.vx * dt; t.y += t.vy * dt;
    if (t.x < -.95 || t.x > .95) t.vx *= -1;
    if (t.y < .3 || t.y > .95) t.vy *= -1;
    t.hit = Math.max(0, t.hit - dt * 4);
  }
  if (lock && !inRange(lock)) lock = null;
  if (!lock) {
    const seen = targets.filter(inCone).sort((a, b) => Math.abs(angleOf(a) - aim) - Math.abs(angleOf(b) - aim));
    lock = seen[0] || null;
  }
  if (lock) {
    const want = angleOf(lock), diff = want - aim, turn = 2.6 * dt;
    aim += Math.abs(diff) <= turn ? diff : Math.sign(diff) * turn;
    if (Math.abs(want - aim) <= HALF) {
      fireTimer -= dt;
      if (fireTimer <= 0) { bullets.push({ target: lock, t: 0 }); fireTimer = .16; flash = 1; }
    }
  } else {
    aim += sweepDir * .85 * dt;
    if (aim > SWEEP) { aim = SWEEP; sweepDir = -1; }
    if (aim < -SWEEP) { aim = -SWEEP; sweepDir = 1; }
  }
  for (const b of bullets) {
    b.t += dt / .17;
    if (b.t >= 1 && !b.done) {
      b.done = true; const t = b.target;
      if (t.alive) {
        t.hp -= 1; t.hit = 1;
        if (t.hp <= 0) { t.alive = false; t.respawn = 1.3; bursts.push({ x: t.x, y: t.y, t: 0 }); if (lock === t) lock = null; }
      }
    }
  }
  while (bullets.length && bullets[0].done) bullets.shift();
  for (const s of bursts) s.t += dt / .6;
  while (bursts.length && bursts[0].t >= 1) bursts.shift();
  flash = Math.max(0, flash - dt * 9);
}

function draw() {
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = 'rgba(12,16,22,.55)'; ctx.fillRect(0, 0, W, H);
  grid(46, 'rgba(255,255,255,.045)');
  const ox = W / 2, oy = H - 34, R = Math.min(H - 64, W * .46);
  const P = (x, y) => [ox + x * R, oy - y * R];
  // Weapon range
  ctx.setLineDash([4, 6]); ctx.strokeStyle = 'rgba(255,255,255,.12)'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(ox, oy, R, Math.PI, 2 * Math.PI); ctx.stroke(); ctx.setLineDash([]);
  // Cone (canvas angle 0 = +x; aim 0 = straight up)
  const firing = !!lock && Math.abs(angleOf(lock) - aim) <= HALF;
  const a0 = -Math.PI / 2 + aim - HALF, a1 = -Math.PI / 2 + aim + HALF;
  const g = ctx.createRadialGradient(ox, oy, 0, ox, oy, R);
  g.addColorStop(0, `rgba(${TEAL},${firing ? .34 : .26})`); g.addColorStop(1, `rgba(${TEAL},.08)`);
  ctx.fillStyle = g; ctx.strokeStyle = `rgba(${TEAL},.95)`; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(ox, oy); ctx.arc(ox, oy, R, a0, a1); ctx.closePath(); ctx.fill(); ctx.stroke();
  // Targets
  ctx.textAlign = 'center'; ctx.font = '800 11px system-ui, sans-serif';
  for (const t of targets) {
    if (!t.alive) continue;
    const [x, y] = P(t.x, t.y), s = 10 + t.hit * 3;
    ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI / 4);
    ctx.shadowColor = RED; ctx.shadowBlur = t === lock ? 16 : 6;
    ctx.fillStyle = t.hit > .5 ? '#FFD2C7' : RED; ctx.fillRect(-s / 2 - 2, -s / 2 - 2, s + 4, s + 4);
    ctx.restore();
    ctx.fillStyle = RED; ctx.fillText('TARGET', x, y - 18);
    ctx.fillStyle = 'rgba(255,255,255,.15)'; ctx.fillRect(x - 16, y - 32, 32, 4);
    ctx.fillStyle = RED; ctx.fillRect(x - 16, y - 32, 32 * t.hp / 6, 4);
  }
  // Kill bursts
  for (const s of bursts) {
    const [x, y] = P(s.x, s.y);
    ctx.strokeStyle = `rgba(244,83,56,${1 - s.t})`; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x, y, 8 + s.t * 26, 0, 2 * Math.PI); ctx.stroke();
  }
  // Tracers from YOU to TARGET
  ctx.lineCap = 'round';
  for (const b of bullets) {
    const [tx, ty] = P(b.target.x, b.target.y), k = Math.min(1, b.t), k0 = Math.max(0, k - .28);
    ctx.strokeStyle = 'rgba(255,226,160,.95)'; ctx.lineWidth = 2.5; ctx.shadowColor = '#FFB84D'; ctx.shadowBlur = 8;
    ctx.beginPath(); ctx.moveTo(ox + (tx - ox) * k0, oy + (ty - oy) * k0); ctx.lineTo(ox + (tx - ox) * k, oy + (ty - oy) * k); ctx.stroke();
    ctx.shadowBlur = 0;
  }
  if (flash > 0) {
    ctx.fillStyle = `rgba(255,214,140,${flash * .8})`;
    ctx.beginPath(); ctx.arc(ox + Math.sin(aim) * 14, oy - Math.cos(aim) * 14, 7 * flash + 2, 0, 2 * Math.PI); ctx.fill();
  }
  // YOU
  ctx.fillStyle = '#F5F3EE'; ctx.strokeStyle = firing ? RED : `rgb(${TEAL})`; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(ox, oy, 8, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#F5F3EE'; ctx.fillText('YOU', ox, oy + 24);
  // Status
  ctx.textAlign = 'left'; ctx.font = '900 12px system-ui, sans-serif';
  ctx.fillStyle = firing ? RED : `rgb(${TEAL})`;
  ctx.fillText(firing ? 'AUTO-FIRE ENGAGED' : 'SCANNING — NO TARGET IN CONE', 14, 22);
}
if (reduced) { lock = targets[0]; aim = angleOf(lock); bullets.push({ target: lock, t: .9 }); }
run(dt => { update(dt); draw(); });
draw();
"""

_ARENA_JS = """
const WORLD_W = 13, WORLD_H = 9.4;
const walls = __WALLS__.map(([x0, y0, x1, y1]) => ({ x: x0, y: y0, w: x1 - x0, h: y1 - y0 }));
const blocks = __BLOCKS__.map(([x0, y0, x1, y1]) => ({ x: x0, y: y0, w: x1 - x0, h: y1 - y0, fx: x0, fy: y0, tx: x0, ty: y0, k: 1 }));
const dots = __DOTS__.map(([x, y, team]) => ({ x, y, team, wx: x, wy: y }));
const BLUE = '#38BDF8', RED = '#F45338', DOT_R = .3;
const overlap = (a, b, m) => a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m;
const solids = () => walls.concat(blocks);
function circleHits(x, y, r, rect) {
  const cx = Math.max(rect.x, Math.min(x, rect.x + rect.w)), cy = Math.max(rect.y, Math.min(y, rect.y + rect.h));
  return (x - cx) ** 2 + (y - cy) ** 2 < r * r;
}
function free(x, y, r) {
  return x > r && y > r && x < WORLD_W - r && y < WORLD_H - r && !solids().some(s => circleHits(x, y, r, s));
}
function newWaypoint(d) {
  // Each team favours its own side but pushes into the middle.
  for (let i = 0; i < 30; i++) {
    const x = d.team === 'blue' ? rand(.6, 8.6) : rand(4.4, 12.4), y = rand(.6, 8.8);
    if (free(x, y, DOT_R + .15)) { d.wx = x; d.wy = y; return; }
  }
}
function pushOut(d, s) {
  const left = d.x + DOT_R - s.x, right = s.x + s.w - (d.x - DOT_R);
  const up = d.y + DOT_R - s.y, down = s.y + s.h - (d.y - DOT_R);
  const m = Math.min(left, right, up, down);
  if (m === left) d.x -= left; else if (m === right) d.x += right; else if (m === up) d.y -= up; else d.y += down;
}
function shiftBlock() {
  const b = blocks[Math.floor(Math.random() * blocks.length)];
  if (b.k < 1) return;
  for (let i = 0; i < 20; i++) {
    const horiz = Math.random() < .5, step = rand(.7, 1.5) * (Math.random() < .5 ? -1 : 1);
    const nx = Math.max(.3, Math.min(WORLD_W - .3 - b.w, b.x + (horiz ? step : 0)));
    const ny = Math.max(.3, Math.min(WORLD_H - .3 - b.h, b.y + (horiz ? 0 : step)));
    const cand = { x: nx, y: ny, w: b.w, h: b.h };
    if (walls.some(s => overlap(cand, s, .12)) || blocks.some(o => o !== b && overlap(cand, o, .12))) continue;
    if (dots.some(d => circleHits(d.x, d.y, DOT_R + .1, cand))) continue;
    Object.assign(b, { fx: b.x, fy: b.y, tx: nx, ty: ny, k: 0 });
    return;
  }
}
function clearLine(a, b) {
  // Liang-Barsky segment test against every solid.
  for (const s of solids()) {
    let t0 = 0, t1 = 1;
    const dx = b.x - a.x, dy = b.y - a.y;
    const p = [-dx, dx, -dy, dy], q = [a.x - s.x, s.x + s.w - a.x, a.y - s.y, s.y + s.h - a.y];
    let hit = true;
    for (let i = 0; i < 4; i++) {
      if (p[i] === 0) { if (q[i] < 0) { hit = false; break; } continue; }
      const r = q[i] / p[i];
      if (p[i] < 0) { if (r > t1) { hit = false; break; } if (r > t0) t0 = r; }
      else { if (r < t0) { hit = false; break; } if (r < t1) t1 = r; }
    }
    if (hit && t0 <= t1) return false;
  }
  return true;
}
let shiftTimer = .6, pulse = 0;
function update(dt) {
  pulse += dt;
  shiftTimer -= dt;
  if (shiftTimer <= 0) { shiftBlock(); shiftTimer = rand(.9, 1.6); }
  for (const b of blocks) {
    if (b.k >= 1) continue;
    b.k = Math.min(1, b.k + dt / .9);
    const e = b.k < .5 ? 2 * b.k * b.k : 1 - (-2 * b.k + 2) ** 2 / 2;
    b.x = b.fx + (b.tx - b.fx) * e; b.y = b.fy + (b.ty - b.fy) * e;
    for (const d of dots) if (circleHits(d.x, d.y, DOT_R, b)) pushOut(d, b);
  }
  for (const d of dots) {
    const dx = d.wx - d.x, dy = d.wy - d.y, dist = Math.hypot(dx, dy);
    if (dist < .1) { newWaypoint(d); continue; }
    const sp = 1.35 * dt, nx = d.x + dx / dist * Math.min(sp, dist), ny = d.y + dy / dist * Math.min(sp, dist);
    if (free(nx, ny, DOT_R)) { d.x = nx; d.y = ny; } else newWaypoint(d);
  }
}
function draw() {
  ctx.clearRect(0, 0, W, H);
  const pad = 10, top = 30;
  const s = Math.min((W - 2 * pad) / WORLD_W, (H - top - pad) / WORLD_H);
  const ox = (W - WORLD_W * s) / 2, oy = top;
  const X = x => ox + x * s, Y = y => oy + (WORLD_H - y) * s;
  ctx.fillStyle = 'rgba(16,28,26,.75)'; ctx.fillRect(ox, oy, WORLD_W * s, WORLD_H * s);
  ctx.strokeStyle = 'rgba(255,255,255,.06)'; ctx.lineWidth = 1; ctx.beginPath();
  for (let x = 1; x < WORLD_W; x++) { ctx.moveTo(X(x), Y(0)); ctx.lineTo(X(x), Y(WORLD_H)); }
  for (let y = 1; y < WORLD_H; y++) { ctx.moveTo(X(0), Y(y)); ctx.lineTo(X(WORLD_W), Y(y)); }
  ctx.stroke();
  ctx.fillStyle = 'rgba(130,145,140,.45)';
  for (const w of walls) ctx.fillRect(X(w.x), Y(w.y + w.h), w.w * s, w.h * s);
  // Sightlines between opposing operators with nothing in the way.
  ctx.setLineDash([5, 5]); ctx.lineDashOffset = -pulse * 20; ctx.lineWidth = 1.5;
  for (const a of dots) if (a.team === 'blue') for (const b of dots) if (b.team === 'red') {
    if (Math.hypot(a.x - b.x, a.y - b.y) < 9 && clearLine(a, b)) {
      ctx.strokeStyle = 'rgba(245,243,238,.45)';
      ctx.beginPath(); ctx.moveTo(X(a.x), Y(a.y)); ctx.lineTo(X(b.x), Y(b.y)); ctx.stroke();
    }
  }
  ctx.setLineDash([]);
  for (const b of blocks) {
    if (b.k < 1) {
      ctx.strokeStyle = `rgba(255,184,77,${.5 * (1 - b.k)})`; ctx.lineWidth = 1;
      ctx.strokeRect(X(b.fx), Y(b.fy + b.h), b.w * s, b.h * s);
    }
    ctx.fillStyle = RED; ctx.strokeStyle = '#FFB84D'; ctx.lineWidth = 1.5;
    ctx.fillRect(X(b.x), Y(b.y + b.h), b.w * s, b.h * s);
    ctx.strokeRect(X(b.x), Y(b.y + b.h), b.w * s, b.h * s);
  }
  for (const d of dots) {
    ctx.fillStyle = d.team === 'blue' ? BLUE : RED; ctx.strokeStyle = '#F5F3EE'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X(d.x), Y(d.y), Math.max(5, DOT_R * s * .9), 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
  }
  ctx.fillStyle = '#9AA4B2'; ctx.font = '700 12px system-ui, sans-serif'; ctx.textAlign = 'left';
  ctx.fillText('Movable cover creates emergent sightlines mid-match', ox, 18);
}
run(dt => { update(dt); draw(); });
draw();
"""

ARENA_WALLS = [
    (0.8, 1.0, 2.8, 2.2), (0.8, 4.0, 2.8, 5.4), (0.8, 6.8, 2.8, 8.2),
    (4.5, 7.6, 8.5, 8.5), (10.2, 1.0, 12.2, 2.2), (10.2, 6.8, 12.2, 8.2),
    (4.8, 1.4, 5.3, 6.2), (7.6, 1.8, 8.1, 7.0),
]
ARENA_BLOCKS = [
    (3.4, 2.2, 4.3, 2.8), (3.4, 5.0, 4.3, 5.8), (5.6, 5.6, 6.4, 6.5),
    (6.3, 3.8, 7.1, 4.6), (8.6, 5.4, 9.8, 6.4), (8.7, 2.0, 9.8, 2.7),
]
ARENA_DOTS = [
    (1.8, 6.0, "blue"), (1.8, 3.1, "blue"), (3.6, 7.2, "blue"),
    (11.2, 4.4, "red"), (9.1, 3.1, "red"), (11.0, 5.9, "red"),
]


def _page(js: str, label: str) -> str:
    return (
        f"<!DOCTYPE html><html><head>{_BASE_CSS}</head><body>"
        f'<canvas id="c" role="img" aria-label="{label}"></canvas>'
        f"<script>{_BASE_JS}{js}</script></body></html>"
    )


def render_aim_cone_demo(height: int = 380) -> None:
    components.html(
        _page(_AIM_JS, "Animated aiming cone sweeping for targets and firing when one enters the cone"),
        height=height,
    )


def render_arena_demo(height: int = 380) -> None:
    js = (
        _ARENA_JS.replace("__WALLS__", json.dumps(ARENA_WALLS))
        .replace("__BLOCKS__", json.dumps(ARENA_BLOCKS))
        .replace("__DOTS__", json.dumps(ARENA_DOTS))
    )
    components.html(_page(js, "Animated top-down arena with moving operators and shifting cover"), height=height)
