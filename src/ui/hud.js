// hud.js — ukazatele zdraví (zelená + červený „dozvuk“), jména, časovač, vyhraná kola, velké nápisy (ROUND, FIGHT, FINISH, FATALITY).

import { MECH, RULES, TICK_HZ } from '../config.js';

const BAR_W = 236;
const BAR_H = 13;

// medailon kola podle druhu výhry (SF): písmeno a barva
const MEDAL = { flawless: ['F', [1, 0.85, 0.2]], special: ['S', [0.6, 0.4, 1]], chip: ['C', [0.4, 0.8, 1]], time: ['T', [0.7, 0.7, 0.7]],
  throw: ['H', [0.4, 1, 0.5]], overkill: ['O', [1, 0.2, 0.1]], normal: ['V', [0.95, 0.75, 0.15]] };

/** Měřáky pod zdravím: fury (3 díly), běh (MK3), omráčení a stráž (tenké). */
function meters(renderer, x, y, f, flip) {
  const m = f.mech;
  if (!m) return;
  const segW = 46;
  for (let k = 0; k < 3; k++) { // fury: tři díly, plný díl svítí
    const v = Math.max(0, Math.min(1, (m.fury - k * MECH.furySeg) / MECH.furySeg));
    const sx = flip ? x + BAR_W - (k + 1) * (segW + 3) : x + k * (segW + 3);
    renderer.rect(sx, y, segW, 6, [0.08, 0.04, 0.1], 1);
    renderer.rect(flip ? sx + segW - Math.round(segW * v) : sx, y, Math.round(segW * v), 6, v >= 1 ? [0.85, 0.45, 1] : [0.45, 0.25, 0.6], 1);
  }
  const run = Math.round(70 * m.run / 100);
  const rx = flip ? x : x + BAR_W - 70;
  renderer.rect(rx, y, 70, 6, [0.06, 0.05, 0.02], 1);
  renderer.rect(flip ? rx + 70 - run : rx, y, run, 6, m.run > MECH.runMin ? [0.2, 0.65, 1] : [0.5, 0.3, 0.2], 1);
  const st = Math.min(1, m.stun / MECH.stunMax);
  const gd = Math.min(1, m.guard / MECH.guardMax);
  if (st > 0.02) renderer.rect(flip ? x + BAR_W - Math.round(BAR_W * st) : x, y - 5, Math.round(BAR_W * st), 2, [1, 0.8, 0.15], 0.9);
  if (gd > 0.02) renderer.rect(flip ? x + BAR_W - Math.round(BAR_W * gd) : x, y + 8, Math.round(BAR_W * gd), 2, [0.35, 0.7, 1], 0.9);
  if (m.bloodlust > 0) renderer.rect(flip ? x + BAR_W - 6 : x, y - 18, 6, 6, [1, 0.1, 0.05], 0.5 + 0.5 * Math.sin(f.t * 0.3));
}

function bar(renderer, x, y, hp, tr, flip) {
  const w = (v) => Math.max(0, Math.round((v / RULES.health) * BAR_W));
  renderer.rect(x - 2, y - 2, BAR_W + 4, BAR_H + 4, [0.05, 0.03, 0.02], 1);
  renderer.rect(x, y, BAR_W, BAR_H, [0.25, 0.05, 0.04], 1);
  const tw = w(tr);
  const hw = w(hp);
  renderer.rect(flip ? x + BAR_W - tw : x, y, tw, BAR_H, [0.85, 0.12, 0.08], 1);
  const low = hp < RULES.health * 0.25;
  renderer.rect(flip ? x + BAR_W - hw : x, y, hw, BAR_H, low ? [0.95, 0.75, 0.1] : [0.15, 0.78, 0.22], 1);
  renderer.rect(flip ? x + BAR_W - hw : x, y, hw, 3, [1, 1, 1], 0.25);
}

function medals(renderer, fonts, g) {
  for (let i = 0; i < 2; i++) { // medailony vyhraných kol podle druhu výhry
    for (let k = 0; k < g.wins[i]; k++) {
      const x = i === 0 ? 26 + k * 16 : 640 - 26 - 12 - k * 16;
      const [letter, col] = MEDAL[g.winKinds?.[i]?.[k]] || MEDAL.normal;
      renderer.rect(x, 50, 12, 12, [0.1, 0.05, 0.02], 1);
      renderer.rect(x + 1, 51, 10, 10, col, 1);
      fonts.small.draw(letter, x + 6, 50, { align: 'center', color: [0.1, 0.05, 0.02] });
    }
  }
}

function sizzleFlame(renderer, fonts, sz) { // tajná hláška: plamínek vyjede ze spodního rohu
  const u = Math.min(1, (60 - sz.t) / 8, sz.t / 8);
  const x = sz.side === 0 ? 600 : 6;
  const y = 360 - 46 * u;
  renderer.rect(x, y, 34, 40, [0.2, 0.05, 0.02], 0.9);
  renderer.rect(x + 9, y + 14, 16, 22, [1, 0.45, 0.05], 1);
  renderer.rect(x + 13, y + 6, 8, 14, [1, 0.85, 0.2], 1);
  fonts.small.draw('SIZZLE!', x + 17, y - 12, { align: 'center', color: [1, 0.7, 0.2] });
}

