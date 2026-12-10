"""Druhy šelem a pózy pro tools/beasts/build.py. Bez bpy: tělo jako SDF primitiva (sdf.py) s anatomickými
orientačními body (kyčel, plec, krk, lebka, čenich, čelist, uši, ocas, nohy po článcích), doplňky (kly, zuby, oči,
drápy, tlama) jako trubky. Osa x = dopředu (zvíře hledí doprava), y = do strany, z = nahoru (m).
Póza: nohy jako (švih, ohyb) pro přední bližší, přední vzdálenější, zadní bližší, zadní vzdálenější; hlava a náklon
těla ve stupních (+ = nahoru), čelist 0..1 (otevření).
"""
import math

import numpy as np

from sdf import Prim, rot_y

POSES = {
    "stand": dict(legs=[(3, 0.0), (-3, 0.0), (-3, 0.0), (4, 0.0)], head=0, jaw=0.1, pitch=0),
    "roar0": dict(legs=[(12, 0.0), (6, 0.0), (-10, 0.05), (-4, 0.05)], head=16, jaw=0.6, pitch=3),
    "roar1": dict(legs=[(16, 0.0), (9, 0.0), (-13, 0.08), (-6, 0.08)], head=30, jaw=1.0, pitch=6),
    "run0": dict(legs=[(48, 0.1), (38, 0.15), (-44, 0.05), (-34, 0.1)], head=4, jaw=0.35, pitch=3),
    "run1": dict(legs=[(8, 0.25), (20, 0.05), (-2, 0.6), (10, 0.5)], head=-4, jaw=0.3, pitch=-4),
    "run2": dict(legs=[(-32, 0.9), (-22, 0.8), (36, 0.55), (46, 0.45)], head=-6, jaw=0.4, pitch=-6),
    "run3": dict(legs=[(-8, 0.7), (12, 0.95), (-18, 0.1), (-6, 0.2)], head=2, jaw=0.35, pitch=4),
    "bite0": dict(legs=[(28, 0.3), (20, 0.3), (-22, 0.2), (-15, 0.2)], head=-28, jaw=0.9, pitch=-12),
    "bite1": dict(legs=[(32, 0.4), (24, 0.35), (-26, 0.25), (-18, 0.25)], head=-40, jaw=0.05, pitch=-16),
}

IVORY, BONE, BLOODRED = (0.9, 0.85, 0.72), (0.93, 0.9, 0.82), (0.32, 0.03, 0.03)


