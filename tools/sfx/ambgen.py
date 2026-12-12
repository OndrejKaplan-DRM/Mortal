"""Zvuky prostředí nových arén syntézou (2026-12-11): vítr, vánice, vlny, řeka, hmyz, ptáci, racci, vrány,
vlci, psi, zvony, sbor, kapky, řetězy, bublání kyseliny, hučení, rádio, praskání ledu a kovu.

/home/claude/venv-bl/bin/python tools/sfx/ambgen.py  -> assets/sfx/ambience/gen_*.ogg + záznamy v manifest.json
Smyčky (gen_*_loop) mají plynulý přechod konec → začátek; jednorázové zvuky jsou krátké a doznívají v ozvěně.
Deterministické (pevná semínka). Vlastní výstup, CC-BY-4.0.
"""
import json
import os
import subprocess

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sfx")
R = np.random.default_rng(1211)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec, color="white"):
    n = R.standard_normal(int(sec * SR))
    if color == "pink":
        n = sosfilt(butter(1, 600, "low", fs=SR, output="sos"), n) * 2 + n * 0.25
    if color == "brown":
        n = np.cumsum(n)
        n = sosfilt(butter(1, 20, "high", fs=SR, output="sos"), n)
    return n / (np.abs(n).max() + 1e-9)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def lfo(sec, rate, depth=1.0, phase=0.0, smooth=True):
    """Pomalá náhodná modulace (vítr, poryvy): součet sinů s náhodnými fázemi, 0..1."""
    t = t_axis(sec)
    y = np.zeros_like(t)
    for k, w in ((1, 1.0), (2.3, 0.5), (4.7, 0.25)):
        y += w * np.sin(2 * np.pi * rate * k * t + R.uniform(0, 6.28) + phase)
    y = (y - y.min()) / (y.max() - y.min() + 1e-9)
    return 1 - depth + depth * y


def loopable(y, fade=1.5):
    """Smyčka: konec se prolne do začátku (crossfade), délka se o fade zkrátí."""
    n = int(fade * SR)
    a = np.linspace(0, 1, n)
    out = y[n:].copy()
    out[-n:] = out[-n:] * (1 - a) + y[:n] * a
    return out


def env(sec, attack, release, curve=2.0):
    t = t_axis(sec)
    e = np.minimum(1, t / max(attack, 1e-4)) * np.clip((sec - t) / max(release, 1e-4), 0, 1) ** curve
    return e


def reverb(y, sec=1.8, wet=0.35, damp=3000):
    ir = noise(sec) * np.exp(-t_axis(sec) / (sec / 5))
    ir = lp(ir, damp)
    ir /= np.abs(ir).sum() / 40
    w = fftconvolve(y, ir)[: len(y) + int(sec * SR * 0.5)]
    dry = np.pad(y, (0, len(w) - len(y)))
    return dry * (1 - wet) + w * wet


def chirp(sec, f0, f1, shape=1.0):
    t = t_axis(sec)
    f = f0 + (f1 - f0) * (t / sec) ** shape
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def place(total, events):
    """Poskládá jednotlivé zvuky do stopy: events = [(čas s, signál)]."""
    y = np.zeros(int(total * SR) + SR * 4)
    for t0, s in events:
        i = int(t0 * SR)
        y[i:i + len(s)] += s[: len(y) - i]
    return y


def formant(src, freqs, bws, gains):
    return sum(g * bp(src, max(40, f - b / 2), f + b / 2) for f, b, g in zip(freqs, bws, gains))


def saw(f, sec, vib=0.0, rate=5.0):
    t = t_axis(sec)
    ph = np.cumsum(f * (1 + vib * np.sin(2 * np.pi * rate * t)) / SR)
    return 2 * (ph % 1) - 1


