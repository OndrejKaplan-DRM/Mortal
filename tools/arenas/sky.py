"""Nebe a dálka pro arény: čtení Radiance HDR (RGBE), výřez HDRI do pohledu kamery, noční nebe, mraky
(vodorovně dlaždicové), hřebeny kopců a silueta města s okny.

Kamera arény: horizont v řádku HORIZON, ohnisko F_PX (vodorovné FOV ~60°); vše lineární RGB.
"""
import os

import numpy as np

from paint import Canvas, blur, fbm, premul, ridge1d, smoothstep, value_noise

HORIZON = 180
F_PX = 554.0


def read_hdr(path, cache_dir="/home/claude/cache/arena_cards"):
    """Radiance .hdr -> float32 (h, w, 3); výsledek se ukládá do cache jako .npy."""
    cache = os.path.join(cache_dir, os.path.basename(path) + ".npy")
    if os.path.exists(cache):
        return np.load(cache)
    data = open(path, "rb").read()
    pos = 0
    while True:
        end = data.index(b"\n", pos)
        line = data[pos:end]
        pos = end + 1
        if not line.strip():
            break
    end = data.index(b"\n", pos)
    res = data[pos:end].split()
    pos = end + 1
    h, w = int(res[1]), int(res[3])
    buf = np.frombuffer(data, np.uint8)
    out = np.empty((h, w, 4), np.uint8)
    for y in range(h):
        if buf[pos] == 2 and buf[pos + 1] == 2 and (int(buf[pos + 2]) << 8 | int(buf[pos + 3])) == w:
            pos += 4
            for ch in range(4):
                x = 0
                row = out[y, :, ch]
                while x < w:
                    c = int(buf[pos])
                    pos += 1
                    if c > 128:
                        n = c - 128
                        row[x:x + n] = buf[pos]
                        pos += 1
                    else:
                        row[x:x + c] = buf[pos:pos + c]
                        pos += c
                        n = c
                    x += n
        else:
            out[y] = buf[pos:pos + w * 4].reshape(w, 4)
            pos += w * 4
    e = out[..., 3].astype(np.int32)
    scale = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0).astype(np.float32)
    rgb = (out[..., :3].astype(np.float32) + 0.5) * scale[..., None]
    os.makedirs(cache_dir, exist_ok=True)
    np.save(cache, rgb)
    return rgb


def sun_azimuth(hdr):
    """Azimut (stupně, 0 = střed obrázku) nejjasnějšího místa = slunce."""
    lum = hdr.sum(-1)
    y, x = np.unravel_index(np.argmax(lum), lum.shape)
    h, w = lum.shape
    return (x / w - 0.5) * 360.0, (0.5 - y / h) * 180.0


def hdri_view(hdr, yaw, W, H, horizon=HORIZON, f=F_PX, lift=0.0, vscale=1.0):
    """Pinhole pohled do ekvirektangulární HDRI; yaw = azimut středu (°), lift = posun nahoru (°),
    vscale = natažení elevace (víc oblohy nad obzorem bez posunu obzoru)."""
    hh, ww = hdr.shape[:2]
    px = (np.arange(W) + 0.5 - W / 2) / f
    py = (horizon - (np.arange(H) + 0.5)) / f
    dx = np.broadcast_to(px[None], (H, W))
    dy = np.broadcast_to(py[:, None], (H, W))
    az = np.degrees(np.arctan2(dx, 1.0)) + yaw
    el = np.degrees(np.arctan2(dy, np.sqrt(dx * dx + 1.0))) * vscale + lift
    u = ((az / 360.0 + 0.5) % 1.0) * ww
    v = np.clip((0.5 - el / 180.0) * hh, 0, hh - 1.001)
    u0 = np.floor(u).astype(int) % ww
    v0 = np.floor(v).astype(int)
    fu, fv = (u - np.floor(u))[..., None], (v - v0)[..., None]
    u1 = (u0 + 1) % ww
    a = hdr[v0, u0] * (1 - fu) + hdr[v0, u1] * fu
    b = hdr[v0 + 1, u0] * (1 - fu) + hdr[v0 + 1, u1] * fu
    return (a * (1 - fv) + b * fv).astype(np.float32)


