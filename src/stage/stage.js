// stage.js — aréna: až 10 vrstev s paralaxou, tekoucí voda (posun výřezu), větve ve větru (kmitání po pruzích),
// perspektivní podlaha (posun po řádcích jako MK2), počasí (sníh, listí, jiskry z ohně) v hloubce vrstev, poryvy větru.
// Pohyblivé části vrstvy (zdroj pod hlavním obrázkem, srcH = výška hlavní části):
//   flow  [{rect, src, speed, alpha}]  posun výřezu (voda; záporná rychlost = nahoru)
//   glow  [{rect, src, base, amp, freq, phase}]  blikající záře (alfa z dvou sinusů)
//   anim  [{rect, src: [[sx, sy], ...], ticks}]  snímková animace (plameny)
//   pulse {base, amp, freq}  dýchání alfy celé vrstvy (mlha)

import { GROUND_Y, STAGE_W, VIEW_H, VIEW_W } from '../config.js';
import { createRng } from '../core/rng.js';

const STRIPS = 12;
const TAU = Math.PI * 2;

export function particleTextures() {
  const S = 16;
  const cv = new OffscreenCanvas(S * 7, S);
  const g = cv.getContext('2d');
  // vločky (3 velikosti)
  [2, 3.2, 4.5].forEach((r, i) => {
    const grd = g.createRadialGradient(i * S + 8, 8, 0, i * S + 8, 8, r + 1);
    grd.addColorStop(0, 'rgba(255,255,255,1)');
    grd.addColorStop(0.6, 'rgba(240,248,255,0.85)');
    grd.addColorStop(1, 'rgba(230,240,255,0)');
    g.fillStyle = grd;
    g.fillRect(i * S, 0, S, S);
  });
  // listy (podzimní barvy)
  ['#c8701c', '#a33b12', '#d9a227'].forEach((c, i) => {
    g.save();
    g.translate((3 + i) * S + 8, 8);
    g.fillStyle = c;
    g.strokeStyle = 'rgba(40,20,5,0.9)';
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(-6, 0);
    g.quadraticCurveTo(0, -5, 6, 0);
    g.quadraticCurveTo(0, 5, -6, 0);
    g.fill();
    g.stroke();
    g.restore();
  });
  // jiskra / žhavý popel (stoupá z lávy a ohňů)
  const eg = g.createRadialGradient(6 * S + 8, 8, 0, 6 * S + 8, 8, 6);
  eg.addColorStop(0, 'rgba(255,240,170,1)');
  eg.addColorStop(0.35, 'rgba(255,150,40,0.95)');
  eg.addColorStop(1, 'rgba(255,60,0,0)');
  g.fillStyle = eg;
  g.fillRect(6 * S, 0, S, S);
  return cv;
}

export async function loadStage(renderer, base, id, fetchJSON, loadImage) {
  const def = await fetchJSON(`${base}/arenas/${id}/arena.json`);
  const imgs = await Promise.all(def.layers.map((L) => loadImage(`${base}/arenas/${id}/${L.img}`)));
  const keys = [];
  const layers = def.layers.map((L, i) => {
    const img = imgs[i];
    keys.push(`arena:${id}:${i}`);
    return { ...L, tex: renderer.rgbaTexture(keys[i], img, img.width, img.height, { repeat: !!L.repeat }), w: img.width, h: img.height };
  });
  const pcv = particleTextures();
  keys.push(`arena:${id}:particles`);
  const ptex = renderer.rgbaTexture(keys[keys.length - 1], pcv, pcv.width, pcv.height);
  const stage = createStage(renderer, def, layers, ptex);
  stage.id = id;
  stage.texels = imgs.reduce((s, im) => s + im.width * im.height, 0);
  stage.dispose = () => { for (const k of keys) renderer.release(k); }; // aréna se uvolní z GPU, když už není potřeba
  return stage;
}

