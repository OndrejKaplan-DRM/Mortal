// fx.js — krev ve stylu realistického komiksu (hodně): kapky, proudy, korunky výstřiku, mlha, krvácení po těžkém
// zásahu, kaňky na zemi, které se slévají do kaluží a s časem tmavnou; jiskry bloku, prach, kosti a kusy masa.
// Čistě vizuální, vlastní RNG se semínkem zápasu.
// Textury jsou v fxtex.js; tady je jen stav částic (pole s pevnou velikostí, bez alokací za běhu).

import { GROUND_Y } from '../config.js';
import { createRng } from '../core/rng.js';
import { drawFxTextures } from './fxtex.js';

const POOL = 900;
const DECALS = 120;
const BLOOD_FULL = 2.2; // plná krev schválně přehnaná proti datům pohybu (Ondřej 2026-12-10: „víc“)
const BLOOD_MILD = 0.3;

function spawn(st, o) {
  const p = st.parts.find((q) => !q.live);
  if (!p) return null;
  Object.assign(p, { live: true, rot: 0, vr: 0, g: 0.35, life: 60, t: 0, size: 1, grow: 0, alpha: 1, fade: false, ground: 'splat', ...o });
  return p;
}

/** Dopad kapky: blízké kaňky se slévají do kaluže, jinak nová kaňka (mírně v hloubce podlahy). */
function stain(st, x, size) {
  const { rng, decals } = st;
  const near = decals.find((d) => Math.abs(d.x - x) < 9 + 14 * d.size);
  if (near && rng.chance(0.75)) { near.size = Math.min(1.15, near.size + 0.03 * size + 0.01); near.age = Math.min(near.age, 120); return; }
  decals.push({ type: `splat${rng.int(0, 3)}`, x, dy: rng.next() * 9 - 3, size, flip: rng.chance(0.5), age: 0 });
  if (decals.length > DECALS) { // pryč jde nejmenší kaňka, ne nejstarší: kaluže zůstanou
    let k = 0;
    for (let i = 1; i < decals.length - 1; i++) if (decals[i].size < decals[k].size) k = i;
    decals.splice(k, 1);
  }
}

/** Krev z rány: hodně drobných kapek a málo velkých, rychlé jako šmouhy; u silných zásahů mlha. */
function blood(st, x, y, dir, amount) {
  if (st.level === 'off') return;
  const { rng } = st;
  const n = Math.round(amount * (st.level === 'mild' ? BLOOD_MILD : BLOOD_FULL));
  for (let i = 0; i < n; i++) {
    const sp = 1.5 + rng.next() * 6.5;
    const ang = (rng.next() * 1.5 - 0.3) * (Math.PI / 2);
    const fast = sp > 5.5;
    const r = rng.next();
    spawn(st, { type: fast ? `streak${rng.int(0, 1)}` : `drop${Math.min(3, Math.floor(r * r * 4))}`, x, y,
      vx: dir * Math.cos(ang) * sp, vy: Math.sin(ang) * sp + 1.5, size: fast ? 0.4 + rng.next() * 0.25 : 0.2 + r * r * 0.42, life: 100 });
  }
  if (st.level === 'mild' || amount < 4) return;
  spawn(st, { type: `burst${rng.int(0, 1)}`, x, y, vx: dir * 0.6, vy: 0, g: 0, rot: rng.next() * Math.PI * 2, vr: (rng.next() * 2 - 1) * 0.05,
    life: 9, size: Math.min(1.3, 0.45 + amount / 40), grow: 0.035, fade: true, ground: null });
  for (let s = 0; s < Math.floor(amount / 7); s++) { // proudy (tepenný výstřik), na zemi z nich jsou větší kaňky
    const ang = (0.15 + rng.next() * 0.9) * (Math.PI / 2);
    const sp = 4 + rng.next() * 3.5;
    spawn(st, { type: `stream${rng.int(0, 1)}`, x, y, vx: dir * Math.cos(ang) * sp, vy: Math.sin(ang) * sp + 1, size: 0.55 + rng.next() * 0.45, life: 70 });
  }
  if (amount < 6) return;
  for (let m = 0; m < Math.min(4, 1 + amount / 10); m++) {
    spawn(st, { type: `mist${rng.int(0, 1)}`, x: x + dir * m * 6, y: y + (rng.next() * 2 - 1) * 8, vx: dir * (0.4 + rng.next() * 0.8),
      vy: 0.2 + rng.next() * 0.4, g: 0, life: 22 + rng.int(0, 10), size: 0.45 + amount / 60, grow: 0.025, fade: true, ground: null });
  }
}

/** Rozpad těla: zlomené kosti, žebra, kusy masa (zůstanou ležet) a hodně krve. */
function gibs(st, x, y, dir, n) {
  const { rng } = st;
  for (let i = 0; i < n; i++) {
    const kind = rng.next();
    spawn(st, { type: kind < 0.3 ? 'bone' : kind < 0.45 ? 'rib' : `chunk${rng.int(0, 1)}`, x, y: y + rng.next() * 60,
      vx: dir * (1 + rng.next() * 6) * (rng.chance(0.3) ? -1 : 1), vy: 4 + rng.next() * 8, vr: (rng.next() * 2 - 1) * 0.4,
      size: 0.3 + rng.next() * 0.35, life: 900, ground: 'stay' });
  }
  blood(st, x, y + 60, dir, 44);
}

