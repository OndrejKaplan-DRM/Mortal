// forge_arena.js — Forge › Arena: náhled arény přes skutečný kód hry (createStage ze stage.js) kreslený do 2D plátna:
// kamera (posuvník nebo jízda), vrstvy zapnout/vypnout s faktorem paralaxy a velikostí, částice, postavy pro měřítko,
// zvuky prostředí (smyčky a občasné), paměť GPU arény. Tak jde novou arénu z továrny zkontrolovat bez zápasu.
import { GROUND_Y, STAGE_W, VIEW_H, VIEW_W } from '../config.js';
import { createStage, particleTextures } from '../stage/stage.js';
import { choice, h } from './dom.js';

/** Renderer pro createStage nad 2D plátnem (jen to, co stage používá: draw s výřezem, alfou a otočením). */
function canvasRenderer(ctx) {
  return {
    draw(t, o) {
      if (t.hidden) return;
      const w = o.w ?? o.sw ?? t.w;
      const hh = o.h ?? o.sh ?? t.h;
      ctx.globalAlpha = o.alpha ?? 1;
      if (o.angle) {
        ctx.save();
        ctx.translate(o.x + w / 2, o.y + hh / 2);
        ctx.rotate(o.angle);
        ctx.drawImage(t.img, o.sx ?? 0, o.sy ?? 0, o.sw ?? t.w, o.sh ?? t.h, -w / 2, -hh / 2, w, hh);
        ctx.restore();
      } else {
        ctx.drawImage(t.img, o.sx ?? 0, o.sy ?? 0, o.sw ?? t.w, o.sh ?? t.h, o.x, o.y, w, hh);
      }
      ctx.globalAlpha = 1;
    },
    rect(x, y, w, hh, c, a = 1) { ctx.globalAlpha = a; ctx.fillStyle = `rgb(${c.map((v) => v * 255).join(',')})`; ctx.fillRect(x, y, w, hh); ctx.globalAlpha = 1; },
  };
}

const loadImg = (src) => new Promise((ok, bad) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => bad(new Error(src)); im.src = src; });

/** Stojící postava (snímek „stance“) z indexovaného atlasu do plátna – stejné barvy jako ve hře. */
function stanceCanvas(d, pal = 0) {
  const fr = d.sprites.frames[d.sprites.anims.stance.frames[0]];
  const page = d.cpuPages?.[fr.page];
  const [rx, ry, rw, rh] = fr.rect;
  const cv = new OffscreenCanvas(rw, rh);
  if (!page) return { cv, fr };
  const rows = d.palettes[pal] || d.palettes[0];
  const img = new ImageData(rw, rh);
  for (let y = 0; y < rh; y++) {
    for (let x = 0; x < rw; x++) {
      const idx = page.data[(ry + y) * page.w + rx + x];
      if (!idx) continue;
      const o = (y * rw + x) * 4;
      img.data.set([...rows[idx].slice(0, 3), 255], o);
    }
  }
  cv.getContext('2d').putImageData(img, 0, 0);
  return { cv, fr };
}

