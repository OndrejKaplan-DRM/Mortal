"""Behemoth – boss na konci turnaje (nehratelný): obr asi 2,3 m, popelavě šedozelená kůže, holá lebka se dvěma
zahnutými rohy, kly ze spodní čelisti, žhnoucí oči, hranatá vysunutá čelist. Kožená bederní suknice, železný
obojek a nátepníky, ovinuté nohy. Zadání Ondřeje 2026-12-10: „Behemoth: boss na konci turnaje, nehratelný“."""
import numpy as np

from specs.common import TORSO, belt, bracers, brows, isin, lips, waist_z

E = "eyes/{}-eye-{}.target.gz"
A = "arms/{}-{}.target.gz"
LG = "legs/{}-{}.target.gz"


def both(tpl, what, w):
    return [(tpl.format(s, what), w) for s in ("l", "r")]


FACE = ([("head/head-square.target.gz", 0.8), ("head/head-fat-incr.target.gz", 0.4), ("head/head-scale-horiz-incr.target.gz", 0.25),
         ("chin/chin-prognathism-incr.target.gz", 0.8), ("chin/chin-width-incr.target.gz", 1.0), ("chin/chin-bones-incr.target.gz", 0.8),
         ("chin/chin-height-incr.target.gz", 0.4), ("eyebrows/eyebrows-trans-down.target.gz", 0.9),
         ("eyebrows/eyebrows-angle-down.target.gz", 0.7), ("forehead/forehead-scale-vert-decr.target.gz", 0.6),
         ("forehead/forehead-trans-forward.target.gz", 0.5), ("nose/nose-width1-incr.target.gz", 0.8),
         ("nose/nose-scale-horiz-incr.target.gz", 0.6), ("nose/nose-flaring-incr.target.gz", 0.8), ("nose/nose-point-up.target.gz", 0.3),
         ("mouth/mouth-angles-down.target.gz", 0.7), ("mouth/mouth-scale-horiz-incr.target.gz", 0.4)]
        + both(E, "scale-decr", 0.6) + both(E, "push1-in", 0.5) + both("cheek/{}-cheek-{}.target.gz", "bones-incr", 0.8))
BODY = ([("neck/measure-neck-circ-incr.target.gz", 1.0), ("neck/neck-scale-horiz-incr.target.gz", 0.6),
         ("torso/torso-vshape-incr.target.gz", 0.8), ("torso/torso-muscle-pectoral-incr.target.gz", 0.9),
         ("torso/torso-muscle-dorsi-incr.target.gz", 0.9), ("torso/measure-shoulder-dist-incr.target.gz", 0.7),
         ("torso/torso-scale-horiz-incr.target.gz", 0.3)]
        + both(A, "upperarm-muscle-incr", 1.0) + both(A, "lowerarm-muscle-incr", 0.9) + both(A, "upperarm-shoulder-muscle-incr", 1.0)
        + both(LG, "upperleg-muscle-incr", 0.8) + both(LG, "lowerleg-muscle-incr", 0.8))


def kilt(c):
    z = c["co"][:, 2]
    return (isin(c["dom"], TORSO | {"LHipJoint", "RHipJoint", "LeftUpLeg", "RightUpLeg"}) & (z < waist_z(c) + 0.02)
            & (c["grp"] == "body")) | (c["grp"] == "helper-skirt")


def collar(c):
    co = c["co"]
    n0, n1 = c["J"]["Neck"]
    s = ((co - n0) @ (n1 - n0)) / ((n1 - n0) @ (n1 - n0))
    return isin(c["dom"], {"Neck", "Neck1"}) & (s > -0.1) & (s < 0.55) & (c["grp"] == "body")


