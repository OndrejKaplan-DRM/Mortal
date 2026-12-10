// fxtex.js — textury efektů kreslené při startu (Canvas 2D). Krev ve stylu realistického komiksu (2026-12-10):
// tvary podle skutečné kapaliny (proudy, které se trhají na kapky, korunky výstřiku, kaluže s výběžky), kresba
// jako v komiksu (tušový obrys, dva tóny s ostrým přechodem, ostrý bílý odlesk). Dál mlha z rány, kusy masa,
// zlomená kost a žebro, jiskra bloku, prach, kámen, oštěp. Jedna řada buněk 64 × 64.

import { createRng } from '../core/rng.js';

export const NAMES = ['drop0', 'drop1', 'drop2', 'drop3', 'streak0', 'streak1', 'stream0', 'stream1', 'burst0', 'burst1', 'mist0',
  'mist1', 'splat0', 'splat1', 'splat2', 'splat3', 'chunk0', 'chunk1', 'spark', 'dust', 'bone', 'rib', 'rock', 'spear', 'jug'];

/** Kreslicí pomůcky nad jednou řadou buněk. */
function painter(g, S) {
  const rng = createRng(5);
  const cell = (n) => NAMES.indexOf(n) * S;
  const clipCell = (n) => { g.save(); g.beginPath(); g.rect(cell(n), 0, S, S); g.clip(); };
  const blob = (cx, cy, r, k, jit) => {
    g.beginPath();
    for (let a = 0; a <= k; a++) {
      const t = (a / k) * Math.PI * 2;
      const rr = r * (1 + (rng.next() * 2 - 1) * jit);
      const x = cx + Math.cos(t) * rr;
      const y = cy + Math.sin(t) * rr;
      if (a === 0) g.moveTo(x, y); else g.lineTo(x, y);
    }
    g.closePath();
  };
  /** Dva tóny s ostrým přechodem (světlá karmínová / tmavý stín) jako v kolorovaném komiksu. */
  const bloodFill = (cx, cy, r) => {
    const gr = g.createRadialGradient(cx - r * 0.35, cy - r * 0.3, r * 0.1, cx + r * 0.1, cy + r * 0.15, r * 1.3);
    gr.addColorStop(0, '#d9261b');
    gr.addColorStop(0.46, '#a50f0b');
    gr.addColorStop(0.5, '#730606');
    gr.addColorStop(1, '#380101');
    return gr;
  };
  /** Vyplnit aktuální cestu krví, obtáhnout tuší. */
  const ink = (fill, w = 1.3) => {
    g.fillStyle = fill;
    g.fill();
    g.lineJoin = 'round';
    g.lineWidth = w;
    g.strokeStyle = 'rgba(16,0,0,0.92)';
    g.stroke();
  };
  const shine = (x, y, rx, ry, rot = -0.5) => {
    g.fillStyle = 'rgba(255,236,226,0.62)';
    g.beginPath();
    g.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2);
    g.fill();
  };
  return { g, S, rng, cell, clipCell, blob, bloodFill, ink, shine };
}

function paintDrops(p) {
  const { g, cell, bloodFill, ink, shine } = p;
  // kapky: slza (kulatá hlava dole, ocásek nahoře), dva tóny, tuš, ostrý odlesk
  [3.5, 5.5, 8, 11].forEach((r, i) => {
    const cx = cell(`drop${i}`) + 32;
    const cy = 38;
    g.beginPath();
    g.moveTo(cx, cy - r * 2.3);
    g.bezierCurveTo(cx + r * 1.05, cy - r * 0.6, cx + r, cy + r, cx, cy + r);
    g.bezierCurveTo(cx - r, cy + r, cx - r * 1.05, cy - r * 0.6, cx, cy - r * 2.3);
    ink(bloodFill(cx, cy, r), Math.max(1, r * 0.17));
    shine(cx - r * 0.4, cy - r * 0.02, r * 0.12, r * 0.22);
  });
  // šmouhy rychlých kapek: zužující se stopa za kapkou
  [0, 1].forEach((v) => {
    const cx = cell(`streak${v}`) + 32;
    const len = 24 + v * 8;
    const w = 3 + v * 1.5;
    g.beginPath();
    g.moveTo(cx, 34 - len);
    g.quadraticCurveTo(cx + w, 30, cx, 34 + w * 1.2);
    g.quadraticCurveTo(cx - w, 30, cx, 34 - len);
    ink(bloodFill(cx, 30, w * 1.4), 1);
  });
}

