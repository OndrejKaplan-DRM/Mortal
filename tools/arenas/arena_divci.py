"""Aréna The Weeping Falls (id weeping-falls): podzimní soumrak nad údolím. Skála s vodopádem, les, menhiry a modla.

Vrstvy (zezadu): nebe (HDRI západ), mraky (posun), hřebeny kopců, les v údolí, skála s vodopádem (flow),
mlha (dýchá), velké stromy (vítr), podlaha, okraj plošiny s menhiry a modlou, popředí (kapradí, kmen).
"""
import numpy as np

from compose import FloorLayer, Layer, center_x, layer_w, scatter_row, split_pieces
from floor import Tex, WorldNoise, row_of
from paint import blur, fbm, premul, smoothstep
import sky
import water

PH = "/home/claude/cache/ph"
PPM = 88.2
MOOD = {"tint": (0.74, 0.55, 0.47), "rim": {"dir": (-1.0, 0.25, -0.6), "col": (1.4, 0.62, 0.2), "pow": 2.0},
        "autumn": 0.95, "sat": 1.12}
MOOD_FIR = {**MOOD, "autumn": None, "tint": (0.6, 0.5, 0.45)}
SUN = (196, 160)


def sky_layer(ctx):
    L = Layer("l0_sky", 0.0, h=270)
    hdr = sky.read_hdr(f"{PH}/hdris/belfast_sunset_puresky_2k.hdr")
    az, _ = 35.4, 2.6  # těžiště nejjasnějších pixelů (slunce), viz docs/DENIK.md
    v = sky.hdri_view(hdr, az + 22, 640, 270, vscale=2.0)
    rgb = sky.tonemap(v * np.array([1.12, 0.9, 0.76], np.float32), 0.12)
    yy, xx = np.indices((270, 640), dtype=np.float32)
    d = np.sqrt((xx - SUN[0]) ** 2 + ((yy - SUN[1]) * 1.6) ** 2)
    rgb += (np.exp(-d / 70.0) * 0.35)[..., None] * np.array([1.0, 0.55, 0.2], np.float32)
    rgb += (np.exp(-d / 9.0) * 0.9 + smoothstep(7.5, 5.5, d) * 1.2)[..., None] * np.array([1.0, 0.8, 0.45], np.float32)
    L.cv.px = premul(np.clip(rgb, 0, 1.2), np.ones((270, 640), np.float32))
    return L, rgb


def clouds_layer(ctx):
    L = Layer("l1_clouds", 0.012, h=150, y=6, w=1024, repeat=True, scroll=[0.05, 0])
    L.cv.px = sky.clouds(1024, 150, ctx.rng, lit=(1.0, 0.56, 0.36), shade=(0.22, 0.13, 0.17), light_dir=(-1, 0.3),
                         cell=120, cover=0.36, soft=0.28, band=(0.12, 0.8), alpha=0.5)
    return L


def hills_layer(ctx, fog):
    f = 0.03
    W = layer_w(f)
    L = Layer("l2_hills", f, h=240)
    ramp = np.exp(-np.arange(W) / 260.0).astype(np.float32)
    far, _ = sky.ridge_layer(W, 240, ctx.rng, 178, 32, 150, fog * 0.95, fog * 0.6, rim=(0.55, 0.24, 0.08),
                             trees=1.6, rim_x=ramp)
    near, _ = sky.ridge_layer(W, 240, ctx.rng, 196, 24, 100, fog * 0.55, (0.04, 0.03, 0.045), rim=(0.4, 0.16, 0.05),
                              trees=2.2, rim_x=ramp)
    L.cv.px = far
    L.cv.over(near, 0, 0)
    return L


def forest_layer(ctx, fog):
    f = 0.07
    L = Layer("l3_forest", f, h=300)
    L.cv.fill_rows(np.array([0.035, 0.025, 0.03], np.float32), 236)
    pool = []
    for name in ("island_tree_02_0", "island_tree_02_120", "island_tree_02_240"):
        for ppm in (15, 18, 21):
            pool.append(ctx.prepared(name, ppm, MOOD))
    firs = []
    for name in ("fir_tree_01_0", "fir_tree_01_150"):
        for piece in split_pieces(ctx.card(name)):
            firs.append(piece)
    fir_pool = []
    for p in firs:
        c = p.scaled(4.6)
        from paint import grade
        grade(c, MOOD_FIR, ctx.rng)
        fir_pool.append(c)
    rows = [(206, 0.42, 26), (226, 0.3, 30), (248, 0.2, 34), (272, 0.12, 38)]
    for y, fog_amt, step in rows:
        scatter_row(L, pool + fir_pool[:3], ctx.rng, y, -30, L.w + 30, step, 0.6, 3.0, fog=(fog, fog_amt))
    return L


