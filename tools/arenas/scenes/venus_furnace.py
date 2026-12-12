"""Venus Furnace (povrch Venuše; gravitace jako všude): oranžově žlutý opar husté atmosféry, rozpukaná
čedičová pláň s rozžhavenými puklinami, štítové sopky, sírové mraky, kyselý déšť (žluté kapky)."""
import numpy as np

META = {
    "id": "venus-furnace", "name": "Venus Furnace", "seed": 28,
    "fighterTint": [1.0, 0.82, 0.6], "music": "fight",
    "ambient": ["amb_venus_roar", "amb_lava", "amb_thunder"],
    "particles": [{"kind": "ember", "count": 120, "depth": [0.2, 1.4], "wind": [0.15, 0], "speed": [0.3, 0.8], "color": [1.0, 0.55, 0.15]}],
    "motion": {"mist": [{"after": "volcano", "y": [120, 265], "color": [0.95, 0.72, 0.32], "alpha": 0.34, "pulse": [0.7, 0.3, 0.01]},
                        {"after": "volcano", "factor": 0.3, "y": [215, 335], "color": [0.9, 0.62, 0.28], "alpha": 0.26, "pulse": [0.65, 0.35, 0.016]}]},
}


def build(K):
    K.sky_color(zenith=(0.32, 0.16, 0.04), horizon=(0.95, 0.62, 0.22), ground=(0.4, 0.2, 0.05), strength=1.0)
    K.fog((0.85, 0.5, 0.18), density=0.012, start=12)
    K.sun(55, 10, energy=1.6, color=(1.0, 0.7, 0.35), angle=25)  # rozptýlené světlo skrz mraky
    basalt = K.lava_mat("venus_floor", "burned_ground_01", scale=0.3, tint=(0.55, 0.4, 0.3), crack_scale=0.9, width=0.035, strength=3.0)
    land = K.tex("burned_ground_01", scale=0.07, tint=(0.55, 0.38, 0.26), bump=1.2)
    lava = K.mat("lava", (0.3, 0.05, 0.01), emit=(1.0, 0.3, 0.04), strength=3.0, noise=0.7, noise_scale=0.8)
    cloud = K.mat("cloud", (0.9, 0.62, 0.25), emit=(0.7, 0.42, 0.14), strength=0.8, alpha=0.5, noise=0.5, noise_scale=0.05)
    rng = np.random.default_rng(23)
    K.band("volcano", 0.02)
    y = K.depth(0.02)
    K.ridge(-K.span(0.02), K.span(0.02), y, 60, -30, (8, 45), land, seed=29, step=15)
    for x in (-90, 60):
        K.glow((x, y - 5, 40), 30, (1.0, 0.4, 0.1), 0.5, 0.03)
    crust = K.lava_mat("venus_land", "burned_ground_01", scale=0.07, tint=(0.5, 0.36, 0.25), crack_scale=0.25, width=0.04, strength=3.0)
    K.terrain(crust, splits=(6.0, 14.0, 34.0, 200.0), fn=lambda X, Y: 0.3 * np.sin(X * 0.2) * np.sin(Y * 0.17))
    K.band("floor", 0.5)
    K.ground(basalt, y0=-1.6)
    K.band("boulders", 0.66)
    for i in range(7):
        K.model("boulder_01", (rng.uniform(-17, 17), K.depth(0.66) + rng.uniform(-0.6, 0.6), 0), rot=rng.uniform(0, 360),
                scale=rng.uniform(0.25, 0.6), tint=(0.5, 0.35, 0.25))
    K.band("floor", 0.5)
