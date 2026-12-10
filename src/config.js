// config.js — pevné hodnoty enginu (třída 1–2: formát a fyzika ve snímcích). Nastavitelné hodnoty jsou ve schématu settings.js.

export const TICK_HZ = 60; // simulace: 1 snímek = 1/60 s, všechna frame data jsou ve snímcích
export const VIEW_W = 640; // logické rozlišení (16 : 9)
export const VIEW_H = 360;
export const GROUND_Y = 336; // řádek obrazovky, kde je zem (y světa = 0)
export const STAGE_W = 1600; // herní pole: 2,5 obrazovky
export const EDGE_MARGIN = 28; // bojovník nesmí k okraji obrazovky blíž než tohle
export const MAX_SEPARATION = VIEW_W - 2 * EDGE_MARGIN - 40;

export const PHYS = {
  gravity: 0.52, // jednotek / snímek²
  jumpVy: 12.6, // výskok: vrchol ~150 jednotek, ~48 snímků ve vzduchu
  flipVx: 3.9, // salto vpřed / vzad
  walkF: 1.35, // jednotek / snímek; animace chůze se přehrává tak, aby kroky stíhaly (bez klouzání)
  walkB: 1.15,
  run: 4.6,
  friction: 0.82, // zpomalení odhozu po zásahu (násobek za snímek)
  launchGravity: 0.48,
  lieTicks: 14, // ležení po pádu; s vstáváním ~0,8 s (do 2026-12-10 ležení 26 + vstávání ~220 snímků = ~4 s)
  walkRate: [0.6, 2.0], // meze rychlosti přehrávání chůze vůči mocapu
};

export const RULES = {
  health: 1000,
  roundsToWin: 2,
  roundTime: 99, // s
  finishTime: 5, // s na Fatality
  juggleMax: 3, // počet zásahů ve vzduchu
  comboScale: [1, 0.85, 0.72, 0.61, 0.52, 0.45, 0.4], // škálování komba (penalizace opakování)
  repeatWindow: 120, // snímků: opakovaný stejný úder do 2 s
  repeatPenalty: 0.15, // −15 % za každé opakování
  minDamage: 2,
  throwRange: 62, // jednotek mezi těly pro hod
  closeRange: 58, // blízké útoky (koleno, hod)
};

export const LAYER = { BG: 0, FLOOR: 1, SHADOW: 2, FIGHTERS: 3, FX: 4, FG: 5, HUD: 6, DEV: 7 };

export const BUTTONS = ['HP', 'LP', 'HK', 'LK', 'BL', 'RUN'];
export const BTN = { HP: 1, LP: 2, HK: 4, LK: 8, BL: 16, RUN: 32 };
export const DIR = { UP: 64, DOWN: 128, LEFT: 256, RIGHT: 512 };
export const START = 1024; // potvrzení / pauza
