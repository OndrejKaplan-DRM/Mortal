// framelab.js — frame data změřená simulací (Forge v dev režimu i tools/forge/framedata.mjs): útočník spustí pohyb
// na stojícího nebo blokujícího soupeře, měří se snímek zásahu, kdy kdo zase ovládá postavu (výhoda), poškození.
// Čistá funkce nad createGame: bez grafiky, deterministická (stejná čísla v prohlížeči i v Node).
import { BTN, DIR } from '../config.js';
import { createGame } from '../fight/game.js';
import { enter, STATES } from '../fight/states.js';

const FX = new Proxy({}, { get: () => () => {} });
const SKIP = new Set(['finisher', 'mercy', 'taunt', 'truce']);
const OUTCOME = { hitstun: 'hit', launched: 'launch', knockdown: 'KD', thrown: 'throw', blockstun: 'block', dizzy: 'dizzy',
  guardCrush: 'crush', stunned: 'stun', deflect: 'deflect' };

/** Pohyby, které má smysl měřit (mají zásah a nejsou to dokončovací skripty). */
export function measurable(data) {
  return Object.values(data.moves).filter((m) => m.hits?.length && !SKIP.has(m.kind) && !m.finisher && !m.air);
}

function arena(A, D) {
  const g = createGame({ fighters: [A, D], seed: 7, fxApi: FX, timer: false });
  for (let i = 0; i < 400 && g.phase !== 'fight'; i++) g.step([0, 0]);
  return g;
}

/** Jeden pokus: vzdálenost dist, soupeř stojí (mode 'hit') nebo drží blok (mode 'block'). */
function trial(A, D, move, dist, mode) {
  const g = arena(A, D);
  const [a, b] = g.fighters;
  a.x = 700; b.x = 700 + dist; a.facing = 1; b.facing = -1;
  for (const f of g.fighters) if (f.state !== 'stand') enter(f, g, 'stand');
  const low = move.hits.some((h) => h.height === 'low');
  const guard = mode === 'block' ? BTN.BL | (low ? DIR.DOWN : 0) : 0;
  for (let i = 0; i < 14; i++) g.step([0, guard]); // soupeř zaujme kryt (do podřepu trvá pár snímků)
  const hp0 = b.hp;
  enter(a, g, 'attack', a.data.moves[move.name]);
  let contact = -1; let outcome = null; let aFree = -1; let bFree = -1;
  for (let t = 1; t <= 300; t++) {
    g.step([0, guard]);
    if (contact < 0) {
      const o = OUTCOME[b.state];
      if (o) { contact = t; outcome = o; }
      if (a.state !== 'attack' && contact < 0) return { whiff: true, total: t };
      continue;
    }
    if (aFree < 0 && STATES[a.state]?.ctrl) aFree = t;
    if (bFree < 0 && STATES[b.state]?.ctrl) bFree = t;
    if (aFree >= 0 && bFree >= 0) break;
  }
  if (contact < 0) return { whiff: true };
  return { contact, outcome, adv: aFree >= 0 && bFree >= 0 ? bFree - aFree : null, dmg: hp0 - b.hp, dist };
}

/** Změří pohyb: nejbližší vzdálenost, kde zasáhne, pak na zásah i na blok. */
export function measureMove(A, D, name, { dists = [40, 52, 64, 78, 92, 108, 126, 150, 180, 220, 280] } = {}) {
  const move = A.moves[name];
  const hit = move.hits[0];
  const last = move.hits[move.hits.length - 1];
  const row = { name, startup: move.startup + 1, active: hit.t1 - hit.t0, recovery: move.total - last.t1, total: move.total,
    dmg: move.hits.reduce((s, h) => s + (h.dmg || 0), 0), height: hit.height || 'mid' };
  for (const d of dists) {
    const r = trial(A, D, move, d, 'hit');
    if (r.whiff) continue;
    row.dist = d; row.onHit = r.adv; row.hitOutcome = r.outcome; row.hitDmg = r.dmg; row.contact = r.contact;
    const bl = trial(A, D, move, d, 'block');
    if (!bl.whiff) { row.onBlock = bl.adv; row.blockOutcome = bl.outcome; row.chip = bl.dmg; }
    return row;
  }
  row.whiff = true;
  return row;
}

/** Celá tabulka bojovníka (proti zvolenému soupeři). */
export function frameTable(A, D) {
  return measurable(A).map((m) => measureMove(A, D, m.name));
}

/** Čitelná výhoda: +3, −7, KD (soupeř leží), — (neměřeno). */
export function fmtAdv(v, outcome) {
  if (outcome === 'KD' || outcome === 'launch' || outcome === 'throw') return outcome;
  if (v === null || v === undefined) return '—';
  return v > 0 ? `+${v}` : `${v}`;
}
