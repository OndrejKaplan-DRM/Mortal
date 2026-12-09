// ai.js — počítačový soupeř s 5 obtížnostmi. Výstup = virtuální vstup (bity) jako od hráče, takže platí stejná pravidla.
// Nízké úrovně: pomalá reakce, chyby, málo bloku. Úroveň 5 vidí rozjezd útoku hned (čte vstup) a trestá.

import { BTN, DIR } from '../config.js';
import { STATES } from './states.js';

export const LEVELS = [
  { name: 'Velmi lehká', react: 32, block: 0.08, antiAir: 0.05, aggr: 0.35, special: 0.04, punish: 0.05, mistakes: 0.35, read: false },
  { name: 'Lehká', react: 24, block: 0.25, antiAir: 0.15, aggr: 0.45, special: 0.08, punish: 0.2, mistakes: 0.2, read: false },
  { name: 'Střední', react: 17, block: 0.45, antiAir: 0.35, aggr: 0.55, special: 0.14, punish: 0.45, mistakes: 0.1, read: false },
  { name: 'Těžká', react: 11, block: 0.65, antiAir: 0.6, aggr: 0.65, special: 0.2, punish: 0.7, mistakes: 0.04, read: false },
  { name: 'Velmi těžká', react: 6, block: 0.82, antiAir: 0.85, aggr: 0.7, special: 0.26, punish: 0.9, mistakes: 0, read: true },
];

const F = 'F';
const B = 'B';

export function createAI(level = 2) {
  const L = LEVELS[Math.max(0, Math.min(4, level))];
  let queue = []; // [{ dir: 'F'|'B'|'D'|'DF'|'U'|'UF'|'UB'|'N', btn: bits, hold: snímky }]
  let cooldown = 0;
  let holdDir = 'N';
  let holdBlock = 0;
  let seenAttackAt = -1;

  function toBits(f, dir, btn) {
    let bits = btn || 0;
    const fwd = f.facing > 0 ? DIR.RIGHT : DIR.LEFT;
    const back = f.facing > 0 ? DIR.LEFT : DIR.RIGHT;
    if (dir.includes('F')) bits |= fwd;
    if (dir.includes('B')) bits |= back;
    if (dir.includes('D')) bits |= DIR.DOWN;
    if (dir.includes('U')) bits |= DIR.UP;
    return bits;
  }

  function push(...steps) { queue.push(...steps); }
  const press = (dir, btn, hold = 2) => push({ dir, btn, hold });
  const command = (input) => { // "B,F+HP" → kroky po 2 snímcích
    const [motion, button] = input.split('+');
    const dirs = motion.split(',');
    dirs.forEach((d, i) => push({ dir: d === 'N' ? 'N' : d, btn: 0, hold: 2 }, ...(i < dirs.length - 1 && dirs[i + 1] === d ? [{ dir: 'N', btn: 0, hold: 2 }] : [])));
    push({ dir: dirs[dirs.length - 1], btn: BTN[button], hold: 2 });
  };

  function decide(f, o, g) {
    const rng = g.rng;
    const dist = Math.abs(f.x - o.x);
    const os = STATES[o.state];
    const oAttacking = os.attack && o.move;
    const oAir = !!os.air;
    const mistake = rng.chance(L.mistakes);
    // obrana: útok soupeře v dosahu
    if (oAttacking && dist < 190 && rng.chance(L.block) && !mistake) {
      const low = o.move.hits.some((h) => h.height === 'low');
      holdBlock = 14 + rng.int(0, 10);
      holdDir = low ? 'D' : 'N';
      return;
    }
    // protivzdušná obrana: spodní hák na skákajícího
    if (oAir && dist < 120 && o.vy < 2 && rng.chance(L.antiAir)) { press('D', 0, 2); press('D', BTN.HP, 2); return; }
    // trest po minutí: soupeř v zotavení
    if (oAttacking && o.moveT > o.move.startup + 4 && !o.connected && dist < 110 && rng.chance(L.punish)) {
      press(rng.chance(0.5) ? 'D' : 'N', 0, 1);
      press(rng.chance(0.5) ? 'D' : 'N', rng.chance(0.5) ? BTN.HP : BTN.HK, 2);
      return;
    }
    // speciály
    if (rng.chance(L.special)) {
      const specials = f.data.commands.filter((c) => !c.finish && f.data.moves[c.move] && !f.data.moves[c.move].air);
      if (specials.length) { command(rng.pick(specials).input); return; }
    }
    if (dist > 240) {
      if (rng.chance(L.aggr)) { holdDir = rng.chance(0.25) ? 'UF' : F; holdBlock = 0; cooldown = 18; } else { holdDir = 'N'; cooldown = 10; }
      return;
    }
    if (dist > 110) {
      const r = rng.next();
      if (r < 0.35 * L.aggr) { holdDir = F; cooldown = 12; } else if (r < 0.5) { press('UF', 0, 3); push({ dir: 'N', btn: 0, hold: 18 }, { dir: 'N', btn: BTN.HK, hold: 2 }); } else if (r < 0.62) { press(B, BTN.LK, 2); } else if (r < 0.72) { holdDir = B; cooldown = 10; } else { holdDir = 'N'; cooldown = 8; }
      return;
    }
    // blízko: útoky
    const r = rng.next();
    if (r < 0.18) press('N', BTN.LP, 2), press('N', 0, 4), press('N', BTN.LP, 2);
    else if (r < 0.32) press('N', BTN.HP, 2);
    else if (r < 0.44) press('N', BTN.HK, 2);
    else if (r < 0.54) press('N', BTN.LK, 2);
    else if (r < 0.62) press(B, BTN.LK, 2);
    else if (r < 0.7) press(B, BTN.HK, 2);
    else if (r < 0.78) press('D', 0, 2), press('D', BTN.HP, 2);
    else if (r < 0.84 && dist < 64) press('N', BTN.LP, 2);
    else if (r < 0.9) { holdDir = B; cooldown = 10; } else { holdBlock = 12; holdDir = 'N'; }
  }

  return {
    level: L,
    /** Vrátí bity vstupu pro tento snímek. */
    think(f, g) {
      const o = g.other(f);
      if (!g.canAct) { queue = []; holdBlock = 0; return 0; }
      if (L.read && STATES[o.state].attack && o.moveT === 0) seenAttackAt = g.tick;
      if (queue.length) {
        const s = queue[0];
        const bits = toBits(f, s.dir, s.btn);
        if (--s.hold <= 0) queue.shift();
        return bits;
      }
      if (holdBlock > 0) {
        holdBlock--;
        return toBits(f, holdDir === 'D' ? 'D' : 'N', BTN.BL);
      }
      if (cooldown > 0) { cooldown--; return toBits(f, holdDir, 0); }
      // reakční doba: rozhoduje jen každých L.react snímků, čtení vstupu reaguje hned
      const urgent = L.read && seenAttackAt === g.tick;
      if (!urgent && g.tick % L.react !== 0) return toBits(f, holdDir, 0);
      holdDir = 'N';
      decide(f, o, g);
      return 0;
    },
    reset() { queue = []; cooldown = 0; holdBlock = 0; holdDir = 'N'; },
  };
}
