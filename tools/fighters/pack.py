"""Z renderů udělá herní data: palety po skupinách materiálů, indexové sprity, atlas, boxy a časování.

python3 tools/fighters/pack.py attila [--src /home/claude/cache/render] [--out assets/fighters]
Výstup assets/fighters/<id>/: sprites.json, atlas_<n>.png (šedotónové PNG: hodnota = index palety).
Souřadnice boxů: px relativně ke kotvě (zem pod pánví), x vpřed (doprava), y nahoru.
"""
import argparse
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from movelib import ANIMS  # noqa: E402  (časování navržených animací)

# skupina materiálů: ID barva (čisté kanály) a počet barev palety (2026-12-11: 62 → 124 barev, kov a doplněk)
GROUPS = [("skin", (255, 0, 0), 30), ("hair", (0, 255, 0), 18), ("clothA", (0, 0, 255), 16),
          ("clothB", (255, 255, 0), 14), ("leather", (255, 0, 255), 18), ("metal", (0, 255, 255), 16),
          ("accent", (255, 255, 255), 12)]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0 - 0.5
PAGE = 2048
DEFAULT_TICKS = 4  # procedurální pózy: 15 snímků/s
TICKS = {a["name"]: a["ticks"] for a in ANIMS if a.get("ticks")}  # stačí přebalit, ne renderovat


def srgb_to_lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_oklab(rgb):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.clip(rgb @ m1.T, 0, None))
    return lms @ m2.T


def kmeans(x, k, iters=18, seed=7):
    rng = np.random.default_rng(seed)
    if len(x) <= k:
        return np.vstack([x, np.repeat(x[:1], k - len(x), axis=0)]) if len(x) else np.zeros((k, 3))
    c = [x[rng.integers(len(x))]]
    for _ in range(1, k):  # k-means++
        d = np.min(((x[:, None, :] - np.array(c)[None]) ** 2).sum(-1), axis=1)
        c.append(x[rng.choice(len(x), p=d / d.sum())])
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((x[:, None, :] - c[None]) ** 2).sum(-1), axis=1)
        for j in range(k):
            sel = x[lab == j]
            if len(sel):
                c[j] = sel.mean(axis=0)
    return c


def load_frame(src, name, scale):
    im = Image.open(os.path.join(src, name + ".png")).convert("RGBA")
    w, h = im.width // scale, im.height // scale
    small = im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
    rgba = np.asarray(small).astype(np.float64)
    idp = os.path.join(src, name + "_id.png")
    gid = np.zeros((h, w), dtype=np.int16) - 1
    if os.path.exists(idp):
        ida = np.asarray(Image.open(idp).convert("RGB")).reshape(h, scale, w, scale, 3).astype(np.int32)
        votes = np.zeros((h, w, len(GROUPS)), dtype=np.int32)
        for gi, (_, col, _) in enumerate(GROUPS):
            match = np.all(np.abs(ida - np.array(col)) < 60, axis=-1)
            votes[..., gi] = match.sum(axis=(1, 3))
        gid = np.where(votes.max(-1) > 0, votes.argmax(-1), -1)
    return rgba, gid


def boxes_from_joints(j, ax, ay):
    """Hurtboxy (hlava, trup, ruce, nohy), kandidáti hitboxů (pěsti, chodidla, kolena, lokty), pushbox."""
    P = {k: np.array([v[0] - ax, ay - v[1]]) for k, v in j.items()}

    def seg_box(points, r):
        pts = np.array([P[p] for p in points])
        lo, hi = pts.min(axis=0) - r, pts.max(axis=0) + r
        return [round(float(lo[0])), round(float(lo[1])), round(float(hi[0])), round(float(hi[1]))]

    hurt = {
        "head": seg_box(["Head", "Head_end"], 9),
        "torso": seg_box(["Neck", "Spine1", "LowerBack", "Hips"], 11),
        "armL": seg_box(["LeftArm", "LeftForeArm", "LeftHand"], 5),
        "armR": seg_box(["RightArm", "RightForeArm", "RightHand"], 5),
        "legL": seg_box(["LeftUpLeg", "LeftLeg", "LeftFoot"], 7),
        "legR": seg_box(["RightUpLeg", "RightLeg", "RightFoot"], 7),
    }
    hit = {
        "handL": seg_box(["LeftHand", "LeftHand_end"], 6), "handR": seg_box(["RightHand", "RightHand_end"], 6),
        "footL": seg_box(["LeftFoot", "LeftToeBase_end"], 6), "footR": seg_box(["RightFoot", "RightToeBase_end"], 6),
        "kneeL": seg_box(["LeftLeg"], 8), "kneeR": seg_box(["RightLeg"], 8),
        "elbowL": seg_box(["LeftForeArm"], 7), "elbowR": seg_box(["RightForeArm"], 7),
        "head": seg_box(["Head", "Head_end"], 8),
    }
    core = seg_box(["Head", "Neck", "Spine1", "LowerBack", "Hips"], 10)
    cx = (core[0] + core[2]) / 2
    half = max(15, (core[2] - core[0]) / 2)
    push = [round(cx - half), max(0, core[1]), round(cx + half), core[3]]
    return hurt, hit, push


