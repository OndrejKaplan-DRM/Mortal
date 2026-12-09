// commands.js — historie vstupů hráče a rozpoznávání příkazů (B,F+HP; D,B+LP; F,F,F+HP …) se shovívavostí.
// Směry jsou relativní k natočení bojovníka (F = k soupeři). Zápis numerickou klávesnicí: 6 = F, 4 = B, 2 = D, 8 = U.

import { BTN, DIR } from '../config.js';

const HIST = 64;
const STEP_WINDOW = 12; // max snímků mezi kroky směru
const PRESS_WINDOW = 4; // tlačítko smí přijít nejvýš 3 snímky po posledním směru (a zůstane platné 3 snímky)
const TOKENS = {
  F: [3, 6, 9], B: [1, 4, 7], D: [1, 2, 3], U: [7, 8, 9], N: [5],
  DF: [3], DB: [1], UF: [9], UB: [7],
};

export function dirNumber(bits, facing) {
  let x = 0;
  if (bits & DIR.LEFT) x -= 1;
  if (bits & DIR.RIGHT) x += 1;
  x *= facing; // relativně k natočení
  const y = bits & DIR.DOWN ? -1 : bits & DIR.UP ? 1 : 0;
  return 5 + x + y * 3;
}

export function createHistory() {
  const dirs = new Int8Array(HIST);
  const down = new Int32Array(HIST);
  const pressed = new Int32Array(HIST);
  let head = 0;
  let count = 0;
  return {
    push(bits, facing) {
      const prevDown = count ? down[(head - 1 + HIST) % HIST] : 0;
      dirs[head] = dirNumber(bits, facing);
      down[head] = bits;
      pressed[head] = bits & ~prevDown;
      head = (head + 1) % HIST;
      count = Math.min(HIST, count + 1);
    },
    /** i = 0 je poslední snímek */
    dir: (i) => dirs[(head - 1 - i + HIST * 2) % HIST],
    down: (i) => down[(head - 1 - i + HIST * 2) % HIST],
    pressed: (i) => pressed[(head - 1 - i + HIST * 2) % HIST],
    get count() { return count; },
    clear() { count = 0; head = 0; },
  };
}

/** "B,F+HP" → { steps: ['B','F'], button: 'HP' } ; "D+HP" → { steps: ['D'], button: 'HP', hold: true } */
export function parseCommand(text) {
  const [motion, button] = text.split('+').map((s) => s.trim());
  const steps = motion ? motion.split(',').map((s) => s.trim()).filter(Boolean) : [];
  return { text, steps, button: button || null, hold: steps.length === 1 };
}

/** Odpovídá historie příkazu? Vrací stáří stisku tlačítka (snímky) nebo -1. */
export function matchCommand(h, cmd) {
  const bit = cmd.button ? BTN[cmd.button] : 0;
  for (let age = 0; age < PRESS_WINDOW; age++) {
    if (bit && !(h.pressed(age) & bit)) continue;
    if (!cmd.steps.length) return age;
    if (cmd.hold) { // jednoduchý směr + tlačítko: směr držený při stisku
      if (TOKENS[cmd.steps[0]].includes(h.dir(age))) return age;
      continue;
    }
    if (matchSteps(h, cmd.steps, age)) return age;
  }
  return -1;
}

function matchSteps(h, steps, startAge) {
  let last = -1; // stáří konce běhu předchozího (novějšího) kroku
  for (let need = steps.length - 1; need >= 0; need--) {
    const set = TOKENS[steps[need]];
    const from = last < 0 ? startAge : last + 1;
    const to = Math.min(h.count - 1, from + STEP_WINDOW);
    let released = last < 0 || steps[need + 1] !== steps[need]; // stejný směr dvakrát: mezi nimi puštění
    let found = -1;
    for (let a = from; a <= to; a++) {
      const d = h.dir(a);
      if (!released) {
        if (!set.includes(d)) released = true;
        continue;
      }
      if (set.includes(d)) { found = a; break; }
    }
    if (found < 0) return false;
    let a = found;
    const older = need > 0 && steps[need - 1] !== steps[need] ? TOKENS[steps[need - 1]] : null;
    // přeskoč běh téhož směru, ale nespolkni směr, který patří staršímu kroku (D,DF,F)
    while (a + 1 < h.count && set.includes(h.dir(a + 1)) && !(older && older.includes(h.dir(a + 1)))) a++;
    last = a;
  }
  return true;
}
