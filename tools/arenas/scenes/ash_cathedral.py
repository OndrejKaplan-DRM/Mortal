"""Cathedral of Ash (gotický chrám): loď katedrály, štíhlé sloupy s lomenými oblouky, zářící rozeta a lancetová
okna v apsidě, svícny se svícemi, sochy, mramorová šachovnice, prach v paprscích."""
import math

import numpy as np

META = {
    "id": "ash-cathedral", "name": "Cathedral of Ash", "seed": 23,
    "fighterTint": [1.0, 0.92, 0.82], "music": "fight",
    "ambient": ["amb_cathedral", "amb_choir", "amb_bell", "amb_candles"],
    "particles": [{"kind": "ember", "count": 60, "depth": [0.4, 1.2], "wind": [0.02, 0], "speed": [0.1, 0.25], "color": [1.0, 0.9, 0.7]}],
    "motion": {"mist": [{"after": "apse", "y": [70, 280], "color": [0.62, 0.56, 0.5], "alpha": 0.22, "pulse": [0.7, 0.3, 0.009]}]},
}


def lancet(w, h, n=8):
    """Obrys lancetového okna / lomeného oblouku: pata (0, 0), šířka w, výška h (bez paty oblouku)."""
    r = w * 0.85
    c0 = -w / 2 + r
    top_a = math.acos((c0 - 0) / r) if False else math.acos(min(1.0, w / 2 / r * 0 + (r - w / 2) / r))
    pts = [(-w / 2, 0.0)]
    spring = h - r * math.sin(top_a) if False else h * 0.6
    for i in range(n + 1):  # levý oblouk od paty ke špičce
        a = math.pi - i * (math.pi - top_a) / n
        pts.append((c0 + r * math.cos(a), spring + r * math.sin(a) * (h - spring) / (r * math.sin(top_a))))
    for x, z in reversed(pts[1:-1]):
        pts.append((-x, z))
    pts.append((w / 2, 0.0))
    return pts


def build(K):
    K.sky_color(zenith=(0.01, 0.008, 0.006), horizon=(0.02, 0.015, 0.012), ground=(0.0, 0.0, 0.0))
    K.fog((0.035, 0.025, 0.02), density=0.022, start=12)
    stone = K.tex("castle_wall_slates", scale=0.5, tint=(0.5, 0.46, 0.43), bump=1.0, rough=0.85)
    pillar = K.tex("marble_01", scale=0.6, tint=(0.7, 0.66, 0.62), bump=0.6, rough=0.5)
    floor = K.tex("floor_tiles_06", scale=0.45, tint=(0.75, 0.7, 0.66), bump=0.8, rough=0.3)
    glass_r = K.mat("glass_r", (0.2, 0.05, 0.05), emit=(1.0, 0.22, 0.08), strength=2.2, noise=0.8, noise_scale=2.2)
    glass_b = K.mat("glass_b", (0.05, 0.05, 0.2), emit=(0.18, 0.32, 1.0), strength=2.0, noise=0.8, noise_scale=2.2)
    lead = K.mat("lead", (0.03, 0.03, 0.03), rough=0.6)
    wax = K.mat("wax", (0.85, 0.8, 0.65), rough=0.4)
    brass = K.mat("brass", (0.6, 0.42, 0.15), rough=0.3, metal=1.0)
    # apsida: rozeta a lancetová okna
    K.band("apse", 0.135)
    y = K.depth(0.135)
    half = K.span(0.135)
    K.box((0, y + 1, 12), (2 * half, 2, 30), stone)
    K.cyl((0, y - 0.25, 11), 0.5, 5.0, lead, segs=48)
    K.prism([(math.cos(a) * 4.6, math.sin(a) * 4.6) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], y - 0.35, 0.2, glass_r, z=11)
    for k in range(12):
        a = k * math.pi / 6
        K.box((math.cos(a) * 2.3, y - 0.5, 11 + math.sin(a) * 2.3), (0.22, 0.12, 4.6), lead)
    K.cyl((0, y - 0.6, 11), 0.2, 0.9, lead, segs=24)
    for sx in (-1, 1):
        for k, x in enumerate((7.5, 14.0, 20.5)):
            K.prism(lancet(2.2, 8.5), y - 0.35, 0.2, glass_b if k % 2 == 0 else glass_r, x=sx * x, z=2.0)
            K.box((sx * x, y - 0.5, 5.5), (0.14, 0.12, 7.0), lead)
    K.glow((0, y - 2, 11), 9, (1.0, 0.45, 0.22), 0.5, 0.015)
    # dvě řady sloupů s lomenými oblouky
    for f in (0.2, 0.31):
        K.band(f"nave{int(f * 100)}", f)
        y = K.depth(f)
        half = K.span(f)
        step = 6.5
        for x in np.arange(-half, half + step, step):
            K.cyl((x, y, 0), 6.6, 0.45, pillar, segs=16)
            K.cyl((x, y, 0), 0.5, 0.72, stone, segs=16)
            K.cyl((x, y, 6.5), 0.5, 0.66, stone, segs=16)  # hlavice
            arch = lancet(step - 1.0, 3.8)
            outer = [(p[0] * (step + 0.2) / (step - 1.0), p[1] * 1.15) for p in arch]
            K.prism(outer, y - 0.3, 0.6, stone, x=x + step / 2, z=6.9)
        K.box((0, y, 13.5), (2 * half, 0.8, 5.0), stone)
    # svícny a sochy na kraji podlahy
    K.band("candles", 0.62)
    y = K.depth(0.62)
    for x in (-9.0, -4.6, 4.6, 9.0):
        K.cyl((x, y, 0), 1.6, 0.05, brass, segs=8)
        K.cyl((x, y, 1.6), 0.06, 0.28, brass, segs=16)
        for dx in (-0.18, 0.0, 0.18):
            hh = 0.38 if dx == 0 else 0.28
            K.cyl((x + dx, y, 1.66), hh, 0.035, wax, segs=8)
            K.fire((x + dx, y, 1.66 + hh), h=0.12, energy=14.0, light=dx == 0)
    K.model("gothic_statue", (-13.5, y + 0.6, 0), rot=10, scale=1.1)
    K.model("gothic_statue", (13.5, y + 0.6, 0), rot=-10, scale=1.1)
    K.band("floor", 0.5)
    K.ground(floor, y0=-1.6, y1=K.depth(0.31))
    K.light((0, 4, 7), 900, (1.0, 0.85, 0.65), radius=3.0)
    K.light((0, 30, 9), 4000, (1.0, 0.5, 0.3), radius=8.0)
