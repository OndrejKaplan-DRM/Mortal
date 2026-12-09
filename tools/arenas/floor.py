"""Perspektivní podlaha arény: textury položené na zem a promítnuté kamerou hry.

Kamera (viz docs/DESIGN.md): horizont HORIZON, rovina bojovníků GROUND_Y, PPM px/m v ní, ohnisko F_PX.
Řádek y podlahy se ve hře posouvá s faktorem f(y) = (y - HORIZON) / (GROUND_Y - HORIZON); stage.js lineárně
interpoluje far..near mezi horním a dolním řádkem, což je pro dírkovou kameru přesné.
"""
import numpy as np
from PIL import Image

from paint import fbm, to_lin

HORIZON = 180
GROUND_Y = 336
VIEW_H = 360
PPM = 88.2
F_PX = 554.0
Z0 = F_PX / PPM  # vzdálenost roviny bojovníků (m)


def factor(y):
    return (y - HORIZON) / (GROUND_Y - HORIZON)


def row_of(f):
    """Řádek obrazovky, kde stojí předmět s paralaxou f."""
    return HORIZON + f * (GROUND_Y - HORIZON)


class Tex:
    """Dlaždicová textura s mip úrovněmi (lineární RGB), velikost dlaždice v metrech."""

    def __init__(self, path, meters, tint=(1, 1, 1)):
        img = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
        t = to_lin(img) * np.asarray(tint, np.float32)
        self.meters = meters
        self.levels = [t]
        while min(self.levels[-1].shape[:2]) > 8:
            a = self.levels[-1]
            h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
            a = a[:h, :w]
            self.levels.append((a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4)

    def sample(self, X, Z, minif):
        """X, Z v metrech (pole stejného tvaru), minif = texely na pixel (skalár) -> rgb."""
        lev = int(np.clip(np.floor(np.log2(max(minif, 1.0))), 0, len(self.levels) - 1))
        t = self.levels[lev]
        th, tw = t.shape[:2]
        u = X / self.meters * tw
        v = Z / self.meters * th
        u0 = np.floor(u).astype(int)
        v0 = np.floor(v).astype(int)
        fu = (u - u0)[..., None]
        fv = (v - v0)[..., None]
        u0 %= tw
        v0 %= th
        u1 = (u0 + 1) % tw
        v1 = (v0 + 1) % th
        a = t[v0, u0] * (1 - fu) + t[v0, u1] * fu
        b = t[v1, u0] * (1 - fu) + t[v1, u1] * fu
        return a * (1 - fv) + b * fv


class WorldNoise:
    """Šum nad zemí (X, Z v metrech) pro míchání textur a skvrny."""

    def __init__(self, rng, cell_m=1.5, res=20, xr=(-26, 26), zr=(3, 16)):
        self.res, self.xr, self.zr = res, xr, zr
        w = int((xr[1] - xr[0]) * res)
        h = int((zr[1] - zr[0]) * res)
        self.g = fbm(h, w, cell_m * res, rng, 5)

    def __call__(self, X, Z):
        u = np.clip((X - self.xr[0]) * self.res, 0, self.g.shape[1] - 1.001)
        v = np.clip((Z - self.zr[0]) * self.res, 0, self.g.shape[0] - 1.001)
        u0, v0 = u.astype(int), v.astype(int)
        fu, fv = u - u0, v - v0
        g = self.g
        a = g[v0, u0] * (1 - fu) + g[v0, u0 + 1] * fu
        b = g[v0 + 1, u0] * (1 - fu) + g[v0 + 1, u0 + 1] * fu
        return a * (1 - fv) + b * fv


def render(width, top, shade, sub=8):
    """Vyrenderuje podlahu: shade(X, Z, minif_px_per_m) -> rgb pro řádek; vrací (rgb, f_far, f_near, X, Z)."""
    rows = VIEW_H - top
    out = np.zeros((rows, width, 3), np.float32)
    cols = np.arange(width, dtype=np.float32) + 0.5 - width / 2
    Xc = np.zeros((rows, width), np.float32)
    Zc = np.zeros((rows,), np.float32)
    for r in range(rows):
        acc = np.zeros((width, 3), np.float32)
        for s in range(sub):
            y = top + r + (s + 0.5) / sub
            f = factor(y)
            X = cols / (PPM * f)
            Z = np.full_like(X, Z0 / f)
            acc += shade(X, Z, PPM * f)
        out[r] = acc / sub
        f = factor(top + r + 0.5)
        Xc[r] = cols / (PPM * f)
        Zc[r] = Z0 / f
    return out, factor(top), factor(VIEW_H), Xc, Zc
