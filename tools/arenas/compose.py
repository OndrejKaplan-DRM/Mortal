"""Továrna arén: z karet (cards.py), HDRI a kreslených prvků složí 10 vrstev a arena.json.

python3 tools/arenas/compose.py [weeping-falls frost-citadel] [--cards /home/claude/cache/arena_cards] [--out assets/arenas]
    [--colors 128] [--preview /home/claude/scratch/v]

Každá aréna je modul arena_<id>.py s funkcí build(ctx) -> (layers, meta). Vrstva = paralaxní plátno šířky
640 + 960·factor; pohyblivé části (flow, glow, anim) mají zdroj přilepený pod hlavním obrázkem (srcH).
"""
import argparse
import importlib
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from paint import Canvas, Card, grade, premul, save_layer, to_srgb  # noqa: E402
import floor as flr  # noqa: E402

VIEW_W, VIEW_H, STAGE_W = 640, 360, 1600
SPAN = STAGE_W - VIEW_W
ARENAS = {"weeping-falls": "arena_divci", "frost-citadel": "arena_vysehrad", "behemoths-lair": "arena_lair"}


def layer_w(f):
    return int(round(VIEW_W + SPAN * f))


def center_x(f, screen_x=320):
    """Kde ve vrstvě s paralaxou f leží bod, který je při kameře uprostřed na screen_x."""
    return screen_x + SPAN / 2 * f


class Layer:
    """Plátno jedné vrstvy + pohyblivé části a metadata pro arena.json."""

    def __init__(self, name, factor, h=VIEW_H, y=0, w=None, **meta):
        self.name, self.factor, self.y = name, factor, y
        self.w = w or layer_w(factor)
        self.h = h
        self.cv = Canvas(self.w, h)
        self.meta = meta
        self.flow, self.glow, self.anim = [], [], []
        self.parts = []
        self._px = self._py = self._shelf = 0

    # --- skládání ---
    def put(self, card, x, y):
        """Položí kartu (Card nebo premultiplied pole) kotvou na (x, y) vrstvy."""
        if isinstance(card, Card):
            self.cv.over(card.premul(), x - card.anchor[0], y - card.anchor[1])
        else:
            self.cv.over(card, x, y)

    def part(self, img):
        """Přidá zdroj pohyblivé části pod hlavní obrázek (police zleva doprava); vrací [sx, sy]."""
        h, w = img.shape[:2]
        if self._px + w > self.w:
            self._px = 0
            self._py += self._shelf + 1
            self._shelf = 0
        pos = (self._px, self._py)
        self.parts.append((img, pos))
        self._px += w + 1
        self._shelf = max(self._shelf, h)
        return [pos[0], self.h + pos[1]]

    def add_flow(self, rect, img, speed, alpha=1.0):
        self.flow.append({"rect": [int(v) for v in rect], "src": self.part(img), "speed": speed, "alpha": alpha})

    def add_glow(self, rect, img, base=0.7, amp=0.25, freq=0.05, phase=0.0):
        self.glow.append({"rect": [int(v) for v in rect], "src": self.part(img), "base": base, "amp": amp,
                          "freq": freq, "phase": round(phase, 3)})

    def add_anim(self, rect, frames, ticks=4, phase=0):
        self.anim.append({"rect": [int(v) for v in rect], "src": [self.part(f) for f in frames], "ticks": ticks,
                          "phase": int(phase)})

    # --- výstup ---
    def image(self):
        ph = (self._py + self._shelf + 1) if self.parts else 0
        full = Canvas(self.w, self.h + ph)
        full.px[:self.h] = self.cv.px
        for img, (x, y) in self.parts:
            full.px[self.h + y:self.h + y + img.shape[0], x:x + img.shape[1]] = img
        return full

    def save(self, out_dir, colors):
        fname = f"{self.name}.png"
        full = self.image()
        save_layer(os.path.join(out_dir, fname), full, colors)
        e = {"img": fname, "factor": self.factor, "y": self.y}
        if self.parts:
            e["srcH"] = self.h
        e.update(self.meta)
        for k in ("flow", "glow", "anim"):
            if getattr(self, k):
                e[k] = getattr(self, k)
        return e, full


