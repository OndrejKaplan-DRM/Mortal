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
    # redesign 2026-12-11: ovčí kožich naruby (rouno ven), rudý tkaný pás s třásněmi, režné kalhoty, vlněné onuce
    # křížem převázané řemínky krpců, železný kruh na paži, kožené náramky, tesák na řemínku
    "srgb": True,
    "materials": {
        "skin": {"color": (0.86, 0.66, 0.56), "rough": 0.5, "group": "skin", "sss": 0.12, "noise": 0.2, "coat": 0.1, "bump": 0.05, "scale": 90},
        "nose": {"color": (0.86, 0.50, 0.44), "rough": 0.45, "group": "skin", "sss": 0.12},
        "stubble": {"color": (0.55, 0.42, 0.33), "rough": 0.75, "group": "skin", "noise": 0.6},
        "lips": {"color": (0.74, 0.48, 0.44), "rough": 0.4, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.22, 0.16, 0.11), "rough": 0.24, "group": "hair", "noise": 0.3, "coat": 0.55},
        "eyes": {"color": (0.10, 0.10, 0.11), "rough": 0.3, "group": "hair"},
        "shirt": {"color": (0.50, 0.45, 0.37), "rough": 0.95, "group": "clothA", "noise": 0.6, "bump": 0.3, "scale": 140},
        "trousers": {"color": (0.46, 0.43, 0.38), "rough": 0.95, "group": "clothB", "noise": 0.35, "bump": 0.3, "scale": 140},
        "wraps": {"color": (0.34, 0.31, 0.27), "rough": 0.95, "group": "clothB", "noise": 0.4, "bump": 0.5, "scale": 90},
        "leather": {"color": (0.30, 0.20, 0.13), "rough": 0.62, "group": "leather", "noise": 0.4, "bump": 0.25, "scale": 60},
        "fleece": {"color": (0.74, 0.68, 0.56), "rough": 0.95, "group": "hair", "noise": 0.55, "bump": 1.0, "scale": 150},
        "sash": {"color": (0.62, 0.10, 0.08), "rough": 0.9, "group": "accent", "noise": 0.3, "bump": 0.4, "scale": 120},
        "iron": {"color": (0.45, 0.44, 0.43), "rough": 0.45, "group": "metal", "metal": 1.0, "rough_var": 0.2, "bump": 0.2, "scale": 30},
        "bone": {"color": (0.90, 0.86, 0.74), "rough": 0.5, "group": "accent"},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c, top=-0.03)},
        {"mat": "shirt", "where": shirt},
        {"mat": "wraps", "where": boots},
        {"mat": "sash", "where": lambda c: rope(c, 0.04)},
        {"mat": "stubble", "where": lambda c: beard(c, top=-0.045, bottom=-0.15) & ~lips(c)},
        {"mat": "hair", "where": lambda c: brows(c) | scalp(c, 0.04, back=-0.02) | face_band(c, -0.05, -0.063, 0.028)},
        {"mat": "lips", "where": lambda c: lips(c) & ~face_band(c, -0.05, -0.063, 0.028)},
        {"mat": "nose", "where": nose_tip},
    ],
    "puff": {"trousers": 0.03, "shirt": 0.014, "wraps": 0.012, "sash": 0.02, "hair": 0.012, "stubble": 0.0015},
    "hair_mat": "hair",
    "smooth": {"wraps": (0.05, 0.16)},  # boty bez prstů: průměr v kouli 5 cm do výšky 16 cm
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


def _costume(arm, info, mats):
    from costume import Kit, fbm
    k = Kit(arm, info, mats)
    P, J, dom = k.P, k.J, k.dom
    x, y, z = P.T
    sp1, neck, sh = J["Spine1"][0], J["Neck"][0], J["LeftArm"][0]
    w = J["LowerBack"][0][2] + 0.03
    rnd = np.array([fbm(p, 7.0, 2, seed=9) for p in P])
    # kožich: trup a ramena, vpředu rozevřený přes břicho, bez rukávů (vesta), roztřepený spodní okraj
    torso = np.isin(dom, ["Spine", "Spine1", "LowerBack", "Neck", "LeftShoulder", "RightShoulder"]) | \
        (np.isin(dom, ["LeftArm", "RightArm"]) & (np.abs(x) < sh[0] + 0.03))
    front_open = (y < sp1[1] - 0.02) & (np.abs(x) < 0.075 + 0.025 * (z - w) / 0.4)
    vest = torso & (z > w + 0.07 + 0.03 * rnd) & (z < neck[2] + 0.02) & ~front_open
    v = k.shell("dzich_vest", vest, "fleece", offset=0.02, thick=0.012, shag=(0.03, 9.0))
    k.fur(v, (0.80, 0.74, 0.62), count=3500, length=0.035, seed=8, rough=0.45, clump=0.6)
    # rudý pás s třásněmi na levém boku
    sash_pts = [k.surface((0.16, yy, w - 0.03), 0.03)[0] for yy in (-0.07, -0.02)]
    k.strips("dzich_sash_ends", sash_pts, [0.30, 0.26], 0.07, "sash", flare=0.12, center=k.j("Hips"), bone_top="Hips",
             jag=0.15, taper=0.1)
    # onuce (vlněná ovinka) a křížem řemínky krpců
    for side, sg in (("Left", 1), ("Right", -1)):
        shin = k.band([side + "Leg"], 0.34, 1.02)
        foot = np.isin(dom, [side + "Foot", side + "ToeBase"])
        k.shell(f"dzich_wrap{sg}", shin, "wraps", offset=0.014, thick=0.006)
        k.shell(f"dzich_shoe{sg}", foot, "leather", offset=0.012, thick=0.008)
        for ph in (0.0, math.pi):
            k.strap(f"dzich_lace{sg}{int(ph)}", k.spiral(side + "Leg", 0.38, 0.97, 2.2, phase=ph), 0.012, 0.004, "leather",
                    lift=0.022)
        c, d, r = k.limb_ring(side + "ForeArm", 0.86, 0.006)
        k.shell(f"dzich_cuff{sg}", k.band([side + "ForeArm"], 0.74, 0.97), "leather", offset=0.01, thick=0.008)
    # železný kruh na pravé paži, tesák na řemínku
    c, d, r = k.limb_ring("RightArm", 0.42, 0.012)
    k.ring("dzich_armlet", c, d, r, 0.011, "iron", squash=0.7)
    fang0, fn = k.surface((0.0, neck[1] - 0.2, neck[2] - 0.12), 0.012)
    k.spikes("dzich_fang", [fang0], [(0.0, -0.3, -1.0)], 0.06, 0.011, "bone")
    k.strap("dzich_cord", [(0.07, 0.03, neck[2] - 0.01), (0.05, -0.08, neck[2] - 0.06), fang0 + np.array([0, 0, 0.01]),
                           (-0.05, -0.08, neck[2] - 0.06), (-0.07, 0.03, neck[2] - 0.01)], 0.006, 0.004, "leather", n=4)


SPEC["extras"] = [_hair, _costume]

from movelib import GUARD  # noqa: E402
from specs.attila import charge, roar  # noqa: E402
from specs.sarka import spear  # noqa: E402

SPEC["anims"] = [
    dict(name="special1", n=8, mode="ground", src=GUARD, face="feet", proc=spear),  # hod džbánem
    dict(name="special2", n=6, mode="ground", src=GUARD, face="feet", proc=charge),  # výpad hlavou
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=roar),
]
