"""Kostým z dílů (hloubkový redesign postav 2026-12-11): skořepiny po oblastech těla, kožešina, pláty a čepice,
trny, prstence, kotouče, pásky přes tělo, třásně (pteruges, bederní roušky) a prameny vlasů.

Díly se staví v klidové póze sítě (armaturní prostor, z bez výšky země). Váhy kostí se přenesou z nejbližších
vrcholů těla (vážený průměr 4 sousedů), nebo pevně na jednu kost (`bone=`), takže se díly ohýbají s kostrou
jako tělo pod nimi. Pod skořepinou má tělo stejný materiál (oblast v SPEC), takže případné prosvitnutí v ohybu
není vidět. Volá se ze SPEC["extras"] přes `Kit(arm, info, mats)`.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _frame(axis):
    """Dva kolmé vektory k ose."""
    a = _unit(axis)
    t = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    b1 = _unit(np.cross(a, t))
    return b1, np.cross(a, b1)


def _hash_noise(p, scale, seed=0):
    """Hladký deterministický šum 3D (hodnotový, trilineární) v rozsahu −1..1."""
    p = np.asarray(p, float) * scale + seed * 17.13
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)

    def h(ix, iy, iz):
        n = ((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n = n ^ (n >> 16)
        return ((n & 0xFFFF) / 32767.5) - 1.0
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return out


def srgb_lin(c):
    """Barva zadaná v sRGB (jak ji vidí oko) → lineární hodnota pro shader."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def fbm(p, scale, octaves=3, seed=0):
    tot, amp, s = 0.0, 1.0, scale
    for o in range(octaves):
        tot = tot + amp * _hash_noise(p, s, seed + o)
        amp *= 0.5
        s *= 2.03
    return tot / 1.75


