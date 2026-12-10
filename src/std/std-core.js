// std-core.js — jádro standardů pro webové aplikace (sw-standardy 1.0). Bez závislostí, ES modul.
// Nastavení se schématem (C1, C3, E4), registr kláves s kolizemi (E2), úklid prostředků (D1),
// smyčka s ořezem dt a pauzou na pozadí (D5), detekce profilu (F1), kontrola schopností (G4).

/** Klávesy, které si bere prohlížeč nebo systém. Na webu je nejde spolehlivě použít. */
export const RESERVED = {
  'Ctrl+KeyW': 'closes the tab', 'Ctrl+KeyT': 'opens a tab', 'Ctrl+KeyN': 'opens a window', 'Ctrl+KeyQ': 'quits the browser',
  'Ctrl+Tab': 'switches tab', 'Ctrl+KeyL': 'address bar', 'Ctrl+KeyR': 'reloads the page', 'F5': 'reloads the page',
  'F11': 'browser fullscreen', 'F12': 'developer tools', 'Alt+F4': 'closes the window',
  'Escape': 'leaves pointer lock and fullscreen; with a locked pointer the event never arrives',
};

/** Zvukové klíče pro schéma; panel std-shell je zobrazí v záložce Zvuk. */
export const AUDIO_SCHEMA = {
  'audio.master': { type: 'number', default: 0.8, min: 0, max: 1, step: 0.05, label: 'Master volume', group: 'Sound' },
  'audio.music': { type: 'number', default: 0.6, min: 0, max: 1, step: 0.05, label: 'Music', group: 'Sound' },
  'audio.sfx': { type: 'number', default: 0.8, min: 0, max: 1, step: 0.05, label: 'Effects', group: 'Sound' },
  'audio.mute': { type: 'bool', default: false, label: 'Mute all', group: 'Sound' },
};

/**
 * Parametry adresy z ?query i z #hash dohromady. V artefaktu na claude.ai projde do stránky jen #hash, ne ?parametry
 * (FireLab D-057), proto platí obojí: ?dev=1 i #dev, ?set.speed=2 i #set.speed=2. Oddělovač v hash: & nebo čárka.
 */
export function urlFlags() {
  const q = new URLSearchParams(globalThis.location?.search || '');
  const h = new URLSearchParams((globalThis.location?.hash || '').slice(1).replace(/,/g, '&'));
  for (const [k, v] of h) if (!q.has(k)) q.set(k, v);
  return q;
}

const safeStorage = () => {
  try {
    const s = globalThis.localStorage;
    const probe = '__std_probe';
    s.setItem(probe, '1');
    s.removeItem(probe);
    return s;
  } catch {
    return null; // artefakt, soukromé okno, zakázané cookies: běžíme jen v paměti
  }
};

function coerce(def, v) {
  if (v === undefined || v === null) return def.default;
  switch (def.type) {
    case 'number': {
      const n = Number(v);
      if (!Number.isFinite(n)) return def.default;
      const lo = def.min ?? -Infinity;
      const hi = def.max ?? Infinity;
      return Math.min(hi, Math.max(lo, n));
    }
    case 'bool': return v === true || v === 'true' || v === 1 || v === '1';
    case 'enum': return (def.options || []).some((o) => (o.value ?? o) === v) ? v : def.default;
    default: return String(v);
  }
}

/**
 * Nastavení se schématem. Pořadí priorit: výchozí < uložené < adresa (?set.klic=hodnota nebo #set.klic=hodnota, jen klíče s url:true
 * nebo v dev režimu). Uložená data nesou verzi; jiná verze projde migrate(data, odVerze) nebo se ořeže.
 */
