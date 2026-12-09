// dev.js — vývojářský režim: klávesy F2–F9, menu nástrojů, záznam a přehrání vstupů, AI proti AI, měření výkonu.

import { createMenu } from '../ui/menu.js';
import { cycleDummy } from '../ui/fightscreen.js';
import { openSoundBrowser } from './soundbrowser.js';
import { openSpriteEditor } from './spriteed.js';

export function createReplay() {
  let frames = [];
  let rec = false;
  let pos = -1;
  return {
    get playing() { return pos >= 0; },
    get recording() { return rec; },
    start() { frames = []; rec = true; pos = -1; },
    stop() { rec = false; return frames; },
    load(f) { frames = f; pos = 0; rec = false; },
    record(bits) { if (rec) frames.push([bits[0], bits[1]]); },
    next() { if (pos < 0) return null; if (pos >= frames.length) { pos = -1; return null; } return frames[pos++]; },
    get data() { return frames; },
  };
}

export function createDevTools(app) {
  let slow = false;
  let msg = '';
  let msgT = 0;
  app.replay = createReplay();
  const note = (m) => { msg = m; msgT = 120; };
  const on = (a, fn) => app.input.on(a, ({ down }) => { if (down && app.dev.on) fn(); });
  on('dev.boxes', () => { app.dev.boxes = !app.dev.boxes; note(`boxy ${app.dev.boxes ? 'zap' : 'vyp'}`); });
  on('dev.slow', () => { slow = !slow; window.__mortal.loop.setTimeScale(slow ? 0.25 : 1); note(slow ? 'zpomalení 1/4' : 'normální rychlost'); });
  on('dev.step', () => { const l = window.__mortal.loop; if (!l.paused) l.setPaused(true); l.step(1); note('krok o snímek (F4), pokračuj F3/F10'); });
  on('dev.inspect', () => { app.dev.inspect = !app.dev.inspect; });
  on('dev.dummy', () => { cycleDummy(app); note(`figurína: ${app.fight?.dummy}`); });
  on('dev.sprites', () => openSpriteEditor(app));
  on('dev.sounds', () => openSoundBrowser(app));

  const screen = {
    enter() {
      app.menu = createMenu([
        { label: 'Trénink (figurína, F7 mění chování)', action: () => app.go('vs', { p1: app.roster[0], p2: app.roster[1 % app.roster.length], mode: 'training' }) },
        { label: 'AI proti AI (ukázka)', action: () => app.go('fight', { p1: app.roster[0], p2: app.roster[1 % app.roster.length], mode: 'demo' }) },
        { label: 'Editor spritů (F8)', action: () => openSpriteEditor(app) },
        { label: 'Prohlížeč zvuků (F9)', action: () => openSoundBrowser(app) },
        { label: 'Boxy v boji (F2)', values: () => [{ value: true, label: 'zap' }, { value: false, label: 'vyp' }], get: () => app.dev.boxes, set: (v) => { app.dev.boxes = v; } },
        { label: 'Inspektor (F6)', values: () => [{ value: true, label: 'zap' }, { value: false, label: 'vyp' }], get: () => app.dev.inspect, set: (v) => { app.dev.inspect = v; } },
        { label: 'Zpět', action: () => app.go('main') },
      ], { title: 'VÝVOJÁŘ', y: 110 });
    },
    update() { app.menu.update(app.ui, app); if (app.ui.back) app.go('main'); },
    draw() {
      app.renderer.rect(0, 0, 640, 360, [0.04, 0.05, 0.07], 1);
      app.menu.draw(app.fonts, app.renderer);
      app.fonts.small.draw('F2 boxy · F3 zpomalení · F4 krok · F6 inspektor · F7 figurína · F8 sprity · F9 zvuky · F10 panel', 320, 330, { align: 'center', color: [0.7, 0.8, 0.9] });
    },
  };

  return {
    screen,
    step() {
      if (msgT > 0) msgT--;
    },
    draw() {
      if (!app.dev.on) return;
      if (msgT > 0) app.fonts.small.draw(msg, 8, 344, { color: [0.6, 1, 0.6] });
      if (app.dev.inspect && app.stats) app.fonts.small.draw(`${app.stats.fps.toFixed(0)} fps · p95 ${app.stats.p95.toFixed(1)} ms`, 632, 344, { align: 'right', color: [0.6, 1, 0.6] });
    },
  };
}
