// tour.mjs — prohlídka hry pro kontrolu zrakem: titul, menu, volby, výběr, VS, boj s krví, Fatality, Animality,
// výsledky. Simulace se krokuje ručně (deterministicky), snímky jdou do zadané složky.
// Spuštění z kořene repa po buildu: node tools/qa/tour.mjs /tmp/mortal-tour
import { mkdirSync } from 'node:fs';
import { launch } from '../../test/browser/harness.mjs';

const out = process.argv[2] || '/tmp/mortal-tour';
mkdirSync(out, { recursive: true });
const h = await launch({ hash: '#nofs' });
const { page, errors } = h;
const shot = (name) => page.screenshot({ path: `${out}/${name}.png` });
const go = (name, arg) => page.evaluate(([n, a]) => { const app = window.__mortal.app; app.matchSeed = 7; app.go(n, a); }, [name, arg]);

/** n kroků simulace při zastavené smyčce, pak počkat na vykreslení. */
async function steps(n) {
  await page.evaluate(async (k) => {
    const M = window.__mortal;
    M.pause(true);
    M.loop.step(k);
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  }, n);
}

await page.waitForTimeout(800);
await steps(1);
await shot('01_title');
await go('main');
await steps(2);
await shot('02_menu');
await go('options');
await steps(2);
await shot('03_options');
await go('select', { mode: 'versus' });
await steps(2);
await shot('04_select');
await go('vs', { p1: 'attila', p2: 'dzich' });
await steps(30);
await shot('05_vs');

// boj: AI proti AI, krev a kaňky po několika výměnách
await go('fight', { p1: 'attila', p2: 'dzich', mode: 'demo', arena: 'weeping-falls' });
let best = { count: 0 };
for (let i = 0; i < 450; i++) {
  await steps(4);
  const c = await page.evaluate(() => window.__mortal.app.fx.count);
  if (c > 20) { best = { count: c, frame: i * 4 }; break; }
}
await shot('06_fight_blood');
console.log('boj: částic', JSON.stringify(best));

// hák zblízka (D+HP): největší výstřik krve v běžném boji
await go('fight', { p1: 'attila', p2: 'dzich', mode: 'versus', arena: 'weeping-falls' });
await steps(100);
await page.evaluate(() => {
  const M = window.__mortal;
  const g = M.game;
  g.fighters[0].x = g.fighters[1].x - 42; // hák zasáhne do ~45 px (měřeno 2026-12-10)
  M.app.input.origSample = M.app.input.sample;
  let t = 0;
  M.app.input.sample = () => { t++; return [t < 4 ? M.DIR.DOWN : t < 7 ? M.DIR.DOWN | M.BTN.HP : 0, 0]; };
});
for (const [k, n] of [16, 6, 12].entries()) {
  await steps(n);
  await shot(`06_uppercut_${k}`);
}
await page.evaluate(() => { const i = window.__mortal.app.input; i.sample = i.origSample; });

// Fatality a Animality: zápas rovnou do fáze dokončení, pak skript přímo
async function finisher(p1, p2, move, arena, frames, tag) {
  await go('fight', { p1, p2, mode: 'versus', arena });
  await steps(100);
  await page.evaluate((mv) => {
    const g = window.__mortal.game;
    const [att, def] = g.fighters;
    def.hp = 0;
    g.wins[0] = 2;
    g.finish = { winner: 0, loser: 1 };
    att.x = def.x - 60;
    g.startFinisher(att, att.data.moves[mv]);
  }, move);
  let prev = 0;
  for (const [k, f] of frames.entries()) {
    await steps(f - prev);
    prev = f;
    await shot(`${tag}_${k}`);
  }
}
await finisher('attila', 'sarka', 'fatality1', 'weeping-falls', [70, 160, 260], '07_fatality_attila');
await finisher('sarka', 'attila', 'fatality1', 'frost-citadel', [60, 130, 230], '08_fatality_vesna');
await finisher('dzich', 'sarka', 'fatality1', 'weeping-falls', [60, 140, 230], '08b_fatality_dzich');
await finisher('dzich', 'attila', 'animality', 'frost-citadel', [60, 120, 170], '09_animality');
await finisher('attila', 'dzich', 'animality', 'behemoths-lair', [60, 84, 110], '09e_animality_boar');
await finisher('sarka', 'dzich', 'animality', 'weeping-falls', [60, 84, 110], '09f_animality_wolf');

// turnaj: žebříček s bossem a souboj s Behemothem v jeho doupěti
await page.evaluate(() => { const app = window.__mortal.app; app.go('ladder', { p1: 'dzich', ladder: app.makeLadder('dzich'), step: 5 }); });
await steps(2);
await shot('09b_ladder');
await go('vs', { p1: 'dzich', p2: 'behemoth' });
await steps(60);
await shot('09c_vs_boss');
await page.evaluate(() => {
  const app = window.__mortal.app;
  const lad = app.makeLadder('dzich');
  const op = lad[lad.length - 1];
  app.matchSeed = 7;
  app.go('fight', { p1: 'dzich', p2: op.id, mode: 'demo', arena: op.arena, level: 3 });
});
await steps(400);
await shot('09d_boss');

// nápis vítěze s nejdelším jménem a výsledková obrazovka
await go('fight', { p1: 'attila', p2: 'dzich', mode: 'versus', arena: 'frost-citadel' });
await steps(100);
await page.evaluate(() => {
  const M = window.__mortal;
  M.app.hud.banner(`${M.game.fighters[0].def.name} WINS`, { t: 120 });
});
await steps(30);
await shot('10_win_banner');
await go('results', { mode: 'versus', won: true, winnerName: 'BIGOT ATTILA DEVAST' });
await steps(45);
await shot('11_results');

console.log('chyby', errors.length ? errors.join('\n') : 'žádné');
await h.close();
process.exit(errors.length ? 1 : 0);
