// t_arenas.mjs — arény: 10 vrstev, šířka vrstvy = 640 + 960·factor (paralaxa pokryje celé pole 2,5 obrazovky),
// zdroje pohyblivých částí uvnitř obrázku, podlaha s far/near podle kamery, pohyblivé prvky přítomné.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { STAGE_W, VIEW_H, VIEW_W } from '../../src/config.js';
import { check, done, readJSON, ROOT } from './lib.mjs';

function pngSize(path) {
  const b = readFileSync(path);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
const ids = readJSON('assets/arenas/index.json').arenas;
check(ids.length >= 2, 'aspoň 2 arény');
for (const id of ids) {
  const a = readJSON(`assets/arenas/${id}/arena.json`);
  check(a.layers.length >= 3 && a.layers.length <= 12, `${id}: 3–12 vrstev (${a.layers.length}); volání kreslení hlídá test/browser/arenas.mjs`);
  check(typeof a.name === 'string' && a.name.length > 0, `${id}: jméno`);
  let moving = 0;
  for (const L of a.layers) {
    const [w, h] = pngSize(join(ROOT, 'assets/arenas', id, L.img));
    const sh = L.srcH || h;
    if (L.type === 'floor') {
      check(L.y + sh === VIEW_H, `${id}/${L.img}: podlaha sahá ke spodnímu okraji`);
      check(w >= VIEW_W + (STAGE_W - VIEW_W) * L.near - 1, `${id}/${L.img}: podlaha dost široká pro near ${L.near}`);
      check(L.far > 0 && L.far < L.near, `${id}/${L.img}: far < near`);
      continue;
    }
    if (!L.repeat) check(w >= Math.round(VIEW_W + (STAGE_W - VIEW_W) * L.factor) - 1, `${id}/${L.img}: šířka ${w} pro factor ${L.factor}`);
    for (const p of [...(L.flow || []), ...(L.glow || [])]) {
      const [, , rw, rh] = p.rect;
      check(p.src[0] + rw <= w && p.src[1] + rh <= h && p.src[1] >= sh, `${id}/${L.img}: zdroj ${p.src} ${rw}x${rh} v obrázku pod hlavní částí`);
    }
    for (const an of L.anim || []) for (const s of an.src) check(s[0] + an.rect[2] <= w && s[1] + an.rect[3] <= h, `${id}/${L.img}: snímek animace v obrázku`);
    if (L.flow || L.glow || L.anim || L.pulse || L.sway || L.scroll) moving++;
  }
  check(moving >= 3, `${id}: aspoň 3 pohyblivé vrstvy (${moving})`);
  check((a.particles || []).length > 0, `${id}: počasí (částice)`);
  check(Array.isArray(a.fighterTint) && a.fighterTint.length === 3, `${id}: nasvícení bojovníků`);
}
done('arény');
