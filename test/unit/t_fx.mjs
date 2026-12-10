// t_fx.mjs — efekty bez prohlížeče: textury se nakreslí (Canvas 2D nahrazený záznamníkem), krev je deterministická,
// úrovně full / mild / off, kaňky mají strop a slévají se, kusy těla po Fatality zůstanou ležet na zemi.
import { check, done } from './lib.mjs';

// náhradní OffscreenCanvas: každé volání kontextu projde, přechody vrací objekt s addColorStop
const ctx = new Proxy({}, {
  get: (t, k) => (k in t ? t[k] : (...a) => (/^create.*Gradient$/.test(k) ? { addColorStop() {} } : undefined)),
  set: (t, k, v) => { t[k] = v; return true; },
});
globalThis.OffscreenCanvas = class { constructor(w, h) { this.width = w; this.height = h; } getContext() { return ctx; } };

const { NAMES, drawFxTextures } = await import('../../src/fight/fxtex.js');
const { createFx } = await import('../../src/fight/fx.js');

const { at } = drawFxTextures();
check(NAMES.every((n) => at[n] && at[n].sw === 64), `všech ${NAMES.length} textur má výřez`);

const draws = [];
const renderer = { rgbaTexture: () => () => 'tex', draw: (t, o) => draws.push(o) };
const cam = { x: 0 };
function run(level, seed = 3) {
  const fx = createFx(renderer);
  fx.reset(seed);
  fx.setLevel(level);
  let peak = 0;
  for (let i = 0; i < 12; i++) fx.blood(300 + i * 7, 120, 1, 16);
  for (let t = 0; t < 200; t++) { fx.update(); peak = Math.max(peak, fx.count); }
  draws.length = 0;
  fx.drawDecals(cam);
  return { peak, decals: draws.length, sig: draws.map((d) => `${d.x.toFixed(2)},${d.w.toFixed(3)}`).join(';') };
}
const a = run('full');
const b = run('full');
check(a.sig === b.sig && a.decals > 0, `stejné semínko = stejné kaňky (${a.decals})`);
check(run('full', 4).sig !== a.sig, 'jiné semínko = jiné kaňky');
const mild = run('mild');
check(mild.peak > 0 && mild.peak < a.peak * 0.35, `mild má zhruba pětinu kapek (${mild.peak} z ${a.peak})`);
check(run('off').peak === 0 && run('off').decals === 0, 'off: žádná krev ani kaňky');
check(run('comic').sig === a.sig, 'stará hodnota comic = full');

// silný zásah: korunka výstřiku a proudy; krvácení z rány po těžkém zásahu
{
  const fx = createFx(renderer);
  fx.reset(9);
  fx.blood(320, 120, 1, 26);
  fx.update();
  draws.length = 0;
  fx.draw(cam);
  const kinds = (pre) => draws.filter((d) => NAMES.some((n) => n.startsWith(pre) && at[n].sx === d.sx)).length;
  check(kinds('burst') === 1 && kinds('stream') >= 2, `silný zásah: korunka výstřiku a proudy (${kinds('burst')}, ${kinds('stream')})`);
  fx.reset(9);
  fx.bleed(() => [320, 150], 1, 30);
  let n = 0;
  for (let t = 0; t < 30; t++) { fx.update(); n = Math.max(n, fx.count); }
  check(n >= 8, `rána krvácí ještě po zásahu (${n} kapek)`);
  fx.reset(9);
  fx.setLevel('off');
  fx.bleed(() => [320, 150], 1, 30);
  for (let t = 0; t < 30; t++) fx.update();
  check(fx.count === 0, 'off: rána nekrvácí');
}

// strop kaněk a slévání do kaluží
const fx = createFx(renderer);
fx.reset(1);
for (let k = 0; k < 60; k++) { fx.blood(100 + (k % 30) * 25, 100, k % 2 ? 1 : -1, 20); for (let t = 0; t < 40; t++) fx.update(); }
draws.length = 0;
fx.drawDecals(cam);
check(draws.length <= 120, `kaněk nejvýš 120 (${draws.length})`);
check(draws.some((d) => d.tint), 'starší kaňky tmavnou');
fx.reset(5);
for (let k = 0; k < 10; k++) { fx.blood(300, 100, 1, 16); for (let t = 0; t < 40; t++) fx.update(); }
draws.length = 0;
fx.drawDecals(cam);
const big = Math.max(...draws.map((d) => d.w / 64));
check(big > 0.8, `deset zásahů na jednom místě udělá kaluž (největší kaňka ${big.toFixed(2)} proti 0,15–0,5 z jedné kapky)`);

// Fatality: kosti, žebra a kusy masa dopadnou a zůstanou ležet
fx.reset(2);
fx.gibs(320, 0, 1, 16);
for (let t = 0; t < 400; t++) fx.update();
draws.length = 0;
fx.draw(cam);
const rest = draws.filter((d) => d.w < 64 * 0.7);
check(rest.length >= 10, `po 400 krocích leží aspoň 10 kusů (${rest.length})`);
check(rest.every((d) => Math.abs(d.y + d.w / 2 - 336) < 0.01), 'kusy leží na zemi (y = 0)');
done('t_fx');
