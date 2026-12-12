// t_sfx.mjs — zvukový dataset: ≥ 512 zvuků, každý soubor existuje a má povolenou licenci, autora a zdroj;
// banka pokrývá všechny zvukové události z kódu a dat, smyčky prostředí arén existují.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { check, done, readJSON, ROOT } from './lib.mjs';

const LIC = new Set(['CC0-1.0', 'CC-BY-3.0', 'CC-BY-4.0']);
const man = readJSON('assets/sfx/manifest.json');
const bank = readJSON('assets/sfx/bank.json');
check(man.sounds.length >= 512, `aspoň 512 zvuků (${man.sounds.length})`);
const files = new Set(man.sounds.map((s) => s.file));
check(files.size === man.sounds.length, 'jména souborů jsou jedinečná');
let bad = 0;
for (const s of man.sounds) {
  if (!existsSync(join(ROOT, 'assets/sfx', s.file)) || !LIC.has(s.license) || !s.author || !s.source) bad++;
}
check(bad === 0, `každý zvuk: soubor, licence CC0/CC-BY, autor, zdroj (${bad} vadných)`);
// žádný soubor na disku mimo manifest (repo je veřejné: všechno musí mít licenci)
const onDisk = [];
for (const d of readdirSync(join(ROOT, 'assets/sfx'))) {
  const p = join(ROOT, 'assets/sfx', d);
  if (statSync(p).isDirectory()) for (const f of readdirSync(p)) onDisk.push(`${d}/${f}`);
}
check(onDisk.every((f) => files.has(f)), `všechny soubory na disku jsou v manifestu (${onDisk.filter((f) => !files.has(f)).slice(0, 3)})`);
for (const [name, e] of Object.entries(bank.events)) {
  check(e.files.length > 0 && e.files.every((f) => files.has(f)), `banka ${name}: soubory v datasetu`);
}
// zvukové události použité v kódu a datech
const used = new Set();
const scan = (dir) => {
  for (const f of readdirSync(join(ROOT, dir))) {
    const p = join(dir, f);
    if (statSync(join(ROOT, p)).isDirectory()) { scan(p); continue; }
    if (!/\.(js|json)$/.test(f)) continue;
    const t = readFileSync(join(ROOT, p), 'utf8');
    for (const m of t.matchAll(/(?:app|g)\.sfx\(\s*'([a-z0-9_]+)'/g)) used.add(m[1]);
    for (const m of t.matchAll(/"sfx":\s*"([a-z0-9_]+)"/g)) used.add(m[1]);
    for (const m of t.matchAll(/\?\s*'([a-z0-9_]+)'\s*:\s*'([a-z0-9_]+)'/g)) if (/_(m|f)$|^swing|^die/.test(m[1])) { used.add(m[1]); used.add(m[2]); }
  }
};
scan('src');
scan('assets/fighters');
for (const n of ['hurt_m', 'hurt_f']) used.add(n);
for (const n of used) check(!!bank.events[n], `událost ${n} má zvuk v bance`);
for (const l of ['fight', 'round1', 'round2', 'round3', 'finish_him', 'finish_her', 'fatality', 'animality', 'flawless', 'wins', 'vs']) {
  check(!!bank.events[`ann_${l}`], `hlasatel: ${l}`);
}
for (const id of readJSON('assets/fighters/roster.json').fighters) check(!!bank.events[`ann_name_${id}`], `hlasatel zná jméno ${id}`);
for (const id of readJSON('assets/arenas/index.json').arenas) {
  const amb = readJSON(`assets/arenas/${id}/arena.json`).ambient || [];
  for (const n of amb) {
    const e = bank.events[n];
    check(e?.loop === true || (Array.isArray(e?.every) && e.every[0] >= 5 && e.every[1] > e.every[0]), `${id}: ${n} je smyčka nebo občasný zvuk`);
    // Ondřej 2026-12-10: prostředí hlučné a rušivé → podklad tichý a přes dolní propust (bez syčení)
    if (e?.loop) check(e.vol <= 0.25 && e.lowpass > 0 && e.lowpass <= 6000, `${id}: smyčka ${n} je tichý podklad (hlasitost ${e.vol}, propust ${e.lowpass} Hz)`);
  }
  check(amb.some((n) => bank.events[n]?.every), `${id}: aspoň jeden občasný vzdálený zvuk (není jen šum)`);
}
const size = (files) => [...new Set(files)].reduce((a, f) => a + statSync(join(ROOT, 'assets/sfx', f)).size, 0);
// při startu se načtou jen zvuky událostí; prostředí až s arénou (audio.js unlock/ambient)
const bytes = size(Object.values(bank.events).filter((e) => e.bus !== 'ambient').flatMap((e) => e.files));
check(bytes < 2.5e6, `banka se načítá rychle (${(bytes / 1e6).toFixed(2)} MB < 2,5 MB)`);
for (const id of readJSON('assets/arenas/index.json').arenas) {
  const amb = (readJSON(`assets/arenas/${id}/arena.json`).ambient || []).flatMap((n) => bank.events[n]?.files || []);
  const kb = size(amb) / 1e3;
  check(kb < 1200, `${id}: prostředí se načte rychle (${kb.toFixed(0)} kB < 1200 kB)`);
}
done('zvuky');
