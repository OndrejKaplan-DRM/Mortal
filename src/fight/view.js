// view.js — vykreslení zápasu: aréna, kaňky, stíny, bojovníci (paleta, záblesk), střely, šelma Animality, efekty, popředí.

import { GROUND_Y } from '../config.js';

function shadowTexture() {
  const cv = new OffscreenCanvas(64, 16);
  const g = cv.getContext('2d');
  const grd = g.createRadialGradient(32, 8, 2, 32, 8, 30);
  grd.addColorStop(0, 'rgba(0,0,0,0.55)');
  grd.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = grd;
  g.beginPath();
  g.ellipse(32, 8, 31, 7, 0, 0, Math.PI * 2);
  g.fill();
  return cv;
}

function beastTexture() {
  // dvě šelmy (kanec, vlčice) po dvou fázích běhu: silueta s rudýma očima
  const W = 160;
  const H = 96;
  const cv = new OffscreenCanvas(W * 4, H);
  const g = cv.getContext('2d');
  const legs = (ox, phase, xs, y0, len) => {
    g.lineWidth = 9;
    g.lineCap = 'round';
    xs.forEach((x, i) => {
      const s = (i % 2 ? 1 : -1) * (phase ? 1 : -1);
      g.beginPath();
      g.moveTo(ox + x, y0);
      g.lineTo(ox + x + s * 10, y0 + len);
      g.stroke();
    });
  };
  for (let ph = 0; ph < 2; ph++) {
    // kanec
    let ox = ph * W;
    g.fillStyle = '#120a08';
    g.strokeStyle = '#120a08';
    g.beginPath();
    g.ellipse(ox + 78, 48, 50, 26, -0.05, 0, Math.PI * 2);
    g.fill();
    g.beginPath(); // hlava a rypák
    g.moveTo(ox + 118, 34);
    g.lineTo(ox + 150, 52);
    g.lineTo(ox + 148, 62);
    g.lineTo(ox + 116, 66);
    g.fill();
    for (let k = 0; k < 9; k++) { // štětiny
      g.beginPath();
      g.moveTo(ox + 40 + k * 8, 26);
      g.lineTo(ox + 44 + k * 8, 14 + (k % 2) * 4);
      g.lineTo(ox + 48 + k * 8, 26);
      g.fill();
    }
    legs(ox, ph, [48, 62, 96, 110], 64, 26);
    g.fillStyle = '#f2ead8'; // kly
    g.beginPath();
    g.moveTo(ox + 140, 58);
    g.quadraticCurveTo(ox + 152, 50, ox + 150, 40);
    g.lineTo(ox + 146, 52);
    g.fill();
    g.fillStyle = '#ff1a10';
    g.beginPath();
    g.arc(ox + 128, 46, 3.2, 0, Math.PI * 2);
    g.fill();
    // vlčice
    ox = (2 + ph) * W;
    g.fillStyle = '#0d0c10';
    g.strokeStyle = '#0d0c10';
    g.beginPath();
    g.ellipse(ox + 76, 50, 46, 17, -0.08, 0, Math.PI * 2);
    g.fill();
    g.beginPath(); // krk a hlava
    g.moveTo(ox + 104, 40);
    g.lineTo(ox + 126, 26);
    g.lineTo(ox + 132, 16); // ucho
    g.lineTo(ox + 136, 28);
    g.lineTo(ox + 156, 38); // čenich
    g.lineTo(ox + 132, 46);
    g.lineTo(ox + 112, 58);
    g.fill();
    g.beginPath(); // ocas
    g.moveTo(ox + 32, 46);
    g.quadraticCurveTo(ox + 8, 40 + ph * 8, ox + 4, 58);
    g.lineTo(ox + 34, 54);
    g.fill();
    legs(ox, ph, [46, 58, 92, 104], 60, 32);
    g.fillStyle = '#ff2a10';
    g.beginPath();
    g.arc(ox + 136, 31, 2.6, 0, Math.PI * 2);
    g.fill();
  }
  return { cv, W, H };
}