class FloorLayer:
    """Perspektivní podlaha (typ 'floor')."""

    def __init__(self, name, top, shade, width=1760, sub=8):
        self.name, self.top = name, top
        rgb, self.far, self.near, self.X, self.Z = flr.render(width, top, shade, sub)
        self.rgb = rgb
        self.w = width

    def save(self, out_dir, colors):
        fname = f"{self.name}.png"
        cv = Canvas(self.w, self.rgb.shape[0])
        cv.px = premul(self.rgb, np.ones(self.rgb.shape[:2], np.float32))
        save_layer(os.path.join(out_dir, fname), cv, colors)
        e = {"type": "floor", "img": fname, "y": self.top, "far": round(float(self.far), 4),
             "near": round(float(self.near), 4)}
        return e, cv


class Ctx:
    """Sdílené věci pro stavbu arény: karty (cache), náhoda, cesty."""

    def __init__(self, cards_dir, seed):
        self.cards_dir = cards_dir
        self.rng = np.random.default_rng(seed)
        self._cache = {}

    def card(self, name):
        if name not in self._cache:
            self._cache[name] = Card(os.path.join(self.cards_dir, name + ".npz"))
        return self._cache[name]

    def cards(self, prefix):
        names = sorted(f[:-4] for f in os.listdir(self.cards_dir) if f.startswith(prefix) and f.endswith(".npz"))
        return [self.card(n) for n in names]

    def prepared(self, name, ppm, mood, fog=None, flip=False):
        """Karta přeškálovaná na ppm, přesvícená podle nálady, volitelně se závojem (barva, míra)."""
        c = self.card(name).scaled(ppm)
        if flip:
            c = c.flipped()
        grade(c, mood, self.rng)
        if fog is not None:
            col, amt = fog
            c.rgb = c.rgb * (1 - amt) + np.asarray(col, np.float32) * amt
        return c


def split_pieces(card, min_gap=3, min_w=8):
    """Rozdělí kartu s více kusy (trsy trávy, kapradí) podle prázdných sloupců na samostatné karty."""
    cols = card.a.max(0) > 0.02
    pieces, x = [], 0
    w = len(cols)
    while x < w:
        if not cols[x]:
            x += 1
            continue
        x0 = x
        gap = 0
        while x < w and gap < min_gap:
            gap = gap + 1 if not cols[x] else 0
            x += 1
        x1 = x - gap
        if x1 - x0 >= min_w:
            c = card.copy()
            c.a, c.rgb, c.n, c.m = c.a[:, x0:x1], c.rgb[:, x0:x1], c.n[:, x0:x1], c.m[:, x0:x1]
            rows = np.nonzero(c.a.max(1) > 0.02)[0]
            c.anchor = np.array([(x1 - x0) / 2, rows[-1] + 1 if len(rows) else c.a.shape[0]], np.float32)
            pieces.append(c)
    return pieces


def scatter_row(layer, pool, rng, y, x0, x1, step, jitter=0.5, ydev=4.0, fog=None):
    """Řada předmětů z poolu (připravené karty) od x0 do x1 s krokem a náhodným rozptylem."""
    x = x0
    while x < x1:
        c = pool[rng.integers(len(pool))]
        if fog is not None:
            col, amt = fog
            c = c.copy()
            c.rgb = c.rgb * (1 - amt) + np.asarray(col, np.float32) * amt
        layer.put(c, x + rng.normal(0, step * jitter * 0.3), y + rng.normal(0, ydev))
        x += step * (1 - jitter / 2 + rng.random() * jitter)


