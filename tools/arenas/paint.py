"""Malířské pomůcky továrny arén (numpy): šum, rozmazání, plátno vrstvy, karty, přesvícení, sníh, podzim, opar,
kvantizace do palety s průhledností.

Barvy se drží lineárně a premultiplied (jako výstup Cycles); do sRGB až při uložení.
"""
import numpy as np
from PIL import Image

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0 - 0.5


def to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def to_lin(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def hexlin(h):
    """'#rrggbb' -> lineární RGB (np.array)."""
    h = h.lstrip("#")
    return to_lin(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def luma(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


# --- šum --------------------------------------------------------------------------------------------------------

def value_noise(h, w, cell, rng, wrap=False):
    """Hladký hodnotový šum 0..1, buňka `cell` px; wrap = vodorovně periodický (dlaždice)."""
    gh = int(np.ceil(h / cell)) + 2
    if wrap:
        gw = max(1, int(round(w / cell)))
        cx = w / gw
    else:
        gw = int(np.ceil(w / cell)) + 2
        cx = cell
    g = rng.random((gh, gw)).astype(np.float32)
    y = np.arange(h) / cell
    x = np.arange(w) / cx
    y0 = np.floor(y).astype(int)
    x0 = np.floor(x).astype(int)
    fy = (y - y0).astype(np.float32)
    fx = (x - x0).astype(np.float32)
    sy = fy * fy * (3 - 2 * fy)
    sx = fx * fx * (3 - 2 * fx)
    x1 = x0 + 1
    if wrap:
        x0 %= gw
        x1 %= gw
    a, b = g[y0][:, x0], g[y0][:, x1]
    c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x1]
    top = a + (b - a) * sx
    bot = c + (d - c) * sx
    return top + (bot - top) * sy[:, None]


def fbm(h, w, cell, rng, octaves=5, gain=0.5, wrap=False):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for i in range(octaves):
        c = cell / 2 ** i
        if c < 1.0:
            break
        out += amp * value_noise(h, w, c, rng, wrap)
        tot += amp
        amp *= gain
    return out / tot


def ridge1d(w, cell, rng, octaves=6, wrap=True):
    """Profil hřebene (1D fbm) 0..1."""
    return fbm(1, w, cell, rng, octaves, 0.5, wrap)[0]


# --- rozmazání -------------------------------------------------------------------------------------------------

def _box(a, r, axis):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode="edge")
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    n = c.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, n), axis=axis)
    lo = np.take(c, np.arange(0, n - 2 * r - 1), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, sigma, axes=(0, 1)):
    r = int(round(sigma))
    for _ in range(3):
        for ax in axes:
            a = _box(a, r, ax)
    return a


# --- plátno vrstvy ---------------------------------------------------------------------------------------------