class Body:
    """Sběrač primitiv a doplňků v soustavě těla; hlava má vlastní soustavu (otočení kolem kořene krku N)."""

    def __init__(self, neck_base, head_deg, jaw):
        self.prims, self.extras = [], []
        self.N, self.hd, self.jaw = np.asarray(neck_base, float), head_deg, jaw

    def p(self, kind, *a, **kw):
        self.prims.append(Prim(kind, *a, **kw))

    def R(self, v):
        """Vektor v soustavě hlavy → směr v těle."""
        return rot_y(np.asarray(v, float), self.hd)

    def H(self, v):
        """Bod v soustavě hlavy → tělo."""
        return self.N + self.R(v)

    def hp(self, kind, a, b=None, **kw):
        """Primitivum hlavy (body v soustavě hlavy, náklon elipsoidu + úhel hlavy)."""
        if kind == "ell":
            kw["pitch"] = kw.get("pitch", 0.0) + self.hd
            self.prims.append(Prim("ell", self.H(a), **kw))
        else:
            self.prims.append(Prim("cone", self.H(a), self.H(b), **kw))

    def jaw_pt(self, hinge, v, open_deg=50):
        """Bod dolní čelisti: vektor v od kloubu otočený dolů podle otevření."""
        return self.H(np.asarray(hinge, float) + rot_y(np.asarray(v, float), -open_deg * self.jaw))

    def extra(self, pts, radii, col, rough=0.4, emit=0.0):
        self.extras.append(([np.asarray(q, float) for q in pts], list(radii), col, rough, emit))

    def leg(self, root, segs, toe, swing, flex, base, fk, toe_rel=78, fur=0.6, toe_mat=0, toe_den=0.5):
        """Noha po článcích: segs = [(délka, poloměr na začátku), ...], toe = (délka, poloměr); úhly článků od svislice
        (+ = dopředu) = švih + base + fk·ohyb; prst pod úhlem toe_rel k poslednímu článku. Vrací konec a úhel tlapy."""
        ang = [swing + b0 + k0 * flex for b0, k0 in zip(base, fk)]
        q = np.asarray(root, float)
        for i, (L, r0) in enumerate(segs):
            r1 = segs[i + 1][1] if i + 1 < len(segs) else toe[1]
            a = math.radians(ang[i])
            q1 = q + L * np.array([math.sin(a), 0.0, -math.cos(a)])
            self.p("cone", q, q1, ra=r0, rb=r1, k=0.02, fur=fur)
            q = q1
        a = math.radians(ang[len(segs) - 1] + toe_rel)
        tip = q + toe[0] * np.array([math.sin(a), 0.0, -math.cos(a)])
        self.p("cone", q, tip, ra=toe[1], rb=toe[1] * 0.8, k=0.015, fur=fur * 0.6, den=toe_den, mat=toe_mat)
        return tip, a

    def head_features(self, eye, eye_col, eye_emit, eye_r, hinge, jaw_v, gums):
        """Oči (žhnoucí) a nitro tlamy mezi čelistmi (vidět při otevřené tlamě)."""
        for s in (-1, 1):
            e = np.array([eye[0], s * eye[1], eye[2]])
            self.extra([self.H(e), self.H(e + [0.012, s * 0.004, 0])], [eye_r, eye_r * 0.8], eye_col, 0.2, eye_emit)
        hinge, jaw_v = np.asarray(hinge, float), np.asarray(jaw_v, float)
        mid = (self.H(hinge + jaw_v * 0.55) + self.jaw_pt(hinge, jaw_v * 0.6)) / 2
        self.extra([self.H(hinge + [0.02, 0, 0.02]), mid], [gums, gums * 0.6], BLOODRED, 0.35)


DIGI_F = dict(base=(-30, 4, 14), fk=(10, -70, -120))   # přední noha prstochodce (vlk, kanec)
DIGI_H = dict(base=(30, -42, 8), fk=(25, -35, 45))      # zadní noha s hlezennem nahoře
PLANT_F = dict(base=(-25, 0, 50), fk=(10, -70, -110))   # medvěd: zápěstí ohnuté, tlapa dopředu
PLANT_H = dict(base=(15, -20, 84), fk=(25, -45, -70), toe_rel=6)  # medvěd: chodidlo celé na zemi


def legs4(b, pose, S, Hj, w_front, w_hind, front, hind, **kw):
    """Čtyři nohy: bližší strana je −y (kamera), vzdálenější +y. front/hind = (články, prst, úhly); vrací (konec, úhel)."""
    tips = []
    for k, (sw, fl) in enumerate(pose["legs"]):
        segs, toe, angles = front if k < 2 else hind
        side = -1 if k % 2 == 0 else 1
        root = np.asarray(S if k < 2 else Hj, float) + np.array([0, side * (w_front if k < 2 else w_hind), 0])
        tips.append(b.leg(root, segs, toe, sw, fl, **angles, **kw))
    return tips


def finish(b, pose, pivot, anchor_x):
    """Náklon těla kolem pivotu a posun kotvy (x = 0 pod plecí); výška se dorovná v posed() podle stoje."""
    pivot = np.asarray(pivot, float)

    def rot(v):
        return pivot + rot_y(np.asarray(v, float) - pivot, pose["pitch"])
    prims = [p.moved(rot, pose["pitch"]) for p in b.prims]
    extras = [([rot(q) for q in pts], r, c, ro, e) for pts, r, c, ro, e in b.extras]
    shift = np.array([-rot([anchor_x, 0, pivot[2]])[0], 0, 0])
    prims = [p.moved(lambda v: v + shift) for p in prims]
    extras = [([q + shift for q in pts], r, c, ro, e) for pts, r, c, ro, e in extras]
    return prims, extras


