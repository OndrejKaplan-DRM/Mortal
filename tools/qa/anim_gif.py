"""Animovaný GIF pohybů ze zabalených spritů: „před“ (verze z gitu) vedle „po“ (pracovní kopie), v herním čase.

python3 tools/qa/anim_gif.py attila walkF,uppercut,roundhouse --before HEAD --out /tmp/pohyby.gif
Chůze se posouvá rychlostí ze hry (klouzání nohou je vidět), vstávání má před sebou ležení. Snímek GIFu = 2 tiky (30 fps).
"""
import argparse
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load(fighter, rev):
    """sprites.json a strany atlasu z gitu (rev) nebo z disku (rev None)."""
    def read(rel):
        if rev is None:
            return open(os.path.join(ROOT, rel), "rb").read()
        return subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{rel}"], capture_output=True, check=True).stdout
    base = f"assets/fighters/{fighter}"
    doc = json.loads(read(f"{base}/sprites.json"))
    pages = [np.asarray(Image.open(io.BytesIO(read(f"{base}/{p['file']}")))) for p in doc["pages"]]
    return doc, pages


def sprite(doc, pages, fid, pal=0):
    fr = doc["frames"][fid]
    x, y, w, h = fr["rect"]
    idx = pages[fr["page"]][y:y + h, x:x + w]
    rgba = np.array(doc["palettes"][pal], dtype=np.uint8)[idx]
    rgba[..., 3] = np.where(idx > 0, 255, 0)
    return Image.fromarray(rgba, "RGBA"), fr["off"]


def timeline(doc, name, rev_is_new, stats):
    """[(id snímku, posun x)] po ticích tak, jak to hraje hra."""
    an = doc["anims"][name]
    rate, dx, pre = 1.0, 0.0, []
    if name in ("walkF", "walkB"):
        per = stats[name]
        dx = per if name == "walkF" else -per
        if rev_is_new and an.get("speed"):
            rate = min(2.0, max(0.6, per * 60 / abs(an["speed"])))
    if name == "getUp":
        rate = 1.0 if rev_is_new else 1.6
        lie = doc["anims"]["knockdown"]["frames"][-1]
        pre = [(lie, 0.0)] * (8 if rev_is_new else 26)
    out, x = list(pre), 0.0
    loops = 2 if an["loop"] else 1
    for _ in range(loops):
        for fid, t in zip(an["frames"], an["ticks"]):
            n = max(1, round(t / rate))
            for _ in range(n):
                out.append((fid, x))
                x += dx
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("anims")
    ap.add_argument("--before", default="HEAD")
    ap.add_argument("--out", default="/tmp/pohyby.gif")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    common = json.load(open(os.path.join(ROOT, "assets/fighters/common.json")))
    fdef = json.load(open(os.path.join(ROOT, f"assets/fighters/{a.fighter}/fighter.json")))
    stats_new = {**common["stats"], **fdef.get("stats", {})}
    old_c = json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{a.before}:assets/fighters/common.json"], capture_output=True).stdout)
    old_f = json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{a.before}:assets/fighters/{a.fighter}/fighter.json"], capture_output=True).stdout)
    stats_old = {**old_c["stats"], **old_f.get("stats", {})}
    before, after = load(a.fighter, a.before), load(a.fighter, None)
    font = ImageFont.truetype(FONT, 14)
    W, H = 300, 260
    frames, durations = [], []
    for name in a.anims.split(","):
        tb = timeline(before[0], name, False, stats_old) if name in before[0]["anims"] else None  # nový pohyb: vlevo nic
        ta = timeline(after[0], name, True, stats_new)
        n = max(len(tb or []), len(ta)) + 20  # krátká pauza na konci
        for t in range(0, n, 2):
            img = Image.new("RGB", (W * 2, H), (34, 36, 44))
            dr = ImageDraw.Draw(img)
            for col, (doc, pages), tl, label in ((0, before, tb, "PŘED"), (1, after, ta, "PO")):
                if tl is None:
                    dr.text((col * W + 8, 6), f"{label}  {name}: nový pohyb", fill=(160, 160, 170), font=font)
                    continue
                fid, x = tl[min(t, len(tl) - 1)]
                sp, off = sprite(doc, pages, fid)
                start = 60 if name != "walkB" else 230
                ax = col * W + start + int(((x + 400) % 180) - 400 % 180 if abs(x) > 0 else 0)
                ay = H - 18
                img.paste(sp, (ax + off[0], ay + off[1]), sp)
                dr.line([(col * W, ay), ((col + 1) * W - 1, ay)], fill=(80, 80, 92))
                dr.text((col * W + 8, 6), f"{label}  {name}", fill=(255, 230, 140), font=font)
            dr.line([(W, 0), (W, H)], fill=(90, 90, 100), width=2)
            if a.scale != 1.0:
                img = img.resize((int(img.width * a.scale), int(img.height * a.scale)), Image.LANCZOS)
            frames.append(img)
            durations.append(33)
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=False)
    print(a.out, len(frames), "snímků", os.path.getsize(a.out) // 1024, "kB")


if __name__ == "__main__":
    sys.exit(main())
