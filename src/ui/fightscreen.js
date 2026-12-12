// fightscreen.js — obrazovka boje: krok zápasu, AI, trénink, pauza, události → zvuk, krev, nápisy; vývojářské překryvy.

import { createAI } from '../fight/ai.js';
import { createGame } from '../fight/game.js';
import { STATES } from '../fight/states.js';
import { createMenu } from './menu.js';
import { mechEvent } from './mechfx.js';
import { createTraining } from './training.js';
import { pickArena } from './uikit.js';

const VOICE_HURT = { m: 'hurt_m', f: 'hurt_f' };

/** Stín (tajný vyzyvatel): stejný bojovník, temná paleta, rychlejší, jméno Shade. */
function shadeOf(d) {
  const stats = { ...d.def.stats };
  for (const k of ['walkF', 'walkB', 'run']) if (stats[k]) stats[k] *= 1.2;
  return { ...d, def: { ...d.def, name: 'Shade', stats, shade: true } };
}

export const FIGHT = {
  enter(app, arg) {
    const a = arg;
    const d1 = app.fighters[a.p1];
    const d2 = a.shade || a.mods?.shade ? shadeOf(app.fighters[a.p2]) : app.fighters[a.p2];
    const pal = a.palettes || [0, a.p1 === a.p2 ? 1 : 0];
    const arena = pickArena(app, a);
    app.stage = app.stages[arena] || app.stages[app.arenaIds[0]]; // nenačtená aréna (přímý skok z dev menu) → první
    if (!app.stages[arena]) app.getStage(arena);
    app.fx.reset(app.matchSeed);
    app.fx.setLevel(app.settings.get('game.blood'));
    app.hud.reset();
    const mods = { ...(a.mods || {}) };
    const g = createGame({ fighters: [d1, d2], palettes: pal, seed: app.matchSeed++, fxApi: app.fx, timer: a.mode !== 'training' && app.settings.get('game.timer'),
      mods, arenaKill: app.stage.def.kill || null, endurance: (a.endurance || []).map((id) => app.fighters[id]).filter(Boolean) });
    if (mods.noBlood) app.fx.setLevel(0);
    if (mods.sizzle) g.sizzleAlways = true;
    g.blockUsed = [false, false];
    if (a.runeName) app.hud.banner(a.runeName, { color: [0.4, 1, 0.5], t: 70, big: false });
    g.fighters[0].paletteRow = app.paletteRow(a.p1, pal[0]);
    g.fighters[1].paletteRow = app.paletteRow(a.p2, pal[1]);
    const level = a.level ?? app.settings.get('game.difficulty');
    app.fight = { arg: a, g, ai: [a.mode === 'demo' ? createAI(level) : null, a.mode === 'versus' ? null : createAI(level)], paused: false, dummy: a.mode === 'training' ? 'stand' : null, record: [],
      training: a.mode === 'training' ? createTraining() : null };
    app.playMusic(app.stage.def.music || 'fight');
    app.ambient(app.stage.def.ambient || []);
    app.exposeGame(g);
  },

  leave(app) { app.ambient([]); },

  update(app) {
    const F = app.fight;
    if (F.paused) { F.pause.update(app.ui, app); if (app.ui.back) F.paused = false; return; }
    if (app.ui.back || app.ui.start) { openPause(app); return; }
    const g = F.g;
    const raw = app.inputs;
    const bits = [F.ai[0] ? F.ai[0].think(g.fighters[0], g) : raw[0], F.ai[1] ? 0 : raw[1]];
    if (F.ai[1]) bits[1] = F.dummy && F.dummy !== 'ai' ? dummyBits(F, g) : F.ai[1].think(g.fighters[1], g);
    if (app.replay?.playing) { const r = app.replay.next(); if (r) { bits[0] = r[0]; bits[1] = r[1]; } }
    app.replay?.record(bits);
    if (g.mods.dark) g.darkness = Math.max(g.darkness, g.tick % 240 < 6 ? 0.1 : 0.85); // Dark Kombat: tma s blesky
    for (const p of [0, 1]) if (bits[p] & 16) g.blockUsed[p] = true; // BL (pro tajného vyzyvatele)
    F.training?.record(bits[0], g.fighters[0]);
    const events = g.step(bits);
    if (F.dummy && g.fighters[1].hp < 1000 && STATES[g.fighters[1].state].ctrl) g.fighters[1].hp = Math.min(1000, g.fighters[1].hp + 6);
    if (F.dummy && g.fighters[0].hp < 1000 && STATES[g.fighters[0].state].ctrl) g.fighters[0].hp = Math.min(1000, g.fighters[0].hp + 6);
    handleEvents(app, g, events);
    app.hud.tick(g);
    app.fx.update();
    app.stage.update();
    if (g.phase === 'over') {
      const a = F.arg;
      const won = g.winner === 0;
      // tajný vyzyvatel: flawless bez bloku v aréně se stínem přes měsíc (shadeArena) → stínový souboj
      const shadeNext = won && a.mode === 'arcade' && !a.shade && g.flawless && !g.blockUsed[0] && app.stage.def.shadeArena
        ? app.roster[(app.roster.indexOf(a.p2) + 1) % app.roster.length] : null;
      app.go('results', { ...a, won, flawless: g.flawless, shadeNext, winnerName: g.winner === null ? 'NOBODY' : g.fighters[g.winner].def.name });
    }
  },

  draw(app) {
    const F = app.fight;
    const g = F.g;
    app.fightView.draw(g, app.stage, app.paletteTex(), app.dev);
    app.hud.draw(g);
    if (F.dummy) app.fonts.small.draw(`TRAINING · dummy: ${F.dummy} (F7)`, 320, 340, { align: 'center', color: [0.9, 0.85, 0.6] });
    F.training?.draw(app);
    if (app.dev.inspect) drawInspector(app, g);
    if (F.paused) {
      app.renderer.rect(0, 0, 640, 360, [0, 0, 0], 0.6);
      F.pause.draw(app.fonts, app.renderer);
      if (F.showMoves) drawMoveList(app, g.fighters[0]);
    }
  },
};