def bell(f0, sec=5.0, bright=1.0):
    t = t_axis(sec)
    y = np.zeros_like(t)
    for r, a, d in ((0.5, 0.5, 1.6), (1.0, 1.0, 1.0), (1.183, 0.6, 0.8), (1.506, 0.45, 0.6), (2.0, 0.35, 0.5),
                    (2.514, 0.25 * bright, 0.35), (2.662, 0.2 * bright, 0.3), (3.34, 0.12 * bright, 0.2)):
        y += a * np.sin(2 * np.pi * f0 * r * t + R.uniform(0, 6)) * np.exp(-t / (sec * d / 3))
    return y * np.minimum(1, t / 0.004)


# ------------------------------------------------------------------------------------------------ zvuky

def wind(sec=20, lo=150, hi=900, gust=0.6, whistle=0.0):
    n = noise(sec + 2, "pink")
    y = bp(n, lo, hi) * lfo(sec + 2, 0.08, gust)
    if whistle:
        f = 520 + 260 * lfo(sec + 2, 0.05)
        w = np.sin(2 * np.pi * np.cumsum(f) / SR) * bp(noise(sec + 2), 300, 1200) * whistle
        y += w * lfo(sec + 2, 0.11, 0.9)
    return loopable(y, 2.0)


def acid(sec=18):
    y = lp(noise(sec + 2, "brown"), 220) * 0.5
    ev = []
    for _ in range(int(sec * 5)):
        d = R.uniform(0.04, 0.16)
        b = chirp(d, R.uniform(90, 200), R.uniform(250, 600), 0.6) * env(d, 0.003, d * 0.8)
        ev.append((R.uniform(0, sec), b * R.uniform(0.2, 0.7)))
    y = y + lp(place(sec + 2, ev)[: len(y)], 1800)
    return loopable(y, 2.0)


def hum(sec=16, base=50):
    t = t_axis(sec + 2)
    y = sum(a * np.sin(2 * np.pi * base * k * t) for k, a in ((1, 1.0), (2, 0.5), (3, 0.3), (5, 0.12)))
    y = y * (0.8 + 0.2 * lfo(sec + 2, 0.1)) + lp(noise(sec + 2), 300) * 0.3
    return loopable(y, 2.0)


def choir(sec=18):
    """Bezslovný sbor „aah“ (akord a moll, pomalé nádechy): pila přes formanty samohlásky a."""
    y = np.zeros(int((sec + 2) * SR))
    for f in (110, 164.8, 220, 261.6, 329.6):
        s = saw(f * R.uniform(0.997, 1.003), sec + 2, vib=0.006, rate=R.uniform(4.5, 5.5))
        y += formant(s, (800, 1150, 2900), (110, 130, 250), (1.0, 0.55, 0.2)) * lfo(sec + 2, 0.07, 0.6)
    return loopable(reverb(y, 2.5, 0.5)[: int((sec + 2) * SR)], 2.0)


def room(sec=18):
    y = lp(noise(sec + 2, "brown"), 300) * 0.6 + bp(noise(sec + 2, "pink"), 200, 1200) * 0.08
    t = t_axis(sec + 2)
    y += 0.1 * (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t)) * lfo(sec + 2, 0.04, 0.8)
    return loopable(y, 2.0)


def insects(sec=16):
    y = np.zeros(int((sec + 2) * SR))
    t = t_axis(sec + 2)
    for _ in range(9):
        f = R.uniform(3200, 7000)
        am = (np.sin(2 * np.pi * R.uniform(18, 45) * t) > R.uniform(0.2, 0.6)).astype(float)
        am = lp(am, 300)
        y += np.sin(2 * np.pi * f * t) * am * lfo(sec + 2, R.uniform(0.05, 0.2), 0.9) * R.uniform(0.2, 0.6)
    y += bp(noise(sec + 2, "pink"), 800, 4000) * 0.1 * lfo(sec + 2, 0.1, 0.8)
    return loopable(y, 2.0)


def river(sec=16):
    n = noise(sec + 2)
    y = bp(n, 300, 2600) * (0.7 + 0.3 * lfo(sec + 2, 0.6, 1.0)) + lp(noise(sec + 2, "brown"), 300) * 0.4
    return loopable(y, 2.0)