def cliff_layer(ctx, fog):
    f = 0.14
    L = Layer("l4_cliff", f, h=310)
    ppm = 16.0
    face = ctx.prepared("coastal_cliff_02_0", ppm, MOOD, fog=(fog, 0.26))
    x0, top = int(center_x(f, 236)), 96
    # levý konec skály se ztrácí v mlze (alfa do ztracena + zubatý okraj)
    fw = face.a.shape[1]
    ramp = smoothstep(0, 90, np.arange(fw, dtype=np.float32))[None] * (0.75 + 0.5 * fbm(face.a.shape[0], fw, 18, ctx.rng, 3))
    face.a = face.a * np.clip(ramp, 0, 1)
    # tmavší mokrý pruh za vodopádem
    wx = int(center_x(f, 420))
    face.rgb[:, max(0, wx - x0 - 24):wx - x0 + 24] *= 0.6
    L.put(face.premul(), x0, top)
    # horní hrana skály po sloupcích -> stromky na hřbetu
    a = L.cv.px[..., 3]
    edge = np.where(a.max(0) > 0.5, np.argmax(a > 0.5, axis=0), -1)
    small = [ctx.prepared(n, p, MOOD, fog=(fog, 0.25)) for n in ("island_tree_02_0", "island_tree_02_240") for p in (8, 10)]
    x = x0 - 40
    while x < L.w - 4:
        xi = int(min(max(x, 0), L.w - 1))
        if edge[xi] > 0 and abs(x - wx) > 26:
            c = small[ctx.rng.integers(len(small))]
            L.put(c, x, edge[xi] + 5)
        x += 14 + ctx.rng.random() * 16
    wtop = int(edge[wx]) + 2 if edge[wx] > 0 else top + 6
    hh = L.h - wtop
    col = water.waterfall(hh, 44, ctx.rng, tint=(0.8, 0.66, 0.6))
    L.put(col, wx - 22, wtop)
    L.add_flow((wx - 17, wtop, 34, hh), water.waterfall_flow(hh, 34, ctx.rng, tint=(0.95, 0.82, 0.74)), 2.6, 0.8)
    return L, wx


def mist_layer(ctx, wx):
    f = 0.14
    L = Layer("l5_mist", f, h=300, pulse={"base": 0.72, "amp": 0.28, "freq": 0.017})
    blobs = [(wx, 262, 60, 22), (wx - 50, 270, 70, 18), (wx + 60, 268, 80, 20), (wx, 230, 28, 40)]
    L.cv.px = water.mist(300, L.w, ctx.rng, blobs, col=(0.7, 0.5, 0.44), alpha=0.55, band=(262, 14))
    return L


def trees_layer(ctx):
    f = 0.38
    L = Layer("l6_trees", f, h=360, sway={"amp": 2.2, "freq": 0.03, "rows": [0, 236]})
    base = row_of(f)
    for name, x, ppm in (("island_tree_02_120", 40, 96), ("island_tree_02_0", L.w - 70, 104),
                         ("island_tree_02_240", center_x(f, 600), 58)):
        L.put(ctx.prepared(name, ppm, MOOD), x, base + 4)
    return L


