"""The Scrapyard (skládka): hromady šrotu z karoserií, pneumatik, disků a sudů, jeřáb s řetězem, komíny
továren v kouři, hořící sud, toxický západ slunce."""
import numpy as np

META = {
    "id": "scrapyard", "name": "The Scrapyard", "seed": 29,
    "fighterTint": [1.0, 0.88, 0.76], "music": "fight",
    "ambient": ["amb_scrap_wind", "amb_metal_creak", "amb_fire", "amb_crows", "amb_dogs"],
    "particles": [{"kind": "ember", "count": 70, "depth": [0.3, 1.2], "wind": [0.3, 0], "speed": [0.3, 0.8]}],
    "motion": {"mist": [{"after": "cars", "y": [150, 300], "color": [0.5, 0.46, 0.42], "alpha": 0.26, "pulse": [0.7, 0.3, 0.011]}]},
}

JUNK = ["old_tyre", "rusted_wheel_rim_01", "rusted_wheel_rim_02", "Barrel_02", "propane_tank", "wooden_crate_02", "trashbag"]


def build(K):
    K.sky_hdri("industrial_sunset_puresky", strength=1.0, rot=-30, tint=(1.0, 0.85, 0.75), sat=1.1)
    K.fog((0.55, 0.38, 0.3), density=0.01, start=15)
    K.sun(9, -30, energy=2.6, color=(1.0, 0.62, 0.38), angle=2)
    dirt = K.tex("brown_mud_leaves_01", scale=0.35, tint=(0.55, 0.5, 0.45), bump=1.0)
    land = K.tex("burned_ground_01", scale=0.1, tint=(0.6, 0.52, 0.45), bump=1.0)
    factory = K.mat("factory", (0.1, 0.07, 0.06), rough=1)
    iron = K.mat("rusty", (0.32, 0.16, 0.08), rough=0.75, metal=0.6, noise=0.6, noise_scale=4, bump=0.4)
    yellow = K.mat("crane", (0.55, 0.36, 0.04), rough=0.6, metal=0.4, noise=0.4, noise_scale=3)
    scrap = K.mat("scrap", (0.3, 0.17, 0.1), rough=0.8, metal=0.5, noise=0.7, noise_scale=1.5, bump=1.0)
    rng = np.random.default_rng(31)
    K.band("smoke", 0.015)
    y = K.depth(0.015)
    K.ridge(-K.span(0.015), K.span(0.015), y, 40, -30, (18, 30), factory, seed=32, step=9)
    for x in (-130, -50, 60, 140):
        K.cyl((x, y - 10, -20), 70 + rng.uniform(0, 30), 4.5, factory, segs=12, r_top=3.5)
        K.glow((x, y - 12, 55), 12, (0.35, 0.3, 0.28), 0.35, 0.01)  # kouř z komína

    def piles(band, y0, y1):
        f = 6.28 / ((y0 + y1) / 2 + 6.28)
        for i in range(5 if y0 < 20 else 7):
            cx, cy = rng.uniform(-K.span(f), K.span(f)), rng.uniform(y0 + 1, y1 - 1)
            if abs(cx) < 7 and cy < 18:
                continue
            s = rng.uniform(3, 6) * (1 + cy / 60)
            K.rock((cx, cy, -s * 0.15), (s, s * 0.7, s * 0.45), scrap, seed=int(cy * 13 + i), rough=0.5, flat=0.8)
            for k in range(7):  # u paty hromady a na jejím hřbetu: výška povrchu paprskem (K.drop), nic nevisí
                dx, dy = rng.uniform(-1, 1) * s * 0.9, rng.uniform(-0.6, 0.6) * s * 0.5
                zz = K.drop(cx + dx, cy + dy)
                K.model(JUNK[(i + k) % len(JUNK)], (cx + dx, cy + dy, zz - 0.15), rot=rng.uniform(0, 360),
                        scale=rng.uniform(1.0, 1.6) * (1 + cy / 80), tint=(0.85, 0.6, 0.45), tilt=(rng.uniform(-30, 30), rng.uniform(-30, 30)))
    K.terrain(land, splits=(6.0, 14.0, 34.0, 140.0), fn=lambda X, Y: 0.2 * np.sin(X * 0.3), objs=piles)
    K.band("cars", 0.3)
    y = K.depth(0.3)
    for k in range(3):  # tři vraky na sobě: kola zmáčknutá do střechy předchozího (K.drop − 0,42 m), bez mezer
        K.model("covered_car", (13.5, y + 3, K.drop(13.5, y + 3) - 0.42), rot=-140 + k * 25, scale=1.0, tint=(0.7, 0.55, 0.45))
    K.model("covered_car", (-12, y, 0), rot=25, scale=1.0, tint=(0.8, 0.65, 0.55))
    # jeřáb vlevo: příhradová věž 7,5 m (celá v záběru pod ukazateli zdraví), výložník doprava, protiváha,
    # na řetězu auto nad jevištěm (dřív věž 14 m uprostřed: výložník mimo obraz, auto viselo „ve vzduchu“)
    mx, top = -8.0, 7.5
    for dx in (-0.6, 0.6):
        for dy in (-0.6, 0.6):
            K.box((mx + dx, y + 6 + dy, top / 2), (0.18, 0.18, top), yellow)
    for z in np.arange(0.8, top, 1.2):
        K.box((mx, y + 6 - 0.6, z), (1.3, 0.12, 0.12), yellow)
        K.box((mx, y + 6 + 0.6, z + 0.6), (1.3, 0.12, 0.12), yellow)
    K.box((mx + 5.5, y + 6, top + 0.3), (13.0, 0.5, 0.6), yellow)  # výložník
    K.box((mx - 1.6, y + 6, top + 0.3), (2.4, 1.6, 1.6), yellow)  # protiváha
    K.box((mx + 0.4, y + 6, top - 0.9), (1.6, 1.4, 1.2), yellow)  # kabina
    K.chain((3.0, y + 6, top), 2.3, iron, link=0.2, wire=0.04)
    K.model("covered_car", (3.0, y + 6, top - 4.3), rot=20, scale=1.0, tint=(0.7, 0.5, 0.4), tilt=(8, -12))
    K.band("props", 0.66)
    y = K.depth(0.66)
    for x in (-15, -13.6, 14.5):
        K.model("old_tyre", (x, y + rng.uniform(-0.4, 0.4), 0), rot=rng.uniform(0, 360), scale=1.0)
    K.model("barrel_stove", (-6.5, y, 0), rot=10, scale=1.0)
    K.fire((-6.5, y, 1.0), h=0.6, energy=160)
    for x in (7.5, 8.3):
        K.model("Barrel_02", (x, y - 0.3, 0), rot=x * 40, scale=1.0, tint=(0.8, 0.5, 0.35))
    K.band("floor", 0.5)
    K.ground(dirt, y0=-1.6)
