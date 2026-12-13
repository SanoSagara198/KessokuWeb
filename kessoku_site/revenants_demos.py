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
const HALF = 30 * Math.PI / 180;            // 60-degree weapon cone
// Positions are fractions of the canvas so a resize keeps the scene intact.
const you = { x: .5, y: .62, vx: 0, vy: 0, wx: .5, wy: .62, aim: -Math.PI / 2, trail: [] };
let focus = null, focusLost = 0, fireTimer = 0, flash = 0, wobble = 0, retarget = 0;
const bullets = [], bursts = [];
const S = () => Math.min(W, H);
const px = p => [p.x * W, p.y * H];
const dist = (a, b) => Math.hypot((a.x - b.x) * W, (a.y - b.y) * H);
const angTo = (a, b) => Math.atan2((b.y - a.y) * H, (b.x - a.x) * W);
function angleDiff(a, b) { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; }
function spawn(t) {
  for (let i = 0; i < 20; i++) {
    Object.assign(t, { x: rand(.08, .92), y: rand(.1, .9) });
    if (!W || dist(t, you) > S() * .38) break;
  }
  Object.assign(t, { vx: rand(-.035, .035), vy: rand(-.035, .035), hp: 6, alive: true, respawn: 0, hit: 0 });
}
const targets = [{}, {}, {}].map(t => (spawn(t), t));
function newWaypoint() {
  // Movement is chosen on its own: wander the arena, sometimes closing distance on the focused target.
  if (focus && Math.random() < .45) {
    const a = rand(0, 2 * Math.PI), r = .22;
    you.wx = Math.max(.1, Math.min(.9, focus.x + Math.cos(a) * r)); you.wy = Math.max(.12, Math.min(.88, focus.y + Math.sin(a) * r));
  } else { you.wx = rand(.12, .88); you.wy = rand(.15, .85); }
}
function update(dt) {
  const R = S() * .42, speed = S() * .16;
  for (const t of targets) {
    if (!t.alive) { t.respawn -= dt; if (t.respawn <= 0) spawn(t); continue; }
    t.x += t.vx * dt; t.y += t.vy * dt;
    if (t.x < .06 || t.x > .94) t.vx *= -1;
    if (t.y < .08 || t.y > .92) t.vy *= -1;
    t.hit = Math.max(0, t.hit - dt * 4);
  }
  // Move YOU with smooth steering toward its own waypoint.
  const dx = (you.wx - you.x) * W, dy = (you.wy - you.y) * H, d = Math.hypot(dx, dy);
  if (d < 6) newWaypoint();
  const wantX = d ? dx / d * speed : 0, wantY = d ? dy / d * speed : 0, k = Math.min(1, dt * 3);
  you.vx += (wantX - you.vx) * k; you.vy += (wantY - you.vy) * k;
  you.x = Math.max(.05, Math.min(.95, you.x + you.vx * dt / W)); you.y = Math.max(.07, Math.min(.93, you.y + you.vy * dt / H));
  you.trail.push([you.x, you.y]); if (you.trail.length > 26) you.trail.shift();
  // Aim on its own: pick a target, turn the cone onto it, keep it while it stays alive and close.
  retarget -= dt;
  if (!focus || !focus.alive || (dist(you, focus) > R * 1.4 && retarget <= 0)) {
    const live = targets.filter(t => t.alive).sort((a, b) => dist(you, a) - dist(you, b));
    focus = live[0] || null; retarget = 1.5;
  }
  wobble += dt;
  const want = focus ? angTo(you, focus) + Math.sin(wobble * 2.3) * .06 : Math.atan2(you.vy, you.vx);
  const diff = angleDiff(you.aim, want), turn = 2.4 * dt;
  you.aim += Math.abs(diff) <= turn ? diff : Math.sign(diff) * turn;
  const canHit = focus && focus.alive && dist(you, focus) <= R && Math.abs(angleDiff(you.aim, angTo(you, focus))) <= HALF;
  if (canHit) {
    fireTimer -= dt;
    if (fireTimer <= 0) { bullets.push({ target: focus, sx: you.x, sy: you.y, t: 0 }); fireTimer = .16; flash = 1; }
  }
  you.firing = canHit;
  for (const b of bullets) {
    b.t += dt / .16;
    if (b.t >= 1 && !b.done) {
      b.done = true; const t = b.target;
      if (t.alive) {
        t.hp -= 1; t.hit = 1;
        if (t.hp <= 0) { t.alive = false; t.respawn = 1.4; bursts.push({ x: t.x, y: t.y, t: 0 }); if (focus === t) focus = null; }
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
  const R = S() * .42, [ox, oy] = px(you);
  // Movement trail shows where YOU is walking, separate from where it aims.
  you.trail.forEach(([x, y], i) => {
    ctx.fillStyle = `rgba(245,243,238,${(i / you.trail.length) * .25})`;
    ctx.beginPath(); ctx.arc(x * W, y * H, 2.5, 0, 2 * Math.PI); ctx.fill();
  });
  const g = ctx.createRadialGradient(ox, oy, 0, ox, oy, R);
  g.addColorStop(0, `rgba(${TEAL},${you.firing ? .34 : .26})`); g.addColorStop(1, `rgba(${TEAL},.07)`);
  ctx.fillStyle = g; ctx.strokeStyle = `rgba(${TEAL},.95)`; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(ox, oy); ctx.arc(ox, oy, R, you.aim - HALF, you.aim + HALF); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.textAlign = 'center'; ctx.font = '800 11px system-ui, sans-serif';
  for (const t of targets) {
    if (!t.alive) continue;
    const [x, y] = px(t), s = 10 + t.hit * 3;
    ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI / 4);
    ctx.shadowColor = RED; ctx.shadowBlur = t === focus ? 16 : 6;
    ctx.fillStyle = t.hit > .5 ? '#FFD2C7' : RED; ctx.fillRect(-s / 2 - 2, -s / 2 - 2, s + 4, s + 4);
    ctx.restore();
    ctx.fillStyle = RED; ctx.fillText('TARGET', x, y - 18);
    ctx.fillStyle = 'rgba(255,255,255,.15)'; ctx.fillRect(x - 16, y - 32, 32, 4);
    ctx.fillStyle = RED; ctx.fillRect(x - 16, y - 32, 32 * t.hp / 6, 4);
  }
  for (const s of bursts) {
    const [x, y] = px(s);
    ctx.strokeStyle = `rgba(244,83,56,${1 - s.t})`; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x, y, 8 + s.t * 26, 0, 2 * Math.PI); ctx.stroke();
  }
  ctx.lineCap = 'round';
  for (const b of bullets) {
    const [tx, ty] = px(b.target), sx = b.sx * W, sy = b.sy * H, k = Math.min(1, b.t), k0 = Math.max(0, k - .28);
    ctx.strokeStyle = 'rgba(255,226,160,.95)'; ctx.lineWidth = 2.5; ctx.shadowColor = '#FFB84D'; ctx.shadowBlur = 8;
    ctx.beginPath(); ctx.moveTo(sx + (tx - sx) * k0, sy + (ty - sy) * k0); ctx.lineTo(sx + (tx - sx) * k, sy + (ty - sy) * k); ctx.stroke();
    ctx.shadowBlur = 0;
  }
  if (flash > 0) {
    ctx.fillStyle = `rgba(255,214,140,${flash * .8})`;
    ctx.beginPath(); ctx.arc(ox + Math.cos(you.aim) * 14, oy + Math.sin(you.aim) * 14, 7 * flash + 2, 0, 2 * Math.PI); ctx.fill();
  }
  ctx.fillStyle = '#F5F3EE'; ctx.strokeStyle = you.firing ? RED : `rgb(${TEAL})`; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(ox, oy, 8, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#F5F3EE'; ctx.fillText('YOU', ox, oy + 24);
  ctx.textAlign = 'left'; ctx.font = '900 12px system-ui, sans-serif';
  ctx.fillStyle = you.firing ? RED : `rgb(${TEAL})`;
  ctx.fillText(you.firing ? 'AUTO-FIRE ENGAGED' : 'AIMING', 14, 22);
}
newWaypoint();
if (reduced) { focus = targets[0]; you.aim = angTo(you, focus); }
run(dt => { update(dt); draw(); });
draw();
"""

_ARENA_JS = """
const WORLD_W = 13, WORLD_H = 9.4;
const walls = __WALLS__.map(([x0, y0, x1, y1]) => ({ x: x0, y: y0, w: x1 - x0, h: y1 - y0 }));
const blocks = __BLOCKS__.map(([x0, y0, x1, y1]) => ({ x: x0, y: y0, w: x1 - x0, h: y1 - y0 }));
const BLUE = '#38BDF8', RED = '#F45338', DOT_R = .3, MAX_HP = 6;
const LANE = DOT_R * 2 + .3;   // gap cover must always leave open
const SPEED = .95, SIGHT = 9, DEG = Math.PI / 180;
// Weapon styles: cone length (range), cone half-width, fire rate, damage, pellets, accuracy,
// move speed, turn rate, and the distance they back away from (keep).
const STYLES = {
  SNIPER:  { range: 8.2, half: 5 * DEG,  cd: 1.05, dmg: 3, pellets: 1, acc: .9,  speed: .8,  turn: 1.7, keep: 3.0 },
  RIFLE:   { range: 5.4, half: 14 * DEG, cd: .34,  dmg: 1, pellets: 1, acc: .78, speed: .95, turn: 2.8, keep: 1.6 },
  SMG:     { range: 3.9, half: 24 * DEG, cd: .17,  dmg: 1, pellets: 1, acc: .58, speed: 1.1, turn: 3.6, keep: 0 },
  SHOTGUN: { range: 2.7, half: 36 * DEG, cd: .8,   dmg: 1, pellets: 3, acc: .7,  speed: 1.15, turn: 4.2, keep: 0 },
};
const dots = __DOTS__.map(([x, y, team, style]) => ({ x, y, team, style, st: STYLES[style], vx: 0, vy: 0, wx: x, wy: y,
  face: team === 'blue' ? 0 : Math.PI, hp: MAX_HP, alive: true, respawn: 0, cd: rand(.2, .6), target: null, inCone: null,
  chaseT: 0, strafe: 1, strafeT: rand(.8, 1.8), hit: 0 }));
const bullets = [], bursts = [];
const score = { blue: 0, red: 0 };
const enemyOf = d => dots.filter(e => e.alive && e.team !== d.team);
const overlap = (a, b, m) => a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m;
const inBounds = (r, m) => r.x >= m && r.y >= m && r.x + r.w <= WORLD_W - m && r.y + r.h <= WORLD_H - m;
function circleHits(x, y, r, rect) {
  const cx = Math.max(rect.x, Math.min(x, rect.x + rect.w)), cy = Math.max(rect.y, Math.min(y, rect.y + rect.h));
  return (x - cx) ** 2 + (y - cy) ** 2 < r * r;
}
const solids = () => walls.concat(blocks);
function openSpot(x, y, r) {
  return x > r && y > r && x < WORLD_W - r && y < WORLD_H - r && !solids().some(s => circleHits(x, y, r, s));
}
function angleDiff(a, b) { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; }
function rayDist(x, y, ang, max) {
  // Distance along a ray until it meets a wall, a cover block or the arena edge (capped at max).
  const dx = Math.cos(ang), dy = Math.sin(ang);
  let best = max;
  if (dx > 1e-9) best = Math.min(best, (WORLD_W - x) / dx); else if (dx < -1e-9) best = Math.min(best, -x / dx);
  if (dy > 1e-9) best = Math.min(best, (WORLD_H - y) / dy); else if (dy < -1e-9) best = Math.min(best, -y / dy);
  for (const s of solids()) {
    let t0 = 0, t1 = best, ok = true;
    const p = [-dx, dx, -dy, dy], q = [x - s.x, s.x + s.w - x, y - s.y, s.y + s.h - y];
    for (let i = 0; i < 4 && ok; i++) {
      if (Math.abs(p[i]) < 1e-12) { if (q[i] < 0) ok = false; continue; }
      const r = q[i] / p[i];
      if (p[i] < 0) { if (r > t1) ok = false; else if (r > t0) t0 = r; }
      else { if (r < t0) ok = false; else if (r < t1) t1 = r; }
    }
    if (ok && t0 < best) best = t0;
  }
  return best;
}
function clearLine(a, b) {
  // Liang-Barsky: does the segment a-b cross any wall or cover block?
  for (const s of solids()) {
    let t0 = 0, t1 = 1, hit = true;
    const dx = b.x - a.x, dy = b.y - a.y;
    const p = [-dx, dx, -dy, dy], q = [a.x - s.x, s.x + s.w - a.x, a.y - s.y, s.y + s.h - a.y];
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
// Coarse navigation grid over walls and cover. Cover counts as an obstacle when planning,
// so operators route around it; they only walk into a block on purpose to shove it.
const CELL = .5, GW = Math.ceil(WORLD_W / CELL), GH = Math.ceil(WORLD_H / CELL);
function blockedGrid(ignore) {
  const g = [];
  for (let cy = 0; cy < GH; cy++) for (let cx = 0; cx < GW; cx++) {
    const x = (cx + .5) * CELL, y = (cy + .5) * CELL;
    g.push(x < DOT_R || y < DOT_R || x > WORLD_W - DOT_R || y > WORLD_H - DOT_R
           || solids().some(s => s !== ignore && circleHits(x, y, DOT_R + .08, s)));
  }
  return g;
}
const cellOf = (x, y) => [Math.max(0, Math.min(GW - 1, Math.floor(x / CELL))), Math.max(0, Math.min(GH - 1, Math.floor(y / CELL)))];
function findPath(d, tx, ty, ignore) {
  const grid = blockedGrid(ignore);
  const [sx, sy] = cellOf(d.x, d.y), [gx, gy] = cellOf(tx, ty);
  if (grid[gy * GW + gx]) return null;
  const prev = new Int32Array(GW * GH).fill(-1), start = sy * GW + sx, goal = gy * GW + gx;
  const queue = [start]; prev[start] = start;
  for (let qi = 0; qi < queue.length; qi++) {
    const c = queue[qi]; if (c === goal) break;
    const cx = c % GW, cy = (c - cx) / GW;
    for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]) {
      const nx = cx + dx, ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= GW || ny >= GH) continue;
      const n = ny * GW + nx;
      if (prev[n] !== -1 || grid[n]) continue;
      if (dx && dy && (grid[cy * GW + nx] || grid[ny * GW + cx])) continue;  // no corner cutting
      prev[n] = c; queue.push(n);
    }
  }
  if (prev[goal] === -1) return null;
  const pts = [];
  for (let c = goal; c !== start; c = prev[c]) { const cx = c % GW; pts.push([(cx + .5) * CELL, ((c - cx) / GW + .5) * CELL]); }
  pts.reverse(); if (pts.length) pts[pts.length - 1] = [tx, ty];
  return pts;
}
function setGoal(d, x, y) {
  const p = findPath(d, x, y);
  if (!p || !p.length) return false;
  d.path = p; d.wx = x; d.wy = y; d.pushBlock = null; return true;
}
function planShove(d) {
  const push = d.team === 'blue' ? 1 : -1;
  const near = blocks.filter(b => Math.hypot(b.x + b.w / 2 - d.x, b.y + b.h / 2 - d.y) < 4.5).sort(() => Math.random() - .5);
  for (const b of near) {
    const cy = b.y + b.h / 2, behind = b.x + b.w / 2 - push * (b.w / 2 + DOT_R + .25);
    const beyond = Math.max(.6, Math.min(WORLD_W - .6, b.x + b.w / 2 + push * 1.6));
    const p = findPath(d, behind, cy);
    if (p) { p.push([beyond, cy]); d.path = p; d.wx = beyond; d.wy = cy; d.pushBlock = b; return true; }
  }
  return false;
}
function newWaypoint(d) {
  d.stuck = 0; d.pushBlock = null;
  const foes = enemyOf(d), roll = Math.random();
  if (roll < .45 && foes.length) {
    const f = foes[Math.floor(Math.random() * foes.length)];
    for (let i = 0; i < 12; i++) if (setGoal(d, f.x + rand(-1.5, 1.5), f.y + rand(-1.5, 1.5))) return;
  } else if (roll < .8 && planShove(d)) return;
  for (let i = 0; i < 30; i++) {
    const x = d.team === 'blue' ? rand(.7, 10) : rand(3, 12.3), y = rand(.7, 8.7);
    if (openSpot(x, y, DOT_R + .15) && setGoal(d, x, y)) return;
  }
}
function tryMove(d, nx, ny) {
  if (nx < DOT_R || ny < DOT_R || nx > WORLD_W - DOT_R || ny > WORLD_H - DOT_R) return false;
  if (walls.some(w => circleHits(nx, ny, DOT_R, w))) return false;
  for (const b of blocks) {
    if (!circleHits(nx, ny, DOT_R, b)) continue;
    if (b !== d.pushBlock) return false;
    // Shove along the dominant axis, but cover must keep a full lane open on every side.
    const dx = nx - d.x, dy = ny - d.y, horiz = Math.abs(dx) >= Math.abs(dy);
    const moved = { x: b.x + (horiz ? dx : 0), y: b.y + (horiz ? 0 : dy), w: b.w, h: b.h };
    if (!inBounds(moved, LANE) || walls.some(w => overlap(moved, w, LANE)) || blocks.some(o => o !== b && overlap(moved, o, LANE))
        || dots.some(o => o !== d && o.alive && circleHits(o.x, o.y, DOT_R + .05, moved))) { d.pushBlock = null; return false; }
    b.x = moved.x; b.y = moved.y;
    if (circleHits(nx, ny, DOT_R, b)) return false;
  }
  d.x = nx; d.y = ny; return true;
}
function respawn(d) {
  for (let i = 0; i < 40; i++) {
    const x = d.team === 'blue' ? rand(.5, 1.6) : rand(11.4, 12.5), y = rand(.6, 8.8);
    if (openSpot(x, y, DOT_R + .1) && !dots.some(o => o !== d && o.alive && Math.hypot(o.x - x, o.y - y) < .8)) {
      Object.assign(d, { x, y, vx: 0, vy: 0, hp: MAX_HP, alive: true, target: null, inCone: null, face: d.team === 'blue' ? 0 : Math.PI });
      if (Math.random() < .65) {
        const choices = Object.keys(STYLES).filter(style => style !== d.style);
        d.style = choices[Math.floor(Math.random() * choices.length)]; d.st = STYLES[d.style];
      }
      newWaypoint(d); return;
    }
  }
  d.respawn = .3;
}
function followPath(d, speed) {
  while (d.path && d.path.length && Math.hypot(d.path[0][0] - d.x, d.path[0][1] - d.y) < .25) d.path.shift();
  if (!d.path || !d.path.length) return [0, 0];
  const dx = d.path[0][0] - d.x, dy = d.path[0][1] - d.y, dist = Math.hypot(dx, dy) || 1;
  return [dx / dist * speed, dy / dist * speed];
}
function update(dt) {
  for (const d of dots) {
    if (!d.alive) { d.respawn -= dt; if (d.respawn <= 0) respawn(d); continue; }
    d.hit = Math.max(0, d.hit - dt * 5);
    const st = d.st;
    // Track the nearest opponent in sight; the cone turns toward it.
    const seen = enemyOf(d).map(e => ({ e, dist: Math.hypot(e.x - d.x, e.y - d.y) }))
      .filter(o => o.dist <= SIGHT && clearLine(d, o.e)).sort((a, b) => a.dist - b.dist);
    d.target = seen.length ? seen[0].e : null;
    // Fire only at an enemy that is inside this operator's own aim cone right now.
    const inCone = seen.filter(o => o.dist <= st.range + DOT_R &&
      Math.abs(angleDiff(d.face, Math.atan2(o.e.y - d.y, o.e.x - d.x))) <= st.half + Math.atan2(DOT_R, o.dist));
    d.inCone = inCone.length ? inCone[0].e : null;
    d.cd -= dt;
    if (d.inCone && d.cd <= 0) {
      const tg = d.inCone, ang = Math.atan2(tg.y - d.y, tg.x - d.x);
      for (let p = 0; p < st.pellets; p++) {
        const hit = Math.random() < st.acc, spread = st.pellets > 1 ? (p - (st.pellets - 1) / 2) * st.half * .6 : 0;
        const off = hit ? 0 : rand(.35, .7) * (Math.random() < .5 ? -1 : 1);
        const reach = Math.hypot(tg.x - d.x, tg.y - d.y);
        const ex = hit ? tg.x : d.x + Math.cos(ang + spread) * reach - Math.sin(ang) * off;
        const ey = hit ? tg.y : d.y + Math.sin(ang + spread) * reach + Math.cos(ang) * off;
        bullets.push({ from: d, target: tg, x0: d.x, y0: d.y, ex, ey, hit, dmg: st.dmg, t: 0, sniper: d.style === 'SNIPER' });
      }
      d.cd = st.cd * rand(.9, 1.1);
    }
    let wantX = 0, wantY = 0, wantFace = Math.atan2(d.vy, d.vx);
    if (d.target) {
      const ang = Math.atan2(d.target.y - d.y, d.target.x - d.x), dist = Math.hypot(d.target.x - d.x, d.target.y - d.y);
      wantFace = ang;
      d.strafeT -= dt; if (d.strafeT <= 0) { d.strafe *= -1; d.strafeT = rand(.8, 1.8); }
      const sx = -Math.sin(ang) * d.strafe * .35, sy = Math.cos(ang) * d.strafe * .35;
      if (dist > st.range * .85) {
        // Out of reach for this weapon: route toward the enemy to bring it into the cone.
        d.chaseT -= dt;
        if (d.chaseT <= 0 || !d.path || !d.path.length) { d.path = findPath(d, d.target.x, d.target.y) || null; d.pushBlock = null; d.chaseT = .6; }
        [wantX, wantY] = followPath(d, st.speed);
      } else if (dist < st.keep) {
        wantX = -Math.cos(ang) * st.speed * .7 + sx; wantY = -Math.sin(ang) * st.speed * .7 + sy;
      } else { wantX = sx; wantY = sy; }
    } else {
      if (!d.path || !d.path.length) newWaypoint(d);
      [wantX, wantY] = followPath(d, st.speed);
    }
    if (Math.hypot(d.vx, d.vy) > .05 || d.target) {
      const turn = d.st.turn * dt, diff = angleDiff(d.face, wantFace);
      d.face += Math.abs(diff) <= turn ? diff : Math.sign(diff) * turn;
    }
    // Smooth steering instead of instant direction flips.
    const k = Math.min(1, dt * 4);
    d.vx += (wantX - d.vx) * k; d.vy += (wantY - d.vy) * k;
    const nx = d.x + d.vx * dt, ny = d.y + d.vy * dt;
    if (!tryMove(d, nx, ny) && !tryMove(d, nx, d.y) && !tryMove(d, d.x, ny)) {
      d.vx *= .3; d.vy *= .3;
      d.stuck = (d.stuck || 0) + dt;
      if (d.stuck > .25) { if (d.target) { d.strafe *= -1; d.chaseT = 0; d.stuck = 0; } else newWaypoint(d); }
    } else d.stuck = 0;
    // Watchdog: a roaming operator that has barely moved for a second picks a new route.
    d.watch = (d.watch || 0) + dt;
    if (d.watch > 1) {
      if (!d.target && Math.hypot(d.x - (d.wpx ?? d.x), d.y - (d.wpy ?? d.y)) < .3) newWaypoint(d);
      d.watch = 0; d.wpx = d.x; d.wpy = d.y;
    }
  }
  for (let i = 0; i < dots.length; i++) for (let j = i + 1; j < dots.length; j++) {
    const a = dots[i], b = dots[j];
    if (!a.alive || !b.alive) continue;
    const dx = b.x - a.x, dy = b.y - a.y, dd = Math.hypot(dx, dy) || .001, over = DOT_R * 2 - dd;
    if (over <= 0) continue;
    const ux = dx / dd * over / 2, uy = dy / dd * over / 2;
    if (openSpot(a.x - ux, a.y - uy, DOT_R)) { a.x -= ux; a.y -= uy; }
    if (openSpot(b.x + ux, b.y + uy, DOT_R)) { b.x += ux; b.y += uy; }
  }
  for (const b of bullets) {
    b.t += dt / (b.sniper ? .1 : .14);
    if (b.t >= 1 && !b.done) {
      b.done = true; const t = b.target;
      if (b.hit && t.alive) {
        t.hp -= b.dmg; t.hit = 1;
        if (t.hp <= 0) {
          t.alive = false; t.respawn = 2.2; score[b.from.team] += 1;
          bursts.push({ x: t.x, y: t.y, team: t.team, t: 0 });
        }
      }
    }
  }
  while (bullets.length && bullets[0].done) bullets.shift();
  for (const s of bursts) s.t += dt / .7;
  while (bursts.length && bursts[0].t >= 1) bursts.shift();
}
function draw() {
  ctx.clearRect(0, 0, W, H);
  const pad = 10, top = 10;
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
  for (const b of blocks) {
    ctx.fillStyle = RED; ctx.strokeStyle = '#FFB84D'; ctx.lineWidth = 1.5;
    ctx.fillRect(X(b.x), Y(b.y + b.h), b.w * s, b.h * s);
    ctx.strokeRect(X(b.x), Y(b.y + b.h), b.w * s, b.h * s);
  }
  // Aim cones (canvas y is flipped, so negate angles).
  for (const d of dots) {
    if (!d.alive) continue;
    const rgb = d.team === 'blue' ? '56,189,248' : '244,83,56', on = !!d.inCone;
    ctx.fillStyle = `rgba(${rgb},${on ? .24 : .08})`; ctx.strokeStyle = `rgba(${rgb},${on ? .75 : .28})`; ctx.lineWidth = on ? 1.5 : 1;
    // Cast the cone as a fan of rays so it stops at walls and cover.
    const n = Math.max(8, Math.ceil(d.st.half * 2 / (1.5 * DEG)));
    ctx.beginPath(); ctx.moveTo(X(d.x), Y(d.y));
    for (let i = 0; i <= n; i++) {
      const a = d.face - d.st.half + (2 * d.st.half * i) / n, len = rayDist(d.x, d.y, a, d.st.range);
      ctx.lineTo(X(d.x + Math.cos(a) * len), Y(d.y + Math.sin(a) * len));
    }
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  ctx.lineCap = 'round';
  for (const b of bullets) {
    const k = Math.min(1, b.t), k0 = Math.max(0, k - .35);
    const x0 = b.x0 + (b.ex - b.x0) * k0, y0 = b.y0 + (b.ey - b.y0) * k0, x1 = b.x0 + (b.ex - b.x0) * k, y1 = b.y0 + (b.ey - b.y0) * k;
    ctx.strokeStyle = b.from.team === 'blue' ? 'rgba(186,236,255,.95)' : 'rgba(255,214,160,.95)'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(X(x0), Y(y0)); ctx.lineTo(X(x1), Y(y1)); ctx.stroke();
  }
  for (const b of bursts) {
    ctx.strokeStyle = b.team === 'blue' ? `rgba(56,189,248,${1 - b.t})` : `rgba(244,83,56,${1 - b.t})`; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X(b.x), Y(b.y), (.3 + b.t * 1.1) * s, 0, 2 * Math.PI); ctx.stroke();
  }
  const rad = Math.max(5, DOT_R * s * .9);
  for (const d of dots) {
    if (!d.alive) continue;
    ctx.fillStyle = d.hit > .5 ? '#FFFFFF' : (d.team === 'blue' ? BLUE : RED); ctx.strokeStyle = '#F5F3EE'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X(d.x), Y(d.y), rad, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,.18)'; ctx.fillRect(X(d.x) - rad, Y(d.y) - rad - 7, rad * 2, 3);
    ctx.fillStyle = d.team === 'blue' ? BLUE : RED; ctx.fillRect(X(d.x) - rad, Y(d.y) - rad - 7, rad * 2 * Math.max(0, d.hp) / MAX_HP, 3);
    ctx.font = '800 9px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(245,243,238,.75)';
    ctx.fillText(d.style, X(d.x), Y(d.y) + rad + 11);
  }
  ctx.font = '900 12px system-ui, sans-serif'; ctx.textAlign = 'right';
  const scoreX = ox + WORLD_W * s - 8, scoreY = oy + 18;
  const scoreWidth = ctx.measureText(`BLUE ${score.blue}  ·  RED ${score.red}`).width;
  ctx.fillStyle = 'rgba(12,16,22,.82)'; ctx.fillRect(scoreX - scoreWidth - 8, oy + 4, scoreWidth + 14, 20);
  ctx.fillStyle = RED; ctx.fillText(`RED ${score.red}`, scoreX, scoreY);
  const redW = ctx.measureText(`RED ${score.red}`).width;
  ctx.fillStyle = '#9AA4B2'; ctx.fillText('\u00b7', scoreX - redW - 6, scoreY);
  ctx.fillStyle = BLUE; ctx.fillText(`BLUE ${score.blue}`, scoreX - redW - 16, scoreY);
}
dots.forEach(newWaypoint);
run(dt => { update(dt); draw(); });
draw();
"""

# Symmetric layout. Every wall and cover block leaves at least one operator-width lane
# (LANE in the script) on all sides, and cover can never be shoved closer than that.
ARENA_WALLS = [
    (1.8, 1.2, 2.6, 2.4), (1.8, 7.0, 2.6, 8.2), (10.4, 1.2, 11.2, 2.4), (10.4, 7.0, 11.2, 8.2),
    (6.0, 4.1, 7.0, 5.3),
    (4.2, 2.2, 4.8, 3.6), (4.2, 5.8, 4.8, 7.2), (8.2, 2.2, 8.8, 3.6), (8.2, 5.8, 8.8, 7.2),
]
ARENA_BLOCKS = [
    (x, y, round(x + 0.65, 3), round(y + 0.65, 3))
    for x, y in ((2.6, 4.375), (9.75, 4.375), (5.75, 2.45), (6.6, 6.3), (6.175, 0.9), (6.175, 7.85))
]
# Each operator carries a weapon style (cone length and width, fire rate) from STYLES in the script.
ARENA_DOTS = [
    (1.0, 1.4, "blue", "SMG"), (1.0, 3.0, "blue", "SNIPER"), (1.0, 4.7, "blue", "RIFLE"),
    (1.0, 6.4, "blue", "SHOTGUN"), (1.0, 8.0, "blue", "RIFLE"),
    (12.0, 1.4, "red", "SHOTGUN"), (12.0, 3.0, "red", "SMG"), (12.0, 4.7, "red", "SNIPER"),
    (12.0, 6.4, "red", "RIFLE"), (12.0, 8.0, "red", "SMG"),
]

def _page(js: str, label: str) -> str:
    return (
        f"<!DOCTYPE html><html><head>{_BASE_CSS}</head><body>"
        f'<canvas id="c" role="img" aria-label="{label}"></canvas>'
        f"<script>{_BASE_JS}{js}</script></body></html>"
    )


def render_aim_cone_demo(height: int = 380) -> None:
    components.html(
        _page(_AIM_JS, "Animated operator moving and aiming a cone independently, firing when a target is inside it"),
        height=height,
    )


def render_arena_demo(height: int = 380) -> None:
    js = (
        _ARENA_JS.replace("__WALLS__", json.dumps(ARENA_WALLS))
        .replace("__BLOCKS__", json.dumps(ARENA_BLOCKS))
        .replace("__DOTS__", json.dumps(ARENA_DOTS))
    )
    components.html(_page(js, "Animated top-down firefight where operators aim, shoot and push cover"), height=height)