def posed(kind, pose_name):
    """Primitiva a doplňky v póze; výška těla je ve všech snímcích stejná jako ve stoji (ve skoku se vznáší),
    jen nic nesmí pod zem."""
    fn, s = SPECIES[kind]["body"], SPECIES[kind].get("scale", 1.0)
    prims, extras = fn(POSES[pose_name])
    stand_low = min(p.low() for p in fn(POSES["stand"])[0])
    dz = np.array([0, 0, max(-stand_low, -min(p.low() for p in prims))])
    prims = [p.moved(lambda v: v + dz).scaled(s) for p in prims]
    extras = [([(q + dz) * s for q in pts], [x * s for x in r], c, ro, e) for pts, r, c, ro, e in extras]
    return prims, extras


def _teeth(b, hinge, jv, open_deg, upper, lower, r):
    """Špičáky: horní od čenichu dolů, dolní od špičky čelisti nahoru."""
    for s in (-1, 1):
        u = b.H([upper[0], s * upper[1], upper[2]])
        b.extra([u, u + b.R([0.003, 0, -upper[3]])], [r, r * 0.22], BONE, 0.3)
        t = b.jaw_pt(hinge, jv, open_deg) + b.R(rot_y([lower[0], s * lower[1], lower[2]], -open_deg * b.jaw))
        b.extra([t, t + b.R(rot_y([0.003, 0, lower[3]], -open_deg * b.jaw))], [r * 0.9, r * 0.2], BONE, 0.3)


def wolf(pose):
    """Vlk (obří, kohoutek ~0,82 m): hluboký hrudník, štíhlý bok, dlouhý čenich, vztyčené uši, huňatý ocas, límec."""
    b = Body([0.68, 0, 0.7], pose["head"], pose["jaw"])
    b.p("ell", [-0.02, 0, 0.62], r=[0.16, 0.12, 0.13], k=0.05, fur=1.1)
    b.p("cone", [0.02, 0, 0.64], [0.42, 0, 0.64], ra=0.11, rb=0.13, k=0.06)
    b.p("ell", [0.5, 0, 0.6], r=[0.25, 0.145, 0.2], pitch=-6, k=0.07, fur=1.1)
    b.p("ell", [0.57, 0, 0.47], r=[0.14, 0.1, 0.08], k=0.06, fur=1.2)
    b.p("ell", [0.58, 0, 0.74], r=[0.13, 0.085, 0.06], k=0.05, fur=1.4)
    b.hp("cone", [0.0, 0, 0.0], [0.1, 0, 0.07], ra=0.12, rb=0.095, k=0.06, fur=2.0)
    b.hp("ell", [0.17, 0, 0.09], r=[0.1, 0.08, 0.08], k=0.04, fur=0.8)
    b.hp("cone", [0.24, 0, 0.07], [0.4, 0, 0.035], ra=0.052, rb=0.032, k=0.03, fur=0.3)
    b.hp("ell", [0.415, 0, 0.04], r=[0.018, 0.022, 0.018], k=0.008, den=0.0, mat=1)
    hinge, jv = [0.19, 0, 0.025], [0.19, 0, -0.02]
    b.p("cone", b.H(hinge), b.jaw_pt(hinge, jv), ra=0.042, rb=0.022, k=0.02, fur=0.3)
    for s in (-1, 1):
        b.hp("cone", [0.14, s * 0.05, 0.15], [0.12, s * 0.065, 0.23], ra=0.04, rb=0.008, flat=0.45, k=0.02, fur=0.5)
    _teeth(b, hinge, jv, 50, (0.38, 0.017, 0.02, 0.035), (-0.01, 0.012, 0.012, 0.03), 0.007)
    b.head_features([0.26, 0.048, 0.1], (1.0, 0.6, 0.12), 4.0, 0.011, hinge, jv, 0.035)
    T = np.array([-0.12, 0, 0.64])
    pts = [T, T + [-0.13, 0, -0.08], T + [-0.24, 0, -0.22], T + [-0.3, 0, -0.36]]
    for (q0, q1), (r0, r1) in zip(zip(pts, pts[1:]), [(0.035, 0.05), (0.05, 0.052), (0.052, 0.03)]):
        b.p("cone", q0, q1, ra=r0, rb=r1, k=0.03, fur=2.0)
    legs4(b, pose, [0.6, 0, 0.56], [0.0, 0, 0.58], 0.075, 0.08,
          ([(0.19, 0.065), (0.25, 0.044), (0.09, 0.032)], (0.05, 0.03), DIGI_F),
          ([(0.24, 0.085), (0.25, 0.05), (0.16, 0.034)], (0.05, 0.03), DIGI_H), fur=0.55)
    return finish(b, pose, [0.35, 0, 0.6], 0.6)