function openPause(app) {
  const F = app.fight;
  F.paused = true;
  F.showMoves = false;
  F.pause = createMenu([
    { label: 'Resume', action: () => { F.paused = false; } },
    { label: 'Move list', action: () => { F.showMoves = !F.showMoves; } },
    { label: 'Quit match', action: () => app.go('main') },
  ], { title: 'PAUSED', y: 140 });
}

function dummyBits(F, g) {
  const f = g.fighters[1];
  const BL = 16;
  const DOWN = 128;
  const UP = 64;
  switch (F.dummy) {
    case 'block': return BL;
    case 'crouchBlock': return BL | DOWN;
    case 'crouch': return DOWN;
    case 'jump': return g.tick % 60 < 2 ? UP : 0;
    default: return 0 * f.x;
  }
}

export function cycleDummy(app) {
  const F = app.fight;
  if (!F) return;
  const order = ['stand', 'block', 'crouchBlock', 'crouch', 'jump', 'ai'];
  F.dummy = order[(order.indexOf(F.dummy) + 1) % order.length];
  if (!F.ai[1]) F.ai[1] = createAI(app.settings.get('game.difficulty'));
}

function handleEvents(app, g, events) {
  const { hud, fx } = app;
  for (const e of events) {
    switch (e.type) {
      case 'hit': {
        const amount = (e.hit.blood ?? 3) * (e.dmg >= 150 ? 1.6 : 1);
        fx.blood(e.point.x, e.point.y, e.att.facing, amount);
        if (e.dmg >= 150 || e.hit.knock === 'launch') { const d = e.def; fx.bleed(() => [d.x, d.y + 125], e.att.facing, 45); }
        if (e.def.lastHitBy?.move === 'jug') fx.rocks(e.point.x, e.point.y, -e.att.facing, 7); // střepy džbánu
        app.sfx(e.hit.sfx || 'punch_light', e.point.x);
        if (e.def.hp > 0 || g.phase !== 'fight') app.sfx(VOICE_HURT[e.def.def.gender] || 'hurt_m', e.point.x);
        if (e.hit.shake) app.renderer.fx.shake = Math.max(app.renderer.fx.shake, e.hit.shake);
        hud.combo(e.att.side, e.def.combo.hits, e.def.combo.dmg);
        break;
      }
      case 'block': fx.spark(e.point.x, e.point.y); app.sfx('block', e.point.x); break;
      case 'throw': app.sfx('throw'); app.sfx(VOICE_HURT[e.def.def.gender]); break;
      case 'attack': {
        const f = g.fighters[e.side];
        const m = f.data.moves[e.move];
        const heavy = /HK|HP|roundhouse|uppercut|sweep|special/.test(e.move);
        app.sfx(/K|sweep|knee|roundhouse/.test(e.move) ? (heavy ? 'swing_heavy' : 'swing_kick') : heavy ? 'swing_heavy' : 'swing_light', f.x);
        if (heavy && g.rng.next() < 0.6) app.sfx(f.def.gender === 'f' ? 'effort_f' : 'effort_m', f.x);
        if (m?.kind === 'special') app.sfx('special', f.x);
        break;
      }
      case 'jump': app.sfx('jump', g.fighters[e.side].x); break;
      case 'land': app.sfx('land', g.fighters[e.side].x); fx.dust(g.fighters[e.side].x, 0, 3); break;
      case 'thud': app.sfx('body_fall', g.fighters[e.side].x); fx.dust(g.fighters[e.side].x, 0, 6); app.renderer.fx.shake = Math.max(app.renderer.fx.shake, 3); break;
      case 'projectile': app.sfx(e.kind === 'spear' || e.kind === 'jug' ? 'throw_spear' : 'ground_pound'); if (e.kind === 'wave') fx.rocks(g.fighters[e.side].x, 0, g.fighters[e.side].facing, 5); break;
      case 'round': hud.banner(`ROUND ${e.round}`, { t: 80 }); app.sfx('round_gong'); app.say(`round${Math.min(e.round, 5)}`); break;
      case 'say': sayLine(app, g, e); break;
      case 'ko': {
        hud.banner(e.reason === 'time' ? 'TIME' : 'K.O.', { color: [1, 0.2, 0.1] });
        app.sfx('ko');
        const loser = g.fighters[1 - e.winner];
        if (loser && e.reason !== 'time') app.sfx(loser.def.gender === 'f' ? 'die_f' : 'die_m', loser.x);
        break;
      }
      case 'flash': app.renderer.fx.flash = e.a; app.renderer.fx.flashColor = e.color || [1, 1, 1]; break;
      case 'shake': app.renderer.fx.shake = Math.max(app.renderer.fx.shake, e.s); break;
      case 'sfx': app.sfx(e.name); break;
      case 'mech': mechEvent(app, g, e); break;
      default: break;
    }
  }
}