def waves(sec=20):
    t = t_axis(sec + 2)
    sw = np.clip(np.sin(2 * np.pi * t / 6.5) * 0.5 + 0.5, 0, 1) ** 2
    y = lp(noise(sec + 2, "pink"), 1400) * (0.2 + sw) + hp(noise(sec + 2), 3000) * 0.15 * np.roll(sw, int(0.8 * SR))
    return loopable(y, 2.0)


def drone(sec=16, f=40):
    t = t_axis(sec + 2)
    y = np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.5 * t + 1) + 0.3 * np.sin(2 * np.pi * (f * 2 + 0.3) * t)
    y = y * lfo(sec + 2, 0.05, 0.5) + bp(noise(sec + 2), 80, 400) * 0.3
    return loopable(y, 2.0)


def rumble(sec=18):
    y = lp(noise(sec + 2, "brown"), 110) * lfo(sec + 2, 0.07, 0.7)
    return loopable(y, 2.0)


def sand(sec=16):
    y = hp(noise(sec + 2), 4500) * lfo(sec + 2, 0.15, 0.9) * 0.5 + bp(noise(sec + 2, "pink"), 200, 900) * lfo(sec + 2, 0.06, 0.7)
    return loopable(y, 2.0)


# jednorázové
def crow():
    ev = []
    for k in range(R.integers(2, 4)):
        d = R.uniform(0.25, 0.4)
        s = saw(R.uniform(520, 650), d, 0.03, 30) + 0.4 * noise(d)
        s = formant(s, (1100, 1700, 2600), (300, 400, 500), (1, 0.6, 0.3)) * env(d, 0.01, 0.2)
        ev.append((k * 0.5, s))
    return reverb(lp(place(2.2, ev), 3500), 1.6, 0.4)


def far_cry():
    d = 1.6
    f = 640 * (1 - 0.35 * (t_axis(d) / d)) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t_axis(d)))
    s = 2 * ((np.cumsum(f) / SR) % 1) - 1
    s = formant(s, (750, 1100, 2500), (150, 200, 300), (1, 0.5, 0.2)) * env(d, 0.1, 0.9)
    return reverb(lp(s, 1500), 2.8, 0.7) * 0.6


def drip():
    d = 0.25
    s = chirp(d, R.uniform(1600, 2400), R.uniform(900, 1300), 0.4) * env(d, 0.001, 0.2, 3)
    return reverb(s, 1.5, 0.5)


def chains():
    ev = []
    for k in range(R.integers(5, 10)):
        d = 0.08
        s = sum(np.sin(2 * np.pi * R.uniform(2000, 6500) * t_axis(d)) for _ in range(3)) * env(d, 0.0005, 0.07, 3)
        ev.append((k * R.uniform(0.05, 0.15), s))
    return reverb(place(1.6, ev), 1.2, 0.35)


def bell_shot(f0, sec=5.0, bright=1.0):
    return reverb(bell(f0, sec, bright), 2.4, 0.35)


def birds(kind="dawn"):
    ev = []
    t0 = 0.0
    for k in range(R.integers(4, 9)):
        d = R.uniform(0.06, 0.18)
        if kind == "dawn":
            s = chirp(d, R.uniform(2500, 4200), R.uniform(3500, 6000), R.uniform(0.5, 2)) * env(d, 0.005, d * 0.6)
        else:  # tropičtí: houkání a trylky
            d = R.uniform(0.15, 0.4)
            s = chirp(d, R.uniform(700, 1200), R.uniform(1400, 2600), 2.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t_axis(d)))
            s *= env(d, 0.02, d * 0.5)
        ev.append((t0, s * R.uniform(0.5, 1)))
        t0 += d + R.uniform(0.03, 0.2)
    return reverb(place(t0 + 0.5, ev), 1.0, 0.25)


