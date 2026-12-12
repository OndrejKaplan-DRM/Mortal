"""Šárka – bojovnice z Dívčí války. Zelená tunika, tmavé kalhoty, vysoké boty, opasek, nátepníky, rezavý cop."""
import numpy as np

from specs.common import TORSO, belt, bracers, brows, isin, lips, scalp, trousers, waist_z

SHOULDER = {"LeftShoulder", "RightShoulder", "Neck"}


def tunic(c):
    z = c["co"][:, 2]
    neck = c["J"]["Neck"][0][2]
    body = isin(c["dom"], TORSO | SHOULDER | {"LHipJoint", "RHipJoint"}) & (z < neck - 0.03) & (z > waist_z(c) - 0.16)
    return (body & (c["grp"] == "body")) | (c["grp"] == "helper-skirt")


def boots(c):
    z = c["co"][:, 2]
    knee = c["J"]["LeftLeg"][0][2]
    return isin(c["dom"], {"LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}) & (z < knee - 0.06) & (c["grp"] == "body")


SPEC = {
    "id": "sarka",
    "name": "Šárka",
    "body": {"gender": 0.0, "age": 0.5, "muscle": 0.72, "weight": 0.42, "height": 0.565, "proportions": 1.0,
             "race": {"caucasian": 1.0}},
    "helpers": ["helper-skirt"],
    # tunika ke středu stehen: plochy sukně pod polovinou stehna pryč
    "face_filter": lambda g, z, J: g != "helper-skirt" or z.mean() > 0.5 * (J["LeftUpLeg"][0] + J["LeftLeg"][0]) - 0.02,
    # redesign 2026-12-11 (Vesna, válečná kněžka): tvarovaný kožený kyrys s cvočky a sponou, kožešinový límec,
    # náramenní plát vpředu, kožené pteruges přes tuniku, chrániče předloktí s kovovými pásy, vysoké boty
    # s kožešinou, čelenka s mincemi, tlustý rezavý cop; nic odhaleného navíc (zadání: nesexualizovat)
    "srgb": True,
    "materials": {
        "skin": {"color": (0.88, 0.70, 0.60), "rough": 0.45, "group": "skin", "sss": 0.14, "noise": 0.1, "coat": 0.08, "bump": 0.04, "scale": 90},
        "lips": {"color": (0.76, 0.44, 0.42), "rough": 0.38, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.55, 0.22, 0.10), "rough": 0.6, "group": "hair", "noise": 0.4, "coat": 0.15},
        "eyes": {"color": (0.10, 0.09, 0.08), "rough": 0.3, "group": "hair"},
        "fur": {"color": (0.42, 0.36, 0.30), "rough": 0.95, "group": "hair", "noise": 0.5, "bump": 0.9, "scale": 120},
        "tunic": {"color": (0.18, 0.32, 0.22), "rough": 0.9, "group": "clothA", "noise": 0.3, "bump": 0.3, "scale": 150},
        "trousers": {"color": (0.24, 0.20, 0.17), "rough": 0.92, "group": "clothB", "noise": 0.35, "bump": 0.3, "scale": 150},
        "leather": {"color": (0.44, 0.27, 0.15), "rough": 0.55, "group": "leather", "noise": 0.3, "bump": 0.3, "scale": 60},
        "dark": {"color": (0.20, 0.13, 0.09), "rough": 0.55, "group": "leather", "noise": 0.3, "bump": 0.2, "scale": 60},
        "bronze": {"color": (0.80, 0.60, 0.32), "rough": 0.3, "group": "metal", "metal": 1.0, "rough_var": 0.15, "bump": 0.1, "scale": 30},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c, top=-0.02)},
        {"mat": "tunic", "where": tunic},
        {"mat": "dark", "where": lambda c: boots(c)},
        {"mat": "leather", "where": lambda c: belt(c, 0.028) | bracers(c, 0.35)},
        {"mat": "hair", "where": lambda c: brows(c) | scalp(c, 0.055, back=-0.01)},
        {"mat": "lips", "where": lips},
    ],
    "puff": {"tunic": 0.012, "trousers": 0.016, "leather": 0.008, "dark": 0.008, "hair": 0.012},
    "hair_mat": "hair",
}


def _braid(arm, info, mats):
    from build import braid
    h, t = info["joints"]["Head"]
    pts, rad = [], []
    for k in range(9):
        pts.append(h + np.array([0.0, 0.095 + 0.01 * min(k, 3), 0.05 - 0.07 * k]))
        rad.append(0.042 - 0.0026 * k)
    braid(arm, "Neck1", pts, rad, mats["hair"], name="sarka_braid")


