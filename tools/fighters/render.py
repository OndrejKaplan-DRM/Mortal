"""Továrna spritů: postaví bojovníka, projde knihovnu animací, vyrenderuje snímky (Cycles) a ID materiálů.

/home/claude/venv-bl/bin/python tools/fighters/render.py attila [--anims stance,HP] [--samples 24] [--scale 2]
Výstup: $RENDER_OUT/<id>/ (výchozí /home/claude/cache/render): <anim>_<k>.png, <anim>_<k>_id.png, meta.json.
Plátno 1× je 320×256 px, kotva (zem pod pánví) v bodě (160, 236), 1 px = PPM metrů.
"""
import argparse
import importlib
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import addon_utils  # noqa: E402  (až po bpy)
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import animlib as al  # noqa: E402
import build  # noqa: E402
import rig  # noqa: E402
from movelib import ANIMS, SOUTHPAW  # noqa: E402

W, H, AX, AY = 320, 256, 160, 236
PPM = 1.906 / 168.0  # Bivoj 1,906 m ≈ 168 px
THETA = 20.0  # natočení k divákovi (°)
CHAINS = {"legL": al.LEGS["L"], "legR": al.LEGS["R"], "armL": al.ARMS["L"], "armR": al.ARMS["R"]}
KEY_JOINTS = ["Head", "Neck", "Spine1", "LowerBack", "Hips", "LeftArm", "LeftForeArm", "LeftHand", "RightArm",
              "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg",
              "RightFoot", "RightToeBase"]


def setup_scene(scale):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = W * PPM
    cam.location = (0.0, -12.0, (AY - H / 2) * PPM)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.clip_end = 40
    sc.camera = cam
    for name, d, energy, color in [("key", (0.42, 0.78, -0.52), 4.0, (1.0, 0.96, 0.9)),
                                   ("fill", (-0.75, 0.55, -0.25), 0.55, (0.8, 0.88, 1.0)),
                                   ("rim", (-0.55, -0.70, -0.45), 3.0, (1.0, 0.94, 0.85))]:
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sc.collection.objects.link(light)
        light.rotation_euler = Vector(d).normalized().to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.color, light.data.angle = energy, color, math.radians(8)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.16, 0.18, 1)
    sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.render_aa = "OFF"
    return sc


def sample_times(anim, clip):
    """Snímky zdroje pro n spritů. U vrcholu úderu je jeden sprite přesně ve vrcholu."""
    src, n = anim["src"], anim["n"]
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


def layer_to_pose(body, deltas, rd, yaw, scale, lay, axes, base_ankles):
    F, L, U = axes
    ax = {"fwd": F, "left": L, "up": U}
    add = {b: al.rot_axis(ax[a], deg) for b, (a, deg) in lay.get("add", {}).items()}
    M, root_t = body.compose(deltas, rd, yaw, scale, add)
    dx, dz = lay.get("root", (0.0, 0.0))
    root_t = root_t + F * dx + U * dz
    if lay.get("plant"):
        only = lay.get("plant_only")
        for side, chain in al.LEGS.items():
            if only and side != only:
                continue
            M = body.ik2(M, root_t, chain, base_ankles[side], F + U * 0.1, keep_end_world=True)
    for name, target, pole in lay.get("ik", []):
        M = body.ik2(M, root_t, CHAINS[name], target, pole, keep_end_world=name.startswith("leg"))
    return M, root_t


def ground_shift(body, M, root_t, rest_sole):
    head, tail = body.fk(M, root_t)
    lows = [head["LeftFoot"][2] - rest_sole, head["RightFoot"][2] - rest_sole,
            tail["LeftToeBase"][2] - 0.012, tail["RightToeBase"][2] - 0.012]
    for b in ("Head", "Spine1", "LowerBack", "Hips", "LeftHand", "RightHand", "LeftForeArm", "RightForeArm", "LeftLeg", "RightLeg"):
        lows.append(head[b][2] - 0.07)
    return -min(lows)