class Canvas:
    """Premultiplied lineární RGBA plátno vrstvy + pomocné mapy (výška země v px pro opar)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = np.zeros((h, w, 4), np.float32)

    def over(self, img, x, y):
        """Položí premultiplied obrázek (h, w, 4) levým horním rohem na (x, y) s ořezem."""
        x, y = int(round(x)), int(round(y))
        h, w = img.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        src = img[y0 - y:y1 - y, x0 - x:x1 - x]
        dst = self.px[y0:y1, x0:x1]
        dst *= 1 - src[..., 3:4]
        dst += src

    def under(self, img):
        """Celoplošně pod stávající obsah (stejná velikost)."""
        self.px = self.px + img * (1 - self.px[..., 3:4])

    def fill_rows(self, rgb, top_row, alpha_rows=None):
        """Plná barva od řádku top_row dolů (např. podklad údolí)."""
        out = np.zeros_like(self.px)
        out[top_row:, :, :3] = rgb
        out[top_row:, :, 3] = 1.0
        if alpha_rows is not None:
            out[..., :] *= alpha_rows[:, None, None]
        self.under(out)

    def srgb8(self):
        a = self.px[..., 3:4]
        rgb = np.where(a > 1e-5, self.px[..., :3] / np.maximum(a, 1e-5), 0)
        out = np.concatenate([to_srgb(rgb), np.clip(a, 0, 1)], -1)
        return np.rint(out * 255).astype(np.uint8)


def premul(rgb, a):
    return np.concatenate([rgb * a[..., None], a[..., None]], -1).astype(np.float32)


# --- karty -----------------------------------------------------------------------------------------------------

class Card:
    """Karta z cards.py: lineární rgb (nepremultiplied), alfa, normála v pohledu, třída materiálu."""

    def __init__(self, path=None):
        if path is None:
            return
        d = np.load(path)
        rgba = d["rgba"].astype(np.float32)
        self.a = np.clip(rgba[..., 3], 0, 1)
        self.rgb = np.where(self.a[..., None] > 1e-4, rgba[..., :3] / np.maximum(self.a[..., None], 1e-4), 0)
        self.n = d["n"].astype(np.float32)
        self.m = d["m"]
        self.mpp = float(d["mpp"])
        self.anchor = d["anchor"].astype(np.float32)
        self.size_m = d["size_m"]

    def copy(self):
        c = Card()
        c.a, c.rgb, c.n, c.m = self.a.copy(), self.rgb.copy(), self.n.copy(), self.m.copy()
        c.mpp, c.anchor, c.size_m = self.mpp, self.anchor.copy(), self.size_m
        return c

    def scaled(self, ppm):
        """Přeškáluje na ppm pixelů na metr (LANCZOS po kanálech, alfa premultiplied kvůli okrajům)."""
        k = ppm * self.mpp
        h, w = self.a.shape
        nw, nh = max(1, int(round(w * k))), max(1, int(round(h * k)))
        filt = Image.LANCZOS if k < 1 else Image.BICUBIC

        def rs(ch):
            return np.asarray(Image.fromarray(ch.astype(np.float32), "F").resize((nw, nh), filt))

        a = np.clip(rs(self.a), 0, 1)
        pre = [rs(self.rgb[..., i] * self.a) for i in range(3)]
        c = Card()
        c.a = a
        c.rgb = np.stack([np.where(a > 1e-3, p / np.maximum(a, 1e-3), 0) for p in pre], -1).clip(0, None)
        nn = np.stack([rs(self.n[..., i] * self.a) for i in range(3)], -1)
        ln = np.linalg.norm(nn, axis=-1, keepdims=True)
        c.n = np.where(ln > 1e-4, nn / np.maximum(ln, 1e-4), 0).astype(np.float32)
        c.m = np.asarray(Image.fromarray(self.m).resize((nw, nh), Image.NEAREST))
        c.mpp = self.mpp / k
        c.anchor = self.anchor * np.array([nw / w, nh / h], np.float32)
        c.size_m = self.size_m
        return c

    def flipped(self):
        c = self.copy()
        c.a, c.rgb, c.n, c.m = c.a[:, ::-1], c.rgb[:, ::-1], c.n[:, ::-1].copy(), c.m[:, ::-1]
        c.n[..., 0] *= -1
        c.anchor[0] = self.a.shape[1] - self.anchor[0]
        return c

    def premul(self):
        return premul(self.rgb, self.a)


def grade(card, mood, rng=None):
    """Přesvícení karty podle nálady arény: tón, rim světlo zezadu, opar, sníh, podzim (vše podle normál)."""
    rgb = card.rgb * np.asarray(mood.get("tint", (1, 1, 1)), np.float32)
    n = card.n
    if "rim" in mood:  # protisvětlo (západ slunce za scénou)
        d = np.asarray(mood["rim"]["dir"], np.float32)
        d = d / np.linalg.norm(d)
        r = np.clip((n * d).sum(-1), 0, 1) ** mood["rim"].get("pow", 2.0)
        rgb = rgb + r[..., None] * np.asarray(mood["rim"]["col"], np.float32) * (card.a > 0.05)[..., None]
    if mood.get("autumn") is not None and rng is not None:
        rgb = autumn(rgb, card.m == 1, mood["autumn"], rng)
    if mood.get("snow"):
        rgb = snow(rgb, n, card.m, card.a, mood["snow"], rng or np.random.default_rng(1))
    if mood.get("sat") is not None:
        y = luma(rgb)[..., None]
        rgb = y + (rgb - y) * mood["sat"]
    card.rgb = np.clip(rgb, 0, None).astype(np.float32)
    return card


AUTUMN_TINTS = [(0.8, 0.16, 0.04), (0.98, 0.4, 0.06), (0.95, 0.62, 0.1), (0.85, 0.3, 0.05), (0.6, 0.1, 0.05)]


def autumn(rgb, mask, amount, rng):
    """Zbarví listí: jas zachová, odstín podle dvou náhodných tónů míchaných šumem."""
    h, w = mask.shape
    i, j = rng.choice(len(AUTUMN_TINTS), 2, replace=False)
    t1, t2 = (np.asarray(AUTUMN_TINTS[k], np.float32) for k in (i, j))
    nz = fbm(h, w, max(4, w / 6), rng, 4)[..., None]
    tint = t1 + (t2 - t1) * smoothstep(0.35, 0.65, nz)
    y = luma(rgb)[..., None] * 1.25
    lt = luma(tint)[..., None]
    new = y * tint / np.maximum(lt, 1e-3)
    k = (mask[..., None] * amount).astype(np.float32)
    return rgb * (1 - k) + new * k


def snow(rgb, n, m, a, cfg, rng):
    """Sníh na plochách obrácených nahoru (podle normály) a na horních hranách siluety (čepice na větvích)."""
    h, w = m.shape
    up = n[..., 1]
    nz = fbm(h, w, max(3, w / 10), rng, 4)
    k = max(1, int(cfg.get("edge", 2)))
    above = np.zeros_like(a)
    above[k:] = a[:-k]
    caps = blur(np.clip(a - above, 0, 1), 0.6) * cfg.get("caps", 0.9)
    cover = np.clip(smoothstep(cfg.get("lo", 0.18), cfg.get("hi", 0.55), up + (nz - 0.5) * 0.35) + caps, 0, 1)
    wcls = np.choose(np.minimum(m, 4), [0.0, 1.0, 0.65, 0.95, 1.0]).astype(np.float32)
    cover = cover * wcls * cfg.get("amount", 1.0)
    col = np.asarray(cfg.get("col", (0.75, 0.82, 0.95)), np.float32)
    light = 0.55 + 0.45 * np.clip(up, 0, 1)
    snowc = col * light[..., None]
    out = rgb * (1 - cover[..., None]) + snowc * cover[..., None]
    frost = cfg.get("frost", 0.12)
    return out * (1 - frost) + luma(out)[..., None] * np.asarray(col) * frost


def point_light(card, ox, oy, lights):
    """Bodová světla v souřadnicích vrstvy: [(x, y, z, barva, poloměr)]; karta leží levým horním rohem v (ox, oy).
    Přidá albedo * barva * max(0, n·l) * útlum (oheň na zdi, okna)."""
    h, w = card.a.shape
    yy, xx = np.indices((h, w), dtype=np.float32)
    px, py = xx + ox, yy + oy
    add = np.zeros((h, w, 3), np.float32)
    for lx, ly, lz, col, rad in lights:
        dx, dy, dz = lx - px, -(ly - py), np.full_like(px, lz)
        d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
        ndl = np.clip((card.n[..., 0] * dx + card.n[..., 1] * dy + card.n[..., 2] * dz) / d, 0, 1)
        fall = 1.0 / (1.0 + (d / rad) ** 2)
        add += (ndl * fall)[..., None] * np.asarray(col, np.float32)
    card.rgb = card.rgb + card.rgb * add * 2.5 + add * 0.015
    return card


def haze(canvas, col, amount, rows=None):
    """Vzdušná perspektiva: přimíchá barvu oparu (premultiplied, alfa beze změny); rows = násobek po řádcích."""
    a = canvas.px[..., 3:4]
    k = np.full((canvas.h, 1, 1), amount, np.float32) if rows is None else (rows * amount)[:, None, None].astype(np.float32)
    col = np.asarray(col, np.float32)
    canvas.px[..., :3] = canvas.px[..., :3] * (1 - k) + col * a * k


# --- kvantizace ------------------------------------------------------------------------------------------------

def _oklab(rgb_lin):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
    return np.cbrt(np.clip(rgb_lin @ m1.T, 0, None)) @ m2.T


def _assign(x, c, chunk=65536):
    cc = (c * c).sum(1)
    out = np.empty(len(x), np.int32)
    for i in range(0, len(x), chunk):
        xs = x[i:i + chunk]
        d = cc[None] - 2 * xs @ c.T
        out[i:i + chunk] = np.argmin(d, 1)
    return out


def kmeans_fast(x, k, iters=14, seed=3, sample=60000):
    rng = np.random.default_rng(seed)
    xs = x[rng.choice(len(x), min(sample, len(x)), replace=False)] if len(x) > sample else x
    k = min(k, len(np.unique(xs, axis=0)))
    c = [xs[rng.integers(len(xs))]]
    dmin = ((xs - c[0]) ** 2).sum(1)
    for _ in range(1, k):  # k-means++ s průběžným minimem
        p = dmin / dmin.sum() if dmin.sum() > 0 else None
        c.append(xs[rng.choice(len(xs), p=p)])
        dmin = np.minimum(dmin, ((xs - c[-1]) ** 2).sum(1))
    c = np.array(c, np.float32)
    for _ in range(iters):
        lab = _assign(xs, c)
        cnt = np.bincount(lab, minlength=k).astype(np.float32)
        for d in range(x.shape[1]):
            s = np.bincount(lab, weights=xs[:, d], minlength=k)
            c[:, d] = np.where(cnt > 0, s / np.maximum(cnt, 1), c[:, d])
    return c


def quantize(rgba8, k=128, dither=0.55, alpha_w=0.6, seed=3):
    """RGBA uint8 -> (indexy, paleta RGBA). Index 0 = průhledná. OKLab k-means + Bayer dithering v jasu."""
    h, w = rgba8.shape[:2]
    a = rgba8[..., 3].astype(np.float32) / 255
    vis = a > 0.01
    rgb = to_lin(rgba8[..., :3].astype(np.float32) / 255)
    lab = _oklab(rgb)
    feat = np.concatenate([lab, a[..., None] * alpha_w], -1)
    yy, xx = np.indices((h, w))
    feat_d = feat.copy()
    feat_d[..., 0] += BAYER[yy % 4, xx % 4] * dither * 0.045
    fv = feat[vis].astype(np.float32)
    if len(fv) == 0:
        return np.zeros((h, w), np.uint8), np.zeros((1, 4), np.uint8)
    cent = kmeans_fast(fv, k - 1, seed=seed)
    lab_idx = _assign(feat_d[vis].astype(np.float32), cent)
    kk = len(cent)
    cnt = np.bincount(lab_idx, minlength=kk).astype(np.float64)
    pal = np.zeros((kk + 1, 4), np.float64)
    src = rgba8[vis].astype(np.float64)
    for d in range(4):
        pal[1:, d] = np.bincount(lab_idx, weights=src[:, d], minlength=kk) / np.maximum(cnt, 1)
    idx = np.zeros((h, w), np.uint8)
    idx[vis] = (lab_idx + 1).astype(np.uint8)
    return idx, np.rint(pal).clip(0, 255).astype(np.uint8)


def save_indexed(path, idx, pal):
    im = Image.fromarray(idx, "P")
    flat = np.zeros((256, 3), np.uint8)
    flat[:len(pal)] = pal[:, :3]
    im.putpalette(flat.reshape(-1).tolist())
    alphas = np.zeros(256, np.uint8)
    alphas[:len(pal)] = pal[:, 3]
    im.save(path, optimize=True, transparency=bytes(alphas[:len(pal)].tolist()))


def save_layer(path, canvas_or_rgba8, colors=128, dither=0.55):
    """Uloží vrstvu jako paletové PNG s průhledností (colors=0 -> plné RGBA)."""
    rgba8 = canvas_or_rgba8.srgb8() if isinstance(canvas_or_rgba8, Canvas) else canvas_or_rgba8
    if not colors:
        Image.fromarray(rgba8, "RGBA").save(path, optimize=True)
        return
    idx, pal = quantize(rgba8, colors, dither)
    save_indexed(path, idx, pal)