def _costume(arm, info, mats):
    from costume import Kit, fbm
    k = Kit(arm, info, mats)
    P, J, dom = k.P, k.J, k.dom
    x, y, z = P.T
    sp1, neck, sh = J["Spine1"][0], J["Neck"][0], J["LeftArm"][0]
    w = J["LowerBack"][0][2] + 0.04
    # kyrys: trup od pasu po prsní kost a lopatky, ramena volná (pohyb paží), bez výstřihu
    torso = np.isin(dom, ["Spine", "Spine1", "LowerBack"])
    cuir = torso & (z > w - 0.03) & (z < sh[2] - 0.07)
    k.shell("sarka_cuirass", cuir, "leather", offset=0.014, thick=0.01)
    b0, bn = k.surface((0.0, -0.3, sh[2] - 0.12), 0.026)
    k.disc("sarka_brooch", b0, bn, 0.03, 0.008, "bronze", boss=0.01)
    for zz in (w + 0.02, w + 0.10, w + 0.18):
        pts = [k.surface((xx, -0.3, zz), 0.024)[0] for xx in (-0.09, -0.045, 0.0, 0.045, 0.09)]
        k.studs(f"sarka_studs{int(zz * 100)}", pts, [k.surface(p_)[1] for p_ in pts], 0.007, "bronze")
    # kožešinový límec přes ramena
    collar = np.isin(dom, ["Neck", "Spine1", "LeftShoulder", "RightShoulder"]) & (z > sh[2] - 0.05) & (z < neck[2] + 0.03) & \
        (np.abs(x) < 0.2)
    c = k.shell("sarka_collar", collar, "fur", offset=0.016, thick=0.01, shag=(0.03, 9.0))
    k.fur(c, (0.62, 0.55, 0.47), count=1800, length=0.045, seed=11)
    # náramenní plát na levém (předním) rameni
    k.cap("sarka_pauldron", sh + np.array([0.02, 0.0, 0.0]), (0.6, 0.0, 1.0), 0.1, 70, "bronze", squash=0.6, thick=0.007, ribs=1)
    # pteruges: kožené pásy přes tuniku kolem boků
    ring = []
    for a_ in np.radians(np.arange(-150, 181, 30)):
        ring.append(k.surface((np.sin(a_) * 0.3, -np.cos(a_) * 0.3 + 0.02, w - 0.05), 0.03)[0])
    k.strips("sarka_pteruges", ring, 0.27, 0.07, "leather", flare=0.22, center=k.j("Hips"), bone_top="Hips", taper=0.1, jag=0.05)
    # chrániče předloktí s bronzovými pásy, vysoké boty s kožešinovým lemem
    for side, sg in (("Left", 1), ("Right", -1)):
        k.shell(f"sarka_vamb{sg}", k.band([side + "ForeArm"], 0.35, 0.95), "leather", offset=0.011, thick=0.008)
        for q in (0.45, 0.88):
            cc, d, r = k.limb_ring(side + "ForeArm", q, 0.016)
            k.ring(f"sarka_band{sg}{int(q * 100)}", cc, d, r, 0.006, "bronze", squash=0.6)
        knee = J[side + "Leg"][0][2]
        legs = np.isin(dom, [side + "Leg", side + "Foot", side + "ToeBase"])
        k.shell(f"sarka_boot{sg}", legs & (z < knee - 0.05), "dark", offset=0.012, thick=0.008)
        t = k.shell(f"sarka_boottop{sg}", legs & (z < knee - 0.03) & (z > knee - 0.11), "fur", offset=0.026, thick=0.008,
                    shag=(0.02, 11.0))
        k.fur(t, (0.66, 0.60, 0.52), count=700, length=0.035, seed=12 + sg)
    # čelenka s mincemi
    e = k.eye
    band = [k.surface((np.sin(a_) * 0.2, e[1] + 0.02 - np.cos(a_) * 0.2, e[2] + 0.045 + 0.02 * (1 - np.cos(a_))), 0.006)[0]
            for a_ in np.radians(np.arange(-100, 101, 20))]
    k.strap("sarka_circlet", band, 0.014, 0.004, "dark", n=2, lift=0.006)
    coins = band[2:-2]
    for i_, cp in enumerate(coins):
        nrm = k.surface(cp)[1]
        k.disc(f"sarka_coin{i_}", cp + np.array([0, 0, -0.016]) + nrm * 0.006, nrm, 0.009, 0.002, "bronze")


SPEC["extras"] = [_braid, _costume]

import math  # noqa: E402

from movelib import GUARD, ease, guard_arms  # noqa: E402


def spear(u, ctx):
    """Hod oštěpem: nápřah pravou rukou za hlavu, výhoz vpřed."""
    hips, head, F, L, U = ctx["hips"], ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    back = ease(min(1.0, u / 0.5))
    fwd = ease(max(0.0, (u - 0.5) / 0.3))
    cock = head - F * 0.38 + U * 0.12 - L * 0.12
    release = head + F * 0.55 - U * 0.05 - L * 0.05
    tgt = (head + F * 0.2 - L * 0.1) * (1 - back) + cock * back
    tgt = tgt * (1 - fwd) + release * fwd
    ik = [("armR", tgt, -U - F * 0.2), ("armL", head + F * (0.45 - 0.2 * fwd) - U * 0.12 + L * 0.08, -U)]
    return dict(add={"Spine1": ("up", -20 * back * (1 - fwd) + 25 * fwd), "LowerBack": ("left", 15 * fwd - 8 * back * (1 - fwd))}, ik=ik, plant=True)


def dive(u, ctx):
    """Dívčí skok: střemhlavý kop ze vzduchu dolů šikmo vpřed."""
    hips, F, L, U = ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u * 2.0))
    ik = [("legR", hips + F * (0.35 + 0.35 * k) - U * (0.55 + 0.25 * k), F), ("legL", hips + F * 0.15 - U * 0.35, F)] + guard_arms(ctx)
    return dict(add={"Hips": ("left", -25 * k)}, ik=ik)


def howl(u, ctx):
    """Vlčí vytí: hlava vzhůru, ruce dolů a do stran (začátek Animality)."""
    head, hips, F, L, U = ctx["head"], ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u * 1.4))
    ik = [("armL", hips + L * 0.32 + F * 0.10 - U * 0.05, -F), ("armR", hips - L * 0.32 + F * 0.12 - U * 0.05, -F)]
    return dict(add={"Neck": ("left", -30 * k), "Head": ("left", -20 * k), "Spine1": ("left", -12 * k)}, ik=ik, plant=True)


SPEC["anims"] = [
    dict(name="special1", n=8, mode="ground", src=GUARD, face="feet", proc=spear),
    dict(name="special2", n=4, mode="air", src=dict(clip="118/118_01", frame=442), face="hips", proc=dive),
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=howl),
]