def radio():
    ev = [(0, bp(noise(0.5), 900, 3000) * env(0.5, 0.01, 0.2))]
    for k in range(R.integers(2, 5)):
        ev.append((0.6 + k * 0.22, np.sin(2 * np.pi * 1320 * t_axis(0.12)) * env(0.12, 0.003, 0.02) * 0.5))
    return place(2.0, ev)


def gust():
    d = 3.0
    return bp(noise(d, "pink"), 300, 1800) * env(d, 1.2, 1.5, 1.5)


def crackle():
    ev = [(R.uniform(0, 1.2), hp(noise(0.01), 2000) * R.uniform(0.3, 1)) for _ in range(40)]
    return reverb(place(1.5, ev), 0.6, 0.3)


def creak(f0=55):
    d = 1.8
    s = saw(f0 * 1.0, d, 0.05, 3)
    s = formant(s, (320, 640, 1300), (80, 120, 200), (1, 0.7, 0.3)) * env(d, 0.3, 0.6)
    clicks = place(d, [(t, hp(noise(0.004), 1500)) for t in np.cumsum(R.uniform(0.02, 0.06, 40)) if t < d])[: len(s)]
    return reverb(s + clicks * 0.3, 1.2, 0.3)


def bark():
    ev = []
    for k in range(R.integers(2, 4)):
        d = 0.18
        s = formant(noise(d) * 0.6 + saw(R.uniform(280, 360), d) * 0.6, (500, 1300, 2400), (150, 250, 400), (1, 0.6, 0.3))
        ev.append((k * 0.35, s * env(d, 0.005, 0.12)))
    return reverb(lp(place(1.5, ev), 2500), 2.0, 0.6) * 0.7


def gull():
    ev = []
    for k in range(R.integers(2, 4)):
        d = R.uniform(0.25, 0.4)
        s = chirp(d, 2100, 1400, 0.7) + 0.3 * noise(d)
        s = formant(s, (1800, 2600), (500, 600), (1, 0.6)) * env(d, 0.02, 0.15)
        ev.append((k * 0.45, s))
    return reverb(place(1.8, ev), 1.0, 0.3)


def howl():
    d = 3.2
    t = t_axis(d)
    f = 420 + 230 * np.sin(np.pi * np.clip(t / d * 1.2, 0, 1)) ** 0.7
    f *= 1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)
    ph = np.cumsum(f) / SR
    s = np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph) + 0.1 * np.sin(6 * np.pi * ph)
    return reverb(s * env(d, 0.4, 1.2), 3.0, 0.6) * 0.6


def ice_crack():
    s = hp(noise(0.02), 1500) * 2
    ring = sum(np.sin(2 * np.pi * R.uniform(900, 3200) * t_axis(0.6)) * np.exp(-t_axis(0.6) / 0.12) for _ in range(4)) * 0.3
    thump = np.sin(2 * np.pi * 60 * t_axis(0.3)) * np.exp(-t_axis(0.3) / 0.08)
    return reverb(place(1.0, [(0, s), (0.005, ring), (0, thump)]), 1.5, 0.4)


def vulture():
    d = 0.7
    s = formant(noise(d) * 0.7 + saw(R.uniform(300, 380), d, 0.08, 12) * 0.5, (900, 1600, 2700), (300, 400, 500), (1, 0.7, 0.4))
    return reverb(s * env(d, 0.05, 0.4), 1.4, 0.4) * 0.8


# ------------------------------------------------------------------------------------------------ výstup

