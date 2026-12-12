// dom.js — malý pomocník pro vývojářská okna (bez innerHTML).

export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'text') el.textContent = v;
    else if (k === 'style') Object.assign(el.style, v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) el.append(c.nodeType ? c : document.createTextNode(String(c)));
  return el;
}

const CSS = `
.mdev{position:fixed;z-index:2147482000;background:#141416f2;color:#eee;font:13px/1.4 system-ui,sans-serif;border:1px solid #fff3;border-radius:10px;box-shadow:0 10px 40px #000b}
.mdev header{display:flex;gap:8px;align-items:center;padding:8px 10px;border-bottom:1px solid #fff2}
.mdev header b{flex:1}.mdev button,.mdev select,.mdev input{font:inherit;background:#26262b;color:#eee;border:1px solid #fff3;border-radius:6px;padding:3px 8px}
.mdev button:hover{background:#34343a}.mdev .row{display:flex;gap:6px;align-items:center;padding:6px 10px;flex-wrap:wrap}
.mdev .list{overflow:auto;max-height:52vh;padding:4px 10px}.mdev .item{padding:3px 6px;border-radius:5px;cursor:pointer;display:flex;gap:8px}
.mdev .item:hover{background:#2a2a30}.mdev .item.sel{background:#5a1410}.mdev small{color:#aaa}.mdev canvas{image-rendering:pixelated;background:#3a4150;border-radius:6px}
.mforge{left:12px;top:12px;right:12px;bottom:12px;display:flex;flex-direction:column}.mforge .fbody{overflow:auto;flex:1;padding:6px 10px}
.mforge header button.on{background:#5a1410}.mforge .ftab{border-collapse:collapse;font-size:12px}.mforge .ftab td,.mforge .ftab th{padding:2px 7px;text-align:right}
.mforge .ftab td:first-child,.mforge .ftab th:first-child{text-align:left}.mforge .ftab tr.mod td:first-child{color:#ffb35a}
.mforge .fedit{min-width:280px}.mforge .fedit label{display:inline-flex;gap:3px;align-items:center;margin-right:6px}.mforge pre{background:#0c0c0e;padding:8px;max-height:46vh;overflow:auto;font-size:11px}
`;

export function ensureCss() {
  if (document.querySelector('style[data-mdev]')) return;
  document.head.append(h('style', { 'data-mdev': '1', text: CSS }));
}

/** Výběr z možností (select) s výchozí hodnotou. */
export function choice(values, value, onchange, label = (v) => v) {
  return h('select', { onchange: (e) => onchange(e.target.value) },
    values.map((v) => h('option', { value: v, text: label(v), selected: v === value })));
}

/** Stažení JSON souboru (export úprav). */
export function download(name, obj) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' });
  const a = h('a', { href: URL.createObjectURL(blob), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/** Klávesy okna nástroje: jediné místo mimo herní registr (input.js). Platí jen s fokusem v okně a do hry
 *  nepropadnou. keys = { 'Escape': fn, 'ArrowLeft': fn(e), … }; fn může vrátit false = nechat výchozí chování. */
export function panelKeys(panel, keys) {
  panel.addEventListener('keydown', (e) => {
    const fn = keys[e.key] || keys['*'];
    if (fn && fn(e) !== false) e.preventDefault();
    e.stopPropagation();
  });
}

