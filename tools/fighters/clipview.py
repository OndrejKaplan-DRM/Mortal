"""Kontaktní arch klipu BVH jako panáčci (bez Blenderu, rychlé) + metriky pro výběr úseků.

python3 tools/fighters/clipview.py data/135/135_04.bvh --step 20 --out /tmp/arch.png [--from 100 --to 900]
Levé končetiny modře, pravé červeně. Každý panáček je natočený tak, aby pánev hleděla doprava.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from bvh import Bvh  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def facing_yaw(b, frame):
    """Úhel (rad) pánve v rovině XY; T-póza hledí k -Y."""
    rots, _ = b.world(frame)
    ref, _ = b.world(0)
    d = rots[b.index["Hips"]] @ ref[b.index["Hips"]].T @ np.array([0.0, -1.0, 0.0])
    return math.atan2(d[1], d[0])


def metrics(b, frame):
    p = b.positions(frame)
    ix = b.index
    yaw = facing_yaw(b, frame)
    fwd = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    hips = p[ix["Hips"]]
    out = {"hipsZ": hips[2]}
    for side in ("Left", "Right"):
        out[side + "FootZ"] = p[ix[side + "Foot"]][2]
        out[side + "HandFwd"] = float((p[ix[side + "Hand"]] - p[ix[side + "Arm"]]) @ fwd)
        out[side + "HandZ"] = p[ix[side + "Hand"]][2]
    return out


def draw_sheet(b, frames, out, cell=150, cols=10, yaw_ref=None):
    rows = (len(frames) + cols - 1) // cols
    img = Image.new("RGB", (cols * cell, rows * cell), (24, 26, 32))
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 11)
    p0 = b.positions(0)
    height = p0[b.index["Head"]][2] - min(p0[:, 2])
    s = cell * 0.42 / height
    for k, f in enumerate(frames):
        p = b.positions(f)
        yaw = facing_yaw(b, yaw_ref if yaw_ref is not None else f)
        c, sn = math.cos(-yaw), math.sin(-yaw)
        rot = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
        hips = p[b.index["Hips"]].copy()
        q = (p - np.array([hips[0], hips[1], 0])) @ rot.T
        ox, oy = (k % cols) * cell + cell / 2, (k // cols) * cell + cell * 0.92
        floor = min(p0[:, 2])
        pts = [(ox + x * s, oy - (z - floor) * s) for x, _, z in q]
        for j, par in enumerate(b.parent):
            if par < 0:
                continue
            n = b.names[j]
            col = (90, 160, 255) if n.startswith(("Left", "L")) else (255, 110, 90) if n.startswith(("Right", "R")) else (220, 220, 220)
            dr.line([pts[par], pts[j]], fill=col, width=2)
        hx, hy = pts[b.index["Head"]]
        dr.ellipse([hx - 5, hy - 9, hx + 5, hy + 1], outline=(220, 220, 220), width=2)
        dr.line([(ox - cell / 2 + 4, oy), (ox + cell / 2 - 4, oy)], fill=(60, 60, 70))
        dr.text((ox - cell / 2 + 4, oy - cell * 0.88), str(f), fill=(255, 230, 120), font=font)
    img.save(out)
    return img.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bvh")
    ap.add_argument("--step", type=int, default=20)
    ap.add_argument("--from", dest="f0", type=int, default=1)
    ap.add_argument("--to", dest="f1", type=int, default=-1)
    ap.add_argument("--out", default="/tmp/arch.png")
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--metrics", action="store_true")
    a = ap.parse_args()
    b = Bvh(a.bvh)
    f1 = b.data.shape[0] - 1 if a.f1 < 0 else a.f1
    frames = list(range(a.f0, f1 + 1, a.step))
    print(a.bvh, "snímků", b.data.shape[0], "fps", round(b.fps), "arch", draw_sheet(b, frames, a.out, cols=a.cols))
    if a.metrics:
        for f in frames:
            m = metrics(b, f)
            print(f, " ".join(f"{k}={v:.1f}" for k, v in m.items()))


if __name__ == "__main__":
    main()