def pack_shelves(sizes):
    """Shelf packing; vrací [(page, x, y)] ve stejném pořadí."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    pos = [None] * len(sizes)
    page, x, y, shelf = 0, 0, 0, 0
    for i in order:
        w, h = sizes[i]
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf + 1, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
        pos[i] = (page, x, y)
        x += w + 1
        shelf = max(shelf, h)
    return pos


def alt_palette(pal, ranges, shifts):
    out = pal.copy()
    for g, (hshift, sat, val) in shifts.items():
        a, b = ranges[g]
        for i in range(a, b + 1):
            r, gg, bb = pal[i][:3] / 255.0
            h, s, v = colorsys.rgb_to_hsv(r, gg, bb)
            r2, g2, b2 = colorsys.hsv_to_rgb((h + hshift) % 1.0, min(1, s * sat), min(1, v * val))
            out[i][:3] = np.round(np.array([r2, g2, b2]) * 255)
    return out


ALTS = [  # alternativní kostýmy (P2 při zrcadlovém zápasu atd.)
    {"clothA": (0.55, 1.0, 0.9), "clothB": (0.5, 1.1, 0.95)},
    {"clothA": (0.0, 0.25, 0.55), "clothB": (0.0, 0.3, 0.6), "leather": (0.0, 0.5, 0.7)},
    {"clothA": (0.33, 1.4, 1.0), "leather": (0.92, 1.2, 0.9)},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fighter")
    ap.add_argument("--src", default="/home/claude/cache/render")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fighters"))
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    src = os.path.join(a.src, a.fighter)
    meta = json.load(open(os.path.join(src, "meta.json")))
    sc, (ax, ay) = meta["scale"], meta["anchor"]
    frames = []
    for an in meta["anims"]:
        for k, fr in enumerate(an["frames"]):
            frames.append((an["name"], k, fr))
    print(a.fighter, "snímků", len(frames))
    data = [load_frame(src, f"{n}_{k}", sc) for n, k, _ in frames]

    # palety po skupinách (OKLab k-means na vzorku pixelů ze všech snímků)
    rng = np.random.default_rng(a.seed)
    pal = np.zeros((1 + sum(k for _, _, k in GROUPS), 4), dtype=np.float64)
    ranges, centers, start = {}, {}, 1
    for gi, (g, _, k) in enumerate(GROUPS):
        samples = []
        for rgba, gid in data:
            m = (rgba[..., 3] >= 128) & (gid == gi)
            px = rgba[m][:, :3]
            if len(px) > 600:
                px = px[rng.choice(len(px), 600, replace=False)]
            samples.append(px)
        px = np.concatenate(samples) if samples else np.zeros((0, 3))
        lab = lin_to_oklab(srgb_to_lin(px)) if len(px) else np.zeros((0, 3))
        c = kmeans(lab, k) if len(lab) else np.zeros((k, 3))
        # převod středů zpět: nejbližší skutečný vzorek (bez inverzní OKLab)
        if len(lab):
            near = np.argmin(((lab[:, None] - c[None]) ** 2).sum(-1), axis=0)
            rgb = px[near]
        else:
            rgb = np.zeros((k, 3))
        order = np.argsort(rgb @ np.array([0.299, 0.587, 0.114]))  # od tmavé po světlou
        pal[start:start + k, :3] = rgb[order]
        pal[start:start + k, 3] = 255
        centers[gi] = lin_to_oklab(srgb_to_lin(rgb[order]))
        ranges[g] = [start, start + k - 1]
        start += k

    # kvantizace s jemným rozptylem (Bayer 4×4 + zrno) jako digitalizované video
    idx_frames, sizes, offsets = [], [], []
    for (rgba, gid) in data:
        h, w = gid.shape
        opaque = rgba[..., 3] >= 128
        out = np.zeros((h, w), dtype=np.uint8)
        lab = lin_to_oklab(srgb_to_lin(rgba[..., :3].reshape(-1, 3))).reshape(h, w, 3)
        noise = BAYER[np.arange(h)[:, None] % 4, np.arange(w)[None, :] % 4] * 0.018 + rng.normal(0, 0.006, (h, w))
        lab_d = lab.copy()
        lab_d[..., 0] += noise
        g_fill = np.where(gid < 0, 0, gid)
        for gi in range(len(GROUPS)):
            m = opaque & (g_fill == gi)
            if not m.any():
                continue
            d = ((lab_d[m][:, None, :] - centers[gi][None]) ** 2).sum(-1)
            out[m] = ranges[GROUPS[gi][0]][0] + np.argmin(d, axis=1)
        ys, xs = np.where(out > 0)
        if len(xs) == 0:
            x0 = y0 = 0
            x1 = y1 = 1
        else:
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        crop = out[y0:y1, x0:x1]
        idx_frames.append(crop)
        sizes.append((crop.shape[1], crop.shape[0]))
        offsets.append((int(x0) - ax, int(y0) - ay))

    pos = pack_shelves(sizes)
    pages = max(p for p, _, _ in pos) + 1
    atlas = [np.zeros((PAGE, PAGE), dtype=np.uint8) for _ in range(pages)]
    for crop, (p, x, y) in zip(idx_frames, pos):
        atlas[p][y:y + crop.shape[0], x:x + crop.shape[1]] = crop
    out_dir = os.path.join(a.out, a.fighter)
    os.makedirs(out_dir, exist_ok=True)
    used_h = []
    for p, img in enumerate(atlas):
        rows = np.where(img.any(axis=1))[0]
        hh = int(rows.max() + 1) if len(rows) else 1
        hh = 1 << (hh - 1).bit_length()  # mocnina dvou
        used_h.append(hh)
        Image.fromarray(img[:hh]).save(os.path.join(out_dir, f"atlas_{p}.png"), optimize=True)

    sprite_frames, anims = [], {}
    fi = 0
    for an in meta["anims"]:
        ids, ticks, fwd = [], [], []
        n = len(an["frames"])
        for k, fr in enumerate(an["frames"]):
            p, x, y = pos[fi]
            w, h = sizes[fi]
            hurt, hit, push = boxes_from_joints(fr["joints"], ax, ay)
            sprite_frames.append({"page": p, "rect": [x, y, w, h], "off": list(offsets[fi]),
                                  "hurt": hurt, "hit": hit, "push": push})
            ids.append(fi)
            if k + 1 < n:
                dt = an["frames"][k + 1]["t"] - fr["t"]
            elif an["loop"] and n > 1:
                dt = an["frames"][1]["t"] - an["frames"][0]["t"]
            else:
                dt = 0
            ticks.append(max(1, round(dt * 60)) if dt > 0 else DEFAULT_TICKS)
            design = TICKS.get(an["name"])  # ručně navržené časování (movelib) má přednost před časem mocapu
            if design:
                ticks[-1] = design[min(k, len(design) - 1)]
            fwd.append(fr["fwd_m"] / meta["ppm"])
            fi += 1
        entry = {"frames": ids, "ticks": ticks, "loop": an["loop"], "mode": an["mode"]}
        # vrchol úderu: snímek a končetina, které se nejvíc vzdálí od své polohy v 1. snímku (vůči pánvi)
        def rel(k2, bn):
            bx = sprite_frames[ids[k2]]["hit"][bn]
            hips = np.array(an["frames"][k2]["joints"]["Hips"], dtype=float) - [ax, ay]
            return np.array([(bx[0] + bx[2]) / 2 - hips[0], (bx[1] + bx[3]) / 2 + hips[1]])
        best = (-1.0, 0, "handR")
        for k2 in range(n):
            for bn in sprite_frames[ids[k2]]["hit"]:
                if bn == "head":
                    continue
                d = float(np.linalg.norm(rel(k2, bn) - rel(0, bn)))
                if d > best[0]:
                    best = (d, k2, bn)
        entry["peak"], entry["peakBox"] = best[1], best[2]
        if an["rootmotion"] and n > 1:
            total_t = sum(ticks) / 60.0
            span = fwd[-1] - fwd[0] + (fwd[1] - fwd[0] if an["loop"] else 0)
            entry["speed"] = round(span / total_t, 1)  # px/s vpřed (záporné = vzad)
        anims[an["name"]] = entry

    palettes = [pal.astype(int).tolist()]
    for alt in ALTS:
        palettes.append(alt_palette(pal, ranges, alt).astype(int).tolist())
    doc = {"version": 1, "fighter": a.fighter, "ppm": meta["ppm"], "heightPx": round(meta["height_m"] / meta["ppm"]),
           "pages": [{"file": f"atlas_{p}.png", "w": PAGE, "h": used_h[p]} for p in range(pages)],
           "palettes": palettes, "groups": ranges, "frames": sprite_frames, "anims": anims}
    with open(os.path.join(out_dir, "sprites.json"), "w") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    tot = sum(os.path.getsize(os.path.join(out_dir, f)) for f in os.listdir(out_dir))
    print(f"{a.fighter}: {len(sprite_frames)} spritů, {len(anims)} animací, {pages} stran atlasu, {tot / 1024:.0f} kB")


if __name__ == "__main__":
    main()
