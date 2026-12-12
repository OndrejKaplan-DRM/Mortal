"""The Chasm (parafráze The Pit z MK1): kamenný most nad bezednou propastí, noc s obřím měsícem, skalní jehly
stoupající ze tmy, pochodně na sloupcích zábradlí. Smrt v aréně: hák přes okraj do propasti (kill: chasm).
Stín přes měsíc: v této aréně se dá potkat stínový vyzyvatel (shadeArena)."""
import numpy as np

META = {
    "id": "the-chasm", "name": "The Chasm", "seed": 21, "kill": "chasm", "shadeArena": True,
    "fighterTint": [0.8, 0.84, 1.0], "music": "fight",
    "ambient": ["amb_chasm_wind", "amb_torch", "amb_far_cries", "amb_crows"],
    "particles": [{"kind": "ember", "count": 40, "depth": [0.6, 1.2], "wind": [0.25, 0], "speed": [0.3, 0.7]}],
    "motion": {"mist": [{"after": "far", "y": [175, 310], "color": [0.42, 0.48, 0.62], "alpha": 0.5, "pulse": [0.7, 0.3, 0.011]},
                         {"after": "spires", "y": [215, 345], "color": [0.36, 0.4, 0.52], "alpha": 0.38, "pulse": [0.72, 0.28, 0.016]}]},
}


def build(K):
    K.sky_color(zenith=(0.004, 0.006, 0.026), horizon=(0.045, 0.055, 0.12), ground=(0.0, 0.0, 0.004), strength=1.0)
    K.stars(520)
    K.sun(14, -165, energy=2.6, color=(0.6, 0.7, 1.0), angle=1.0)  # měsíc zezadu zleva: obrysy skal
    K.sun(35, 20, energy=0.3, color=(0.45, 0.5, 0.8), angle=8.0)
    rock = K.tex("aerial_rocks_02", scale=0.05, tint=(0.6, 0.62, 0.74), bump=1.5)
    near_rock = K.tex("aerial_rocks_02", scale=0.13, tint=(0.55, 0.56, 0.68), bump=1.5)
    stone = K.tex("castle_wall_slates", scale=0.7, tint=(0.7, 0.68, 0.68), bump=1.0, rough=0.85)
    deck = K.tex("cobblestone_floor_04", scale=0.55, tint=(0.72, 0.68, 0.64), bump=1.0, rough=0.85)
    moon = K.mat("moon", (0.8, 0.8, 0.76), emit=(0.9, 0.9, 0.95), strength=0.9, noise=0.5, noise_scale=1.4)
    far_rock = K.mat("far_rock", (0.05, 0.055, 0.09), rough=0.9, noise=0.3, noise_scale=0.05)
    iron = K.mat("iron", (0.08, 0.08, 0.09), rough=0.5, metal=1.0)
    rng = np.random.default_rng(3)
    K.band("far", 0.015)
    y = K.depth(0.015)
    K.sphere((-70, y + 200, 120), 34, moon)
    half = K.span(0.015)
    K.ridge(-half, half, y, 40, -60, (40, 78), far_rock, seed=4, step=10)
    K.band("spires", 0.06)
    y = K.depth(0.06)
    xs = np.sort(rng.uniform(-K.span(0.06) * 0.95, K.span(0.06) * 0.95, 9))
    for i, x in enumerate(xs):
        top = rng.uniform(6, 26)
        w = rng.uniform(3, 8)
        K.rock((x, y + rng.uniform(-12, 12), (top - 70) / 2), (w, w * rng.uniform(0.7, 1.2), (top + 70) / 2), rock, seed=i,
               rough=0.28, flat=1.0)
    K.band("near", 0.18)
    y = K.depth(0.18)
    for i, x in enumerate((-33, -27, -16, 14, 24, 34)):
        top = rng.uniform(2, 11)
        w = rng.uniform(1.4, 2.8)
        K.rock((x + rng.uniform(-2, 2), y + rng.uniform(-3, 3), (top - 40) / 2), (w, w, (top + 40) / 2), near_rock, seed=30 + i,
               rough=0.3, flat=1.0)
    K.band("floor", 0.5)
    K.box((0, -0.1, -0.3), (60, 3.2, 0.6), deck)
    K.box((0, 1.52, -0.5), (60, 0.12, 0.9), stone)
    K.band("bridge", 0.82)
    yb = 1.7
    K.box((0, yb, 0.44), (60, 0.34, 0.16), stone)
    K.box((0, yb, 0.06), (60, 0.42, 0.12), stone)
    for x in np.arange(-28, 28.1, 1.1):
        K.cyl((x, yb, 0.1), 0.28, 0.075, stone, segs=10, r_top=0.055)
    for x in np.arange(-24, 24.1, 6.0):
        K.box((x, yb, 0.62), (0.44, 0.44, 1.24), stone, bevel=0.03)
        K.cyl((x, yb, 1.24), 0.2, 0.13, iron, segs=10, r_top=0.19)
        K.fire((x, yb, 1.42), h=0.55, energy=70.0)
