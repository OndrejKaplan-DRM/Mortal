// data.js — načtení bojovníka (fighter.json + společné pohyby + sprites.json) a překlad pohybů na frame data.
// Pohyb: sekvence snímků animace s délkami ve snímcích simulace, zásahy s aktivními snímky a boxy.

import { decodeIndexPNG } from '../render/gl.js';
import { parseCommand } from '../core/commands.js';

/** Vrchol pro konkrétní končetinu: snímek, kde se box nejvíc vzdálí od své polohy v 1. snímku (vůči trupu). */
export function peakFor(anim, box, sprites) {
  if (!box || Array.isArray(box)) return anim.peak;
  const rel = (fid) => {
    const fr = sprites.frames[fid];
    const b = fr.hit[box];
    const t = fr.hurt.torso;
    if (!b || !t) return null;
    return [(b[0] + b[2] - t[0] - t[2]) / 2, (b[1] + b[3] - t[1] - t[3]) / 2];
  };
  const r0 = rel(anim.frames[0]);
  if (!r0) return anim.peak;
  let best = -1;
  let bi = anim.peak;
  anim.frames.forEach((fid, k) => {
    const r = rel(fid);
    const d = r ? Math.hypot(r[0] - r0[0], r[1] - r0[1]) : -1;
    if (d > best) { best = d; bi = k; }
  });
  return bi;
}

/** 'peak' | 'peak+1' | [a, b] | ['peak', 'peak+1'] → [od, do] indexy snímků animace */
function resolveFrames(spec, anim, peak = anim.peak) {
  const one = (v) => {
    if (typeof v === 'number') return v;
    const m = /^peak([+-]\d+)?$/.exec(v);
    if (!m) throw new Error(`Unknown hit frame: ${v}`);
    return Math.max(0, Math.min(anim.frames.length - 1, peak + Number(m[1] || 0)));
  };
  if (Array.isArray(spec)) return [one(spec[0]), one(spec[1] ?? spec[0])];
  const f = one(spec);
  return [f, f];
}

export function compileMove(name, def, sprites) {
  const anim = sprites.anims[def.anim];
  if (!anim) throw new Error(`Move ${name}: animation ${def.anim} missing in sprites`);
  const n = anim.frames.length;
  const ticks = def.ticks ? def.ticks.slice(0, n) : anim.ticks.slice();
  while (ticks.length < n) ticks.push(ticks[ticks.length - 1] || 4);
  const scale = def.speed ? 1 / def.speed : 1;
  for (let i = 0; i < n; i++) ticks[i] = Math.max(1, Math.round(ticks[i] * scale));
  const start = [];
  let t = 0;
  for (let i = 0; i < n; i++) { start.push(t); t += ticks[i]; }
  const hits = (def.hits || []).map((h, i) => {
    const [f0, f1] = resolveFrames(h.f ?? 'peak', anim, peakFor(anim, h.box, sprites));
    return { ...h, idx: i, f0, f1, t0: start[f0], t1: start[f1] + ticks[f1], box: h.box || anim.peakBox };
  });
  return {
    name, ...def, anim: def.anim, frames: anim.frames, ticks, start, total: t, hits,
    startup: hits.length ? hits[0].t0 : 0,
    cmd: def.input ? parseCommand(def.input) : null,
  };
}

/** Sloučí společné pohyby se speciálními pohyby bojovníka (bojovník má přednost). */
function mergeMove(c, f) {
  const m = { ...c, ...f };
  if (f?.hitMod) {
    m.hits = (m.hits || []).map((h) => ({ ...h, ...f.hitMod }));
    delete m.hitMod;
  }
  return m;
}

export function mergeDefs(common, fighter) {
  return {
    ...common, ...fighter,
    stats: { ...common.stats, ...fighter.stats },
    // pohyby po položkách: bojovník může jen doplnit vlastnost společného pohybu (např. pancíř Behemotha)
    // hitMod = úprava všech zásahů společného pohybu (delší dosah obra) bez přepsání celého pole hits
    moves: Object.fromEntries([...new Set([...Object.keys(common.moves || {}), ...Object.keys(fighter.moves || {})])]
      .map((k) => [k, mergeMove((common.moves || {})[k], (fighter.moves || {})[k])])),
    commands: [...(fighter.commands || []), ...(common.commands || [])],
  };
}

export async function loadFighter(renderer, base, id, common, fetchJSON, fetchBlob) {
  const def = mergeDefs(common, await fetchJSON(`${base}/fighters/${id}/fighter.json`));
  const sprites = await fetchJSON(`${base}/fighters/${id}/sprites.json`);
  const pages = [];
  const cpuPages = []; // kopie indexů pro editor spritů a obnovu po ztrátě kontextu
  for (const [i, p] of sprites.pages.entries()) {
    const img = await decodeIndexPNG(await fetchBlob(`${base}/fighters/${id}/${p.file}`));
    cpuPages.push(img);
    pages.push(renderer.indexTexture(`fighter:${id}:${i}`, img.data, img.w, img.h));
  }
  const moves = {};
  for (const [name, m] of Object.entries(def.moves)) {
    if (!sprites.anims[m.anim]) {
      console.warn(`${id}: move ${name} has no animation ${m.anim}, skipped`);
      continue;
    }
    moves[name] = compileMove(name, m, sprites);
  }
  return { id, def, sprites, pages, cpuPages, moves, commands: prepareCommands(def, moves), palettes: sprites.palettes };
}

/** Příkazy bojovníka s rozpoznanými vstupy; delší posloupnost má přednost (B,F,B+HP se nesmí přečíst jako B,F+HP). */
export function prepareCommands(def, moves) {
  return def.commands
    .filter((c) => moves[c.move])
    .map((c) => ({ ...c, parsed: parseCommand(c.input) }))
    .sort((a, b) => b.parsed.steps.length - a.parsed.steps.length);
}
