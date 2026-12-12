"""Póza bojovníka pro každý sprite animace – bez bpy, sdílí ji render.py (Cycles) i preview.py (rychlý náhled).

Zdroj animace (movelib.ANIMS): úsek mocapu (t0, t1), vrchol úderu (peak), statická póza (frame) nebo výslovný
seznam snímků (frames: přesně tyto snímky mocapu, jeden na sprite). Volby:
  blend_in / blend_out: kolik spritů na začátku / na konci přechází ze / do střehu (GUARD) – plynulé napojení,
  airborne: tělo se nepřitahuje k zemi v každém snímku (skoky, točený kop ve vzduchu), jen nesmí pod ni,
  lift: násobek svislého pohybu pánve z mocapu (0,5 = poloviční výskok).
"""
import math

import numpy as np

import animlib as al

GUARD = dict(clip="014/14_01", frame=1180)  # boxerský střeh (shodný se stance)
GUARD_FACE = "feet"


def window(clip, kind, side, f, mirror):
    """Začátek a konec úderu kolem vrcholu: návrat ruky ke tělu / nohy na zem."""
    s = "Left" if side == "L" else "Right"
    if kind == "kick":
        z = lambda i: clip.joint(i, s + "Foot", mirror)[2]  # noqa: E731
        floor = min(z(f - 150), z(f + 150))
        thr = floor + 0.15 * (z(f) - floor)
    else:  # natažení paže: vzdálenost zápěstí od ramene
        z = lambda i: np.linalg.norm(clip.joint(i, s + "Hand", mirror) - clip.joint(i, s + "Arm", mirror))  # noqa: E731
        floor = min(z(i) for i in range(max(1, f - 40), min(clip.n - 1, f + 41), 4))
        thr = floor + 0.25 * (z(f) - floor)
    a = f
    while a > f - 160 and z(a) > thr:
        a -= 2
    b = f
    while b < f + 200 and z(b) > thr:
        b += 2
    return max(1, a - 6), min(clip.n - 1, b + 10)


def sample_times(anim, clip):
    """Snímky zdroje pro n spritů (bez spritů přechodu do střehu). U vrcholu úderu je jeden sprite přesně ve vrcholu."""
    src = anim["src"]
    n = anim["n"] - anim.get("blend_out", 0) - anim.get("blend_in", 0)
    if "frames" in src:
        assert len(src["frames"]) == n, f"{anim['name']}: {len(src['frames'])} snímků mocapu, čekáno {n}"
        return list(src["frames"]), src.get("peak_at")
    if "frame" in src:
        return [src["frame"]] * n, None
    if "peak" in src:
        kind, side, f = src["peak"]
        t0, t1 = window(clip, kind, side, f, anim.get("mirror", False))
        k = min(n - 2, max(1, round((f - t0) / (t1 - t0) * (n - 1))))
        pre = [t0 + (f - t0) * i / k for i in range(k)]
        post = [f + (t1 - f) * i / (n - 1 - k) for i in range(n - k)]
        return pre + post, f
    t0, t1 = src["t0"], src["t1"]
    if anim.get("loop"):
        return [t0 + (t1 - t0) * i / n for i in range(n)], None
    return [t0 + (t1 - t0) * i / (n - 1) for i in range(n)], None


def ground_shift(body, M, root_t, rest_sole):
    head, tail = body.fk(M, root_t)
    lows = [head["LeftFoot"][2] - rest_sole, head["RightFoot"][2] - rest_sole,
            tail["LeftToeBase"][2] - 0.012, tail["RightToeBase"][2] - 0.012]
    for b in ("Head", "Spine1", "LowerBack", "Hips", "LeftHand", "RightHand", "LeftForeArm", "RightForeArm", "LeftLeg", "RightLeg"):
        lows.append(head[b][2] - 0.07)
    return -min(lows)


def layer_to_pose(body, deltas, rd, yaw, scale, lay, axes, base_ankles, chains):
    F, L, U = axes
    ax = {"fwd": F, "left": L, "up": U}

    def rot(spec):
        """(osa, stupně) nebo seznam takových dvojic (skládají se v pořadí); osa je jméno nebo vektor."""
        if isinstance(spec, list):
            R = np.eye(3)
            for s in spec:
                R = rot(s) @ R
            return R
        a, deg = spec
        return al.rot_axis(ax[a] if isinstance(a, str) else np.asarray(a, float), deg)
    add = {b: rot(s) for b, s in lay.get("add", {}).items()}
    M, root_t = body.compose(deltas, rd, yaw, scale, add)
    dx, dz = lay.get("root", (0.0, 0.0))
    root_t = root_t + F * dx + U * dz
    if lay.get("plant"):
        only = lay.get("plant_only")
        for side, chain in al.LEGS.items():
            if only and side != only:
                continue
            M = body.ik2(M, root_t, chain, base_ankles[side], F + U * 0.1, keep_end_world=True)
    for item in lay.get("ik", []):
        name, target, pole = item[:3]
        if callable(target):  # cíl vůči aktuální póze (po kořeni, naklonění a dřívějších IK)
            target = target(body.fk(M, root_t)[0])
        keep = item[3] if len(item) > 3 else name.startswith("leg")  # False: chodidlo se otáčí s nohou (piruetа)
        M = body.ik2(M, root_t, chains[name], target, pole, keep_end_world=keep)
    return M, root_t


