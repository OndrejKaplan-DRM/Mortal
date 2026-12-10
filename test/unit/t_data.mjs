// t_data.mjs — data bojovníků: ≥ 256 spritů, animace a boxy úplné, frame data podle návrhu (docs/DESIGN.md).
import { PHYS } from '../../src/config.js';
import { walkRate } from '../../src/fight/states.js';
import { check, done, loadHeadless, readJSON } from './lib.mjs';

const rosterDoc = readJSON('assets/fighters/roster.json');
const roster = rosterDoc.fighters;
const bosses = rosterDoc.bosses ?? [];
check(Array.isArray(roster) && roster.length >= 3, 'roster má aspoň 3 hratelné bojovníky');
check(bosses.includes('behemoth'), 'Behemoth je boss (není ve výběru)');
check(!roster.some((id) => bosses.includes(id)), 'boss není mezi hratelnými');
for (const id of [...roster, ...bosses]) {
  const boss = bosses.includes(id);
  const d = loadHeadless(id);
  const S = d.sprites;
  check(S.frames.length > 256, `${id}: víc než 256 spritů (${S.frames.length})`);
  for (const [name, a] of Object.entries(S.anims)) {
    check(a.frames.length > 0 && a.frames.every((f) => f >= 0 && f < S.frames.length), `${id}/${name}: snímky v rozsahu`);
    check(a.ticks.length === a.frames.length && a.ticks.every((t) => t >= 1), `${id}/${name}: délky snímků`);
    check(a.peak >= 0 && a.peak < a.frames.length, `${id}/${name}: vrchol v rozsahu`);
  }
  for (const [i, fr] of S.frames.entries()) {
    if (!fr.hurt || !fr.hurt.torso || !fr.hurt.head) { check(false, `${id}: snímek ${i} bez hurt boxů trupu/hlavy`); break; }
  }
  for (const [name, m] of Object.entries(d.def.moves)) check(!!d.moves[name], `${id}: pohyb ${name} má animaci ${m.anim}`);
  for (const [name, m] of Object.entries(d.moves)) {
    for (const h of m.hits) {
      check(h.t0 >= 1 && h.t1 > h.t0 && h.t1 <= m.total, `${id}/${name}: aktivní snímky ${h.t0}–${h.t1} z ${m.total}`);
      check(typeof h.dmg === 'number' && h.dmg > 0, `${id}/${name}: poškození`);
    }
  }
  const M = d.moves;
  const startup = (n) => M[n].hits[0].t0;
  check(startup('LP') <= 6, `${id}: rychlý úder LP startuje do 6 snímků (${startup('LP')})`);
  check(startup('LP') < startup('HP'), `${id}: LP rychlejší než HP`);
  const normals = ['LP', 'LP2', 'HP', 'HP2', 'LK', 'HK', 'roundhouse', 'sweep', 'crouchPunch', 'crouchKick', 'knee', 'jumpPunch', 'jumpKick'];
  const maxNormal = Math.max(...normals.filter((n) => M[n]).map((n) => Math.max(...M[n].hits.map((h) => h.dmg))));
  check(M.uppercut.hits[0].dmg > maxNormal, `${id}: spodní hák je největší jednotlivý zásah (${M.uppercut.hits[0].dmg} > ${maxNormal})`);
  // dosah háku (Ondřej 2026-12-10: prodloužit): přední hrana boxu v aktivních snímcích vč. grow aspoň jako přikrčený úder
  const reach = (m) => Math.max(...m.hits.flatMap((h) => m.frames.slice(h.f0, h.f1 + 1).map((f) => (S.frames[f].hit[h.box]?.[2] ?? -99) + (h.grow?.[2] ?? 0))));
  check(reach(M.uppercut) >= reach(M.crouchPunch), `${id}: hák dosáhne aspoň jako přikrčený úder (${reach(M.uppercut)} ≥ ${reach(M.crouchPunch)} px)`);
  check(M.sweep.hits[0].height === 'low', `${id}: podmet je nízký`);
  // Ondřej 2026-12-10: „bojovníci chodí pozpátku“ – chůze vpřed musí z mocapu vést dopředu, vzad dozadu,
  // a přehrávání (walkRate) musí stíhat posun bez klouzání: rychlost kroků × přehrávání ≈ posun hry (±15 %)
  check(S.anims.walkF.speed > 0 && S.anims.walkB.speed < 0, `${id}: chůze vpřed jde dopředu (${S.anims.walkF.speed}), vzad dozadu (${S.anims.walkB.speed})`);
  for (const w of ['walkF', 'walkB']) {
    const perTick = d.def.stats[w] ?? PHYS[w];
    const rate = walkRate({ data: d }, w, perTick);
    const slide = (perTick * 60) / (Math.abs(S.anims[w].speed) * rate);
    check(slide > 0.85 && slide < 1.15, `${id}/${w}: kroky stíhají posun (poměr ${slide.toFixed(2)}, přehrávání ${rate.toFixed(2)}×)`);
  }
  // vstávání (Ondřej 2026-12-10: „trvá věčnost, 3× déle“, bylo ~4 s): ležení + animace vstávání do 0,85 s
  const up = PHYS.lieTicks + S.anims.getUp.ticks.reduce((a, b) => a + b, 0);
  check(up >= 30 && up <= 51, `${id}: ze země na nohy za ${up} snímků (30–51)`);
  check(M.roundhouse.hits[0].knock, `${id}: otočka srazí`);
  const specials = d.commands.filter((c) => /special/.test(c.move));
  check(specials.length >= 2, `${id}: aspoň 2 speciální pohyby`);
  if (boss) {
    check(d.def.stats.defense < 1 && d.def.stats.dmgMul > 1 && d.def.stats.noThrow, `${id}: boss vydrží víc, bije víc, nejde hodit`);
    check(S.frames.some((fr) => fr.hurt.head[3] > 190), `${id}: obr (hlava nad 190 px)`);
    continue;
  }
  check(d.commands.some((c) => d.moves[c.move]?.finisher || /fatality/.test(c.move)), `${id}: fatalita`);
  check(d.commands.some((c) => /animality/i.test(c.move) || d.moves[c.move]?.finisherKind === 'animality'), `${id}: animalita`);
}
done('data bojovníků');
