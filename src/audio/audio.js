// audio.js — Web Audio: sběrnice (celkem, hudba, efekty, hlas), banka zvuků s variantami, ducking hudby pod hlasatelem.
// Banka: assets/sfx/bank.json { events: { jméno: { files: [...], vol, pitch: [min,max], bus } } }.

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
    buses = { master, music: mk(), sfx: mk(), voice: mk() };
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
      console.warn('Zvuk se nenačetl:', file, e.message);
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
        console.warn('Banka zvuků chybí:', e.message);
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
        if (p) { p.pan.value = Math.max(-1, Math.min(1, pan)); src.connect(g).connect(p).connect(buses[e.bus || 'sfx']); } else src.connect(g).connect(buses[e.bus || 'sfx']);
        if ((e.bus || 'sfx') === 'voice') duck();
        src.start();
      });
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
      try { await el.play(); } catch (e) { console.warn('Hudba nehraje:', e.message); }
    },
    stopMusic() {
      if (!music) return;
      music.el.pause();
      music.node.disconnect();
      music = null;
    },
    get bank() { return bank; },
    get ready() { return !!ctx && ctx.state === 'running'; },
    dispose() { this.stopMusic(); ctx?.close(); ctx = null; },
  };
}
