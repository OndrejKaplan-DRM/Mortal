// forge_jobs.js — Forge › Mechanics (konstanty MECH ze src/config.js živě + efekty událostí z mechfx.js) a
// Forge › Factory (generátory postav, arén, zvuků a frame dat přes místní server tools/forge/server.mjs).
import { MECH } from '../config.js';
import { MECH_FX } from '../ui/mechfx.js';
import { download, h } from './dom.js';

const ORIG = { ...MECH };

export function mechTab(app) {
  const changed = h('small');
  const count = () => { changed.textContent = `${Object.keys(MECH).filter((k) => MECH[k] !== ORIG[k]).length} changed (live in every fight)`; };
  const num = (k) => h('label', { class: 'item' }, h('span', { style: { flex: 1 }, text: k }),
    h('input', { type: 'number', step: Number.isInteger(ORIG[k]) ? 1 : 0.05, value: MECH[k], style: { width: '80px' },
      onchange: (e) => { MECH[k] = Number(e.target.value); count(); } }));
  const keys = Object.keys(MECH).filter((k) => typeof MECH[k] === 'number');
  const fx = Object.entries(MECH_FX).map(([kind, [label, , big, ann, sfx]]) => h('div', { class: 'item' },
    h('span', { style: { flex: 1 }, text: `${kind}${label ? ` — ${label}` : ''}${big ? ' (big)' : ''}` }),
    ann ? h('button', { text: '🗣', onclick: () => app.say(ann) }) : null,
    sfx ? h('button', { text: '▶', onclick: () => app.sfx(sfx) }) : null));
  const el = h('div', {},
    h('div', { class: 'row' }, h('b', { text: `MECH (${keys.length})` }), changed,
      h('button', { text: 'Reset', onclick: () => { Object.assign(MECH, ORIG); app.forge?.show('Mechanics'); } }),
      h('button', { text: 'Export', onclick: () => download('mech-patch.json', Object.fromEntries(keys.filter((k) => MECH[k] !== ORIG[k]).map((k) => [k, MECH[k]]))) })),
    h('div', { style: { display: 'flex', gap: '16px' } },
      h('div', { class: 'list', style: { columns: '2', minWidth: '520px', maxHeight: '70vh' } }, keys.map(num)),
      h('div', { class: 'list', style: { minWidth: '360px', maxHeight: '70vh' } }, h('b', { text: 'Events (mechfx.js)' }), fx)));
  count();
  return { el };
}

/** Továrny běží v Node/Pythonu, ne v prohlížeči: server.mjs je pustí a vrací výpis po řádcích. */
export function factoryTab() {
  const log = h('pre', { text: '' });
  const list = h('div', { class: 'list' });
  const el = h('div', {}, h('div', { class: 'row' }, h('b', { text: 'Factory' }),
    h('small', { text: 'npm run forge → http://localhost:8090/?dev&forge  (bez serveru: python3 tools/forge/forge.py list)' })), list, log);
  // jen když hru servíruje Forge server (adresa s ?forge), jinak by dotaz skončil chybou 404 v konzoli
  const served = /[?&#]forge\b/.test(location.href) ? fetch('/forge/recipes') : Promise.reject(new Error('no server'));
  served.then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.status)))).then((recipes) => {
    list.replaceChildren(...recipes.map((r) => {
      const arg = h('input', { placeholder: r.args || '', style: { width: '220px' } });
      return h('div', { class: 'item' }, h('span', { style: { flex: 1 }, text: `${r.name} — ${r.what}` }), arg,
        h('button', { text: 'Run', onclick: () => run(r.name, arg.value) }));
    }));
  }).catch(() => {
    list.replaceChildren(h('small', { text: 'Server not running: start it with `npm run forge` (tools/forge/server.mjs) and reload.' }));
  });
  async function run(name, args) {
    log.textContent = `$ forge.py run ${name} ${args}\n`;
    const res = await fetch('/forge/run', { method: 'POST', body: JSON.stringify({ name, args: args.split(/\s+/).filter(Boolean) }) });
    const rd = res.body.getReader();
    const dec = new TextDecoder();
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      log.textContent += dec.decode(value);
      log.scrollTop = log.scrollHeight;
    }
  }
  return { el };
}