function bannerText(fonts, bn) {
  const u = 1 - bn.t / bn.max;
  const scale = u < 0.12 ? 0.6 + (u / 0.12) * 0.4 + 0.15 * Math.sin((u / 0.12) * Math.PI) : 1;
  const alpha = bn.t < 15 ? bn.t / 15 : 1;
  const font = bn.big ? fonts.banner : fonts.hud;
  const fit = Math.min(1, 600 / Math.max(1, font.measure(bn.text))); // dlouhá jména se zmenší, nepřetečou okraj
  const sc = scale * fit;
  font.draw(bn.text, 320, 150 - (font.lineHeight * sc) / 2, { align: 'center', color: bn.color, alpha, scale: sc });
}

export function createHud(renderer, fonts) {
  const trail = [RULES.health, RULES.health];
  const banners = [];
  const popups = [[], []]; // malé nápisy u strany (COUNTER, PUNISH, …)
  let combo = { side: -1, hits: 0, t: 0, pct: 0 };
  let sizzle = { side: 0, t: 0 };

  return {
    /** Velký nápis; nový nahradí předchozí (jako v MK), takže se nápisy nepřekrývají. */
    banner(text, { color = [1, 0.85, 0.2], t = 90, big = true } = {}) { banners.length = 0; banners.push({ text, color, t, max: t, big }); },
    combo(side, hits, dmg = 0) { if (hits >= 2) combo = { side, hits, t: 70, pct: Math.round((dmg / RULES.health) * 100) }; },
    popup(side, text, color = [1, 0.85, 0.25]) {
      const list = popups[side] || popups[0];
      list.push({ text, color, t: 55 });
      if (list.length > 3) list.shift();
    },
    sizzle(side) { sizzle = { side, t: 60 }; },
    reset() { trail[0] = trail[1] = RULES.health; banners.length = 0; combo.t = 0; popups[0].length = popups[1].length = 0; sizzle.t = 0; },
    /** Časovače jednou za krok simulace (60 Hz), ne za vykreslený snímek: na 144 Hz monitoru stejně dlouhé. */
    tick(g) {
      for (let i = 0; i < 2; i++) {
        const f = g.fighters[i];
        if (trail[i] > f.hp) trail[i] = Math.max(f.hp, trail[i] - (f.hitstop > 0 ? 0 : 4));
        else trail[i] = f.hp;
      }
      if (combo.t > 0) combo.t--;
      if (sizzle.t > 0) sizzle.t--;
      for (const list of popups) for (let i = list.length - 1; i >= 0; i--) if (--list[i].t <= 0) list.splice(i, 1);
      for (let i = banners.length - 1; i >= 0; i--) if (--banners[i].t <= 0) banners.splice(i, 1);
    },
    draw(g) {
      const [a, b] = g.fighters;
      bar(renderer, 24, 16, a.hp, trail[0], false);
      bar(renderer, 640 - 24 - BAR_W, 16, b.hp, trail[1], true);
      fonts.hud.draw(a.def.name, 26, 33, { color: [1, 0.93, 0.7] });
      fonts.hud.draw(b.def.name, 640 - 26, 33, { align: 'right', color: [1, 0.93, 0.7] });
      if (g.showMeters !== false) { meters(renderer, 24, 340, a, false); meters(renderer, 640 - 24 - BAR_W, 340, b, true); }
      medals(renderer, fonts, g);
      for (let i = 0; i < 2; i++) { // malé nápisy pod jménem
        popups[i].forEach((p, k) => {
          const alpha = Math.min(1, p.t / 12);
          fonts.hud.draw(p.text, i === 0 ? 30 : 610, 66 + k * 16, { align: i === 0 ? 'left' : 'right', color: p.color, alpha, scale: 0.8 });
        });
      }
      if (sizzle.t > 0) sizzleFlame(renderer, fonts, sizzle);
      if (g.timerOn) {
        const s = Math.ceil(g.timer / TICK_HZ);
        fonts.timer.draw(String(Math.max(0, s)).padStart(2, '0'), 320, 10, { align: 'center', color: s <= 10 ? [1, 0.3, 0.2] : [1, 0.95, 0.8] });
      }
      if (combo.t > 0) {
        const x = combo.side === 0 ? 30 : 610;
        fonts.hud.draw(`${combo.hits} HITS ${combo.pct}%`, x, 120, { align: combo.side === 0 ? 'left' : 'right', color: [1, 0.85, 0.3], alpha: Math.min(1, combo.t / 20) });
      }
      for (let i = banners.length - 1; i >= 0; i--) bannerText(fonts, banners[i]);
    },
  };
}
