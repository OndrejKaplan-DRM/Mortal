"""Knihovna animací bojovníka v0: odkud je každý pohyb (mocap CMU) a jaké procedurální vrstvy má.

Každá animace: name, n (počet spritů), loop, mode ('ground' = nohy na zemi, 'air' = pánev ve výšce stoje),
src: dict(clip, t0, t1) úsek mocapu (snímky 120 Hz) nebo dict(clip, frame) statická základna,
mirror, face (feet | hips | limb:<Kost>), proc: funkce (u, ctx) -> vrstvy, speed (přehrávání vůči mocapu).
Vrstvy: add {kost: (osa, stupně)} v osách postavy (fwd, left, up), root (dx_fwd, dz) v m,
ik [(řetěz 'legL'|'legR'|'armL'|'armR', cíl ve světě, pól)], plant (bool: nohy drží polohu základny).
"""
import math

GUARD = dict(clip="014/14_01", frame=1180)  # boxerský střeh pro procedurální pohyby
FLIP = [142, 146, 150, 154, 158, 162, 166, 170, 174, 178]  # let salta vzad v CMU 87_03 (odraz 142, dopad 178)
SOUTHPAW = {"014/14_01", "014/14_02", "014/14_03"}  # boxer v CMU 14 je levák: zrcadlí se na praváka


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def crouch(u, ctx, depth=0.36, lean=14):
    """Podřep o depth m, mírný předklon, chodidla na místě."""
    return dict(root=(0.0, -depth * u), add={"LowerBack": ("left", lean * u), "Neck": ("left", -lean * 0.6 * u)}, plant=True)


def guard_arms(ctx, low=False):
    """Pěsti před bradou (nebo před hrudníkem v podřepu)."""
    head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    base = head - U * (0.32 if low else 0.12)
    return [("armL", base + F * 0.30 + L * 0.06, -U + F * 0.2), ("armR", base + F * 0.20 - L * 0.05, -U - F * 0.3)]


def block_proc(low):
    def f(u, ctx):
        k = ease(min(1.0, u * 1.6))
        head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
        lay = crouch(1.0, ctx) if low else dict(add={}, plant=True)
        lift = -0.30 if low else 0.0
        tgtL = head + F * (0.20 + 0.06 * k) + L * 0.03 + U * (0.04 + lift)
        tgtR = head + F * (0.24 + 0.06 * k) - L * 0.03 + U * (-0.02 + lift)
        lay["ik"] = [("armL", tgtL, -U + F * 0.5), ("armR", tgtR, -U + F * 0.5)]
        lay["add"] = dict(lay.get("add", {}), Neck=("left", 10 * k))
        return lay
    return f


def hit_proc(kind):
    def f(u, ctx):
        k = math.sin(min(1.0, u * 1.25) * math.pi)  # tam a zpět
        if kind == "high":
            add = {"Neck": ("left", -28 * k), "Spine1": ("left", -12 * k), "LeftArm": ("left", -20 * k), "RightArm": ("left", -25 * k)}
            return dict(add=add, root=(-0.06 * k, 0.0), plant=True)
        if kind == "mid":
            add = {"Spine": ("left", 26 * k), "Neck": ("left", 14 * k), "LeftArm": ("left", 18 * k), "RightArm": ("left", 22 * k)}
            return dict(add=add, root=(-0.05 * k, -0.04 * k), plant=True)
        lay = crouch(1.0, ctx)
        lay["add"].update({"Neck": ("left", -24 * k), "Spine1": ("left", -10 * k)})
        lay["root"] = (-0.04 * k, lay["root"][1])
        return lay
    return f


