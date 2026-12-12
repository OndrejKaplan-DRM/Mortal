// screens2.js — obrazovky turnaje převzaté v parafrázi: Prove Your Strength (Test Your Might), odpočet
// pokračování, konec turnaje (příběh vítěze), stínový vyzyvatel (tajný souboj) a runové kódy na obrazovce VS.

import { BTN, START } from '../config.js';
import { drawBackdrop, portrait, wrap } from './uikit.js';

// Prove Your Strength: materiály a potřebná síla (0–1)
export const MATERIALS = [
  { id: 'wood', name: 'WOOD', need: 0.4, col: [0.55, 0.36, 0.18], sfx: 'break_wood' },
  { id: 'stone', name: 'STONE', need: 0.58, col: [0.5, 0.5, 0.52], sfx: 'break_stone' },
  { id: 'iron', name: 'IRON', need: 0.72, col: [0.42, 0.44, 0.5], sfx: 'break_iron' },
  { id: 'obsidian', name: 'OBSIDIAN', need: 0.84, col: [0.12, 0.1, 0.16], sfx: 'break_stone' },
  { id: 'crystal', name: 'CRYSTAL', need: 0.93, col: [0.7, 0.9, 1], sfx: 'break_crystal' },
];
export const PROVE = { mash: 0.034, decay: 0.0055, ticks: 420 };

/** Jeden krok mačkání: stisky útoků zvednou sílu, čas ji ubírá. Vrací novou sílu (0–1). */
export function proveStep(power, pressedBits) {
  let n = 0;
  for (const b of [BTN.HP, BTN.LP, BTN.HK, BTN.LK]) if (pressedBits & b) n++;
  return Math.max(0, Math.min(1, power + n * PROVE.mash - PROVE.decay));
}

// runové kódy (parafráze Kombat Kodes): 3 runy každého hráče, LP / HP / LK točí runu 0–9
export const RUNE_CODES = {
  '100100': { name: 'BLOOD OFF', mods: { noBlood: true } },
  '020020': { name: 'NO THROWS', mods: { noThrows: true } },
  '033000': { name: 'P1 HALF HEALTH', mods: { halfHealth: [true, false] } },
  '000033': { name: 'P2 HALF HEALTH', mods: { halfHealth: [false, true] } },
  '444444': { name: 'DARK KOMBAT', mods: { dark: true } },
  '707707': { name: 'UNLIMITED RUN', mods: { infiniteRun: true } },
  '466466': { name: 'UNLIMITED FURY', mods: { infiniteFury: true } },
  '985125': { name: 'SIZZLE!', mods: { sizzle: true } },
  '969969': { name: 'SHADOW FIGHT', mods: { shade: true } },
};
export const RUNES = ['ᚠ', 'ᚢ', 'ᚦ', 'ᚨ', 'ᚱ', 'ᚲ', 'ᚷ', 'ᚹ', 'ᚺ', 'ᚾ'];
export function decodeRunes(r) { return RUNE_CODES[r.join('')] || null; }

/** Konce turnaje (příběh vítěze); fighter.json může mít vlastní "ending". */
const ENDING = 'The Realms bleed no more. The champion walks out of the lair alone, carrying the tournament\'s last secret.';

