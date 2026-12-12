// forge.mjs — Forge v prohlížeči (dev režim, F1): Moves změří tabulku a úprava zásahu změní poškození v simulaci,
// Arena nakreslí scénu přes kód hry, Mechanics vypíše konstanty, Factory bez serveru ukáže návod; žádné chyby v konzoli.
import { launch } from './harness.mjs';

const h = await launch();
const { page, errors } = h;
let bad = 0;
const ok = (c, m) => { console.log(`${c ? '✓' : '✗'} ${m}`); if (!c) bad++; };
await page.waitForTimeout(500);
await page.keyboard.press('F1');
await page.waitForSelector('.mforge table tr:nth-child(5)', { timeout: 20000 });
const rows = await page.$$eval('.mforge table tr', (r) => r.length - 1);
ok(rows >= 12, `Moves: ${rows} pohybů změřeno`);
const whiffs = await page.$$eval('.mforge table tr', (r) => r.filter((x) => x.textContent.includes('whiff')).map((x) => x.firstChild.textContent));
ok(whiffs.length === 0, `Moves: žádný pohyb nemine stojícího soupeře (${whiffs.join(', ') || 'ok'})`);
// úprava: LP poškození ×3 → změřené poškození v tabulce vzroste
const dmg0 = await page.$eval('.mforge table tr:nth-child(2) td:nth-child(6)', (td) => Number(td.textContent));
await page.click('.mforge table tr:nth-child(2)');
await page.fill('.mforge .fedit input[type=number] >> nth=1', String(150));
await page.press('.mforge .fedit input[type=number] >> nth=1', 'Enter');
await page.dispatchEvent('.mforge .fedit input[type=number] >> nth=1', 'change');
await page.waitForTimeout(300);
const dmg1 = await page.$eval('.mforge table tr:nth-child(2) td:nth-child(6)', (td) => Number(td.textContent));
ok(dmg1 > dmg0 * 2, `Moves: úprava dmg se projeví v simulaci (${dmg0} → ${dmg1})`);
const shared = await page.evaluate(() => { const a = window.__mortal.app; return [a.fighters.attila.def.moves.LP.hits[0].dmg, a.fighters.dzich.def.moves.LP.hits[0].dmg]; });
ok(shared[0] === 150 && shared[1] !== 150, `Moves: úprava jen u jednoho bojovníka (${shared})`);

await page.click('.mforge header button:has-text("Arena")');
await page.waitForTimeout(2500);
const lit = await page.$eval('.mforge canvas', (cv) => {
  const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
  let n = 0;
  for (let i = 0; i < d.length; i += 4 * 97) if (d[i] + d[i + 1] + d[i + 2] > 30) n++;
  return n / (d.length / (4 * 97));
});
ok(lit > 0.5, `Arena: scéna nakreslena (${(lit * 100).toFixed(0)} % vzorků není černých)`);
const layers = await page.$$eval('.mforge .list label.item', (l) => l.length);
ok(layers >= 5, `Arena: ${layers} vrstev v seznamu`);
await page.screenshot({ path: '/tmp/mortal-forge-arena.png' });

await page.click('.mforge header button:has-text("Mechanics")');
const mech = await page.$$eval('.mforge input[type=number]', (l) => l.length);
ok(mech >= 40, `Mechanics: ${mech} konstant`);
await page.click('.mforge header button:has-text("Factory")');
await page.waitForTimeout(500);
const fac = await page.$eval('.mforge .fbody', (b) => b.textContent);
ok(/npm run forge/.test(fac), 'Factory: bez serveru návod, jak ho spustit');
await page.keyboard.press('Escape');
const gone = await page.$('.mforge');
ok(!gone, 'Esc zavře Forge');
console.log('chyby', errors.length ? errors.join('\n') : 'žádné');
await h.close();
process.exit(errors.length || bad ? 1 : 0);