/** Proud z rány: tenká stuha se zvlněnou osou, hlava dole (vede pohyb), ocas nahoře se trhá na kapky. */
function paintStreams(p) {
  const { g, rng, cell, bloodFill, ink, blob } = p;
  [0, 1].forEach((v) => {
    const cx = cell(`stream${v}`) + 32;
    const axis = (t) => [cx + Math.sin(t * Math.PI * (1.1 + v * 0.6)) * (2 + 4 * t) * (v ? -1 : 1), 58 - t * 52];
    const width = (t) => 2.4 * (1 - t) ** 0.7 + 0.35;
    // tři úseky s mezerami: proud se rozpadá na kapky
    for (const [t0, t1] of [[0, 0.46], [0.53, 0.75], [0.81, 0.92]]) {
      const pts = [];
      for (let k = 0; k <= 10; k++) {
        const t = t0 + ((t1 - t0) * k) / 10;
        const [x, y] = axis(t);
        pts.push([x, y, width(t)]);
      }
      g.beginPath();
      pts.forEach(([x, y, w], k) => (k ? g.lineTo(x + w, y) : g.moveTo(x + w, y)));
      for (let k = pts.length - 1; k >= 0; k--) g.lineTo(pts[k][0] - pts[k][2], pts[k][1]);
      g.closePath();
      ink(bloodFill(cx, 40, 10), 0.9);
    }
    for (const t of [0.495, 0.78, 0.96]) { // kapky v mezerách
      const [x, y] = axis(t);
      blob(x + (rng.next() - 0.5) * 2, y, width(t) * 0.9 + 0.4, 7, 0.15);
      ink(bloodFill(x, y, 3), 0.8);
    }
  });
}

/** Korunka výstřiku v místě zásahu: střed, paprsky zakončené kapkou, volné kapky; vidět jen pár snímků. */
function paintBursts(p) {
  const { g, rng, cell, clipCell, bloodFill, ink, shine, blob } = p;
  [0, 1].forEach((v) => {
    const cx = cell(`burst${v}`) + 32;
    clipCell(`burst${v}`);
    const n = 10 + v * 4;
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2 + rng.next() * 0.4;
      const len = 13 + rng.next() * (12 + v * 4);
      const w = 1.6 + rng.next() * 1.8;
      const ex = cx + Math.cos(a) * len;
      const ey = 32 + Math.sin(a) * len;
      g.beginPath();
      g.moveTo(cx + Math.cos(a + 1.57) * w, 32 + Math.sin(a + 1.57) * w);
      g.lineTo(ex, ey);
      g.lineTo(cx + Math.cos(a - 1.57) * w, 32 + Math.sin(a - 1.57) * w);
      g.closePath();
      ink(bloodFill(cx, 32, len), 1);
      g.beginPath();
      g.arc(ex, ey, w * 0.9 + 0.6, 0, Math.PI * 2);
      ink(bloodFill(ex, ey, 3), 0.9);
    }
    blob(cx, 32, 7 + v * 2, 12, 0.28);
    ink(bloodFill(cx, 32, 9), 1.3);
    shine(cx - 3, 29, 1.6, 2.6);
    for (let d = 0; d < 6; d++) {
      const a = rng.next() * Math.PI * 2;
      const r = 20 + rng.next() * 9;
      blob(cx + Math.cos(a) * r, 32 + Math.sin(a) * r, 1 + rng.next() * 1.4, 7, 0.2);
      ink(bloodFill(cx, 32, 30), 0.8);
    }
    g.restore();
  });
}

function paintMist(p) {
  const { g, S, rng, cell } = p;
  [0, 1].forEach((v) => {
    const cx = cell(`mist${v}`) + 32;
    for (let k = 0; k < 5; k++) {
      const x = cx + (rng.next() * 2 - 1) * 8;
      const y = 32 + (rng.next() * 2 - 1) * 8;
      const gr = g.createRadialGradient(x, y, 1, x, y, 14 + v * 5);
      gr.addColorStop(0, 'rgba(130,10,8,0.38)');
      gr.addColorStop(1, 'rgba(90,4,4,0)');
      g.fillStyle = gr;
      g.fillRect(cell(`mist${v}`), 0, S, S);
    }
  });
}

