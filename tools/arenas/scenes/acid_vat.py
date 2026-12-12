"""Acid Vat (parafráze Dead Pool z MK2): kamenný ochoz nad nádrží zelené kyseliny v kobce, za ní oblouky
tunelů, z klenby visí řetězy s háky, rezavé potrubí, louče ve výklencích, zelená záře zespodu.
Smrt v aréně: hák do kyseliny (kill: acid)."""
import numpy as np

META = {
    "id": "acid-vat", "name": "Acid Vat", "seed": 22, "kill": "acid",
    "fighterTint": [0.84, 1.0, 0.84], "music": "fight",
    "ambient": ["amb_acid", "amb_drips", "amb_chains", "amb_hum"],
    "particles": [{"kind": "ember", "count": 60, "depth": [0.3, 1.0], "wind": [0.05, 0], "speed": [0.2, 0.5], "color": [0.5, 1.0, 0.3]}],
    "motion": {"mist": [{"after": "acid", "y": [185, 300], "color": [0.62, 0.9, 0.35], "alpha": 0.32, "pulse": [0.65, 0.35, 0.02]}]},
}


def build(K):
    K.sky_color(zenith=(0.0, 0.0, 0.0), horizon=(0.004, 0.01, 0.004), ground=(0.0, 0.0, 0.0))
    K.fog((0.02, 0.05, 0.02), density=0.025, start=12)
    wall = K.tex("castle_wall_slates", scale=0.45, tint=(0.5, 0.52, 0.46), bump=1.3, rough=0.85)
    slab = K.tex("castle_wall_slates", scale=0.35, tint=(0.55, 0.55, 0.5), bump=1.0, rough=0.8)
    rust = K.tex("green_metal_rust", scale=0.6, bump=0.8)
    acid = K.mat("acid", (0.01, 0.05, 0.008), rough=0.02, emit=(0.2, 0.8, 0.06), strength=0.22, noise=0.9, noise_scale=0.45, bump=0.8)
    iron = K.mat("iron", (0.3, 0.3, 0.28), rough=0.35, metal=1.0, noise=0.35, noise_scale=8)
    dark = K.mat("tunnel", (0.0, 0.0, 0.0), rough=1.0)
    rng = np.random.default_rng(5)
    # zadní stěna s oblouky tunelů, pilíři, potrubím a loučemi
    K.band("wall", 0.17)
    y = K.depth(0.17)
    half = K.span(0.17)
    K.box((0, y + 1.5, 9), (2 * half, 2, 24), wall)
    for x in np.arange(-half + 3, half, 9.0):
        K.box((x, y - 0.4, 9), (2.2, 1.6, 24), wall)  # pilíř
        K.box((x + 4.5, y + 0.4, 0.6), (5.0, 0.3, 5.2), dark)  # ústí tunelu
        K.cyl((x + 4.5, y + 0.2, 3.2), 0.4, 2.6, wall, segs=24)  # oblouk (klenák)
        K.fire((x, y - 1.3, 4.2), h=0.8, energy=260.0)
        K.cyl((x, y - 1.3, 3.6), 0.6, 0.14, iron, segs=8, r_top=0.25)
    for z in (9.5, 11.0):
        K.tube([(-half, y - 1.4, z), (half, y - 1.4, z)], 0.42, rust)
    # hladina kyseliny (vidět přes okraj ochozu), záře
    K.band("acid", 0.32)
    K.grid(-K.span(0.32), K.span(0.32), 1.8, K.depth(0.17) + 1, acid, res=1.0,
           fn=lambda X, Y: -1.6 + 0.06 * np.sin(X * 1.1 + Y * 0.6) * np.cos(Y * 1.3))
    for x in np.linspace(-K.span(0.32) * 0.9, K.span(0.32) * 0.9, 6):
        K.light((x, 9, -0.6), 260, (0.3, 1.0, 0.18), radius=4.0)
        K.glow((x, 12, -1.5), 4.0, (0.4, 1.0, 0.25), 0.35, 0.045)
    # řetězy s háky (osvětlené zespodu)
    K.band("chains", 0.42)
    y = K.depth(0.42)
    for x in np.linspace(-20, 20, 11):
        ln = rng.uniform(5.5, 9.0)
        xx = x + rng.uniform(-0.8, 0.8)
        ln = ln * 0.62
        K.chain((xx, y + rng.uniform(-1, 1), 8.5), ln, iron, link=0.15, wire=0.028)
        hz = 8.5 - ln
        K.tube([(xx, y, hz), (xx, y, hz - 0.35), (xx + 0.25, y, hz - 0.62), (xx + 0.45, y, hz - 0.35)], 0.05, iron, segs=6)
    # ochoz (podlaha) a okraj s nízkou obrubou
    K.band("floor", 0.5)
    K.box((0, 0.05, -0.25), (60, 3.5, 0.5), slab)
    K.light((0, -1, 7), 1400, (1.0, 0.85, 0.65), radius=4.0)  # lampa nad ochozem (bojovníci a podlaha)
    K.band("curb", 0.78)
    K.box((0, 1.75, 0.06), (60, 0.35, 0.2), slab)
    for x in np.linspace(-20, 20, 5):
        K.light((x, 2.6, -0.6), 120, (0.35, 1.0, 0.25), radius=1.0)  # odlesk kyseliny na obrubě
