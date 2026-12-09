// lib.mjs — pomůcky jednotkových testů: načtení bojovníka bez WebGL (jen data), jednoduché aserce.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compileMove, mergeDefs } from '../../src/fight/data.js';
import { parseCommand } from '../../src/core/commands.js';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
export const readJSON = (rel) => JSON.parse(readFileSync(join(ROOT, rel), 'utf8'));

/** Data bojovníka jako loadFighter, ale bez textur (pages prázdné). */
export function loadHeadless(id) {
  const common = readJSON('assets/fighters/common.json');
  const def = mergeDefs(common, readJSON(`assets/fighters/${id}/fighter.json`));
  const sprites = readJSON(`assets/fighters/${id}/sprites.json`);
  const moves = {};
  for (const [name, m] of Object.entries(def.moves)) if (sprites.anims[m.anim]) moves[name] = compileMove(name, m, sprites);
  const commands = def.commands.filter((c) => moves[c.move]).map((c) => ({ ...c, parsed: parseCommand(c.input) }));
  return { id, def, sprites, pages: [], cpuPages: [], moves, commands, palettes: sprites.palettes };
}

let fails = 0;
let count = 0;
export function check(cond, msg) {
  count++;
  if (!cond) {
    fails++;
    console.log('  ✗ ' + msg);
  }
}
export function done(name) {
  console.log(`${name}: ${count - fails}/${count}`);
  process.exit(fails ? 1 : 0);
}
