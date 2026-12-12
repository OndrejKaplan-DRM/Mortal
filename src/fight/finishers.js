// finishers.js — Fatality a Animality jako skripty (generátory krok po kroku, deterministické).
// Skript dostane (g, att, def) a vrací po snímcích; konec = return. Vizuální efekty jdou přes g.fxApi a g.say().

import { enter } from './states.js';

/** Šelma dopadá tak, aby tlama (≈ 0,45 m před plecí, kotvou atlasu) byla nad obětí. */
const BEAST_JAWS = 40;

function* wait(n) { for (let i = 0; i < n; i++) yield; }

function* playTo(f, anim, opts = {}) {
  f.play(anim, { restart: true, ...opts });
  while (!f.animDone) { f.stepAnim(); yield; }
}

/** Hromový hák (Bigot Attila Devast): řev, ohromný spodní hák, oběť vyletí z obrazovky a dopadne na kusy. */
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

/** Smršť oštěpů (Vesna, id sarka): tři oštěpy, oběť přišpendlená, pak se rozpadne v krvi. */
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

/** Drtič lebek (Dzich): dojde k oběti, tři hrubé rány pěstí, pak hlavou – oběť se rozletí na kusy. */
function* skullCrusher(g, att, def) {
  g.darken(0.5);
  enter(def, g, 'frozen');
  att.play('walkF', { restart: true });
  while (Math.abs(att.x - def.x) > 56) { att.x += att.facing * 2.2; att.stepAnim(); yield; }
  for (let k = 0; k < 3; k++) {
    att.play(k === 1 ? 'LP' : 'HP', { restart: true });
    while (!att.animDone) {
      att.stepAnim();
      if (att.fi === att.anim.peak && !att.st[`p${k}`]) {
        att.st[`p${k}`] = true;
        g.fxApi.blood(def.x - att.facing * 6, 128 - k * 6, att.facing, 14 + k * 4);
        g.sfx('punch_heavy');
        g.shake(4 + k * 2);
        def.play('hitHigh', { restart: true });
        def.flash = 3;
      }
      yield;
    }
  }
  att.play('special2', { restart: true });
  while (!att.animDone) {
    att.stepAnim();
    if (att.fi === att.anim.peak && !att.st.head) {
      att.st.head = true;
      g.flash(1, [1, 0.92, 0.85]);
      g.shake(14);
      g.fxApi.gibs(def.x, 40, att.facing, 16);
      g.fxApi.blood(def.x, 135, att.facing, 40);
      g.sfx('hit_fatal');
      g.sfx('gore_big');
      def.hidden = true;
    }
    yield;
  }
  yield* wait(35);
  att.play('victory', { restart: true });
  g.say('fatality');
  yield* wait(150);
}

/** Animality: proměna ve zvíře (3D šelma z tools/beasts), řev, skok na oběť, roztrhání. */
function* animality(g, att, def, beast) {
  g.darken(0.7);
  yield* playTo(att, 'roar');
  g.flash(0.8, [0.6, 0, 0]);
  att.hidden = true;
  g.beast = { kind: beast, x: att.x, y: 0, dir: att.facing, t: 0, mode: 'roar' };
  g.sfx(`beast_${beast}`);
  for (let i = 0; i < 40; i++) { g.beast.t++; yield; }
  const sx = g.beast.x;
  const land = def.x - att.facing * BEAST_JAWS;
  g.beast.mode = 'leap';
  for (let i = 0; i <= 18; i++) { // skok
    const u = i / 18;
    g.beast.x = sx + (land - sx) * u;
    g.beast.y = Math.sin(u * Math.PI) * 70;
    g.beast.t++;
    yield;
  }
  def.hidden = true;
  g.beast.mode = 'maul';
  g.fxApi.gibs(def.x, 10, att.facing, 14);
  g.shake(12);
  g.sfx('gore_big');
  for (let i = 0; i < 70; i++) { g.beast.t++; if (i % 12 === 0) g.fxApi.blood(def.x, 30, (i / 12) % 2 ? 1 : -1, 12); yield; }
  g.say('animality');
  yield* wait(150);
}

/** Overkill (parafráze Brutality): poslední zásah dlouhého komba roztrhá poraženého bez FINISH. */
function* overkill(g, att, def) {
  g.darken(0.35);
  enter(def, g, 'frozen');
  g.flash(1, [1, 0.2, 0.1]);
  g.shake(14);
  def.hidden = true;
  g.fxApi.gibs(def.x, 60, att.facing, 22);
  g.fxApi.blood(def.x, 110, att.facing, 40);
  g.sfx('gore_big');
  yield* wait(40);
  att.play('victory', { restart: true });
  g.say('overkill');
  yield* wait(140);
}

/** Infantality (parafráze Babality): poražený se zmenší na batole a pláče. */
function* infantality(g, att, def) {
  g.darken(0.3);
  g.flash(0.9, [1, 0.9, 1]);
  g.sfx('magic_pop');
  for (let i = 0; i <= 24; i++) { def.scale = 1 - 0.55 * (i / 24); def.play('dizzy'); def.stepAnim(); yield; }
  g.events.push({ type: 'mech', kind: 'baby', side: def.side });
  for (let i = 0; i < 70; i++) { def.stepAnim(); if (i % 30 === 0) g.sfx('baby_cry'); yield; }
  g.say('infantality');
  yield* wait(140);
}

/** Příměří (parafráze Friendship): vítěz se ukloní, konfety, žádná krev. */
function* truce(g, att, def) {
  g.darken(0.15);
  yield* playTo(att, 'bow');
  g.fxApi.confetti?.(att.x, 150, 60);
  g.sfx('jingle_truce');
  yield* wait(40);
  g.say('truce');
  yield* wait(140);
}

/** Smrt v aréně (The Chasm, Acid Vat): hák pošle poraženého přes okraj do propasti / kyseliny. */
function* stageKill(g, att, def) {
  const kind = g.arenaKill || 'chasm';
  g.darken(0.45);
  att.play('uppercut', { restart: true });
  for (let i = 0; i < 40 && !att.animDone; i++) {
    att.stepAnim();
    if (att.fi === att.anim.peak && !def.st.flying) {
      def.st.flying = true;
      enter(def, g, 'frozen');
      def.play('launched', { restart: true });
      def.vy = 13;
      def.vx = att.facing * 3.5;
      g.sfx('uppercut');
      g.fxApi.blood(def.x, 130, att.facing, 14);
    }
    if (def.st.flying) { def.x += def.vx; def.y += def.vy; def.vy -= 0.5; }
    yield;
  }
  // pád pod úroveň podlahy: v propasti na hroty, v kyselině do bublin
  while (def.y > -260) { def.x += def.vx * 0.4; def.y += def.vy; def.vy -= 0.5; if (def.y < 0) def.belowFloor = true; yield; }
  def.hidden = true;
  g.events.push({ type: 'mech', kind: kind === 'acid' ? 'acidSplash' : 'chasmImpact', side: att.side, x: def.x });
  g.sfx(kind === 'acid' ? 'acid_splash' : 'gore_big');
  g.shake(8);
  yield* wait(60);
  att.play('victory', { restart: true });
  g.say('fatality');
  yield* wait(140);
}

export const FINISHERS = {
  overkill,
  infantality,
  truce,
  stageKill,
  thunderUppercut,
  spearStorm,
  skullCrusher,
  animalityBoar: (g, a, d) => animality(g, a, d, 'boar'),
  animalityBear: (g, a, d) => animality(g, a, d, 'bear'),
  animalityWolf: (g, a, d) => animality(g, a, d, 'wolf'),
};