def tonemap(rgb, exposure=1.0, white=1.0):
    """Exponenciální tónování (měkké světlo, nepřepálí slunce)."""
    return (1 - np.exp(-rgb * exposure)) * white


def gradient(H, W, stops):
    """Svislý přechod: stops = [(řádek, lineární rgb), ...]."""
    ys = np.array([s[0] for s in stops], np.float32)
    cols = np.array([s[1] for s in stops], np.float32)
    r = np.arange(H, dtype=np.float32)
    out = np.stack([np.interp(r, ys, cols[:, i]) for i in range(3)], -1)
    return np.broadcast_to(out[:, None], (H, W, 3)).copy()


def night_sky(W, H, rng, moon, horizon=HORIZON, glow=(0.09, 0.05, 0.03)):
    """Zimní večer: tmavě modrý přechod, zatažená pokrývka, měsíc za mraky, záře města u obzoru."""
    sky = gradient(H, W, [(0, (0.006, 0.009, 0.022)), (horizon * 0.55, (0.012, 0.018, 0.04)),
                          (horizon - 12, (0.035, 0.035, 0.06)), (horizon + 30, (0.06, 0.045, 0.05))])
    ov = fbm(H, W, 90, rng, 6)
    ov2 = fbm(H, W, 30, rng, 4)
    cover = smoothstep(0.35, 0.75, ov * 0.75 + ov2 * 0.25)
    yy, xx = np.indices((H, W), dtype=np.float32)
    mx, my = moon
    d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    halo = np.exp(-d / 55.0) * 0.18 + np.exp(-d / 14.0) * 0.35
    disc = smoothstep(9.5, 7.5, d) * (1 - cover * 0.85)
    moonlit = (0.55 + 0.45 * np.exp(-d / 160.0))[..., None]
    clouds = np.asarray((0.03, 0.035, 0.055), np.float32) * moonlit + halo[..., None] * np.asarray((0.5, 0.55, 0.65)) * 0.5
    sky = sky * (1 - cover[..., None] * 0.6) + clouds * cover[..., None] * 0.7
    sky += halo[..., None] * np.asarray((0.45, 0.5, 0.6), np.float32) * (1 - cover[..., None] * 0.5)
    sky += disc[..., None] * np.asarray((0.95, 0.95, 0.9), np.float32)
    citg = np.exp(-np.clip(horizon + 10 - yy, 0, None) / 38.0)
    sky += citg[..., None] * np.asarray(glow, np.float32) * (0.6 + 0.4 * cover[..., None])
    stars = (rng.random((H, W)) > 0.9985) * (1 - cover) * smoothstep(horizon, horizon * 0.4, yy)
    sky += blur(stars.astype(np.float32), 0.6)[..., None] * 0.9
    return sky


def clouds(W, H, rng, lit, shade, light_dir=(-1.0, 0.4), cell=70, cover=0.5, soft=0.18, band=(0.1, 0.8),
           alpha=0.85):
    """Vrstva mraků (vodorovně dlaždicová): hustota z fbm, osvětlení podle rozdílu hustoty proti světlu."""
    d = fbm(H, W, cell, rng, 6, 0.55, wrap=True) * 0.8 + fbm(H, W, cell / 3, rng, 4, 0.5, wrap=True) * 0.2
    rows = np.arange(H, dtype=np.float32) / H
    env = smoothstep(band[0] - 0.1, band[0] + 0.15, rows) * smoothstep(band[1] + 0.15, band[1] - 0.1, rows)
    dens = smoothstep(1 - cover, 1 - cover + soft, d * env[:, None] + (env[:, None] - 1) * 0.3)
    lx, ly = light_dir
    sh = np.roll(np.roll(dens, int(round(-lx * 6)), 1), int(round(ly * 6)), 0)
    lightk = np.clip(0.5 + (dens - sh) * 1.6 + (1 - rows[:, None]) * 0.15, 0, 1)
    col = np.asarray(shade, np.float32) + (np.asarray(lit, np.float32) - np.asarray(shade, np.float32)) * lightk[..., None]
    a = blur(dens, 0.8) * alpha
    return premul(col, a)


