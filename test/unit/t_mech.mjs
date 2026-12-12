// t_mech.mjs — systémy z mechanics.js (parafráze MK a SF) v simulaci bez grafiky: každý systém má scénář
// se vstupy po snímcích a kontrolu výsledku (událost, stav, zdraví, měřák). Seznam: docs/MECHANIKY.md.
import { BTN, DIR, MECH, RULES } from '../../src/config.js';
import { createGame } from '../../src/fight/game.js';
import { enter } from '../../src/fight/states.js';
import { check, done, loadHeadless } from './lib.mjs';

const fx = new Proxy({}, { get: () => () => {} });
const A = loadHeadless('attila');
const D = loadHeadless('dzich');
const B = loadHeadless('behemoth');
const F1 = DIR.RIGHT; // P1 hledí doprava: vpřed = vpravo
const B1 = DIR.LEFT;
const F2 = DIR.LEFT; // P2 hledí doleva

function fight(p1 = A, p2 = D, opts = {}) {
  const g = createGame({ fighters: [p1, p2], seed: 7, fxApi: fx, ...opts });
  for (let i = 0; i < 400 && g.phase !== 'fight'; i++) g.step([0, 0]);
  return g;
}
function place(g, x0 = 700, x1 = 758) {
  const [a, b] = g.fighters;
  a.x = x0; b.x = x1; a.facing = 1; b.facing = -1;
  for (const f of g.fighters) if (f.state !== 'stand') enter(f, g, 'stand');
}
/** Kroky s vstupy: seq = pole [bity P1, bity P2] po snímcích; vrací všechny události. */
function play(g, seq) {
  const ev = [];
  for (const s of seq) ev.push(...g.step(s).map((e) => ({ ...e })));
  return ev;
}
const hold = (bits, n, other = 0) => Array.from({ length: n }, () => [bits, other]);
const hold2 = (bits, n) => Array.from({ length: n }, () => [0, bits]);
const mech = (ev, kind) => ev.filter((e) => e.type === 'mech' && e.kind === kind);
const tap = (bits, gap = 0) => [[bits, 0], ...hold(0, gap)];