export function createFightView(renderer, fx, beasts = {}) {
  const sh = shadowTexture();
  const shadowTex = renderer.rgbaTexture('shadow', sh, sh.width, sh.height);
  const bt = beastTexture();
  const beastTex = renderer.rgbaTexture('beast', bt.cv, bt.cv.width, bt.cv.height);

  function drawFighter(f, cam, paletteTex, darkTint) {
    if (f.hidden) return;
    const fr = f.frame;
    if (!fr) return;
    const page = f.data.pages[fr.page]();
    const [rx, ry, rw, rh] = fr.rect;
    const sx = f.x - cam.x;
    const sy = GROUND_Y - f.y;
    const k = f.scale || 1; // Infantality: zmenšení kolem kotvy (zem pod pánví)
    const x = f.facing > 0 ? sx + fr.off[0] * k : sx - (fr.off[0] + rw) * k;
    renderer.draw(page, { x, y: sy + fr.off[1] * k, w: rw * k, h: rh * k, sx: rx, sy: ry, sw: rw, sh: rh, flipX: f.facing < 0, pal: paletteTex, row: f.paletteRow,
      flash: f.flash > 0 ? 0.85 : 0, tint: f.tint || darkTint || null });
  }

  return {
    draw(g, stage, paletteTex, dev) {
      const cam = g.cam;
      stage.drawBack(cam);
      fx.drawDecals(cam);
      for (const f of g.fighters) {
        if (f.hidden) continue;
        const s = Math.max(0.45, 1 - f.y / 260);
        renderer.draw(shadowTex(), { x: f.x - cam.x - 32 * s, y: GROUND_Y - 6, w: 64 * s, h: 14, alpha: 0.8 * s });
      }
      if (g.darkness > 0) renderer.rect(0, 0, 640, 360, [0, 0, 0], g.darkness * 0.6);
      // útočník kreslený navrch (jako MK)
      const order = [...g.fighters].sort((a, b) => (a.state === 'attack' || a.state === 'airAttack' ? 1 : 0) - (b.state === 'attack' || b.state === 'airAttack' ? 1 : 0));
      const amb = stage.def.fighterTint ? [...stage.def.fighterTint, -1] : null; // nasvícení podle arény (násobení)
      for (const f of order) drawFighter(f, cam, paletteTex, amb);
      for (const p of g.projectiles.list) {
        if (p.kind === 'spear') fx.sprite('spear', p.x, p.y, { flipX: p.dir < 0, size: 1.0 }, cam);
        else if (p.kind === 'jug') fx.sprite('jug', p.x, p.y, { size: 0.55, angle: g.tick * 0.28 * p.dir }, cam);
        else fx.sprite('rock', p.x, p.y + 6, { size: 0.55, angle: g.tick * 0.3 * p.dir }, cam);
      }
      if (g.beast && beasts[g.beast.kind]) drawBeast(g.beast, cam, amb);
      else if (g.beast) {
        const b = g.beast;
        const kind = b.kind === 'wolf' ? 2 : 0; // medvěd zatím silueta kance (do 3D šelem)
        const ph = Math.floor(b.t / 6) % 2;
        renderer.draw(beastTex(), { x: b.x - cam.x - (b.dir > 0 ? 40 : 120), y: GROUND_Y - b.y - 92, w: 160, h: 96, sx: (kind + ph) * bt.W, sy: 0, sw: bt.W, sh: bt.H, flipX: b.dir < 0 });
      }
      fx.draw(cam);
      stage.drawFront(cam);
      if (dev?.boxes) drawBoxes(g);
    },
  };

  /** 3D šelma: řev (stand, roar0/1), skok (běh run0–3), trhání (bite0/1); kotva = zem pod hrudníkem. */
  function drawBeast(b, cam, amb) {
    const B = beasts[b.kind];
    const fr = b.mode === 'leap' ? `run${Math.floor(b.t / 4) % 4}` : b.mode === 'maul' ? `bite${Math.floor(b.t / 6) % 2}`
      : b.t < 10 ? 'stand' : `roar${Math.floor(b.t / 8) % 2}`;
    const i = Math.max(0, B.frames.indexOf(fr));
    const ax = b.dir > 0 ? B.anchor[0] : B.w - B.anchor[0];
    renderer.draw(B.tex(), { x: b.x - cam.x - ax, y: GROUND_Y - b.y - B.anchor[1], w: B.w, h: B.h, sx: i * B.w, sy: 0, sw: B.w, sh: B.h,
      flipX: b.dir < 0, tint: amb });
  }

  function drawBoxes(g) {
    const cam = g.cam;
    const R = (b, color, a = 0.35) => b && renderer.rect(b[0] - cam.x, GROUND_Y - b[3], b[2] - b[0], b[3] - b[1], color, a);
    for (const f of g.fighters) {
      for (const b of f.hurtBoxes()) R(b, [0.2, 0.45, 1]);
      R(f.pushBox(), [0.2, 1, 0.4], 0.18);
      if (f.move && (f.state === 'attack' || f.state === 'airAttack')) {
        for (const h of f.move.hits) {
          if (f.moveT < h.t0 || f.moveT >= h.t1) continue;
          for (const bn of Array.isArray(h.box) ? h.box : [h.box]) R(f.hitBox(bn, h.grow), [1, 0.15, 0.1], 0.5);
        }
      }
      renderer.rect(f.x - cam.x - 3, GROUND_Y - f.y, 6, 1, [1, 1, 1], 1);
    }
  }
}
