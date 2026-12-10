"""Aréna Behemoth's Lair (id behemoths-lair): doupě obra v hoře. Obří ústí jeskyně, za ním hořící nebe a sopečné
štíty, pod nimi lávové jezero; strop se stalaktity, kamenný trůn s trofejí býčí hlavy mezi dvěma sochami,
ohniště, praskliny s lávou v podlaze, jiskry ve vzduchu. Tady se bojuje s bossem turnaje.

Vrstvy (zezadu): nebe (HDRI the_sky_is_on_fire), dým (posun), sopky, lávové jezero (flow + záře),
stěny a strop jeskyně se stalaktity, trůn se sochami, řetězy (kmitají), podlaha (praskliny s lávou),
ohniště (plameny + záře), popředí (krápníky a kamení).
"""
import numpy as np

from compose import FloorLayer, Layer, center_x, layer_w
from floor import Tex, WorldNoise, row_of
from paint import blur, fbm, grade, point_light, premul, ridge1d, smoothstep, value_noise
import sky
import water

PH = "/home/claude/cache/ph"
PPM = 88.2
LAVA = (1.0, 0.36, 0.06)
FIRE = (1.0, 0.5, 0.16)
MOOD = {"tint": (0.5, 0.4, 0.37), "rim": {"dir": (0.15, 0.35, -1.0), "col": (1.5, 0.42, 0.1), "pow": 1.8}, "sat": 1.0}
DARK = {"tint": (0.16, 0.12, 0.12), "rim": {"dir": (0.0, 0.4, -1.0), "col": (0.9, 0.22, 0.05), "pow": 2.2}, "sat": 0.9}
PITS = (130, 510)  # obrazovkové x ohnišť při kameře uprostřed


def sky_layer(ctx):
    L = Layer("l0_sky", 0.0, h=270)
    hdr = sky.read_hdr(f"{PH}/hdris/the_sky_is_on_fire_2k.hdr")
    az, _ = sky.sun_azimuth(hdr)
    v = sky.hdri_view(hdr, az + 10, 640, 270, vscale=1.6)
    rgb = sky.tonemap(v * np.array([1.25, 0.62, 0.42], np.float32), 0.55)
    yy = np.arange(270, dtype=np.float32)[:, None, None]
    rgb += np.exp(-np.clip(200 - yy, 0, None) / 26.0) * np.array([0.5, 0.12, 0.02], np.float32)  # záře lávy
    L.cv.px = premul(np.clip(rgb, 0, 1.4), np.ones((270, 640), np.float32))
    return L


def smoke_layer(ctx):
    L = Layer("l1_smoke", 0.012, h=170, y=0, w=1024, repeat=True, scroll=[0.09, 0])
    L.cv.px = sky.clouds(1024, 170, ctx.rng, lit=(0.55, 0.16, 0.06), shade=(0.04, 0.015, 0.015), light_dir=(0, 1),
                         cell=100, cover=0.5, soft=0.32, band=(0.0, 0.85), alpha=0.7)
    return L


def peaks_layer(ctx):
    f = 0.03
    W = layer_w(f)
    L = Layer("l2_peaks", f, h=240)
    far, top = sky.ridge_layer(W, 240, ctx.rng, 190, 70, 110, (0.07, 0.03, 0.03), (0.02, 0.01, 0.012), rim=(0.9, 0.25, 0.05))
    L.cv.px = far
    for _ in range(5):  # lávové stružky po svazích
        x = int(ctx.rng.integers(40, W - 40))
        y0 = int(top[x]) + 4
        streak = np.zeros((190 - y0 + 8, 9), np.float32)
        streak[:, 3:6] = 1.0
        streak *= fbm(streak.shape[0], 9, 6, ctx.rng, 3) * 1.6
        g = blur(streak, 1.2)
        L.add_glow((x - 4, y0, 9, g.shape[0]), premul(np.broadcast_to(np.array(LAVA, np.float32), g.shape + (3,)), np.clip(g, 0, 0.9)),
                   base=0.7, amp=0.3, freq=0.02 + 0.02 * ctx.rng.random(), phase=ctx.rng.random() * 6)
    return L


def lava_tex(h, w, rng):
    """Lávové jezero (vodorovně dlaždicové): tmavá krusta, žhnoucí trhliny, světlejší dál k obzoru."""
    crust = fbm(h, w, 10, rng, 4, wrap=True)
    cracks = 1 - np.abs(fbm(h, w, 7, rng, 3, wrap=True) - 0.5) * 2
    hot = smoothstep(0.82, 0.96, cracks) + smoothstep(0.62, 0.8, 1 - crust) * 0.6
    col = np.asarray((0.05, 0.02, 0.015), np.float32) * (0.6 + crust[..., None])
    col = col + np.clip(hot, 0, 1.2)[..., None] * np.asarray(LAVA, np.float32) * 1.3
    return premul(col, np.ones((h, w), np.float32))


