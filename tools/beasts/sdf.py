"""SDF těla šelem bez bpy: zaoblené kužely a elipsoidy, hladké sjednocení, síť přes marching cubes (scikit-image).

Každé primitivum nese i značky pro srst a materiál (délka, hustota, číslo materiálu); síť je dědí po nejbližším
primitivu (měkké vážení podle vzdálenosti). Osa x = dopředu, y = do strany, z = nahoru (m).
"""
import math

import numpy as np
from skimage import measure


def rot_y(v, deg):
    """Otočení vektoru kolem osy y; kladný úhel zvedá předek (+x) nahoru (+z)."""
    t = math.radians(deg)
    x, y, z = v
    return np.array([x * math.cos(t) - z * math.sin(t), y, x * math.sin(t) + z * math.cos(t)])


class Prim:
    """Primitivum: 'cone' (a, b, ra, rb) nebo 'ell' (střed a, poloosy r, náklon pitch). flat < 1 zplošťuje do strany."""

    def __init__(self, kind, a, b=None, ra=0.0, rb=0.0, r=None, pitch=0.0, flat=1.0, k=0.03, fur=1.0, den=1.0, mat=0):
        self.kind, self.a, self.b = kind, np.asarray(a, float), (None if b is None else np.asarray(b, float))
        self.ra, self.rb, self.r, self.pitch = ra, rb, (None if r is None else np.asarray(r, float)), pitch
        self.flat, self.k, self.fur, self.den, self.mat = flat, k, fur, den, mat

    def moved(self, f, dpitch=0.0):
        """Kopie s body převedenými funkcí f (otočení, posun) a náklonem elipsoidu zvětšeným o dpitch."""
        p = Prim(self.kind, f(self.a), None if self.b is None else f(self.b), self.ra, self.rb, self.r,
                 self.pitch + dpitch, self.flat, self.k, self.fur, self.den, self.mat)
        return p

    def scaled(self, s):
        """Kopie zvětšená s-krát kolem počátku (body, poloměry i šířka přechodu)."""
        return Prim(self.kind, self.a * s, None if self.b is None else self.b * s, self.ra * s, self.rb * s,
                    None if self.r is None else self.r * s, self.pitch, self.flat, self.k * s, self.fur, self.den, self.mat)

    def bbox(self):
        if self.kind == "cone":
            m = max(self.ra, self.rb)
            return np.minimum(self.a, self.b) - m, np.maximum(self.a, self.b) + m
        m = float(self.r.max())
        return self.a - m, self.a + m

    def low(self):
        """Nejnižší bod (pro posazení na zem)."""
        if self.kind == "cone":
            return min(self.a[2] - self.ra, self.b[2] - self.rb)
        t = math.radians(self.pitch)
        return self.a[2] - math.hypot(self.r[0] * math.sin(t), self.r[2] * math.cos(t))

    def sdf(self, X, Y, Z):
        cy = self.a[1] if self.kind == "ell" else (self.a[1] + self.b[1]) / 2
        if self.flat != 1.0:
            Y = cy + (Y - cy) / self.flat
        d = _round_cone(X, Y, Z, self.a, self.b, self.ra, self.rb) if self.kind == "cone" else _ellipsoid(X, Y, Z, self)
        return d * self.flat if self.flat != 1.0 else d


def _round_cone(X, Y, Z, a, b, r1, r2):
    """Přesná SDF zaobleného kužele (Inigo Quilez), vektorově přes numpy."""
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pax, pay, paz = X - a[0], Y - a[1], Z - a[2]
    y = pax * ba[0] + pay * ba[1] + paz * ba[2]
    z = y - l2
    qx, qy, qz = pax * l2 - ba[0] * y, pay * l2 - ba[1] * y, paz * l2 - ba[2] * y
    x2 = qx * qx + qy * qy + qz * qz
    y2, z2 = y * y * l2, z * z * l2
    k = math.copysign(1.0, rr) * rr * rr * x2
    cone = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
    cap2 = np.sqrt(x2 + z2) * il2 - r2
    cap1 = np.sqrt(x2 + y2) * il2 - r1
    m1 = np.sign(z) * a2 * z2 > k
    m2 = (np.sign(y) * a2 * y2 < k) & ~m1
    return np.where(m1, cap2, np.where(m2, cap1, cone))