class Kit:
    """Stavebnice kostýmu nad jedním bojovníkem."""

    def __init__(self, arm, info, mats, body=None):
        self.arm, self.info, self.mats = arm, info, mats
        self.body = body or next(o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and "arm" in o.modifiers
                                 and len(o.data.vertices) > 5000)
        self.gz = arm.location.z
        me = self.body.data
        me.update()
        self.P = np.array([v.co[:] for v in me.vertices])
        self.N = np.array([v.normal[:] for v in me.vertices])
        self.gnames = [g.name for g in self.body.vertex_groups]
        W = np.zeros((len(self.P), len(self.gnames)))
        for v in me.vertices:
            for g in v.groups:
                W[v.index, g.group] = g.weight
        self.W = W
        self.tree = cKDTree(self.P)
        self.polys = [tuple(p.vertices) for p in me.polygons]
        self.J = {k: (np.array(h, float) - [0, 0, self.gz], np.array(t, float) - [0, 0, self.gz])
                  for k, (h, t) in info["joints"].items()}
        self.dom = np.array(self.gnames)[W.argmax(axis=1)]
        c = info.get("ctx")  # oblasti z build_fighter (svět): skupiny MakeHuman (oči, …)
        self.grp = c["grp"] if c is not None else np.array(["body"] * len(self.P))
        eyes = (self.grp == "helper-l-eye") | (self.grp == "helper-r-eye")
        self.eye = self.P[eyes].mean(axis=0) if eyes.any() else self.j("Head", 0.45) + [0, -0.09, 0]
        self.parts = []

    # ---------------------------------------------------------------- pomocné
    def j(self, bone, s=0.0):
        """Bod na kosti: s=0 hlava, 1 ocas (armaturní prostor)."""
        h, t = self.J[bone]
        return h + (t - h) * s

    def proj(self, bone):
        """Parametr podél kosti (0 hlava, 1 ocas) pro všechny vrcholy těla."""
        h, t = self.J[bone]
        d = t - h
        return ((self.P - h) @ d) / (d @ d)

    def band(self, bones, s0, s1, along=None):
        """Maska vrcholů s dominantní kostí z `bones` mezi s0..s1 podél kosti `along` (výchozí první z bones)."""
        bones = [bones] if isinstance(bones, str) else list(bones)
        s = self.proj(along or bones[0])
        return np.isin(self.dom, bones) & (s >= s0) & (s <= s1)

    def limb_ring(self, bone, s, pad=0.01):
        """Střed, osa a poloměr končetiny v místě s (náramek, okov, nákotník)."""
        h, t = self.J[bone]
        d = _unit(t - h)
        c = h + (t - h) * s
        sv = self.proj(bone)
        m = (self.dom == bone) & (np.abs(sv - s) < 0.06)
        if not m.any():
            m = np.abs(sv - s) < 0.06
        rel = self.P[m] - c
        r = np.linalg.norm(rel - np.outer(rel @ d, d), axis=1)
        return c, d, float(np.percentile(r, 80)) + pad

    def spiral(self, bone, s0, s1, turns, phase=0.0, n_per_turn=8, lift=0.004):
        """Body spirály po povrchu končetiny (křížové ovinutí onucí, řemínky krpců)."""
        h, t = self.J[bone]
        d = _unit(t - h)
        b1, b2 = _frame(d)
        pts = []
        n = max(2, int(turns * n_per_turn))
        for i in range(n + 1):
            u = i / n
            a = phase + 2 * math.pi * turns * u
            c = h + (t - h) * (s0 + (s1 - s0) * u)
            pts.append(self.surface(c + (b1 * math.cos(a) + b2 * math.sin(a)) * 0.2, lift)[0])
        return pts

    def surface(self, p, lift=0.0):
        """Nejbližší bod povrchu těla (vrchol) + posun po normále."""
        _, i = self.tree.query(np.asarray(p, float))
        return self.P[i] + self.N[i] * lift, self.N[i]

    def anchored(self, groups_pts):
        """Váhy pevných dílů: všechny vrcholy dílu dostanou váhy bodu, kde díl sedí (trn, přezka, cvoček)."""
        return np.concatenate([np.repeat(self._weights_nearest(np.asarray([a]))[:1], n, axis=0) for a, n in groups_pts])

    def _weights_nearest(self, pts, k=4):
        d, idx = self.tree.query(pts, k=k)
        w = 1.0 / np.maximum(d, 1e-4) ** 2
        w /= w.sum(axis=1, keepdims=True)
        return np.einsum("nk,nkg->ng", w, self.W[idx])

    def _object(self, name, bm, mat, bone=None, weights=None, sub=1, solid=0.0, smooth=True, solid_offset=1.0):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for poly in me.polygons:
            poly.use_smooth = smooth
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mats = mat if isinstance(mat, (list, tuple)) else [mat]
        for m in mats:
            me.materials.append(self.mats[m] if isinstance(m, str) else m)
        pts = np.array([v.co[:] for v in me.vertices])
        if bone:
            vg = ob.vertex_groups.new(name=bone)
            vg.add(list(range(len(pts))), 1.0, "REPLACE")
        else:
            Wn = weights if weights is not None else self._weights_nearest(pts)
            for gi, gname in enumerate(self.gnames):
                col = Wn[:, gi]
                nz = np.where(col > 0.02)[0]
                if len(nz):
                    vg = ob.vertex_groups.new(name=gname)
                    for i in nz:
                        vg.add([int(i)], float(col[i]), "REPLACE")
        if solid:
            so = ob.modifiers.new("solid", "SOLIDIFY")
            so.thickness, so.offset, so.use_even_offset = solid, solid_offset, False  # „even“ dělá jehly v ostrých koutech
            so.use_rim = True
        if sub:
            s = ob.modifiers.new("sub", "SUBSURF")
            s.levels = s.render_levels = sub
        mod = ob.modifiers.new("arm", "ARMATURE")
        mod.object = self.arm
        ob.parent = self.arm
        self.parts.append(ob)
        return ob

    # ---------------------------------------------------------------- díly
    def shell(self, name, mask, mat, offset=0.008, thick=0.006, sub=1, shag=None, rim_mat=None):
        """Skořepina z ploch těla v masce (vesta, korzet, boty, nátepníky): posun po normále + tloušťka.
        shag = (výška, měřítko šumu): chlupatá kožešina – vrcholy se vysunou podle šumu (chomáče)."""
        mask = np.asarray(mask, bool)
        faces = [f for f in self.polys if all(mask[i] for i in f)]
        used = sorted({i for f in faces for i in f})
        if not faces:
            raise ValueError(f"{name}: prázdná oblast")
        bm = bmesh.new()
        vmap = {}
        for i in used:
            p = self.P[i] + self.N[i] * offset
            if shag:
                hgt, sc = shag[:2]
                n = fbm(self.P[i], sc, 3, seed=len(name)) * 0.5 + 0.5
                p = p + self.N[i] * hgt * (0.25 + n ** 1.6)
            vmap[i] = bm.verts.new(p)
        for f in faces:
            try:
                bm.faces.new([vmap[i] for i in f])
            except ValueError:
                pass
        W = self.W[used]
        ob = self._object(name, bm, [mat] + ([rim_mat] if rim_mat else []), weights=W, sub=sub, solid=thick)
        if rim_mat:
            ob.modifiers["solid"].material_offset_rim = 1
        return ob

    def fur(self, ob, color, count=2500, length=0.06, children=12, clump=0.4, rough=0.15, root=0.0022, seed=1,
            density=None):
        """Srst (částicové vlasy) na skořepině: chlupy jedou s deformovanou sítí (modifikátor za kostrou)."""
        m = bpy.data.materials.new(ob.name + "_fur")
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        hair = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
        hair.parametrization = "COLOR"
        if self.info.get("srgb"):
            color = tuple(srgb_lin(c) for c in color)
        hair.inputs["Color"].default_value = (*color, 1)
        hair.inputs["Roughness"].default_value = 0.45
        nt.links.new(hair.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        base = ob.data.materials[0]
        m.diffuse_color = base.diffuse_color  # ID průchod: stejná skupina jako skořepina
        m["group"] = base.get("group", "hair")
        ob.data.materials.append(m)
        mod = ob.modifiers.new("fur", "PARTICLE_SYSTEM")
        ps = mod.particle_system
        ps.seed = seed
        st = ps.settings
        st.type = "HAIR"
        st.count = count
        st.hair_length = length
        st.emit_from = "FACE"
        st.use_emit_random = True
        st.material = len(ob.data.materials)
        st.child_type = "INTERPOLATED"
        st.child_percent = st.rendered_child_count = children
        st.clump_factor = clump
        st.roughness_1 = rough * length
        st.roughness_1_size = 0.05
        st.roughness_endpoint = 0.08 * length
        st.factor_random = 0.3 * st.normal_factor
        st.root_radius, st.tip_radius, st.radius_scale = root, 0.0, 1.0
        return ps

    def cap(self, name, center, axis, radius, angle, mat, squash=1.0, thick=0.006, bone=None, segs=20, rings=8,
            ribs=0, up=None):
        """Kulová čepice (náramenní plát, přilba, puklice): střed, osa ven, poloměr, úhel rozevření (°).
        ribs > 0: přidá souběžné lamely (vrstvené pláty jako u gotické zbroje)."""
        c, a = np.asarray(center, float), _unit(axis)
        b1, b2 = _frame(a) if up is None else (_unit(np.cross(a, up)), _unit(np.cross(a, np.cross(a, up))))
        bm = bmesh.new()
        layers = [(radius, angle, 0.0)] + [(radius * (1 - 0.05 * k), angle * (1 - 0.16 * k), -0.012 * k) for k in range(1, ribs + 1)]
        for li, (rad, ang, dz) in enumerate(layers):
            grid = []
            for r in range(rings + 1):
                th = math.radians(ang) * r / rings
                row = []
                for s in range(segs):
                    ph = 2 * math.pi * s / segs
                    d = a * math.cos(th) + (b1 * math.cos(ph) + b2 * math.sin(ph)) * math.sin(th)
                    p = c + d * rad * np.array([1, 1, 1]) + a * (dz - (rad * math.cos(th)) * (1 - squash))
                    row.append(bm.verts.new(p))
                grid.append(row)
            top = bm.verts.new(c + a * (rad * squash + dz))
            for s in range(segs):
                bm.faces.new((top, grid[1][s], grid[1][(s + 1) % segs]) if rings > 0 else ())
            for r in range(1, rings):
                for s in range(segs):
                    bm.faces.new((grid[r][s], grid[r + 1][s], grid[r + 1][(s + 1) % segs], grid[r][(s + 1) % segs]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:  # normály ven od středu
            if (np.array(f.calc_center_median()) - c) @ np.array(f.normal) < 0:
                f.normal_flip()
        return self._object(name, bm, mat, bone=bone, sub=1, solid=thick, solid_offset=-1.0)

    def spikes(self, name, bases, dirs, length, radius, mat, bone=None, segs=8):
        """Kuželové trny (hroty na náramenících, chrániče, zuby náhrdelníku): každý trn jede pevně s místem,
        kde sedí (váhy bodu základny), takže se neohýbá."""
        bm = bmesh.new()
        anchors = []
        for p, d in zip(bases, dirs):
            anchors.append((np.asarray(p, float), segs + 1))
            p, d = np.asarray(p, float), _unit(d)
            b1, b2 = _frame(d)
            ring = [bm.verts.new(p + (b1 * math.cos(t) + b2 * math.sin(t)) * radius)
                    for t in (2 * math.pi * k / segs for k in range(segs))]
            tip = bm.verts.new(p + d * length)
            for k in range(segs):
                bm.faces.new((ring[k], ring[(k + 1) % segs], tip))
            bm.faces.new(list(reversed(ring)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._object(name, bm, mat, bone=bone, sub=0, smooth=False, weights=None if bone else self.anchored(anchors))

    def ring(self, name, center, axis, R, r, mat, bone=None, segs=24, tube_segs=8, squash=1.0):
        """Prstenec (náramek, kruh na opasku, okov)."""
        c, a = np.asarray(center, float), _unit(axis)
        b1, b2 = _frame(a)
        bm = bmesh.new()
        rings = []
        for s in range(segs):
            ph = 2 * math.pi * s / segs
            rd = b1 * math.cos(ph) + b2 * math.sin(ph)
            cc = c + rd * R
            rings.append([bm.verts.new(cc + (rd * math.cos(t) * squash + a * math.sin(t)) * r)
                          for t in (2 * math.pi * k / tube_segs for k in range(tube_segs))])
        for s in range(segs):
            r0, r1 = rings[s], rings[(s + 1) % segs]
            for k in range(tube_segs):
                bm.faces.new((r0[k], r1[k], r1[(k + 1) % tube_segs], r0[(k + 1) % tube_segs]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._object(name, bm, mat, bone=bone, sub=1)

    def disc(self, name, center, normal, r, thick, mat, bone=None, segs=24, bevel=0.3, boss=0.0):
        """Kotouč (přezka, mince, puklice štítu); boss > 0 vyklene líc do kopule."""
        c, n = np.asarray(center, float), _unit(normal)
        b1, b2 = _frame(n)
        bm = bmesh.new()
        front, back = [], []
        for s in range(segs):
            t = 2 * math.pi * s / segs
            d = b1 * math.cos(t) + b2 * math.sin(t)
            front.append(bm.verts.new(c + d * r * (1 - bevel * 0.3) + n * thick * 0.5))
            back.append(bm.verts.new(c + d * r - n * thick * 0.5))
        mid = bm.verts.new(c + n * (thick * 0.5 + boss))
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((front[s], front[s2], mid))
            bm.faces.new((back[s], back[s2], front[s2], front[s]))
        bm.faces.new(list(reversed(back)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._object(name, bm, mat, bone=bone, sub=0, smooth=boss > 0,
                            weights=None if bone else self.anchored([(c, 2 * segs + 1)]))

    def strap(self, name, pts, width, thick, mat, lift=0.006, studs=None, n=None):
        """Pásek přes tělo (popruhy, řemení, šerpa): body se přichytí k povrchu, pás leží v tečné rovině.
        studs = (rozestup m, poloměr, materiál): kovové cvočky po délce."""
        P = [np.asarray(p, float) for p in pts]
        if n:  # zjemnit lineárně
            Q = []
            for a, b in zip(P, P[1:]):
                for k in range(n):
                    Q.append(a + (b - a) * k / n)
            Q.append(P[-1])
            P = Q
        S, Nn = [], []
        for p in P:
            s, nn = self.surface(p, lift)
            S.append(s)
            Nn.append(nn)
        # vyhladit dráhu (povrch po vrcholech je zubatý)
        S = np.array(S)
        for _ in range(3):
            S[1:-1] = S[1:-1] * 0.5 + (S[:-2] + S[2:]) * 0.25
        bm = bmesh.new()
        left, right = [], []
        for i, p in enumerate(S):
            t = _unit(S[min(i + 1, len(S) - 1)] - S[max(i - 1, 0)])
            side = _unit(np.cross(Nn[i], t)) * width * 0.5
            left.append(bm.verts.new(p + side))
            right.append(bm.verts.new(p - side))
        for i in range(len(S) - 1):
            f = bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
            f.normal_update()
            if np.array(f.normal) @ Nn[i] < 0:  # líc ven od těla (tloušťka jde ven)
                f.normal_flip()
        ob = self._object(name, bm, mat, sub=1, solid=thick)
        if studs:
            gap, rad, smat = studs
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))])
            pos, nrm = [], []
            for d in np.arange(gap * 0.5, L[-1], gap):
                k = min(np.searchsorted(L, d), len(S) - 1)
                pos.append(S[k] + Nn[k] * thick)
                nrm.append(Nn[k])
            self.studs(name + "_studs", pos, nrm, rad, smat)
        return ob

    def studs(self, name, pos, nrm, rad, mat):
        bm = bmesh.new()
        anchors = []
        for p, nn in zip(pos, nrm):
            ret = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=rad)
            for v in ret["verts"]:
                q = np.array(v.co)
                q = q - _unit(nn) * (q @ _unit(nn)) * 0.45  # zploštělé
                v.co = Vector(q + p)
            anchors.append((np.asarray(p, float), len(ret["verts"])))
        return self._object(name, bm, mat, sub=0, weights=self.anchored(anchors))

    def strips(self, name, ring_pts, length, width, mat, flare=0.25, thick=0.005, gap=0.004, sag=0.0, rows=6, center=None,
               jag=0.0, taper=0.0, bone_top=None):
        """Visící pásy (pteruges, bederní rouška, třásně kožešiny): ring_pts = body na horní hraně (svět),
        každý pás visí dolů a rozevírá se ven (flare = sklon ven na 1 m délky)."""
        P = [np.asarray(p, float) for p in ring_pts]
        c = np.mean(P, axis=0) if center is None else np.asarray(center, float)
        bm = bmesh.new()
        for i, p in enumerate(P):
            out = p - c
            out[2] = 0
            out = _unit(out)
            tang = _unit(np.cross([0, 0, 1], out))
            ln = length[i] if hasattr(length, "__len__") else length
            if jag:
                ln *= 1 + jag * fbm(p, 9.0, 1, seed=i)
            grid = []
            for r in range(rows + 1):
                s = r / rows
                w = (width * 0.5 - gap) * (1 - taper * s)
                q = p + np.array([0, 0, -ln * s]) + out * (flare * ln * s + sag * math.sin(math.pi * s) * ln)
                grid.append((bm.verts.new(q - tang * w), bm.verts.new(q + tang * w)))
            for r in range(rows):
                a, b = grid[r], grid[r + 1]
                f = bm.faces.new((a[0], b[0], b[1], a[1]))
                f.normal_update()
                if np.array(f.normal) @ out < 0:  # otevřený pás: orientace podle směru ven, ne recalc
                    f.normal_flip()
        pts = np.array([v.co[:] for v in bm.verts])
        W = self._weights_nearest(pts)
        if bone_top:  # horní řady pevně na pánvi (pás neodstává při kopu), dolní podle stehen
            gi = self.gnames.index(bone_top)
            top = np.max(pts[:, 2])
            k = np.clip((top - pts[:, 2]) / max(1e-3, np.max(length) * 0.6), 0, 1)[:, None]
            Wt = np.zeros_like(W)
            Wt[:, gi] = 1.0
            W = Wt * (1 - k) + W * k
        return self._object(name, bm, mat, weights=W, sub=1, solid=thick)

    def hair(self, name, roots, dirs, lengths, radius, mat, flat=0.5, curl=0.0, gravity=0.6, segs=6, out=None, seed=0):
        """Prameny vlasů (trubky zužující se ke konci, splihlé dolů): roots/dirs na hlavě, gravitace ohýbá dolů."""
        bm = bmesh.new()
        rng = np.random.default_rng(seed)
        for k, (r0, d0) in enumerate(zip(roots, dirs)):
            r0, d = np.asarray(r0, float), _unit(d0)
            L = lengths[k] if hasattr(lengths, "__len__") else lengths
            pts, p = [r0], r0.copy()
            n = 7
            for s in range(n):
                d = _unit(d + np.array([0, 0, -gravity]) * (1.0 / n) * 2.2 + rng.normal(0, curl, 3))
                p = p + d * (L / n)
                pts.append(p.copy())
            rad = [radius * (1 - 0.8 * (s / n) ** 1.3) for s in range(n + 1)]
            o = np.asarray(out if out is not None else (r0 - self.j("Head", 0.5)), float)
            rings = []
            for i, (p, r) in enumerate(zip(pts, rad)):
                t = _unit(pts[min(i + 1, n)] - pts[max(i - 1, 0)])
                a = _unit(np.cross(t, o))
                b = _unit(np.cross(a, t))
                rings.append([bm.verts.new(p + a * math.cos(u) * r + b * math.sin(u) * r * flat)
                              for u in (2 * math.pi * q / segs for q in range(segs))])
            for r0_, r1_ in zip(rings, rings[1:]):
                for q in range(segs):
                    bm.faces.new((r0_[q], r0_[(q + 1) % segs], r1_[(q + 1) % segs], r1_[q]))
            tip = bm.verts.new(pts[-1] + _unit(pts[-1] - pts[-2]) * 0.01)
            base = bm.verts.new(pts[0] - _unit(pts[1] - pts[0]) * radius * 0.5)
            for q in range(segs):
                bm.faces.new((rings[-1][q], rings[-1][(q + 1) % segs], tip))
                bm.faces.new((rings[0][(q + 1) % segs], rings[0][q], base))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # uzavřené trubky: orientace jednoznačná
        return self._object(name, bm, mat, sub=1)

    def blob(self, name, center, radii, mat, bone=None, noise=0.0, seed=0, segs=16):
        """Elipsoid (lebka na přezce, váček, uzel šerpy, svalnatý hrbol), volitelně hrbolatý."""
        c = np.asarray(center, float)
        bm = bmesh.new()
        ret = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2 + 2, radius=1.0)
        for v in ret["verts"]:
            q = np.array(v.co) * radii
            if noise:
                q = q * (1 + noise * fbm(q * 10, 1.0, 2, seed))
            v.co = Vector(q + c)
        return self._object(name, bm, mat, bone=bone, sub=1, weights=None if bone else self.anchored([(c, len(bm.verts))]))
