// main.js — start hry: kontrola schopností, nastavení, renderer, písma, zvuk, načtení bojovníků a arén, obrazovky, smyčka 60 Hz,
// panel std-shell (F10), vývojářský režim (#dev) a háček window.__mortal pro testy.

import { createAudio } from './audio/audio.js';
import { BTN, DIR, START } from './config.js';
import { createInput } from './core/input.js';
import { createLoop } from './core/loop.js';
import { createRng } from './core/rng.js';
import { createDevTools } from './dev/dev.js';
import { loadFighter } from './fight/data.js';
import { createFightView } from './fight/view.js';
import { createFx } from './fight/fx.js';
import { createFont, loadFontFace, RANGES } from './render/font.js';
import { createRenderer } from './render/renderer.js';
import { makeSettings } from './settings.js';
import { loadStage } from './stage/stage.js';
import { checkCapabilities, createDisposer, urlFlags } from './std/std-core.js';
import { mountShell } from './std/std-shell.js';
import { FIGHT } from './ui/fightscreen.js';
import { createHud } from './ui/hud.js';
import { SCREENS } from './ui/screens.js';

/* global __BUILD__ */
const BUILD = typeof __BUILD__ !== 'undefined' ? __BUILD__ : { version: 'dev', commit: '', date: '' };
const BASE = 'assets';

const fetchJSON = async (u) => {
  const r = await fetch(u);
  if (!r.ok) throw new Error(`${u}: ${r.status}`);
  return r.json();
};
const fetchBlob = async (u) => {
  const r = await fetch(u);
  if (!r.ok) throw new Error(`${u}: ${r.status}`);
  return r.blob();
};
const loadImage = async (u) => createImageBitmap(await fetchBlob(u), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });

function status(text) {
  const el = document.getElementById('status');
  if (el) el.textContent = text;
}