def track(keys, u):
    """Hladká dráha přes klíčové hodnoty [(u, (a, b, c)), ...]: Catmull-Rom mezi klíči (oblouky místo zlomů)."""
    us = [k[0] for k in keys]
    vs = [tuple(k[1]) for k in keys]
    u = min(max(u, us[0]), us[-1])
    i = max(0, min(len(us) - 2, next((j for j in range(len(us) - 1) if us[j + 1] >= u), len(us) - 2)))
    t = (u - us[i]) / max(1e-9, us[i + 1] - us[i])
    p0, p1, p2, p3 = vs[max(0, i - 1)], vs[i], vs[i + 1], vs[min(len(vs) - 1, i + 2)]
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def at(ctx, joint, off):
    """Bod v ose postavy (vpřed, vlevo, nahoru) od kloubu aktuální pózy."""
    F, L, U = ctx["F"], ctx["L"], ctx["U"]
    return ctx["cur"][joint] + F * off[0] + L * off[1] + U * off[2]


# spodní hák: pěst od boku těsně podél těla vzhůru před bradu a nad hlavu, loket ohnutý, ramena se protočí;
# tělo (podřep → výskok) je z mocapu skoku, takže váha a odraz jsou skutečné
UPPERCUT_FIST = [(0.0, (0.02, -0.06, -0.50)), (0.25, (-0.04, -0.04, -0.56)), (0.45, (0.18, 0.04, -0.36)),
                 (0.62, (0.30, 0.10, -0.06)), (0.80, (0.30, 0.10, 0.26)), (1.0, (0.22, 0.08, 0.40))]
UPPERCUT_TWIST = [(0.0, (-18, 0, 0)), (0.3, (-24, 0, 0)), (0.6, (14, 0, 0)), (0.85, (28, 0, 0)), (1.0, (22, 0, 0))]


def uppercut_arm(u, ctx):
    F, L, U = ctx["F"], ctx["L"], ctx["U"]
    fist = at(ctx, "RightArm", track(UPPERCUT_FIST, u))
    twist = track(UPPERCUT_TWIST, u)[0]
    lean = 10 * (1 - u) - 6 * u
    guard = at(ctx, "LeftArm", (0.26, -0.06, 0.02))
    return dict(add={"Spine1": ("up", twist), "LowerBack": ("left", lean), "Neck": ("left", -lean * 0.8)},
                ik=[("armR", fist, -U * 0.7 - F * 0.2 - L * 0.5), ("armL", guard, -U - F * 0.3)])


# podmet: zadní noha opíše nízký oblouk zezadu přes bližší bok dopředu, pánev se pootočí do kopu, přední noha nese,
# levá ruka se opře o zem, trup v předklonu, pravá ruka vzad pro rovnováhu; konec v podřepu
SWEEP_FOOT = [(0.0, (-0.25, -0.12, 0.0)), (0.18, (-0.72, -0.38, 0.07)), (0.38, (-0.36, -0.84, 0.07)),
              (0.55, (0.30, -0.82, 0.07)), (0.70, (0.86, -0.26, 0.08)), (0.85, (0.52, -0.16, 0.05)), (1.0, (0.08, -0.2, 0.0))]
SWEEP_BODY = [(0.0, (0, 0, 0, 0)), (0.18, (-0.46, -16, 30, -12)), (0.55, (-0.50, 24, 36, -6)), (0.72, (-0.50, 48, 34, 0)),
              (0.88, (-0.46, 30, 28, 0)), (1.0, (-0.34, 8, 18, 0))]  # (pánev dolů m, otočení pánve °, předklon °, náklon °)


