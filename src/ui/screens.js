// screens.js — obrazovky mimo boj: titul, hlavní menu, výběr bojovníka, mapa turnaje, VS, nastavení, výsledek.

import { decodeRunes, runeInput, RUNES, SCREENS2 } from './screens2.js';
import { drawBackdrop, pickArena, portrait, wrap } from './uikit.js';
import { LEVELS } from '../fight/ai.js';
import { createMenu } from './menu.js';

export const SCREENS = {
  ...SCREENS2,
  title: {
    enter(app) { app.t = 0; app.playMusic('title'); },
    update(app) { app.t++; if (app.ui.ok || app.ui.start) app.go('main'); },
    draw(app) {
      drawBackdrop(app, app.t, 0.45);
      const { fonts } = app;
      fonts.logo.draw('MORTAL', 320, 70, { align: 'center', color: [0.86, 0.1, 0.06] });
      fonts.title.draw('BLOOD OF THE REALMS', 320, 150, { align: 'center', color: [0.95, 0.8, 0.45] });
      if (Math.floor(app.t / 30) % 2 === 0) fonts.menu.draw('Press Enter or any attack', 320, 250, { align: 'center', color: [1, 1, 1] });
      fonts.small.draw(`version ${app.version} · F10 settings`, 320, 336, { align: 'center', color: [0.7, 0.65, 0.6] });
    },
  },

  main: {
    enter(app) {
      app.menu = createMenu([
        { label: 'Tournament', action: () => app.go('select', { mode: 'arcade' }) },
        { label: 'Versus', action: () => app.go('select', { mode: 'versus' }) },
        { label: 'Training', action: () => app.go('select', { mode: 'training' }) },
        { label: 'Options', action: () => app.go('options') },
        { label: 'Developer', action: () => app.go('devmenu'), hidden: () => !app.dev.on },
        { label: 'Quit', action: () => app.quit() },
      ], { title: 'MORTAL', y: 130 });
    },
    update(app) { app.t++; app.menu.update(app.ui, app); if (app.ui.back) app.go('title'); },
    draw(app) { drawBackdrop(app, app.t); app.menu.draw(app.fonts, app.renderer); },
  },

  options: {
    enter(app) {
      const S = app.settings;
      const opt = (key, label, vals) => ({ label, values: () => vals, get: () => S.get(key), set: (v) => S.set(key, v) });
      app.menu = createMenu([
        opt('game.difficulty', 'Difficulty', LEVELS.map((l, i) => ({ value: i, label: l.name }))),
        opt('game.blood', 'Blood', [{ value: 'full', label: 'full' }, { value: 'mild', label: 'mild' }, { value: 'off', label: 'off' }]),
        opt('input.mode', 'Keyboard', [{ value: 'single', label: 'one player (both sets)' }, { value: 'versus', label: 'two players' }]),
        opt('video.scale', 'Scaling', [{ value: 'integer', label: 'sharp (integer)' }, { value: 'fill', label: 'fill screen' }]),
        opt('game.timer', 'Round timer', [{ value: true, label: 'on' }, { value: false, label: 'off' }]),
        { label: 'Volume and more (F10)', action: () => app.openShell() },
        { label: 'Back', action: () => app.go('main') },
      ], { title: 'OPTIONS', y: 110 });
    },
    update(app) { app.t++; app.menu.update(app.ui, app); if (app.ui.back) app.go('main'); },
    draw(app) {
      drawBackdrop(app, app.t, 0.7);
      app.menu.draw(app.fonts, app.renderer);
      app.fonts.small.draw('Controls: arrows + Num7 HP, Num4 LP, Num9 HK, Num6 LK, Num5 block, Num0 run', 320, 300, { align: 'center', color: [0.8, 0.75, 0.7] });
      app.fonts.small.draw('Laptop: WASD + U HP, J LP, O HK, L LK, I/K block, Space run', 320, 316, { align: 'center', color: [0.8, 0.75, 0.7] });
    },
  },

  select: {
    enter(app, arg) {
      app.sel = { mode: arg.mode, i: [0, Math.min(1, app.roster.length - 1)], done: [false, arg.mode !== 'versus'], t: 0 };
    },
    update(app) {
      const s = app.sel;
      s.t++;
      const n = app.roster.length;
      const b = app.uiBits;
      for (let p = 0; p < (s.mode === 'versus' ? 2 : 1); p++) {
        if (s.done[p]) continue;
        const e = b[p];
        if (e.left) { s.i[p] = (s.i[p] - 1 + n) % n; app.sfx('ui_move'); }
        if (e.right) { s.i[p] = (s.i[p] + 1) % n; app.sfx('ui_move'); }
        if (e.ok) { s.done[p] = true; app.sfx('ui_ok'); app.say(`name_${app.roster[s.i[p]]}`); }
      }
      if (app.ui.back) { app.go('main'); return; }
      if (s.done[0] && s.done[1] && s.t > 10) {
        const p1 = app.roster[s.i[0]];
        if (s.mode === 'arcade') app.go('ladder', { p1, ladder: app.makeLadder(p1), step: 0 });
        else if (s.mode === 'training') app.go('vs', { p1, p2: app.roster[(s.i[0] + 1) % n], mode: 'training' });
        else app.go('vs', { p1, p2: app.roster[s.i[1]], mode: 'versus' });
      }
    },
    draw(app) {
      drawBackdrop(app, app.t++, 0.75);
      const s = app.sel;
      app.fonts.title.draw('CHOOSE YOUR WARRIOR', 320, 14, { align: 'center', color: [0.95, 0.78, 0.3] });
      const n = app.roster.length;
      app.roster.forEach((id, k) => {
        const x = 320 + (k - (n - 1) / 2) * 120;
        app.renderer.rect(x - 52, 60, 104, 200, [0.08, 0.05, 0.04], 0.85);
        portrait(app, id, x - 4, 250, { scale: 0.95 });
        for (let p = 0; p < 2; p++) {
          if (s.i[p] !== k || (p === 1 && s.mode !== 'versus')) continue;
          const col = p === 0 ? [0.2, 0.5, 1] : [1, 0.25, 0.15];
          app.renderer.rect(x - 54, 58 + p * 2, 108, 3, col, 1);
          app.renderer.rect(x - 54, 258 - p * 2, 108, 3, col, 1);
          app.fonts.small.draw(p === 0 ? '1P' : '2P', x - 50 + p * 80, 64, { color: col });
        }
      });
      const d = app.fighters[app.roster[s.i[0]]];
      app.fonts.menu.draw(d.def.name, 320, 272, { align: 'center', color: [1, 0.9, 0.6] });
      wrap(app, d.def.bio || '', 320, 296, 520);
    },
  },

  ladder: {
    enter(app, arg) { app.lad = { ...arg, t: 0 }; app.playMusic('ladder'); },
    update(app) {
      app.lad.t++;
      if (app.lad.t > 30 && (app.ui.ok || app.lad.t > 240)) {
        const { p1, ladder, step } = app.lad;
        const op = ladder[step];
        app.go('vs', { p1, p2: op.id, mode: 'arcade', palettes: [0, op.palette], level: op.level, ladder, step, arena: op.arena, endurance: op.endurance });
      }
      if (app.ui.back) app.go('main');
    },
    draw(app) {
      drawBackdrop(app, app.t++, 0.8);
      const { ladder, step } = app.lad;
      app.fonts.title.draw('TOURNAMENT', 320, 10, { align: 'center', color: [0.95, 0.78, 0.3] });
      const gap = Math.min(52, 206 / Math.max(1, ladder.length - 1)); // příčky se vejdou pod nadpis (6 → 41 px)
      const rh = Math.min(48, gap - 3);
      ladder.forEach((op, k) => {
        const y = 300 - k * gap;
        const cur = k === step;
        app.renderer.rect(250, y + 4 - rh, 140, rh, cur ? [0.5, 0.08, 0.05] : [0.1, 0.06, 0.05], 0.9);
        portrait(app, op.id, 285, y + 40, { scale: 0.42, palette: op.palette, dim: k < step, maxH: Math.min(78, gap + 26) });
        const col = op.boss ? [1, 0.3, 0.2] : cur ? [1, 0.95, 0.7] : [0.75, 0.7, 0.65];
        app.fonts.small.draw(`${k + 1}. ${op.label || app.fighters[op.id].def.name}`, 312, y + 4 - rh / 2 - 8, { color: col });
      });
    },
  },

  vs: {
    enter(app, arg) {
      app.vsArg = arg; app.t = 0; app.say('vs'); app.runes = [0, 0, 0, 0, 0, 0]; app.runeEnd = 150; app.prevRunes = app.inputs;
      app.vsReady = false;
      app.getStage(pickArena(app, arg)).then(() => { if (app.vsArg === arg) app.vsReady = true; }); // aréna se načte během VS
    },
    update(app) {
      if (++app.t === 48 && app.fighters[app.vsArg.p2]?.def.boss) { app.say(`name_${app.vsArg.p2}`); app.sfx('behemoth_roar'); }
      // runové kódy: LP / HP / LK točí runy (zbytek obrazovky se prodlouží), Start přeskočí
      if (runeInput(app, app.runes)) { app.runeEnd = Math.max(app.runeEnd, app.t + 70); app.sfx('ui_move'); }
      if (app.vsReady && (app.t > app.runeEnd || (app.t > 20 && app.ui.start))) {
        const code = decodeRunes(app.runes);
        app.go('fight', code ? { ...app.vsArg, mods: { ...(app.vsArg.mods || {}), ...code.mods }, runeName: code.name } : app.vsArg);
      }
    },
    draw(app) {
      app.renderer.rect(0, 0, 640, 360, [0.05, 0.01, 0.01], 1);
      const a = app.vsArg;
      portrait(app, a.p1, 170, 300, { scale: 1.3, palette: (a.palettes || [0, 0])[0], maxH: 262 });
      portrait(app, a.p2, 470, 300, { scale: 1.3, palette: (a.palettes || [0, a.p1 === a.p2 ? 1 : 0])[1], flip: true, maxH: 262 });
      app.fonts.logo.draw('VS', 320, 120, { align: 'center', color: [0.9, 0.12, 0.08] });
      // runy pod jmény (parafráze Kombat Kodes)
      app.runes.forEach((r, k) => {
        const x = (k < 3 ? 140 : 440) + (k % 3) * 30;
        app.renderer.rect(x - 11, 330, 24, 24, [0.15, 0.04, 0.03], 1);
        app.fonts.menu.draw(RUNES[r], x + 1, 332, { align: 'center', color: [1, 0.75, 0.3] });
      });
      const code = decodeRunes(app.runes);
      if (code) app.fonts.small.draw(code.name, 320, 300, { align: 'center', color: [0.4, 1, 0.5] });
      for (const [id, x] of [[a.p1, 170], [a.p2, 470]]) {
        const nm = app.fighters[id].def.name;
        app.fonts.menu.draw(nm, x, 316, { align: 'center', color: [1, 0.9, 0.6], scale: Math.min(1, 280 / Math.max(1, app.fonts.menu.measure(nm))) });
      }
    },
  },

  results: {
    enter(app, arg) { app.res = { ...arg, t: 0 }; },
    update(app) {
      const r = app.res;
      if (++r.t < 40 || !(app.ui.ok || r.t > 400)) return;
      if (r.mode === 'arcade' && r.won && r.shadeNext) {
        app.go('challenger', { vs: { p1: r.p1, p2: r.shadeNext, mode: 'arcade', palettes: [0, 2], shade: true, ladder: r.ladder, step: r.step } });
      } else if (r.mode === 'arcade' && r.won && r.step + 1 < r.ladder.length) {
        const next = { screen: 'ladder', arg: { p1: r.p1, ladder: r.ladder, step: r.step + 1 } };
        // Prove Your Strength po každém druhém zápase (materiál podle pořadí)
        if (r.step % 2 === 1 && !r.shade) app.go('prove', { p1: r.p1, level: Math.floor(r.step / 2), next });
        else app.go(next.screen, next.arg);
      } else if (r.mode === 'arcade' && r.won) app.go('ending', { p1: r.p1, score: app.score });
      else if (r.mode === 'arcade' && !r.won) app.go('continue', { retry: { p1: r.p1, p2: r.p2, mode: 'arcade', palettes: r.palettes, level: r.level, ladder: r.ladder, step: r.step, arena: r.arena } });
      else app.go('main');
    },
    draw(app) {
      drawBackdrop(app, app.t++, 0.8);
      const r = app.res;
      const msg = r.mode === 'arcade' ? (r.won ? (r.step + 1 < r.ladder.length ? 'YOU ADVANCE' : 'TOURNAMENT CHAMPION!') : 'YOU LOSE') : `${r.winnerName} WINS`;
      app.fonts.title.draw(msg, 320, 140, { align: 'center', color: [0.95, 0.8, 0.35], scale: Math.min(1, 600 / Math.max(1, app.fonts.title.measure(msg))) });
      app.fonts.small.draw('Press an attack or Enter to continue', 320, 250, { align: 'center', color: [0.8, 0.75, 0.7] });
    },
  },
};

