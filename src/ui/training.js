// training.js — trénink: frame data posledního pohybu hráče (rozjezd, aktivní, zotavení, výhoda na zásah a blok)
// a záznam vstupů (posledních 12 změn). Parafráze tréninkových režimů SF a MK.

import { BTN, DIR } from '../config.js';

const ARROW = { 1: '↙', 2: '↓', 3: '↘', 4: '←', 5: '·', 6: '→', 7: '↖', 8: '↑', 9: '↗' };

/** Frame data pohybu (snímky simulace): rozjezd, aktivní, zotavení, výhoda na zásah / blok. */
export function frameData(m) {
  if (!m || !m.hits?.length) return null;
  const first = m.hits[0];
  const last = m.hits[m.hits.length - 1];
  const startup = first.t0 + 1;
  const active = last.t1 - first.t0;
  const recovery = Math.max(0, m.total - last.t1);
  const onHit = (first.hitstun ?? 16) - recovery;
  const onBlock = (first.blockstun ?? 12) - recovery;
  return { startup, active, recovery, onHit, onBlock };
}

export function createTraining() {
  const log = [];
  let last = 0;
  let move = null;
  return {
    record(bits, f) {
      if (bits !== last) {
        const x = (bits & DIR.LEFT ? -1 : 0) + (bits & DIR.RIGHT ? 1 : 0);
        const y = bits & DIR.DOWN ? -1 : bits & DIR.UP ? 1 : 0;
        const d = 5 + x * f.facing + y * 3;
        const btn = ['HP', 'LP', 'HK', 'LK', 'BL', 'RUN'].filter((b) => bits & BTN[b]).join('+');
        log.push(`${ARROW[d]}${btn ? ` ${btn}` : ''}`);
        if (log.length > 12) log.shift();
        last = bits;
      }
      if (f.move && (f.state === 'attack' || f.state === 'airAttack')) move = f.move;
    },
    draw(app) {
      app.renderer.rect(4, 150, 96, 12 * 14 + 8, [0, 0, 0], 0.45);
      log.forEach((t, i) => app.fonts.small.draw(t, 10, 154 + i * 14, { color: [0.85, 0.95, 0.85] }));
      const fd = frameData(move);
      if (fd) {
        const s = (v) => (v > 0 ? `+${v}` : String(v));
        const line = `${move.name}  startup ${fd.startup}  active ${fd.active}  recovery ${fd.recovery}  hit ${s(fd.onHit)}  block ${s(fd.onBlock)}`;
        app.renderer.rect(70, 318, 500, 16, [0, 0, 0], 0.55);
        app.fonts.small.draw(line, 320, 319, { align: 'center', color: [1, 0.92, 0.6] });
      }
    },
  };
}
