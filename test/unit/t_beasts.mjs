// t_beasts.mjs — šelmy Animality: každý hratelný bojovník má Animality a jeho šelma má v assets/beasts atlas
// se všemi snímky (řev, skok, trhání); rozměry atlasu sedí na počet snímků.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { check, done, readJSON, ROOT } from './lib.mjs';

const doc = readJSON('assets/beasts/beasts.json');
const NEED = ['stand', 'roar0', 'roar1', 'run0', 'run1', 'run2', 'run3', 'bite0', 'bite1'];

function pngSize(rel) {
  const b = readFileSync(join(ROOT, rel));
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}

for (const [kind, B] of Object.entries(doc.beasts)) {
  check(NEED.every((f) => B.frames.includes(f)), `${kind}: snímky ${NEED.join(', ')}`);
  const [w, h] = pngSize(`assets/beasts/${B.img}`);
  check(w === B.w * B.frames.length && h === B.h, `${kind}: atlas ${w}×${h} = ${B.frames.length} snímků ${B.w}×${B.h}`);
  check(B.anchor[0] > 0 && B.anchor[0] < B.w && B.anchor[1] > B.h * 0.8, `${kind}: kotva na zemi uvnitř snímku`);
  check(Array.isArray(B.clipped) && B.clipped.length === 0, `${kind}: žádný snímek nepřesahuje plátno (${B.clipped})`);
}
for (const id of readJSON('assets/fighters/roster.json').fighters) {
  const f = readJSON(`assets/fighters/${id}/fighter.json`);
  const script = f.moves.animality?.script ?? '';
  const kind = script.replace(/^animality/, '').toLowerCase();
  check(!!doc.beasts[kind], `${id}: Animality (${script}) má šelmu ${kind}`);
}
// strážce chyby z 2026-12-10: náhodný směr a drsnost srsti musí být úměrné délce vlasu (jinak metrové chlupy)
const src = readFileSync(join(ROOT, 'tools/beasts/build.py'), 'utf8');
check(/factor_random = .*\* st\.normal_factor/.test(src), 'srst: factor_random × normal_factor (ne absolutně)');
check(/roughness_1 = .*\* fur\["len"\]/.test(src), 'srst: drsnost úměrná délce');
done('šelmy');