export function arenaTab(app) {
  let id = app.stage?.id || app.arenaIds[0];
  let stage = null;
  let texs = [];
  let camX = (STAGE_W - VIEW_W) / 2;
  let auto = true;
  let figs = true;
  let raf = 0;
  const cv = h('canvas', { width: VIEW_W, height: VIEW_H, style: { width: `${VIEW_W * 2}px`, height: `${VIEW_H * 2}px` } });
  const ctx = cv.getContext('2d');
  const layerList = h('div', { class: 'list' });
  const info = h('div', { class: 'row' });
  const cam = h('input', { type: 'range', min: 0, max: STAGE_W - VIEW_W, value: camX, style: { width: '320px' },
    oninput: (e) => { camX = Number(e.target.value); auto = false; } });
  const el = h('div', {},
    h('div', { class: 'row' }, 'Arena', choice(app.arenaIds, id, (v) => { id = v; load(); }), 'camera', cam,
      h('button', { text: 'Pan ▶/❚❚', onclick: () => { auto = !auto; } }),
      h('button', { text: 'Fighters', onclick: () => { figs = !figs; } }),
      h('button', { text: '♪ Ambience', onclick: () => app.audio.ambient(stage?.def.ambient || []) }),
      h('button', { text: '■', onclick: () => app.audio.stopAmbient() })),
    h('div', { style: { display: 'flex', gap: '12px' } }, cv, h('div', { style: { minWidth: '300px' } }, info, layerList)));
  const fighters = [app.roster[0], app.roster[1 % app.roster.length]].map((f, i) => stanceCanvas(app.fighters[f], i));

  async function load() {
    const def = await (await fetch(`assets/arenas/${id}/arena.json`)).json();
    const imgs = await Promise.all(def.layers.map((L) => loadImg(`assets/arenas/${id}/${L.img}`)));
    texs = imgs.map((img) => ({ img, w: img.width, h: img.height, hidden: false }));
    const layers = def.layers.map((L, i) => ({ ...L, tex: () => texs[i], w: texs[i].w, h: texs[i].h }));
    const p = particleTextures();
    const ptex = { img: p, w: p.width, h: p.height, hidden: false };
    stage = createStage(canvasRenderer(ctx), def, layers, () => ptex);
    stage.ptex = ptex;
    describe(def, imgs);
  }

  function describe(def, imgs) {
    const mpx = imgs.reduce((s, im) => s + im.width * im.height, 0) / 1e6;
    info.replaceChildren(h('div', {}, h('b', { text: def.name || id }),
      h('small', { text: ` · ${def.layers.length} layers · ${mpx.toFixed(1)} Mpx (${(mpx * 4).toFixed(0)} MB GPU) · kill: ${def.kill || '—'}` })),
    h('small', { text: `ambient: ${(def.ambient || []).join(', ') || '—'}` }));
    const rowOf = (L, i) => h('label', { class: 'item' }, h('input', { type: 'checkbox', checked: true, onchange: (e) => { texs[i].hidden = !e.target.checked; } }),
      h('span', { style: { flex: 1 }, text: L.img }), h('small', { text: `${L.type || 'layer'} f=${L.factor ?? L.far ?? 0}${L.front ? ' front' : ''} ${texs[i].w}×${texs[i].h}` }));
    layerList.replaceChildren(...def.layers.map(rowOf),
      h('label', { class: 'item' }, h('input', { type: 'checkbox', checked: true, onchange: (e) => { stage.ptex.hidden = !e.target.checked; } }), 'particles'),
      ...(def.ambient || []).map((n) => h('div', { class: 'item', onclick: () => app.audio.play(n) }, h('span', { text: '▶' }), n)));
  }

  function drawFighters(c) {
    fighters.forEach(({ cv: im, fr }, i) => {
      const wx = STAGE_W / 2 + (i ? 70 : -70);
      const x = wx - c.x;
      ctx.save();
      if (i) { ctx.translate(x, 0); ctx.scale(-1, 1); ctx.translate(-x, 0); }
      ctx.drawImage(im, x + fr.off[0], GROUND_Y + fr.off[1]);
      ctx.restore();
    });
  }

  let t = 0;
  function frame() {
    raf = requestAnimationFrame(frame);
    if (!stage) return;
    t++;
    if (auto) { camX = (STAGE_W - VIEW_W) / 2 + Math.sin(t * 0.004) * ((STAGE_W - VIEW_W) / 2); cam.value = camX; }
    const c = { x: camX };
    stage.update();
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, VIEW_W, VIEW_H);
    stage.drawBack(c);
    if (figs) drawFighters(c);
    stage.drawFront(c);
  }
  load();
  frame();
  return { el, dispose() { cancelAnimationFrame(raf); app.audio.stopAmbient(); } };
}
