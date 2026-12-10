// finishers.js — Fatality a Animality jako skripty (generátory krok po kroku, deterministické).
// Skript dostane (g, att, def) a vrací po snímcích; konec = return. Vizuální efekty jdou přes g.fxApi a g.say().

import { enter } from './states.js';

function* wait(n) { for (let i = 0; i < n; i++) yield; }

function* playTo(f, anim, opts = {}) {
  f.play(anim, { restart: true, ...opts });
  while (!f.animDone) { f.stepAnim(); yield; }
}

/** Hromový hák (Bigot Attila Devast, id bivoj): řev, ohromný spodní hák, oběť vyletí z obrazovky a dopadne na kusy. */
function* thunderUppercut(g, att, def) {
  g.darken(0.55);
  yield* playTo(att, 'roar');
  yield* wait(10);
  att.play('uppercut', { restart: true });
  for (let i = 0; i < 60 && !att.animDone; i++) {
    att.stepAnim();
    if (att.fi === att.anim.peak && !def.st.flying) {
      def.st.flying = true;
      g.flash(1, [1, 1, 0.85]);
      g.shake(10);
      g.fxApi.blood(def.x, 140, att.facing, 30);
      g.sfx('hit_fatal');
      enter(def, g, 'frozen');
      def.play('launched', { restart: true });
      def.vy = 19;
      def.vx = att.facing * 1.2;
    }
    if (def.st.flying) { def.y += def.vy; def.x += def.vx; def.vy -= 0.25; }
    yield;
  }
  while (def.y < 520) { def.y += def.vy; def.vy = Math.max(def.vy - 0.25, 6); yield; }
  def.hidden = true;
  yield* wait(50);
  def.hidden = false;
  def.vy = -6;
  while (def.y > 0) { def.y += def.vy; def.vy -= 0.6; def.setFrame(def.anim.frames.length - 1); yield; }
  def.y = 0;
  def.hidden = true;
  g.shake(14);
  g.fxApi.gibs(def.x, 0, att.facing, 16);
  g.sfx('gore_big');
  yield* wait(30);
  att.play('victory', { restart: true });
  g.say('fatality');
  yield* wait(150);
}

/** Smršť oštěpů (Dzich, id sarka): tři oštěpy, oběť přišpendlená, pak se rozpadne v krvi. */
function* spearStorm(g, att, def) {
  g.darken(0.5);
  for (let k = 0; k < 3; k++) {
    att.play('special1', { restart: true });
    while (!att.animDone) {
      att.stepAnim();
      if (att.fi === 5 && !att.st[`t${k}`]) {
        att.st[`t${k}`] = true;
        g.fxApi.blood(def.x, 110 - k * 25, att.facing, 18);
        g.sfx('hit_heavy');
        g.shake(5);
        def.flash = 3;
      }
      yield;
    }
  }
  enter(def, g, 'frozen');
  def.play('knockdown', { restart: true });
  yield* wait(25);
  g.fxApi.gibs(def.x, 20, att.facing, 12);
  def.hidden = true;
  g.sfx('gore_big');
  g.shake(12);
  yield* wait(30);
  att.play('victory', { restart: true });
  g.say('fatality');
  yield* wait(150);
}

/** Animality: proměna ve zvíře (silueta), skok na oběť, roztrhání. */
function* animality(g, att, def, beast) {
  g.darken(0.7);
  yield* playTo(att, 'roar');
  g.flash(0.8, [0.6, 0, 0]);
  att.hidden = true;
  g.beast = { kind: beast, x: att.x, y: 0, dir: att.facing, t: 0 };
  g.sfx(beast === 'boar' ? 'beast_boar' : 'beast_wolf');
  for (let i = 0; i < 40; i++) { g.beast.t++; yield; }
  const sx = g.beast.x;
  for (let i = 0; i <= 18; i++) { // skok
    const u = i / 18;
    g.beast.x = sx + (def.x - sx) * u;
    g.beast.y = Math.sin(u * Math.PI) * 70;
    g.beast.t++;
    yield;
  }
  def.hidden = true;
  g.fxApi.gibs(def.x, 10, att.facing, 14);
  g.shake(12);
  g.sfx('gore_big');
  for (let i = 0; i < 70; i++) { g.beast.t++; if (i % 12 === 0) g.fxApi.blood(def.x, 30, (i / 12) % 2 ? 1 : -1, 12); yield; }
  g.say('animality');
  yield* wait(150);
}

export const FINISHERS = {
  thunderUppercut,
  spearStorm,
  animalityBoar: (g, a, d) => animality(g, a, d, 'boar'),
  animalityWolf: (g, a, d) => animality(g, a, d, 'wolf'),
};
