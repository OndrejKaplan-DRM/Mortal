// std-shell.js — standardní ovládací panel (sw-standardy 1.0): Nastavení, Zvuk, Ovládání, O aplikaci,
// Vývojář (jen v dev režimu), Celá obrazovka, Konec s úklidem. Bez závislostí, bez innerHTML.
// Použití: const shell = mountShell({ manifest, settings, keymap, disposer, onQuit, onRestart, onPause, stats });
import { createDisposer, RESERVED, urlFlags } from './std-core.js';

const CSS = `
.std-btn{font:14px/1.2 system-ui,sans-serif;border:1px solid #fff4;background:#1c1c1fdd;color:#f2f2f2;border-radius:8px;padding:7px 12px;cursor:pointer}
.std-btn:hover{background:#2c2c31}.std-btn:focus-visible,.std-panel :focus-visible{outline:2px solid #6cb4ff;outline-offset:2px}
.std-gear{position:fixed;top:12px;right:12px;z-index:2147483000;width:40px;height:40px;padding:0;font-size:20px;border-radius:50%}
.std-ov{position:fixed;inset:0;z-index:2147483001;background:#0009;display:flex;align-items:center;justify-content:center}
.std-panel{width:min(640px,94vw);max-height:88vh;display:flex;flex-direction:column;background:#17171a;color:#eee;border:1px solid #fff2;
 border-radius:14px;font:15px/1.45 system-ui,sans-serif;box-shadow:0 20px 60px #000a}
.std-head{display:flex;align-items:center;gap:10px;padding:14px 16px 0}.std-head h2{font-size:17px;margin:0;flex:1}
.std-tabs{display:flex;gap:4px;padding:10px 12px;flex-wrap:wrap;border-bottom:1px solid #fff1}
.std-tab{background:none;border:0;color:#bbb;padding:6px 10px;border-radius:6px;font:inherit;cursor:pointer}.std-tab[aria-selected=true]{background:#2b2b31;color:#fff}
.std-body{padding:14px 18px;overflow:auto;flex:1}.std-row{display:grid;grid-template-columns:1fr 200px;gap:10px;align-items:center;margin:9px 0}
.std-row small{display:block;color:#999;font-size:12.5px}.std-row>div{display:flex;align-items:center;gap:8px}.std-row input[type=range]{flex:1;min-width:0}
.std-val{min-width:52px;text-align:right;font-variant-numeric:tabular-nums}.std-row select,.std-row input[type=text]{width:100%;font:inherit;padding:4px;background:#222;color:#eee;border:1px solid #fff3;border-radius:6px}
.std-foot{display:flex;gap:8px;padding:12px 16px;border-top:1px solid #fff1;flex-wrap:wrap}.std-foot .std-sp{flex:1}
.std-warn{color:#ffb4a8}.std-ok{color:#9fdc9f}.std-tbl{width:100%;border-collapse:collapse;font-size:14px}.std-tbl td{border-bottom:1px solid #fff1;padding:5px 4px}
.std-kbd{font:12.5px ui-monospace,monospace;background:#2a2a30;border:1px solid #fff2;border-radius:4px;padding:1px 6px;margin-right:4px}
.std-end{position:fixed;inset:0;z-index:2147483002;background:#101012;color:#eee;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;font:16px system-ui,sans-serif}
.std-meter{position:fixed;left:8px;top:8px;z-index:2147483000;font:12px ui-monospace,monospace;background:#000b;color:#9f9;padding:3px 6px;border-radius:4px;pointer-events:none}
`;

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'text') el.textContent = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) el.append(c.nodeType ? c : document.createTextNode(String(c)));
  return el;
}

const AUDIO_KEYS = ['audio.master', 'audio.music', 'audio.sfx', 'audio.mute'];

