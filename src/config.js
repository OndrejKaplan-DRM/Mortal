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

// systémy z mechanics.js (parafráze MK a SF, 2026-12-11); časy ve snímcích, poškození jako násobky
export const MECH = {
  counterDmg: 1.2, punishDmg: 1.1, counterStun: 6, punishStun: 4, // COUNTER / PUNISH
  enhancedDmg: 1.35, // zesílený speciál (BL + speciál, 1 díl fury)
  bloodlustDmg: 1.15, bloodlustHp: 0.5, bloodlustTicks: 480, bloodlustWalk: 1.25, roarTicks: 30, // krvežíznivost
  firstBloodDmg: 1.05, // první krev zápasu
  boneBreakerDmg: 1.4, slowmoCrit: 40, slowmoKO: 48, // drtivý úder, zpomalení
  armorDmg: 0.7, // pancíř (útok pokračuje, zásah méně bolí)
  furyMax: 300, furySeg: 100, furyDeal: 0.25, furyTake: 0.35, furyBlock: 4, furyDeflect: 25, furyTaunt: 60, // fury (super měřák)
  breakerCost: 200, // průlom komba
  stunMax: 1000, stunPerDmg: 1.4, stunPerHit: 20, stunPerCombo: 12, stunDelay: 90, stunDecay: 6, dizzyTicks: 120, // omráčení
  guardMax: 500, guardPerDmg: 1.2, guardPerHit: 15, guardDelay: 60, guardDecay: 4, guardCrushTicks: 40, // stráž
  parryWindow: 5, parryCooldown: 20, deflectHitstop: 16, deflectStagger: 8, deflectRecover: 6, // odraz
  techWindow: 8, techPushTicks: 14, techPushVx: 4, // vymanění z hodu
  quickRiseLie: 4, // rychlé vstávání (držet BL / stisk při dopadu)
  dashWindow: 12, dashVx: 6.5, dashTicks: 14, backdashVx: 6, backdashTicks: 18, backdashInvuln: 6, // úskoky
  runDrain: 1.2, runRegen: 0.5, runMin: 5, stringRunCost: 8, // MK3 běh a řetězy
  reversalWindow: 3, // speciál do 3 snímků po vzpamatování
  wallBounceVx: 3, wallBounceDist: 34, groundBounceVy: 6.5, juggleGravity: 0.12, // odrazy, žonglování
  sizzleChance: 0.05, // tajná hláška při háku
  dangerHp: 0.2, heartbeatEvery: 50, // tep v nebezpečí
  tauntTicks: 60, deathBlowHp: 0.3, // posměch, smrtící rána
};

export const LAYER = { BG: 0, FLOOR: 1, SHADOW: 2, FIGHTERS: 3, FX: 4, FG: 5, HUD: 6, DEV: 7 };

export const BUTTONS = ['HP', 'LP', 'HK', 'LK', 'BL', 'RUN'];
export const BTN = { HP: 1, LP: 2, HK: 4, LK: 8, BL: 16, RUN: 32 };
export const DIR = { UP: 64, DOWN: 128, LEFT: 256, RIGHT: 512 };
export const START = 1024; // potvrzení / pauza
