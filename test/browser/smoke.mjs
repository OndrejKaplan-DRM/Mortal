// smoke.mjs — hra naběhne bez chyb, projde titul → menu → boj, AI zápas běží, snímek obrazovky.
import { launch } from './harness.mjs';

const out = process.argv[2] || '/tmp/mortal-smoke';
const h = await launch();
const { page, errors } = h;
const shot = async (name) => page.screenshot({ path: `${out}-${name}.png` });
await page.waitForTimeout(800);
await shot('title');
const info = await page.evaluate(() => {
  const a = window.__mortal.app;
  a.go('fight', { p1: 'bivoj', p2: 'sarka', mode: 'demo', arena: a.arenaIds[0] });
  return { screen: a.screenName, roster: a.roster, arenas: a.arenaIds };
});
console.log('start', JSON.stringify(info));
await page.waitForTimeout(6000);
await shot('fight');
const st = await page.evaluate(() => {
  const g = window.__mortal.game;
  return { tick: g.tick, phase: g.phase, hp: g.fighters.map((f) => f.hp), states: g.fighters.map((f) => f.state), draws: window.__mortal.app.renderer.drawCalls };
});
console.log('stav', JSON.stringify(st));
console.log('chyby', errors.length ? errors.join('\n') : 'žádné');
await h.close();
process.exit(errors.length ? 1 : 0);
