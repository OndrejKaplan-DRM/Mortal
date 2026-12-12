"""Sunward Rim (povrch Merkuru; gravitace jako všude): šedá rozpraskaná pláň s krátery pod černou oblohou,
obří slunce těsně nad obzorem, tvrdé stíny, žhnoucí okraje kamenů, hvězdy."""
import math

import numpy as np

META = {
    "id": "sunward-rim", "name": "Sunward Rim of Mercury", "seed": 27,
    "fighterTint": [1.0, 0.95, 0.88], "music": "fight",
    "ambient": ["amb_space_hum", "amb_crackle", "amb_radio"],
    "particles": [{"kind": "ember", "count": 30, "depth": [0.3, 1.3], "wind": [0.02, 0], "speed": [0.05, 0.2], "color": [1.0, 0.8, 0.5]}],
    "motion": {"twinkle": [{"layer": "sky", "n": 16, "rows": [0, 160], "color": [0.95, 0.97, 1.0]}],
                      "pulse": [{"layer": "sun", "pulse": [0.88, 0.12, 0.02]}],
                      "mist": [{"after": "ridge", "y": [170, 262], "color": [1.0, 0.8, 0.6], "alpha": 0.18, "pulse": [0.6, 0.4, 0.03]}]},
}


def build(K):
    K.sky_color(zenith=(0.0, 0.0, 0.002), horizon=(0.02, 0.018, 0.015), ground=(0.0, 0.0, 0.0), strength=1.0)
    K.stars(700, rows=(0, 170))
    K.sun(6, -170, energy=6.0, color=(1.0, 0.93, 0.82), angle=0.8)  # nízko a proti kameře: dlouhé stíny k nám
    K.sun(40, 30, energy=0.25, color=(0.6, 0.65, 0.8), angle=10)
    regolith = K.tex("aerial_rocks_02", scale=0.2, tint=(0.5, 0.48, 0.46), bump=1.4, rough=0.95)
    land = K.tex("aerial_rocks_02", scale=0.05, tint=(0.45, 0.43, 0.42), bump=1.2, rough=0.95)
    sun = K.mat("sun", (1, 1, 1), emit=(1.0, 0.92, 0.75), strength=12.0)
    corona = K.mat("corona", (1, 0.8, 0.5), emit=(1.0, 0.75, 0.4), strength=1.6, alpha=0.35)
    rng = np.random.default_rng(17)
    K.band("sun", 0.004)
    y = K.depth(0.004)
    K.sphere((-260, y, 40), 140, sun)
    K.sphere((-260, y + 10, 40), 210, corona)
    K.glow((-260, y, 40), 520, (1.0, 0.85, 0.6), 0.5, 0.01)
    craters = [(rng.uniform(-60, 60), rng.uniform(16, 160), rng.uniform(4, 16)) for _ in range(18)]

    def hfn(X, Y):
        h = 0.3 * np.sin(X * 0.07) * np.cos(Y * 0.05)
        for cx, cy, r in craters:
            d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / r
            h += np.where(d < 1, -0.35 * r * (1 - d ** 2), 0.12 * r * np.exp(-((d - 1) ** 2) * 18))
        return h
    K.terrain(land, splits=(6.0, 14.0, 34.0, 220.0), res=(0.8, 1.5, 4.0), fn=hfn)
    K.band("ridge", 0.02)
    K.ridge(-K.span(0.02), K.span(0.02), K.depth(0.02), 40, -20, (8, 30), land, seed=19, step=14)
    K.band("floor", 0.5)
    K.ground(regolith, y0=-1.6, fn=lambda X, Y: 0.03 * np.sin(X * 1.7) * np.cos(Y * 2.1))
    K.band("stones", 0.72)
    for i in range(12):
        K.model("boulder_01", (rng.uniform(-16, 16), K.depth(0.72) + rng.uniform(-0.5, 0.5), 0), rot=rng.uniform(0, 360),
                scale=rng.uniform(0.15, 0.5), tint=(0.7, 0.68, 0.66))
