"""Skládání póz: mocap (delty od T-pózy) + zrcadlení + natočení + aditivní rotace + IK dvou článků.

Bez bpy: pracuje s maticemi 3×3 (numpy). Data T-pózy dodá rig.Retarget (A, hlavy, ocasy, rodiče).
Konvence: armaturní prostor = svět (armatura bez rotace). Osa kosti = lokální Y (Blender).
Natočení postavy: útok míří na `face_dir` = (cos θ, -sin θ, 0), θ ~ 20° ke kameře (kamera je v -Y).
"""
import math
import os

import numpy as np

from bvh import Bvh

S_MIR = np.diag([-1.0, 1.0, 1.0])  # zrcadlení v těle T-pózy (T-póza hledí k -Y, levá strana je +X)
CMU = os.environ.get("CMU_DATA", "/home/claude/cache/cmu/data")
ALIAS = {"LeftHandIndex1": "LeftHandFinger1", "RightHandIndex1": "RightHandFinger1"}
LEGS = {"L": ("LeftUpLeg", "LeftLeg", "LeftFoot"), "R": ("RightUpLeg", "RightLeg", "RightFoot")}
ARMS = {"L": ("LeftArm", "LeftForeArm", "LeftHand"), "R": ("RightArm", "RightForeArm", "RightHand")}


def mirror_name(n):
    for a, b in (("Left", "Right"), ("LHip", "RHip"), ("LThumb", "RThumb")):
        if n.startswith(a):
            return b + n[len(a):]
        if n.startswith(b):
            return a + n[len(b):]
    return n


def rot_axis(axis, deg):
    a = np.asarray(axis, dtype=np.float64)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)


def rot_between(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    c = float(np.clip(a @ b, -1.0, 1.0))
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    if s < 1e-9:
        if c > 0:
            return np.eye(3)
        perp = np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0])
        return rot_axis(perp, 180.0)
    return rot_axis(axis / s, math.degrees(math.atan2(s, c)))


class Clip:
    _cache = {}

    def __init__(self, name):
        self.b = Bvh(os.path.join(CMU, name + ".bvh"))
        self.ref_rots, self.ref_root = self.b.world(0)

    @classmethod
    def get(cls, name):
        if name not in cls._cache:
            cls._cache[name] = cls(name)
        return cls._cache[name]

    @property
    def n(self):
        return self.b.data.shape[0]

    def pose(self, f, mirror=False):
        f = int(round(min(max(f, 1), self.n - 1)))
        rots, root = self.b.world(f)
        d = {ALIAS.get(n, n): rots[k] @ self.ref_rots[k].T for n, k in self.b.index.items()}
        rd = root - self.ref_root
        if mirror:
            d = {mirror_name(n): S_MIR @ r @ S_MIR for n, r in d.items()}
            rd = rd * np.array([-1.0, 1.0, 1.0])
        return d, rd

    def joint(self, f, name, mirror=False):
        p = self.b.positions(int(round(min(max(f, 1), self.n - 1))))
        if mirror:
            name = mirror_name(name)
            q = p[self.b.index[name]].copy()
            q[0] = -q[0]
            return q
        return p[self.b.index[name]]


