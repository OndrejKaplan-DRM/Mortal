// forge.js — Kovárna (Forge): interní dílna na data hry v dev režimu (F1 nebo dev menu).
// Záložky: Moves (frame data změřená simulací, úprava zásahů živě, export do fighter.json), Arena (vrstvy, paralaxa,
// částice, zvuky prostředí, paměť GPU), Mechanics (konstanty MECH živě, efekty a zvuky událostí), Factory (spuštění
// generátorů postav, arén a zvuků přes tools/forge/server.mjs). Návod: docs/FORGE.md.
import { ensureCss, h, panelKeys } from './dom.js';
import { arenaTab } from './forge_arena.js';
import { factoryTab, mechTab } from './forge_jobs.js';
import { movesTab } from './forge_moves.js';

const TABS = [['Moves', movesTab], ['Arena', arenaTab], ['Mechanics', mechTab], ['Factory', factoryTab]];

export function openForge(app, tab = 'Moves') {
  ensureCss();
  document.querySelector('.mforge')?.remove();
  let cur = null;
  const body = h('div', { class: 'fbody' });
  const btns = TABS.map(([name]) => h('button', { text: name, onclick: () => show(name) }));
  const panel = h('div', { class: 'mdev mforge', tabindex: '0' },
    h('header', {}, h('b', { text: 'Forge' }), ...btns, h('button', { text: '✕', onclick: close })), body);
  panelKeys(panel, { Escape: () => close(), '*': () => false }); // Esc zavře, ostatní klávesy do polí okna
  document.body.append(panel);
  panel.focus();

  function show(name) {
    cur?.dispose?.();
    const make = TABS.find((t) => t[0] === name)[1];
    for (const b of btns) b.classList.toggle('on', b.textContent === name);
    cur = make(app);
    body.replaceChildren(cur.el);
  }
  function close() {
    cur?.dispose?.();
    panel.remove();
  }
  show(tab);
  return { close, show, get tab() { return cur; } };
}