def wraps(c):
    z = c["co"][:, 2]
    knee = c["J"]["LeftLeg"][0][2]
    feet = {"LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}
    return isin(c["dom"], feet) & (z < knee - 0.18) & (c["grp"] == "body")


SPEC = {
    "id": "behemoth",
    "name": "Behemoth",
    "canvas": (420, 330, 210, 310),  # obr: plátno 1× větší než 320×256 (kotva 210, 310)
    "body": {"gender": 1.0, "age": 0.6, "muscle": 1.0, "weight": 0.95, "height": 1.0, "proportions": 1.0, "scale": 1.0,
             "race": {"caucasian": 0.6, "african": 0.4}, "extra": FACE + BODY},
    "helpers": ["helper-skirt"],
    # suknice nad kolena
    "face_filter": lambda g, z, J: g != "helper-skirt" or z.mean() > J["LeftLeg"][0] + 0.17,
    "materials": {
        "skin": {"color": (0.30, 0.34, 0.30), "rough": 0.5, "group": "skin", "sss": 0.05, "noise": 0.55},
        "lips": {"color": (0.22, 0.20, 0.20), "rough": 0.45, "group": "skin"},
        "horn": {"color": (0.70, 0.63, 0.50), "rough": 0.42, "group": "hair", "noise": 0.5},
        "eyes": {"color": (1.0, 0.42, 0.06), "rough": 0.3, "group": "hair", "emit": 6.0},
        "brow": {"color": (0.08, 0.07, 0.06), "rough": 0.8, "group": "hair"},
        "kilt": {"color": (0.13, 0.08, 0.05), "rough": 0.62, "group": "clothA", "noise": 0.6},
        "wraps": {"color": (0.24, 0.20, 0.15), "rough": 0.95, "group": "clothB", "noise": 0.5},
        "iron": {"color": (0.28, 0.28, 0.30), "rough": 0.38, "group": "leather", "noise": 0.4, "metal": 0.85},
    },
    "regions": [
        {"mat": "kilt", "where": kilt},
        {"mat": "wraps", "where": wraps},
        {"mat": "iron", "where": lambda c: collar(c) | bracers(c, 0.3, 0.95) | belt(c, 0.03)},
        {"mat": "brow", "where": brows},
        {"mat": "lips", "where": lips},
    ],
    "puff": {"kilt": 0.02, "wraps": 0.014, "iron": 0.016, "brow": 0.006},
    "smooth": {"wraps": (0.05, 0.16)},
    "hair_mat": "horn",
}


def _surface(V, origin, d, tol=0.01):
    d = d / np.linalg.norm(d)
    rel = V - origin
    t = rel @ d
    perp = np.linalg.norm(rel - np.outer(t, d), axis=1)
    m = (perp < tol) & (t > 0)
    return origin + d * (t[m].max() if m.any() else 0.1)


def _horns(arm, info, mats):
    """Dva zahnuté rohy ze spánků (vzhůru, pak dopředu) a dva kly ze spodní čelisti."""
    import bpy
    from build import tube
    body = bpy.data.objects["behemoth"]
    V = np.array([v.co[:] for v in body.data.vertices]) + [0, 0, info["ground"]]
    h, t = (np.array(x) for x in info["joints"]["Head"])
    c = h + (t - h) * 0.5
    for s in (-1, 1):
        root = _surface(V, c, np.array([s * 0.8, -0.25, 0.55]))
        out = np.array([s, 0.0, 0.0])
        pts = [root - out * 0.015, root + [s * 0.06, 0.01, 0.03], root + [s * 0.11, 0.0, 0.09],
               root + [s * 0.125, -0.05, 0.17], root + [s * 0.095, -0.12, 0.225], root + [s * 0.05, -0.16, 0.24]]
        tube(arm, "Head", pts, [0.046, 0.04, 0.031, 0.021, 0.011, 0.003], mats["horn"], out=out, flat=0.9, segs=10, name=f"horn{s}")
    slot = [m.name for m in body.data.materials].index("lips")
    lip = np.array([V[i] for p in body.data.polygons if p.material_index == slot for i in p.vertices])
    mz, my = lip[:, 2].min(), lip[:, 1].min()
    for s in (-1, 1):
        x = s * (np.abs(lip[:, 0]).max() + 0.004)
        pts = [np.array([x, my + 0.014, mz - 0.01]), np.array([x * 1.06, my, mz + 0.014]), np.array([x * 1.14, my - 0.006, mz + 0.04])]
        tube(arm, "Head", pts, [0.009, 0.007, 0.002], mats["horn"], out=np.array([0, -1.0, 0]), segs=8, name=f"tusk{s}")


SPEC["extras"] = [_horns]

from movelib import GUARD  # noqa: E402
from specs.attila import charge, pound, roar  # noqa: E402

SPEC["anims"] = [
    dict(name="special1", n=8, mode="ground", src=GUARD, face="feet", proc=pound),  # Quake Stomp
    dict(name="special2", n=6, mode="ground", src=GUARD, face="feet", proc=charge),  # Bull Rush
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=roar),
]