class Body:
    """Data T-pózy cílové kostry a FK/IK nad nimi (bez bpy)."""

    def __init__(self, order, parent, A, head_t, tail_t, ground_z):
        self.order, self.parent = order, parent
        self.A = {k: np.array(v) for k, v in A.items()}
        self.head_t = {k: np.array(v) for k, v in head_t.items()}
        self.tail_t = {k: np.array(v) for k, v in tail_t.items()}
        self.ground_z = ground_z  # posun armatury nahoru (nohy na z = 0)
        self.off, self.tail_loc = {}, {}
        for b in order:
            p = parent[b]
            if p:
                self.off[b] = self.A[p].T @ (self.head_t[b] - self.head_t[p])
            self.tail_loc[b] = self.A[b].T @ (self.tail_t[b] - self.head_t[b])
        self.root = order[0]
        self.hip_height = self.head_t[self.root][2] + ground_z

    def fk(self, M, root_t):
        """Hlavy a ocasy kostí ve světě (z nad zemí) pro orientace M a posun kořene."""
        head, tail = {}, {}
        for b in self.order:
            p = self.parent[b]
            head[b] = (self.head_t[b] + root_t) if p is None else head[p] + M[p] @ self.off[b]
            tail[b] = head[b] + M[b] @ self.tail_loc[b]
        for b in head:
            head[b] = head[b] + np.array([0, 0, self.ground_z])
            tail[b] = tail[b] + np.array([0, 0, self.ground_z])
        return head, tail

    def compose(self, deltas, root_delta, yaw_deg=0.0, scale=1.0, add=None):
        """Orientace kostí z delt mocapu + aditivní světové rotace (dědí se na potomky)."""
        Y = rot_axis([0, 0, 1], yaw_deg)
        add = add or {}
        M, cum = {}, {}
        for b in self.order:
            p = self.parent[b]
            cum[b] = (cum[p] if p else np.eye(3)) @ add.get(b, np.eye(3))
            if b in deltas:
                base = Y @ deltas[b] @ self.A[b]
            elif p is not None:  # bez dat: drží T-pózu vůči rodiči (už s aditivy rodiče)
                M[b] = add.get(b, np.eye(3)) @ M[p] @ self.A[p].T @ self.A[b]
                continue
            else:
                base = Y @ self.A[b]
            M[b] = cum[b] @ base
        root_t = Y @ np.asarray(root_delta, dtype=np.float64) * scale
        return M, root_t

    def ik2(self, M, root_t, chain, target, pole, keep_end_world=True):
        """IK dvou článků (stehno-holeň-kotník / paže-předloktí-zápěstí) na cíl ve světě."""
        a, b, c = chain
        head, _ = self.fk(M, root_t)
        H, K, E = head[a], head[b], head[c]
        l1, l2 = np.linalg.norm(K - H), np.linalg.norm(E - K)
        T = np.asarray(target, dtype=np.float64)
        d = T - H
        dist = float(np.clip(np.linalg.norm(d), abs(l1 - l2) + 1e-4, l1 + l2 - 1e-4))
        u = d / (np.linalg.norm(d) + 1e-12)
        v = np.asarray(pole, dtype=np.float64) - (np.asarray(pole) @ u) * u
        if np.linalg.norm(v) < 1e-6:
            v = (K - H) - ((K - H) @ u) * u
        v = v / (np.linalg.norm(v) + 1e-12)
        cos_a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
        alpha = math.acos(float(np.clip(cos_a, -1, 1)))
        K2 = H + l1 * (math.cos(alpha) * u + math.sin(alpha) * v)
        T2 = H + u * dist
        R1 = rot_between(K - H, K2 - H)
        R2 = rot_between(R1 @ (E - K), T2 - K2)
        end_world = M[c].copy()
        M[a] = R1 @ M[a]
        M[b] = R2 @ R1 @ M[b]
        M[c] = end_world if keep_end_world else R2 @ R1 @ M[c]
        return M


def face_frame(theta_deg=20.0):
    """Osy postavy ve světě: vpřed (útok), vlevo, nahoru."""
    t = math.radians(theta_deg)
    f = np.array([math.cos(t), -math.sin(t), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    return f, np.cross(up, f), up


def attack_yaw(clip, f, mode, mirror=False, theta_deg=20.0):
    """Natočení (°), aby směr útoku klipu mířil na face_dir. mode: feet | hips | limb:<Kost>."""
    if mode.startswith("limb:"):
        d = clip.joint(f, mode[5:], mirror) - clip.joint(f, "Hips", mirror)
    elif mode == "feet":
        lf, rf = clip.joint(f, "LeftFoot", mirror), clip.joint(f, "RightFoot", mirror)
        d = lf - rf  # pravák: levá noha vpředu
    else:
        d, _ = clip.pose(f, mirror)
        d = d["Hips"] @ np.array([0.0, -1.0, 0.0])
    cur = math.degrees(math.atan2(d[1], d[0]))
    return -theta_deg - cur
