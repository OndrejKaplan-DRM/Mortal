// game.js — zápas: kola, časovač, KO, FINISH HIM/HER, Fatality, kamera, pořadí kroku simulace, události pro zvuk a UI.

import { RULES, STAGE_W, TICK_HZ, VIEW_W } from '../config.js';
import { createRng } from '../core/rng.js';
import { applyProjectileHit, clampToView, resolveHits, separate, throwable, updateFacing } from './combat.js';
import { Fighter } from './fighter.js';
import { FINISHERS } from './finishers.js';
import { createProjectiles } from './projectiles.js';
import { enter, STATES, update } from './states.js';

export function createGame({ fighters, palettes = [0, 0], seed = 1, fxApi, rounds = RULES.roundsToWin, timer = true }) {
  const f = [new Fighter(fighters[0], 0, { palette: palettes[0] }), new Fighter(fighters[1], 1, { palette: palettes[1] })];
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
  };

  function startRound() {
    f[0].reset(-110, STAGE_W / 2);
    f[1].reset(110, STAGE_W / 2);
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
    g.flawless = winnerSide !== null && f[winnerSide].hp >= RULES.health;
    events.push({ type: 'ko', winner: winnerSide, reason });
  }

  function camera() {
    const mid = (f[0].x + f[1].x) / 2;
    const target = Math.max(0, Math.min(STAGE_W - VIEW_W, mid - VIEW_W / 2));
    g.cam.x += (target - g.cam.x) * 0.25;
  }

  function stepFighter(x, bits) {
    x.events.length = 0;
    x.feed(bits);
    if (x.hitstop > 0) { x.hitstop--; return; }
    if (x.flash > 0) x.flash--;
    update(x, g);
  }

  function phaseLogic() {
    g.phaseT++;
    if (g.phase === 'intro') {
      if (g.phaseT === 70) events.push({ type: 'say', line: 'fight' });
      if (g.phaseT >= 90) { g.phase = 'fight'; g.canAct = true; g.phaseT = 0; }
    } else if (g.phase === 'fight') {
      if (g.timerOn && g.timer > 0) g.timer--;
      const dead = f.map((x) => x.hp <= 0);
      if (dead[0] || dead[1]) {
        const w = dead[0] && dead[1] ? null : dead[0] ? 1 : 0;
        const matchPoint = w !== null && g.wins[w] + 1 >= rounds;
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
    }
    phaseLogic();
    camera();
    for (const x of f) for (const e of x.events) events.push(e);
    return events;
  };

  startRound();
  return g;
}
