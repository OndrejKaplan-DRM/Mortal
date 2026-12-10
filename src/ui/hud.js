// hud.js — ukazatele zdraví (zelená + červený „dozvuk“), jména, časovač, vyhraná kola, velké nápisy (ROUND, FIGHT, FINISH, FATALITY).

import { RULES, TICK_HZ } from '../config.js';

const BAR_W = 236;
const BAR_H = 13;

export function createHud(renderer, fonts) {
  const trail = [RULES.health, RULES.health];
  const banners = [];
  let combo = { side: -1, hits: 0, t: 0 };

  function bar(x, y, hp, tr, flip) {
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

  return {
    /** Velký nápis; nový nahradí předchozí (jako v MK), takže se nápisy nepřekrývají. */
    banner(text, { color = [1, 0.85, 0.2], t = 90, big = true } = {}) { banners.length = 0; banners.push({ text, color, t, max: t, big }); },
    combo(side, hits) { if (hits >= 2) combo = { side, hits, t: 70 }; },
    reset() { trail[0] = trail[1] = RULES.health; banners.length = 0; combo.t = 0; },
    /** Časovače jednou za krok simulace (60 Hz), ne za vykreslený snímek: na 144 Hz monitoru stejně dlouhé. */
    tick(g) {
      for (let i = 0; i < 2; i++) {
        const f = g.fighters[i];
        if (trail[i] > f.hp) trail[i] = Math.max(f.hp, trail[i] - (f.hitstop > 0 ? 0 : 4));
        else trail[i] = f.hp;
      }
      if (combo.t > 0) combo.t--;
      for (let i = banners.length - 1; i >= 0; i--) if (--banners[i].t <= 0) banners.splice(i, 1);
    },
    draw(g) {
      const [a, b] = g.fighters;
      bar(24, 16, a.hp, trail[0], false);
      bar(640 - 24 - BAR_W, 16, b.hp, trail[1], true);
      fonts.hud.draw(a.def.name, 26, 33, { color: [1, 0.93, 0.7] });
      fonts.hud.draw(b.def.name, 640 - 26, 33, { align: 'right', color: [1, 0.93, 0.7] });
      for (let i = 0; i < 2; i++) { // medailony vyhraných kol
        for (let k = 0; k < g.wins[i]; k++) {
          const x = i === 0 ? 26 + k * 16 : 640 - 26 - 12 - k * 16;
          renderer.rect(x, 50, 12, 12, [0.1, 0.05, 0.02], 1);
          renderer.rect(x + 2, 52, 8, 8, [0.95, 0.75, 0.15], 1);
        }
      }
      if (g.timerOn) {
        const s = Math.ceil(g.timer / TICK_HZ);
        fonts.timer.draw(String(Math.max(0, s)).padStart(2, '0'), 320, 10, { align: 'center', color: s <= 10 ? [1, 0.3, 0.2] : [1, 0.95, 0.8] });
      }
      if (combo.t > 0) {
        const x = combo.side === 0 ? 30 : 610;
        fonts.hud.draw(`${combo.hits} HITS`, x, 120, { align: combo.side === 0 ? 'left' : 'right', color: [1, 0.85, 0.3], alpha: Math.min(1, combo.t / 20) });
      }
      for (let i = banners.length - 1; i >= 0; i--) {
        const bn = banners[i];
        const u = 1 - bn.t / bn.max;
        const scale = u < 0.12 ? 0.6 + (u / 0.12) * 0.4 + 0.15 * Math.sin((u / 0.12) * Math.PI) : 1;
        const alpha = bn.t < 15 ? bn.t / 15 : 1;
        const font = bn.big ? fonts.banner : fonts.hud;
        const fit = Math.min(1, 600 / Math.max(1, font.measure(bn.text))); // dlouhá jména se zmenší, nepřetečou okraj
        const sc = scale * fit;
        font.draw(bn.text, 320, 150 - (font.lineHeight * sc) / 2, { align: 'center', color: bn.color, alpha, scale: sc });
      }
    },
  };
}
