"""Stáhne CC0 assety z Poly Haven pro továrnu arén (mimo git): modely glTF 1k, HDRI 2k, textury 1k.

python3 tools/arenas/fetch_ph.py [--dest /home/claude/cache/ph]
Seznam je v ASSETS; každý stažený soubor se zapíše do <dest>/sources.json (URL, md5, licence CC0).
"""
import argparse
import hashlib
import json
import os
import urllib.request

ASSETS = {
    "models": ["fir_tree_01", "island_tree_02", "fern_02", "boulder_01", "coastal_cliff_02", "dead_tree_trunk", "grass_medium_01", "pine_tree_01",
               "rock_face_01", "rock_face_02", "namaqualand_cliff_02", "bull_head", "gothic_statue", "stone_fire_pit"],
    "hdris": ["belfast_sunset_puresky", "kloppenheim_02_puresky", "the_sky_is_on_fire"],
    "textures": ["brown_mud_leaves_01", "cobblestone_floor_04", "snow_02", "castle_wall_slates", "aerial_rocks_02", "forest_leaves_02",
                 "burned_ground_01", "cracked_red_ground", "dark_rock"],
}
API = "https://api.polyhaven.com"


def get(url, path):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "mortal-arena-factory/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as fh:
        fh.write(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="/home/claude/cache/ph")
    a = ap.parse_args()
    log = []
    for kind, names in ASSETS.items():
        for name in names:
            with urllib.request.urlopen(urllib.request.Request(f"{API}/files/{name}", headers={"User-Agent": "mortal"}), timeout=60) as r:
                files = json.load(r)
            if kind == "models":
                g = files["gltf"]["1k"]["gltf"]
                base = os.path.join(a.dest, "models", name)
                get(g["url"], os.path.join(base, os.path.basename(g["url"])))
                for rel, inc in g.get("include", {}).items():
                    get(inc["url"], os.path.join(base, rel))
                log.append({"name": name, "kind": kind, "url": g["url"]})
            elif kind == "hdris":
                h = files["hdri"]["2k"]["hdr"]
                get(h["url"], os.path.join(a.dest, "hdris", f"{name}_2k.hdr"))
                log.append({"name": name, "kind": kind, "url": h["url"], "md5": h.get("md5")})
            else:
                d = files["Diffuse"]["1k"]["jpg"] if "Diffuse" in files else files["diff"]["1k"]["jpg"]
                get(d["url"], os.path.join(a.dest, "textures", f"{name}_diff_1k.jpg"))
                log.append({"name": name, "kind": kind, "url": d["url"], "md5": d.get("md5")})
            print("ok", kind, name, flush=True)
    for x in log:
        x["license"] = "CC0-1.0"
        x["author"] = "Poly Haven"
    with open(os.path.join(a.dest, "sources.json"), "w") as fh:
        json.dump(log, fh, indent=1)


if __name__ == "__main__":
    main()
