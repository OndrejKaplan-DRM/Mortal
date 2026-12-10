"""Aréna Frost Citadel (id frost-citadel): noc s měsícem, sněžení. Hradba se žárovými mísami, rotunda, zasněžené jedle, pod skalou
zamrzající řeka a za ní světla gotického města.

Vrstvy (zezadu): nebe (HDRI s měsícem), mraky (posun), kopce a město (okna blikají), řeka s krami (posun),
jedle na svahu, rotunda (okna), velké jedle (vítr), podlaha (sníh a dlažba, kaluže světla), hradba s ohni
(plameny anim + záře glow), popředí (závěje a plot).
"""
import numpy as np

from compose import FloorLayer, Layer, center_x, layer_w, split_pieces
from floor import Tex, WorldNoise, row_of
from paint import Card, blur, fbm, grade, point_light, premul, smoothstep
import sky
import water

PH = "/home/claude/cache/ph"
PPM = 88.2
SNOW = {"amount": 1.0, "col": (0.62, 0.7, 0.9), "lo": 0.15, "hi": 0.5, "caps": 1.0, "edge": 2, "frost": 0.18}
MOOD = {"tint": (0.36, 0.43, 0.62), "rim": {"dir": (0.7, 0.75, -0.4), "col": (0.18, 0.22, 0.34), "pow": 2.0},
        "snow": SNOW, "sat": 0.8}
FIRE = (1.0, 0.5, 0.16)
BRAZIERS = (150, 490)  # obrazovkové x při kameře uprostřed


def sky_layer(ctx):
    L = Layer("l0_sky", 0.0, h=270)
    hdr = sky.read_hdr(f"{PH}/hdris/kloppenheim_02_puresky_2k.hdr")
    v = sky.hdri_view(hdr, 35.55 - 14, 640, 270, vscale=2.0)
    rgb = sky.tonemap(v * np.array([0.62, 0.78, 1.15], np.float32), 0.05)
    yy = np.arange(270, dtype=np.float32)[:, None, None]
    rgb += np.exp(-np.clip(190 - yy, 0, None) / 30.0) * np.array([0.09, 0.05, 0.03], np.float32)  # záře města
    L.cv.px = premul(np.clip(rgb, 0, 1.5), np.ones((270, 640), np.float32))
    return L, rgb


def clouds_layer(ctx):
    L = Layer("l1_clouds", 0.012, h=150, y=0, w=1024, repeat=True, scroll=[0.12, 0])
    L.cv.px = sky.clouds(1024, 150, ctx.rng, lit=(0.2, 0.23, 0.32), shade=(0.012, 0.014, 0.025), light_dir=(1, 0.6),
                         cell=110, cover=0.42, soft=0.3, band=(0.0, 0.7), alpha=0.75)
    return L


def town_layer(ctx):
    f = 0.03
    W = layer_w(f)
    L = Layer("l2_town", f, h=240)
    far, _ = sky.ridge_layer(W, 240, ctx.rng, 176, 30, 140, (0.05, 0.06, 0.09), (0.02, 0.025, 0.04),
                             rim=(0.12, 0.14, 0.2), trees=1.4)
    L.cv.px = far
    town, glowmask = sky.skyline(W, 240, ctx.rng, 196, scale=0.8, col=(0.012, 0.013, 0.022), spires=5)
    L.cv.over(town.px, 0, 0)
    g = blur(glowmask, 3.0)
    gl = premul(np.broadcast_to(np.array(FIRE, np.float32), g.shape + (3,)), np.clip(g * 2.2, 0, 0.8))
    ys, xs = np.nonzero(g > 0.01)
    if len(ys):
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        L.add_glow((x0, y0, x1 - x0, y1 - y0), gl[y0:y1, x0:x1], base=0.75, amp=0.2, freq=0.045)
    return L


def river_layer(ctx):
    L = Layer("l3_river", 0.05, h=30, y=190, w=512, repeat=True, scroll=[-0.06, 0])
    L.cv.px = water.river(30, 512, ctx.rng)
    return L