function paintSplats(p) {
  const { g, rng, cell, clipCell, blob } = p;
  // cákance na zemi: nepravidelná kaluž, tmavší okraj, satelity a výstřiky (zploštělé perspektivou)
  [0, 1, 2, 3].forEach((v) => {
    const cx = cell(`splat${v}`) + 32;
    clipCell(`splat${v}`);
    g.translate(cx, 40);
    g.scale(1, 0.38);
    const r = 10 + v * 3;
    for (let k = 0; k < 9; k++) { // výběžky kaluže (komiksová „hvězda“, zploštělá perspektivou)
      const a = rng.next() * Math.PI * 2;
      g.beginPath();
      g.moveTo(Math.cos(a + 0.25) * r * 0.7, Math.sin(a + 0.25) * r * 0.7);
      g.lineTo(Math.cos(a) * r * (1.35 + rng.next() * 0.35), Math.sin(a) * r * (1.35 + rng.next() * 0.35));
      g.lineTo(Math.cos(a - 0.25) * r * 0.7, Math.sin(a - 0.25) * r * 0.7);
      g.fillStyle = '#5e0505';
      g.fill();
    }
    blob(0, 0, r, 16, 0.3);
    const gr = g.createRadialGradient(-r * 0.2, -r * 0.2, 2, 0, 0, r * 1.2);
    gr.addColorStop(0, '#9a110c');
    gr.addColorStop(0.55, '#6e0707');
    gr.addColorStop(0.6, '#4c0303');
    gr.addColorStop(1, '#2a0101');
    g.fillStyle = gr;
    g.fill();
    g.lineWidth = 2.2; // tuš (po zploštění 0,8 px svisle)
    g.strokeStyle = 'rgba(14,0,0,0.85)';
    g.stroke();
    for (let d = 0; d < 7 + v * 2; d++) { // satelitní kapky a výstřiky
      const a = rng.next() * Math.PI * 2;
      const dist = r * (1.1 + rng.next() * 0.5);
      const rr = 1.2 + rng.next() * 2.6;
      g.fillStyle = rng.next() < 0.5 ? '#6a0606' : '#4a0303';
      blob(Math.cos(a) * dist, Math.sin(a) * dist, rr, 7, 0.25);
      g.fill();
      if (rng.next() < 0.4) {
        g.strokeStyle = '#5a0404';
        g.lineWidth = 1.4;
        g.beginPath();
        g.moveTo(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.8);
        g.lineTo(Math.cos(a) * dist, Math.sin(a) * dist);
        g.stroke();
      }
    }
    g.fillStyle = 'rgba(255,225,215,0.35)'; // vlhký lesk
    blob(-r * 0.3, -r * 0.35, r * 0.28, 9, 0.2);
    g.fill();
    g.restore();
  });
}

function paintFlesh(p) {
  const { g, cell, clipCell, blob } = p;
  // kusy masa: nepravidelné, zploštělé, tmavé, s pruhem tuku a vlhkým leskem
  [0, 1].forEach((v) => {
    const cx = cell(`chunk${v}`) + 32;
    const r = 9 + v * 3;
    clipCell(`chunk${v}`);
    g.translate(cx, 32);
    g.rotate(v ? 0.5 : -0.3);
    g.scale(1.4, 0.78);
    blob(0, 0, r, 14, 0.42);
    const gr = g.createRadialGradient(-r * 0.3, -r * 0.35, 1, 0, 0, r * 1.25);
    gr.addColorStop(0, '#80231d');
    gr.addColorStop(0.55, '#4e0807');
    gr.addColorStop(1, '#1e0202');
    g.fillStyle = gr;
    g.fill();
    g.strokeStyle = 'rgba(20,0,0,0.6)';
    g.lineWidth = 1;
    g.stroke();
    g.strokeStyle = 'rgba(200,150,128,0.5)'; // tuk / šlacha
    g.lineWidth = 1.6;
    g.beginPath();
    g.moveTo(-r * 0.6, r * 0.15);
    g.quadraticCurveTo(0, -r * 0.2, r * 0.55, r * 0.25);
    g.stroke();
    g.strokeStyle = 'rgba(15,0,0,0.55)'; // záhyby
    g.lineWidth = 0.9;
    g.beginPath();
    g.moveTo(-r * 0.2, -r * 0.6);
    g.lineTo(r * 0.1, -r * 0.1);
    g.moveTo(r * 0.3, r * 0.5);
    g.lineTo(r * 0.6, r * 0.1);
    g.stroke();
    g.fillStyle = 'rgba(255,210,200,0.14)';
    blob(-r * 0.35, -r * 0.4, r * 0.2, 6, 0.2);
    g.fill();
    g.restore();
  });
}

