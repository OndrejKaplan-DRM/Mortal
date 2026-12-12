"""Behemoth – boss na konci turnaje (nehratelný): obr asi 2,3 m, popelavě šedozelená kůže, holá lebka se dvěma
zahnutými rohy, kly ze spodní čelisti, žhnoucí oči, hranatá vysunutá čelist. Kožená bederní suknice, železný
obojek a nátepníky, ovinuté nohy. Zadání Ondřeje 2026-12-10: „Behemoth: boss na konci turnaje, nehratelný“."""
import math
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
    # redesign 2026-12-11: rudohnědá kůže, železné ostnaté nárameníky, řetěz přes hruď, opasek s lebkou,
    # lamelová suknice z plátů, rozbité okovy na zápěstích, náhrdelník z kostí, ovinuté nohy
    "srgb": True,
    "materials": {
        "skin": {"color": (0.56, 0.36, 0.30), "rough": 0.5, "group": "skin", "sss": 0.05, "noise": 0.45, "coat": 0.1, "bump": 0.15, "scale": 50},
        "lips": {"color": (0.36, 0.22, 0.20), "rough": 0.45, "group": "skin"},
        "horn": {"color": (0.84, 0.78, 0.66), "rough": 0.42, "group": "hair", "noise": 0.5, "bump": 0.3, "scale": 60},
        "eyes": {"color": (1.0, 0.55, 0.10), "rough": 0.3, "group": "hair", "emit": 6.0},
        "brow": {"color": (0.12, 0.10, 0.09), "rough": 0.8, "group": "hair"},
        "kilt": {"color": (0.30, 0.20, 0.13), "rough": 0.62, "group": "clothA", "noise": 0.6, "bump": 0.3, "scale": 60},
        "wraps": {"color": (0.30, 0.27, 0.22), "rough": 0.95, "group": "clothB", "noise": 0.5, "bump": 0.5, "scale": 80},
        "iron": {"color": (0.40, 0.40, 0.42), "rough": 0.38, "group": "metal", "noise": 0.4, "metal": 1.0, "rough_var": 0.2, "bump": 0.25, "scale": 25},
        "bone": {"color": (0.88, 0.84, 0.72), "rough": 0.5, "group": "accent", "noise": 0.25},
        "socket": {"color": (0.04, 0.03, 0.03), "rough": 0.9, "group": "accent"},
    },
    "regions": [
        {"mat": "kilt", "where": kilt},
        {"mat": "wraps", "where": wraps},
        {"mat": "iron", "where": lambda c: collar(c) | bracers(c, 0.3, 0.80)},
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


def _costume(arm, info, mats):
    from costume import Kit
    k = Kit(arm, info, mats)
    P, J, dom = k.P, k.J, k.dom
    x, y, z = P.T
    neck, w = J["Neck"][0], J["LowerBack"][0][2] + 0.04
    # ostnaté nárameníky na obou ramenou
    for side, sg in (("Left", 1), ("Right", -1)):
        sh = J[side + "Arm"][0]
        cc = sh + np.array([0.02 * sg, 0.0, 0.02])
        k.cap(f"beh_pauldron{sg}", cc, (0.6 * sg, 0.0, 1.0), 0.17, 76, "iron", squash=0.58, thick=0.012, ribs=2)
        tips = [cc + np.array([0.05 * sg, dy, 0.11]) for dy in (-0.07, 0.0, 0.07)]
        k.spikes(f"beh_pspikes{sg}", tips, [(0.5 * sg, 0.0, 1.0)] * 3, 0.13, 0.024, "iron")
        # rozbité okovy na zápěstích se třemi články řetězu
        c, d, r = k.limb_ring(side + "ForeArm", 0.86, 0.012)
        k.ring(f"beh_shackle{sg}", c, d, r, 0.02, "iron", squash=0.55)
        for i_ in range(3):
            lk = c + np.array([0, 0, -r - 0.03 - 0.045 * i_])
            ax = (1, 0, 0) if i_ % 2 else (0, 1, 0)
            k.ring(f"beh_link{sg}{i_}", lk, ax, 0.026, 0.008, "iron")
    # řetěz přes hruď (články na pásu povrchu)
    pts = [k.surface(p_, 0.02)[0] for p_ in np.linspace([0.24, -0.1, J["Spine1"][1][2] - 0.02], [-0.2, -0.2, w + 0.06], 14)]
    for i_, p_ in enumerate(pts):
        nrm = k.surface(p_)[1]
        t = pts[min(i_ + 1, len(pts) - 1)] - pts[max(i_ - 1, 0)]
        ax = np.cross(nrm, t) if i_ % 2 else nrm
        k.ring(f"beh_chain{i_}", p_, ax, 0.03, 0.009, "iron")
    # opasek s lebkou
    belt_m = np.isin(dom, ["Hips", "LowerBack", "Spine", "LHipJoint", "RHipJoint"]) & (np.abs(z - w) < 0.05)
    k.shell("beh_belt", belt_m, "kilt", offset=0.02, thick=0.014)
    s0, sn = k.surface((0.0, -0.4, w), 0.05)
    k.blob("beh_skull", s0 + sn * 0.01, (0.06, 0.05, 0.065), "bone", noise=0.08)
    for sg in (1, -1):
        k.blob(f"beh_socket{sg}", s0 + sn * 0.055 + np.array([0.022 * sg, 0, 0.015]), (0.016, 0.012, 0.016), "socket")
    # lamelová suknice z železných plátů vpředu a vzadu
    for nm, yy in (("f", -0.3), ("b", 0.3)):
        ring = [k.surface((xx, yy, w - 0.06), 0.035)[0] for xx in np.linspace(-0.2, 0.2, 6)]
        k.strips(f"beh_lames_{nm}", ring, 0.3, 0.075, "iron", flare=0.18, center=k.j("Hips"), bone_top="Hips", thick=0.007)
    # náhrdelník z kostí
    ang = np.radians(np.linspace(-70, 70, 11))
    bases, dirs = [], []
    for a_ in ang:
        b0, n0 = k.surface(np.array([0.0, neck[1], neck[2] - 0.05]) + np.array([np.sin(a_) * 0.12, -np.cos(a_) * 0.12, 0.0]), 0.015)
        bases.append(b0)
        dirs.append(n0 * 0.4 + np.array([0, 0, -1.0]))
    k.spikes("beh_bones", bases, dirs, 0.07, 0.013, "bone")


SPEC["extras"] = [_horns, _costume]

from movelib import ANIMS, GUARD  # noqa: E402
from specs.attila import charge, pound, roar  # noqa: E402

AIM_Z = 1.58  # výška pěsti nad zemí (m): hlava soupeře vysokého ~1,8 m


def _aim_punch(side):
    """Obr míří na hlavu běžně vysokého soupeře: natažená pěst z mocapu se IK svede na výšku AIM_Z a trup se
    lehce předkloní. Bez toho LP2, HP a HP2 přelétly 15–45 px nad Dzichovou hlavou (test/unit/t_framedata.mjs)."""
    arm, hand, sh = ("armL", "LeftHand", "LeftArm") if side == "L" else ("armR", "RightHand", "RightArm")

    def proc(u, ctx):
        c, F, U = ctx["cur"], ctx["F"], ctx["U"]
        h = np.asarray(c[hand])
        ext = float((h - np.asarray(c[sh])) @ F)  # jak daleko před ramenem pěst je
        e = min(1.0, max(0.0, (ext - 0.12) / 0.3))
        if e < 0.05:
            return dict(add={}, plant=True)
        floor = min(float(np.asarray(c["LeftFoot"]) @ U), float(np.asarray(c["RightFoot"]) @ U)) - 0.08
        dz = min(0.0, floor + AIM_Z - float(h @ U))
        tgt = h + U * dz * e + F * 0.05 * e
        return dict(add={"LowerBack": ("left", 9 * e), "Neck": ("left", -9 * e)}, plant=True, ik=[(arm, tgt, -U - F * 0.2)])
    return proc


_PUNCH = {a["name"]: a for a in ANIMS if a["name"] in ("LP", "LP2", "HP", "HP2")}

SPEC["anims"] = [
    *[dict(_PUNCH[n], proc=_aim_punch("L" if n.startswith("LP") else "R")) for n in ("LP", "LP2", "HP", "HP2")],
    dict(name="special1", n=8, mode="ground", src=GUARD, face="feet", proc=pound),  # Quake Stomp
    dict(name="special2", n=6, mode="ground", src=GUARD, face="feet", proc=charge),  # Bull Rush
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=roar),
]