SOUNDS = {
    "gen_wind_chasm_loop": (lambda: wind(20, 120, 700, 0.7, 0.25), "vítr nad propastí, hvízdání"),
    "gen_acid_loop": (acid, "bublání kyseliny"),
    "gen_hum_loop": (hum, "hučení 50 Hz"),
    "gen_room_loop": (room, "tichý chrám, varhanní podtón"),
    "gen_choir_loop": (choir, "bezslovný sbor"),
    "gen_wind_temple_loop": (lambda: wind(18, 300, 2200, 0.5, 0.1), "horský vítr"),
    "gen_insects_loop": (insects, "hmyz v pralese"),
    "gen_river_loop": (river, "řeka"),
    "gen_wind_mars_loop": (lambda: wind(18, 400, 2600, 0.8), "řídký marsovský vítr"),
    "gen_space_loop": (drone, "dunění ve vakuu (stanice)"),
    "gen_rumble_loop": (rumble, "hřmění Venuše"),
    "gen_wind_scrap_loop": (lambda: wind(18, 200, 1500, 0.7), "vítr na skládce"),
    "gen_waves_loop": (waves, "vlny v přístavu"),
    "gen_blizzard_loop": (lambda: wind(18, 300, 3200, 0.9, 0.4), "vánice"),
    "gen_desert_loop": (sand, "pouštní vítr a písek"),
}
for i in range(3):
    SOUNDS[f"gen_crow_{i}"] = (crow, "vrána")
    SOUNDS[f"gen_cry_{i}"] = (far_cry, "vzdálený výkřik")
    SOUNDS[f"gen_drip_{i}"] = (drip, "kapka v kobce")
    SOUNDS[f"gen_chains_{i}"] = (chains, "řinčení řetězů")
    SOUNDS[f"gen_bird_dawn_{i}"] = (lambda: birds("dawn"), "ptáci za úsvitu")
    SOUNDS[f"gen_bird_jungle_{i}"] = (lambda: birds("jungle"), "tropičtí ptáci")
    SOUNDS[f"gen_radio_{i}"] = (radio, "rádio stanice")
    SOUNDS[f"gen_gust_{i}"] = (gust, "poryv")
    SOUNDS[f"gen_crackle_{i}"] = (crackle, "praskání")
    SOUNDS[f"gen_creak_{i}"] = (lambda: creak(R.uniform(40, 70)), "vrzání kovu a dřeva")
    SOUNDS[f"gen_bark_{i}"] = (bark, "vzdálení psi")
    SOUNDS[f"gen_gull_{i}"] = (gull, "racek")
    SOUNDS[f"gen_howl_{i}"] = (howl, "vlk")
    SOUNDS[f"gen_ice_{i}"] = (ice_crack, "praskání ledu")
    SOUNDS[f"gen_vulture_{i}"] = (vulture, "sup")
SOUNDS["gen_bell_cathedral"] = (lambda: bell_shot(98, 7.0, 0.8), "zvon katedrály")
SOUNDS["gen_bell_temple"] = (lambda: bell_shot(150, 6.0, 0.5), "chrámový zvon")
SOUNDS["gen_bell_ship"] = (lambda: bell_shot(620, 3.0, 1.2), "lodní zvon")


def write(name, y, items, what):
    y = np.asarray(y, np.float64)
    y = y / max(1e-9, np.abs(y).max()) * 0.89
    rel = f"ambience/{name}.ogg"
    path = os.path.join(OUT, rel)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libopus", "-b:a", "40k", path], input=y.astype(np.float32).tobytes(), check=True)
    items.append({"file": rel, "category": "ambience", "license": "CC-BY-4.0", "author": "Kristína (Claude) – tools/sfx/ambgen.py",
                  "source": "vlastní výstup", "orig": what, "dur": round(len(y) / SR, 3), "tags": ["ambience", "synth"], "own": True})


def main():
    items = []
    for name, (fn, what) in SOUNDS.items():
        write(name, fn(), items, what)
    mpath = os.path.join(OUT, "manifest.json")
    doc = json.load(open(mpath))
    keep = [s for s in doc["sounds"] if not s["file"].startswith("ambience/gen_")]
    doc["sounds"] = keep + items
    doc["count"] = len(doc["sounds"])
    cats = {}
    for x in doc["sounds"]:
        cats[x["category"]] = cats.get(x["category"], 0) + 1
    doc["categories"] = dict(sorted(cats.items()))
    json.dump(doc, open(mpath, "w"), ensure_ascii=False, indent=1)
    print(len(items), "zvuků")


if __name__ == "__main__":
    main()