def slope_layer(ctx, fog):
    f = 0.12
    L = Layer("l4_slope", f, h=330)
    L.cv.fill_rows(np.array([0.02, 0.025, 0.04], np.float32), 262)
    pieces = [p for n in ("fir_tree_01_0", "fir_tree_01_150") for p in split_pieces(ctx.card(n))]
    pool = []
    for p in pieces:
        for s in (6.2, 7.4):
            c = p.scaled(s)
            grade(c, MOOD, ctx.rng)
            c.rgb = c.rgb * 0.7 + np.asarray(fog, np.float32) * 0.3
            pool.append(c)
    x = -20.0
    while x < L.w + 20:
        c = pool[ctx.rng.integers(len(pool))]
        L.put(c, x, 318 + ctx.rng.normal(0, 10))
        x += 22 + ctx.rng.random() * 26
    return L


def rotunda_layer(ctx):
    f = 0.22
    L = Layer("l5_rotunda", f, h=320)
    rx = center_x(f, 212)
    base = 286
    rot = ctx.card("rotunda_0").scaled(16.5)
    grade(rot, MOOD, ctx.rng)
    ox, oy = rx - rot.anchor[0], base - rot.anchor[1]
    L.put(rot, rx, base)
    pieces = [p for p in split_pieces(ctx.card("fir_tree_01_0"))]
    for dx, s, i in ((-80, 9.0, 0), (96, 8.0, 1), (130, 10.0, 2)):
        c = pieces[i % len(pieces)].scaled(s)
        grade(c, MOOD, ctx.rng)
        L.put(c, rx + dx, base + 8)
    # okna: záře podle masky světla (třída 4) v kartě
    win = (rot.m == 4).astype(np.float32) * rot.a
    if win.sum() > 0:
        g = blur(win, 4.0) * 3.0
        img = premul(np.broadcast_to(np.array(FIRE, np.float32), g.shape + (3,)), np.clip(g, 0, 0.7))
        ys, xs = np.nonzero(g > 0.02)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        L.add_glow((ox + x0, oy + y0, x1 - x0, y1 - y0), img[y0:y1, x0:x1], base=0.7, amp=0.15, freq=0.03, phase=1.0)
    return L


def firs_layer(ctx):
    f = 0.38
    L = Layer("l6_firs", f, h=360, sway={"amp": 1.6, "freq": 0.025, "rows": [0, 220]})
    base = row_of(f) + 6
    pieces = [p for n in ("fir_tree_01_0", "fir_tree_01_150") for p in split_pieces(ctx.card(n))]
    for i, (x, s) in enumerate(((24, 24.0), (L.w - 40, 26.0), (L.w - 160, 21.0), (center_x(f, 610), 18.0))):
        c = pieces[(i * 2) % len(pieces)].scaled(s)
        grade(c, MOOD, ctx.rng)
        L.put(c, x, base)
    return L


def floor_layer(ctx, lights):
    snow = Tex(f"{PH}/textures/snow_02_diff_1k.jpg", 2.4, (0.9, 0.95, 1.05))
    cob = Tex(f"{PH}/textures/cobblestone_floor_04_diff_1k.jpg", 2.2, (0.9, 0.9, 0.95))
    mask = WorldNoise(ctx.rng, 1.6)
    tint = np.array((0.2, 0.24, 0.37), np.float32)

    def shade(X, Z, ppm):
        a = snow.sample(X, Z, snow.levels[0].shape[1] / snow.meters / ppm)
        b = cob.sample(X, Z, cob.levels[0].shape[1] / cob.meters / ppm)
        trod = smoothstep(9.0, 2.0, np.abs(X)) * smoothstep(12.5, 7.0, Z)  # ušlapaný střed
        k = smoothstep(0.5, 0.7, mask(X, Z) * 0.8 + trod * 0.45)[..., None]
        rgb = (a * (1 - k) + b * k * 0.8) * tint
        lit = a * 0.5 + b * 0.5
        for lx, lz, col, rad in lights:
            d2 = (X - lx) ** 2 + (Z - lz) ** 2
            rgb = rgb + (0.7 / (1 + d2 / rad ** 2))[..., None] * np.asarray(col, np.float32) * lit
        return rgb

    return FloorLayer("l7_floor", 258, shade)


