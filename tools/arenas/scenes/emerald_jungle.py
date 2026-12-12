"""Emerald Jungle (džungle): vrstvy pralesa v páře, obří stromy, kapradiny a zarostlá kamenná modla u kraje,
řeka v pozadí, světlušky."""
import numpy as np

META = {
    "id": "emerald-jungle", "name": "Emerald Jungle", "seed": 25,
    "fighterTint": [0.88, 1.0, 0.85], "music": "fight",
    "ambient": ["amb_jungle", "amb_insects", "amb_birds_jungle", "amb_river"],
    "particles": [{"kind": "ember", "count": 70, "depth": [0.3, 1.3], "wind": [0.04, 0], "speed": [0.1, 0.35], "color": [0.8, 1.0, 0.4]}],
    "motion": {"sway": [{"layer": "forest", "amp": 1.2, "freq": 0.022, "rows": [0, 220]}, {"layer": "trees", "amp": 2.0, "freq": 0.028, "rows": [0, 240]}],
               "mist": [{"after": "forest", "y": [150, 290], "color": [0.78, 0.86, 0.8], "alpha": 0.3, "pulse": [0.72, 0.28, 0.01]}]},
}


def build(K):
    K.sky_hdri("kloppenheim_06_puresky", strength=0.8, rot=120, tint=(0.8, 1.0, 0.85), sat=0.6)
    K.fog((0.42, 0.55, 0.4), density=0.014, start=14)
    K.sun(50, -30, energy=2.6, color=(1.0, 0.95, 0.75), angle=2)
    mud = K.tex("brown_mud_leaves_01", scale=0.45, tint=(0.72, 0.8, 0.6), bump=1.0)
    moss = K.tex("aerial_rocks_02", scale=0.4, tint=(0.45, 0.62, 0.38), bump=1.2)
    water = K.mat("river", (0.02, 0.04, 0.03), rough=0.04)
    K.terrain(mud, splits=(6.0, 14.0, 34.0, 160.0), fn=lambda X, Y: 0.15 * np.sin(X * 0.3) * np.sin(Y * 0.4))
    rng = np.random.default_rng(9)
    for f, n, sc in ((0.045, 16, (3.6, 5.0)), (0.09, 12, (2.8, 3.8)), (0.16, 9, (2.4, 3.2))):
        K.band(f"forest{int(f * 1000)}", f)
        y = K.depth(f)
        for i, x in enumerate(np.linspace(-K.span(f), K.span(f), n)):
            K.model("island_tree_0" + str(1 + (i + int(f * 100)) % 3), (x + rng.uniform(-3, 3), y + rng.uniform(-4, 4), 0),
                    rot=rng.uniform(0, 360), scale=rng.uniform(*sc))
    K.band("river", 0.24)
    y = K.depth(0.24)
    K.grid(-K.span(0.24), K.span(0.24), y - 8, y + 30, water, res=6.0, fn=lambda X, Y: np.full_like(X, -0.3))
    K.band("trees", 0.32)
    y = K.depth(0.32)
    for i, x in enumerate((-19, -11, 10, 19)):
        K.model("island_tree_0" + str(1 + i % 3), (x, y, 0), rot=i * 77, scale=2.4)
    K.band("idol", 0.6)
    y = K.depth(0.6)
    K.rock((-11, y, 1.4), (1.1, 0.9, 1.7), moss, seed=3, rough=0.12, flat=1.0)
    K.box((-11, y - 0.5, 2.2), (1.5, 0.35, 0.45), moss)
    K.rock((12, y + 0.4, 0.5), (1.4, 1.0, 0.8), moss, seed=8)
    for x in np.linspace(-16, 16, 15):
        K.model("fern_02", (x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.4, 0.4), 0), rot=rng.uniform(0, 360), scale=rng.uniform(1.1, 1.7))
    K.band("floor", 0.5)
    K.ground(mud, y0=-1.6)