/** Dopad na zem: kapka udělá kaňku, kus těla poskočí a zůstane, zbytek zmizí. */
function land(st, p) {
  if (p.ground === 'splat' && st.level !== 'off') {
    stain(st, p.x, (p.type.startsWith('stream') ? 0.3 : 0.15) + p.size * 0.45);
    p.live = false;
  } else if (p.ground === 'stay') {
    if (p.vy < -3 && p.type.startsWith('chunk')) stain(st, p.x, 0.45);
    p.y = 0;
    p.vx *= 0.6;
    p.vy = Math.abs(p.vy) > 2 ? -p.vy * 0.3 : 0;
    p.vr *= 0.6;
  } else {
    p.live = false;
  }
}

/** Krvácení po těžkém zásahu: z hlavy padá kapka každé 3 snímky (stopa za vymrštěným soupeřem). */
function bleed(st) {
  for (let i = st.bleeders.length - 1; i >= 0; i--) {
    const b = st.bleeders[i];
    if (b.t-- <= 0) { st.bleeders.splice(i, 1); continue; }
    if (b.t % 3 || st.level === 'off') continue;
    const [x, y] = b.get();
    const r = st.rng.next();
    spawn(st, { type: `drop${Math.min(3, Math.floor(r * r * 3))}`, x, y, vx: b.dir * (0.3 + r) * -1, vy: 0.5 + r, size: 0.22 + r * 0.25, life: 100 });
  }
}

function step(st) {
  bleed(st);
  for (const d of st.decals) d.age++;
  for (const p of st.parts) {
    if (!p.live) continue;
    p.t++;
    p.vy -= p.g;
    p.x += p.vx;
    p.y += p.vy;
    p.rot += p.vr;
    p.size += p.grow;
    if (/^(drop|streak|stream)/.test(p.type)) p.rot = Math.atan2(-p.vx, p.vy) + Math.PI;
    if (p.y <= 0 && p.g > 0) land(st, p);
    if (p.t >= p.life) p.live = false;
  }
}

export function createFx(renderer) {
  const { cv, at } = drawFxTextures();
  const getTex = renderer.rgbaTexture('fx', cv, cv.width, cv.height);
  const st = { parts: Array.from({ length: POOL }, () => ({ live: false })), decals: [], bleeders: [], rng: createRng(1), level: 'full' };
  const put = (name, x, y, w, h, o) => renderer.draw(getTex(), { ...at[name], x, y, w, h, ...o });

  return {
    setLevel(l) { st.level = l === 'comic' ? 'full' : l; },
    reset(seed) { st.rng = createRng(seed); st.parts.forEach((p) => { p.live = false; }); st.decals.length = 0; st.bleeders.length = 0; },
    blood: (x, y, dir, amount) => blood(st, x, y, dir, amount),
    /** Rána krvácí ještě `frames` snímků; get() vrací aktuální [x, y] rány (např. hlavu vymrštěného soupeře). */
    bleed(get, dir, frames = 40) { if (st.level !== 'off') st.bleeders.push({ get, dir, t: frames }); },
    spark(x, y) { spawn(st, { type: 'spark', x, y, vx: 0, vy: 0, g: 0, life: 8, size: 0.9, ground: null }); },
    dust(x, y, n = 4) {
      const { rng } = st;
      for (let i = 0; i < n; i++) {
        spawn(st, { type: 'dust', x: x + (rng.next() * 2 - 1) * 14, y: y + 4, vx: (rng.next() * 2 - 1) * 1.2, vy: 0.3 + rng.next() * 0.6,
          g: 0, life: 26, size: 0.6 + rng.next() * 0.4, alpha: 0.8, fade: true, ground: null });
      }
    },
    gibs: (x, y, dir, n = 10) => gibs(st, x, y, dir, n),
    rocks(x, y, dir, n = 4) {
      const { rng } = st;
      for (let i = 0; i < n; i++) {
        spawn(st, { type: 'rock', x, y, vx: dir * rng.next() * 3, vy: 3 + rng.next() * 5, vr: (rng.next() * 2 - 1) * 0.3,
          size: 0.25 + rng.next() * 0.3, life: 50, ground: null });
      }
    },
    update: () => step(st),
    /** Kaňky na zemi (pod bojovníky); s věkem tmavnou jako srážející se krev. */
    drawDecals(cam) {
      for (const d of st.decals) {
        const w = 64 * d.size;
        const k = Math.min(1, d.age / 900);
        put(d.type, d.x - cam.x - w / 2, GROUND_Y + d.dy - 40 * d.size, w, w, { flipX: d.flip, tint: k > 0 ? [1 - 0.45 * k, 1 - 0.55 * k, 1 - 0.55 * k, -1] : null });
      }
    },
    draw(cam) {
      for (const p of st.parts) {
        if (!p.live) continue;
        const w = 64 * p.size;
        put(p.type, p.x - cam.x - w / 2, GROUND_Y - p.y - w / 2, w, w, { angle: p.rot, alpha: p.fade ? p.alpha * (1 - p.t / p.life) : p.alpha });
      }
    },
    sprite(name, x, y, { flipX = false, size = 1, angle = 0 } = {}, cam) {
      const w = 64 * size;
      put(name, x - cam.x - w / 2, GROUND_Y - y - w / 2, w, w, { flipX, angle });
    },
    get count() { return st.parts.filter((p) => p.live).length; },
  };
}