def _ellipsoid(X, Y, Z, p):
    """Přibližná SDF elipsoidu (k0·(k0−1)/k1) v jeho vlastní soustavě (náklon kolem y)."""
    t = math.radians(-p.pitch)
    dx, dy, dz = X - p.a[0], Y - p.a[1], Z - p.a[2]
    lx = dx * math.cos(t) - dz * math.sin(t)
    lz = dx * math.sin(t) + dz * math.cos(t)
    rx, ry, rz = p.r
    k0 = np.sqrt((lx / rx) ** 2 + (dy / ry) ** 2 + (lz / rz) ** 2)
    k1 = np.sqrt((lx / rx ** 2) ** 2 + (dy / ry ** 2) ** 2 + (lz / rz ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def smin(a, b, k):
    """Hladké minimum (polynom): spoj dvou tvarů s přechodem šířky k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def field(prims, h):
    """Pole vzdáleností na mřížce s krokem h; každé primitivum se počítá jen ve svém okolí (rychlost)."""
    los, his = zip(*(p.bbox() for p in prims))
    pad = max(p.k for p in prims) + 3 * h
    lo, hi = np.min(los, axis=0) - pad, np.max(his, axis=0) + pad
    n = np.ceil((hi - lo) / h).astype(int) + 1
    axes = [(lo[i] + h * np.arange(n[i])).astype(np.float32) for i in range(3)]
    F = np.full(tuple(n), 9.0, np.float32)
    for p in prims:
        blo, bhi = p.bbox()
        i0 = np.clip(np.floor((blo - p.k - 2 * h - lo) / h).astype(int), 0, n)
        i1 = np.clip(np.ceil((bhi + p.k + 2 * h - lo) / h).astype(int) + 1, 0, n)
        X = axes[0][i0[0]:i1[0], None, None]
        Y = axes[1][None, i0[1]:i1[1], None]
        Z = axes[2][None, None, i0[2]:i1[2]]
        sl = (slice(i0[0], i1[0]), slice(i0[1], i1[1]), slice(i0[2], i1[2]))
        F[sl] = smin(F[sl], p.sdf(X, Y, Z).astype(np.float32), p.k)
    return F, lo


def mesh(prims, h):
    """Síť povrchu (vrcholy v m, trojúhelníky s normálou ven) + délka a hustota srsti po vrcholech + materiál stěn."""
    F, lo = field(prims, h)
    V, Fc, _, _ = measure.marching_cubes(F, level=0.0, spacing=(h, h, h), gradient_direction="ascent",
                                         allow_degenerate=False)
    V = taubin(V + lo, Fc)
    if _volume(V, Fc) < 0:  # pojistka orientace: normály ven
        Fc = Fc[:, ::-1]
    fur, den, _ = tags(prims, V)
    _, _, mat = tags(prims, V[Fc].mean(axis=1))
    return V, Fc, fur, den, mat


def taubin(V, Fc, it=2, lam=0.5, mu=-0.53):
    """Vyhlazení schodů marching cubes bez smrštění (Taubin: krok λ dovnitř, μ ven)."""
    i = np.concatenate([Fc[:, 0], Fc[:, 1], Fc[:, 2], Fc[:, 1], Fc[:, 2], Fc[:, 0]])
    j = np.concatenate([Fc[:, 1], Fc[:, 2], Fc[:, 0], Fc[:, 0], Fc[:, 1], Fc[:, 2]])
    cnt = np.bincount(i, minlength=len(V)).astype(float)[:, None]
    for _ in range(it):
        for f in (lam, mu):
            acc = np.zeros_like(V)
            np.add.at(acc, i, V[j])
            V = V + f * (acc / np.maximum(cnt, 1) - V)
    return V


def tags(prims, P, soft=0.012):
    """Značky bodů po nejbližších primitivech: měkce vážená délka a hustota srsti, materiál nejbližšího."""
    D = np.stack([p.sdf(P[:, 0], P[:, 1], P[:, 2]) for p in prims], axis=1)
    W = np.exp(-(D - D.min(axis=1, keepdims=True)) / soft)
    W /= W.sum(axis=1, keepdims=True)
    fur = W @ np.array([p.fur for p in prims])
    den = W @ np.array([p.den for p in prims])
    mat = np.array([p.mat for p in prims])[np.argmin(D, axis=1)]
    return fur, den, mat


def _volume(V, Fc):
    a, b, c = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
