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
    # redesign 2026-12-11: válečník ze stepí – kožešinový přehoz, křížené řemení s puklicí, ostnatý náramenní plát,
    # široký opas s bederními koženými pláty, plstěné kalhoty v holínkách s kožešinou, válečné barvy přes oči,
    # oholená hlava s copem, převislý knír, náhrdelník ze zubů
    "srgb": True,
    "materials": {
        "skin": {"color": (0.80, 0.56, 0.40), "rough": 0.45, "group": "skin", "sss": 0.12, "noise": 0.12, "coat": 0.12, "bump": 0.05, "scale": 90},
        "lips": {"color": (0.66, 0.40, 0.33), "rough": 0.4, "group": "skin", "sss": 0.1},
        "hair": {"color": (0.12, 0.08, 0.06), "rough": 0.7, "group": "hair", "noise": 0.3, "coat": 0.2},
        "eyes": {"color": (0.10, 0.08, 0.07), "rough": 0.3, "group": "hair"},
        "fur": {"color": (0.36, 0.29, 0.21), "rough": 0.95, "group": "hair", "noise": 0.5, "bump": 0.9, "scale": 120},
        "trousers": {"color": (0.22, 0.24, 0.30), "rough": 0.95, "group": "clothA", "noise": 0.25, "bump": 0.3, "scale": 160},
        "leather": {"color": (0.46, 0.29, 0.17), "rough": 0.6, "group": "leather", "noise": 0.3, "bump": 0.25, "scale": 60},
        "boots": {"color": (0.22, 0.15, 0.10), "rough": 0.55, "group": "leather", "noise": 0.25, "bump": 0.2, "scale": 60},
        "metal": {"color": (0.72, 0.71, 0.68), "rough": 0.32, "group": "metal", "metal": 1.0, "rough_var": 0.15, "bump": 0.15, "scale": 30},
        "paint": {"color": (0.58, 0.07, 0.05), "rough": 0.6, "group": "accent"},
        "bone": {"color": (0.90, 0.86, 0.74), "rough": 0.5, "group": "accent", "noise": 0.2},
    },
    "regions": [
        {"mat": "trousers", "where": lambda c: trousers(c)},
        {"mat": "boots", "where": lambda c: below_knee(c, 0.06)},
        {"mat": "leather", "where": lambda c: feet(c, 0.03) | belt(c, 0.045) | bracers(c)},
        {"mat": "hair", "where": lambda c: beard(c, top=-0.085, bottom=-0.14) | brows(c) | scalp(c, 0.05)},
        {"mat": "paint", "where": lambda c: eye_band(c)},
        {"mat": "lips", "where": lambda c: lips(c) & ~beard(c, top=-0.06, bottom=-0.09)},
    ],
    "puff": {"trousers": 0.024, "boots": 0.012, "leather": 0.009, "hair": 0.006},
    "hair_mat": "hair",
}


def eye_band(c):
    """Válečné barvy: pruh přes oči od spánku ke spánku."""
    co = c["co"]
    e = co[(c["grp"] == "helper-l-eye") | (c["grp"] == "helper-r-eye")].mean(axis=0)
    z = co[:, 2] - e[2]
    front = co[:, 1] < c["J"]["Head"][0][1] - 0.02
    return (c["dom"] == "Head") & (z > -0.022) & (z < 0.02) & front & (c["grp"] == "body")


