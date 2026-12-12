"""Red Plains (povrch Marsu; gravitace jako všude): rezavá kamenitá pláň, máslově růžové nebe, malé bledé
slunce, sopečný štít v oparu, balvany, anténa a modul opuštěné stanice, prach ve větru."""
import numpy as np

META = {
    "id": "red-plains", "name": "Red Plains of Mars", "seed": 26,
    "fighterTint": [1.0, 0.86, 0.74], "music": "fight",
    "ambient": ["amb_mars_wind", "amb_dust_gusts", "amb_radio"],
    "particles": [{"kind": "ember", "count": 90, "depth": [0.2, 1.4], "wind": [0.6, 0], "speed": [0.4, 1.0], "color": [0.85, 0.5, 0.3]}],
    "motion": {"mist": [{"after": "far", "y": [140, 250], "color": [0.78, 0.5, 0.36], "alpha": 0.3, "pulse": [0.72, 0.28, 0.009]},
                     {"after": "station", "y": [225, 335], "color": [0.74, 0.46, 0.32], "alpha": 0.2, "pulse": [0.7, 0.3, 0.014]},
                     {"after": "pebbles", "y": [300, 360], "color": [0.72, 0.45, 0.3], "alpha": 0.16, "pulse": [0.6, 0.4, 0.021]}]},
}


def build(K):
    K.sky_color(zenith=(0.16, 0.1, 0.075), horizon=(0.72, 0.5, 0.36), ground=(0.3, 0.16, 0.09), strength=1.0)
    K.fog((0.66, 0.45, 0.32), density=0.005, start=20)
    K.sun(22, -25, energy=2.8, color=(1.0, 0.88, 0.75), angle=0.5)
    soil = K.tex("cracked_red_ground", scale=0.25, tint=(0.95, 0.58, 0.36), bump=1.2)
    land = K.tex("cracked_red_ground", scale=0.08, tint=(0.95, 0.58, 0.36), bump=1.0)
    far = K.tex("aerial_rocks_02", scale=0.012, tint=(0.75, 0.42, 0.28), bump=1.0)
    metal = K.mat("station", (0.62, 0.62, 0.64), rough=0.45, metal=0.8, noise=0.4, noise_scale=6)
    sun = K.mat("sun_disc", (1, 1, 1), emit=(1.0, 0.96, 0.9), strength=5.0)
    rng = np.random.default_rng(13)
    K.band("far", 0.012)
    y = K.depth(0.012)
    K.sphere((150, y + 120, 75), 6, sun)
    K.ridge(-K.span(0.012), K.span(0.012), y, 80, -60, (55, 80), far, seed=14, step=40)

    def rocks(band, y0, y1):
        if y0 < 10:
            return
        for i in range(7 if y0 < 30 else 10):
            yy = rng.uniform(y0 + 2, y1 - 2)
            x = rng.uniform(-K.span(6.28 / (yy + 6.28)), K.span(6.28 / (yy + 6.28)))
            K.model("boulder_01", (x, yy, -0.3), rot=rng.uniform(0, 360), scale=rng.uniform(1.2, 3.2) * (1 + yy / 50),
                    tint=(1.25, 0.6, 0.38))
    K.terrain(land, splits=(6.0, 14.0, 34.0, 200.0), fn=lambda X, Y: 0.4 * np.sin(X * 0.13) * np.sin(Y * 0.21) + 0.002 * Y ** 1.3, objs=rocks)
    K.band("station", 0.3)
    y = K.depth(0.3)
    K.cyl((-14, y, 0), 7.0, 0.12, metal, segs=8)
    K.cyl((-14, y, 7.0), 0.1, 1.3, metal, segs=16, r_top=0.6)
    K.box((13, y, 1.1), (4.5, 3.0, 2.2), metal, bevel=0.1)
    K.cyl((13, y - 1.6, 1.1), 0.3, 0.9, K.mat("glass", (0.1, 0.15, 0.2), rough=0.05), segs=16)
    K.band("floor", 0.5)
    K.ground(soil, y0=-1.6, fn=lambda X, Y: 0.04 * np.sin(X * 0.9) * np.sin(Y * 1.3))
    K.band("pebbles", 0.7)
    for i in range(10):
        x = rng.uniform(-16, 16)
        K.model("boulder_01", (x, K.depth(0.7) + rng.uniform(-0.6, 0.6), 0), rot=rng.uniform(0, 360), scale=rng.uniform(0.2, 0.45),
                tint=(1.25, 0.6, 0.38))