export function createSettings({ schema, key = 'app.settings', version = 1, migrate, allowUrl = false } = {}) {
  const store = safeStorage();
  const listeners = new Set();
  let data = {};
  try {
    const raw = store && JSON.parse(store.getItem(key) || 'null');
    if (raw && typeof raw === 'object') {
      data = raw.v === version ? raw.d || {} : (migrate ? migrate(raw.d || {}, raw.v) || {} : raw.d || {});
    }
  } catch {
    data = {}; // poškozená data nesmí shodit start
  }
  const values = {};
  for (const [k, def] of Object.entries(schema)) values[k] = coerce(def, data[k]);
  const url = urlFlags();
  for (const [p, v] of url) {
    const k = p.startsWith('set.') ? p.slice(4) : null;
    if (k && schema[k] && (allowUrl || schema[k].url || url.has('dev'))) values[k] = coerce(schema[k], v);
  }
  const save = () => {
    if (!store) return;
    try {
      store.setItem(key, JSON.stringify({ v: version, d: values }));
    } catch { /* plné nebo zakázané úložiště: hodnoty platí do zavření */ }
  };
  const emit = (k, v) => listeners.forEach((fn) => fn(k, v, values));
  return {
    schema,
    persistent: !!store,
    get: (k) => values[k],
    all: () => ({ ...values }),
    set(k, v) {
      if (!schema[k]) throw new Error(`Unknown setting: ${k}`);
      const nv = coerce(schema[k], v);
      if (nv === values[k]) return nv;
      values[k] = nv;
      save();
      emit(k, nv);
      return nv;
    },
    reset(k) {
      for (const kk of k ? [k] : Object.keys(schema)) {
        values[kk] = schema[kk].default;
        emit(kk, values[kk]);
      }
      save();
    },
    onChange(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };
}

const keyId = (e) => (e.ctrlKey || e.metaKey ? 'Ctrl+' : '') + (e.altKey ? 'Alt+' : '') + (e.shiftKey && e.code !== 'ShiftLeft' && e.code !== 'ShiftRight' ? 'Shift+' : '') + e.code;

/**
 * Registr kláves: jedna tabulka akce → klávesy. bindings = { skok: { keys: ['Space'], label: 'Skok', context: 'hra' } }.
 * Kontext 'global' koliduje se všemi. conflicts() a reserved() se volají při startu i po přemapování.
 */
export function createKeymap(bindings, { target = globalThis } = {}) {
  const map = structuredClone(bindings);
  const handlers = new Map();
  const down = new Set();
  let context = 'global';
  let ac = null;
  const conflicts = () => {
    const seen = new Map();
    const out = [];
    for (const [a, b] of Object.entries(map)) {
      for (const k of b.keys || []) {
        for (const [a2, ctx2] of seen.get(k) || []) {
          const c1 = b.context || 'global';
          if (c1 === ctx2 || c1 === 'global' || ctx2 === 'global') out.push({ key: k, actions: [a2, a] });
        }
        seen.set(k, [...(seen.get(k) || []), [a, b.context || 'global']]);
      }
    }
    return out;
  };
  const reserved = () => Object.entries(map).flatMap(([a, b]) => (b.keys || []).filter((k) => RESERVED[k]).map((k) => ({ action: a, key: k, why: RESERVED[k] })));
  const fire = (e, isDown) => {
    const id = keyId(e);
    for (const [a, b] of Object.entries(map)) {
      if (!(b.keys || []).includes(id) && !(b.keys || []).includes(e.code)) continue;
      if (b.context && b.context !== 'global' && b.context !== context) continue;
      if (isDown) down.add(a); else down.delete(a);
      (handlers.get(a) || []).forEach((fn) => fn({ down: isDown, repeat: e.repeat, event: e }));
      if (b.preventDefault !== false) e.preventDefault();
    }
  };
  return {
    bindings: map,
    conflicts,
    reserved,
    setContext: (c) => { context = c; down.clear(); },
    isDown: (a) => down.has(a),
    on(a, fn) {
      handlers.set(a, [...(handlers.get(a) || []), fn]);
      return () => handlers.set(a, (handlers.get(a) || []).filter((f) => f !== fn));
    },
    rebind(a, keys) {
      map[a].keys = keys;
      return conflicts().filter((c) => c.actions.includes(a));
    },
    attach() {
      ac?.abort();
      ac = new AbortController();
      target.addEventListener('keydown', (e) => fire(e, true), { signal: ac.signal });
      target.addEventListener('keyup', (e) => fire(e, false), { signal: ac.signal });
      target.addEventListener('blur', () => down.clear(), { signal: ac.signal });
    },
    detach() { ac?.abort(); ac = null; down.clear(); },
  };
}

/** Úklid: vše, co aplikace vytvoří, vlastní disposer. disposeAll() uvolní v opačném pořadí. */
export function createDisposer() {
  let items = [];
  let ac = new AbortController();
  const release = (x) => {
    if (typeof x === 'function') return x();
    for (const m of ['dispose', 'close', 'terminate', 'destroy', 'disconnect', 'remove']) {
      if (typeof x?.[m] === 'function') return x[m]();
    }
    return undefined;
  };
  return {
    own(x) { items.push(x); return x; },
    on(target, type, fn, opts = {}) {
      target.addEventListener(type, fn, { ...opts, signal: ac.signal });
      return fn;
    },
    interval(fn, ms) { const id = setInterval(fn, ms); items.push(() => clearInterval(id)); return id; },
    timeout(fn, ms) { const id = setTimeout(fn, ms); items.push(() => clearTimeout(id)); return id; },
    url(blob) { const u = URL.createObjectURL(blob); items.push(() => URL.revokeObjectURL(u)); return u; },
    count: () => items.length,
    disposeAll() {
      const n = items.length;
      ac.abort();
      ac = new AbortController();
      for (const x of items.reverse()) {
        try { release(x); } catch (err) { console.warn('[std] cleanup failed', err); }
      }
      items = [];
      return n;
    },
  };
}

/** Smyčka snímků: dt v sekundách oříznuté na maxDt, pauza při skryté kartě, statistika fps a p95. */
export function makeLoop({ update, render, maxDt = 0.1, pauseHidden = true } = {}) {
  let id = 0;
  let last = 0;
  let running = false;
  const times = new Float32Array(240);
  let ti = 0;
  let filled = 0;
  const frame = (t) => {
    id = requestAnimationFrame(frame);
    const raw = last ? (t - last) / 1000 : 0;
    last = t;
    times[ti] = raw * 1000;
    ti = (ti + 1) % times.length;
    filled = Math.min(filled + 1, times.length);
    const dt = Math.min(raw, maxDt);
    update?.(dt, t);
    render?.(dt, t);
  };
  const onVis = () => {
    if (!pauseHidden) return;
    if (document.hidden && running) { cancelAnimationFrame(id); id = 0; }
    else if (!document.hidden && running && !id) { last = 0; id = requestAnimationFrame(frame); }
  };
  document.addEventListener('visibilitychange', onVis);
  return {
    get running() { return running; },
    start() { if (running) return; running = true; last = 0; id = requestAnimationFrame(frame); },
    stop() { running = false; cancelAnimationFrame(id); id = 0; },
    dispose() { this.stop(); document.removeEventListener('visibilitychange', onVis); },
    stats() {
      const arr = Array.from(times.slice(0, filled)).filter((x) => x > 0).sort((a, b) => a - b);
      if (!arr.length) return { fps: 0, avgMs: 0, p95Ms: 0 };
      const avg = arr.reduce((s, x) => s + x, 0) / arr.length;
      return { fps: Math.round(1000 / avg), avgMs: +avg.toFixed(1), p95Ms: +arr[Math.floor(arr.length * 0.95) - 1 || 0].toFixed(1) };
    },
  };
}

/** Hrubý profil stroje. Ruční volba v nastavení má vždy přednost (override). */
export function detectProfile({ override } = {}) {
  if (override && override !== 'auto') return { profile: override, reasons: ['manual choice'] };
  const reasons = [];
  let gpu = '';
  try {
    const gl = document.createElement('canvas').getContext('webgl2') || document.createElement('canvas').getContext('webgl');
    const ext = gl?.getExtension('WEBGL_debug_renderer_info');
    gpu = (ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl?.getParameter(gl.RENDERER)) || '';
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  } catch { /* bez WebGL */ }
  const mem = navigator.deviceMemory || 0;
  const cores = navigator.hardwareConcurrency || 0;
  let profile = 'mid';
  if (/nvidia|geforce|rtx|gtx|radeon rx|radeon pro|arc a\d/i.test(gpu)) { profile = 'high'; reasons.push(`dedicated GPU: ${gpu}`); }
  if (/intel.*(hd|uhd) graphics|mali|adreno [1-5]|swiftshader|llvmpipe/i.test(gpu)) { profile = 'low'; reasons.push(`weak GPU: ${gpu}`); }
  if (mem && mem <= 4) { profile = 'low'; reasons.push(`memory ${mem} GB`); }
  if (cores && cores <= 2) { profile = 'low'; reasons.push(`${cores} cores`); }
  if (!reasons.length) reasons.push(`unrecognised (${gpu || 'no GPU info'}), using medium`);
  return { profile, reasons, gpu, memoryGB: mem || null, cores: cores || null };
}

/** Kontrola při startu (G4): vrací schopnosti a srozumitelné problémy pro člověka. */
export function checkCapabilities({ needWebGL2 = true } = {}) {
  const c = document.createElement('canvas');
  let webgl2 = false;
  let webgl = false;
  try { webgl2 = !!c.getContext('webgl2'); } catch { /* */ }
  try { webgl = webgl2 || !!c.getContext('webgl'); } catch { /* */ }
  const caps = {
    webgl2, webgl,
    storage: !!safeStorage(),
    audio: !!(globalThis.AudioContext || globalThis.webkitAudioContext),
    fullscreen: !!document.documentElement.requestFullscreen,
    pointerLock: 'requestPointerLock' in Element.prototype,
  };
  const problems = [];
  if (needWebGL2 && !webgl2) problems.push(webgl ? 'This browser only supports WebGL 1; the game needs WebGL 2.' : 'This browser has no WebGL (3D graphics). Enable hardware acceleration or try another browser.');
  if (!caps.storage) problems.push('Settings will not be saved (private window or storage disabled).');
  return { ...caps, problems, ok: !(needWebGL2 && !webgl2) };
}