def sweep_keyed(u, ctx):
    F, L, U = ctx["F"], ctx["L"], ctx["U"]
    floor = ctx["hips"] - U * ctx["hips"][2]  # průmět pánve na zem
    dz, yaw, lean, roll = track(SWEEP_BODY, u)
    fx, fl, fu = track(SWEEP_FOOT, u)
    foot = floor + F * fx + L * fl + U * (fu + 0.09)
    hand = floor + F * 0.42 + L * 0.22 + U * 0.08
    back = floor - F * 0.30 - L * 0.42 + U * 0.62  # pravá ruka vzad a do strany ve výšce ramene v podřepu
    c = ctx["cur"]
    if u < 0.5:  # ze střehu ve stoje do opory
        k, restL, restR = min(1.0, u / 0.18), c["LeftHand"], c["RightHand"]
    else:  # z opory do střehu v podřepu
        k = min(1.0, (1.0 - u) / 0.15)
        (_, restL, _), (_, restR, _) = guard_arms(ctx, low=True)
    handL = restL + (hand - restL) * k
    handR = restR + (back - restR) * k
    return dict(root=(0.0, dz), add={"Hips": ("up", yaw), "LowerBack": ("left", lean), "Spine1": ("fwd", roll)},
                plant=True, plant_only="L", ik=[("legR", foot, U + F * 0.3), ("armL", handL, -U + F * 0.4), ("armR", handR, -U - F)])


def raise_hips(dz):
    """Pánev výš o dz m, kotníky zůstanou, kde byly v mocapu (z dřepu na zemi udělá bojový podřep)."""
    def f(u, ctx):
        c, F = ctx["cur"], ctx["F"]
        return dict(root=(0.0, dz), ik=[("legL", c["LeftFoot"], F), ("legR", c["RightFoot"], F)])
    return f


def uppercut_proc(u, ctx):
    head, hips, F, L, U = ctx["head"], ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    if u < 0.35:  # nádech do podřepu, pěst u boku
        k = ease(u / 0.35)
        lay = crouch(k, ctx, depth=0.40)
        lay["ik"] = [("armR", hips + F * 0.05 - L * 0.22 + U * 0.05 * (1 - k), -U - F), guard_arms(ctx, low=True)[0]]
        return lay
    k = ease(min(1.0, (u - 0.35) / 0.4))
    depth = 0.40 * (1 - k) - 0.06 * k  # vystřelí až na špičky
    p0 = hips + F * 0.05 - L * 0.22
    p1 = head + F * 0.32 + U * 0.02
    p2 = head + F * 0.18 + U * 0.42
    tgt = p0 + (p1 - p0) * min(1, k * 1.7) if k < 0.6 else p1 + (p2 - p1) * ((k - 0.6) / 0.4)
    add = {"LowerBack": ("left", 14 * (1 - k) - 8 * k), "Spine1": ("up", 25 * k), "Neck": ("left", -6 * k)}
    return dict(root=(0.06 * k, -depth), add=add, plant=True, ik=[("armR", tgt, -F - U * 0.3), guard_arms(ctx)[0]])


def sweep_proc(u, ctx):
    hips, F, L, U = ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u / 0.25))
    spin = 300 * ease(min(1.0, max(0.0, (u - 0.2) / 0.6)))
    lay = crouch(k, ctx, depth=0.55, lean=28)
    lay["add"]["Hips"] = ("up", -spin)
    leg = hips + F * 0.95 - U * 0.95 + L * 0.1
    lay["ik"] = [("legR", leg, F)]
    lay["plant_only"] = "L"
    return lay


def crouch_attack(kind):
    def f(u, ctx):
        k = math.sin(min(1.0, u * 1.15) * math.pi)
        hips, F, L, U = ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
        lay = crouch(1.0, ctx)
        if kind == "punch":
            lay["ik"] = [("armR", hips + F * (0.25 + 0.45 * k) + U * 0.10 - L * 0.08, -U - F * 0.2), guard_arms(ctx, low=True)[0]]
        else:
            lay["ik"] = [("legL", hips + F * (0.35 + 0.55 * k) - U * (0.60 + 0.05 * k), F)] + guard_arms(ctx, low=True)
            lay["plant_only"] = "R"
        return lay
    return f