function sayLine(app, g, e) {
  const { hud } = app;
  const name = e.side !== undefined ? g.fighters[e.side].def.name : '';
  const lines = {
    fight: ['FIGHT!', 'fight', [1, 0.25, 0.1]],
    finish_him: ['FINISH HIM!', 'finish_him', [1, 0.2, 0.1]],
    finish_her: ['FINISH HER!', 'finish_her', [1, 0.2, 0.1]],
    fatality: ['FATALITY', 'fatality', [0.9, 0.05, 0.05]],
    animality: ['ANIMALITY', 'animality', [0.9, 0.5, 0.05]],
    overkill: ['OVERKILL', 'overkill', [1, 0.15, 0.08]],
    infantality: ['INFANTALITY', 'infantality', [1, 0.7, 0.85]],
    truce: ['TRUCE', 'truce', [0.5, 1, 0.6]],
    flawless: ['FLAWLESS VICTORY', 'flawless', [1, 0.85, 0.2]],
    wins: [`${name} WINS`, 'wins', [1, 0.85, 0.2]],
  };
  const l = lines[e.line];
  if (!l) return;
  hud.banner(l[0], { color: l[2], t: ['fatality', 'animality', 'overkill', 'infantality', 'truce'].includes(e.line) ? 160 : 90 });
  if (e.line === 'finish_him' || e.line === 'finish_her') app.sfx('finish_drone');
  // vítěz jménem („<jméno> wins“), když má hlasatel hlášku; jinak obecné „wins“
  const id = e.side !== undefined ? g.fighters[e.side].data.id : null;
  app.say(e.line === 'wins' && id && app.audio?.bank?.events?.[`ann_${id}_wins`] ? `${id}_wins` : l[1]);
}

function drawInspector(app, g) {
  const lines = g.fighters.map((f) => `${f.def.name} ${f.state} t${f.t} ${f.animName}:${f.fi} hp${f.hp} ${f.move ? `${f.move.name}@${f.moveT}/${f.move.total}` : ''} x${f.x.toFixed(0)} y${f.y.toFixed(0)} combo${f.combo.hits}`);
  lines.push(`phase ${g.phase} tick ${g.tick} draws ${app.renderer.drawCalls} particles ${app.fx.count}`);
  app.renderer.rect(4, 70, 632, lines.length * 13 + 6, [0, 0, 0], 0.6);
  lines.forEach((l, i) => app.fonts.small.draw(l, 8, 73 + i * 13, { color: [0.7, 1, 0.7] }));
}

function drawMoveList(app, f) {
  app.renderer.rect(60, 40, 520, 280, [0.05, 0.03, 0.02], 0.92);
  app.fonts.menu.draw(`${f.def.name} – moves`, 320, 48, { align: 'center', color: [1, 0.85, 0.4] });
  const rows = [
    ['Uppercut', 'D + HP'], ['Sweep', 'B + LK'], ['Roundhouse', 'B + HK'], ['Throw (close)', 'LP'], ['Knee (close)', 'HK / LK'],
    ...f.data.commands.map((c) => [c.name || c.move, c.input.replace(/,/g, ' ')]),
  ];
  const step = Math.min(16, Math.floor(212 / Math.max(1, rows.length - 1))); // 15+ řádků se vejde nad patičku
  rows.forEach(([n, i], k) => {
    app.fonts.small.draw(n, 90, 76 + k * step, { color: [0.9, 0.85, 0.75] });
    app.fonts.small.draw(i, 550, 76 + k * step, { align: 'right', color: [1, 0.95, 0.6] });
  });
  app.fonts.small.draw('F = toward opponent, B = away, D = down · Run RUN · Dash F F · Deflect tap BL', 320, 302, { align: 'center', color: [0.7, 0.65, 0.6] });
}
