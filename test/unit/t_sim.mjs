// t_sim.mjs — simulace bez grafiky: zápas dvou AI je deterministický (stejné semínko = stejný průběh),
// skončí v časovém limitu, žádné NaN; každá fatalita a animalita doběhne bez výjimky.
import { createAI } from '../../src/fight/ai.js';
import { createGame } from '../../src/fight/game.js';
import { check, done, loadHeadless, readJSON } from './lib.mjs';

const fx = new Proxy({}, { get: () => () => {} });
const roster = readJSON('assets/fighters/roster.json').fighters;
const data = Object.fromEntries(roster.map((id) => [id, loadHeadless(id)]));

function match(a, b, seed, levels = [2, 3], limit = 60 * 60 * 6) {
  const g = createGame({ fighters: [data[a], data[b]], seed, fxApi: fx });
  const ai = [createAI(levels[0]), createAI(levels[1])];
  const trace = [];
  let nan = false;
  while (g.tick < limit && g.phase !== 'matchEnd') {
    g.step([ai[0].think(g.fighters[0], g), ai[1].think(g.fighters[1], g)]);
    for (const f of g.fighters) if (!Number.isFinite(f.x) || !Number.isFinite(f.y) || !Number.isFinite(f.hp)) nan = true;
    if (g.tick % 30 === 0) trace.push(g.fighters.map((f) => `${f.x.toFixed(2)},${f.y.toFixed(2)},${f.hp},${f.state}`).join('|'));
  }
  return { g, trace: trace.join('\n'), nan };
}

for (const [a, b] of [[roster[0], roster[1]], [roster[1], roster[0]]]) {
  const r1 = match(a, b, 42);
  const r2 = match(a, b, 42);
  const r3 = match(a, b, 43);
  check(r1.trace === r2.trace, `${a} vs ${b}: stejné semínko = stejný průběh`);
  check(r1.trace !== r3.trace, `${a} vs ${b}: jiné semínko = jiný průběh`);
  check(!r1.nan, `${a} vs ${b}: žádné NaN`);
  check(r1.g.phase === 'matchEnd', `${a} vs ${b}: zápas skončil (${r1.g.phase}, ${(r1.g.tick / 60).toFixed(0)} s, výhry ${r1.g.wins})`);
  check(r1.g.fighters.every((f) => f.hp >= 0 && f.hp <= 1000), `${a} vs ${b}: zdraví v mezích`);
}

// dokončovací pohyby: spustit skript přímo, dojet do konce
for (const id of roster) {
  const d = data[id];
  for (const [name, m] of Object.entries(d.moves)) {
    if (!m.script) continue;
    const g = createGame({ fighters: [d, data[roster.find((x) => x !== id)]], seed: 5, fxApi: fx });
    for (let i = 0; i < 400 && g.phase !== 'fight'; i++) g.step([0, 0]);
    let err = null;
    try {
      g.startFinisher(g.fighters[0], m);
      for (let i = 0; i < 900 && g.phase === 'fatality'; i++) g.step([0, 0]);
    } catch (e) { err = e; }
    check(!err, `${id}/${name}: skript bez výjimky ${err ? err.message : ''}`);
    check(g.phase !== 'fatality', `${id}/${name}: skript doběhl (fáze ${g.phase})`);
  }
}
done('simulace');