// --- COUNTER a PUNISH: zásah do rozjetého útoku / do zotavení
{
  const g = fight(); place(g);
  const [a, b] = g.fighters;
  enter(b, g, 'attack', b.data.moves.HK);
  const hp0 = b.hp;
  const ev = play(g, [...tap(BTN.LP), ...hold(0, 20)]);
  check(mech(ev, 'counter').length === 1, `counter hit při startu HK (${ev.filter((e) => e.type === 'mech').map((e) => e.kind)})`);
  const g2 = fight(); place(g2);
  const ev2 = play(g2, [...tap(BTN.LP), ...hold(0, 20)]);
  const plain = 1000 - g2.fighters[1].hp;
  check(hp0 - b.hp > plain, `counter bolí víc (${hp0 - b.hp} > ${plain})`);
  check(mech(ev2, 'counter').length === 0, 'bez útoku soupeře žádný counter');
  check(mech(ev2, 'firstBlood').length === 1, 'první krev zápasu ohlášena');
}
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  enter(b, g, 'attack', b.data.moves.HK);
  b.moveT = b.move.hits[b.move.hits.length - 1].t1 + 1; // po aktivních snímcích = zotavení
  b.st.stagger = 40; // dlouhé zotavení, aby úder P1 stihl dopadnout
  const ev = play(g, [...tap(BTN.LP), ...hold(0, 20)]);
  check(mech(ev, 'punish').length === 1, 'punish při zotavení');
}
// --- DEFLECT: ťuknutí BL těsně před zásahem
{
  const g = fight(); place(g);
  const [a, b] = g.fighters;
  enter(b, g, 'attack', b.data.moves.LP);
  const t0 = b.move.hits[0].t0;
  const seq = [];
  for (let t = 0; t < 30; t++) seq.push([t === t0 - 3 ? BTN.BL : 0, 0]);
  const ev = play(g, seq);
  check(mech(ev, 'deflect').length === 1, `odraz (deflect) ťuknutím BL (${ev.filter((e) => e.type === 'mech').map((e) => e.kind)})`);
  check(a.hp === RULES.health, 'odražený úder nebere zdraví');
}
// --- THROW ESCAPE: LP v okně vymanění
{
  const g = fight(); place(g, 700, 745);
  const [a, b] = g.fighters;
  const seq = [[BTN.LP, 0]];
  for (let t = 0; t < 40; t++) seq.push([0, t === 3 ? BTN.LP : 0]);
  const ev = play(g, seq);
  check(mech(ev, 'escape').length === 1, 'vymanění z hodu (LP do 8 snímků)');
  check(b.hp === RULES.health, 'po vymanění žádné poškození');
  const g2 = fight(); place(g2, 700, 745);
  play(g2, [[BTN.LP, 0], ...hold(0, 40)]);
  check(g2.fighters[1].hp < RULES.health, 'hod bez vymanění poškodí (po okně)');
}
// --- DASH, BACKDASH
{
  const g = fight(); place(g, 600, 900);
  const a = g.fighters[0];
  const ev = play(g, [[F1, 0], [0, 0], [F1, 0], ...hold(0, 4)]);
  check(a.state === 'dash' || a.x > 610, `úskok vpřed dvojím ťuknutím (${a.state}, x ${a.x.toFixed(0)})`);
  const g2 = fight(); place(g2, 600, 900);
  const a2 = g2.fighters[0];
  play(g2, [[B1, 0], [0, 0], [B1, 0], ...hold(0, 4)]);
  check(a2.state === 'backdash' && a2.invuln === 1, `odskok vzad s nezranitelností (${a2.state})`);
  check(!ev.some((e) => e.type === 'attack'), 'úskok nespustil útok');
}
// --- RUN METER (MK3): běh dojde
{
  const g = fight(); place(g, 300, 1300);
  const a = g.fighters[0];
  play(g, hold(F1 | BTN.RUN, 30));
  check(a.state === 'run', 'běh s RUN + vpřed');
  play(g, hold(F1 | BTN.RUN, 120));
  check(a.mech.run < MECH.runMin && a.state !== 'run', `měřák běhu dojde a běh skončí (${a.mech.run.toFixed(1)}, ${a.state})`);
  play(g, hold(0, 120));
  check(a.mech.run > 50, 'měřák se dobije');
}
// --- FURY, ENHANCED, BREAKER
{
  const g = fight(); place(g);
  const [a, b] = g.fighters;
  play(g, [...tap(BTN.HP), ...hold(0, 30)]);
  check(a.mech.fury > 0 && b.mech.fury > 0, `fury roste útočníkovi i obránci (${a.mech.fury.toFixed(1)}, ${b.mech.fury.toFixed(1)})`);
}
{
  const g = fight(); place(g, 700, 790);
  const [a, b] = g.fighters;
  a.mech.fury = 150;
  // Attila special1 = B,F+HP (Boar Charge); BL držet při stisku HP
  const ev = play(g, [[B1, 0], [B1, 0], [F1, 0], [F1 | BTN.HP | BTN.BL, 0], ...hold(0, 40)]);
  check(mech(ev, 'enhanced').length === 1 || a.mech.fury <= 50, `zesílený speciál stojí díl fury (fury ${a.mech.fury.toFixed(0)})`);
}
{
  const g = fight(); place(g);
  const [a, b] = g.fighters;
  b.mech.fury = 250;
  b.combo.hits = 3;
  enter(b, g, 'hitstun', { stun: 20, crouch: false, height: 'mid' });
  const ev = play(g, [[0, F2 | BTN.BL], ...hold(0, 3)]);
  check(mech(ev, 'breaker').length === 1, 'průlom komba F + BL za dva díly');
  check(a.state === 'knockdown' && b.mech.fury < 100, `útočník odhozen, fury utracena (${a.state}, ${b.mech.fury.toFixed(0)})`);
}
// --- BLOODLUST
{
  const g = fight(); place(g);
  const a = g.fighters[0];
  a.hp = 400;
  const ev = play(g, [[BTN.HP | BTN.HK, 0], ...hold(0, 40)]);
  check(mech(ev, 'bloodlust').length === 1 && a.mech.bloodlust > 0, 'krvežíznivost HP+HK při zdraví ≤ 50 %');
  const g2 = fight(); place(g2);
  const ev2 = play(g2, [[BTN.HP | BTN.HK, 0], ...hold(0, 5)]);
  check(mech(ev2, 'bloodlust').length === 0, 'při plném zdraví nejde');
}
// --- STUN → DIZZY, GUARD CRUSH
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  b.mech.stun = MECH.stunMax - 10;
  const ev = play(g, [...tap(BTN.HP), ...hold(0, 60)]);
  check(mech(ev, 'dizzy').length === 1 && b.state === 'stunned', `plné omráčení → závrať (${b.state})`);
}
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  b.mech.guard = MECH.guardMax - 5;
  const ev = play(g, [[BTN.HP, BTN.BL], ...hold(0, 20, BTN.BL)]);
  check(mech(ev, 'guardCrush').length === 1 && b.state === 'guardCrush', `rozbitý kryt (${b.state})`);
}
// --- CHIP neubije
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  b.hp = 2;
  play(g, [[BTN.HP, BTN.BL], ...hold(0, 20, BTN.BL)]);
  check(b.hp >= 1, `blok nezabije (hp ${b.hp})`);
}
// --- ARMOR (Behemoth)
{
  const g = fight(A, B); place(g);
  const b = g.fighters[1];
  enter(b, g, 'attack', b.data.moves.HP);
  const ev = play(g, [...tap(BTN.LP), ...hold(0, 6)]);
  check(mech(ev, 'armor').length === 1, `pancíř Behemotha (${ev.filter((e) => e.type === 'mech').map((e) => e.kind)})`);
  check(b.state === 'attack', 'útok Behemotha pokračuje');
}
// --- WALL BOUNCE, GROUND BOUNCE, juggle gravity, QUICK RISE
{
  const g = fight(); place(g, 1400, 1540);
  const b = g.fighters[1];
  enter(b, g, 'launched', { vx: 6, vy: 6 });
  const ev = play(g, hold(0, 40));
  check(mech(ev, 'wallBounce').length === 1, 'odraz od stěny');
}
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  enter(b, g, 'launched', { vx: 1, vy: 5 });
  b.st.groundBounce = true;
  const ev = play(g, hold(0, 40));
  check(mech(ev, 'groundBounce').length === 1, 'odraz od země');
}
{
  const air = (j) => {
    const g = fight(); place(g);
    const b = g.fighters[1];
    b.juggle = j;
    enter(b, g, 'launched', { vx: 0, vy: 8 });
    let n = 0;
    while (b.state === 'launched' && n < 200) { g.step([0, 0]); n++; }
    return n;
  };
  check(air(3) < air(0), 'žonglování: každý zásah víc táhne k zemi');
}
{
  const g = fight(); place(g);
  const b = g.fighters[1];
  enter(b, g, 'knockdown', { vx: 0 });
  const ev = play(g, hold2(BTN.BL, 60));
  check(mech(ev, 'quickRise').length === 1, 'rychlé vstávání držením BL');
}
// --- DEATH BLOW
{
  const g = fight(); place(g);
  const a = g.fighters[0];
  a.hp = 250;
  const ev = play(g, [[B1, 0], [B1, 0], [F1, 0], [F1, 0], [B1, 0], [B1 | BTN.HP, 0], ...hold(0, 60)]);
  check(mech(ev, 'deathBlow').length === 1 && a.mech.deathBlowUsed, 'smrtící rána při zdraví ≤ 30 %');
  const ev2 = play(g, [[B1, 0], [F1, 0], [B1 | BTN.HP, 0], ...hold(0, 30)]);
  check(mech(ev2, 'deathBlow').length === 0, 'jen jednou za zápas');
}
// --- DIAL-A-KOMBO a SPECIAL CANCEL
{
  const g = fight(); place(g, 700, 750);
  const a = g.fighters[0];
  const seq = [];
  for (let t = 0; t < 80; t++) seq.push([t === 0 || t === 12 ? BTN.HP : t === 26 ? BTN.LK : 0, 0]);
  const ev = play(g, seq);
  const s = mech(ev, 'string');
  check(s.length >= 1 && s[s.length - 1].n >= 3, `řetěz HP, HP, LK (${s.map((e) => e.n)})`);
}
{
  const g = fight(); place(g, 700, 764); // za blízkou vzdáleností (LP by byl hod)
  const a = g.fighters[0];
  const seq = [[BTN.LP, 0], ...hold(0, 7), [B1, 0], [B1, 0], [F1, 0], [F1 | BTN.HP, 0], ...hold(0, 3)];
  play(g, seq);
  check(a.state === 'attack' && a.move.name === 'special1', `zrušení úderu do speciálu (${a.move?.name})`);
}
// --- REVERSAL
{
  const g = fight(); place(g, 700, 790);
  const [a, b] = g.fighters;
  a.mech.recoverTick = g.tick + 3;
  const ev = play(g, [[B1, 0], [B1, 0], [F1, 0], [F1 | BTN.HP, 0], ...hold(0, 30)]);
  check(mech(ev, 'reversal').length === 1, 'reversal: speciál hned po vzpamatování');
}
// --- OVERKILL, MERCY, SLOW-MO, ENDURANCE
{
  const g = fight(A, D, { rounds: 1 });
  place(g);
  const b = g.fighters[1];
  b.hp = 5;
  b.combo.hits = 5;
  const ev = play(g, [...tap(BTN.HP), ...hold(0, 30)]);
  check(ev.some((e) => e.type === 'finisher' && e.kind === 'overkill'), 'Overkill po dlouhém kombu bez FINISH');
  check(g.slowmo >= 0 && ev.some((e) => e.type === 'hit'), 'smrtelný zásah');
}
{
  const g = fight(A, D, { rounds: 1 });
  place(g, 600, 900);
  const b = g.fighters[1];
  b.hp = 0;
  play(g, hold(0, 3));
  check(g.phase === 'finish', `FINISH (${g.phase})`);
  const ev = play(g, [[DIR.DOWN, 0], [0, 0], [DIR.DOWN, 0], [0, 0], [DIR.DOWN | BTN.RUN, 0], ...hold(0, 4)]);
  check(mech(ev, 'mercy').length === 1 && g.phase === 'fight' && b.hp > 0, `Mercy vrátí zápas (${g.phase}, hp ${b.hp})`);
}
{
  const g = fight(A, D, { endurance: [loadHeadless('sarka')] });
  place(g);
  g.fighters[1].hp = 0;
  const ev = play(g, hold(0, 3));
  check(mech(ev, 'endurance').length === 1 && g.fighters[1].data.id === 'sarka' && g.fighters[1].hp === RULES.health,
    'vytrvalostní kolo: další soupeř do stejného kola');
  check(g.phase === 'fight', 'kolo pokračuje');
}
// --- AIR THROW, TAUNT, SIZZLE, HEARTBEAT, MEDAILONY, RUNY
{
  const g = fight(); place(g, 700, 740);
  const [a, b] = g.fighters;
  for (const f of [a, b]) { enter(f, g, 'air'); f.y = 60; }
  const ev = play(g, [[BTN.LP, 0], ...hold(0, 3)]);
  check(mech(ev, 'airThrow').length === 1 && b.state === 'thrown', `hod ve vzduchu (${b.state})`);
}
{
  const g = fight(); place(g, 500, 900);
  const a = g.fighters[0];
  const ev = play(g, [[DIR.DOWN, 0], [0, 0], [DIR.UP | BTN.RUN, 0], ...hold(0, 80)]);
  check(mech(ev, 'taunt').length === 1 && a.mech.fury >= MECH.furyTaunt, `posměch přidá fury (${a.mech.fury})`);
}
{
  const keep = MECH.sizzleChance;
  MECH.sizzleChance = 1;
  const g = fight(); place(g, 700, 745);
  const ev = play(g, [[DIR.DOWN, 0], [DIR.DOWN | BTN.HP, 0], ...hold(DIR.DOWN, 30)]);
  MECH.sizzleChance = keep;
  check(mech(ev, 'sizzle').length === 1, 'tajná hláška při háku');
}
{
  const g = fight(); place(g, 500, 900);
  g.fighters[0].hp = 150;
  const ev = play(g, hold(0, 120));
  check(ev.some((e) => e.type === 'sfx' && e.name === 'heartbeat'), 'tep srdce při zdraví ≤ 20 %');
}
{
  const g = fight(A, D, { rounds: 2 });
  place(g);
  const [a, b] = g.fighters;
  a.hp = 900; // ne flawless
  b.hp = 0;
  b.lastHitKind = 'special';
  play(g, hold(0, 5));
  check(g.winKinds[0][0] === 'special', `medailon podle druhu výhry (${g.winKinds[0]})`);
}
{
  const g = fight(A, D, { mods: { halfHealth: [true, false] } });
  check(g.fighters[0].hp === RULES.health / 2 && g.fighters[1].hp === RULES.health, 'runový kód: poloviční zdraví P1');
}
// --- BONE BREAKER (hák jako counter), FIRST BLOOD jen jednou
{
  const g = fight(); place(g, 700, 745);
  const b = g.fighters[1];
  enter(b, g, 'attack', b.data.moves.HK);
  b.st.stagger = 40;
  for (const h of b.move.hits) b.hitsDone.add(h.idx); // soupeř je v útoku, ale P1 netrefí (jen startup)
  const ev = play(g, [[DIR.DOWN, 0], [DIR.DOWN | BTN.HP, 0], ...hold(DIR.DOWN, 40)]);
  check(mech(ev, 'boneBreaker').length === 1, `drtivý úder: hák do rozjetého útoku (${ev.filter((e) => e.type === 'mech').map((e) => e.kind)})`);
  const ev2 = play(g, [...tap(BTN.LP), ...hold(0, 30)]);
  check(mech(ev2, 'firstBlood').length === 0, 'první krev jen jednou');
}
// --- PROVE YOUR STRENGTH, RUNOVÉ KÓDY, FRAME DATA (logika obrazovek bez grafiky)
{
  const { proveStep, MATERIALS, PROVE, decodeRunes } = await import('../../src/ui/screens2.js');
  let p = 0;
  for (let t = 0; t < 240; t++) p = proveStep(p, t % 3 === 0 ? BTN.LP | BTN.HP : 0); // rychlé mačkání oběma
  check(p >= MATERIALS[2].need, `rychlé mačkání rozbije železo (${p.toFixed(2)})`);
  let q = 0;
  for (let t = 0; t < 240; t++) q = proveStep(q, t % 20 === 0 ? BTN.LP : 0);
  check(q < MATERIALS[0].need, `líné mačkání nerozbije ani dřevo (${q.toFixed(2)})`);
  check(MATERIALS.every((m, i) => i === 0 || m.need > MATERIALS[i - 1].need) && PROVE.ticks > 0, 'materiály od nejsnazšího');
  check(decodeRunes([1, 0, 0, 1, 0, 0])?.mods.noBlood === true, 'runa 100-100 vypne krev');
  check(decodeRunes([3, 3, 3, 3, 3, 3]) === null, 'neznámá kombinace nic nedělá');
  const { frameData } = await import('../../src/ui/training.js');
  const fd = frameData(A.moves.LP);
  check(fd && fd.startup > 0 && fd.active > 0 && fd.recovery >= 0, `frame data LP (${JSON.stringify(fd)})`);
}
done('mechaniky');