def _quat(m):
    """Matice 3×3 → kvaternion (w, x, y, z)."""
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s]
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def _mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp_m(a, b, w):
    """Plynulý přechod mezi dvěma orientacemi (sférická interpolace kvaternionů)."""
    qa, qb = _quat(a), _quat(b)
    d = float(qa @ qb)
    if d < 0:
        qb, d = -qb, -d
    if d > 0.9995:
        q = qa + (qb - qa) * w
    else:
        th = math.acos(d)
        q = (math.sin((1 - w) * th) * qa + math.sin(w * th) * qb) / math.sin(th)
    return _mat(q / np.linalg.norm(q))


class Plan:
    """Vše, co animace potřebuje pro výpočet pózy kteréhokoli spritu."""

    def __init__(self, anim, body, axes, theta, southpaw, chains, rest_sole):
        self.anim, self.body, self.axes, self.chains, self.rest_sole = anim, body, axes, chains, rest_sole
        self.clip = al.Clip.get(anim["src"]["clip"])
        self.mirror = anim.get("mirror", anim["src"]["clip"] in southpaw)
        self.times, peak = sample_times(anim, self.clip)
        self.peak = peak
        ref = anim["src"].get("face_at", peak or self.times[len(self.times) // 2])
        self.yaw = al.attack_yaw(self.clip, ref, anim.get("face", "hips"), self.mirror, theta)
        self.scale = body.hip_height / self.clip.ref_root[2]
        d0, rd0 = self.clip.pose(self.times[0], self.mirror)
        Mb, rtb = body.compose(d0, rd0 * np.array([0, 0, 1.0]), self.yaw, self.scale)
        self.hb, _ = body.fk(Mb, rtb)
        F, L, U = axes
        self.ctx = {"head": self.hb["Head"], "hips": self.hb["Hips"], "F": F, "L": L, "U": U}
        self.bi, self.bo = anim.get("blend_in", 0), anim.get("blend_out", 0)
        if self.bi or self.bo:
            g = al.Clip.get(GUARD["clip"])
            gm = GUARD["clip"] in southpaw
            gyaw = al.attack_yaw(g, GUARD["frame"], GUARD_FACE, gm, theta)
            dg, rdg = g.pose(GUARD["frame"], gm)
            rdg = rdg.copy()
            rdg[0] = rdg[1] = 0.0
            Mg, rtg = body.compose(dg, rdg, gyaw, body.hip_height / g.ref_root[2])
            self.guard = (Mg, rtg + axes[2] * ground_shift(body, Mg, rtg, rest_sole))
        self.ground0 = None

    @property
    def n(self):
        return self.anim["n"]

    def source_frame(self, k):
        """Snímek mocapu pro sprite k (sprity přechodu drží krajní snímek)."""
        j = min(max(k - self.bi, 0), len(self.times) - 1)
        return self.times[j]

    def blend_weight(self, k):
        """Váha střehu: 1 = čistý střeh (krajní sprity přechodu), 0 = mocap."""
        if k < self.bi:
            return 1.0 - k / self.bi
        e = self.n - self.bo
        if self.bo and k >= e:
            return (k - e + 1) / self.bo
        return 0.0

    def pose(self, k):
        """(M, root_t, fwd) pro sprite k: orientace kostí ve světě, posun kořene, posun vpřed (m)."""
        anim, body = self.anim, self.body
        F, L, U = self.axes
        f = self.source_frame(k)
        d, rd = self.clip.pose(f, self.mirror)
        rd_y = al.rot_axis([0, 0, 1], self.yaw) @ rd * self.scale
        fwd = float(rd_y @ F)
        rdm = rd.copy()
        rdm[0] = rdm[1] = 0.0
        if anim["mode"] == "air":
            rdm[2] = 0.0
        elif "lift" in anim:
            r0 = self.clip.pose(self.times[0], self.mirror)[1][2]
            rdm[2] = r0 + (rdm[2] - r0) * anim["lift"]
        u = (k - self.bi) / max(1, len(self.times) - (0 if anim.get("loop") else 1))
        lay = {}
        if anim.get("proc"):
            # klouby aktuální pózy mocapu (bez vrstev): procedura míří relativně k tělu, které se hýbe
            cur, _ = body.fk(*body.compose(d, rdm, self.yaw, self.scale))
            lay = anim["proc"](min(max(u, 0.0), 1.0), dict(self.ctx, cur=cur))
        base_ank = {"L": self.hb["LeftFoot"], "R": self.hb["RightFoot"]}
        if lay.get("plant") and not anim.get("proc_keep_src", False):
            ha, _ = body.fk(*body.compose(d, rdm, self.yaw, self.scale))
            base_ank = {"L": ha["LeftFoot"], "R": ha["RightFoot"]} if "frame" not in anim["src"] else base_ank
        M, root_t = layer_to_pose(body, d, rdm, self.yaw, self.scale, lay, self.axes, base_ank, self.chains)
        if anim["mode"] == "ground":
            g = ground_shift(body, M, root_t, self.rest_sole)
            if anim.get("airborne"):
                if self.ground0 is None and k > 0:
                    self.pose(0)  # výška stoje z prvního spritu
                if self.ground0 is None:
                    self.ground0 = g
                g = max(self.ground0, g)  # ve vzduchu zůstane, pod zem nesmí
            root_t = root_t + U * g
        w = self.blend_weight(k)
        if w > 0:
            Mg, rtg = self.guard
            M = {b: slerp_m(M[b], Mg[b], w) for b in M}
            root_t = root_t + (rtg - root_t) * w
            fwd *= 1 - w
        return M, root_t, fwd
