"""Společné oblasti kostýmu (masky nad vrcholy klidové pózy). ctx: co, dom, grp, J (hlava, ocas kosti)."""
import numpy as np

LEG = {"LHipJoint", "RHipJoint", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}
FOOT = {"LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}
TORSO = {"Hips", "LowerBack", "Spine", "Spine1"}


def isin(arr, names):
    return np.array([x in names for x in arr])


def waist_z(c):
    return c["J"]["LowerBack"][0][2] + 0.04


def eye(c):
    m = (c["grp"] == "helper-l-eye") | (c["grp"] == "helper-r-eye")
    return c["co"][m].mean(axis=0)


def trousers(c, top=0.0):
    z = c["co"][:, 2]
    return (isin(c["dom"], LEG | {"Hips"}) & (z < waist_z(c) + top) & (c["grp"] == "body"))


def below_knee(c, off):
    z = c["co"][:, 2]
    knee = c["J"]["LeftLeg"][0][2]
    return isin(c["dom"], {"LeftLeg", "RightLeg"} | FOOT) & (z < knee - off) & (c["grp"] == "body")


def feet(c, up=0.02):
    z = c["co"][:, 2]
    ankle = c["J"]["LeftFoot"][0][2]
    return (isin(c["dom"], FOOT) | (z < ankle + up)) & (c["grp"] == "body")


def belt(c, half=0.032):
    z = c["co"][:, 2]
    w = waist_z(c)
    return isin(c["dom"], TORSO | {"LHipJoint", "RHipJoint"}) & (np.abs(z - w) < half) & (c["grp"] == "body")


def bracers(c, start=0.42, end=0.96):
    out = np.zeros(len(c["co"]), dtype=bool)
    for side in ("Left", "Right"):
        h, t = c["J"][side + "ForeArm"]
        d = t - h
        s = ((c["co"] - h) @ d) / (d @ d)
        out |= (c["dom"] == side + "ForeArm") & (s > start) & (s < end)
    return out & (c["grp"] == "body")


def beard(c, top=-0.052, bottom=-0.14):
    e = eye(c)
    co = c["co"]
    z = co[:, 2] - e[2]
    front = co[:, 1] < c["J"]["Head"][0][1] - 0.035
    return (c["dom"] == "Head") & (z < top) & (z > bottom) & front & (np.abs(co[:, 0]) < 0.075) & (c["grp"] == "body")


def brows(c):
    co = c["co"]
    out = np.zeros(len(co), dtype=bool)
    for g in ("helper-l-eye", "helper-r-eye"):
        e = co[c["grp"] == g].mean(axis=0)
        out |= (np.abs(co[:, 0] - e[0]) < 0.028) & (co[:, 2] - e[2] > 0.013) & (co[:, 2] - e[2] < 0.027) & (co[:, 1] < e[1] + 0.012)
    return out & (c["dom"] == "Head") & (c["grp"] == "body")


def lips(c):
    e = eye(c)
    co = c["co"]
    z = co[:, 2] - e[2]
    return (c["dom"] == "Head") & (np.abs(co[:, 0]) < 0.022) & (z < -0.062) & (z > -0.082) & (co[:, 1] < c["J"]["Head"][0][1] - 0.07) & (c["grp"] == "body")


def scalp(c, hairline=0.045, back=0.0):
    """Vlasy na těle (pod čepicí helper-hair): nad linií čela a za ušima."""
    e = eye(c)
    co = c["co"]
    z = co[:, 2] - e[2]
    behind = co[:, 1] > c["J"]["Head"][0][1] + back
    return (c["dom"] == "Head") & ((z > hairline) | (behind & (z > -0.03))) & (c["grp"] == "body")
