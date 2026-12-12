// game.js — zápas: kola, časovač, KO, FINISH HIM/HER, Fatality, kamera, pořadí kroku simulace, události pro zvuk a UI.

import { RULES, STAGE_W, TICK_HZ, VIEW_W } from '../config.js';
import { createRng } from '../core/rng.js';
import { applyProjectileHit, clampToView, resolveHits, separate, throwable, updateFacing } from './combat.js';
import { Fighter } from './fighter.js';
import { FINISHERS } from './finishers.js';
import * as mech from './mechanics.js';
import { createProjectiles } from './projectiles.js';
import { enter, STATES, update } from './states.js';

export function createGame({ fighters, palettes = [0, 0], seed = 1, fxApi, rounds = RULES.roundsToWin, timer = true, mods = {},
  arenaKill = null, endurance = [] }) {
  const f = [new Fighter(fighters[0], 0, { palette: palettes[0] }), new Fighter(fighters[1], 1, { palette: palettes[1] })];
  if (mods.halfHealth?.[0]) f[0].maxHp = RULES.health / 2;
  if (mods.halfHealth?.[1]) f[1].maxHp = RULES.health / 2;
  const projectiles = createProjectiles();
  const events = [];
  const g = {
    fighters: f,
    tick: 0,
    rng: createRng(seed),
    phase: 'intro',
    phaseT: 0,
    round: 1,
    wins: [0, 0],
    timer: RULES.roundTime * TICK_HZ,
    timerOn: timer,
    canAct: false,
    finish: null,
    script: null,
    cam: { x: (STAGE_W - VIEW_W) / 2 },
    beast: null,
    darkness: 0,
    projectiles,
    events,
    fxApi,
    winner: null,
    roundWinner: null,
    flawless: false,
    firstBlood: false, // první krev zápasu (hláška, malý bonus)
    slowmo: 0, // zpomalení (drtivý úder, KO): simulace běží každý druhý krok
    mods, // runové kódy z obrazovky VS
    arenaKill, // aréna s propastí / kyselinou ('chasm' | 'acid')
    enduranceQueue: endurance.slice(), // vytrvalostní kolo: další soupeři do stejného kola
    winKinds: [[], []], // druh výhry každého kola (medailony)
    mercyUsed: false,
    other: (x) => (x === f[0] ? f[1] : f[0]),
    dist: (x) => Math.abs(f[0].x - f[1].x) - 0,
    throwable,
    wall: (x) => (x.x < STAGE_W / 2 ? 0 : STAGE_W),
    spawn: (owner, spec) => projectiles.spawn(owner, spec),
    projectileHit: (p, def) => applyProjectileHit(g, p, def),
    fx: (type, d) => events.push({ type, ...d }),
    say: (line) => events.push({ type: 'say', line }),
    sfx: (name) => events.push({ type: 'sfx', name }),
    flash: (a, color) => events.push({ type: 'flash', a, color }),
    shake: (s) => events.push({ type: 'shake', s }),
    darken: (d) => { g.darkness = d; },
    startFinisher(att, move) {
      const fn = FINISHERS[move.script];
      if (!fn) return;
      g.phase = 'fatality';
      g.phaseT = 0;
      g.canAct = false;
      const def = g.other(att);
      enter(att, g, 'frozen');
      enter(def, g, 'frozen');
      def.play('dizzy', { restart: true });
      g.script = fn(g, att, def);
      events.push({ type: 'finisher', side: att.side, move: move.name, kind: move.finisherKind || 'fatality' });
    },
    /** Mercy: vítěz ve FINISH daruje poraženému trochu zdraví, zápas pokračuje (jednou za zápas). */
    mercy(att) {
      if (!g.finish || g.mercyUsed) return;
      const def = g.other(att);
      g.mercyUsed = true;
      g.wins[g.finish.winner]--;
      g.finish = null;
      g.phase = 'fight';
      g.phaseT = 0;
      def.hp = Math.round(RULES.health * 0.15);
      def.ko = false;
      def.st.reviveDizzy = false;
      enter(def, g, 'stand');
      events.push({ type: 'mech', kind: 'mercy', side: att.side });
    },
  };

  function startRound() {
    f[0].reset(-110, STAGE_W / 2, g.round > 1);
    f[1].reset(110, STAGE_W / 2, g.round > 1);
    for (const x of f) if (x.maxHp) x.hp = x.maxHp;
    f[0].hidden = f[1].hidden = false;
    projectiles.clear();
    g.cam.x = (STAGE_W - VIEW_W) / 2;
    g.timer = RULES.roundTime * TICK_HZ;
    g.phase = 'intro';
    g.phaseT = 0;
    g.canAct = false;
    g.finish = null;
    g.darkness = 0;
    g.beast = null;
    enter(f[0], g, g.round === 1 ? 'intro' : 'stand');
    enter(f[1], g, g.round === 1 ? 'intro' : 'stand');
    events.push({ type: 'round', round: g.round });
  }

  function endRound(winnerSide, reason) {
    g.roundWinner = winnerSide;
    g.phase = 'ko';
    g.phaseT = 0;
    g.canAct = false;
    if (winnerSide !== null) g.wins[winnerSide]++;
    g.flawless = winnerSide !== null && f[winnerSide].hp >= (f[winnerSide].maxHp || RULES.health);
    if (winnerSide !== null) g.winKinds[winnerSide].push(winKind(winnerSide, reason));
    events.push({ type: 'ko', winner: winnerSide, reason });
  }

  /** Druh výhry kola pro medailon (SF): flawless, speciál, blok (chip), čas, hod, obyčejná. */
  function winKind(w, reason) {
    if (g.flawless) return 'flawless';
    if (reason === 'time') return 'time';
    return f[1 - w].lastHitKind || 'normal';
  }

  /** Vytrvalostní kolo: poražený soupeř uvolní místo dalšímu ze fronty, zdraví hráče zůstává. */
  function nextEndurance() {
    const data = g.enduranceQueue.shift();
    const old = f[1];
    const nf = new Fighter(data, 1, { palette: old.palette });
    nf.x = Math.min(STAGE_W - 60, old.x + 180);
    nf.facing = -1;
    f[1] = nf;
    g.fighters[1] = nf;
    enter(nf, g, 'intro');
    events.push({ type: 'mech', kind: 'endurance', side: 1, name: data.def.name });
  }

  function camera() {
    const mid = (f[0].x + f[1].x) / 2;
    const target = Math.max(0, Math.min(STAGE_W - VIEW_W, mid - VIEW_W / 2));
    g.cam.x += (target - g.cam.x) * 0.25;
  }

  function stepFighter(x, bits) {
    x.events.length = 0;
    x.feed(bits);
    // během zástavy zásahu (hitstop) se stisky schovají a uplatní v prvním snímku po ní (řetězy, zrušení)
    if (x.hitstop > 0) { x.hitstop--; x.bufPress |= bits & ~x.prevInput; return; }
    if (x.flash > 0) x.flash--;
    update(x, g);
    x.bufPress = 0;
  }

  function phaseLogic() {
    g.phaseT++;
    if (g.phase === 'intro') {
      if (g.phaseT === 70) events.push({ type: 'say', line: 'fight' });
      if (g.phaseT >= 90) { g.phase = 'fight'; g.canAct = true; g.phaseT = 0; }
    } else if (g.phase === 'fight') {
      if (g.timerOn && g.timer > 0) g.timer--;
      const dead = f.map((x) => x.hp <= 0);
      if (dead[1] && !dead[0] && g.enduranceQueue.length && !STATES[f[1].state].air) { nextEndurance(); return; }
      if (dead[0] || dead[1]) {
        const w = dead[0] && dead[1] ? null : dead[0] ? 1 : 0;
        const matchPoint = w !== null && g.wins[w] + 1 >= rounds;
        const loser0 = w !== null ? f[1 - w] : null;
        if (matchPoint && loser0 && loser0.combo.hits >= 4 && loser0.lastHitBy && loser0.lastHitKind !== 'chip') {
          // Overkill: dlouhé kombo ukončené smrtelným zásahem → bez FINISH rovnou roztrhání
          g.wins[w]++;
          g.roundWinner = w;
          g.flawless = f[w].hp >= (f[w].maxHp || RULES.health);
          g.winKinds[w].push('overkill');
          g.finish = { winner: w, loser: 1 - w };
          g.startFinisher(f[w], { name: 'overkill', script: 'overkill', finisherKind: 'overkill' });
          return;
        }
        if (matchPoint) { // poslední kolo: poražený vrávorá (FINISH HIM/HER)
          const loser = f[1 - w];
          loser.hp = 0;
          if (STATES[loser.state].down || loser.state === 'launched' || loser.state === 'knockdown') loser.st.reviveDizzy = true;
          else enter(loser, g, 'dizzy');
          g.wins[w]++;
          g.roundWinner = w;
          g.flawless = f[w].hp >= RULES.health;
          g.phase = 'finish';
          g.phaseT = 0;
          g.finish = { winner: w, loser: 1 - w };
          events.push({ type: 'say', line: loser.def.gender === 'f' ? 'finish_her' : 'finish_him' });
        } else {
          endRound(w, 'ko');
        }
      } else if (g.timerOn && g.timer <= 0) {
        const w = f[0].hp === f[1].hp ? null : f[0].hp > f[1].hp ? 0 : 1;
        endRound(w, 'time');
      }
    } else if (g.phase === 'finish') {
      const loser = f[g.finish.loser];
      if (loser.st.reviveDizzy && loser.state === 'lie') enter(loser, g, 'dizzy');
      if (loser.state === 'hitstun') enter(loser, g, 'knockdown', { vx: loser.vx }); // každý zásah ve FINISH poráží
      const hitDown = loser.state === 'knockdown' || loser.state === 'launched' || loser.state === 'lie';
      if (g.phaseT > 20 && hitDown && !loser.st.reviveDizzy) { loser.ko = true; finishMatch(false); }
      if (g.phaseT >= RULES.finishTime * TICK_HZ) {
        loser.ko = true;
        enter(loser, g, 'knockdown', { vx: 0 });
        finishMatch(false);
      }
    } else if (g.phase === 'fatality') {
      const r = g.script.next();
      if (r.done) { g.script = null; finishMatch(true); }
    } else if (g.phase === 'ko') {
      if (g.phaseT === 90 && g.roundWinner !== null) {
        enter(f[g.roundWinner], g, 'victory');
        events.push({ type: 'say', line: g.flawless ? 'flawless' : 'wins', side: g.roundWinner });
      }
      if (g.phaseT >= 230) {
        if (Math.max(...g.wins) >= rounds) { finishMatch(false); return; }
        g.round++;
        startRound();
      }
    } else if (g.phase === 'matchEnd') {
      if (g.phaseT === 60 && g.winner !== null && !g.fatalityDone) {
        enter(f[g.winner], g, 'victory');
        events.push({ type: 'say', line: g.flawless ? 'flawless' : 'wins', side: g.winner });
      }
      if (g.phaseT >= 260) g.phase = 'over';
    }
  }

  function finishMatch(fatality) {
    g.winner = g.finish ? g.finish.winner : g.wins[0] === g.wins[1] ? null : g.wins[0] > g.wins[1] ? 0 : 1;
    g.fatalityDone = fatality;
    g.phase = 'matchEnd';
    g.phaseT = 0;
    g.canAct = false;
    g.darkness = 0;
    events.push({ type: 'matchEnd', winner: g.winner, fatality });
  }

  g.step = function step(inputs) {
    events.length = 0;
    g.tick++;
    // zpomalení: simulace postoupí jen každý druhý krok (kamera a zvuk běží dál)
    if (g.slowmo > 0 && g.slowmo-- % 2 === 1) { camera(); return events; }
    const allow = g.phase === 'fight' || g.phase === 'finish';
    g.canAct = allow;
    stepFighter(f[0], allow ? inputs[0] : 0);
    stepFighter(f[1], allow ? inputs[1] : 0);
    if (g.phase !== 'fatality') {
      separate(g);
      resolveHits(g);
      projectiles.update(g);
      clampToView(g);
      updateFacing(g);
      mech.tick(g);
    }
    phaseLogic();
    camera();
    for (const x of f) for (const e of x.events) events.push(e);
    return events;
  };

  startRound();
  return g;
}
