// t_mech2.mjs — zbytek seznamu docs/MECHANIKY.md: konce zápasu (Infantality, Truce, Stage Kill, Flawless),
// škálování komba a opakování, hod přes blok, smrtící rána zasáhne (frame data), obrazovky Continue a Challenger.
import { BTN, DIR, RULES } from '../../src/config.js';
import { measureMove } from '../../src/dev/framelab.js';
import { createGame } from '../../src/fight/game.js';
import { enter } from '../../src/fight/states.js';
import { SCREENS2 } from '../../src/ui/screens2.js';
import { check, done, loadHeadless } from './lib.mjs';

const fx = new Proxy({}, { get: () => () => {} });
const A = loadHeadless('attila');
const D = loadHeadless('dzich');

function fight(opts = {}) {
  const g = createGame({ fighters: [A, D], seed: 7, fxApi: fx, rounds: 1, ...opts });
  for (let i = 0; i < 400 && g.phase !== 'fight'; i++) g.step([0, 0]);
  return g;
}
function place(g, x0, x1) {
  const [a, b] = g.fighters;
  a.x = x0; b.x = x1; a.facing = 1; b.facing = -1;
  for (const f of g.fighters) if (f.state !== 'stand') enter(f, g, 'stand');
}
const play = (g, seq) => seq.flatMap((s) => g.step(s).map((e) => ({ ...e })));
const hold = (bits, n) => Array.from({ length: n }, () => [bits, 0]);
/** Do fáze FINISH: soupeř bez zdraví, pak povel vítěze (vstupy po snímcích s mezerami). */
function finish(opts, x1, cmd) {
  const g = fight(opts);
  place(g, 600, x1);
  g.fighters[1].hp = 0;
  play(g, hold(0, 3));
  const seq = cmd.flatMap((b) => [[b, 0], [0, 0]]);
  return { g, ev: play(g, [...seq, ...hold(0, 400)]) };
}
const fin = (ev, kind) => ev.some((e) => e.type === 'finisher' && e.kind === kind);

{
  const { g, ev } = finish({}, 800, [DIR.DOWN, DIR.DOWN, DIR.DOWN | BTN.LK]);
  check(fin(ev, 'infantality') || ev.some((e) => e.type === 'finisher' && e.move === 'infantality'), 'Infantality: D,D,D+LK ve FINISH');
  check(g.fighters[1].scale < 0.6 && ev.some((e) => e.type === 'mech' && e.kind === 'baby'), `poražený se zmenší (${g.fighters[1].scale?.toFixed(2)})`);
}
{
  const { ev } = finish({}, 800, [DIR.DOWN, DIR.DOWN, DIR.UP | BTN.RUN]);
  check(ev.some((e) => e.type === 'finisher' && e.move === 'truce'), 'Truce: D,D,U+RUN ve FINISH');
  check(!ev.some((e) => e.type === 'blood'), 'Truce bez krve');
}
{
  const { g, ev } = finish({ arenaKill: 'chasm' }, 660, [DIR.DOWN, DIR.RIGHT, DIR.DOWN | BTN.LP]);
  check(ev.some((e) => e.type === 'finisher' && e.move === 'stageKill'), 'Stage Kill: D,F,D+LP u propasti');
  check(g.fighters[1].belowFloor && ev.some((e) => e.type === 'mech' && e.kind === 'chasmImpact'), 'poražený spadne pod podlahu');
  const { ev: ev2 } = finish({}, 660, [DIR.DOWN, DIR.RIGHT, DIR.DOWN | BTN.LP]);
  check(!ev2.some((e) => e.type === 'finisher' && e.move === 'stageKill'), 'Stage Kill jen v aréně s propastí nebo kyselinou');
}
{
  const g = fight();
  place(g, 700, 745);
  g.fighters[1].hp = 30;
  play(g, [[BTN.HP, 0], ...hold(0, 60)]);
  check(g.flawless === true, 'Flawless: výhra bez ztráty zdraví');
}
{ // škálování komba: stejný úder do rozjetého komba bere méně; opakování téhož úderu bere méně
  const dmgAfter = (comboHits, repeats) => {
    const g = fight();
    place(g, 700, 745);
    const [a, b] = g.fighters;
    b.combo.hits = comboHits;
    for (let i = 0; i < repeats; i++) a.recent.push(['HP', g.tick]);
    const hp = b.hp;
    play(g, [[BTN.HP, 0], ...hold(0, 30)]);
    return hp - b.hp;
  };
  const fresh = dmgAfter(0, 0);
  check(dmgAfter(4, 0) < fresh, `kombo škáluje (${dmgAfter(4, 0)} < ${fresh})`);
  check(dmgAfter(0, 3) < fresh, `opakovaný úder bere méně (${dmgAfter(0, 3)} < ${fresh})`);
  check(dmgAfter(0, 3) >= Math.round(fresh * 0.4) - 1, 'opakování nejvýš na 40 %');
}
{ // hod přes blok
  const g = fight();
  place(g, 700, 740);
  const [a, b] = g.fighters;
  play(g, Array.from({ length: 10 }, () => [0, BTN.BL]));
  enter(a, g, 'attack', a.data.moves.throw);
  play(g, Array.from({ length: 12 }, () => [0, BTN.BL]));
  check(b.state === 'thrown' || b.lastHitKind === 'throw', `hod nejde blokovat (${b.state})`);
}
{ // smrtící rána zasáhne stojícího soupeře (dřív minula: zásah jen na vrcholu háku)
  for (const [x, y] of [[A, D], [D, A], [loadHeadless('sarka'), A], [loadHeadless('behemoth'), D]]) {
    const r = measureMove(x, y, 'deathBlow');
    check(!r.whiff && r.hitOutcome === 'launch', `${x.id}: smrtící rána zasáhne a vyhodí (${r.whiff ? 'mine' : r.hitOutcome})`);
  }
}
{ // obrazovky Continue a Challenger: odpočet a přechod (bez grafiky)
  const gone = [];
  const app = { ui: {}, say() {}, sfx() {}, go: (n, a) => gone.push([n, a]), settings: { get: () => 0 } };
  SCREENS2.continue.enter(app, { retry: { p1: 'attila', p2: 'dzich' } });
  for (let i = 0; i < 1200 && !gone.length; i++) SCREENS2.continue.update(app);
  check(gone.length === 1 && gone[0][0] !== 'vs', `Continue: bez stisku odpočet skončí (${gone[0]?.[0]})`);
  gone.length = 0;
  SCREENS2.continue.enter(app, { retry: { p1: 'attila', p2: 'dzich' } });
  app.ui = { start: true };
  SCREENS2.continue.update(app);
  check(gone[0]?.[0] === 'vs' && gone[0][1].p2 === 'dzich', 'Continue: Start = odveta se stejným soupeřem');
  gone.length = 0; app.ui = {};
  SCREENS2.challenger.enter(app, { vs: { p1: 'attila', p2: 'dzich', shade: true } });
  for (let i = 0; i < 200 && !gone.length; i++) SCREENS2.challenger.update(app);
  check(gone[0]?.[0] === 'vs' && gone[0][1].shade, 'Challenger: po výzvě souboj se stínem');
}
check(RULES.health === 1000, 'pravidla beze změny');
done('mechaniky 2');