def flip_proc(direction):
    def f(u, ctx):
        hips, F, L, U = ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
        rot = 360 * u * (1 if direction > 0 else -1)
        tuck = math.sin(min(1.0, u * 1.1) * math.pi)
        ik = [("legL", hips + F * 0.25 - U * (0.65 - 0.35 * tuck) + L * 0.08, F),
              ("legR", hips + F * 0.22 - U * (0.65 - 0.35 * tuck) - L * 0.08, F),
              ("armL", hips + F * 0.38 + U * (0.15 + 0.15 * (1 - tuck)), -U),
              ("armR", hips + F * 0.36 + U * (0.12 + 0.15 * (1 - tuck)), -U)]
        return dict(add={"Hips": ("left", rot), "LowerBack": ("left", 22 * tuck)}, ik=ik, plant=False)
    return f


def jump_attack(kind):
    def f(u, ctx):
        hips, head, F, L, U = ctx["hips"], ctx["head"], ctx["F"], ctx["L"], ctx["U"]
        k = ease(min(1.0, u * 1.8))
        tuck = [("legL", hips + F * 0.18 - U * 0.42, F), ("legR", hips - F * 0.05 - U * 0.55, F)]
        if kind == "punch":
            return dict(add={"Spine1": ("up", 18 * k)}, ik=tuck + [("armR", head + F * (0.25 + 0.42 * k) - U * 0.08, -U - F * 0.3)])
        return dict(add={"LowerBack": ("left", -12 * k)},
                    ik=[("legL", hips + F * 0.25 - U * 0.42, F), ("legR", hips + F * (0.30 + 0.55 * k) - U * (0.45 - 0.15 * k), U)] + guard_arms(ctx))
    return f


def dizzy_proc(u, ctx):
    s = math.sin(u * 2 * math.pi)
    c = math.cos(u * 2 * math.pi)
    hips, F, L, U = ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    ik = [("armL", hips + F * 0.12 + L * 0.28 - U * 0.05, -F), ("armR", hips + F * 0.10 - L * 0.28 - U * 0.08, -F)]
    return dict(add={"LowerBack": ("fwd", 7 * s), "Spine1": ("left", 6 + 4 * c), "Neck": ("fwd", -12 * s), "Head": ("left", 10 + 6 * c)},
                root=(0.02 * c, -0.03), ik=ik, plant=True)


def victory_proc(u, ctx):
    head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(min(1.0, u * 1.6))
    pump = 0.05 * math.sin(u * 4 * math.pi) * k
    ik = [("armR", head + U * (0.15 + 0.35 * k + pump) + F * 0.12 - L * 0.12, -F),
          ("armL", head - U * (0.25 * (1 - k)) + F * 0.25 + L * 0.10, -U)]
    return dict(add={"Spine1": ("left", -8 * k), "Neck": ("left", -10 * k)}, root=(0, 0.03 * k), ik=ik, plant=True)


def throw_proc(u, ctx):
    head, hips, F, L, U = ctx["head"], ctx["hips"], ctx["F"], ctx["L"], ctx["U"]
    grab = ease(min(1.0, u / 0.3))
    turn = ease(max(0.0, (u - 0.3) / 0.6))
    ik = [("armL", head + F * (0.25 + 0.35 * grab) - U * 0.15, -U), ("armR", head + F * (0.25 + 0.33 * grab) - U * 0.05, -U)]
    return dict(add={"Hips": ("up", 160 * turn), "LowerBack": ("left", 20 * turn)}, root=(0, -0.10 * turn), ik=ik, plant=True)


def launched_proc(u, ctx):
    """Oběť spodního háku: letí vzad, tělo se přetáčí."""
    hips, F, U = ctx["hips"], ctx["F"], ctx["U"]
    k = ease(u)
    ik = [("legL", hips + F * 0.35 - U * 0.55, F), ("legR", hips + F * 0.15 - U * 0.75, F)]
    return dict(add={"Hips": ("left", -150 * k), "Neck": ("left", -25)}, ik=ik, plant=False)


