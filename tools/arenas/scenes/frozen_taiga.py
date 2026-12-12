"""Frozen Taiga (Sibiř): mýtina v zasněžené tajze za polární noci, polární záře, smrky pod sněhem,
srub s oknem, ohniště, sněžení a vítr."""
import math

import numpy as np

META = {
    "id": "frozen-taiga", "name": "Frozen Taiga", "seed": 31,
    "fighterTint": [0.8, 0.88, 1.0], "music": "fight",
    "ambient": ["amb_blizzard", "amb_wolves", "amb_fire", "amb_ice_crack"],
    "particles": [{"kind": "snow", "count": 220, "depth": [0.2, 1.5], "wind": [0.5, 0], "speed": [0.6, 1.2]}],
    "motion": {"pulse": [{"layer": "aurora", "pulse": [0.7, 0.3, 0.007]}],
                       "mist": [{"after": "ridge", "y": [185, 300], "color": [0.72, 0.82, 0.95], "alpha": 0.33, "pulse": [0.72, 0.28, 0.01]}]},
}


def build(K):
    K.sky_color(zenith=(0.003, 0.006, 0.02), horizon=(0.02, 0.04, 0.07), ground=(0.0, 0.0, 0.0))
    K.stars(380, rows=(0, 150))
    K.fog((0.06, 0.09, 0.14), density=0.018, start=10)
    K.sun(25, -150, energy=0.9, color=(0.55, 0.7, 1.0), angle=2)
    K.sun(40, 30, energy=0.25, color=(0.4, 0.6, 0.9), angle=10)
    snow = K.tex("snow_02", scale=0.35, tint=(0.85, 0.9, 1.0), bump=0.8, rough=0.6)
    land = K.tex("snow_02", scale=0.08, tint=(0.8, 0.86, 1.0), bump=0.6, rough=0.6)
    needles = K.mat("needles", (0.03, 0.07, 0.05), rough=0.9, noise=0.6, noise_scale=9, bump=1.0)
    snowm = K.mat("snowcap", (0.8, 0.85, 0.95), rough=0.6, noise=0.2, noise_scale=6)
    logs = K.tex("bark_brown_02", scale=0.8, tint=(0.6, 0.5, 0.4), bump=1.0)
    window = K.mat("window", (1, 0.7, 0.3), emit=(1.0, 0.6, 0.25), strength=6.0)
    aur_g = K.mat("aurora_g", (0, 0, 0), emit=(0.15, 1.0, 0.45), strength=3.5, alpha=0.75, noise=0.5, noise_scale=0.01)
    aur_v = K.mat("aurora_v", (0, 0, 0), emit=(0.5, 0.3, 1.0), strength=2.5, alpha=0.6, noise=0.5, noise_scale=0.01)
    rng = np.random.default_rng(41)
    K.band("aurora", 0.004)
    y = K.depth(0.004)
    for k, (mat, z0, amp) in enumerate(((aur_g, 260, 50), (aur_v, 330, 35), (aur_g, 200, 30))):
        xs = np.linspace(-K.span(0.004), K.span(0.004), 40)
        pts = [(float(x), z0 + amp * math.sin(x * 0.004 + k)) for x in xs]
        top = [(x, z + 130 + 40 * math.sin(x * 0.009 + k * 2)) for x, z in pts]
        K.prism(pts + top[::-1], y + k * 40, 5, mat)
    K.band("ridge", 0.02)
    K.ridge(-K.span(0.02), K.span(0.02), K.depth(0.02), 40, -25, (12, 40), land, seed=42, step=8)

    def forest(band, y0, y1):
        f = 6.28 / ((y0 + y1) / 2 + 6.28)
        n = 22 if y0 < 20 else 34
        for i in range(n):
            yy = rng.uniform(y0, y1)
            x = rng.uniform(-K.span(f), K.span(f))
            if abs(x) < 6 and yy < 16:
                continue  # mýtina uprostřed
            h = rng.uniform(9, 16)
            K.fir((x, yy, 0), h, h * 0.22, needles, tiers=7, snow=snowm, seed=int(yy * 7 + i))
    K.terrain(land, splits=(6.0, 16.0, 40.0, 160.0), fn=lambda X, Y: 0.25 * np.sin(X * 0.2) * np.sin(Y * 0.3), objs=forest)
    K.band("cabin", 0.36)
    y = K.depth(0.36)
    for i in range(7):  # srub z kulatin
        K.tube([(-17.5, y + 0.0, 0.2 + i * 0.36), (-11.5, y, 0.2 + i * 0.36)], 0.18, logs, segs=10)
    K.prism([(-3.6, 0), (3.6, 0), (0, 2.2)], y - 2.5, 5.0, snowm, x=-14.5, z=2.6)
    K.box((-14.5, y - 2.6, 1.3), (1.0, 0.1, 0.8), window)
    K.light((-14.5, y - 3.5, 1.3), 120, (1.0, 0.6, 0.25), radius=0.6)
    K.band("fire", 0.66)
    y = K.depth(0.66)
    for k in range(6):  # ohniště: kameny v kruhu
        a = k * math.pi / 3
        K.rock((9 + math.cos(a) * 0.55, y + math.sin(a) * 0.4, 0.08), (0.2, 0.18, 0.14), K.mat("hearth", (0.25, 0.24, 0.24), rough=0.9), seed=k)
    K.fire((9, y, 0.1), h=0.7, energy=260, color=(1.0, 0.5, 0.18))
    K.band("floor", 0.5)
    K.ground(snow, y0=-1.6, fn=lambda X, Y: 0.05 * np.sin(X * 0.7) * np.sin(Y * 0.9))
