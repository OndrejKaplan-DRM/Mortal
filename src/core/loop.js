// loop.js — pevný krok 60 Hz s akumulátorem; vykreslení s rAF. Pauza, zpomalení a krokování pro vývojáře.

import { TICK_HZ } from '../config.js';

const STEP_MS = 1000 / TICK_HZ;
const MAX_CATCHUP = 5; // po zaseknutí nedohánět víc než 5 snímků (spirála smrti)

export function createLoop({ step, render, onStats }) {
  let acc = 0;
  let last = 0;
  let raf = 0;
  let running = false;
  let timeScale = 1;
  let paused = false;
  let stepOnce = 0;
  const times = new Float32Array(120);
  let ti = 0;

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(250, now - (last || now));
    last = now;
    times[ti++ % times.length] = dt;
    if (!paused) acc += dt * timeScale;
    let n = 0;
    while (acc >= STEP_MS && n < MAX_CATCHUP) {
      step();
      acc -= STEP_MS;
      n++;
    }
    if (n === MAX_CATCHUP) acc = 0;
    while (stepOnce > 0) { step(); stepOnce--; }
    render(acc / STEP_MS);
    if (onStats && ti % 30 === 0) onStats(stats());
  }

  function stats() {
    const arr = Array.from(times).filter((x) => x > 0).sort((a, b) => a - b);
    const p95 = arr[Math.floor(arr.length * 0.95)] || 0;
    const avg = arr.reduce((a, b) => a + b, 0) / Math.max(1, arr.length);
    return { fps: avg ? 1000 / avg : 0, p95, avg };
  }

  function onVisibility() {
    last = 0; // po návratu na kartu se čas nepropadne
    acc = 0;
  }

  return {
    start() {
      if (running) return;
      running = true;
      last = 0;
      document.addEventListener('visibilitychange', onVisibility);
      raf = requestAnimationFrame(frame);
    },
    stop() {
      running = false;
      cancelAnimationFrame(raf);
      document.removeEventListener('visibilitychange', onVisibility);
    },
    setTimeScale(s) { timeScale = s; },
    get timeScale() { return timeScale; },
    setPaused(p) { paused = p; acc = 0; },
    get paused() { return paused; },
    step(n = 1) { stepOnce += n; },
    stats,
  };
}
