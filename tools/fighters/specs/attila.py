"""Bigot Attila Devast (dřív Bivoj) – silák, válečník ze stepí. Plátěné kalhoty, onuce, krpce, opasek, nátepníky, vous a dlouhé vlasy."""
import numpy as np

from specs.common import beard, belt, below_knee, bracers, brows, feet, lips, scalp, trousers

SPEC = {
    "id": "attila",
    "name": "Attila",
    "body": {"gender": 1.0, "age": 0.5, "muscle": 0.95, "weight": 0.62, "height": 0.62, "proportions": 1.0,
             "race": {"caucasian": 1.0},
             "extra": [("torso/torso-vshape-incr.target.gz", 0.45), ("torso/torso-muscle-pectoral-incr.target.gz", 0.5),
                       ("torso/torso-muscle-dorsi-incr.target.gz", 0.4)]},
    "materials": {
        "skin": {"color": (0.66, 0.44, 0.32), "rough": 0.48, "group": "skin", "sss": 0.12, "noise": 0.18},
        "lips": {"color": (0.58, 0.30, 0.25), "rough": 0.4, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.085, 0.052, 0.03), "rough": 0.75, "group": "hair", "noise": 0.4},
        "eyes": {"color": (0.05, 0.04, 0.035), "rough": 0.3, "group": "hair"},
        "trousers": {"color": (0.46, 0.37, 0.25), "rough": 0.95, "group": "clothA", "sheen": 0.3, "noise": 0.35},
        "wraps": {"color": (0.20, 0.17, 0.13), "rough": 0.95, "group": "clothB", "noise": 0.5},
        "leather": {"color": (0.24, 0.14, 0.075), "rough": 0.62, "group": "leather", "noise": 0.3},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c)},
        {"mat": "wraps", "where": lambda c: below_knee(c, 0.09)},
        {"mat": "leather", "where": lambda c: feet(c, 0.03) | belt(c) | bracers(c)},
        {"mat": "hair", "where": lambda c: beard(c) | brows(c) | scalp(c, 0.05)},
        {"mat": "lips", "where": lambda c: lips(c) & ~beard(c, top=-0.06, bottom=-0.09)},
    ],
    "puff": {"trousers": 0.024, "wraps": 0.012, "leather": 0.009, "hair": 0.010},
    "hair_mat": "hair",
}


def _mane(arm, info, mats):
    from build import braid
    h, t = info["joints"]["Head"]
    back = np.array([0.0, 0.085, 0.0])
    pts = [h + back + [0, 0, 0.07], h + back * 1.15 + [0, 0, 0.0], h + back * 1.05 + [0, 0, -0.07], h + back * 0.95 + [0, 0, -0.13]]
    braid(arm, "Head", pts, [0.055, 0.05, 0.042, 0.034], mats["hair"], name="attila_mane")


SPEC["extras"] = [_mane]

import math  # noqa: E402

from movelib import GUARD, crouch, ease, guard_arms  # noqa: E402


def charge(u, ctx):
    """Kančí výpad: sklopená hlava a rameno vpřed."""
    hips, head, F, L, U = ctx["hips"], ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u * 2.0))
    lay = crouch(0.5 * k, ctx, depth=0.22, lean=38)
    lay["add"].update({"Hips": ("up", -25 * k), "Neck": ("left", 12 * k)})
    lay["ik"] = [("armL", head + F * 0.22 - U * 0.25 + L * 0.06, -U), ("armR", head + F * 0.12 - U * 0.30 - L * 0.12, -U)]
    return lay


def pound(u, ctx):
    """Úder do země: obě pěsti nad hlavu a pak dolů do země."""
    hips, head, F, L, U = ctx["hips"], ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    up = ease(min(1.0, u / 0.45))
    down = ease(max(0.0, (u - 0.45) / 0.35))
    top = head + U * 0.42 + F * 0.05
    low = hips + F * 0.55 - U * 0.85
    tgt = top * (1 - down) + low * down
    lay = crouch(down, ctx, depth=0.42, lean=40)
    lay["add"].update({"Spine1": ("left", -14 * up * (1 - down))})
    lay["ik"] = [("armL", tgt + L * 0.07, -U + F * 0.3), ("armR", tgt - L * 0.07, -U + F * 0.3)]
    return lay


def roar(u, ctx):
    """Řev: ruce do stran, hlava vzad (začátek Fatality)."""
    head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u * 1.5))
    ik = [("armL", head + L * (0.25 + 0.4 * k) - U * 0.15 + F * 0.05, -U), ("armR", head - L * (0.25 + 0.4 * k) - U * 0.15 + F * 0.05, -U)]
    return dict(add={"Neck": ("left", -25 * k), "Head": ("left", -12 * k), "Spine1": ("left", -10 * k)}, ik=ik, plant=True)


SPEC["anims"] = [
    dict(name="special1", n=6, mode="ground", src=GUARD, face="feet", proc=charge),
    dict(name="special2", n=8, mode="ground", src=GUARD, face="feet", proc=pound),
    dict(name="roar", n=6, mode="ground", src=GUARD, face="feet", proc=roar),
]
