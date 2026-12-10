"""Kontaktní arch zabalených spritů (atlas + paleta) s boxy: kontrola kvantizace, kotev a hitboxů.

python3 tools/qa/sprite_sheet.py assets/fighters/attila LP,HP,LK --out /tmp/s.png [--pal 0] [--boxes hit,hurt,push] [--zoom 1]
Modrá = hurtbox, červená = kandidát hitboxu (vrchol plnou čarou), zelená = pushbox, bílý kříž = kotva.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("anims")
ap.add_argument("--out", default="/tmp/sprites.png")
ap.add_argument("--pal", type=int, default=0)
ap.add_argument("--boxes", default="hit,hurt,push")
ap.add_argument("--zoom", type=int, default=1)
ap.add_argument("--cell", default="180x220")
ap.add_argument("--cols", type=int, default=8)
a = ap.parse_args()
doc = json.load(open(os.path.join(a.dir, "sprites.json")))
pages = [np.asarray(Image.open(os.path.join(a.dir, p["file"]))) for p in doc["pages"]]
pal = np.array(doc["palettes"][a.pal], dtype=np.uint8)
cw, ch = map(int, a.cell.split("x"))
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
items = []
for name in a.anims.split(","):
    an = doc["anims"][name]
    items += [(name, k, fid, an) for k, fid in enumerate(an["frames"])]
cols = min(a.cols, len(items))
rows = (len(items) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cw, rows * ch), (58, 64, 78))
dr = ImageDraw.Draw(sheet)
show = set(a.boxes.split(","))
for i, (name, k, fid, an) in enumerate(items):
    fr = doc["frames"][fid]
    x, y, w, h = fr["rect"]
    idx = pages[fr["page"]][y:y + h, x:x + w]
    rgba = pal[idx]
    rgba[..., 3] = np.where(idx > 0, 255, 0)
    im = Image.fromarray(rgba, "RGBA")
    ox, oy = (i % cols) * cw, (i // cols) * ch
    ax, ay = ox + cw // 2 - 10, oy + ch - 16  # kotva v buňce
    sheet.paste(im, (ax + fr["off"][0], ay + fr["off"][1]), im)

    def box(b, col, width=1):
        dr.rectangle([ax + b[0], ay - b[3], ax + b[2], ay - b[1]], outline=col, width=width)
    if "hurt" in show:
        for b in fr["hurt"].values():
            box(b, (90, 150, 255))
    if "hit" in show:
        for bn, b in fr["hit"].items():
            if bn == an.get("peakBox") and k == an.get("peak"):
                box(b, (255, 60, 50), 2)
            elif bn == an.get("peakBox"):
                box(b, (200, 80, 70))
    if "push" in show:
        box(fr["push"], (80, 220, 110))
    dr.line([(ax - 4, ay), (ax + 4, ay)], fill=(255, 255, 255))
    dr.line([(ax, ay - 4), (ax, ay + 4)], fill=(255, 255, 255))
    dr.text((ox + 3, oy + 2), f"{name} {k} t{an['ticks'][k]}{' *' if k == an.get('peak') else ''}", fill=(255, 235, 140), font=font)
if a.zoom > 1:
    sheet = sheet.resize((sheet.width * a.zoom, sheet.height * a.zoom), Image.NEAREST)
sheet.save(a.out)
print(a.out, sheet.size)
