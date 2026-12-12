// t_framedata.mjs — frame data všech pohybů ze simulace (src/dev/framelab.js, totéž ukazuje Forge › Moves):
// každý pohyb zasáhne stojícího soupeře, nízké útoky jde vykrýt v podřepu, hod projde krytem a výhoda na blok
// je v mezích žánru (nic není „bezpečné +15“ ani „−50“). Měřeno proti Dzichovi (Dzich proti Attilovi).
import { frameTable } from '../../src/dev/framelab.js';
import { check, done, loadHeadless, readJSON } from './lib.mjs';

const roster = readJSON('assets/fighters/roster.json');
for (const id of [...roster.fighters, ...(roster.bosses || [])]) {
  const rows = frameTable(loadHeadless(id), loadHeadless(id === 'dzich' ? 'attila' : 'dzich'));
  check(rows.length >= 14, `${id}: ${rows.length} měřitelných pohybů`);
  const whiff = rows.filter((r) => r.whiff).map((r) => r.name);
  check(whiff.length === 0, `${id}: každý pohyb zasáhne stojícího soupeře (mine: ${whiff.join(', ') || '—'})`);
  for (const r of rows.filter((x) => !x.whiff)) {
    if (r.height === 'throw') { check(r.blockOutcome === 'throw', `${id}/${r.name}: hod projde krytem`); continue; }
    check(r.blockOutcome === 'block' || r.blockOutcome === 'crush', `${id}/${r.name}: jde vykrýt (${r.blockOutcome})`);
    if (r.onBlock !== null && r.onBlock !== undefined) check(r.onBlock <= 12 && r.onBlock >= -40, `${id}/${r.name}: výhoda na blok v mezích (${r.onBlock})`);
    check(r.startup >= 3 && r.startup <= 30, `${id}/${r.name}: náběh ${r.startup} snímků`);
  }
}
done('frame data');
