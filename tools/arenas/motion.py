"""Pohyb v aréně po renderu 3D scény (bez Blenderu): dýchající mlha, kmitání vegetace ve větru, třpyt hvězd,
dýchání celé vrstvy (polární záře, koróna). Recept je v META["motion"] scény (tools/arenas/scenes/<id>.py), takže
render (scene3d.py ho volá na konci) i dodatečná úprava dávají totéž. Opakované spuštění je bezpečné: vytvořené
vrstvy a části nese značka "gen" a před novým během se odeberou.

python3 tools/arenas/motion.py <id…>   (aplikuje na hotové assets/arenas/<id>, obnoví i ostatní klíče META)

META["motion"] = {
  "mist":    [{"after": "far", "y": [170, 300], "color": [r, g, b], "alpha": 0.4, "pulse": [base, amp, freq], "factor": f?}],
  "sway":    [{"layer": "forest", "amp": 1.6, "freq": 0.025, "rows": [0, 230]}],
  "twinkle": [{"layer": "sky", "n": 16, "rows": [0, 150], "color": [1, 1, 1]}],
  "pulse":   [{"layer": "aurora", "pulse": [0.75, 0.25, 0.012]}],
}
"""
import importlib
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "arenas")
VIEW_W, VIEW_H, STAGE_W = 640, 360, 1600


def layer_w(f):
    return int(round(VIEW_W + (STAGE_W - VIEW_W) * f))


def band_of(L):
    """Jméno pásu z názvu souboru vrstvy (l3_spires.png → spires, m1_mist.png → mist)."""
    return L["img"].split("_", 1)[1].rsplit(".", 1)[0] if "_" in L["img"] else L["img"]


