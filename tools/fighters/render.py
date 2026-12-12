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
import posing  # noqa: E402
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
    # 2026-12-11: kontrastnější světlo (méně šedého okolí, tvrdší klíč, silnější obrys) – barvy nevyblednou do pastelu
    for name, d, energy, color in [("key", (0.42, 0.78, -0.52), 4.4, (1.0, 0.95, 0.88)),
                                   ("fill", (-0.75, 0.55, -0.25), 0.8, (0.78, 0.86, 1.0)),
                                   ("rim", (-0.55, -0.70, -0.45), 3.6, (1.0, 0.93, 0.82))]:
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sc.collection.objects.link(light)
        light.rotation_euler = Vector(d).normalized().to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.color, light.data.angle = energy, color, math.radians(5)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.075, 0.075, 0.085, 1)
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


def project(p):
    return [round(AX + p[0] / PPM, 2), round(AY - p[2] / PPM, 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("--anims", default="")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--no-id", action="store_true")
    ap.add_argument("--body-only", action="store_true", help="jen postavit a uložit body.json pro preview.py")
    ap.add_argument("--resume", action="store_true", help="přeskočit pohyby, které už jsou v meta.json i s obrázky (přerušený běh)")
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
    done = set()
    if (wanted or a.resume) and os.path.exists(meta_path):
        with open(meta_path) as fh:
            old = json.load(fh)
        if a.resume:  # hotové pohyby: záznam v meta.json a všechny obrázky na disku
            def complete(x):
                return all(os.path.exists(os.path.join(out, f"{x['name']}_{k}{sfx}.png")) for k in range(len(x["frames"]))
                           for sfx in ("", "" if a.no_id else "_id"))
            keep = [x for x in old["anims"] if complete(x) and (not wanted or x["name"] not in wanted)]
            done = {x["name"] for x in keep}
            meta["anims"] = keep
        else:
            meta["anims"] = [x for x in old["anims"] if x["name"] not in wanted]
    print(f"[{spec['id']}] stavba {time.time() - t_start:.1f} s, výška {meta['height_m']:.3f} m", flush=True)

    with open(os.path.join(out, "body.json"), "w") as fh:  # pro rychlý náhled bez Blenderu (preview.py)
        json.dump({"order": rt.order, "parent": rt.parent, "ground": info["ground"],
                   "A": {k: np.array(v).tolist() for k, v in rt.A.items()},
                   "head_t": {k: list(v) for k, v in rt.head_t.items()}, "tail_t": {k: list(v) for k, v in rt.tail_t.items()}}, fh)
    if a.body_only:
        print("body.json", out)
        return
    own = {x["name"]: x for x in spec.get("anims", [])}  # vlastní pohyb postavy nahradí společný stejného jména
    for anim in [own.pop(x["name"], x) for x in ANIMS] + list(own.values()):
        if wanted and anim["name"] not in wanted or anim["name"] in done:
            continue
        plan = posing.Plan(anim, body, (F, L, U), THETA, SOUTHPAW, CHAINS, rest_sole)
        frames = []
        for k in range(plan.n):
            M, root_t, fwd = plan.pose(k)
            f = plan.source_frame(k)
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
            frames.append({"src": round(float(f), 1), "t": round((f - plan.times[0]) / plan.clip.b.fps, 4), "fwd_m": round(fwd, 4),
                           "joints": joints})
        meta["anims"].append({"name": anim["name"], "loop": bool(anim.get("loop")), "mode": anim["mode"], "ticks": anim.get("ticks"),
                              "rootmotion": bool(anim.get("rootmotion")), "clip": anim["src"]["clip"], "frames": frames})
        print(f"[{spec['id']}] {anim['name']}: {len(frames)} snímků, celkem {time.time() - t_start:.0f} s", flush=True)
        with open(meta_path, "w") as fh:
            json.dump(meta, fh)
    print("HOTOVO", spec["id"], round(time.time() - t_start), "s", flush=True)


if __name__ == "__main__":
    main()