def project(p):
    return [round(AX + p[0] / PPM, 2), round(AY - p[2] / PPM, 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("--anims", default="")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--no-id", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    spec = importlib.import_module("specs." + a.fighter).SPEC
    global W, H, AX, AY
    W, H, AX, AY = spec.get("canvas", (W, H, AX, AY))  # větší plátno pro obra (boss)
    out = os.path.join(os.environ.get("RENDER_OUT", "/home/claude/cache/render"), spec["id"])
    os.makedirs(out, exist_ok=True)
    t_start = time.time()
    arm, obj, rt, info = build.build_fighter(spec)
    body = al.Body(rt.order, rt.parent, {k: np.array(v) for k, v in rt.A.items()},
                   {k: np.array(v) for k, v in rt.head_t.items()}, {k: np.array(v) for k, v in rt.tail_t.items()}, info["ground"])
    rest_sole = body.head_t["LeftFoot"][2] + info["ground"]
    sc = setup_scene(a.scale)
    sc.cycles.samples = a.samples
    F, L, U = al.face_frame(THETA)
    wanted = set(a.anims.split(",")) if a.anims else None
    meta = {"fighter": spec["id"], "ppm": PPM, "canvas": [W, H], "anchor": [AX, AY], "scale": a.scale,
            "height_m": float(info["joints"]["Head"][1][2]), "anims": []}
    meta_path = os.path.join(out, "meta.json")
    if wanted and os.path.exists(meta_path):
        with open(meta_path) as fh:
            old = json.load(fh)
        meta["anims"] = [x for x in old["anims"] if x["name"] not in wanted]
    print(f"[{spec['id']}] stavba {time.time() - t_start:.1f} s, výška {meta['height_m']:.3f} m", flush=True)

    for anim in ANIMS + spec.get("anims", []):
        if wanted and anim["name"] not in wanted:
            continue
        clip = al.Clip.get(anim["src"]["clip"])
        mirror = anim.get("mirror", anim["src"]["clip"] in SOUTHPAW)
        times, peak = sample_times(anim, clip)
        ref = peak or times[len(times) // 2]
        yaw = al.attack_yaw(clip, ref, anim.get("face", "hips"), mirror, THETA)
        scale = (body.hip_height) / clip.ref_root[2]
        d0, rd0 = clip.pose(times[0], mirror)
        # základna pro procedurální vrstvy (poloha hlavy, pánve, kotníků)
        Mb, rtb = body.compose(d0, rd0 * np.array([0, 0, 1.0]), yaw, scale)
        hb, _ = body.fk(Mb, rtb)
        ctx = {"head": hb["Head"], "hips": hb["Hips"], "F": F, "L": L, "U": U}
        frames = []
        for k, f in enumerate(times):
            d, rd = clip.pose(f, mirror)
            rd_y = al.rot_axis([0, 0, 1], yaw) @ rd * scale
            fwd = float(rd_y @ F)
            rdm = rd.copy()
            rdm[0] = rdm[1] = 0.0
            if anim["mode"] == "air":
                rdm[2] = 0.0
            u = k / max(1, len(times) - (0 if anim.get("loop") else 1))
            lay = anim["proc"](u, ctx) if anim.get("proc") else {}
            base_ank = {"L": hb["LeftFoot"], "R": hb["RightFoot"]}
            if lay.get("plant") and not anim.get("proc_keep_src", False):
                ha, _ = body.fk(*body.compose(d, rdm, yaw, scale))
                base_ank = {"L": ha["LeftFoot"], "R": ha["RightFoot"]} if "frame" not in anim["src"] else base_ank
            M, root_t = layer_to_pose(body, d, rdm, yaw, scale, lay, (F, L, U), base_ank)
            if anim["mode"] == "ground":
                root_t = root_t + U * ground_shift(body, M, root_t, rest_sole)
            rig.apply(arm, rt, M, root_t)
            bpy.context.view_layer.update()
            head, tail = body.fk(M, root_t)
            name = f"{anim['name']}_{k}"
            sc.render.engine = "CYCLES"
            sc.render.filepath = os.path.join(out, name + ".png")
            bpy.ops.render.render(write_still=True)
            if not a.no_id:
                sc.render.engine = "BLENDER_WORKBENCH"
                sc.render.filepath = os.path.join(out, name + "_id.png")
                bpy.ops.render.render(write_still=True)
            joints = {j: project(head[j]) for j in KEY_JOINTS}
            joints.update({j + "_end": project(tail[j]) for j in ("Head", "LeftHand", "RightHand", "LeftToeBase", "RightToeBase")})
            frames.append({"src": round(float(f), 1), "t": round((f - times[0]) / clip.b.fps, 4), "fwd_m": round(fwd, 4), "joints": joints})
        meta["anims"].append({"name": anim["name"], "loop": bool(anim.get("loop")), "mode": anim["mode"],
                              "rootmotion": bool(anim.get("rootmotion")), "clip": anim["src"]["clip"], "frames": frames})
        print(f"[{spec['id']}] {anim['name']}: {len(frames)} snímků, celkem {time.time() - t_start:.0f} s", flush=True)
        with open(meta_path, "w") as fh:
            json.dump(meta, fh)
    print("HOTOVO", spec["id"], round(time.time() - t_start), "s", flush=True)


if __name__ == "__main__":
    main()
