"""Old Harbor (přístav): dřevěné molo za soumraku, plachetnice v zálivu, maják, sudy a bedny, lucerny,
racci. Voda se leskne v posledním světle."""
import numpy as np

META = {
    "id": "old-harbor", "name": "Old Harbor", "seed": 30,
    "fighterTint": [1.0, 0.9, 0.82], "music": "fight",
    "ambient": ["amb_waves", "amb_gulls", "amb_ship_bell", "amb_wood_creak"],
    "particles": [{"kind": "ember", "count": 18, "color": [1.0, 0.9, 0.7], "depth": [0.3, 1.0], "wind": [0.15, 0], "speed": [0.1, 0.3]}],
    "motion": {"mist": [{"after": "sea", "y": [160, 235], "color": [1.0, 0.82, 0.62], "alpha": 0.32, "pulse": [0.72, 0.28, 0.008]}]},
}


def build(K):
    K.sky_hdri("small_harbour_sunset", strength=1.0, rot=0, tint=(1.0, 0.92, 0.85), sat=1.0)
    K.fog((0.55, 0.45, 0.42), density=0.006, start=20)
    K.sun(6, -10, energy=2.2, color=(1.0, 0.6, 0.35), angle=2)
    sea = K.mat("sea", (0.02, 0.05, 0.07), rough=0.06, noise=0.3, noise_scale=0.6, bump=0.25)
    planks = K.tex("brown_planks_09", scale=0.5, tint=(0.75, 0.62, 0.5), bump=1.0)
    wood = K.tex("dark_wooden_planks", scale=0.6, tint=(0.6, 0.5, 0.42), bump=1.0)
    stone = K.tex("castle_wall_slates", scale=0.5, tint=(0.7, 0.68, 0.66), bump=1.0)
    lamp = K.mat("lamp", (1, 0.9, 0.6), emit=(1.0, 0.75, 0.4), strength=8.0)
    rng = np.random.default_rng(37)
    K.band("sea", 0.05)
    K.grid(-K.span(0.03), K.span(0.03), 6.5, 400, sea, res=20.0, fn=lambda X, Y: np.full_like(X, -1.0))
    K.band("headland", 0.02)
    y = K.depth(0.02)
    K.ridge(-K.span(0.02), 40, y, 40, -6, (6, 26), K.tex("aerial_rocks_02", scale=0.03, tint=(0.4, 0.38, 0.36)), seed=38, step=10)
    K.cyl((-60, y - 20, 18), 22, 2.2, stone, segs=16, r_top=1.6)  # maják
    K.cyl((-60, y - 20, 40), 3, 1.9, lamp, segs=16)
    K.glow((-60, y - 20, 41.5), 10, (1.0, 0.85, 0.5), 0.7, 0.05)
    K.band("ships", 0.055)
    y = K.depth(0.055)
    K.model("dutch_ship_large_01", (-40, y, -1.6), rot=70, scale=0.55)
    K.model("dutch_ship_large_02", (60, y + 40, -1.6), rot=-100, scale=0.55)
    K.band("boat", 0.25)
    y = K.depth(0.25)
    K.model("ship_pinnace", (12, y, -1.2), rot=80, scale=0.8)
    for x in np.arange(-24, 25, 4.0):  # piloty mola vzadu
        K.cyl((x, 7.0, -2), 2.4, 0.16, wood, segs=8)
    K.band("floor", 0.5)
    K.box((0, 2.5, -0.15), (60, 8.5, 0.3), planks)
    K.band("crates", 0.68)
    y = K.depth(0.68)
    for x, m in ((-12.5, "wooden_crate_01"), (-11.3, "Barrel_01"), (11.5, "wooden_barrels_01"), (13.0, "wooden_crate_02")):
        K.model(m, (x, y + rng.uniform(-0.3, 0.3), 0), rot=rng.uniform(0, 90), scale=1.0)
    for x in (-6.0, 6.0):  # sloupky s lucernami
        K.cyl((x, y + 0.6, 0), 2.2, 0.09, wood, segs=8)
        K.model("Lantern_01", (x, y + 0.6, 2.2), rot=0, scale=1.2)
        K.light((x, y + 0.4, 2.4), 60, (1.0, 0.7, 0.35), radius=0.15)
        K.glow((x, y + 0.6, 2.45), 0.6, (1.0, 0.75, 0.4), 0.5, 0.07)
