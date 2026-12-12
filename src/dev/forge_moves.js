// forge_moves.js — Forge › Moves: frame data všech pohybů bojovníka změřená simulací (framelab.js) proti zvolenému
// soupeři; klik na řádek = úprava zásahů (poškození, stun, odhoz, hitstop, rychlost). Změna platí hned i ve hře
// (tréninkový režim), Export uloží jen upravené pohyby jako záplatu do assets/fighters/<id>/fighter.json → moves.
import { compileMove } from '../fight/data.js';
import { choice, download, h } from './dom.js';
import { fmtAdv, measurable, measureMove } from './framelab.js';

const HIT_FIELDS = ['dmg', 'chip', 'hitstun', 'blockstun', 'push', 'hitstop'];
const COLS = ['Move', 'Height', 'Start', 'Active', 'Rec', 'Dmg', 'On hit', 'On block', 'Chip'];

export function movesTab(app) {
  const ids = [...app.roster, ...app.bosses];
  let fid = ids[0];
  let oid = ids[1 % ids.length];
  let sel = null;
  const touched = {}; // fid → Set(názvy upravených pohybů)
  const table = h('table', { class: 'ftab' });
  const editor = h('div', { class: 'fedit' });
  const note = h('small');
  const el = h('div', {},
    h('div', { class: 'row' }, 'Fighter', choice(ids, fid, (v) => { fid = v; sel = null; refresh(); }),
      'vs', choice(ids, oid, (v) => { oid = v; refresh(); }),
      h('button', { text: 'Export patch', onclick: exportPatch }), note),
    h('div', { style: { display: 'flex', gap: '14px', alignItems: 'flex-start' } }, table, editor));

  const data = () => app.fighters[fid];
  function row(r) {
    const hit = r.whiff ? 'whiff' : fmtAdv(r.onHit, r.hitOutcome);
    const blk = r.whiff ? '' : r.blockOutcome && r.blockOutcome !== 'block' ? r.blockOutcome : fmtAdv(r.onBlock, null);
    const cls = `item${sel === r.name ? ' sel' : ''}${touched[fid]?.has(r.name) ? ' mod' : ''}`;
    return h('tr', { class: cls, onclick: () => { sel = r.name; refresh(); } },
      [r.name, r.height, r.startup, r.active, r.recovery, r.whiff ? r.dmg : r.hitDmg, hit, blk, r.chip ?? ''].map((v) => h('td', { text: String(v) })));
  }
  function refresh() {
    const A = data();
    const D = app.fighters[oid];
    const rows = measurable(A).map((m) => measureMove(A, D, m.name));
    table.replaceChildren(h('tr', {}, COLS.map((c) => h('th', { text: c }))), ...rows.map(row));
    note.textContent = `${rows.length} moves · whiff = never connects vs ${oid} (check boxes in sprite editor)`;
    editMove();
  }

  /** Úprava vybraného pohybu: pole zásahů a rychlost; první úprava pohyb odpojí od sdílených dat common.json. */
  function editMove() {
    if (!sel) { editor.replaceChildren(h('small', { text: 'Click a move to edit its hits.' })); return; }
    const d = data();
    const def = d.def.moves[sel];
    const field = (obj, key, i) => h('label', {}, `${key} `, h('input', { type: 'number', step: key === 'push' || key === 'speed' ? 0.1 : 1, value: obj[key] ?? '',
      style: { width: '64px' }, onchange: (e) => apply(i, key, e.target.value === '' ? undefined : Number(e.target.value)) }));
    editor.replaceChildren(h('b', { text: sel }), h('div', { class: 'row' }, field(def, 'speed', -1)),
      ...def.hits.map((hit, i) => h('div', { class: 'row' }, h('small', { text: `hit ${i + 1} (${hit.height || 'mid'})` }),
        ...HIT_FIELDS.map((k) => field(hit, k, i)))));
  }
  function apply(i, key, v) {
    const d = data();
    if (!touched[fid]?.has(sel)) { // odpojit od sdíleného objektu (common.json je společný všem bojovníkům)
      d.def.moves[sel] = structuredClone(d.def.moves[sel]);
      (touched[fid] ??= new Set()).add(sel);
    }
    const def = d.def.moves[sel];
    const tgt = i < 0 ? def : def.hits[i];
    if (v === undefined) delete tgt[key]; else tgt[key] = v;
    Object.assign(d.moves[sel], compileMove(sel, def, d.sprites)); // příkazy drží odkaz na zkompilovaný pohyb
    refresh();
  }
  function exportPatch() {
    const names = [...(touched[fid] || [])];
    if (!names.length) { note.textContent = 'nothing changed'; return; }
    const moves = Object.fromEntries(names.map((n) => [n, { speed: data().def.moves[n].speed, hits: data().def.moves[n].hits }]));
    download(`${fid}-moves-patch.json`, { _doc: `Forge ${new Date().toISOString().slice(0, 10)}: paste into assets/fighters/${fid}/fighter.json, key moves`, moves });
  }
  refresh();
  return { el };
}
