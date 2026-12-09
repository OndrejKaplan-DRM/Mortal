// fx.js — komiksová krev, jiskry bloku, prach, kosti; kaňky na zemi. Čistě vizuální, vlastní RNG se semínkem zápasu.
// Textury se kreslí při startu (Canvas 2D): kapky s tmavým obrysem a odleskem, výbuchy krve, kaňky, jiskry.

import { GROUND_Y } from '../config.js';
import { createRng } from '../core/rng.js';

const POOL = 700;
const DECALS = 70;

function drawTextures() {
  const S = 64;
  const names = ['drop0', 'drop1', 'drop2', 'drop3', 'burst0', 'burst1', 'splat0', 'splat1', 'splat2', 'spark', 'dust', 'bone', 'rock', 'spear'];
  const cv = new OffscreenCanvas(S * names.length, S);
  const g = cv.getContext('2d');
  const RED = '#d8100e';
  const DARK = '#3b0204';
  const rng = createRng(5);
  const at = {};
  names.forEach((n, i) => { at[n] = { sx: i * S, sy: 0, sw: S, sh: S }; });
  const blob = (cx, cy, r, k, jit) => {
    g.beginPath();
    for (let a = 0; a <= k; a++) {
      const t = (a / k) * Math.PI * 2;
      const rr = r * (1 + (rng.next() * 2 - 1) * jit);
      const x = cx + Math.cos(t) * rr;
      const y = cy + Math.sin(t) * rr;
      if (a === 0) g.moveTo(x, y); else g.lineTo(x, y);
    }
    g.closePath();
  };
  // kapky: slza s obrysem a odleskem
  [5, 8, 12, 17].forEach((r, i) => {
    const cx = i * S + 32;
    const cy = 36;
    g.save();
    g.beginPath();
    g.moveTo(cx, cy - r * 2.1);
    g.bezierCurveTo(cx + r * 1.1, cy - r * 0.6, cx + r, cy + r, cx, cy + r);
    g.bezierCurveTo(cx - r, cy + r, cx - r * 1.1, cy - r * 0.6, cx, cy - r * 2.1);
    g.fillStyle = RED;
    g.fill();
    g.lineWidth = Math.max(1.5, r * 0.28);
    g.strokeStyle = DARK;
    g.stroke();
    g.fillStyle = 'rgba(255,235,235,0.9)';
    g.beginPath();
    g.ellipse(cx - r * 0.35, cy - r * 0.1, r * 0.22, r * 0.35, -0.4, 0, Math.PI * 2);
    g.fill();
    g.restore();
  });
  // výbuch krve (hvězda s kapkami)
  [0, 1].forEach((v) => {
    const cx = (4 + v) * S + 32;
    const cy = 32;
    g.beginPath();
    const k = 11 + v * 3;
    for (let a = 0; a <= k * 2; a++) {
      const t = (a / (k * 2)) * Math.PI * 2;
      const rr = a % 2 ? 9 + rng.next() * 5 : 20 + rng.next() * 9;
      g.lineTo(cx + Math.cos(t) * rr, cy + Math.sin(t) * rr);
    }
    g.closePath();
    g.fillStyle = RED;
    g.fill();
    g.lineWidth = 2.5;
    g.strokeStyle = DARK;
    g.stroke();
    g.fillStyle = '#ff5a4a';
    blob(cx - 3, cy - 3, 6, 9, 0.3);
    g.fill();
  });
  // kaňky na zemi (zploštělé)
  [0, 1, 2].forEach((v) => {
    const cx = (6 + v) * S + 32;
    g.save();
    g.translate(cx, 40);
    g.scale(1, 0.38);
    blob(0, 0, 18 + v * 4, 14, 0.25);
    g.fillStyle = '#a10a0a';
    g.fill();
    g.lineWidth = 3;
    g.strokeStyle = DARK;
    g.stroke();
    for (let d = 0; d < 4; d++) {
      blob((rng.next() * 2 - 1) * 26, (rng.next() * 2 - 1) * 14, 3 + rng.next() * 3, 7, 0.2);
      g.fill();
    }
    g.restore();
  });
  // jiskra bloku
  g.save();
  g.translate(9 * S + 32, 32);
  g.fillStyle = '#fff6b0';
  g.strokeStyle = '#ff9a1a';
  g.lineWidth = 2;
  g.beginPath();
  for (let a = 0; a <= 16; a++) {
    const t = (a / 16) * Math.PI * 2;
    const rr = a % 2 ? 5 : 16;
    g.lineTo(Math.cos(t) * rr, Math.sin(t) * rr);
  }
  g.closePath();
  g.fill();
  g.stroke();
  g.restore();
  // prach
  const grd = g.createRadialGradient(10 * S + 32, 32, 2, 10 * S + 32, 32, 26);
  grd.addColorStop(0, 'rgba(200,190,170,0.9)');
  grd.addColorStop(1, 'rgba(200,190,170,0)');
  g.fillStyle = grd;
  g.fillRect(10 * S, 0, S, S);
  // kost (komiksová)
  g.save();
  g.translate(11 * S + 32, 32);
  g.rotate(-0.5);
  g.fillStyle = '#f3ead2';
  g.strokeStyle = '#3a2a1a';
  g.lineWidth = 2.5;
  g.beginPath();
  g.roundRect(-16, -4, 32, 8, 3);
  for (const sx of [-18, 18]) for (const sy of [-5, 5]) { g.moveTo(sx + 5, sy); g.arc(sx, sy, 5, 0, Math.PI * 2); }
  g.fill();
  g.stroke();
  g.restore();
  // kámen
  g.save();
  g.translate(12 * S + 32, 32);
  blob(0, 0, 14, 9, 0.28);
  g.fillStyle = '#7d7468';
  g.fill();
  g.lineWidth = 2.5;
  g.strokeStyle = '#2a251f';
  g.stroke();
  g.fillStyle = '#a59b8c';
  blob(-4, -4, 5, 7, 0.3);
  g.fill();
  g.restore();
  // oštěp (vodorovně, hrot vpravo)
  g.save();
  g.translate(13 * S, 32);
  g.fillStyle = '#7a5530';
  g.fillRect(2, -1.5, 46, 3);
  g.fillStyle = '#cfd6dc';
  g.strokeStyle = '#3c4248';
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(48, -5);
  g.lineTo(62, 0);
  g.lineTo(48, 5);
  g.closePath();
  g.fill();
  g.stroke();
  g.restore();
  return { cv, at };
}