def boar(pose):
    """Kanec (obří, kohoutek ~0,9 m): mohutný předek, štětinatý hřeben, klínová hlava, dlouhý rypák, velké kly."""
    b = Body([0.78, 0, 0.66], pose["head"], pose["jaw"])
    b.p("ell", [-0.02, 0, 0.6], r=[0.16, 0.13, 0.15], k=0.05)
    b.p("cone", [0.05, 0, 0.6], [0.4, 0, 0.64], ra=0.15, rb=0.22, k=0.06)
    b.p("ell", [0.6, 0, 0.66], r=[0.26, 0.18, 0.25], k=0.06, fur=1.2)
    b.p("cone", [0.1, 0, 0.74], [0.72, 0, 0.9], ra=0.025, rb=0.035, k=0.05, fur=3.2)
    b.hp("cone", [0.0, 0, 0.0], [0.14, 0, -0.04], ra=0.2, rb=0.16, k=0.06, fur=1.4)
    b.hp("ell", [0.22, 0, -0.02], r=[0.17, 0.12, 0.15], pitch=-28, k=0.05, fur=0.9)
    b.hp("cone", [0.32, 0, -0.08], [0.56, 0, -0.2], ra=0.085, rb=0.055, k=0.04, fur=0.35)
    b.hp("ell", [0.58, 0, -0.21], r=[0.022, 0.06, 0.05], pitch=-28, k=0.012, den=0.0, mat=2)
    hinge, jv = [0.3, 0, -0.16], [0.22, 0, -0.06]
    b.p("cone", b.H(hinge), b.jaw_pt(hinge, jv, 40), ra=0.06, rb=0.035, k=0.03, fur=0.4)
    for s in (-1, 1):
        b.hp("cone", [0.14, s * 0.09, 0.1], [0.06, s * 0.17, 0.23], ra=0.058, rb=0.009, flat=0.4, k=0.02, fur=0.7)
        root = b.H([0.46, s * 0.07, -0.18])
        b.extra([root, root + b.R([0.045, s * 0.03, 0.06]), root + b.R([0.02, s * 0.05, 0.13]), root + b.R([-0.03, s * 0.055, 0.17])],
                [0.024, 0.018, 0.01, 0.003], IVORY, 0.3)
    b.head_features([0.25, 0.095, 0.05], (1.0, 0.22, 0.05), 3.5, 0.012, hinge, jv, 0.045)
    b.p("cone", [-0.14, 0, 0.66], [-0.22, 0, 0.5], ra=0.015, rb=0.012, k=0.02, fur=0.5)
    b.p("ell", [-0.23, 0, 0.47], r=[0.02, 0.02, 0.035], k=0.015, fur=2.5)
    legs4(b, pose, [0.62, 0, 0.52], [0.0, 0, 0.55], 0.1, 0.085,
          ([(0.16, 0.075), (0.2, 0.048), (0.08, 0.032)], (0.04, 0.03), DIGI_F),
          ([(0.2, 0.095), (0.18, 0.052), (0.12, 0.034)], (0.04, 0.03), DIGI_H), fur=0.6, toe_mat=1, toe_den=0.0)
    return finish(b, pose, [0.35, 0, 0.62], 0.62)