def preview(layers, path, cam_x=480):
    """Náhled složené scény (bez bojovníků) při dané poloze kamery: emulace stage.js bez animací."""
    out = Canvas(VIEW_W, VIEW_H)
    for e, cv in layers:
        if e.get("front"):
            continue
        img = cv.px
        if e.get("type") == "floor":
            top = e["y"]
            rows = VIEW_H - top
            for r in range(rows):
                f = e["far"] + (e["near"] - e["far"]) * (r + 0.5) / rows
                sx = int(round((img.shape[1] - VIEW_W) / 2 + (cam_x - SPAN / 2) * f))
                sx = max(0, min(img.shape[1] - VIEW_W, sx))
                row = img[r:r + 1, sx:sx + VIEW_W]
                out.over(row, 0, top + r)
            continue
        h = e.get("srcH", img.shape[0])
        if e.get("repeat"):
            sx = int(cam_x * e["factor"]) % img.shape[1]
            tiled = np.concatenate([img[:h]] * (VIEW_W // img.shape[1] + 2), 1)
            out.over(tiled[:, sx:sx + VIEW_W], 0, e.get("y", 0))
            continue
        x = -cam_x * e["factor"]
        out.over(img[:h], x, e.get("y", 0))
        for p in e.get("flow", []) + e.get("glow", []):
            rx, ry, rw, rh = p["rect"]
            sx, sy = p["src"]
            a = p.get("alpha", p.get("base", 1.0))
            out.over(img[sy:sy + rh, sx:sx + rw] * a, x + rx, e.get("y", 0) + ry)
        for p in e.get("anim", []):
            rx, ry, rw, rh = p["rect"]
            sx, sy = p["src"][0]
            out.over(img[sy:sy + rh, sx:sx + rw], x + rx, e.get("y", 0) + ry)
    for e, cv in layers:
        if e.get("front"):
            h = e.get("srcH", cv.px.shape[0])
            out.over(cv.px[:h], -cam_x * e["factor"], e.get("y", 0))
    Image.fromarray(out.srgb8()[..., :3]).save(path)


def build(arena, ctx, out_root, colors, prev_dir):
    mod = importlib.import_module(ARENAS[arena])
    layers, meta = mod.build(ctx)
    out_dir = os.path.join(out_root, arena)
    os.makedirs(out_dir, exist_ok=True)
    entries, saved = [], []
    for L in layers:
        e, cv = L.save(out_dir, colors)
        entries.append(e)
        saved.append((e, cv))
        print(f"  {arena}/{e['img']}: {cv.w}x{cv.h} {os.path.getsize(os.path.join(out_dir, e['img'])) // 1024} kB", flush=True)
    doc = {"id": arena, **meta, "layers": entries}
    with open(os.path.join(out_dir, "arena.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    if prev_dir:
        os.makedirs(prev_dir, exist_ok=True)
        # náhled z uložených (kvantovaných) PNG, aby odpovídal hře
        q = []
        for e, _ in saved:
            im = np.asarray(Image.open(os.path.join(out_dir, e["img"])).convert("RGBA"), np.float32) / 255
            from paint import to_lin
            cv = Canvas(im.shape[1], im.shape[0])
            cv.px = premul(to_lin(im[..., :3]), im[..., 3])
            q.append((e, cv))
        for cam in (0, 480, 960):
            preview(q, os.path.join(prev_dir, f"{arena}_cam{cam}.png"), cam)
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arenas", nargs="*")
    ap.add_argument("--cards", default="/home/claude/cache/arena_cards")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "..", "assets", "arenas"))
    ap.add_argument("--colors", type=int, default=128)
    ap.add_argument("--preview", default="")
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    for arena in a.arenas or list(ARENAS):
        print("aréna", arena, flush=True)
        build(arena, Ctx(a.cards, a.seed), os.path.abspath(a.out), a.colors, a.preview)


if __name__ == "__main__":
    main()