export function mountShell(opts = {}) {
  const {
    manifest = {}, settings, keymap, onQuit, onRestart, onPause, stats, cycle,
    openKey = 'F10', pauseOnPointerUnlock = true, title,
  } = opts;
  const own = createDisposer();
  const appDisposer = () => opts.disposer; // čte se líně: po restartu má aplikace nový disposer
  const url = urlFlags(); // ?dev=1 i #dev (artefakt pustí jen hash)
  let devMode = url.has('dev') || (() => { try { return localStorage.getItem('std.dev') === '1'; } catch { return false; } })();
  let ov = null;
  let tab = 'settings';
  let meter = null;

  if (!document.querySelector('style[data-std]')) document.head.append(h('style', { 'data-std': '1', text: CSS }));
  const gear = own.own(h('button', { class: 'std-btn std-gear', 'aria-label': 'Menu and settings', title: `Menu (${openKey})`, onclick: () => toggle() }, '⚙'));
  document.body.append(gear);

  own.on(window, 'keydown', (e) => {
    if (e.code === openKey) { e.preventDefault(); toggle(); }
    else if (e.code === 'Escape' && ov) { e.preventDefault(); close(); }
  });
  // Esc při zamčené myši k aplikaci nedorazí; prohlížeč jen uvolní zámek. Proto pauza = ztráta zámku.
  let hadLock = false;
  own.on(document, 'pointerlockchange', () => {
    if (document.pointerLockElement) hadLock = true;
    else if (hadLock && pauseOnPointerUnlock && !ov) { hadLock = false; open('settings'); }
  });

  const tabs = () => [
    ['settings', 'Settings', !!settings],
    ['audio', 'Sound', !!settings && AUDIO_KEYS.some((k) => settings.schema[k])],
    ['keys', 'Controls', !!keymap],
    ['about', 'About', true],
    ['dev', 'Developer', devMode],
  ].filter((t) => t[2]);

  function control(k, def) {
    const v = settings.get(k);
    const id = `std-${k.replace(/\W/g, '-')}`;
    let input;
    const out = h('span', { class: 'std-val' });
    const show = (x) => { out.textContent = def.type === 'number' ? ` ${+(+x).toFixed(3)}${def.unit ? ' ' + def.unit : ''}` : ''; };
    if (def.type === 'number') {
      input = h('input', { id, type: 'range', min: def.min ?? 0, max: def.max ?? 1, step: def.step ?? 'any', value: v,
        oninput: (e) => show(settings.set(k, e.target.value)) });
      show(v);
    } else if (def.type === 'bool') {
      input = h('input', { id, type: 'checkbox', checked: v, onchange: (e) => settings.set(k, e.target.checked) });
    } else if (def.type === 'enum') {
      input = h('select', { id, onchange: (e) => settings.set(k, e.target.value) },
        (def.options || []).map((o) => h('option', { value: o.value ?? o, selected: (o.value ?? o) === v }, o.label ?? o)));
    } else {
      input = h('input', { id, type: 'text', value: v, onchange: (e) => settings.set(k, e.target.value) });
    }
    return h('div', { class: 'std-row' },
      h('label', { for: id }, def.label || k, def.restart ? h('small', {}, 'applies after restart') : null, def.hint ? h('small', {}, def.hint) : null),
      h('div', {}, input, out));
  }

  function pageSettings() {
    const groups = new Map();
    for (const [k, def] of Object.entries(settings.schema)) {
      if (AUDIO_KEYS.includes(k) || (def.scope === 'dev' && !devMode)) continue;
      const g = def.group || 'General';
      groups.set(g, [...(groups.get(g) || []), control(k, def)]);
    }
    const out = [];
    for (const [g, rows] of groups) out.push(h('h3', { style: 'font-size:14px;color:#aaa;margin:12px 0 2px' }, g), ...rows);
    if (!settings.persistent) out.push(h('p', { class: 'std-warn' }, 'Storage unavailable: settings last only until the page is closed.'));
    return out.length ? out : [h('p', {}, 'This application has no settings.')];
  }

  function pageKeys() {
    const conf = keymap.conflicts();
    const res = keymap.reserved();
    const rows = Object.entries(keymap.bindings).map(([a, b]) => {
      const bad = conf.some((c) => c.actions.includes(a));
      return h('tr', {}, h('td', {}, b.label || a, bad ? h('span', { class: 'std-warn' }, ' (kolize)') : null),
        h('td', {}, (b.keys || []).map((k) => h('span', { class: 'std-kbd', title: RESERVED[k] || '' }, k.replace(/^Key|^Digit/, '')))));
    });
    return [h('table', { class: 'std-tbl' }, rows),
      conf.length ? h('p', { class: 'std-warn' }, 'Conflicts: ' + conf.map((c) => `${c.key} → ${c.actions.join(' + ')}`).join('; ')) : h('p', { class: 'std-ok' }, 'No conflicts.'),
      res.length ? h('p', { class: 'std-warn' }, 'Reserved by the browser: ' + res.map((r) => `${r.key} (${r.why})`).join('; ')) : null,
      h('p', {}, h('small', {}, `${openKey} or ⚙ opens this panel. Esc with a locked mouse only releases the mouse; the app then shows its pause menu.`))];
  }

  function pageAbout() {
    const m = manifest;
    const s = m.stats || {};
    const kv = (k, v) => (v || v === 0 ? h('tr', {}, h('td', { style: 'color:#aaa;width:40%' }, k), h('td', {}, v)) : null);
    const link = (u) => (u ? h('a', { href: u, target: '_blank', rel: 'noopener', style: 'color:#8cc8ff' }, u) : null);
    const span = s.first_commit && s.last_commit ? `${s.first_commit.slice(0, 10)} → ${s.last_commit.slice(0, 10)}` : null;
    const ai = m.ai ? [...(m.ai.tools || []), ...(m.ai.models || [])].join(', ') : null;
    return [h('table', { class: 'std-tbl' },
      kv('Name', m.name), kv('Version', [m.version, s.commit && `(${s.commit})`].filter(Boolean).join(' ')),
      kv('Built', s.build_date), kv('Author', m.author), kv('License', m.license), kv('Repository', link(m.repo)),
      kv('Official URL', link(m.url)), kv('Made with AI', ai), kv('Tokens', m.ai?.tokens),
      kv('Development', span), kv('Commits', s.commits), kv('Sessions', s.sessions), kv('Tests', s.tests)),
    m.credits?.length ? [h('h3', { style: 'font-size:14px;color:#aaa' }, 'Credits and licenses of used works'),
      h('table', { class: 'std-tbl' }, m.credits.map((c) => h('tr', {}, h('td', {}, c.what || c.path), h('td', {}, [c.author, c.license].filter(Boolean).join(' · ')))))] : null];
  }

  const cycleResult = h('pre', { style: 'white-space:pre-wrap;font-size:12.5px' });
  function pageDev() {
    const st = stats?.() || {};
    return [h('table', { class: 'std-tbl' }, Object.entries({ ...st, 'owned by disposer': appDisposer()?.count?.() ?? '—' })
      .map(([k, v]) => h('tr', {}, h('td', {}, k), h('td', {}, typeof v === 'object' ? JSON.stringify(v) : String(v))))),
    h('div', { style: 'display:flex;gap:8px;flex-wrap:wrap;margin:10px 0' },
      h('button', { class: 'std-btn', onclick: () => api.cycleTest(5) }, 'Test cyklu ×5'),
      h('button', { class: 'std-btn', onclick: () => { meter ? hideMeter() : showMeter(); } }, 'Frame meter'),
      h('button', { class: 'std-btn', onclick: () => console.table(settings?.all?.() || {}) }, 'Settings to console'),
      h('button', { class: 'std-btn', onclick: () => api.dev(false) }, 'Disable dev mode')),
    cycleResult];
  }

  function render() {
    const list = tabs();
    if (!list.some((t) => t[0] === tab)) tab = list[0][0];
    const body = h('div', { class: 'std-body', role: 'tabpanel' },
      ...({ settings: pageSettings, audio: () => AUDIO_KEYS.filter((k) => settings.schema[k]).map((k) => control(k, settings.schema[k])),
        keys: pageKeys, about: pageAbout, dev: pageDev }[tab]() || []));
    const panel = h('div', { class: 'std-panel', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Menu' },
      h('div', { class: 'std-head' }, h('h2', {}, title || manifest.name || 'Application'), h('button', { class: 'std-btn', 'aria-label': 'Close', onclick: () => close() }, '✕')),
      h('div', { class: 'std-tabs', role: 'tablist' }, list.map(([id, label]) =>
        h('button', { class: 'std-tab', role: 'tab', 'aria-selected': String(id === tab), onclick: () => { tab = id; render(); } }, label))),
      body,
      h('div', { class: 'std-foot' },
        h('button', { class: 'std-btn', onclick: () => api.fullscreen() }, document.fullscreenElement ? 'Window' : 'Fullscreen'),
        settings ? h('button', { class: 'std-btn', onclick: () => { settings.reset(); render(); } }, 'Restore defaults') : null,
        h('span', { class: 'std-sp' }),
        h('button', { class: 'std-btn', onclick: () => close() }, 'Resume'),
        h('button', { class: 'std-btn', style: 'border-color:#f667', onclick: () => api.quit() }, 'Quit')));
    ov.replaceChildren(panel);
    panel.querySelector('.std-tab[aria-selected=true]')?.focus();
  }

  function open(t) {
    if (t) tab = t;
    if (!ov) {
      ov = h('div', { class: 'std-ov', onclick: (e) => { if (e.target === ov) close(); } });
      document.body.append(ov);
      if (document.pointerLockElement) document.exitPointerLock();
      onPause?.(true);
    }
    render();
  }
  function close() {
    if (!ov) return;
    ov.remove();
    ov = null;
    onPause?.(false);
    gear.focus();
  }
  function toggle() { ov ? close() : open(); }
  function showMeter() {
    meter = h('div', { class: 'std-meter' });
    document.body.append(meter);
    const id = own.interval(() => { const s = stats?.() || {}; meter && (meter.textContent = `${s.fps ?? '?'} fps · p95 ${s.p95Ms ?? '?'} ms`); }, 500);
    meter.dataset.timer = id;
  }
  function hideMeter() { if (meter) { clearInterval(+meter.dataset.timer); meter.remove(); meter = null; } }

  const api = {
    open, close, toggle,
    get isOpen() { return !!ov; },
    get devMode() { return devMode; },
    async fullscreen() {
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
      } catch (err) { console.warn('[std] fullscreen refused', err); }
      if (ov) render();
    },
    dev(on = true) {
      devMode = on;
      try { on ? localStorage.setItem('std.dev', '1') : localStorage.removeItem('std.dev'); } catch { /* */ }
      if (!on) hideMeter();
      if (ov) render();
      return devMode;
    },
    /** Konec: aplikace zastaví smyčku, disposer uvolní vše, zobrazí se obrazovka konce. Stránka se zavřít nedá. */
    async quit() {
      close();
      try { await onQuit?.(); } catch (err) { console.warn('[std] onQuit selhal', err); }
      const freed = appDisposer()?.disposeAll?.() ?? 0;
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      const end = h('div', { class: 'std-end', role: 'alert' },
        h('div', { style: 'font-size:22px' }, `${manifest.name || 'Application'} has quit.`),
        h('div', { style: 'color:#aaa' }, `Resources released: ${freed}. You can close this tab.`),
        h('button', { class: 'std-btn', onclick: () => { end.remove(); onRestart ? onRestart() : location.reload(); } }, 'Spustit znovu'));
      document.body.append(end);
      end.querySelector('button').focus();
      return freed;
    },
    /** Test cyklu (D2): cycle = { start, stop, measure }. Po N cyklech porovná measure() s výchozím stavem. */
    async cycleTest(n = 5) {
      if (!cycle?.start || !cycle?.stop || !cycle?.measure) {
        cycleResult.textContent = 'Missing cycle { start, stop, measure } in mountShell().';
        return null;
      }
      await cycle.stop();
      const base = cycle.measure();
      for (let i = 0; i < n; i += 1) { await cycle.start(); await cycle.stop(); }
      const after = cycle.measure();
      const growth = {};
      for (const k of Object.keys(base)) growth[k] = after[k] - base[k];
      const tot = Object.values(base).reduce((s, x) => s + x, 0) || 1;
      const pct = +(100 * Object.values(growth).reduce((s, x) => s + Math.max(0, x), 0) / tot).toFixed(1);
      await cycle.start();
      const r = { cycles: n, base, after, growth, growthPct: pct };
      cycleResult.textContent = `After ${n} cycles: growth ${pct} %\n${JSON.stringify(r, null, 1)}\nRecord: std.py attest D2 ${pct} --note "…"`;
      return r;
    },
    destroy() { hideMeter(); close(); own.disposeAll(); },
  };
  globalThis.__std = api; // jediný globál panelu (C4)
  return api;
}