export function createStage(renderer, def, layers, ptex) {
  const rng = createRng(77);
  const parts = [];
  let t = 0;
  let wind = 0;
  for (const P of def.particles || []) {
    for (let i = 0; i < P.count; i++) {
      parts.push({ kind: P.kind, d: P.depth[0] + rng.next() * (P.depth[1] - P.depth[0]), x: rng.next() * (VIEW_W + STAGE_W), y: rng.next() * VIEW_H,
        v: P.speed ? P.speed[0] + rng.next() * (P.speed[1] - P.speed[0]) : 0.6 + rng.next() * 0.8, ph: rng.next() * TAU, rot: rng.next() * TAU,
        type: P.kind === 'snow' ? rng.int(0, 2) : P.kind === 'ember' ? 6 : 3 + rng.int(0, 2), wind: P.wind || [0, 0],
        tint: P.color ? [P.color[0], P.color[1], P.color[2], 0.8] : null }); // barva jisker (kyselina, písek, prach)
    }
  }

  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);

  function drawParts(L, tex, x, y) {
    for (const fl of L.flow || []) { // tekoucí voda: výřez posouvaný s přetočením (záporná rychlost = nahoru)
      const [fx, fy, fw, fh] = fl.rect;
      const off = Math.floor((((t * fl.speed) % fh) + fh) % fh);
      const src = fl.src || [fx, fy];
      renderer.draw(tex, { x: x + fx, y: y + fy + off, sx: src[0], sy: src[1], sw: fw, sh: fh - off, alpha: fl.alpha ?? 1 });
      if (off > 0) renderer.draw(tex, { x: x + fx, y: y + fy, sx: src[0], sy: src[1] + fh - off, sw: fw, sh: off, alpha: fl.alpha ?? 1 });
    }
    for (const g of L.glow || []) { // blikající záře (oheň, okna)
      const ph = g.phase || 0;
      const a = g.base + g.amp * (Math.sin(t * g.freq + ph) * 0.6 + Math.sin(t * g.freq * 2.37 + ph * 1.7) * 0.4);
      renderer.draw(tex, { x: x + g.rect[0], y: y + g.rect[1], sx: g.src[0], sy: g.src[1], sw: g.rect[2], sh: g.rect[3], alpha: clamp01(a) });
    }
    for (const an of L.anim || []) { // snímková animace (plameny)
      const s = an.src[Math.floor((t + (an.phase || 0)) / an.ticks) % an.src.length];
      renderer.draw(tex, { x: x + an.rect[0], y: y + an.rect[1], sx: s[0], sy: s[1], sw: an.rect[2], sh: an.rect[3] });
    }
  }

  function drawLayer(L, cam) {
    const tex = L.tex();
    const f = L.factor ?? 0;
    const sh = L.srcH || L.h;
    const sx = L.repeat ? ((cam.x * f + (L.scroll ? L.scroll[0] * t : 0)) % L.w + L.w) % L.w : 0;
    const x = L.repeat ? 0 : -cam.x * f + (L.x || 0);
    const y = L.y || 0;
    const la = L.pulse ? clamp01(L.pulse.base + L.pulse.amp * Math.sin(t * L.pulse.freq + (L.pulse.phase || 0))) : 1;
    if (L.repeat) { // dlaždice vodorovně (mraky, řeka)
      let dx = -sx;
      while (dx < VIEW_W) {
        renderer.draw(tex, { x: dx, y, sx: 0, sy: 0, sw: L.w, sh, alpha: la });
        dx += L.w;
      }
      return;
    }
    if (L.sway) { // kmitání ve větru: horní pruhy víc
      const [r0, r1] = L.sway.rows || [0, sh];
      const n = STRIPS;
      const h = (r1 - r0) / n;
      if (r0 > 0) renderer.draw(tex, { x, y, sx: 0, sy: 0, sw: L.w, sh: r0, alpha: la });
      for (let i = 0; i < n; i++) {
        const k = 1 - i / n;
        const off = Math.sin(t * L.sway.freq + i * 0.35) * L.sway.amp * k * (0.6 + wind * 0.8);
        renderer.draw(tex, { x: x + off, y: y + r0 + i * h, sx: 0, sy: r0 + i * h, sw: L.w, sh: h + 0.5, alpha: la });
      }
      if (r1 < sh) renderer.draw(tex, { x, y: y + r1, sx: 0, sy: r1, sw: L.w, sh: sh - r1, alpha: la });
    } else {
      renderer.draw(tex, { x, y, sx: 0, sy: 0, sw: L.w, sh, alpha: la });
    }
    drawParts(L, tex, x, y);
  }

  function drawFloor(L, cam) {
    const tex = L.tex();
    const top = L.y;
    const rows = VIEW_H - top;
    const n = Math.max(8, Math.floor(rows / 3));
    for (let i = 0; i < n; i++) {
      const r0 = Math.floor((i * rows) / n);
      const r1 = Math.floor(((i + 1) * rows) / n);
      const u = (r0 + r1) / 2 / rows;
      const f = L.far + (L.near - L.far) * u;
      const center = (STAGE_W - VIEW_W) / 2;
      const sx = (L.w - VIEW_W) / 2 + (cam.x - center) * f;
      renderer.draw(tex, { x: 0, y: top + r0, sx: Math.max(0, Math.min(L.w - VIEW_W, sx)), sy: r0, sw: VIEW_W, sh: r1 - r0 });
    }
  }

  function drawParticles(cam, front) {
    const tex = ptex();
    for (const p of parts) {
      if ((p.d >= 1) !== front) continue;
      const x = ((p.x - cam.x * p.d) % (VIEW_W + 40) + VIEW_W + 40) % (VIEW_W + 40) - 20;
      const snow = p.kind === 'snow';
      const ember = p.kind === 'ember';
      const s = snow ? 0.28 + p.d * 0.32 : ember ? 0.22 + p.d * 0.25 : 0.5 + p.d * 0.6; // vločky menší, vzdálené průsvitnější
      const alpha = snow ? 0.45 + 0.4 * Math.min(1, p.d) : ember ? 0.35 + 0.65 * Math.abs(Math.sin(t * 0.09 + p.ph * 3)) : 1;
      renderer.draw(tex, { x, y: p.y, sx: p.type * 16, sy: 0, sw: 16, sh: 16, w: 16 * s, h: 16 * s, angle: snow || ember ? 0 : p.rot, alpha,
        tint: p.tint || undefined });
    }
  }

  return {
    def,
    layers,
    update() {
      t++;
      // poryvy větru: pomalá vlna + náhodné poryvy (deterministicky)
      wind = 0.5 + 0.35 * Math.sin(t * 0.004) + 0.25 * Math.sin(t * 0.017 + 1.3);
      for (const p of parts) {
        if (p.kind === 'snow') {
          p.y += p.v * (0.6 + p.d * 0.5);
          p.x += Math.sin(t * 0.02 + p.ph) * 0.3 + p.wind[0] * wind;
        } else if (p.kind === 'ember') { // stoupá a kličkuje v tahu horkého vzduchu
          p.y -= p.v * (0.5 + p.d * 0.4);
          p.x += Math.sin(t * 0.03 + p.ph) * 0.45 + p.wind[0];
          if (p.y < -10) { p.y = VIEW_H + 10; p.x = rng.next() * (VIEW_W + STAGE_W); }
        } else {
          p.y += p.v * 0.6 + Math.sin(t * 0.05 + p.ph) * 0.4;
          p.x += (p.wind[0] * (0.6 + wind * 1.6)) * (0.5 + p.d);
          p.rot += 0.05 + wind * 0.08;
        }
        if (p.y > VIEW_H + 10) { p.y = -10; p.x = rng.next() * (VIEW_W + STAGE_W); }
      }
    },
    drawBack(cam) {
      for (const L of layers) {
        if (L.front) continue;
        if (L.type === 'floor') drawFloor(L, cam); else drawLayer(L, cam);
      }
      drawParticles(cam, false);
    },
    drawFront(cam) {
      for (const L of layers) if (L.front) drawLayer(L, cam);
      drawParticles(cam, true);
    },
    get wind() { return wind; },
    groundY: GROUND_Y,
  };
}
