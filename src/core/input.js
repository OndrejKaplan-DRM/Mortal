// input.js — klávesnice (registr kláves std-core) + gamepady → bitové masky hráčů pro každý krok simulace.
// Fyzické klávesy (KeyboardEvent.code), takže funguje i česká QWERTZ.

import { BTN, DIR, START } from '../config.js';
import { createKeymap } from '../std/std-core.js';

const PAD = { // standardní rozložení gamepadu
  buttons: [[3, BTN.HP], [2, BTN.LP], [1, BTN.HK], [0, BTN.LK], [5, BTN.BL], [4, BTN.BL], [7, BTN.RUN], [6, BTN.RUN], [9, START]],
  dpad: [[12, DIR.UP], [13, DIR.DOWN], [14, DIR.LEFT], [15, DIR.RIGHT]],
};

export const LAYOUTS = {
  numpad: { up: ['ArrowUp'], down: ['ArrowDown'], left: ['ArrowLeft'], right: ['ArrowRight'], HP: ['Numpad7'], LP: ['Numpad4'],
    HK: ['Numpad9'], LK: ['Numpad6'], BL: ['Numpad5', 'Numpad8'], RUN: ['Numpad0'], start: ['NumpadEnter'] },
  laptop: { up: ['KeyW'], down: ['KeyS'], left: ['KeyA'], right: ['KeyD'], HP: ['KeyU'], LP: ['KeyJ'], HK: ['KeyO'], LK: ['KeyL'],
    BL: ['KeyI', 'KeyK'], RUN: ['Space'], start: ['Enter'] },
};

const ACTIONS = ['up', 'down', 'left', 'right', 'HP', 'LP', 'HK', 'LK', 'BL', 'RUN', 'start'];
const LABELS = { up: 'Up (jump)', down: 'Down (crouch)', left: 'Left', right: 'Right', HP: 'High punch (HP)', LP: 'Low punch (LP)',
  HK: 'High kick (HK)', LK: 'Low kick (LK)', BL: 'Block', RUN: 'Run', start: 'Start / pause' };
const BIT = { up: DIR.UP, down: DIR.DOWN, left: DIR.LEFT, right: DIR.RIGHT, HP: BTN.HP, LP: BTN.LP, HK: BTN.HK, LK: BTN.LK, BL: BTN.BL, RUN: BTN.RUN, start: START };

export function bindingsFor(mode) {
  const b = {};
  const p1 = mode === 'versus' ? ['laptop'] : ['laptop', 'numpad'];
  const p2 = mode === 'versus' ? ['numpad'] : [];
  for (const a of ACTIONS) {
    b[`p1.${a}`] = { keys: p1.flatMap((l) => LAYOUTS[l][a]), label: `Player 1: ${LABELS[a]}`, context: 'global' };
    b[`p2.${a}`] = { keys: p2.flatMap((l) => LAYOUTS[l][a]), label: `Player 2: ${LABELS[a]}`, context: 'global' };
  }
  b['ui.back'] = { keys: ['Escape', 'Backspace'], label: 'Back / pause', context: 'global' };
  for (const [k, code, label] of [['dev.boxes', 'F2', 'Hitboxes'], ['dev.slow', 'F3', 'Slow motion'], ['dev.step', 'F4', 'Frame step'],
    ['dev.inspect', 'F6', 'Inspector'], ['dev.dummy', 'F7', 'P2 dummy'], ['dev.sprites', 'F8', 'Sprite editor'], ['dev.sounds', 'F9', 'Sound browser'],
    ['dev.forge', 'F1', 'Forge (asset workshop)']]) {
    b[k] = { keys: [code], label: `Developer: ${label}`, context: 'global' };
  }
  return b;
}

export function createInput({ mode = 'single' } = {}) {
  let keymap = createKeymap(bindingsFor(mode));
  keymap.attach();
  const prev = [0, 0];
  const uiEdges = new Set();
  const offBack = keymap.on('ui.back', ({ down }) => down && uiEdges.add('back'));

  function padBits(pad) {
    if (!pad) return 0;
    let bits = 0;
    for (const [i, b] of PAD.buttons) if (pad.buttons[i]?.pressed) bits |= b;
    for (const [i, b] of PAD.dpad) if (pad.buttons[i]?.pressed) bits |= b;
    const [ax, ay] = pad.axes;
    if (ax < -0.5) bits |= DIR.LEFT;
    if (ax > 0.5) bits |= DIR.RIGHT;
    if (ay < -0.5) bits |= DIR.UP;
    if (ay > 0.5) bits |= DIR.DOWN;
    return bits;
  }

  function sample() {
    const out = [0, 0];
    for (let p = 0; p < 2; p++) {
      for (const a of ACTIONS) if (keymap.isDown(`p${p + 1}.${a}`)) out[p] |= BIT[a];
    }
    const pads = (navigator.getGamepads ? Array.from(navigator.getGamepads()) : []).filter(Boolean);
    if (mode === 'versus') {
      out[0] |= padBits(pads[0]);
      out[1] |= padBits(pads[1]);
    } else {
      out[0] |= padBits(pads[0]);
      out[1] |= padBits(pads[1]);
    }
    // protichůdné směry se ruší (SOCD: neutrál)
    for (let p = 0; p < 2; p++) {
      if ((out[p] & DIR.LEFT) && (out[p] & DIR.RIGHT)) out[p] &= ~(DIR.LEFT | DIR.RIGHT);
      if ((out[p] & DIR.UP) && (out[p] & DIR.DOWN)) out[p] &= ~DIR.UP;
    }
    return out;
  }

  /** Hrany pro menu (zmáčknuto v tomto snímku): vrací { up, down, left, right, ok, back } pro libovolného hráče. */
  function ui() {
    const now = sample();
    const e = { up: false, down: false, left: false, right: false, ok: false, back: uiEdges.has('back'), start: false };
    for (let p = 0; p < 2; p++) {
      const pressed = now[p] & ~prev[p];
      if (pressed & DIR.UP) e.up = true;
      if (pressed & DIR.DOWN) e.down = true;
      if (pressed & DIR.LEFT) e.left = true;
      if (pressed & DIR.RIGHT) e.right = true;
      if (pressed & (BTN.HP | BTN.LP | START)) e.ok = true;
      if (pressed & START) e.start = true;
      if (pressed & BTN.BL) e.back = e.back || false;
      prev[p] = now[p];
    }
    uiEdges.clear();
    return e;
  }

  return {
    sample,
    ui,
    get keymap() { return keymap; },
    setMode(m) {
      mode = m;
      offBack();
      keymap.detach();
      keymap = createKeymap(bindingsFor(m));
      keymap.attach();
      keymap.on('ui.back', ({ down }) => down && uiEdges.add('back'));
    },
    on: (a, fn) => keymap.on(a, fn),
    dispose() { keymap.detach(); },
  };
}