def ridge_layer(W, H, rng, base_row, amp, cell, col_top, col_bot, rim=None, trees=0.0, wrap=False, rim_x=None):
    """Hřbet kopců: silueta z 1D fbm, svislý přechod barvy, světlý lem nahoře, drobné stromky na hraně."""
    prof = ridge1d(W, cell, rng, 6, wrap)
    top = base_row - amp * prof
    yy = np.arange(H, dtype=np.float32)[:, None]
    if trees > 0:  # zubatá hrana z drobných korun
        bumps = value_noise(1, W, 3.0, rng)[0] * trees + value_noise(1, W, 1.2, rng)[0] * trees * 0.5
        top = top - bumps
    a = np.clip(yy - top[None] + 0.5, 0, 1)
    t = np.clip((yy - top[None]) / max(1.0, H - top.min()), 0, 1)[..., None]
    col = np.asarray(col_top, np.float32) * (1 - t) + np.asarray(col_bot, np.float32) * t
    tex = fbm(H, W, 12, rng, 4)[..., None]
    col = col * (0.85 + 0.3 * tex)
    if rim is not None:
        edge = np.exp(-np.clip(yy - top[None], 0, None) / 2.5)
        if rim_x is not None:
            edge = edge * rim_x[None]
        col = col + edge[..., None] * np.asarray(rim, np.float32)
    return premul(col, a), top


def skyline(W, H, rng, ground_row, scale=1.0, col=(0.012, 0.012, 0.02), lit=(1.0, 0.62, 0.25), spires=4):
    """Silueta gotického města: domy se štíty, věže se špicí, okna svítí (vrací vrstvu a masku oken)."""
    cv = Canvas(W, H)
    shape = np.zeros((H, W), np.float32)
    win = np.zeros((H, W), np.float32)
    x = 0
    while x < W:
        bw = int(rng.integers(10, 26) * scale)
        bh = int(rng.integers(14, 34) * scale)
        roof = int(rng.integers(5, 14) * scale)
        x0, x1 = x, min(W, x + bw)
        y0 = ground_row - bh
        shape[y0:ground_row, x0:x1] = 1
        for i in range(x0, x1):  # sedlová střecha
            k = 1 - abs((i - x0) / max(1, bw - 1) * 2 - 1)
            shape[max(0, int(y0 - roof * k)):y0, i] = 1
        for wy in range(y0 + 4, ground_row - 3, max(5, int(7 * scale))):
            for wx in range(x0 + 3, x1 - 3, max(5, int(6 * scale))):
                if rng.random() < 0.28:
                    win[wy:wy + 2, wx:wx + 2] = 0.6 + 0.4 * rng.random()
        x = x1 + int(rng.integers(0, 4))
    for _ in range(spires):  # věže a špice
        cx = int(rng.integers(20, W - 20))
        tw = int(rng.integers(8, 14) * scale)
        th = int(rng.integers(40, 70) * scale)
        sp = int(rng.integers(22, 44) * scale)
        y0 = ground_row - th
        shape[y0:ground_row, cx - tw // 2:cx + tw // 2] = 1
        for j in range(sp):
            half = tw / 2 * (1 - j / sp)
            shape[y0 - j, int(cx - half):int(cx + half) + 1] = 1
        for wy in range(y0 + 6, ground_row - 6, int(12 * scale)):
            if rng.random() < 0.6:
                win[wy:wy + 3, cx - 1:cx + 1] = 1.0
    win *= shape
    rgb = np.broadcast_to(np.asarray(col, np.float32), (H, W, 3)).copy()
    rgb += win[..., None] * np.asarray(lit, np.float32) * 1.4
    glow = blur(win, 2.0) * 0.6
    cv.px = premul(rgb, np.clip(shape, 0, 1))
    return cv, glow
