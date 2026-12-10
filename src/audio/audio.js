// audio.js — Web Audio: sběrnice (celkem, hudba, efekty, hlasatel, prostředí), banka zvuků s variantami,
// ducking hudby pod hlasatelem, smyčky prostředí arény (vodopád, vítr, oheň).
// Banka: assets/sfx/bank.json { events: { jméno: { files: [...], vol, pitch: [min,max], bus, loop, minGapMs } } }.
// Sběrnice v bance: sfx | voice (hlasatel, ztlumí hudbu) | voice2 a ui (= sfx) | ambient.

import { createRng } from '../core/rng.js';

export function createAudio(settings) {
  let ctx = null;
  let buses = null;
  const buffers = new Map();
  let bank = { events: {} };
  let base = 'assets';
  const rng = createRng(4242); // jen výběr variant, mimo simulaci
  let music = null;
  const lastPlay = new Map();
  const loops = []; // běžící smyčky prostředí
  const BUS_ALIAS = { voice2: 'sfx', ui: 'sfx' };
  const busOf = (e) => buses[BUS_ALIAS[e.bus] || e.bus || 'sfx'] || buses.sfx;

  function ensure() {
    if (ctx) return ctx;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC({ latencyHint: 'interactive' });
    const master = ctx.createGain();
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -10;
    comp.ratio.value = 4;
    master.connect(comp).connect(ctx.destination);
    const mk = () => { const g = ctx.createGain(); g.connect(master); return g; };
    buses = { master, music: mk(), sfx: mk(), voice: mk(), ambient: mk() };
    applyVolumes();
    return ctx;
  }

  function applyVolumes() {
    if (!buses) return;
    const mute = settings.get('audio.mute');
    buses.master.gain.value = mute ? 0 : settings.get('audio.master');
    buses.music.gain.value = settings.get('audio.music');
    buses.sfx.gain.value = settings.get('audio.sfx');
    buses.voice.gain.value = settings.get('audio.voice') ?? 1;
    buses.ambient.gain.value = settings.get('audio.ambient') ?? 0.8;
  }
  settings.onChange((k) => { if (k.startsWith('audio.')) applyVolumes(); });

  async function load(file) {
    if (buffers.has(file)) return buffers.get(file);
    const p = (async () => {
      const res = await fetch(`${base}/sfx/${file}`);
      if (!res.ok) throw new Error(`${file}: ${res.status}`);
      const arr = await res.arrayBuffer();
      return ensure().decodeAudioData(arr);
    })();
    buffers.set(file, p);
    try {
      return await p;
    } catch (e) {
      buffers.delete(file);
      console.warn('Sound failed to load:', file, e.message);
      return null;
    }
  }

  function duck(amount = 0.35, ms = 900) {
    if (!buses) return;
    const g = buses.music.gain;
    const now = ctx.currentTime;
    const v = settings.get('audio.music');
    g.cancelScheduledValues(now);
    g.setValueAtTime(g.value, now);
    g.linearRampToValueAtTime(v * amount, now + 0.05);
    g.linearRampToValueAtTime(v, now + ms / 1000);
  }

  return {
    async init(assetBase, bankUrl) {
      base = assetBase;
      try {
        bank = await (await fetch(bankUrl)).json();
      } catch (e) {
        console.warn('Sound bank missing:', e.message);
      }
    },
    /** Odemkne zvuk po prvním gestu (prohlížeč) a předem načte zvuky událostí. */
    async unlock() {
      const c = ensure();
      if (c && c.state === 'suspended') await c.resume();
      const files = Object.values(bank.events).flatMap((e) => e.files || []);
      await Promise.all(files.map(load));
    },
    play(event, { vol = 1, pan = 0, rate = 1 } = {}) {
      const e = bank.events[event];
      if (!e || !ensure()) return;
      const now = performance.now();
      if (now - (lastPlay.get(event) || 0) < (e.minGapMs ?? 30)) return; // bez kulometu
      lastPlay.set(event, now);
      const file = rng.pick(e.files);
      const b = buffers.get(file);
      if (!b) { load(file); return; }
      b.then((buf) => {
        if (!buf) return;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        const [p0, p1] = e.pitch || [0.97, 1.03];
        src.playbackRate.value = rate * (p0 + rng.next() * (p1 - p0));
        const g = ctx.createGain();
        g.gain.value = vol * (e.vol ?? 1);
        const p = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
        if (p) { p.pan.value = Math.max(-1, Math.min(1, pan)); src.connect(g).connect(p).connect(busOf(e)); } else src.connect(g).connect(busOf(e));
        if (e.bus === 'voice') duck();
        src.start();
      });
    },
    /** Spustí smyčky prostředí (události s loop) s pozvolným náběhem; předchozí zastaví. */
    async ambient(events = []) {
      this.stopAmbient();
      if (!ensure()) return;
      for (const name of events) {
        const e = bank.events[name];
        if (!e) continue;
        const buf = await load(rng.pick(e.files));
        if (!buf || !ctx) continue;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.loop = true;
        const g = ctx.createGain();
        g.gain.setValueAtTime(0, ctx.currentTime);
        g.gain.linearRampToValueAtTime(e.vol ?? 0.5, ctx.currentTime + 1.5);
        src.connect(g).connect(busOf({ bus: 'ambient' }));
        src.start(0, rng.next() * buf.duration);
        loops.push({ src, g });
      }
    },
    stopAmbient() {
      for (const l of loops.splice(0)) {
        try {
          l.g.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.3);
          l.src.stop(ctx.currentTime + 0.35);
        } catch (e) { /* už zastaveno */ }
      }
    },
    /** Hraje soubor (zvukový prohlížeč). */
    async playFile(file) {
      const buf = await load(file);
      if (!buf) return;
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.connect(buses.sfx);
      src.start();
    },
    async music(url, { loop = true } = {}) {
      if (!ensure()) return;
      this.stopMusic();
      const el = new Audio(url);
      el.loop = loop;
      el.crossOrigin = 'anonymous';
      const node = ctx.createMediaElementSource(el);
      node.connect(buses.music);
      music = { el, node };
      try { await el.play(); } catch (e) { console.warn('Music did not start:', e.message); }
    },
    stopMusic() {
      if (!music) return;
      music.el.pause();
      music.node.disconnect();
      music = null;
    },
    get bank() { return bank; },
    get ready() { return !!ctx && ctx.state === 'running'; },
    dispose() { this.stopAmbient(); this.stopMusic(); ctx?.close(); ctx = null; },
  };
}
