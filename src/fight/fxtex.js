// fxtex.js — textury efektů kreslené při startu (Canvas 2D): kapky a šmouhy krve s přechodem barvy, mlha z rány,
// cákance na zemi, kusy masa, zlomená kost a žebro, jiskra bloku, prach, kámen, oštěp. Jedna řada buněk 64 × 64.

import { createRng } from '../core/rng.js';

export const NAMES = ['drop0', 'drop1', 'drop2', 'drop3', 'streak0', 'streak1', 'mist0', 'mist1', 'splat0', 'splat1', 'splat2',
  'splat3', 'chunk0', 'chunk1', 'spark', 'dust', 'bone', 'rib', 'rock', 'spear'];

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
  const bloodFill = (cx, cy, r, light = '#b5160f', dark = '#420404') => {
    const gr = g.createRadialGradient(cx - r * 0.3, cy - r * 0.35, r * 0.1, cx, cy, r * 1.25);
    gr.addColorStop(0, light);
    gr.addColorStop(0.55, '#7d0906');
    gr.addColorStop(1, dark);
    return gr;
  };
  return { g, S, rng, cell, clipCell, blob, bloodFill };
}

function paintBlood(p) {
  const { g, S, rng, cell, bloodFill } = p;
  // kapky: slza s přechodem, slabý lesk, tenký tmavý okraj
  [3.5, 5.5, 8, 11].forEach((r, i) => {
    const cx = cell(`drop${i}`) + 32;
    const cy = 38;
    g.beginPath();
    g.moveTo(cx, cy - r * 2.2);
    g.bezierCurveTo(cx + r * 1.05, cy - r * 0.6, cx + r, cy + r, cx, cy + r);
    g.bezierCurveTo(cx - r, cy + r, cx - r * 1.05, cy - r * 0.6, cx, cy - r * 2.2);
    g.fillStyle = bloodFill(cx, cy, r);
    g.fill();
    g.lineWidth = 0.8;
    g.strokeStyle = 'rgba(30,0,0,0.55)';
    g.stroke();
    g.fillStyle = 'rgba(255,200,190,0.28)';
    g.beginPath();
    g.ellipse(cx - r * 0.3, cy - r * 0.05, r * 0.16, r * 0.3, -0.35, 0, Math.PI * 2);
    g.fill();
  });
  // šmouhy rychlých kapek (protažené, zužující se)
  [0, 1].forEach((v) => {
    const cx = cell(`streak${v}`) + 32;
    const len = 22 + v * 8;
    const w = 3 + v * 1.5;
    const gr = g.createLinearGradient(cx, 32 - len, cx, 32 + 6);
    gr.addColorStop(0, 'rgba(120,8,6,0)');
    gr.addColorStop(0.6, '#8a0b07');
    gr.addColorStop(1, '#5a0404');
    g.fillStyle = gr;
    g.beginPath();
    g.moveTo(cx, 32 - len);
    g.quadraticCurveTo(cx + w, 30, cx, 32 + w * 1.2);
    g.quadraticCurveTo(cx - w, 30, cx, 32 - len);
    g.fill();
  });
  // mlha z rány
  [0, 1].forEach((v) => {
    const cx = cell(`mist${v}`) + 32;
    for (let k = 0; k < 5; k++) {
      const x = cx + (rng.next() * 2 - 1) * 8;
      const y = 32 + (rng.next() * 2 - 1) * 8;
      const gr = g.createRadialGradient(x, y, 1, x, y, 14 + v * 5);
      gr.addColorStop(0, 'rgba(130,10,8,0.42)');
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
    blob(0, 0, r, 16, 0.3);
    const gr = g.createRadialGradient(-r * 0.2, -r * 0.2, 2, 0, 0, r * 1.2);
    gr.addColorStop(0, '#8e0d09');
    gr.addColorStop(0.7, '#5e0505');
    gr.addColorStop(1, '#300202');
    g.fillStyle = gr;
    g.fill();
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
    g.fillStyle = 'rgba(255,170,160,0.12)'; // vlhký lesk
    blob(-r * 0.25, -r * 0.3, r * 0.35, 9, 0.2);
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

/** Atlas textur: { cv, at } – at[jméno] = výřez pro renderer.draw. */
export function drawFxTextures() {
  const S = 64;
  const cv = new OffscreenCanvas(S * NAMES.length, S);
  const g = cv.getContext('2d');
  const at = {};
  NAMES.forEach((n, i) => { at[n] = { sx: i * S, sy: 0, sw: S, sh: S }; });
  const p = painter(g, S);
  paintBlood(p);
  paintSplats(p);
  paintFlesh(p);
  paintBones(p);
  paintMisc(p);
  return { cv, at };
}
