"""Silent Temple (tichý chrám): nádvoří horského kláštera za úsvitu, pagoda na terase za schody, kamenné
lucerny, zvon v brance, jehličnany, hory v oparu. Tiché, chladné světlo, opadávající listí."""
import numpy as np

META = {
    "id": "silent-temple", "name": "Silent Temple", "seed": 24,
    "fighterTint": [0.95, 0.95, 1.0], "music": "fight",
    "ambient": ["amb_temple_wind", "amb_temple_bell", "amb_birds_dawn"],
    "particles": [{"kind": "leaf", "count": 50, "depth": [0.3, 1.4], "wind": [0.3, 0], "speed": [0.3, 0.8]}],
    "motion": {"mist": [{"after": "hills", "y": [150, 265], "color": [0.92, 0.93, 0.96], "alpha": 0.48, "pulse": [0.72, 0.28, 0.008]},
                        {"after": "pagoda", "y": [225, 330], "color": [0.9, 0.9, 0.94], "alpha": 0.25, "pulse": [0.7, 0.3, 0.012]}]},
}


def roof(K, x, y, z, w, d, h, mat):
    """Prohnutá střecha pagody (vytažený profil s vytaženými rohy)."""
    pts = []
    for i in range(15):
        t = i / 14
        xx = (t - 0.5) * w
        zz = h * (1 - abs(2 * t - 1)) ** 1.7 + 0.18 * h * abs(2 * t - 1) ** 8
        pts.append((xx, zz))
    pts += [(w * 0.46, -0.12 * h), (-w * 0.46, -0.12 * h)]
    return K.prism(pts, y - d / 2, d, mat, x=x, z=z)


def build(K):
    K.sky_hdri("kloppenheim_06_puresky", strength=0.9, rot=60, tint=(0.95, 0.9, 1.0), sat=0.8)
    K.fog((0.62, 0.62, 0.7), density=0.006, start=25)
    K.sun(12, -40, energy=2.4, color=(1.0, 0.8, 0.62), angle=3)
    stone = K.tex("castle_wall_slates", scale=0.5, tint=(0.75, 0.74, 0.72), bump=1.0, rough=0.85)
    mount = K.tex("aerial_rocks_02", scale=0.02, tint=(0.55, 0.58, 0.66), bump=1.0)
    hill = K.tex("aerial_rocks_02", scale=0.05, tint=(0.35, 0.42, 0.36), bump=1.0)
    plaster = K.mat("plaster", (0.78, 0.72, 0.62), rough=0.9, noise=0.2, noise_scale=2)
    red = K.mat("lacquer", (0.42, 0.06, 0.04), rough=0.5, noise=0.15, noise_scale=3)
    tile = K.tex("clay_roof_tiles_02", scale=0.9, tint=(0.3, 0.33, 0.38), bump=1.0)
    paving = K.tex("cobblestone_floor_04", scale=0.4, tint=(0.75, 0.75, 0.75), bump=1.0, rough=0.85)
    bronze = K.mat("bronze", (0.25, 0.3, 0.2), rough=0.4, metal=1.0, noise=0.4, noise_scale=5)
    needles = K.mat("needles", (0.05, 0.1, 0.07), rough=0.9, noise=0.45, noise_scale=5, bump=0.8)
    bark = K.mat("bark", (0.16, 0.11, 0.08), rough=0.9)
    K.band("peaks", 0.02)
    y = K.depth(0.02)
    K.ridge(-K.span(0.02), K.span(0.02), y, 60, -40, (55, 120), mount, seed=6, step=10)
    K.band("hills", 0.05)
    y = K.depth(0.05)
    K.ridge(-K.span(0.05), K.span(0.05), y, 30, -25, (14, 38), hill, seed=7, step=5)
    for i, x in enumerate(np.linspace(-K.span(0.05), K.span(0.05), 26)):
        K.fir((x, y - 14, -2 + (i % 3)), 9 + (i % 4) * 2, 2.2, needles, tiers=6, seed=50 + i)
    K.band("pagoda", 0.18)
    y = K.depth(0.18)
    K.box((0, y, 1.4), (24, 8, 2.8), stone)
    for i in range(5):
        K.box((0, y - 4.6 - i * 0.5, 0.28 + i * 0.56), (6, 0.5, 0.56), stone)
    for lvl, (w, z) in enumerate(((7.5, 2.8), (6.2, 7.0), (5.0, 10.6))):
        hh = 3.4 - lvl * 0.4
        K.box((0, y, z + hh / 2), (w * 0.8, w * 0.8, hh), plaster)
        for sx in (-1, 1):
            K.cyl((sx * w * 0.36, y - w * 0.41, z), hh, 0.18, red, segs=10)
        roof(K, 0, y, z + hh, w * 1.45, w * 1.3, 1.5, tile)
    K.cyl((0, y, z + 3.0 + 1.6), 2.6, 0.08, bronze, segs=8)
    for i, x in enumerate((-24, -17.5, 16.5, 23.5)):
        K.fir((x, y + 2, 0), 13 + i % 2 * 3, 2.8, needles, tiers=9, seed=i, trunk=bark)
    K.band("lanterns", 0.62)
    y = K.depth(0.62)
    for x in (-8.5, 8.5):
        K.cyl((x, y, 0), 0.25, 0.35, stone, segs=8)
        K.cyl((x, y, 0.25), 0.9, 0.12, stone, segs=8)
        K.box((x, y, 1.35), (0.6, 0.6, 0.45), stone)
        roof(K, x, y, 1.58, 1.1, 0.9, 0.35, stone)
        K.fire((x, y, 1.2), h=0.22, energy=25.0)
    K.box((-14, y + 0.5, 2.4), (0.3, 0.3, 4.8), red)
    K.box((-11.5, y + 0.5, 2.4), (0.3, 0.3, 4.8), red)
    K.box((-12.75, y + 0.5, 4.7), (3.4, 0.35, 0.3), red)
    K.cyl((-12.75, y + 0.5, 2.6), 1.6, 0.75, bronze, segs=24, r_top=0.55)
    K.band("floor", 0.5)
    K.ground(paving, y0=-1.6)
