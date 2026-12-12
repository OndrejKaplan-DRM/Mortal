"""Náhled kostýmu bez renderu celé knihovny: postaví bojovníka a vyrenderuje vybrané pózy z několika úhlů.

/home/claude/venv-bl/bin/python tools/fighters/lookdev.py attila [--poses stance:0,HK:4] [--yaws 0,70,180] [--samples 12]
Výstup: /tmp/look_<id>.png (arch: řádek = póza, sloupec = natočení postavy; 0° = herní pohled).
"""
import argparse
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import animlib as al  # noqa: E402
import build  # noqa: E402
import posing  # noqa: E402
import render as R  # noqa: E402
import rig  # noqa: E402
from movelib import ANIMS, SOUTHPAW  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("--poses", default="stance:0,HK:4,roundhouse:5")
    ap.add_argument("--yaws", default="0,75,180")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--out", default="")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    spec = importlib.import_module("specs." + a.fighter).SPEC
    R.W, R.H, R.AX, R.AY = spec.get("canvas", (R.W, R.H, R.AX, R.AY))
    t0 = time.time()
    arm, obj, rt, info = build.build_fighter(spec)
    body = al.Body(rt.order, rt.parent, {k: np.array(v) for k, v in rt.A.items()},
                   {k: np.array(v) for k, v in rt.head_t.items()}, {k: np.array(v) for k, v in rt.tail_t.items()}, info["ground"])
    rest_sole = body.head_t["LeftFoot"][2] + info["ground"]
    sc = R.setup_scene(a.scale)
    sc.cycles.samples = a.samples
    F, L, U = al.face_frame(R.THETA)
    lib = {x["name"]: x for x in ANIMS + spec.get("anims", [])}
    print(f"[{spec['id']}] stavba {time.time() - t0:.1f} s, dílů kostýmu {sum(1 for o in bpy.data.objects if o.type == 'MESH') - 1}", flush=True)
    from PIL import Image, ImageDraw
    tiles = []
    for item in a.poses.split(","):
        name, k = item.split(":")
        plan = posing.Plan(lib[name], body, (F, L, U), R.THETA, SOUTHPAW, R.CHAINS, rest_sole)
        M, root_t, _ = plan.pose(min(int(k), plan.n - 1))
        rig.apply(arm, rt, M, root_t)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in bpy.data.objects:
            if ob.type == "MESH":
                me = ob.evaluated_get(dg).to_mesh()
                co = np.array([v.co[:] for v in me.vertices]) if len(me.vertices) else np.zeros((1, 3))
                ext = co.max(0) - co.min(0)
                if ext.max() > (2.4 if ob.name == spec["id"] else 0.9):
                    print(f"  ! {ob.name}: rozměr {np.round(ext, 2)}", flush=True)
                ob.evaluated_get(dg).to_mesh_clear()
        row = []
        for yaw in (float(y) for y in a.yaws.split(",")):
            arm.rotation_euler = (0, 0, math.radians(yaw))
            bpy.context.view_layer.update()
            path = f"/tmp/_look_{name}_{k}_{int(yaw)}.png"
            sc.render.engine = "CYCLES"
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            row.append(Image.open(path).convert("RGBA"))
        tiles.append((f"{name}:{k}", row))
        print(f"  {name}:{k} {time.time() - t0:.0f} s", flush=True)
    w, h = tiles[0][1][0].size
    sheet = Image.new("RGBA", (w * len(tiles[0][1]), h * len(tiles)), (46, 46, 54, 255))
    d = ImageDraw.Draw(sheet)
    for r, (label, row) in enumerate(tiles):
        for c, im in enumerate(row):
            sheet.alpha_composite(im, (c * w, r * h))
        d.text((6, r * h + 4), label, fill=(240, 220, 120, 255))
    out = a.out or f"/tmp/look_{spec['id']}.png"
    sheet.convert("RGB").save(out)
    print("HOTOVO", out, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
