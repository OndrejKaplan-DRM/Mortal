// font.js — bitmapové písmo: glyfy vykreslené do atlasu při startu (Canvas 2D), kreslení dávkou jako sprity.
// Obrys a stín jsou zapečené v atlasu, barva textu se tónuje v shaderu.

export const CHARS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~' +
  'ÁČĎÉĚÍŇÓŘŠŤÚŮÝŽáčďéěíňóřšťúůýžÄÖÜäöüß–—„“…×·°‹›';

export function createFont(renderer, key, { family = 'sans-serif', size = 16, weight = 700, outline = 2, shadow = 1, letterSpacing = 0 } = {}) {
  const pad = outline + shadow + 2;
  const probe = new OffscreenCanvas(8, 8).getContext('2d');
  const css = `${weight} ${size}px ${family}`;
  probe.font = css;
  const metrics = [];
  let ascent = 0;
  let descent = 0;
  for (const ch of CHARS) {
    const m = probe.measureText(ch);
    ascent = Math.max(ascent, Math.ceil(m.actualBoundingBoxAscent || size * 0.8));
    descent = Math.max(descent, Math.ceil(m.actualBoundingBoxDescent || size * 0.2));
    metrics.push({ ch, adv: Math.ceil(m.width) + letterSpacing });
  }
  const cellH = ascent + descent + pad * 2;
  const cols = 16;
  const cellW = Math.max(...metrics.map((m) => m.adv)) + pad * 2;
  const rows = Math.ceil(metrics.length / cols);
  const gapY = Math.ceil(size * 0.6); // mezera mezi řádky atlasu: přesahy diakritiky nepadnou do sousední buňky
  const gapX = Math.ceil(size * 0.3);
  const cv = new OffscreenCanvas((cellW + gapX) * cols, (cellH + gapY) * rows);
  const g = cv.getContext('2d');
  g.font = css;
  g.textBaseline = 'alphabetic';
  g.lineJoin = 'round';
  const glyphs = new Map();
  metrics.forEach((m, i) => {
    const cx = (i % cols) * (cellW + gapX) + pad;
    const cy = Math.floor(i / cols) * (cellH + gapY) + pad + ascent + Math.floor(gapY / 2);
    if (shadow) {
      g.fillStyle = 'rgba(0,0,0,0.85)';
      if (outline) { g.lineWidth = outline * 2; g.strokeStyle = 'rgba(0,0,0,0.85)'; g.strokeText(m.ch, cx + shadow, cy + shadow); }
      g.fillText(m.ch, cx + shadow, cy + shadow);
    }
    if (outline) { g.lineWidth = outline * 2; g.strokeStyle = '#000'; g.strokeText(m.ch, cx, cy); }
    g.fillStyle = '#fff';
    g.fillText(m.ch, cx, cy);
    glyphs.set(m.ch, { sx: cx - pad, sy: cy - ascent - pad, adv: m.adv });
  });
  const getTex = renderer.rgbaTexture(`font:${key}`, cv, cv.width, cv.height);

  function measure(text) {
    let w = 0;
    for (const ch of text) w += (glyphs.get(ch) || glyphs.get('?')).adv;
    return w;
  }

  /** Text: x, y = levý horní roh řádku (nebo podle align: 'center' | 'right'); color [r,g,b] 0–1. */
  function draw(text, x, y, { align = 'left', color = [1, 1, 1], alpha = 1, scale = 1 } = {}) {
    const t = getTex();
    let cx = align === 'center' ? x - (measure(text) * scale) / 2 : align === 'right' ? x - measure(text) * scale : x;
    for (const ch of String(text)) {
      const gl = glyphs.get(ch) || glyphs.get('?');
      renderer.draw(t, { x: cx - pad * scale, y: y - pad * scale, w: cellW * scale, h: cellH * scale, sx: gl.sx, sy: gl.sy, sw: cellW, sh: cellH,
        tint: [color[0], color[1], color[2], -1], alpha, noShake: true });
      cx += gl.adv * scale;
    }
  }
  return { draw, measure, lineHeight: ascent + descent, size };
}

/** Načte písmo ze souboru (woff2) do dokumentu; když selže, hra jede s náhradním písmem. */
export const RANGES = {
  latin: 'U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+20AC, U+2122, U+2212, U+FEFF, U+FFFD',
  latinExt: 'U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1E9F, U+2020, U+20A0-20AB, U+2113, U+2C60-2C7F, U+A720-A7FF',
};

export async function loadFontFace(family, url, weight = 700, unicodeRange) {
  try {
    const ff = new FontFace(family, `url(${url})`, { weight: String(weight), ...(unicodeRange ? { unicodeRange } : {}) });
    await ff.load();
    document.fonts.add(ff);
    return true;
  } catch (e) {
    console.warn('Font failed to load:', url, e?.message);
    return false;
  }
}