export const SCREENS2 = {
  prove: {
    enter(app, arg) {
      const lvl = Math.min(MATERIALS.length - 1, arg.level ?? 0);
      app.prove = { ...arg, mat: MATERIALS[lvl], power: 0, t: 0, done: null, peak: 0 };
      app.say('prove');
    },
    update(app) {
      const p = app.prove;
      p.t++;
      if (p.done) {
        if (p.t - p.done.t > 120 || (p.t - p.done.t > 30 && app.ui.ok)) app.go(p.next.screen, p.next.arg);
        return;
      }
      const pressed = (app.uiBits?.[0] ? rawPressed(app) : 0);
      p.power = proveStep(p.power, pressed);
      p.peak = Math.max(p.peak, p.power);
      const strike = (app.inputs?.[0] & BTN.BL) && !(app.prevProve & BTN.BL);
      app.prevProve = app.inputs?.[0] || 0;
      if (strike || p.t >= PROVE.ticks) {
        const ok = p.power >= p.mat.need;
        p.done = { ok, t: p.t };
        app.sfx(ok ? p.mat.sfx : 'strike_fail');
        if (ok) { app.say(p.mat.id); app.score = (app.score || 0) + Math.round(1000 * p.mat.need); }
      }
    },
    draw(app) {
      const p = app.prove;
      drawBackdrop(app, p.t, 0.85);
      app.fonts.title.draw('PROVE YOUR STRENGTH', 320, 26, { align: 'center', color: [1, 0.8, 0.3], scale: 0.8 });
      portrait(app, p.p1, 220, 318, { scale: 1.05, maxH: 220 });
      // blok materiálu na podstavci, po úderu rozlomený
      const [r, g, b] = p.mat.col;
      const broken = p.done?.ok;
      const crack = broken ? Math.min(30, (p.t - p.done.t) * 2) : 0;
      app.renderer.rect(380, 250, 150, 16, [0.18, 0.12, 0.08], 1);
      app.renderer.rect(395 - crack, 190 + crack * 0.6, 58, 60, [r, g, b], 1);
      app.renderer.rect(457 + crack, 190 + crack * 0.6, 58, 60, [r * 0.85, g * 0.85, b * 0.85], 1);
      app.fonts.menu.draw(p.mat.name, 455, 160, { align: 'center', color: [0.95, 0.9, 0.8] });
      // měřák síly s ryskou potřebné síly
      app.renderer.rect(590, 70, 22, 250, [0.1, 0.06, 0.04], 1);
      const h = Math.round(246 * p.power);
      app.renderer.rect(592, 318 - h, 18, h, p.power >= p.mat.need ? [0.2, 0.9, 0.3] : [0.95, 0.5, 0.1], 1);
      const ny = 318 - Math.round(246 * p.mat.need);
      app.renderer.rect(584, ny, 34, 2, [1, 1, 1], 1);
      const left = Math.max(0, Math.ceil((PROVE.ticks - p.t) / 60));
      app.fonts.small.draw(p.done ? (p.done.ok ? 'BROKEN!' : 'NOT STRONG ENOUGH') : `Mash attacks, strike with BLOCK  (${left})`, 320, 336,
        { align: 'center', color: p.done && !p.done.ok ? [1, 0.4, 0.3] : [0.9, 0.85, 0.7] });
    },
  },

  continue: {
    enter(app, arg) { app.cont = { ...arg, t: 0 }; app.say('continue'); },
    update(app) {
      const c = app.cont;
      c.t++;
      if (app.ui.start || (c.t > 20 && app.ui.ok)) { app.go('vs', c.retry); return; }
      if (c.t >= 600) { app.say('game_over'); app.go('main'); }
    },
    draw(app) {
      const c = app.cont;
      drawBackdrop(app, c.t, 0.85);
      const n = Math.max(0, 9 - Math.floor(c.t / 60));
      app.fonts.title.draw('CONTINUE?', 320, 90, { align: 'center', color: [1, 0.3, 0.2] });
      app.fonts.logo.draw(String(n), 320, 170, { align: 'center', color: [1, 0.85, 0.4] });
      app.fonts.small.draw('Press Start or an attack', 320, 300, { align: 'center', color: [0.85, 0.8, 0.7] });
    },
  },

  ending: {
    enter(app, arg) { app.end = { ...arg, t: 0 }; app.say('congratulations'); },
    update(app) { if (++app.end.t > 60 && app.ui.ok) app.go('main'); },
    draw(app) {
      const e = app.end;
      drawBackdrop(app, e.t, 0.9);
      const d = app.fighters[e.p1].def;
      app.fonts.title.draw(`${d.name.toUpperCase()}`, 320, 22, { align: 'center', color: [1, 0.85, 0.35] });
      portrait(app, e.p1, 140, 330, { scale: 1.2, maxH: 270 });
      wrap(app, d.ending || ENDING, 420, 90, 360);
      if (e.score) app.fonts.small.draw(`SCORE ${e.score}`, 420, 290, { align: 'center', color: [1, 0.9, 0.5] });
      app.fonts.small.draw('Press an attack to return', 420, 320, { align: 'center', color: [0.7, 0.65, 0.6] });
    },
  },

  challenger: { // stínový vyzyvatel: tajný souboj (parafráze skrytých postav MK)
    enter(app, arg) { app.chal = { ...arg, t: 0 }; app.say('challenger'); app.sfx('finish_drone'); },
    update(app) { if (++app.chal.t > 150 || (app.chal.t > 40 && app.ui.ok)) app.go('vs', app.chal.vs); },
    draw(app) {
      const c = app.chal;
      app.renderer.rect(0, 0, 640, 360, [0, 0, 0], 1);
      const a = Math.min(1, c.t / 40);
      app.fonts.title.draw('A SHADOW', 320, 110, { align: 'center', color: [0.5, 0.45, 0.9], alpha: a });
      app.fonts.title.draw('CHALLENGES YOU', 320, 170, { align: 'center', color: [0.5, 0.45, 0.9], alpha: a });
    },
  },
};

function rawPressed(app) {
  const now = app.inputs?.[0] || 0;
  const was = app.prevMash || 0;
  app.prevMash = now;
  return now & ~was;
}

/** Runy na obrazovce VS: LP / HP / LK točí runy hráče; vrací true, když se něco změnilo. */
export function runeInput(app, runes) {
  let changed = false;
  for (const p of [0, 1]) {
    const now = app.inputs?.[p] || 0;
    const was = app.prevRunes?.[p] || 0;
    const pr = now & ~was;
    [BTN.LP, BTN.HP, BTN.LK].forEach((b, k) => {
      if (pr & b) { runes[p * 3 + k] = (runes[p * 3 + k] + 1) % 10; changed = true; }
    });
  }
  app.prevRunes = [app.inputs?.[0] || 0, app.inputs?.[1] || 0];
  return changed;
}
export { START };