def lava_layer(ctx):
    """Lávové jezero pod sopkami: úzký pás s měkkými okraji, před ním tmavý skalnatý břeh."""
    f = 0.06
    L = Layer("l3_lava", f, h=272)
    y0, hh = 197, 14
    reps = L.w // 512 + 1
    tex = np.concatenate([lava_tex(hh, 512, ctx.rng)] * reps, 1)[:, :L.w].copy()
    ramp = np.minimum(smoothstep(0, 4, np.arange(hh, dtype=np.float32)), smoothstep(hh, hh - 3, np.arange(hh, dtype=np.float32)))
    tex *= ramp[:, None, None]
    L.cv.over(tex, 0, y0)
    L.add_flow((0, y0, L.w, hh), tex, -0.15)
    halo = water.glow(60, L.w, LAVA, 0.4, 0.5)
    L.add_glow((0, y0 - 40, L.w, 60), halo, base=0.75, amp=0.2, freq=0.03)
    shore, _ = sky.ridge_layer(L.w, 272, ctx.rng, 210, 7, 26, (0.06, 0.03, 0.025), (0.025, 0.012, 0.012), rim=(0.7, 0.18, 0.04), trees=1.2)
    L.cv.over(shore, 0, 0)
    return L


def cave_layer(ctx):
    """Ústí jeskyně: skalní stěny po stranách a strop se stalaktity rámují nebe."""
    f = 0.16
    W = layer_w(f)
    L = Layer("l4_cave", f, h=340)
    rows = np.arange(340, dtype=np.float32)[:, None]
    prof = ridge1d(W, 90, ctx.rng, 6)
    spikes = np.clip(value_noise(1, W, 6.0, ctx.rng)[0] - 0.45, 0, None) * 120  # stalaktity
    ceil = 26 + 40 * prof + spikes ** 1.2
    xs = np.arange(W, dtype=np.float32)
    side = np.maximum(smoothstep(W * 0.28, W * 0.05, xs), smoothstep(W * 0.72, W * 0.95, xs))
    ceil = ceil + side * 260
    a = np.clip(ceil[None] - rows + 0.5, 0, 1)
    tex = fbm(340, W, 14, ctx.rng, 4)[..., None]
    col = np.asarray((0.05, 0.03, 0.03), np.float32) * (0.7 + 0.6 * tex)
    edge = np.exp(-np.clip(ceil[None] - rows, 0, None) / 3.0)[..., None]
    col = col + edge * np.asarray((0.75, 0.2, 0.05), np.float32)
    L.cv.px = premul(col, a)
    for name, x, k, fl in (("rock_face_01_0", W * 0.06, 1.6, False), ("rock_face_01_120", W * 0.95, 1.5, True)):
        c = ctx.prepared(name, PPM * f * k, DARK, flip=fl)
        L.put(c, x, int(row_of(f)) + 10)
    return L


def throne_layer(ctx):
    """Trůn: skalní stěna jako opěradlo, hromada balvanů jako stupeň, nahoře bronzová býčí hlava, po stranách
    dvě velké gotické sochy (strážci)."""
    f = 0.26
    L = Layer("l5_throne", f, h=330)
    cx = center_x(f, 320)
    base = int(row_of(f)) + 4
    ppm = PPM * f
    back = ctx.prepared("rock_face_02_0", ppm * 1.9, MOOD)
    L.put(back, cx, base)
    top = base - int(back.anchor[1] - np.argmax(back.a.max(1) > 0.3))
    skull = ctx.prepared("bull_head_0", ppm * 4.2, {**MOOD, "tint": (0.7, 0.55, 0.45)})
    L.put(skull, cx, top + int(skull.a.shape[0] * 0.55))
    for name, dx, k in (("boulder_01_0", -70, 2.2), ("boulder_01_200", 76, 2.0), ("boulder_01_90", 0, 2.6)):
        L.put(ctx.prepared(name, ppm * k, MOOD), cx + dx, base + 4)
    for dx, fl in ((-175, False), (175, True)):  # strážní sochy zepředu, pravá zrcadlově
        st = ctx.prepared("gothic_statue_0", ppm * 2.3, MOOD, flip=fl)
        L.put(st, cx + dx, base + 6)
    return L


