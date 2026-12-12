// uikit.js — společné kreslení obrazovek menu (pozadí, portrét bojovníka, zalomený text).

export function drawBackdrop(app, t, dim = 0.55) {
  const st = app.stages[app.arenaIds[0]];
  if (st) {
    const cam = { x: 480 + Math.sin(t * 0.002) * 420 };
    st.update();
    st.drawBack(cam);
    st.drawFront(cam);
  }
  app.renderer.rect(0, 0, 640, 360, [0.02, 0.01, 0.01], dim);
}

export function portrait(app, id, x, y, { scale = 1, palette = 0, flip = false, dim = false, maxH = Infinity } = {}) {
  const d = app.fighters[id];
  const anim = d.sprites.anims.stance;
  const fr = d.sprites.frames[anim.frames[0]];
  const [rx, ry, rw, rh] = fr.rect;
  scale = Math.min(scale, maxH / rh); // obr (boss) se zmenší, aby se vešel
  const page = d.pages[fr.page]();
  const off = flip ? -fr.off[0] - rw : fr.off[0];
  app.renderer.draw(page, { x: x + off * scale, y: y + fr.off[1] * scale, w: rw * scale, h: rh * scale, sx: rx, sy: ry, sw: rw, sh: rh,
    flipX: flip, pal: app.paletteTex(), row: app.paletteRow(id, palette), tint: dim ? [0, 0, 0, 0.55] : null, noShake: true });
}

export function wrap(app, text, x, y, width) {
  const words = text.split(' ');
  let line = '';
  let yy = y;
  for (const w of words) {
    const t = line ? `${line} ${w}` : w;
    if (app.fonts.small.measure(t) > width) {
      app.fonts.small.draw(line, x, yy, { align: 'center', color: [0.85, 0.8, 0.72] });
      line = w;
      yy += 14;
    } else line = t;
  }
  if (line) app.fonts.small.draw(line, x, yy, { align: 'center', color: [0.85, 0.8, 0.72] });
}

/** Aréna zápasu: zadaná (boss, test), jinak podle kroku žebříčku nebo náhodná; vybere se už na VS obrazovce. */
export function pickArena(app, a) {
  a.arena ??= app.arenaIds[(a.step ?? app.rngMenu.int(0, 99)) % app.arenaIds.length];
  return a.arena;
}
