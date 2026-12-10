// moves.mjs — pohyby ve hře snímek po snímku (kontrola zrakem): hák, otočka s kopem, podmet, salto, chůze,
// pád a vstávání. Simulace se krokuje ručně, vstup se vkládá přímo. Výstup: <out>/<bojovník>_<pohyb>_<k>.png
// Spuštění z kořene repa po buildu: node tools/qa/moves.mjs /tmp/mortal-moves [attila]
import { mkdirSync } from 'node:fs';
import { launch } from '../../test/browser/harness.mjs';

const out = process.argv[2] || '/tmp/mortal-moves';
const who = process.argv[3] || 'attila';
mkdirSync(out, { recursive: true });
const h = await launch({ hash: '#nofs' });
const { page, errors } = h;
const D = { UP: 64, DOWN: 128, LEFT: 256, RIGHT: 512 };
const B = { HP: 1, LP: 2, HK: 4, LK: 8 };

async function steps(n) {
  await page.evaluate(async (k) => {
    const M = window.__mortal;
    M.pause(true);
    M.loop.step(k);
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  }, n);
}

/** Pohyb: posloupnost vstupů po tikách (P1 hledí doprava), pak snímky v daných odstupech. */
async function move(name, seq, gaps, dist = 70) {
  await page.evaluate(([p1, d]) => {
    const app = window.__mortal.app;
    app.matchSeed = 3;
    app.go('fight', { p1, p2: 'dzich', mode: 'versus', arena: 'frost-citadel' });
  }, [who, dist]);
  await steps(110);
  await page.evaluate(([s, d]) => {
    const M = window.__mortal;
    const g = M.game;
    g.fighters[0].x = g.fighters[1].x - d;
    let t = 0;
    M.app.input.sample = () => { const b = s[t] ?? 0; t++; return [b, 0]; };
  }, [seq, dist]);
  for (const [k, n] of gaps.entries()) {
    await steps(n);
    await page.screenshot({ path: `${out}/${who}_${name}_${k}.png`, clip: { x: 240, y: 260, width: 800, height: 460 } });
  }
}

const hold = (bits, n) => Array(n).fill(bits);
await page.waitForTimeout(800);
await move('uppercut', [...hold(D.DOWN, 4), ...hold(D.DOWN | B.HP, 3), ...hold(D.DOWN, 40)], [6, 4, 3, 3, 4, 8, 12], 44);
await move('roundhouse', [...hold(D.LEFT | B.HK, 3)], [3, 4, 4, 4, 4, 5, 6, 10], 80);
await move('sweep', [...hold(D.LEFT | B.LK, 3)], [3, 3, 3, 3, 3, 4, 5, 10], 80);
await move('flipF', [...hold(D.UP | D.RIGHT, 4)], [4, 8, 8, 8, 8, 8, 8, 10], 260);
await move('walkF', hold(D.RIGHT, 200), [6, 6, 6, 6, 6, 6, 6, 6], 300);
await move('getup', [...hold(D.LEFT | B.LK, 3)], [30, 12, 8, 8, 8, 8, 8, 8], 80); // podmet: soupeř padá a vstává
console.log('chyby:', errors.length ? errors : 'žádné');
await h.close();