def mist_img(w, y0, y1, color, alpha, seed):
    """Pás mlhy: měkký svislý profil × vodorovné chomáče (nízké frekvence), alfa v 24 stupních (malé PNG)."""
    rng = np.random.default_rng(seed)
    yy = np.arange(VIEW_H, dtype=np.float32)[:, None]
    x = np.arange(w, dtype=np.float32)[None, :]
    mid, half = (y0 + y1) / 2, max(1.0, (y1 - y0) / 2)
    prof = np.clip(1 - np.abs(yy - mid) / half, 0, 1) ** 1.6
    n = np.zeros((VIEW_H, w), np.float32)
    for fx, fy, a in ((1 / 210, 1 / 46, 1.0), (1 / 97, 1 / 27, 0.5), (1 / 41, 1 / 15, 0.25)):
        p0, p1 = rng.uniform(0, 6.283, 2)
        n += a * np.sin(x * 6.283 * fx + np.sin(yy * 6.283 * fy + p0) * 1.7 + p1)
    n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    A = np.round(prof * (0.3 + 0.7 * n) * alpha * 24) / 24
    rgba = np.zeros((VIEW_H, w, 4), np.uint8)
    rgba[..., :3] = (np.array(color) * 255).astype(np.uint8)
    rgba[..., 3] = (A * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def star_sprite(color, size=7):
    c = (size - 1) / 2
    yy, xx = np.mgrid[0:size, 0:size]
    d2 = (yy - c) ** 2 + (xx - c) ** 2
    a = np.exp(-d2 / 3.0) + 0.6 * np.exp(-((yy - c) ** 2) / 0.4) * np.exp(-((xx - c) ** 2) / 6) \
        + 0.6 * np.exp(-((xx - c) ** 2) / 0.4) * np.exp(-((yy - c) ** 2) / 6)
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., :3] = (np.array(color) * 255).astype(np.uint8)
    rgba[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return rgba


def clean(doc, out_dir):
    """Odebere výsledky minulého běhu (vrstvy mlhy, třpyt, kmitání), aby šlo pouštět opakovaně."""
    keep = []
    for L in doc["layers"]:
        if L.get("gen") == "mist":
            p = os.path.join(out_dir, L["img"])
            if os.path.exists(p):
                os.remove(p)
            continue
        for k in ("sway", "pulse"):
            if isinstance(L.get(k), dict) and L[k].get("gen"):
                del L[k]
        if any(g.get("gen") for g in L.get("glow", [])):
            L["glow"] = [g for g in L["glow"] if not g.get("gen")] or None
            if L["glow"] is None:
                del L["glow"]
            base = L.pop("genBase", None)
            if base:
                p = os.path.join(out_dir, L["img"])
                im = Image.open(p)
                im.crop((0, 0, im.width, base)).save(p)
                if base == L.get("srcH") and not L.get("flow") and not L.get("anim") and not L.get("glow"):
                    del L["srcH"]
        keep.append(L)
    doc["layers"] = keep


def twinkle(L, spec, out_dir, seed):
    p = os.path.join(out_dir, L["img"])
    im = Image.open(p).convert("RGBA")
    if L.get("srcH") and L["srcH"] != im.height:
        raise SystemExit(f"{L['img']}: třpyt jen na vrstvě bez pohyblivých částí")
    rng = np.random.default_rng(seed)
    px = np.asarray(im)
    r0, r1 = spec.get("rows", [0, 160])
    lum = px[r0:r1, :, :3].astype(np.float32).mean(axis=2)
    ys, xs = np.unravel_index(np.argsort(lum, axis=None)[::-1][: spec.get("n", 14) * 6], lum.shape)
    picks = []
    for y, x in zip(ys, xs):  # nejjasnější hvězdy, ne těsně vedle sebe
        if all(abs(x - a) + abs(y - b) > 24 for a, b in picks):
            picks.append((x, y))
        if len(picks) >= spec.get("n", 14):
            break
    spr = star_sprite(spec.get("color", [1, 1, 1]))
    h = im.height
    full = Image.new("RGBA", (im.width, h + spr.shape[0] + 1))
    full.paste(im, (0, 0))
    full.paste(Image.fromarray(spr, "RGBA"), (0, h + 1))
    full.save(p)
    L["genBase"] = h
    L["srcH"] = h
    s = spr.shape[0]
    L.setdefault("glow", [])
    for i, (x, y) in enumerate(picks):
        L["glow"].append({"rect": [int(x) - s // 2, int(y) + r0 - s // 2, s, s], "src": [0, h + 1], "base": 0.35,
                          "amp": 0.6, "freq": round(float(rng.uniform(0.03, 0.11)), 3), "phase": round(float(rng.uniform(0, 6.28)), 2),
                          "gen": 1})


def apply(out_dir, meta):
    """Aplikuje META (všechny klíče kromě seed a motion) a META["motion"] na hotovou arénu."""
    path = os.path.join(out_dir, "arena.json")
    doc = json.load(open(path))
    clean(doc, out_dir)
    doc.pop("motion", None)  # recept pohybu patří do scény, ne do arena.json
    for k, v in meta.items():
        if k not in ("seed", "motion"):
            doc[k] = v
    mo = meta.get("motion", {})
    seed = meta.get("seed", 1)
    for L in doc["layers"]:
        b = band_of(L)
        for s in mo.get("sway", []):
            if b.startswith(s["layer"]):
                L["sway"] = {"amp": s.get("amp", 1.5), "freq": s.get("freq", 0.025), "rows": s.get("rows", [0, 240]), "gen": 1}
        for s in mo.get("pulse", []):
            if b.startswith(s["layer"]):
                base, amp, freq = s["pulse"]
                L["pulse"] = {"base": base, "amp": amp, "freq": freq, "gen": 1}
    for i, s in enumerate(mo.get("twinkle", [])):
        L = next(x for x in doc["layers"] if band_of(x).startswith(s["layer"]))
        twinkle(L, s, out_dir, seed + i)
    for i, s in enumerate(mo.get("mist", [])):
        at = next(j for j, x in enumerate(doc["layers"]) if band_of(x).startswith(s["after"]))
        f = s.get("factor", doc["layers"][at].get("factor", 0.1))
        name = f"m{i}_mist.png"
        mist_img(layer_w(f), *s["y"], s.get("color", [0.8, 0.82, 0.86]), s.get("alpha", 0.35), seed * 7 + i).save(os.path.join(out_dir, name))
        base, amp, freq = s.get("pulse", [0.75, 0.25, 0.012])
        doc["layers"].insert(at + 1, {"img": name, "factor": f, "y": 0, "pulse": {"base": base, "amp": amp, "freq": freq, "phase": i * 1.3},
                                      "gen": "mist"})
    json.dump(doc, open(path, "w"), ensure_ascii=False)
    moving = sum(1 for L in doc["layers"] if any(L.get(k) for k in ("flow", "glow", "anim", "pulse", "sway", "scroll")))
    print(f"  pohyb {meta.get('id')}: {len(doc['layers'])} vrstev, {moving} pohyblivých")


def main():
    sys.path.insert(0, os.path.join(HERE, "scenes"))
    for arena in sys.argv[1:]:
        mod = importlib.import_module(arena.replace("-", "_"))
        apply(os.path.abspath(os.path.join(OUT, arena)), mod.META)


if __name__ == "__main__":
    main()
