// t_hud.mjs — HUD bez WebGL: nápisy a dozvuk zdraví běží na krocích simulace (ne na vykreslených snímcích),
// nový nápis nahradí starý, dlouhé jméno vítěze se vejde na 640 px. Uživatelské texty jsou anglicky.
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { ALL_CHARS, CHARS } from '../../src/render/font.js';
import { createHud } from '../../src/ui/hud.js';
import { check, done, readJSON, ROOT } from './lib.mjs';

const drawn = [];
const font = (adv) => ({
  lineHeight: 40,
  measure: (t) => [...t].length * adv,
  draw: (text, x, y, o = {}) => drawn.push({ text, x, y, scale: o.scale ?? 1, w: [...text].length * adv * (o.scale ?? 1) }),
});
const fonts = { banner: font(28), hud: font(9), timer: font(20) };
const rects = [];
const renderer = { rect: (x, y, w, h, color) => rects.push({ x, w, color }) };
const hud = createHud(renderer, fonts);
const fighter = (name) => ({ hp: 1000, hitstop: 0, def: { name } });
const g = { fighters: [fighter('BIGOT ATTILA DEVAST'), fighter('DZICH')], wins: [0, 0], timerOn: false, timer: 0 };

const banners = () => { drawn.length = 0; hud.draw(g); return drawn.filter((d) => d.text.endsWith('!') || d.text.endsWith('WINS')); };
hud.banner('FIGHT!', { t: 90 });
for (let i = 0; i < 300; i++) hud.draw(g); // 300 vykreslení bez kroku simulace (rychlý monitor, pauza)
check(banners().length === 1, 'nápis nezmizí jen vykreslováním (časovač běží na krocích simulace)');
for (let i = 0; i < 89; i++) hud.tick(g);
check(banners().length === 1, 'nápis trvá 90 kroků');
hud.tick(g);
check(banners().length === 0, 'po 90 krocích nápis zmizí');

hud.banner('FIGHT!', { t: 90 });
hud.banner('BIGOT ATTILA DEVAST WINS', { t: 90 });
for (let i = 0; i < 20; i++) hud.tick(g);
const b = banners();
check(b.length === 1 && b[0].text === 'BIGOT ATTILA DEVAST WINS', 'nový nápis nahradí předchozí (žádné překrývání)');
check(b[0] && b[0].w <= 600.5 && b[0].x - b[0].w / 2 >= 19, `dlouhé jméno se vejde na obrazovku (šířka ${b[0]?.w.toFixed(0)} px)`);

// dozvuk zdraví (červený pruh) klesá po krocích, ne po vykresleních
const trailW = () => { rects.length = 0; hud.draw(g); return rects.filter((r) => r.x > 320 && r.color[0] === 0.85 && r.color[1] === 0.12).pop()?.w; };
g.fighters[1].hp = 600;
for (let i = 0; i < 50; i++) hud.draw(g);
check(trailW() === 236, 'dozvuk se vykreslováním nezkracuje');
for (let i = 0; i < 25; i++) hud.tick(g);
check(trailW() === Math.round(0.9 * 236), `dozvuk ubývá 4 body za krok (${trailW()})`);
// jména a popisy bojovníků bez češtiny
for (const id of readJSON('assets/fighters/roster.json').fighters) {
  const f = readFileSync(join(ROOT, `assets/fighters/${id}/fighter.json`), 'utf8');
  check(!/[áčďéěíňóřšťúůýž]/i.test(f), `${id}: jméno, popis a pohyby anglicky`);
}
const CZ = /(['`"])[^'`"\n]*[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^'`"\n]*\1/;
const ALLOW = ['src/render/font.js', 'src/main.js']; // znaková sada písma, jméno autora
const bad = [];
const walk = (dir) => {
  for (const f of readdirSync(join(ROOT, dir))) {
    const rel = `${dir}/${f}`;
    if (statSync(join(ROOT, rel)).isDirectory()) walk(rel);
    else if (f.endsWith('.js') && !ALLOW.includes(rel)) {
      readFileSync(join(ROOT, rel), 'utf8').split('\n').forEach((line, i) => {
        const code = line.replace(/\/\/.*$/, '');
        if (!/^\s*(\*|\/\*)/.test(line) && CZ.test(code)) bad.push(`${rel}:${i + 1}`);
      });
    }
  }
};
walk('src');
check(bad.length === 0, `uživatelské texty v src/ jsou anglicky (${bad.slice(0, 4).join(', ')})`);
// každý znak z textů kreslených bitmapovým písmem je v jeho atlasu (jinak se ukáže „?“)
const set = new Set(ALL_CHARS);
const missing = new Set();
for (const rel of ['src/ui/menu.js', 'src/ui/screens.js', 'src/ui/hud.js', 'src/ui/fightscreen.js', 'src/dev/dev.js']) {
  const code = readFileSync(join(ROOT, rel), 'utf8').split('\n').map((l) => l.replace(/\/\/.*$/, '')).join('\n');
  for (const m of code.matchAll(/(['`])((?:(?!\1).)*)\1/g)) for (const ch of m[2]) if (!set.has(ch) && ch !== '\\') missing.add(ch);
}
const roster = readJSON('assets/fighters/roster.json');
for (const id of [...roster.fighters, ...(roster.bosses || [])]) {
  const f = readJSON(`assets/fighters/${id}/fighter.json`);
  for (const ch of [f.name, ...(f.commands || []).map((c) => c.name || '')].join('')) if (!set.has(ch)) missing.add(ch);
}
// názvy pohybů ze společných dat (seznam pohybů v pauze): dřív „≤“ v Death Blow kreslilo „?“
for (const ch of (readJSON('assets/fighters/common.json').commands || []).map((c) => c.name || '').join('')) if (!set.has(ch)) missing.add(ch);
for (const rel of ['src/ui/screens2.js', 'src/ui/mechfx.js', 'src/ui/training.js']) {
  const code = readFileSync(join(ROOT, rel), 'utf8').split('\n').map((l) => l.replace(/\/\/.*$/, '')).join('\n');
  for (const m of code.matchAll(/(['`])((?:(?!\1).)*)\1/g)) for (const ch of m[2]) if (!set.has(ch) && ch !== '\\') missing.add(ch);
}
check(missing.size === 0, `znaky z textů jsou v atlasu písma (${[...missing].join(' ')})`);
done('t_hud');