def bear(pose):
    """Medvěd hnědý (kohoutek ~1,1 m): hrb nad plecemi, kulatá hlava, krátký čenich, kulaté uši, silné tlapy s drápy."""
    b = Body([1.0, 0, 0.92], pose["head"], pose["jaw"])
    b.p("ell", [0.0, 0, 0.82], r=[0.26, 0.24, 0.26], k=0.06)
    b.p("cone", [0.05, 0, 0.82], [0.55, 0, 0.8], ra=0.26, rb=0.32, k=0.08)
    b.p("ell", [0.82, 0, 0.8], r=[0.3, 0.26, 0.3], k=0.08)
    b.p("ell", [0.76, 0, 1.08], r=[0.3, 0.2, 0.17], pitch=-5, k=0.09, fur=1.35)
    b.hp("cone", [0.0, 0, 0.0], [0.16, 0, -0.02], ra=0.21, rb=0.18, k=0.07, fur=1.3)
    b.hp("ell", [0.25, 0, 0.02], r=[0.16, 0.15, 0.15], k=0.05, fur=0.9)
    b.hp("cone", [0.34, 0, -0.02], [0.5, 0, -0.06], ra=0.085, rb=0.062, k=0.04, fur=0.4)
    b.hp("ell", [0.52, 0, -0.055], r=[0.03, 0.048, 0.037], k=0.012, den=0.0, mat=1)
    hinge, jv = [0.29, 0, -0.085], [0.19, 0, -0.03]
    b.p("cone", b.H(hinge), b.jaw_pt(hinge, jv, 45), ra=0.068, rb=0.046, k=0.03, fur=0.45)
    for s in (-1, 1):
        b.hp("ell", [0.19, s * 0.125, 0.16], r=[0.04, 0.022, 0.05], k=0.025, fur=0.6)
    _teeth(b, hinge, jv, 45, (0.48, 0.03, -0.09, 0.045), (-0.01, 0.025, 0.02, 0.04), 0.01)
    b.head_features([0.36, 0.08, 0.06], (0.95, 0.5, 0.1), 3.0, 0.012, hinge, jv, 0.06)
    b.p("ell", [-0.25, 0, 0.9], r=[0.05, 0.05, 0.05], k=0.04)
    tips = legs4(b, pose, [0.85, 0, 0.72], [0.0, 0, 0.74], 0.15, 0.14,
                 ([(0.28, 0.14), (0.3, 0.11), (0.09, 0.09)], (0.1, 0.085), PLANT_F),
                 ([(0.3, 0.16), (0.26, 0.11), (0.2, 0.09)], (0.06, 0.08), PLANT_H), fur=0.9)
    for tip, a in tips[:2]:  # drápy předních tlap
        d = np.array([math.sin(a), 0, -math.cos(a)])
        for j in (-1.5, -0.5, 0.5, 1.5):
            q = tip + d * 0.03 + np.array([0, j * 0.03, 0.0])
            b.extra([q, q + d * 0.05 + [0, 0, -0.03]], [0.009, 0.002], (0.12, 0.1, 0.08), 0.3)
    return finish(b, pose, [0.45, 0, 0.82], 0.85)


SPECIES = {
    "wolf": {"body": wolf, "h": 0.006, "skin": (0.14, 0.13, 0.12),
             "fur": {"count": 14000, "len": 0.045, "color": (0.2, 0.19, 0.18), "children": 10, "clump": 0.35, "rough": 0.25}},
    "boar": {"body": boar, "h": 0.007, "skin": (0.1, 0.08, 0.07),
             "fur": {"count": 12000, "len": 0.035, "color": (0.1, 0.078, 0.064), "children": 8, "clump": 0.15, "rough": 0.45,
                     "random": 0.35, "root": 0.0024}},
    "bear": {"body": bear, "h": 0.008, "scale": 0.9, "skin": (0.08, 0.05, 0.03),
             "fur": {"count": 16000, "len": 0.07, "color": (0.11, 0.065, 0.034), "children": 10, "clump": 0.4, "rough": 0.3}},
}