def floor_layer(ctx):
    rock = Tex(f"{PH}/textures/aerial_rocks_02_diff_1k.jpg", 5.0, (0.9, 0.8, 0.72))
    mud = Tex(f"{PH}/textures/brown_mud_leaves_01_diff_1k.jpg", 1.8, (1.0, 0.86, 0.74))
    mask = WorldNoise(ctx.rng, 2.2)
    spots = WorldNoise(ctx.rng, 0.6)
    tint = np.array(MOOD["tint"], np.float32) * 0.9

    def shade(X, Z, ppm):
        a = rock.sample(X, Z, rock.levels[0].shape[1] / rock.meters / ppm)
        b = mud.sample(X, Z, mud.levels[0].shape[1] / mud.meters / ppm)
        k = smoothstep(0.34, 0.56, mask(X, Z) + (spots(X, Z) - 0.5) * 0.25)[..., None]
        rgb = a * (1 - k) + b * k
        sun = 0.62 + 0.4 * np.exp(-(X + 14.0) / 16.0).clip(0, 1.2)[..., None]
        far = 1 - 0.25 * smoothstep(7.0, 12.5, Z)[..., None]
        return rgb * tint * sun * far

    return FloorLayer("l7_floor", 258, shade)


def edge_layer(ctx):
    f = 0.55
    L = Layer("l8_edge", f, h=360)
    ppm = PPM * f
    y = row_of(f)
    grass = []
    for n in ("grass_medium_01_0", "grass_medium_01_130"):
        for p in split_pieces(ctx.card(n)):
            c = p.scaled(ppm * 1.8)
            from paint import grade
            grade(c, MOOD, ctx.rng)
            grass.append(c)
    ferns = [ctx.prepared(n, ppm * 1.1, MOOD) for n in ("fern_02_0", "fern_02_100", "fern_02_220")]
    rocks = [ctx.prepared(n, ppm * s, MOOD) for n in ("boulder_01_0", "boulder_01_90", "boulder_01_200") for s in (0.22, 0.32, 0.6)]
    # zubatý lem přes celou šířku: drobné kameny řídce, tráva a kapradí hustě, větší kameny jen místy
    scatter_row(L, [r for i, r in enumerate(rocks) if i % 3 != 2], ctx.rng, y - 6, -20, L.w + 20, 48, 1.0, 3.0)
    scatter_row(L, grass + ferns + ferns, ctx.rng, y - 2, -20, L.w + 20, 18, 0.8, 2.5)
    for x in (60, 190, 905, 1010, 1120):
        L.put(rocks[2 + 3 * ctx.rng.integers(3)], x, y - 2)
    shrine = center_x(f, 118)
    for name, dx, s in (("menhir_b", -44, 0.62), ("menhir_c", -6, 0.62), ("menhir_a", 36, 0.62)):
        L.put(ctx.prepared(f"{name}_0", ppm * s, MOOD), shrine + dx, y + 2)
    L.put(ctx.prepared("idol_0", ppm * 0.72, MOOD), center_x(f, 536), y + 3)
    L.put(ctx.prepared("dead_tree_trunk_110", ppm * 1.2, MOOD), center_x(f, 600), y + 1)
    scatter_row(L, grass, ctx.rng, y + 6, -20, L.w + 20, 40, 0.8, 1.5)
    return L


def front_layer(ctx):
    f = 1.25
    L = Layer("l9_front", f, h=360, front=True)
    ppm = PPM * f
    dark = {**MOOD, "tint": (0.55, 0.42, 0.36)}
    ferns = [ctx.prepared(n, ppm * 0.9, dark) for n in ("fern_02_0", "fern_02_100", "fern_02_220")]
    L.put(ctx.prepared("dead_tree_trunk_0", ppm * 0.55, dark), 120, 372)
    L.put(ferns[0], 40, 372)
    L.put(ferns[1], 250, 376)
    L.put(ferns[2], L.w - 60, 374)
    L.put(ferns[0], L.w - 250, 378)
    return L


def build(ctx):
    sky_l, sky_rgb = sky_layer(ctx)
    fog = sky_rgb[170:182].mean((0, 1)).astype(np.float32) * 0.5
    cliff, wx = cliff_layer(ctx, fog)
    layers = [sky_l, clouds_layer(ctx), hills_layer(ctx, fog), forest_layer(ctx, fog), cliff, mist_layer(ctx, wx),
              trees_layer(ctx), floor_layer(ctx), edge_layer(ctx), front_layer(ctx)]
    meta = {"name": "The Weeping Falls", "horizon": 180, "fighterTint": [1.0, 0.9, 0.82],
            "ambient": ["amb_waterfall", "amb_forest", "amb_thunder"], "particles": [{"kind": "leaves", "count": 28, "depth": [0.25, 1.4],
                                                    "wind": [0.9, 0], "speed": [0.5, 1.2]}]}
    return layers, meta
