"""Geometrie továrny arén: kvádry, válce, koule, mřížky a terén po pásech, skály, hranoly, hřebeny, trubky, řetězy,
smrky, krystaly. Mixin pro scene3d.Kit (self._link, self._name, self.rng, self.cur)."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from floor import Z0


def f_of_y(y):
    """Paralaxa předmětu v hloubce y (Blender Y; 0 = rovina bojovníků)."""
    return Z0 / (y + Z0)


def y_of_f(f):
    return Z0 / f - Z0


class GeoMixin:
    def _obj(self, bm, base, mat, smooth=False):
        me = bpy.data.meshes.new(base)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = smooth
        mats = mat if isinstance(mat, (list, tuple)) else [mat]
        for m in mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self._name(base), me)
        bpy.context.view_layer.active_layer_collection.collection.objects.link(ob)
        return self._link(ob)

    def box(self, center, size, mat, rot=0.0, bevel=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(center) @ Matrix.Rotation(math.radians(rot), 4, "Z")
                              @ Matrix.Diagonal((*size, 1)))
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
        return self._obj(bm, "box", mat)

    def cyl(self, base, h, r, mat, segs=24, r_top=None, smooth=True, caps=True):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=r if r_top is None else r_top,
                              depth=h, matrix=Matrix.Translation((base[0], base[1], base[2] + h / 2)))
        return self._obj(bm, "cyl", mat, smooth)

    def sphere(self, c, r, mat, scale=(1, 1, 1), segs=24):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
        return self._obj(bm, "sph", mat, True)

    def grid(self, x0, x1, y0, y1, mat, res=0.25, fn=None, smooth=True):
        """Rovina / terén: fn(X, Y) -> výška (numpy). res = krok mřížky v m."""
        nx, ny = max(2, int((x1 - x0) / res) + 1), max(2, int((y1 - y0) / res) + 1)
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        Z = fn(X, Y) if fn else np.zeros_like(X)
        bm = bmesh.new()
        vs = [[bm.verts.new((float(X[j, i]), float(Y[j, i]), float(Z[j, i]))) for i in range(nx)] for j in range(ny)]
        for j in range(ny - 1):
            for i in range(nx - 1):
                bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
        return self._obj(bm, "grid", mat, smooth)

    def ground(self, mat, y0=-1.6, y1=None, half=None, z=0.0, fn=None, res=0.3):
        """Zem pro podlahu: od kamery po vzdálený okraj; šířka pokryje celý posun kamery."""
        y1 = y_of_f(0.5) + 0.5 if y1 is None else y1
        half = half or 26.0
        return self.grid(-half, half, y0, y1, mat, res, (lambda X, Y: z + fn(X, Y)) if fn else (lambda X, Y: np.full_like(X, z)))

    def terrain(self, mat, fn=None, splits=(6.0, 14.0, 40.0, 220.0), res=(1.0, 2.5, 6.0), name="land", objs=None):
        """Zem za podlahou v pásech podle hloubky (každý pás má svou paralaxu, aby švy neklouzaly).
        fn(X, Y) -> výška; objs(pás, y0, y1) může do každého pásu přidat předměty (kameny, stromy)."""
        prev = self.cur
        for k, (y0, y1) in enumerate(zip(splits, splits[1:])):
            f = round(f_of_y((y0 + y1) / 2), 4)
            self.band(f"{name}{k}", f)
            half = self.span(f_of_y(y1)) * 1.05
            self.grid(-half, half, y0, y1, mat, res[min(k, len(res) - 1)], fn)
            if objs:
                objs(f"{name}{k}", y0, y1)
        if prev:
            self.band(prev, self.bands[prev]["f"])

    def rock(self, c, size, mat, seed=0, detail=3, rough=0.35, flat=0.75):
        """Kámen / balvan: ikosféra s posunem šumem, zploštělá, spodek v zemi."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
        rng = np.random.default_rng(seed)
        ph = rng.uniform(0, 100, 3)
        for v in bm.verts:
            p = np.array(v.co)
            n = (np.sin(p[0] * 2.1 + ph[0]) + np.sin(p[1] * 2.7 + ph[1]) + np.sin(p[2] * 3.3 + ph[2])) / 3
            n += 0.5 * np.sin(p[0] * 5.1 + p[1] * 4.3 + ph[2])
            k = 1 + rough * n
            v.co = Vector((p[0] * size[0] * k, p[1] * size[1] * k, p[2] * size[2] * k * flat))
        bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(c))
        return self._obj(bm, "rock", mat, True)

    def drop(self, x, y, top=120.0, default=0.0):
        """Výška povrchu scény pod bodem (x, y): paprsek shora najde hromadu, terén nebo už položený předmět.
        Pro pokládání předmětů na nerovný tvar (šrot na hromadě), aby nevisely ve vzduchu."""
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        hit, loc, *_ = self.sc.ray_cast(dg, Vector((x, y, top)), Vector((0, 0, -1)))
        return loc.z if hit else default

    def prism(self, pts, y, depth, mat, x=0.0, z=0.0, rot=0.0):
        """Vytažený 2D tvar ve svislé rovině (průčelí, oblouk, okno, hrot): pts = [(x, z)] proti směru hodin."""
        bm = bmesh.new()
        vs = [bm.verts.new((x + px, y, z + pz)) for px, pz in pts]
        f = bm.faces.new(vs)
        ret = bmesh.ops.extrude_face_region(bm, geom=[f])
        top = [e for e in ret["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=top, vec=Vector((0, depth, 0)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if rot:
            bmesh.ops.rotate(bm, verts=bm.verts, cent=Vector((x, y, z)), matrix=Matrix.Rotation(math.radians(rot), 3, "Z"))
        return self._obj(bm, "prism", mat)

    def ridge(self, x0, x1, y, depth, base, heights, mat, seed=0, step=None):
        """Hřeben hor / dun / střech jako vytažená silueta: heights = (min, max) výšky vrcholů nad base."""
        rng = np.random.default_rng(seed)
        n = max(6, int((x1 - x0) / (step or (x1 - x0) / 40)))
        xs = np.linspace(x0, x1, n)
        h = np.zeros(n)
        for k, amp in ((0.5, 1.0), (2.1, 0.45), (5.3, 0.2)):
            h += amp * np.sin(xs / (x1 - x0) * 6.283 * k * 3 + rng.uniform(0, 6.3))
        h = (h - h.min()) / (h.max() - h.min() + 1e-9)
        h = heights[0] + (heights[1] - heights[0]) * h + rng.normal(0, (heights[1] - heights[0]) * 0.04, n)
        pts = [(x0, base)] + [(float(x), float(base + hh)) for x, hh in zip(xs, h)] + [(x1, base)]
        return self.prism(pts[::-1] if False else pts, y, depth, mat)

    def tube(self, pts, r, mat, segs=8, smooth=True):
        """Trubka po bodech (řetěz, liána, potrubí, kost žebra)."""
        P = [np.asarray(p, float) for p in pts]
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            t = t / (np.linalg.norm(t) + 1e-9)
            a = np.cross(t, [0, 0, 1]) if abs(t[2]) < 0.9 else np.cross(t, [1, 0, 0])
            a /= np.linalg.norm(a)
            b2 = np.cross(t, a)
            rr = r[i] if hasattr(r, "__len__") else r
            rings.append([bm.verts.new(p + (a * math.cos(u) + b2 * math.sin(u)) * rr) for u in np.linspace(0, 2 * math.pi, segs, endpoint=False)])
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(segs):
                bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        return self._obj(bm, "tube", mat, smooth)

    def chain(self, top, length, mat, link=0.05, wire=0.009):
        """Řetěz visící dolů ze `top`: oválné články z trubek, střídavě otočené o 90°."""
        bm = bmesh.new()
        n = max(1, int(length / (link * 1.5)))
        segs, ring = 12, 6
        for i in range(n):
            cz = top[2] - i * link * 1.5
            rot = i % 2
            rings = []
            for k in range(segs):
                a = 2 * math.pi * k / segs
                px, pz = math.cos(a) * link * 0.45, math.sin(a) * link * 0.8
                c = np.array((top[0] + (0 if rot else px), top[1] + (px if rot else 0), cz + pz))
                t = np.array((0 if rot else -math.sin(a), -math.sin(a) if rot else 0, math.cos(a) * 1.7))
                t /= np.linalg.norm(t)
                u = np.cross(t, (0, 1, 0) if not rot else (1, 0, 0))
                u /= np.linalg.norm(u) + 1e-9
                w = np.cross(t, u)
                rings.append([bm.verts.new(c + (u * math.cos(b) + w * math.sin(b)) * wire) for b in np.linspace(0, 2 * math.pi, ring, endpoint=False)])
            for k in range(segs):
                r0, r1 = rings[k], rings[(k + 1) % segs]
                for q in range(ring):
                    bm.faces.new((r0[q], r0[(q + 1) % ring], r1[(q + 1) % ring], r1[q]))
        return self._obj(bm, "chain", mat, True)

    def fir(self, base, h, r, mat, tiers=10, snow=None, seed=0, trunk=None):
        """Jehličnan: patra zubatých kuželů (levný a lehký místo obřích modelů), volitelně se sněhem na patrech."""
        rng = np.random.default_rng(seed)
        x, y, z = base
        if trunk:
            self.cyl((x, y, z), h * 0.25, r * 0.08, trunk, segs=8)
        for t in range(tiers):
            u = t / tiers
            rr = r * (1 - u) ** 0.9 * rng.uniform(0.9, 1.1)
            zz = z + h * (0.15 + 0.8 * u)
            hh = h * 0.32 * (1 - 0.5 * u)
            bm = bmesh.new()
            n = 22
            ring = [bm.verts.new((x + math.cos(a) * rr * (0.7 + 0.3 * rng.random() if k % 2 else 1.0),
                                  y + math.sin(a) * rr * (0.7 + 0.3 * rng.random() if k % 2 else 1.0), zz - hh * 0.2 * (k % 2)))
                    for k, a in enumerate(np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(0, 1))]
            tip = bm.verts.new((x, y, zz + hh))
            for k in range(n):
                bm.faces.new((ring[k], ring[(k + 1) % n], tip))
            bm.faces.new(ring[::-1])
            self._obj(bm, "fir", mat, smooth=True)
            if snow is not None and t < tiers - 1:
                self.cyl((x, y, zz + hh * 0.2), hh * 0.18, rr * 0.55, snow, segs=10, r_top=rr * 0.3)

    def crystal(self, base, h, r, mat, tilt=(0, 0), sides=6):
        """Krystal: šestiboký hranol se špičkou, nakloněný."""
        bm = bmesh.new()
        ring0 = [bm.verts.new((r * math.cos(a), r * math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        ring1 = [bm.verts.new((r * 0.92 * math.cos(a), r * 0.92 * math.sin(a), h * 0.78)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        tip = bm.verts.new((0, 0, h))
        for k in range(sides):
            bm.faces.new((ring0[k], ring0[(k + 1) % sides], ring1[(k + 1) % sides], ring1[k]))
            bm.faces.new((ring1[k], ring1[(k + 1) % sides], tip))
        bm.faces.new(ring0[::-1])
        mtx = Matrix.Translation(base) @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y")
        bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
        return self._obj(bm, "crystal", mat)
