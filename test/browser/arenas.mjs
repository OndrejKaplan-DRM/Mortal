// arenas.mjs — každá aréna z assets/arenas/index.json: demo zápas, snímek, počet volání kreslení, žádné chyby.
import { launch } from './harness.mjs';

const out = process.argv[2] || '/tmp/mortal-arena';
const h = await launch();
const { page, errors } = h;
await page.waitForTimeout(600);
const ids = await page.evaluate(() => window.__mortal.app.arenaIds);
let bad = 0;
for (const id of ids) {
  await page.evaluate((arena) => window.__mortal.app.go('fight', { p1: 'attila', p2: 'sarka', mode: 'demo', arena }), id);
  await page.waitForTimeout(4500);
  await page.screenshot({ path: `${out}-${id}.png` });
  const st = await page.evaluate(() => {
    const a = window.__mortal.app;
    return { layers: a.stage.layers.length, draws: a.renderer.drawCalls, phase: window.__mortal.game.phase };
  });
  console.log(id, JSON.stringify(st));
  if (st.layers !== 10 || st.draws > 40) bad++;
}
console.log('chyby', errors.length ? errors.join('\n') : 'žádné');
await h.close();
process.exit(errors.length || bad ? 1 : 0);