ANIMS = [
    # postoj a pohyb
    dict(name="stance", n=8, loop=True, mode="ground", src=dict(clip="014/14_01", t0=1150, t1=1250), face="feet"),
    # chůze: smyčky boxerského přísunu vybrané podle švu (pozice kloubů na začátku a konci < 7 cm) a stálé rychlosti;
    # do 2026-12-10 byly úseky prohozené (walkF šel 0,53 m dozadu)
    dict(name="walkF", n=8, loop=True, mode="ground", src=dict(clip="014/14_02", t0=2667, t1=2731), face="feet", rootmotion=True),
    dict(name="walkB", n=8, loop=True, mode="ground", src=dict(clip="014/14_01", t0=3901, t1=4007), face="feet", rootmotion=True),
    dict(name="run", n=8, loop=True, mode="ground", src=dict(clip="127/127_03", t0=241, t1=313), face="hips", rootmotion=True),
    dict(name="crouch", n=4, mode="ground", src=GUARD, face="feet", proc=lambda u, c: dict(crouch(ease(u), c), ik=guard_arms(c, low=u > 0.5))),
    dict(name="block", n=4, mode="ground", src=GUARD, face="feet", proc=block_proc(False)),
    dict(name="crouchBlock", n=3, mode="ground", src=GUARD, face="feet", proc=block_proc(True)),
    # skoky
    dict(name="jump", n=10, mode="air", src=dict(clip="118/118_01", t0=398, t1=462), face="hips"),
    # salto vzad ze skutečného salta (CMU 87_03, jen let), salto vpřed = totéž pozpátku (rotace vpřed, skrčení symetrické)
    dict(name="flipF", n=10, mode="air", src=dict(clip="087/87_03", frames=FLIP[::-1], face_at=130), face="hips"),
    dict(name="flipB", n=10, mode="air", src=dict(clip="087/87_03", frames=FLIP, face_at=130), face="hips"),
    dict(name="jumpPunch", n=4, mode="air", src=dict(clip="118/118_01", frame=442), face="hips", proc=jump_attack("punch")),
    dict(name="jumpKick", n=4, mode="air", src=dict(clip="118/118_01", frame=442), face="hips", proc=jump_attack("kick")),
    # údery
    dict(name="LP", n=5, mode="ground", src=dict(clip="014/14_01", peak=("punch", "L", 1037)), face="limb:LeftHand"),
    dict(name="LP2", n=5, mode="ground", src=dict(clip="014/14_01", peak=("punch", "L", 965)), face="limb:LeftHand"),
    dict(name="HP", n=6, mode="ground", src=dict(clip="014/14_01", peak=("punch", "R", 289)), face="limb:RightHand"),
    dict(name="HP2", n=6, mode="ground", src=dict(clip="014/14_01", peak=("punch", "R", 609)), face="limb:RightHand"),
    dict(name="LK", n=7, mode="ground", src=dict(clip="135/135_04", peak=("kick", "R", 377)), face="limb:RightFoot", mirror=False),
    dict(name="HK", n=8, mode="ground", src=dict(clip="135/135_11", peak=("kick", "R", 349)), face="limb:RightFoot"),
    # otočka s vysokým kopem: točený kop z akrobata (CMU 88_06), výskok zmenšený, dopad na ruce vynechaný → přechod do střehu
    dict(name="roundhouse", n=11, mode="ground", src=dict(clip="088/88_06", frames=[41, 49, 55, 59, 63, 67, 71, 77], face_at=67),
         face="limb:RightFoot", airborne=True, blend_in=1, blend_out=2, ticks=[3, 4, 3, 3, 3, 3, 4, 5, 5, 5, 6]),
    dict(name="uppercut", n=9, mode="ground", src=dict(clip="118/118_01", frames=[366, 380, 390, 396, 402, 408, 414], face_at=402),
         face="hips", proc=uppercut_arm, airborne=True, lift=0.35, blend_out=2),
    # podmet: nízké máchnutí nataženou nohou z breakdance (CMU 85_14), z podřepu a zpět do střehu
    dict(name="sweep", n=9, mode="ground", src=GUARD, face="feet", proc=sweep_keyed, ticks=[3, 3, 3, 2, 2, 3, 4, 6, 6]),
    dict(name="crouchPunch", n=4, mode="ground", src=GUARD, face="feet", proc=crouch_attack("punch")),
    dict(name="crouchKick", n=5, mode="ground", src=GUARD, face="feet", proc=crouch_attack("kick")),
    dict(name="knee", n=5, mode="ground", src=dict(clip="135/135_04", t0=340, t1=372), face="limb:RightFoot"),
    dict(name="throw", n=8, mode="ground", src=GUARD, face="feet", proc=throw_proc),
    # zásahy a pády
    dict(name="hitHigh", n=4, mode="ground", src=GUARD, face="feet", proc=hit_proc("high")),
    dict(name="hitMid", n=4, mode="ground", src=GUARD, face="feet", proc=hit_proc("mid")),
    dict(name="hitCrouch", n=3, mode="ground", src=GUARD, face="feet", proc=hit_proc("crouch")),
    dict(name="knockdown", n=8, mode="ground", src=dict(clip="090/90_18", t0=70, t1=140), face="hips", flip=True),
    dict(name="launched", n=6, mode="air", src=dict(clip="090/90_18", frame=128), face="hips", flip=True, proc=launched_proc),
    # vstávání ze zad (CMU 139_18): sed, převal na koleno, vztyk; hra ho přehraje za ~0,4 s
    dict(name="getUp", n=8, mode="ground", src=dict(clip="140/140_08", frames=[181, 241, 301, 361, 421, 481, 541, 601], face_at=641),
         face="hips", ticks=[4, 4, 4, 4, 4, 4, 4, 5]),
    dict(name="dizzy", n=8, loop=True, mode="ground", src=GUARD, face="feet", proc=dizzy_proc),
    dict(name="victory", n=10, mode="ground", src=GUARD, face="feet", proc=victory_proc),
    dict(name="thrown", n=6, mode="air", src=dict(clip="090/90_18", frame=110), face="hips", flip=True, proc=launched_proc),
]


