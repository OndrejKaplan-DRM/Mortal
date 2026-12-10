"""Dzich – vesnický buran: zdůrazněné slovanské rysy (široké lícní kosti, hranatá čelist, malé hluboko posazené
oči, tupý nos, nízké čelo), zavalitý s pivním břichem a tlustým krkem, dlouhé mastné vlasy po ramena, převislý
knír a strniště, rudý nos. Špinavé tílko, volné kalhoty, provazový opasek, okopané boty.
Zadání Ondřeje 2026-12-10: „akcentované slovanské rysy, buran, delší mastné vlasy“."""
import math

import numpy as np

from specs.common import TORSO, beard, brows, eye, isin, lips, scalp, trousers, waist_z

E = "eyes/{}-eye-{}.target.gz"
C = "cheek/{}-cheek-{}.target.gz"


def both(tpl, what, w):
    return [(tpl.format(s, what), w) for s in ("l", "r")]


FACE = ([("head/head-square.target.gz", 0.7), ("head/head-fat-incr.target.gz", 0.35), ("head/head-scale-horiz-incr.target.gz", 0.2),
         ("chin/chin-width-incr.target.gz", 0.6), ("chin/chin-bones-incr.target.gz", 0.6), ("chin/chin-prominent-incr.target.gz", 0.25),
         ("nose/nose-width1-incr.target.gz", 0.5), ("nose/nose-width2-incr.target.gz", 0.45), ("nose/nose-width3-incr.target.gz", 0.35),
         ("nose/nose-point-up.target.gz", 0.45), ("nose/nose-volume-incr.target.gz", 0.45), ("nose/nose-flaring-incr.target.gz", 0.35),
         ("eyebrows/eyebrows-trans-down.target.gz", 0.6), ("eyebrows/eyebrows-angle-down.target.gz", 0.45),
         ("forehead/forehead-scale-vert-decr.target.gz", 0.35), ("mouth/mouth-angles-down.target.gz", 0.5),
         ("mouth/mouth-upperlip-volume-decr.target.gz", 0.3)]
        + both(C, "bones-incr", 0.9) + both(C, "volume-incr", 0.3)
        + both(E, "scale-decr", 0.35) + both(E, "height2-decr", 0.3) + both(E, "bag-incr", 0.5) + both(E, "push1-in", 0.3))
BODY = [("neck/measure-neck-circ-incr.target.gz", 0.7), ("stomach/stomach-pregnant-incr.target.gz", 0.6),
        ("torso/torso-scale-horiz-incr.target.gz", 0.25), ("torso/measure-shoulder-dist-incr.target.gz", 0.3)]


def shirt(c):
    """Tílko: trup bez paží, kulatý výstřih vpředu."""
    co = c["co"]
    z = co[:, 2]
    neck = c["J"]["Neck"][0][2]
    body = isin(c["dom"], TORSO | {"LHipJoint", "RHipJoint"}) & (z < neck - 0.06) & (z > waist_z(c) - 0.10)
    scoop = (co[:, 1] < c["J"]["Spine1"][0][1] - 0.02) & (z > neck - 0.16) & (np.abs(co[:, 0]) < 0.085)
    return body & ~scoop & (c["grp"] == "body")


def boots(c):
    z = c["co"][:, 2]
    knee = c["J"]["LeftLeg"][0][2]
    feet = {"LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}
    return isin(c["dom"], feet) & (z < knee - 0.12) & (c["grp"] == "body")


def rope(c, half=0.018):
    z = c["co"][:, 2]
    return isin(c["dom"], TORSO | {"LHipJoint", "RHipJoint"}) & (np.abs(z - waist_z(c) + 0.01) < half) & (c["grp"] == "body")


def face_band(c, top, bottom, half_w):
    """Pás obličeje mezi výškami top..bottom pod očima (m), jen přední strana hlavy."""
    e = eye(c)
    co = c["co"]
    z = co[:, 2] - e[2]
    front = co[:, 1] < c["J"]["Head"][0][1] - 0.06
    return (c["dom"] == "Head") & (z < top) & (z > bottom) & front & (np.abs(co[:, 0]) < half_w) & (c["grp"] == "body")


def nose_tip(c):
    co = c["co"]
    head = (c["dom"] == "Head") & (c["grp"] == "body")
    fy = co[head, 1].min()  # nejpřednější bod hlavy = špička nosu
    return face_band(c, -0.004, -0.05, 0.02) & (co[:, 1] < fy + 0.013)


SPEC = {
    "id": "dzich",
    "name": "Dzich",
    "body": {"gender": 1.0, "age": 0.56, "muscle": 0.55, "weight": 0.86, "height": 0.5, "proportions": 0.7,
             "race": {"caucasian": 1.0}, "extra": FACE + BODY},
    "materials": {
        "skin": {"color": (0.76, 0.53, 0.43), "rough": 0.5, "group": "skin", "sss": 0.12, "noise": 0.22},
        "nose": {"color": (0.80, 0.40, 0.34), "rough": 0.45, "group": "skin", "sss": 0.12},
        "stubble": {"color": (0.45, 0.33, 0.25), "rough": 0.75, "group": "skin", "noise": 0.6},
        "lips": {"color": (0.62, 0.36, 0.32), "rough": 0.4, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.13, 0.095, 0.058), "rough": 0.24, "group": "hair", "noise": 0.3, "coat": 0.55},
        "eyes": {"color": (0.05, 0.05, 0.06), "rough": 0.3, "group": "hair"},
        "shirt": {"color": (0.52, 0.47, 0.36), "rough": 0.95, "group": "clothA", "noise": 0.85},
        "trousers": {"color": (0.21, 0.18, 0.15), "rough": 0.95, "group": "clothB", "noise": 0.45},
        "leather": {"color": (0.11, 0.07, 0.045), "rough": 0.62, "group": "leather", "noise": 0.4},
        "rope": {"color": (0.46, 0.38, 0.24), "rough": 0.9, "group": "leather", "noise": 0.5},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c, top=-0.03)},
        {"mat": "shirt", "where": shirt},
        {"mat": "leather", "where": boots},
        {"mat": "rope", "where": rope},
        {"mat": "stubble", "where": lambda c: beard(c, top=-0.045, bottom=-0.15) & ~lips(c)},
        {"mat": "hair", "where": lambda c: brows(c) | scalp(c, 0.04, back=-0.02) | face_band(c, -0.05, -0.063, 0.028)},
        {"mat": "lips", "where": lambda c: lips(c) & ~face_band(c, -0.05, -0.063, 0.028)},
        {"mat": "nose", "where": nose_tip},
    ],
    "puff": {"trousers": 0.026, "shirt": 0.014, "leather": 0.012, "rope": 0.016, "hair": 0.012, "stubble": 0.0015},
    "hair_mat": "hair",
    "smooth": {"leather": (0.05, 0.16)},  # boty bez prstů: průměr v kouli 5 cm do výšky 16 cm
}


