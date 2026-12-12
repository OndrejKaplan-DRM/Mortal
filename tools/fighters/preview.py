"""Rychlý náhled animací bez Blenderu: kostra cílové postavy (panáček) pro každý sprite + stopy pohybu.

/home/claude/venv-bl/bin/python tools/fighters/preview.py attila walkF,uppercut [--sub 2] [--out /tmp/prev.png]
Potřebuje body.json z `render.py <id> --body-only` (stavba postavy, ~20 s). Pózy počítá stejný kód jako render
(posing.py), takže co je tady, bude na spritech. --sub vloží mezisnímky (jen pro kontrolu plynulosti, sprite je
plnou čarou). Vpravo stopy: zápěstí a kotníky přes celou animaci, červeně posun chodidla na zemi (klouzání).
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import animlib as al  # noqa: E402
import posing  # noqa: E402
from movelib import ANIMS, SOUTHPAW  # noqa: E402

THETA = 20.0
CHAINS = {"legL": al.LEGS["L"], "legR": al.LEGS["R"], "armL": al.ARMS["L"], "armR": al.ARMS["R"]}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BONES = [("Hips", "LowerBack"), ("LowerBack", "Spine"), ("Spine", "Spine1"), ("Spine1", "Neck"), ("Neck", "Head"),
         ("Spine1", "LeftArm"), ("LeftArm", "LeftForeArm"), ("LeftForeArm", "LeftHand"), ("Spine1", "RightArm"),
         ("RightArm", "RightForeArm"), ("RightForeArm", "RightHand"), ("Hips", "LeftUpLeg"), ("LeftUpLeg", "LeftLeg"),
         ("LeftLeg", "LeftFoot"), ("LeftFoot", "LeftToeBase"), ("Hips", "RightUpLeg"), ("RightUpLeg", "RightLeg"),
         ("RightLeg", "RightFoot"), ("RightFoot", "RightToeBase")]


def load_body(fighter):
    d = json.load(open(os.path.join(os.environ.get("RENDER_OUT", "/home/claude/cache/render"), fighter, "body.json")))
    body = al.Body(d["order"], d["parent"], {k: np.array(v) for k, v in d["A"].items()},
                   {k: np.array(v) for k, v in d["head_t"].items()}, {k: np.array(v) for k, v in d["tail_t"].items()}, d["ground"])
    return body


def skeleton(body, M, root_t):
    head, tail = body.fk(M, root_t)
    pts = {k: (v[0], v[2]) for k, v in head.items()}
    for k in ("LeftToeBase", "RightToeBase", "Head"):
        pts[k + "_end"] = (tail[k][0], tail[k][2])
    return pts


def draw(dr, pts, ox, oy, s, alpha=255, width=3):
    def P(name):
        x, z = pts[name]
        return (ox + x * s, oy - z * s)
    for a, b in BONES:
        if a not in pts or b not in pts:
            continue
        side = (b.startswith("Left"), b.startswith("Right"))
        col = (90, 160, 255) if side[0] else (255, 110, 90) if side[1] else (225, 225, 225)
        dr.line([P(a), P(b)], fill=col + (alpha,), width=width)
    for t in ("LeftToeBase", "RightToeBase"):
        dr.line([P(t), P(t + "_end")], fill=(200, 200, 200, alpha), width=width)
    hx, hy = P("Head_end")
    dr.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], outline=(235, 235, 235, alpha), width=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("anims")
    ap.add_argument("--sub", type=int, default=0)
    ap.add_argument("--out", default="/tmp/prev.png")
    ap.add_argument("--cell", type=int, default=150)
    ap.add_argument("--defs", help="soubor .py s ANIMS na zkoušku (nepřepisuje movelib)")
    a = ap.parse_args()
    body = load_body(a.fighter)
    rest_sole = body.head_t["LeftFoot"][2] + body.ground_z
    F, L, U = al.face_frame(THETA)
    lib = {x["name"]: x for x in ANIMS}
    if a.defs:
        import runpy
        lib.update({x["name"]: x for x in runpy.run_path(a.defs)["ANIMS"]})
    names = a.anims.split(",")
    n_max = max(lib[nm]["n"] for nm in names)
    cell, s = a.cell, a.cell / 2.4
    W = cell * (n_max + 2)
    img = Image.new("RGBA", (W, cell * len(names)), (26, 28, 34, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    font = ImageFont.truetype(FONT, 12)
    for r, nm in enumerate(names):
        plan = posing.Plan(lib[nm], body, (F, L, U), THETA, SOUTHPAW, CHAINS, rest_sole)
        oy = r * cell + cell * 0.93
        trail, feet = [], []
        for k in range(plan.n):
            M, rt, fwd = plan.pose(k)
            pts = skeleton(body, M, rt)
            ox = k * cell + cell * 0.5
            dr.line([(k * cell + 4, oy), ((k + 1) * cell - 4, oy)], fill=(70, 70, 80, 255))
            draw(dr, pts, ox, oy, s)
            dr.text((k * cell + 4, r * cell + 4), f"{k} ({plan.source_frame(k):.0f})", fill=(255, 230, 120, 255), font=font)
            trail.append(pts)
            feet.append(fwd)
        # stopy přes celou animaci (onion) ve dvou posledních buňkách
        ox = (n_max + 1) * cell
        for k, pts in enumerate(trail):
            draw(dr, pts, ox, oy, s, alpha=60 + int(150 * k / max(1, len(trail) - 1)), width=2)
        for j in ("LeftHand", "RightHand", "LeftFoot", "RightFoot"):
            path = [(ox + p[j][0] * s, oy - p[j][1] * s) for p in trail]
            dr.line(path, fill=(255, 230, 120, 200), width=1)
        dr.text((n_max * cell + 4, r * cell + 4), f"{nm}\nn={plan.n} yaw={plan.yaw:.0f}°\nposun {feet[-1] - feet[0]:+.2f} m",
                fill=(255, 255, 255, 255), font=font)
    img.convert("RGB").save(a.out)
    print(a.out, img.size)


if __name__ == "__main__":
    main()
