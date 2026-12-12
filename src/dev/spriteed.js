// spriteed.js — vnořený editor spritů: animace, snímky, cibulová slupka, palety, úprava boxů a časování, export JSON.
// Klávesy v okně: ←/→ snímek, mezerník přehrát, šipky + Alt posun boxu (Shift ×5), Ctrl+šipky velikost, +/− délka snímku.

import { ensureCss, h, panelKeys } from './dom.js';

const COLORS = { hurt: '#5a96ff', hit: '#ff4a3a', push: '#4fe07a' };

export function openSpriteEditor(app) {
  ensureCss();
  const ids = app.roster;
  let fid = ids[0];
  let animName = 'stance';
  let k = 0;
  let pal = 0;
  let playing = false;
  let onion = true;
  let selBox = null; // ['hurt'|'hit'|'push', name]
  const Z = 3;
  const W = 260;
  const HH = 250;
  const cv = h('canvas', { width: W * Z, height: HH * Z, style: { width: `${W * Z}px`, height: `${HH * Z}px` } });
  const g = cv.getContext('2d');
  const info = h('div', { class: 'row' });
  const animSel = h('select', { onchange: (e) => { animName = e.target.value; k = 0; draw(); } });
  const figSel = h('select', { onchange: (e) => { fid = e.target.value; fillAnims(); k = 0; draw(); } }, ids.map((i) => h('option', { value: i, text: i })));
  const palSel = h('select', { onchange: (e) => { pal = Number(e.target.value); draw(); } }, [0, 1, 2, 3].map((i) => h('option', { value: i, text: `palette ${i}` })));
  const boxList = h('div', { class: 'list', style: { maxHeight: '220px' } });
  const panel = h('div', { class: 'mdev', style: { left: '12px', top: '12px' }, tabindex: '0' },
    h('header', {}, h('b', { text: 'Sprite editor' }), figSel, animSel, palSel,
      h('button', { text: 'Onion skin', onclick: () => { onion = !onion; draw(); } }),
      h('button', { text: '▶/❚❚', onclick: () => { playing = !playing; } }),
      h('button', { text: 'Save sprites.json', onclick: save }),
      h('button', { text: '✕', onclick: close })),
    h('div', { style: { display: 'flex' } }, cv, h('div', { style: { width: '220px' } }, info, boxList)));
  document.body.append(panel);
  panel.focus();
  panelKeys(panel, { '*': (e) => (KEYS[e.key] ? KEYS[e.key](e) : false) }); // KEYS níž (čte se až při stisku)
  let timer = setInterval(() => { if (playing) { next(1); } }, 1000 / 15);

  function data() { return app.fighters[fid]; }
  function anim() { return data().sprites.anims[animName]; }
  function fillAnims() {
    animSel.replaceChildren(...Object.keys(data().sprites.anims).map((a) => h('option', { value: a, text: a, selected: a === animName })));
    if (!data().sprites.anims[animName]) animName = 'stance';
  }

  function blit(fr, alpha) {
    const d = data();
    const page = d.cpuPages?.[fr.page];
    if (!page) return;
    const rows = d.palettes[pal] || d.palettes[0];
    const [rx, ry, rw, rh] = fr.rect;
    const img = g.createImageData(rw, rh);
    for (let y = 0; y < rh; y++) {
      for (let x = 0; x < rw; x++) {
        const idx = page.data[(ry + y) * page.w + rx + x];
        if (!idx) continue;
        const c = rows[idx];
        const o = (y * rw + x) * 4;
        img.data[o] = c[0]; img.data[o + 1] = c[1]; img.data[o + 2] = c[2]; img.data[o + 3] = 255 * alpha;
      }
    }
    const tmp = new OffscreenCanvas(rw, rh);
    tmp.getContext('2d').putImageData(img, 0, 0);
    g.imageSmoothingEnabled = false;
    const ax = W / 2;
    const ay = HH - 14;
    g.drawImage(tmp, (ax + fr.off[0]) * Z, (ay + fr.off[1]) * Z, rw * Z, rh * Z);
  }

  function draw() {
    const a = anim();
    const fr = data().sprites.frames[a.frames[k]];
    g.clearRect(0, 0, cv.width, cv.height);
    g.fillStyle = '#2c3340';
    g.fillRect(0, (HH - 14) * Z, cv.width, 2);
    if (onion && k > 0) blit(data().sprites.frames[a.frames[k - 1]], 0.3);
    blit(fr, 1);
    const ax = W / 2;
    const ay = HH - 14;
    const R = (b, col, sel) => {
      g.strokeStyle = col;
      g.lineWidth = sel ? 3 : 1;
      g.strokeRect((ax + b[0]) * Z, (ay - b[3]) * Z, (b[2] - b[0]) * Z, (b[3] - b[1]) * Z);
    };
    for (const [n, b] of Object.entries(fr.hurt)) R(b, COLORS.hurt, selBox?.[0] === 'hurt' && selBox[1] === n);
    for (const [n, b] of Object.entries(fr.hit)) if (selBox?.[1] === n || n === a.peakBox) R(b, COLORS.hit, selBox?.[0] === 'hit' && selBox[1] === n);
    R(fr.push, COLORS.push, selBox?.[0] === 'push');
    info.replaceChildren(h('div', {}, `${animName} ${k + 1}/${a.frames.length} · duration ${a.ticks[k]} ticks${k === a.peak ? ' · PEAK' : ''}`));
    boxList.replaceChildren(
      ...Object.keys(fr.hurt).map((n) => item('hurt', n)), ...Object.keys(fr.hit).map((n) => item('hit', n)), item('push', 'push'),
      h('div', { class: 'row' }, h('button', { text: 'Nastavit vrchol', onclick: () => { a.peak = k; draw(); } }),
        h('button', { text: 'Vrchol = tento box', onclick: () => { if (selBox?.[0] === 'hit') { a.peakBox = selBox[1]; draw(); } } })),
      h('small', {}, '←/→ frame · Alt+arrows move · Ctrl+arrows resize · +/− duration'));
  }

  function item(kind, name) {
    const sel = selBox && selBox[0] === kind && selBox[1] === name;
    return h('div', { class: `item${sel ? ' sel' : ''}`, onclick: () => { selBox = [kind, name]; draw(); } }, h('span', { style: { color: COLORS[kind] }, text: '■' }), `${kind}.${name}`);
  }

  function boxRef() {
    if (!selBox) return null;
    const fr = data().sprites.frames[anim().frames[k]];
    return selBox[0] === 'push' ? fr.push : fr[selBox[0]][selBox[1]];
  }

  function next(d) {
    const n = anim().frames.length;
    k = (k + d + n) % n;
    draw();
  }

  /** Šipka s Alt posune box, s Ctrl změní jeho velikost (Shift = po 5 px); bez modifikátoru listuje snímky. */
  function arrow(dir, e) {
    const b = boxRef();
    if (!b || !(e.altKey || e.ctrlKey)) return false;
    const step = e.shiftKey ? 5 : 1;
    if (e.altKey) { b[0] += dir[0] * step; b[2] += dir[0] * step; b[1] += dir[1] * step; b[3] += dir[1] * step; } else { b[2] += dir[0] * step; b[3] += dir[1] * step; }
    draw();
    return true;
  }
  const KEYS = {
    ArrowRight: (e) => { if (!arrow([1, 0], e)) next(1); },
    ArrowLeft: (e) => { if (!arrow([-1, 0], e)) next(-1); },
    ArrowUp: (e) => arrow([0, 1], e),
    ArrowDown: (e) => arrow([0, -1], e),
    ' ': () => { playing = !playing; },
    '+': () => { anim().ticks[k]++; draw(); },
    '-': () => { anim().ticks[k] = Math.max(1, anim().ticks[k] - 1); draw(); },
    Escape: () => close(),
  };

  function save() {
    const blob = new Blob([JSON.stringify(data().sprites)], { type: 'application/json' });
    const a = h('a', { href: URL.createObjectURL(blob), download: `${fid}-sprites.json` });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function close() {
    clearInterval(timer);
    timer = 0;
    panel.remove();
  }

  fillAnims();
  draw();
  return { close };
}
