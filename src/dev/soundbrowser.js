// soundbrowser.js — prohlížeč datasetu zvuků (assets/sfx/manifest.json): kategorie, hledání, přehrání, původ a licence.

import { ensureCss, h } from './dom.js';

export async function openSoundBrowser(app) {
  ensureCss();
  let manifest = { sounds: [] };
  try { manifest = await (await fetch('assets/sfx/manifest.json')).json(); } catch (e) { console.warn(e); }
  const cats = ['vše', ...new Set(manifest.sounds.map((s) => s.category))];
  let cat = 'vše';
  let q = '';
  const list = h('div', { class: 'list' });
  const count = h('small');
  const panel = h('div', { class: 'mdev', style: { right: '12px', top: '60px', width: '520px' } },
    h('header', {}, h('b', { text: `Zvuky (${manifest.sounds.length})` }),
      h('select', { onchange: (e) => { cat = e.target.value; render(); } }, cats.map((c) => h('option', { value: c, text: c }))),
      h('input', { placeholder: 'hledat…', oninput: (e) => { q = e.target.value.toLowerCase(); render(); } }),
      h('button', { text: '✕', onclick: () => panel.remove() })),
    h('div', { class: 'row' }, count),
    list);
  document.body.append(panel);

  function render() {
    const items = manifest.sounds.filter((s) => (cat === 'vše' || s.category === cat) && (!q || s.file.toLowerCase().includes(q) || (s.tags || []).join(' ').includes(q)));
    count.textContent = `${items.length} zvuků · klik = přehrát`;
    list.replaceChildren(...items.slice(0, 400).map((s) => h('div', { class: 'item', onclick: () => app.audio.playFile(s.file) },
      h('span', { text: '▶' }), h('span', { style: { flex: 1 }, text: s.file }), h('small', { text: `${s.license} · ${s.author}` }))));
  }
  render();
  return { close: () => panel.remove() };
}
