"""Kontaktní arch vyrenderovaných snímků: python3 tools/qa/sheet.py DIR anim1,anim2 --per 4 --out x.png"""
import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("anims")
ap.add_argument("--per", type=int, default=4)
ap.add_argument("--out", default="/tmp/sheet.png")
ap.add_argument("--cell", default="160x200")
ap.add_argument("--id", action="store_true")
a = ap.parse_args()
meta = json.load(open(os.path.join(a.dir, "meta.json")))
cw, ch = map(int, a.cell.split("x"))
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
items = []
for name in a.anims.split(","):
    an = next(x for x in meta["anims"] if x["name"] == name)
    n = len(an["frames"])
    ks = sorted(set(round(i * (n - 1) / max(1, a.per - 1)) for i in range(a.per))) if a.per < n else range(n)
    items += [(name, k) for k in ks]
cols = min(8, len(items))
rows = (len(items) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cw, rows * ch), (70, 78, 92))
dr = ImageDraw.Draw(sheet)
sc = meta["scale"]
for i, (name, k) in enumerate(items):
    im = Image.open(os.path.join(a.dir, f"{name}_{k}{'_id' if a.id else ''}.png")).convert("RGBA")
    im = im.resize((im.width // sc, im.height // sc), Image.LANCZOS)
    ax, ay = meta["anchor"]
    crop = im.crop((ax - cw // 2 - 20, ay - ch + 30, ax + cw // 2 - 20, ay + 30)) if cw < im.width else im
    x, y = (i % cols) * cw, (i // cols) * ch
    sheet.paste(crop, (x, y), crop)
    dr.text((x + 3, y + 2), f"{name} {k}", fill=(255, 235, 140), font=font)
sheet.save(a.out)
print(a.out, sheet.size)