async function boot() {
  const caps = checkCapabilities({ needWebGL2: true });
  if (!caps.ok) { status(caps.problems.join(' ')); return; }
  const disposer = createDisposer();
  const settings = makeSettings();
  const flags = urlFlags();
  const canvas = document.getElementById('screen');
  const renderer = createRenderer(canvas, { fbScale: settings.get('video.fbScale'), scaleMode: settings.get('video.scale') });
  settings.onChange((k, v) => { if (k === 'video.scale') renderer.setScaleMode(v); });

  status('Loading fonts…');
  await Promise.all([
    loadFontFace('MortalTitle', `${BASE}/fonts/cinzel-latin-ext-900-normal.woff2`, 900, RANGES.latinExt),
    loadFontFace('MortalTitle', `${BASE}/fonts/cinzel-latin-900-normal.woff2`, 900, RANGES.latin),
    loadFontFace('MortalHud', `${BASE}/fonts/oswald-latin-ext-600-normal.woff2`, 600, RANGES.latinExt),
    loadFontFace('MortalHud', `${BASE}/fonts/oswald-latin-600-normal.woff2`, 600, RANGES.latin),
  ]);
  const fonts = {
    logo: createFont(renderer, 'logo', { family: 'MortalTitle, serif', size: 64, weight: 900, outline: 3, shadow: 3 }),
    banner: createFont(renderer, 'banner', { family: 'MortalTitle, serif', size: 40, weight: 900, outline: 3, shadow: 2 }),
    title: createFont(renderer, 'title', { family: 'MortalTitle, serif', size: 24, weight: 900, outline: 2, shadow: 2 }),
    menu: createFont(renderer, 'menu', { family: 'MortalHud, sans-serif', size: 16, weight: 600, outline: 2, shadow: 1 }),
    hud: createFont(renderer, 'hud', { family: 'MortalHud, sans-serif', size: 13, weight: 600, outline: 2, shadow: 1 }),
    timer: createFont(renderer, 'timer', { family: 'MortalHud, sans-serif', size: 30, weight: 600, outline: 2, shadow: 2 }),
    small: createFont(renderer, 'small', { family: 'MortalHud, sans-serif', size: 11, weight: 600, outline: 1, shadow: 1 }),
  };

  status('Loading fighters…');
  const common = await fetchJSON(`${BASE}/fighters/common.json`);
  const rosterDoc = await fetchJSON(`${BASE}/fighters/roster.json`);
  const roster = rosterDoc.fighters; // hratelní (výběr)
  const bosses = rosterDoc.bosses ?? []; // jen na konci turnaje
  const fighters = {};
  for (const id of [...roster, ...bosses]) {
    status(`Loading fighter ${id}…`);
    fighters[id] = await loadFighter(renderer, BASE, id, common, fetchJSON, fetchBlob);
  }
  const palRows = [];
  const palBase = {};
  for (const id of [...roster, ...bosses]) { palBase[id] = palRows.length; palRows.push(...fighters[id].palettes); }
  const paletteTex = renderer.paletteTexture('palettes', palRows);

  status('Loading arenas…');
  const arenaIds = (await fetchJSON(`${BASE}/arenas/index.json`)).arenas;
  // arény se načítají až pro zápas (VS obrazovka), v paměti GPU nejvýš KEEP_STAGES; první slouží i jako pozadí menu
  const stages = {};
  const pending = {};
  stages[arenaIds[0]] = await loadStage(renderer, BASE, arenaIds[0], fetchJSON, loadImage);
  const KEEP_STAGES = 3;
  const useOrder = [arenaIds[0]];
  function getStage(id) {
    if (!arenaIds.includes(id)) id = arenaIds[0];
    useOrder.splice(useOrder.indexOf(id) >>> 0, useOrder.includes(id) ? 1 : 0);
    useOrder.push(id);
    if (stages[id]) return Promise.resolve(stages[id]);
    pending[id] ??= loadStage(renderer, BASE, id, fetchJSON, loadImage).then((st) => {
      stages[id] = st;
      delete pending[id];
      for (const old of useOrder.filter((k) => k !== arenaIds[0] && stages[k]).slice(0, -(KEEP_STAGES - 1))) {
        if (old === id || old === app.stage?.id) continue;
        stages[old].dispose();
        delete stages[old];
        useOrder.splice(useOrder.indexOf(old), 1);
      }
      return st;
    });
    return pending[id];
  }
  const beasts = {}; // šelmy Animality (3D rendry, tools/beasts)
  const bdoc = await fetchJSON(`${BASE}/beasts/beasts.json`).catch(() => ({ beasts: {} }));
  for (const [kind, b] of Object.entries(bdoc.beasts)) {
    const img = await loadImage(`${BASE}/beasts/${b.img}`);
    beasts[kind] = { ...b, tex: renderer.rgbaTexture(`beast:${kind}`, img, img.width, img.height) };
  }

  const audio = createAudio(settings);
  await audio.init(BASE, `${BASE}/sfx/bank.json`);
  const music = await fetchJSON(`${BASE}/music/music.json`).catch(() => ({ tracks: {} }));
  const input = createInput({ mode: settings.get('input.mode') });
  settings.onChange((k, v) => { if (k === 'input.mode') input.setMode(v); });
  const fx = createFx(renderer);

  const app = {
    version: BUILD.version, settings, renderer, fonts, audio, input, fx, roster, bosses, fighters, stages, arenaIds, getStage,
    hud: createHud(renderer, fonts),
    fightView: createFightView(renderer, fx, beasts),
    paletteTex, paletteRow: (id, p = 0) => palBase[id] + Math.min(p, fighters[id].palettes.length - 1),
    dev: { on: flags.has('dev') || settings.get('dev.enabled'), boxes: false, inspect: false },
    screen: null, screenName: '', t: 0, ui: {}, uiBits: [{}, {}], inputs: [0, 0],
    rngMenu: createRng(Date.now() & 0xffff), matchSeed: 1 + (Date.now() & 0xffff), replay: null,
    go(name, arg) {
      app.screen?.leave?.(app);
      app.screenName = name;
      app.screen = name === 'fight' ? FIGHT : name === 'devmenu' ? app.devTools.screen : SCREENS[name];
      app.screen.enter?.(app, arg);
    },
    sfx(name, x) { audio.play(name, { pan: x !== undefined && app.fight ? ((x - app.fight.g.cam.x) / 640) * 2 - 1 : 0 }); },
    say(line) { audio.play(`ann_${line}`); },
    ambient(events) { if (events?.length) audio.ambient(events); else audio.stopAmbient(); },
    playMusic(slot) {
      const tr = music.tracks?.[slot];
      if (tr) audio.music(`${BASE}/music/${tr}`); else audio.stopMusic();
    },
    makeLadder(p1) {
      const others = roster.filter((r) => r !== p1);
      const lad = [];
      for (const o of others) lad.push({ id: o, palette: 0, level: settings.get('game.difficulty') });
      lad.push({ id: p1, palette: 1, level: settings.get('game.difficulty'), label: 'MIRROR' });
      // vytrvalostní kolo (parafráze MK1 Endurance): dva soupeři za sebou v jednom kole
      if (others.length >= 2) lad.push({ id: others[0], palette: 2, endurance: others.slice(1), level: Math.min(4, settings.get('game.difficulty') + 1), label: 'ENDURANCE' });
      else for (const o of others) lad.push({ id: o, palette: 2, level: Math.min(4, settings.get('game.difficulty') + 1), label: 'SHADOW' });
      for (const b of bosses) { // boss bojuje ve svém doupěti (fighter.json → lair), když aréna existuje
        const lair = arenaIds.includes(fighters[b].def.lair) ? fighters[b].def.lair : undefined;
        lad.push({ id: b, palette: 0, level: Math.min(4, settings.get('game.difficulty') + 1), boss: true, arena: lair });
      }
      return lad;
    },
    openShell() { shell.open?.(); },
    quit() { if (window.mortalShell?.quit) window.mortalShell.quit(); else app.go('title'); },
    exposeGame(g) { window.__mortal.game = g; },
  };
  app.devTools = createDevTools(app);

  const loop = createLoop({
    step() {
      const raw = input.sample();
      app.inputs = raw;
      app.uiBits = uiEdges(raw, prevRaw);
      prevRaw = raw;
      const back = input.ui().back;
      app.ui = { ...mergeUi(app.uiBits), back };
      app.devTools.step();
      app.screen.update(app);
    },
    render() {
      if (!renderer.begin()) return;
      app.screen.draw(app);
      app.devTools.draw();
      renderer.end();
    },
    onStats: (s) => { app.stats = s; },
  });
  let prevRaw = [0, 0];

  let credits = [];
  try { credits = (await fetchJSON('credits.json')).items; } catch (e) { console.warn('credits.json missing', e.message); }
  const shell = mountShell({
    manifest: { name: 'MORTAL', version: BUILD.version, commit: BUILD.commit, date: BUILD.date, author: 'Ondřej Kaplan + Kristína (Claude)',
      license: 'code MIT, own assets CC BY 4.0 (LICENSE.txt)', repo: 'https://github.com/OndrejKaplan-DRM/Mortal', credits },
    settings, keymap: input.keymap, disposer,
    onPause: (p) => loop.setPaused(p),
    onQuit: () => { loop.stop(); audio.dispose(); input.dispose(); renderer.dispose(); return disposer.disposeAll(); },
    stats: () => ({ fps: Math.round(app.stats?.fps || 0), p95: (app.stats?.p95 || 0).toFixed(1), kresleni: renderer.drawCalls, castice: fx.count }),
  });

  // první gesto: zvuk (a v prohlížeči celá obrazovka, pokud ji nevynutil obal Electron)
  const gesture = async () => {
    await audio.unlock();
    if (!window.mortalShell && settings.get('video.scale') && document.fullscreenElement == null && !flags.has('nofs')) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    }
  };
  disposer.on(window, 'keydown', gesture, { once: true });
  disposer.on(window, 'pointerdown', gesture, { once: true });

  window.__mortal = {
    app, loop, settings, BTN, DIR, START,
    step(n = 1) { loop.step(n); },
    pause(p = true) { loop.setPaused(p); },
    game: null,
    frame: () => renderer.readFramebuffer(),
  };
  status('');
  document.getElementById('status')?.remove();
  app.go(flags.get('screen') || 'title');
  loop.start();
}

function uiEdges(now, prev) {
  return [0, 1].map((p) => {
    const pressed = now[p] & ~prev[p];
    return {
      up: !!(pressed & DIR.UP), down: !!(pressed & DIR.DOWN), left: !!(pressed & DIR.LEFT), right: !!(pressed & DIR.RIGHT),
      ok: !!(pressed & (BTN.HP | BTN.LP | START)), start: !!(pressed & START),
    };
  });
}

function mergeUi([a, b]) {
  const o = {};
  for (const k of Object.keys(a)) o[k] = a[k] || b[k];
  return o;
}

boot().catch((e) => {
  console.error(e);
  status(`Startup error: ${e.message}`);
});
