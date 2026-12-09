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
    "materials": {
        "skin": {"color": (0.72, 0.50, 0.39), "rough": 0.45, "group": "skin", "sss": 0.14, "noise": 0.12},
        "lips": {"color": (0.62, 0.30, 0.27), "rough": 0.38, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.26, 0.085, 0.035), "rough": 0.7, "group": "hair", "noise": 0.4},
        "eyes": {"color": (0.05, 0.04, 0.035), "rough": 0.3, "group": "hair"},
        "tunic": {"color": (0.09, 0.20, 0.11), "rough": 0.9, "group": "clothA", "sheen": 0.25, "noise": 0.3},
        "trousers": {"color": (0.15, 0.12, 0.10), "rough": 0.92, "group": "clothB", "noise": 0.35},
        "leather": {"color": (0.30, 0.17, 0.085), "rough": 0.6, "group": "leather", "noise": 0.3},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c, top=-0.02)},
        {"mat": "tunic", "where": tunic},
        {"mat": "leather", "where": lambda c: boots(c) | belt(c, 0.028) | bracers(c, 0.35)},
        {"mat": "hair", "where": lambda c: brows(c) | scalp(c, 0.055, back=-0.01)},
        {"mat": "lips", "where": lips},
    ],
    "puff": {"tunic": 0.012, "trousers": 0.016, "leather": 0.008, "hair": 0.012},
    "hair_mat": "hair",
}


def _braid(arm, info, mats):
    from build import braid
    h, t = info["joints"]["Head"]
    pts, rad = [], []
    for k in range(9):
        pts.append(h + np.array([0.0, 0.095 + 0.01 * min(k, 3), 0.05 - 0.07 * k]))
        rad.append(0.034 - 0.0022 * k)
    braid(arm, "Neck1", pts, rad, mats["hair"], name="sarka_braid")


SPEC["extras"] = [_braid]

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