def chains_layer(ctx):
    """Řetězy visící ze stropu (kmitají ve větru z ohně)."""
    f = 0.34
    L = Layer("l6_chains", f, h=300, sway={"amp": 1.2, "freq": 0.02, "rows": [0, 300]})
    for k in range(6):
        x = int(80 + k * (L.w - 160) / 5 + ctx.rng.normal(0, 18))
        length = int(90 + ctx.rng.random() * 120)
        for i in range(0, length, 7):
            link = np.zeros((9, 6, 4), np.float32)
            yy, xx = np.indices((9, 6), dtype=np.float32)
            ring = (np.abs(((xx - 2.5) / 2.5) ** 2 + ((yy - 4) / 4) ** 2 - 0.8) < 0.35).astype(np.float32)
            if (i // 7) % 2:
                ring = (np.abs(xx - 2.5) < 1).astype(np.float32) * (yy > 1) * (yy < 8)
            lit = 0.05 + 0.25 * (xx / 6)
            link[..., :3] = (np.array([0.06, 0.05, 0.05], np.float32) + lit[..., None] * np.array(FIRE, np.float32)) * ring[..., None]
            link[..., 3] = ring
            L.cv.over(link, x - 3, i)
    return L


def floor_layer(ctx, lights):
    burn = Tex(f"{PH}/textures/burned_ground_01_diff_1k.jpg", 2.6, (0.55, 0.45, 0.42))
    crack = Tex(f"{PH}/textures/cracked_red_ground_diff_1k.jpg", 3.0, (0.6, 0.4, 0.34))
    mask = WorldNoise(ctx.rng, 2.0)
    veins = WorldNoise(ctx.rng, 0.8)

    def shade(X, Z, ppm):
        a = burn.sample(X, Z, burn.levels[0].shape[1] / burn.meters / ppm)
        b = crack.sample(X, Z, crack.levels[0].shape[1] / crack.meters / ppm)
        k = smoothstep(0.45, 0.65, mask(X, Z))[..., None]
        rgb = (a * (1 - k) + b * k) * 0.55
        v = 1 - np.abs(veins(X, Z) - 0.5) * 2  # lávové žíly v puklinách (tenké, jen v popraskané zemi)
        hot = smoothstep(0.955, 0.99, v) * smoothstep(0.5, 0.75, mask(X, Z))
        rgb = rgb + hot[..., None] * np.asarray(LAVA, np.float32) * 1.1
        lit = a * 0.5 + b * 0.5
        for lx, lz, col, rad in lights:
            d2 = (X - lx) ** 2 + (Z - lz) ** 2
            rgb = rgb + (0.8 / (1 + d2 / rad ** 2))[..., None] * np.asarray(col, np.float32) * lit
        return rgb

    return FloorLayer("l7_floor", 258, shade)


def fire_layer(ctx):
    f = 0.5
    L = Layer("l8_fire", f, h=330)
    ppm = PPM * f
    y = int(row_of(f)) + 2
    bx = [center_x(f, s) for s in PITS]
    lights = [(x, y - 40, 30.0, FIRE, 80.0) for x in bx]
    pit = ctx.card("stone_fire_pit_0").scaled(ppm * 1.35)
    frames = water.flame_frames(8, 46, 34, ctx.rng)
    halo = water.glow(140, 180, FIRE, 0.6, 0.32)
    for i, x in enumerate(bx):
        c = pit.copy()
        grade(c, MOOD, ctx.rng)
        point_light(c, x - c.anchor[0], y + 8 - c.anchor[1], lights)
        L.put(c, x, y + 8)
        top = y + 8 - int(c.anchor[1]) + 6
        L.add_glow((x - 90, top - 90, 180, 140), halo, base=0.75, amp=0.2, freq=0.12, phase=i * 1.7)
        L.add_anim((x - 17, top - 40, 34, 46), frames, ticks=4, phase=i * 3)
    return L, bx, y


def front_layer(ctx):
    f = 1.3
    L = Layer("l9_front", f, h=360, front=True)
    ppm = PPM * f
    for name, x, y, k, fl in (("rock_face_02_0", 90, 392, 0.22, False), ("rock_face_02_180", L.w - 110, 396, 0.24, True)):
        L.put(ctx.prepared(name, ppm * k, DARK, flip=fl), x, y)
    return L


def build(ctx):
    fire, bx, fy = fire_layer(ctx)
    from floor import Z0
    W = layer_w(0.5)
    lights = [((x - W / 2) / (PPM * 0.5), Z0 / 0.5 - 0.6, FIRE, 2.8) for x in bx]
    layers = [sky_layer(ctx), smoke_layer(ctx), peaks_layer(ctx), lava_layer(ctx), cave_layer(ctx), throne_layer(ctx),
              chains_layer(ctx), floor_layer(ctx, lights), fire, front_layer(ctx)]
    meta = {"name": "Behemoth's Lair", "horizon": 180, "fighterTint": [1.0, 0.8, 0.66], "ambient": ["amb_fire", "amb_lava", "amb_growl"],
            "particles": [{"kind": "ember", "count": 120, "depth": [0.2, 1.5], "wind": [0.12, 0], "speed": [0.4, 1.0]}]}
    return layers, meta
