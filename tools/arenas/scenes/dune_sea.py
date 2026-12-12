"""Dune Sea (Sahara): vlnité duny v poledním žáru, zbytky pískovcových sloupů a hlava zasypané sochy,
uschlé stromy, tetelení vzduchu, zvířený písek."""
import numpy as np

META = {
    "id": "dune-sea", "name": "Dune Sea", "seed": 32,
    "fighterTint": [1.0, 0.94, 0.82], "music": "fight",
    "ambient": ["amb_desert_wind", "amb_sand_hiss", "amb_vultures"],
    "particles": [{"kind": "ember", "count": 120, "depth": [0.2, 1.4], "wind": [0.9, 0], "speed": [0.6, 1.3], "color": [0.95, 0.8, 0.55]}],
    "motion": {"mist": [{"after": "far", "y": [150, 240], "color": [1.0, 0.86, 0.62], "alpha": 0.3, "pulse": [0.72, 0.28, 0.013]},
                   {"after": "statue", "y": [235, 330], "color": [0.98, 0.84, 0.6], "alpha": 0.2, "pulse": [0.65, 0.35, 0.019]},
                   {"after": "bones", "y": [305, 360], "color": [0.95, 0.8, 0.58], "alpha": 0.16, "pulse": [0.6, 0.4, 0.024]}]},
}


def build(K):
    K.sky_hdri("goegap", strength=0.75, rot=150, tint=(1.0, 0.95, 0.88), sat=0.9)
    K.fog((0.9, 0.78, 0.6), density=0.004, start=20)
    K.sun(30, -40, energy=3.0, color=(1.0, 0.9, 0.75), angle=0.6)
    sand = K.tex("aerial_sand", scale=0.25, tint=(0.82, 0.64, 0.42), bump=0.8)
    dunes = K.tex("aerial_sand", scale=0.05, tint=(0.85, 0.66, 0.42), bump=0.6)
    sandstone = K.tex("castle_wall_slates", scale=0.5, tint=(1.0, 0.82, 0.6), bump=1.0)
    rng = np.random.default_rng(43)
    K.band("far", 0.012)
    K.ridge(-K.span(0.012), K.span(0.012), K.depth(0.012), 60, -30, (18, 40), dunes, seed=44, step=14)

    def dune_fn(X, Y):
        return 5.5 * np.sin(X * 0.045 + Y * 0.03) ** 2 * np.clip((Y - 8) / 30, 0, 1) + 0.8 * np.sin(X * 0.17 - Y * 0.11)

    def ruins(band, y0, y1):
        if y0 < 10 or y0 > 40:
            return
        for x in (-22, -14, 19):
            K.cyl((x, (y0 + y1) / 2, -0.5), rng.uniform(3, 7), 0.8, sandstone, segs=14)
        K.model("dead_tree_trunk", (8, (y0 + y1) / 2, 0), rot=40, scale=2.0, tint=(0.9, 0.8, 0.7))
    K.terrain(dunes, splits=(6.0, 14.0, 40.0, 200.0), fn=dune_fn, objs=ruins)
    K.band("statue", 0.3)
    y = K.depth(0.3)
    K.model("marble_bust_01", (-9, y, -0.8), rot=30, scale=9.0, tint=(1.0, 0.78, 0.55))  # hlava zasypané sochy
    K.band("floor", 0.5)
    K.ground(sand, y0=-1.6, fn=lambda X, Y: 0.06 * np.sin(X * 1.3 + Y * 0.4))
    K.band("bones", 0.72)
    for i in range(6):
        K.model("dead_quiver_branch_01", (rng.uniform(-16, 16), K.depth(0.72) + rng.uniform(-0.5, 0.5), 0), rot=rng.uniform(0, 360), scale=0.8)