function paintBones(p) {
  const { g, cell, clipCell, blob } = p;
  // kost: zlomená dlouhá kost (hlavice s kondyly, roztříštěný konec s dření), stínovaná, krvavé skvrny
  clipCell('bone');
  g.translate(cell('bone') + 32, 32);
  g.rotate(-0.45);
  const bg = g.createLinearGradient(0, -7, 0, 7);
  bg.addColorStop(0, '#ece2cf');
  bg.addColorStop(0.6, '#c9b796');
  bg.addColorStop(1, '#8f7d61');
  g.fillStyle = bg;
  g.strokeStyle = 'rgba(60,40,28,0.75)';
  g.lineWidth = 1;
  g.beginPath();
  g.moveTo(-14, -3.2);
  g.quadraticCurveTo(0, -1.8, 11, -2.6); // dřík mírně prohnutý
  g.lineTo(13, -4); g.lineTo(14.5, -1.5); g.lineTo(16.5, -2.8); g.lineTo(15.5, 0.5); g.lineTo(17, 2.2); g.lineTo(12, 2.8); // zlom
  g.quadraticCurveTo(0, 2.2, -14, 3.2);
  g.bezierCurveTo(-18, 7.5, -25, 6, -24, 1.5); // kondyly
  g.bezierCurveTo(-26, -1, -23, -7, -18.5, -6.5);
  g.bezierCurveTo(-17, -6, -15, -4.5, -14, -3.2);
  g.closePath();
  g.fill();
  g.stroke();
  g.fillStyle = '#6a0807'; // dřeň ve zlomu
  g.beginPath();
  g.ellipse(14.3, 0.2, 1.4, 2.2, 0, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = 'rgba(110,8,6,0.7)';
  blob(9, 1, 3.2, 7, 0.4);
  g.fill();
  blob(-19, 2, 2.6, 7, 0.4);
  g.fill();
  g.restore();
  // žebro: tenký zahnutý oblouk
  clipCell('rib');
  g.translate(cell('rib') + 32, 40);
  g.strokeStyle = '#5a4634';
  g.lineCap = 'round';
  g.lineWidth = 5.5;
  g.beginPath();
  g.arc(0, 14, 24, Math.PI * 1.12, Math.PI * 1.88);
  g.stroke();
  g.strokeStyle = '#d9ccb2';
  g.lineWidth = 3.6;
  g.stroke();
  g.strokeStyle = 'rgba(120,10,8,0.8)';
  g.lineWidth = 3.8;
  g.beginPath();
  g.arc(0, 14, 24, Math.PI * 1.7, Math.PI * 1.86);
  g.stroke();
  g.restore();
}

function paintMisc(p) {
  const { g, S, cell, blob } = p;
  // jiskra bloku
  g.save();
  g.translate(cell('spark') + 32, 32);
  const sg = g.createRadialGradient(0, 0, 1, 0, 0, 18);
  sg.addColorStop(0, 'rgba(255,250,220,1)');
  sg.addColorStop(0.35, 'rgba(255,190,80,0.85)');
  sg.addColorStop(1, 'rgba(255,120,20,0)');
  g.fillStyle = sg;
  g.beginPath();
  for (let a = 0; a <= 16; a++) {
    const t = (a / 16) * Math.PI * 2;
    const rr = a % 2 ? 4 : 17;
    g.lineTo(Math.cos(t) * rr, Math.sin(t) * rr);
  }
  g.closePath();
  g.fill();
  g.restore();
  // prach
  const grd = g.createRadialGradient(cell('dust') + 32, 32, 2, cell('dust') + 32, 32, 26);
  grd.addColorStop(0, 'rgba(200,190,170,0.9)');
  grd.addColorStop(1, 'rgba(200,190,170,0)');
  g.fillStyle = grd;
  g.fillRect(cell('dust'), 0, S, S);
  // kámen
  g.save();
  g.translate(cell('rock') + 32, 32);
  blob(0, 0, 14, 9, 0.28);
  g.fillStyle = '#7d7468';
  g.fill();
  g.lineWidth = 2.5;
  g.strokeStyle = '#2a251f';
  g.stroke();
  g.fillStyle = '#a59b8c';
  blob(-4, -4, 5, 7, 0.3);
  g.fill();
  g.restore();
  // oštěp (vodorovně, hrot vpravo)
  g.save();
  g.translate(cell('spear'), 32);
  g.fillStyle = '#7a5530';
  g.fillRect(2, -1.5, 46, 3);
  g.fillStyle = '#cfd6dc';
  g.strokeStyle = '#3c4248';
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(48, -5);
  g.lineTo(62, 0);
  g.lineTo(48, 5);
  g.closePath();
  g.fill();
  g.stroke();
  g.restore();
}

/** Hliněný džbán (střela Dziche): baňaté tělo, hrdlo, ucho, glazura s odleskem, tuš. */
function paintJug(p) {
  const { g, cell, clipCell } = p;
  clipCell('jug');
  g.translate(cell('jug') + 32, 34);
  g.lineWidth = 2;
  g.strokeStyle = '#1a0f08';
  g.beginPath(); // ucho
  g.ellipse(13, -6, 7, 10, 0, -1.2, 1.9);
  g.lineWidth = 3.5;
  g.stroke();
  const gr = g.createRadialGradient(-6, -4, 2, 0, 2, 22);
  gr.addColorStop(0, '#d48a4a');
  gr.addColorStop(0.5, '#9a5228');
  gr.addColorStop(0.53, '#7a3d1c');
  gr.addColorStop(1, '#3d1c0c');
  g.beginPath();
  g.moveTo(-5, -20);
  g.lineTo(5, -20);
  g.quadraticCurveTo(6, -13, 12, -8);
  g.quadraticCurveTo(20, 2, 13, 16);
  g.quadraticCurveTo(0, 22, -13, 16);
  g.quadraticCurveTo(-20, 2, -12, -8);
  g.quadraticCurveTo(-6, -13, -5, -20);
  g.closePath();
  g.fillStyle = gr;
  g.fill();
  g.lineWidth = 1.6;
  g.stroke();
  g.fillStyle = '#5a2c12'; // okraj hrdla
  g.fillRect(-6.5, -23, 13, 4);
  g.strokeRect(-6.5, -23, 13, 4);
  g.strokeStyle = 'rgba(240,210,170,0.5)'; // pruh zdobení
  g.lineWidth = 1.2;
  g.beginPath();
  g.ellipse(0, 0, 15.5, 4, 0, 0.2, Math.PI - 0.2);
  g.stroke();
  g.fillStyle = 'rgba(255,240,220,0.7)';
  g.beginPath();
  g.ellipse(-7, -5, 2, 4.5, -0.4, 0, Math.PI * 2);
  g.fill();
  g.restore();
}

/** Atlas textur: { cv, at } – at[jméno] = výřez pro renderer.draw. */
export function drawFxTextures() {
  const S = 64;
  const cv = new OffscreenCanvas(S * NAMES.length, S);
  const g = cv.getContext('2d');
  const at = {};
  NAMES.forEach((n, i) => { at[n] = { sx: i * S, sy: 0, sw: S, sh: S }; });
  const p = painter(g, S);
  paintDrops(p);
  paintStreams(p);
  paintBursts(p);
  paintMist(p);
  paintSplats(p);
  paintFlesh(p);
  paintBones(p);
  paintMisc(p);
  paintJug(p);
  return { cv, at };
}
