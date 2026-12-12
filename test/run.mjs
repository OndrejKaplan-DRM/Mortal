// run.mjs — spouštěč testů: node test/run.mjs [unit|browser|all]. Jednotkové testy jsou test/unit/t_*.mjs,
// prohlížečové test/browser/{smoke,arenas,forge}.mjs (potřebují dist/ a Playwright). Každý test = samostatný proces.
import { spawnSync } from 'node:child_process';
import { readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const which = process.argv[2] || 'unit';
const files = [];
if (which === 'unit' || which === 'all') {
  for (const f of readdirSync(join(here, 'unit')).sort()) if (/^t_.*\.mjs$/.test(f)) files.push(join(here, 'unit', f));
}
if (which === 'browser' || which === 'all') files.push(join(here, 'browser', 'smoke.mjs'), join(here, 'browser', 'arenas.mjs'), join(here, 'browser', 'forge.mjs'));
let failed = 0;
for (const f of files) {
  const t0 = Date.now();
  const r = spawnSync(process.execPath, [f], { encoding: 'utf8', timeout: 240000 });
  const ok = r.status === 0;
  if (!ok) failed++;
  const name = f.slice(here.length + 1);
  console.log(`${ok ? 'OK  ' : 'CHYBA'} ${name} (${Date.now() - t0} ms)`);
  if (!ok) console.log((r.stdout || '') + (r.stderr || ''));
}
console.log(failed ? `${failed} z ${files.length} selhalo` : `všech ${files.length} prošlo`);
process.exit(failed ? 1 : 0);