def block_hit_proc(u, ctx):
    lay = block_proc(False)(1.0, ctx)
    k = math.sin(u * math.pi)
    lay["root"] = (-0.05 * k, 0.0)
    lay["add"]["Spine1"] = ("left", -8 * k)
    return lay


def intro_proc(u, ctx):
    """Úvodní póza: ruce zkřížené na prsou, pak do střehu."""
    head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    k = ease(max(0.0, (u - 0.55) / 0.45))
    chest = head - U * 0.38 + F * 0.12
    cross = [("armL", chest - L * 0.10, -U - F), ("armR", chest + L * 0.10 + F * 0.02, -U - F)]
    guard = guard_arms(ctx)
    ik = [(cross[i][0], cross[i][1] * (1 - k) + guard[i][1] * k, cross[i][2]) for i in range(2)]
    return dict(add={"Neck": ("left", -8 * (1 - k)), "Spine1": ("left", -6 * (1 - k))}, ik=ik, plant=True)


def taunt_proc(u, ctx):
    head, F, L, U = ctx["head"], ctx["F"], ctx["L"], ctx["U"]
    beat = abs(math.sin(u * 3 * math.pi))
    chest = head - U * 0.36 + F * 0.16
    ik = [("armR", chest - L * 0.06 + F * 0.10 * beat, -U - F), ("armL", head + U * 0.30 + F * 0.10 + L * 0.12, -F)]
    return dict(add={"Neck": ("left", -14), "Spine1": ("left", -6 * beat)}, ik=ik, plant=True)


ANIMS += [
    dict(name="land", n=2, mode="ground", src=dict(clip="118/118_01", t0=474, t1=492), face="hips"),
    dict(name="blockHit", n=2, mode="ground", src=GUARD, face="feet", proc=block_hit_proc),
    dict(name="intro", n=8, mode="ground", src=GUARD, face="feet", proc=intro_proc),
    dict(name="taunt", n=8, mode="ground", src=GUARD, face="feet", proc=taunt_proc),
]
