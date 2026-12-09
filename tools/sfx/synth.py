"""Vlastní syntetizované zvuky (numpy): gong kola, temné rány, nabíjení zvláštního úderu, dron „FINISH HIM“, tep.

python3 tools/sfx/synth.py  -> assets/sfx/synth/*.ogg + záznamy v manifest.json (own: true, CC-BY-4.0)
Deterministické (pevné semínko), takže opakované spuštění dá stejné soubory.
"""
import json
import os
import subprocess

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sfx")
rng = np.random.default_rng(2026)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def lowpass(x, cutoff):
    """Jednopólová dolní propust (opakovaná 2× pro strmost)."""
    a = np.exp(-2 * np.pi * cutoff / SR)
    for _ in range(2):
        y = np.empty_like(x)
        acc = 0.0
        for i in range(len(x)):
            acc = (1 - a) * x[i] + a * acc
            y[i] = acc
        x = y
    return x


def gong(f0, sec=6.0):
    t = t_axis(sec)
    ratios = [1.0, 1.48, 1.97, 2.43, 2.92, 3.51, 4.18, 5.37, 6.8]
    y = np.zeros_like(t)
    for k, r in enumerate(ratios):
        amp = 0.9 / (1 + k * 0.7)
        dec = sec / (1.2 + k * 0.6)
        beat = 1 + 0.004 * (k + 1)
        y += amp * np.exp(-t / dec) * (np.sin(2 * np.pi * f0 * r * t) + 0.5 * np.sin(2 * np.pi * f0 * r * beat * t + k))
    swell = 1 - np.exp(-t / 0.02)
    strike = rng.normal(0, 1, len(t)) * np.exp(-t / 0.03) * 0.6
    return y * swell + lowpass(strike, 2500)


def boom(f_hi=110, f_lo=38, sec=1.4):
    t = t_axis(sec)
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.45)
    hit = lowpass(rng.normal(0, 1, len(t)) * np.exp(-t / 0.05), 900) * 1.5
    return np.tanh((body + hit) * 1.6)


def power(sec=0.8, base=110):
    t = t_axis(sec)
    sweep = base * (1 + 3 * (t / sec) ** 1.5)
    ph = 2 * np.pi * np.cumsum(sweep) / SR
    saw = sum(np.sin(ph * k) / k for k in range(1, 9))
    noise = lowpass(rng.normal(0, 1, len(t)), 3000) * (t / sec)
    env = np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - sec * 0.75) / 0.06)
    return (saw * 0.5 + noise * 0.6) * env


def drone(sec=3.5):
    t = t_axis(sec)
    y = np.zeros_like(t)
    for f in (55, 55.4, 82.4, 82.9, 110.2):
        y += sum(np.sin(2 * np.pi * f * k * t + rng.random() * 6) / k for k in range(1, 7))
    env = np.minimum(1, (t / (sec * 0.6)) ** 2) * np.exp(-np.maximum(0, t - sec * 0.8) / 0.2)
    return lowpass(y, 1200) * env


def heartbeat():
    t = t_axis(0.9)
    y = np.zeros_like(t)
    for t0, a in ((0.0, 1.0), (0.22, 0.75)):
        tt = np.clip(t - t0, 0, None)
        y += a * np.sin(2 * np.pi * 52 * tt) * np.exp(-tt / 0.07) * (t >= t0)
    return lowpass(y, 400)


def write(name, y, items, tags, what):
    y = np.asarray(y, np.float64)
    y = y / max(1e-9, np.abs(y).max()) * 0.89
    rel = f"synth/{name}.ogg"
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libopus", "-b:a", "48k", path], input=y.astype(np.float32).tobytes(), check=True)
    items.append({"file": rel, "category": "synth", "license": "CC-BY-4.0", "author": "Kristína (Claude) – tools/sfx/synth.py",
                  "source": "vlastní výstup", "orig": what, "dur": round(len(y) / SR, 3), "tags": tags, "own": True})
    print(rel, round(len(y) / SR, 2))


def main():
    items = []
    for i, f0 in enumerate((92, 110, 138)):
        write(f"gong_{i + 1}", gong(f0), items, ["gong", "round"], f"gong f0={f0} Hz")
    for i, (hi, lo) in enumerate(((120, 36), (95, 32), (150, 45))):
        write(f"boom_{i + 1}", boom(hi, lo), items, ["boom", "impact"], f"rána {hi}->{lo} Hz")
    for i, base in enumerate((90, 130)):
        write(f"power_{i + 1}", power(base=base), items, ["special"], f"nabíjení od {base} Hz")
    write("finish_drone", drone(), items, ["finish"], "temný dron")
    write("heartbeat", heartbeat(), items, ["heart"], "tep")
    mpath = os.path.join(OUT, "manifest.json")
    doc = json.load(open(mpath, encoding="utf-8"))
    sounds = [s for s in doc["sounds"] if not s["file"].startswith("synth/")] + items
    sounds.sort(key=lambda s: s["file"])
    cats = {}
    for s in sounds:
        cats[s["category"]] = cats.get(s["category"], 0) + 1
    doc.update({"count": len(sounds), "categories": dict(sorted(cats.items())), "sounds": sounds})
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=0)
    print("zvuků celkem", len(sounds))


if __name__ == "__main__":
    main()