def _surface(V, origin, d, tol=0.009):
    """Nejvzdálenější vrchol těla podél paprsku z origin ve směru d (bod na kůži/vlasech)."""
    d = d / np.linalg.norm(d)
    rel = V - origin
    t = rel @ d
    perp = np.linalg.norm(rel - np.outer(t, d), axis=1)
    m = (perp < tol) & (t > 0)
    return origin + d * (t[m].max() if m.any() else 0.09)


def _hair(arm, info, mats):
    """Dlouhé mastné prameny po ramena (zploštělé trubky na kosti Head) a převislý knír."""
    import bpy
    from build import tube
    body = bpy.data.objects["dzich"]
    V = np.array([v.co[:] for v in body.data.vertices]) + [0, 0, info["ground"]]
    h, t = (np.array(x) for x in info["joints"]["Head"])
    c = h + (t - h) * 0.45 + np.array([0.0, 0.01, 0.0])
    rng = np.random.default_rng(7)
    for k, th in enumerate(np.linspace(-118, 118, 15)):
        a = math.radians(th + rng.uniform(-4, 4))
        d = np.array([math.sin(a), math.cos(a), 0.0])  # 0° = vzadu (+y), ±90° = boky
        top = _surface(V, c, d + np.array([0, 0, 0.9])) + d * 0.004
        start = _surface(V, c + [0, 0, 0.01], d) + d * 0.006
        drop = 0.17 + rng.uniform(-0.02, 0.03) + (0.02 if abs(th) < 60 else 0.0)
        pts = [top, start]
        for s in (0.35, 0.65, 1.0):
            pts.append(start + d * (0.012 + 0.03 * s) + np.array([0, 0.008 * s, -drop * s]) + rng.normal(0, 0.004, 3))
        rad = [0.012, 0.016, 0.014, 0.011, 0.006]
        tube(arm, "Head", pts, rad, mats["hair"], out=d, flat=0.45, name=f"dzich_lock{k}")
    slot = [m.name for m in body.data.materials].index("eyes")
    eyes = {i for p in body.data.polygons if p.material_index == slot for i in p.vertices}
    eye_z = float(V[sorted(eyes)][:, 2].mean())
    for s in (-1, 1):
        pts = []
        for x, dz in ((0.006, -0.050), (0.02, -0.058), (0.029, -0.072), (0.031, -0.092), (0.029, -0.108)):
            p = np.array([s * x, h[1] - 0.2, eye_z + dz])
            pts.append(_surface(V, p + [0, 0.3, 0], np.array([0, -1.0, 0]), tol=0.006) + [0, -0.004, 0])
        tube(arm, "Head", pts, [0.0045, 0.0065, 0.006, 0.005, 0.003], mats["hair"], out=np.array([0, -1.0, 0]), flat=0.7,
             name=f"dzich_moustache{s}")


SPEC["extras"] = [_hair]

from movelib import GUARD  # noqa: E402
from specs.attila import charge, roar  # noqa: E402
from specs.sarka import spear  # noqa: E402

SPEC["anims"] = [
    dict(name="special1", n=8, mode="ground", src=GUARD, face="feet", proc=spear),  # hod džbánem
    dict(name="special2", n=6, mode="ground", src=GUARD, face="feet", proc=charge),  # výpad hlavou
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=roar),
]
