"""Pohyblivé prvky arén kreslené kódem: vodopád (sloup + svisle dlaždicový pruh pro flow), mlha, řeka s krami
(vodorovně dlaždicová), plameny (snímky pro anim), záře (pro glow s blikáním).

Všechno vrací premultiplied lineární RGBA (h, w, 4) float32.
"""
import numpy as np

from paint import blur, fbm, premul, smoothstep, value_noise


def _noise_y(h, cols, cell_y, rng):
    """Šum podél y s periodou h, sloupce nezávislé: (h, cols)."""
    gh = max(1, int(round(h / cell_y)))
    g = rng.random((gh, cols)).astype(np.float32)
    y = np.arange(h) / (h / gh)
    y0 = np.floor(y).astype(int)
    f = (y - y0).astype(np.float32)[:, None]
    f = f * f * (3 - 2 * f)
    return g[y0 % gh] * (1 - f) + g[(y0 + 1) % gh] * f


def streaks(h, w, rng, cell_x=2.0, cell_y=26.0, octaves=3):
    """Svislé proužky vody periodické v ose y (perioda h)."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cy = cell_y / 2 ** o
        cx = max(1.0, cell_x / 2 ** (o * 0.5))
        cols = int(np.ceil(w / cx)) + 2
        n = _noise_y(h, cols, cy, rng)
        xs = np.arange(w) / cx
        x0 = np.floor(xs).astype(int)
        fx = (xs - x0)[None].astype(np.float32)
        out += amp * (n[:, x0] * (1 - fx) + n[:, x0 + 1] * fx)
        tot += amp
        amp *= 0.55
    return out / tot


def waterfall(h, w, rng, tint=(0.85, 0.9, 1.0), lip=6):
    """Statický sloup vodopádu: měkké okraje, proužky, světlejší přepad nahoře, pěna dole."""
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None]
    yy = np.arange(h, dtype=np.float32)[:, None]
    widen = 1 + 0.35 * (yy / h)
    edge = smoothstep(1.0, 0.55, np.abs(xx) / widen)
    s = streaks(h, w, rng)
    a = edge * (0.45 + 0.5 * smoothstep(0.35, 0.75, s))
    a *= smoothstep(0, lip, yy)
    col = np.asarray(tint, np.float32) * (0.55 + 0.5 * s[..., None])
    col = col + np.exp(-yy / 5.0)[..., None] * 0.35
    foam = smoothstep(h - 26, h, yy) * (0.5 + 0.5 * fbm(h, w, 5, rng, 3))
    a = np.clip(a + foam * 0.5 * edge, 0, 1)
    col = col + foam[..., None] * 0.3
    return premul(col, a)


def waterfall_flow(h, w, rng, tint=(0.95, 0.97, 1.0), alpha=0.75):
    """Pruh pro flow: rychlé světlé proužky, svisle periodický (perioda h), okraje tlumené."""
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None]
    edge = smoothstep(1.0, 0.4, np.abs(xx))
    s = streaks(h, w, rng, 1.5, 18.0, 3)
    a = smoothstep(0.55, 0.85, s) * edge * alpha
    col = np.broadcast_to(np.asarray(tint, np.float32), (h, w, 3)) * (0.8 + 0.4 * s[..., None])
    return premul(col, a)


def mist(h, w, rng, blobs, col=(0.9, 0.85, 0.8), alpha=0.55, band=None):
    """Mlha: měkké chuchvalce (x, y, rx, ry) + volitelný pás (řádek, výška) přes celou šířku."""
    yy, xx = np.indices((h, w), dtype=np.float32)
    m = np.zeros((h, w), np.float32)
    for (bx, by, rx, ry) in blobs:
        m = np.maximum(m, np.exp(-(((xx - bx) / rx) ** 2 + ((yy - by) / ry) ** 2)))
    if band is not None:
        row, bh = band
        m = np.maximum(m, np.exp(-(((yy - row) / bh) ** 2)) * 0.8)
    tex = fbm(h, w, 40, rng, 4)
    m = m * (0.55 + 0.6 * tex)
    return premul(np.broadcast_to(np.asarray(col, np.float32), (h, w, 3)), np.clip(m, 0, 1) * alpha)


def river(h, w, rng, water=(0.01, 0.014, 0.03), ice=(0.32, 0.38, 0.5), glints=(1.0, 0.6, 0.25)):
    """Zamrzající řeka (vodorovně dlaždicová): vlnky, odlesky světel, kry zploštělé perspektivou."""
    yy = np.arange(h, dtype=np.float32)[:, None]
    depth = yy / h
    rip = fbm(h, w, 6, rng, 3, wrap=True)
    col = np.asarray(water, np.float32) * (0.7 + 0.6 * rip[..., None]) * (0.8 + 0.4 * depth[..., None])
    gl = np.zeros((h, w), np.float32)
    for _ in range(18):  # svislé odlesky světel z druhého břehu
        x = rng.integers(0, w)
        gw = rng.integers(1, 3)
        length = rng.integers(h // 3, h)
        gl[:length, x:x + gw] += rng.random() * 0.7 + 0.3
    gl = blur(gl, 0.7) * (0.4 + 0.6 * fbm(h, w, 3, rng, 2, wrap=True))
    col = col + gl[..., None] * np.asarray(glints, np.float32) * 0.5
    floe = fbm(h, w * 1, 14, rng, 4, wrap=True)
    fl = smoothstep(0.6, 0.66, floe) * smoothstep(0.0, 3.0, yy) * smoothstep(h, h - 3.0, yy)
    col = col * (1 - fl[..., None]) + np.asarray(ice, np.float32) * (0.75 + 0.4 * floe[..., None]) * fl[..., None]
    return premul(col, np.ones((h, w), np.float32))


def flame_frames(n, h, w, rng, hot=(1.0, 0.85, 0.45), mid=(1.0, 0.42, 0.08), cool=(0.55, 0.08, 0.02)):
    """n snímků plamene: šum stoupá nahoru, obálka pevná (úzká nahoře), barva podle teploty."""
    period = h
    base = value_noise(w, period * 2, 7, rng, wrap=True).T  # (2h, w) periodický ve svislém směru
    base2 = value_noise(w, period * 2, 3, rng, wrap=True).T
    yy = np.arange(h, dtype=np.float32)[:, None] / h  # 0 nahoře
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None]
    frames = []
    for i in range(n):
        off = int(i * period * 2 / n)
        nz = np.roll(base, -off, 0)[:h] * 0.65 + np.roll(base2, -off * 2, 0)[:h] * 0.35
        width = 0.15 + 0.85 * yy ** 0.8
        sway = 0.12 * np.sin(i / n * 6.283 + yy * 4)
        env = smoothstep(1.0, 0.2, np.abs(xx - sway * (1 - yy)) / width)
        heat = np.clip(env * (0.35 + 0.9 * nz) * (0.25 + 0.95 * yy), 0, 1.4)
        a = smoothstep(0.25, 0.55, heat)
        t = np.clip(heat, 0, 1.2)[..., None]
        col = np.where(t > 0.75, np.asarray(mid) + (np.asarray(hot) - np.asarray(mid)) * ((t - 0.75) / 0.45),
                       np.asarray(cool) + (np.asarray(mid) - np.asarray(cool)) * (t / 0.75))
        frames.append(premul(col.astype(np.float32) * 1.4, a))
    return frames


def glow(h, w, col=(1.0, 0.55, 0.2), strength=0.6, fall=0.35):
    """Měkká záře (elipsa) pro glow regiony."""
    yy, xx = np.indices((h, w), dtype=np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.exp(-d / fall) * smoothstep(1.0, 0.7, d) * strength
    return premul(np.broadcast_to(np.asarray(col, np.float32), (h, w, 3)), a)
