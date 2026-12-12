// framedata.mjs — tabulka frame dat všech bojovníků ze simulace (src/dev/framelab.js) do docs/FRAMEDATA.md.
// node tools/forge/framedata.mjs [--json] [id…]   (soupeř pro měření: Dzich, pro Dzicha Attila)
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compileMove, mergeDefs, prepareCommands } from '../../src/fight/data.js';
import { fmtAdv, frameTable } from '../../src/dev/framelab.js';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const readJSON = (rel) => JSON.parse(readFileSync(join(ROOT, rel), 'utf8'));

export function loadHeadless(id) {
  const def = mergeDefs(readJSON('assets/fighters/common.json'), readJSON(`assets/fighters/${id}/fighter.json`));
  const sprites = readJSON(`assets/fighters/${id}/sprites.json`);
  const moves = {};
  for (const [name, m] of Object.entries(def.moves)) if (sprites.anims[m.anim]) moves[name] = compileMove(name, m, sprites);
  return { id, def, sprites, pages: [], cpuPages: [], moves, commands: prepareCommands(def, moves), palettes: sprites.palettes };
}

const args = process.argv.slice(2);
const json = args.includes('--json');
const ids = args.filter((a) => !a.startsWith('--'));
const roster = readJSON('assets/fighters/roster.json');
const all = ids.length ? ids : [...roster.fighters, ...(roster.bosses || [])];
const out = {};
for (const id of all) {
  const A = loadHeadless(id);
  const D = loadHeadless(id === 'dzich' ? 'attila' : 'dzich');
  out[id] = frameTable(A, D);
}
if (json) {
  console.log(JSON.stringify(out, null, 1));
} else {
  const L = ['# Frame data (změřeno simulací)', '',
    'Vyrábí `node tools/forge/framedata.mjs` z `src/dev/framelab.js`: útočník spustí pohyb na stojícího, pak na blokujícího',
    'soupeře z nejbližší vzdálenosti, ze které zasáhne. Snímky po 1/60 s. **Výhoda** = o kolik snímků dřív může útočník znovu',
    'jednat než soupeř (záporná = trest). KD = soupeř leží, launch = vyhozen do vzduchu (žonglování).', '',
    'Ručně neupravovat; po změně `fighter.json` nebo `common.json` spustit znovu (Forge → Moves totéž ukáže živě).', ''];
  for (const [id, rows] of Object.entries(out)) {
    L.push(`## ${id}`, '', '| Pohyb | Výška | Start | Aktivní | Zotavení | Poškození | Na zásah | Na blok | Chip | Vzdál. |',
      '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|');
    for (const r of rows) {
      if (r.whiff) { L.push(`| ${r.name} | ${r.height} | ${r.startup} | ${r.active} | ${r.recovery} | ${r.dmg} | mine se | | | |`); continue; }
      const hit = fmtAdv(r.onHit, r.hitOutcome);
      const blk = r.blockOutcome && r.blockOutcome !== 'block' ? r.blockOutcome : fmtAdv(r.onBlock, null);
      L.push(`| ${r.name} | ${r.height} | ${r.startup} | ${r.active} | ${r.recovery} | ${r.hitDmg} | ${hit} | ${blk} | ${r.chip ?? ''} | ${r.dist} |`);
    }
    L.push('');
  }
  writeFileSync(join(ROOT, 'docs/FRAMEDATA.md'), L.join('\n'));
  console.log(`docs/FRAMEDATA.md: ${Object.values(out).reduce((s, r) => s + r.length, 0)} pohybů`);
}