def _costume(arm, info, mats):
    from costume import Kit, fbm
    k = Kit(arm, info, mats)
    P, J, dom = k.P, k.J, k.dom
    x, y, z = P.T
    sp1, neck, sh = J["Spine1"][0], J["Neck"][0], J["LeftArm"][0]
    rnd = np.array([fbm(p, 6.0, 2, seed=3) for p in P])  # roztřepený okraj kožešiny
    upper = np.isin(dom, ["Spine", "Spine1", "Neck", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm"])
    near_shoulder = ~np.isin(dom, ["LeftArm", "RightArm"]) | (np.abs(x) < sh[0] + 0.07 + 0.03 * rnd)
    back = y > sp1[1] - 0.035 + 0.02 * rnd
    over = z > sh[2] - 0.035 + 0.025 * rnd
    mantle = upper & near_shoulder & (back & (z > J["Spine"][0][2] + 0.05 + 0.06 * rnd) | over) & (z < neck[2] + 0.015)
    m = k.shell("attila_mantle", mantle, "fur", offset=0.014, thick=0.014, shag=(0.05, 7.5))
    k.fur(m, (0.50, 0.42, 0.32), count=3200, length=0.07, seed=4)
    # křížené řemení přes hruď a záda, puklice na hrudní kosti
    hip_z = J["LowerBack"][0][2] + 0.02
    for s in (1, -1):
        k.strap(f"attila_strap{s}", [(0.10 * s, 0.13, 0.48), (0.13 * s, 0.07, sh[2] + 0.03), (0.13 * s, -0.06, sh[2] + 0.02),
                                     (0.0, -0.16, 0.57), (-0.15 * s, -0.12, hip_z)], 0.045, 0.007, "leather", n=6,
                studs=(0.075, 0.008, "metal"))
    c0, n0 = k.surface((0.0, -0.16, 0.57), 0.012)
    k.disc("attila_boss", c0, n0, 0.048, 0.012, "metal", boss=0.018)
    # opas a přezka, kožené bederní pláty
    w = J["LowerBack"][0][2] + 0.04
    belt = np.isin(dom, ["Hips", "LowerBack", "Spine", "LHipJoint", "RHipJoint"]) & (np.abs(z - w) < 0.05)
    k.shell("attila_belt", belt, "leather", offset=0.016, thick=0.012)
    b0, bn = k.surface((0.0, -0.2, w), 0.03)
    k.disc("attila_buckle", b0, bn, 0.05, 0.014, "metal", boss=0.012)
    hips_c = k.j("Hips", 0.0)
    flap_z = w - 0.05
    front = [k.surface((xx, -0.2, flap_z), 0.03)[0] for xx in (-0.13, -0.065, 0.0, 0.065, 0.13)]
    backp = [k.surface((xx, 0.2, flap_z), 0.03)[0] for xx in (-0.15, -0.075, 0.0, 0.075, 0.15)]
    sides = [k.surface((xx, yy, flap_z), 0.03)[0] for xx, yy in ((-0.2, -0.05), (-0.2, 0.06), (0.2, -0.05), (0.2, 0.06))]
    k.strips("attila_flaps_f", front, [0.27, 0.34, 0.40, 0.34, 0.27], 0.068, "leather", flare=0.16, center=hips_c, bone_top="Hips",
             jag=0.1, taper=0.25, sag=0.03)
    k.strips("attila_flaps_b", backp, [0.30, 0.38, 0.44, 0.38, 0.30], 0.078, "leather", flare=0.2, center=hips_c, bone_top="Hips",
             jag=0.1, taper=0.25, sag=0.03)
    k.strips("attila_flaps_s", sides, 0.24, 0.07, "leather", flare=0.3, center=hips_c, bone_top="Hips", taper=0.3)
    # holínky s kožešinovým lemem
    knee = J["LeftLeg"][0][2]
    legs = np.isin(dom, ["LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"])
    k.shell("attila_boots", legs & (z < knee - 0.07), "boots", offset=0.012, thick=0.008)
    cf = k.shell("attila_cuffs", legs & (z < knee - 0.04) & (z > knee - 0.13), "fur", offset=0.03, thick=0.01, shag=(0.025, 11.0))
    k.fur(cf, (0.55, 0.47, 0.36), count=900, length=0.045, seed=5)
    # chrániče předloktí s trny
    for side, sg in (("Left", 1), ("Right", -1)):
        h, t = J[side + "ForeArm"]
        d = (t - h) / np.linalg.norm(t - h)
        s = ((P - h) @ d) / np.linalg.norm(t - h)
        guard = (dom == side + "ForeArm") & (s > 0.38) & (s < 0.95)
        k.shell(f"attila_bracer{sg}", guard, "leather", offset=0.012, thick=0.01)
        bases = [k.surface(h + (t - h) * q + np.array([0, 0, 0.06]), 0.02)[0] for q in (0.5, 0.68, 0.86)]
        k.spikes(f"attila_bspikes{sg}", bases, [(0.25 * sg, 0.15, 1.0)] * 3, 0.07, 0.013, "metal")
    # ostnatý náramenní plát na levém (předním) rameni
    cap_c = sh + np.array([0.02, 0.0, 0.01])
    k.cap("attila_pauldron", cap_c, (0.55, 0.0, 1.0), 0.145, 74, "metal", squash=0.6, thick=0.009, ribs=2)
    tips = [cap_c + np.array([0.03, dy, 0.095]) for dy in (-0.06, 0.0, 0.06)]
    k.spikes("attila_pspikes", tips, [(0.45, 0.0, 1.0)] * 3, 0.095, 0.017, "metal")
    # cop z temene po zádech, uzel na temeni, převislý knír
    crown = k.j("Head", 0.92) + np.array([0, 0.035, 0.0])
    k.blob("attila_knot", crown, (0.035, 0.035, 0.03), "hair", noise=0.15)
    k.hair("attila_braid", [crown + np.array([0, 0.02, -0.01])], [(0, 1.0, 0.1)], 0.52, 0.03, "hair", flat=0.85, gravity=1.4,
           seed=2)
    e = k.eye
    for sg in (1, -1):
        root, nrm = k.surface(np.array([0.024 * sg, e[1] - 0.05, e[2] - 0.068]), 0.004)
        k.hair(f"attila_stache{sg}", [root], [(0.5 * sg, -0.35, -0.6)], 0.12, 0.008, "hair", flat=0.7, gravity=1.6, seed=5,
               out=nrm)
    # náhrdelník ze zubů
    ang = np.radians(np.linspace(-62, 62, 9))
    bases, dirs = [], []
    for a in ang:
        p0 = np.array([0.0, neck[1], neck[2] - 0.035]) + np.array([np.sin(a) * 0.085, -np.cos(a) * 0.085, 0.0])
        b, n = k.surface(p0, 0.012)
        bases.append(b)
        dirs.append(n * 0.35 + np.array([0, 0, -1.0]))
    k.spikes("attila_teeth", bases, dirs, 0.04, 0.009, "bone")


SPEC["extras"] = [_costume]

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
