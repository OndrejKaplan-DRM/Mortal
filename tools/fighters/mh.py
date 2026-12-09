"""MakeHuman hm08 (CC0, MPFB2 data) bez Blenderu: načtení sítě, makro morfy, klouby kostry.

Data: /home/claude/cache/mpfb2/src/mpfb/data (stáhne tools/fetch_sources.py, commit v SOURCES.md).
Souřadnice: OBJ je v decimetrech, Y nahoru, postava hledí k +Z. Ven dáváme metry v Blenderu:
X vpravo (levá strana postavy), -Y dopředu (ke kameře), Z nahoru.
"""
import gzip
import itertools
import json
import os

import numpy as np

DATA = os.environ.get("MPFB_DATA", "/home/claude/cache/mpfb2/src/mpfb/data")
BODY_LAST = 13379  # vrcholy 0..13379 jsou tělo, zbytek pomocné sítě a kloubové kostky


def to_blender(v):
    """OBJ (dm, Y nahoru, +Z vpřed) -> Blender (m, Z nahoru, -Y vpřed)."""
    v = np.asarray(v, dtype=np.float64)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], axis=-1) * 0.1


def load_obj(path=None):
    path = path or os.path.join(DATA, "3dobjs", "base.obj")
    verts, faces, groups = [], [], []
    cur = None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                verts.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("g "):
                cur = line[2:].strip()
            elif line.startswith("f "):
                faces.append([int(p.split("/")[0]) - 1 for p in line.split()[1:]])
                groups.append(cur)
    return np.array(verts), faces, groups


def vertex_groups():
    with open(os.path.join(DATA, "mesh_metadata", "basemesh_vertex_groups.json")) as fh:
        raw = json.load(fh)
    out = {}
    for name, ranges in raw.items():
        idx = []
        for r in ranges:
            idx.extend(range(r[0], r[1] + 1))
        out[name] = np.array(idx, dtype=np.int64)
    return out


def read_target(rel):
    path = os.path.join(DATA, "targets", rel)
    idx, d = [], []
    with gzip.open(path, "rt") as fh:
        for line in fh:
            p = line.split()
            if len(p) == 4 and not line.startswith("#"):
                idx.append(int(p[0]))
                d.append([float(p[1]), float(p[2]), float(p[3])])
    return np.array(idx, dtype=np.int64), np.array(d)


def _parts(spec, value):
    """Váhy nízké/vysoké hodnoty podle macro.json (lineární v rámci části)."""
    out = {}
    for part in spec["parts"]:
        if part["lowest"] <= value <= part["highest"]:
            t = (value - part["lowest"]) / (part["highest"] - part["lowest"])
            t = min(1.0, max(0.0, t))
            out[part["low"]] = out.get(part["low"], 0.0) + 1.0 - t
            out[part["high"]] = out.get(part["high"], 0.0) + t
            break
    return out


def macro_targets(p):
    """Seznam (cesta, váha) pro makro posuvníky. p: gender, age, muscle, weight, height, proportions, race{}."""
    with open(os.path.join(DATA, "targets", "macrodetails", "macro.json")) as fh:
        spec = json.load(fh)["macrotargets"]
    w = {k: _parts(spec[k], p[k]) for k in ("gender", "age", "muscle", "weight", "height", "proportions")}
    out = []
    for g, a, m, wt in itertools.product(w["gender"], w["age"], w["muscle"], w["weight"]):
        base = w["gender"][g] * w["age"][a] * w["muscle"][m] * w["weight"][wt]
        if base < 1e-4:
            continue
        out.append((f"macrodetails/universal-{g}-{a}-{m}-{wt}.target.gz", base))
        for hk, hv in w["height"].items():
            if hk and hv * base > 1e-4:
                out.append((f"macrodetails/height/{g}-{a}-{m}-{wt}-{hk}.target.gz", hv * base))
        for pk, pv in w["proportions"].items():
            if pk and pv * base > 1e-4:
                out.append((f"macrodetails/proportions/{g}-{a}-{m}-{wt}-{pk}.target.gz", pv * base))
    for race, rw in p.get("race", {"caucasian": 1.0}).items():
        for g, a in itertools.product(w["gender"], w["age"]):
            ww = rw * w["gender"][g] * w["age"][a]
            if ww > 1e-4:
                out.append((f"macrodetails/{race}-{g}-{a}.target.gz", ww))
    return out


def build_vertices(params, extra=()):
    """Vrátí morfované vrcholy (OBJ jednotky) pro makro parametry + další cíle [(cesta, váha)]."""
    verts, faces, groups = load_obj()
    v = verts.copy()
    for rel, wgt in list(macro_targets(params)) + list(extra):
        path = os.path.join(DATA, "targets", rel)
        if not os.path.exists(path):
            raise FileNotFoundError(rel)
        idx, d = read_target(rel)
        if len(idx):  # průměrné kombinace jsou prázdné: tvar nese cíl rasy/pohlaví/věku
            v[idx] += wgt * d
    return v, faces, groups


def joint_positions(v_obj, rig, vg):
    """Hlavy a ocasy kostí v Blender souřadnicích podle strategií CUBE/MEAN/VERTEX."""
    vb = to_blender(v_obj)

    def pos(spec):
        s = spec["strategy"]
        if s == "CUBE":
            return vb[vg[spec["cube_name"]]].mean(axis=0)
        if s == "MEAN":
            return vb[np.array(spec["vertex_indices"])].mean(axis=0)
        if s == "VERTEX":
            return vb[spec["vertex_index"]]
        raise ValueError(s)

    return {name: (pos(b["head"]), pos(b["tail"])) for name, b in rig.items()}


def load_rig(kind="cmu_mb"):
    with open(os.path.join(DATA, "rigs", "standard", f"rig.{kind}.json")) as fh:
        rig = json.load(fh)
    with open(os.path.join(DATA, "rigs", "standard", f"weights.{kind}.json")) as fh:
        weights = json.load(fh)["weights"]
    with open(os.path.join(DATA, "poses", f"{kind}_fk", "t-pose.json")) as fh:
        tpose = json.load(fh)["bone_rotations"]
    return rig, weights, tpose