def wall_layer(ctx):
    f = 0.5
    L = Layer("l8_wall", f, h=330)
    ppm = PPM * f
    y = row_of(f) + 2
    bx = [center_x(f, s) for s in BRAZIERS]
    lights = [(x, y - 62, 30.0, FIRE, 70.0) for x in bx]
    wall_mood = {**MOOD, "tint": (0.27, 0.32, 0.47), "snow": {**SNOW, "edge": 4, "caps": 1.0}}
    wall = ctx.card("wall_0").scaled(ppm)
    par = ctx.card("parapet_0").scaled(ppm)
    for seg, xs in ((wall, (-40, bx[0] - 6)), (par, (bx[0] - 30, bx[1] + 30)), (wall, (bx[1] + 6, L.w + 40))):
        w = seg.a.shape[1]
        x = xs[0]
        while x < xs[1] - 8:
            c = seg.copy()
            cw = int(min(w, xs[1] - x))
            c.a, c.rgb, c.n, c.m = c.a[:, :cw], c.rgb[:, :cw], c.n[:, :cw], c.m[:, :cw]
            grade(c, wall_mood, ctx.rng)
            oy = y - seg.anchor[1]
            point_light(c, x, oy, lights)
            L.put(c.premul(), x, oy)
            x += cw - 2
    braz = ctx.card("brazier_0").scaled(ppm * 1.15)
    frames = water.flame_frames(8, 34, 26, ctx.rng)
    halo = water.glow(110, 150, FIRE, 0.55, 0.32)
    for i, x in enumerate(bx):
        c = braz.copy()
        grade(c, {**MOOD, "snow": None}, ctx.rng)
        L.put(c, x, y + 10)
        top = y + 10 - c.anchor[1] + 8
        L.add_glow((x - 75, top - 62, 150, 110), halo, base=0.75, amp=0.18, freq=0.11, phase=i * 2.1)
        L.add_anim((x - 13, top - 30, 26, 34), frames, ticks=4, phase=i * 5)
    return L, bx, y


def front_layer(ctx):
    f = 1.3
    L = Layer("l9_front", f, h=360, front=True)
    ppm = PPM * f
    dark = {**MOOD, "tint": (0.16, 0.19, 0.3), "snow": {**SNOW, "col": (0.3, 0.35, 0.5)}}
    bank = ctx.prepared("snowbank_0", ppm * 0.6, dark)
    fence = ctx.prepared("palisade_0", ppm * 0.55, dark)
    L.put(fence, 150, 352)
    L.put(bank, 110, 380)
    L.put(fence, L.w - 170, 354)
    L.put(bank, L.w - 120, 382)
    return L


def build(ctx):
    sky_l, sky_rgb = sky_layer(ctx)
    fog = sky_rgb[175:185].mean((0, 1)).astype(np.float32)
    wall, bx, wy = wall_layer(ctx)
    # světla mís pro podlahu: světové X, Z (vrstva f=0.5 -> hloubka Z0/0.5)
    from floor import Z0
    W = layer_w(0.5)
    lights = [((x - W / 2) / (PPM * 0.5), Z0 / 0.5 - 0.6, FIRE, 2.6) for x in bx]
    layers = [sky_l, clouds_layer(ctx), town_layer(ctx), river_layer(ctx), slope_layer(ctx, fog),
              rotunda_layer(ctx), firs_layer(ctx), floor_layer(ctx, lights), wall, front_layer(ctx)]
    meta = {"name": "Frost Citadel", "horizon": 180, "fighterTint": [0.72, 0.8, 1.0], "ambient": ["amb_wind", "amb_fire", "amb_gong"],
            "particles": [{"kind": "snow", "count": 170, "depth": [0.2, 1.5], "wind": [0.35, 0], "speed": [0.5, 1.1]}]}
    return layers, meta
