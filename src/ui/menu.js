// menu.js — svislá nabídka (titulky, volby s hodnotami), ovládání šipkami a HP/LP/Enter, Esc zpět.

export function createMenu(items, { title = '', x = 320, y = 120, gap = 22 } = {}) {
  let sel = Math.max(0, items.findIndex((i) => !i.disabled));
  return {
    items,
    get sel() { return sel; },
    set sel(v) { sel = v; },
    update(ui, app) {
      const vis = items.map((it, i) => (it.hidden?.() ? -1 : i)).filter((i) => i >= 0);
      let k = vis.indexOf(sel);
      if (k < 0) k = 0;
      if (ui.up) { k = (k - 1 + vis.length) % vis.length; app.sfx('ui_move'); }
      if (ui.down) { k = (k + 1) % vis.length; app.sfx('ui_move'); }
      sel = vis[k];
      const it = items[sel];
      if (it.values && (ui.left || ui.right)) {
        const vals = it.values();
        const cur = vals.findIndex((v) => v.value === it.get());
        const next = vals[(cur + (ui.right ? 1 : -1) + vals.length) % vals.length];
        it.set(next.value);
        app.sfx('ui_move');
      } else if (ui.ok && it.action) {
        app.sfx('ui_ok');
        it.action();
      }
    },
    draw(fonts, renderer) {
      if (title) fonts.title.draw(title, x, y - 64, { align: 'center', color: [0.95, 0.78, 0.3] });
      let yy = y;
      items.forEach((it, i) => {
        if (it.hidden?.()) return;
        const active = i === sel;
        let label = it.label;
        if (it.values) {
          const v = it.values().find((vv) => vv.value === it.get());
          label = `${it.label}:  ‹ ${v ? v.label : it.get()} ›`;
        }
        if (active) renderer.rect(x - 150, yy - 2, 300, gap - 2, [0.45, 0.06, 0.04], 0.75);
        fonts.menu.draw(label, x, yy, { align: 'center', color: active ? [1, 0.95, 0.75] : it.disabled ? [0.5, 0.5, 0.5] : [0.85, 0.8, 0.7] });
        yy += gap;
      });
    },
  };
}
