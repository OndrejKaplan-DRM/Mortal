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
`;

export function ensureCss() {
  if (document.querySelector('style[data-mdev]')) return;
  document.head.append(h('style', { 'data-mdev': '1', text: CSS }));
}