export function createFx(renderer) {
  const { cv, at } = drawTextures();
  const getTex = renderer.rgbaTexture('fx', cv, cv.width, cv.height);
  const parts = Array.from({ length: POOL }, () => ({ live: false }));
  const decals = [];
  let rng = createRng(1);
  let level = 'comic';

  function spawn(o) {
    const p = parts.find((q) => !q.live);
    if (!p) return null;
    Object.assign(p, { live: true, rot: 0, vr: 0, g: 0.35, life: 60, t: 0, size: 1, alpha: 1, ground: 'splat', ...o });
    return p;
  }

  function blood(x, y, dir, amount) {
    if (level === 'off') return;
    const k = level === 'mild' ? 0.35 : 1;
    const n = Math.round(amount * k);
    for (let i = 0; i < n; i++) {
      const sp = 2 + rng.next() * 5.5;
      const ang = (rng.next() * 1.4 - 0.25) * (Math.PI / 2);
      spawn({ type: `drop${rng.int(0, 3)}`, x, y, vx: dir * Math.cos(ang) * sp, vy: Math.sin(ang) * sp + 2, size: 0.4 + rng.next() * 0.6, life: 90 });
    }
    if (amount >= 10 && level === 'comic') spawn({ type: `burst${rng.int(0, 1)}`, x, y, vx: 0, vy: 0, g: 0, life: 10, size: 0.6 + amount / 40, ground: null });
  }

  return {
    setLevel(l) { level = l; },
    reset(seed) { rng = createRng(seed); parts.forEach((p) => { p.live = false; }); decals.length = 0; },
    blood,
    spark(x, y) { spawn({ type: 'spark', x, y, vx: 0, vy: 0, g: 0, life: 8, size: 0.9, ground: null }); },
    dust(x, y, n = 4) {
      for (let i = 0; i < n; i++) spawn({ type: 'dust', x: x + (rng.next() * 2 - 1) * 14, y: y + 4, vx: (rng.next() * 2 - 1) * 1.2, vy: 0.3 + rng.next() * 0.6, g: 0, life: 26, size: 0.6 + rng.next() * 0.4, alpha: 0.8, ground: null });
    },
    gibs(x, y, dir, n = 10) {
      for (let i = 0; i < n; i++) {
        spawn({ type: rng.chance(0.5) ? 'bone' : `drop${rng.int(2, 3)}`, x, y: y + rng.next() * 60, vx: dir * (1 + rng.next() * 6) * (rng.chance(0.3) ? -1 : 1), vy: 4 + rng.next() * 8, vr: (rng.next() * 2 - 1) * 0.4, size: 0.5 + rng.next() * 0.5, life: 140, ground: 'stay' });
      }
      blood(x, y + 60, dir, 40);
    },
    rocks(x, y, dir, n = 4) {
      for (let i = 0; i < n; i++) spawn({ type: 'rock', x, y, vx: dir * rng.next() * 3, vy: 3 + rng.next() * 5, vr: (rng.next() * 2 - 1) * 0.3, size: 0.25 + rng.next() * 0.3, life: 50, ground: null });
    },
    update() {
      for (const p of parts) {
        if (!p.live) continue;
        p.t++;
        p.vy -= p.g;
        p.x += p.vx;
        p.y += p.vy;
        p.rot += p.vr;
        if (p.type.startsWith('drop')) p.rot = Math.atan2(-p.vx, p.vy) + Math.PI;
        if (p.y <= 0 && p.g > 0) {
          if (p.ground === 'splat' && level !== 'off') {
            decals.push({ type: `splat${rng.int(0, 2)}`, x: p.x, size: 0.35 + p.size * 0.6 });
            if (decals.length > DECALS) decals.shift();
            p.live = false;
          } else if (p.ground === 'stay') {
            p.y = 0;
            p.vx *= 0.6;
            p.vy = Math.abs(p.vy) > 2 ? -p.vy * 0.35 : 0;
            p.vr *= 0.6;
          } else {
            p.live = false;
          }
        }
        if (p.t >= p.life) p.live = false;
      }
    },
    /** Kaňky na zemi (pod bojovníky). */
    drawDecals(cam) {
      const t = getTex();
      for (const d of decals) {
        const a = at[d.type];
        const w = 64 * d.size;
        renderer.draw(t, { ...a, x: d.x - cam.x - w / 2, y: GROUND_Y - 24 * d.size, w, h: 64 * d.size });
      }
    },
    draw(cam) {
      const t = getTex();
      for (const p of parts) {
        if (!p.live) continue;
        const a = at[p.type];
        const w = 64 * p.size;
        const alpha = p.type === 'dust' ? p.alpha * (1 - p.t / p.life) : p.alpha;
        renderer.draw(t, { ...a, x: p.x - cam.x - w / 2, y: GROUND_Y - p.y - w / 2, w, h: w, angle: p.rot, alpha });
      }
    },
    sprite(name, x, y, { flipX = false, size = 1, angle = 0 } = {}, cam) {
      const a = at[name];
      const w = 64 * size;
      renderer.draw(getTex(), { ...a, x: x - cam.x - w / 2, y: GROUND_Y - y - w / 2, w, h: w, flipX, angle });
    },
    get count() { return parts.filter((p) => p.live).length; },
  };
}
