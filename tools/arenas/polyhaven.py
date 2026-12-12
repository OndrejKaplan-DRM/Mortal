"""Stažení zdrojů z Poly Haven (CC0) pro továrnu arén: HDRI, modely glTF 1k, textury 1k; každý stažený soubor
se zapíše do tools/arenas/sources3d.json (původ pro credits.json). Mezipaměť: PH (mimo repo)."""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.environ.get("MORTAL_PH_CACHE", "/home/claude/cache/ph")
API = "https://api.polyhaven.com"
LOG = os.path.join(HERE, "sources3d.json")  # v repu: z něj se skládají credits


def _get(url, path):
    if os.path.exists(path):
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "mortal-arena-factory/0.2"})
    with urllib.request.urlopen(req, timeout=180) as r, open(path + ".part", "wb") as fh:
        fh.write(r.read())
    os.replace(path + ".part", path)
    return path


def _files(name):
    with urllib.request.urlopen(urllib.request.Request(f"{API}/files/{name}", headers={"User-Agent": "mortal"}), timeout=60) as r:
        return json.load(r)


def _log(name, kind, url):
    log = json.load(open(LOG)) if os.path.exists(LOG) else []
    if not any(x["name"] == name and x["kind"] == kind for x in log):
        log.append({"name": name, "kind": kind, "url": url, "license": "CC0-1.0", "author": "Poly Haven"})
        json.dump(log, open(LOG, "w"), indent=1)


def ph_hdri(name, res="2k"):
    path = f"{PH}/hdris/{name}_{res}.hdr"
    if not os.path.exists(path):
        h = _files(name)["hdri"][res]["hdr"]
        _get(h["url"], path)
        _log(name, "hdri", h["url"])
    return path


MAX_MODEL_MB = 120  # větší modely (pine_tree_01 914 MB, fir_tree_01 465 MB) se do scény nevejdou do paměti


def ph_model(name):
    base = f"{PH}/models/{name}"
    path = os.path.join(base, f"{name}_1k.gltf")
    if os.path.isdir(base):
        mb = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(base) for f in fs) / 1e6
        if mb > MAX_MODEL_MB:
            raise ValueError(f"model {name} má {mb:.0f} MB (> {MAX_MODEL_MB}); použij K.fir() nebo menší model")
    if not os.path.exists(path):
        g = _files(name)["gltf"]["1k"]["gltf"]
        mb = (g.get("size", 0) + sum(inc.get("size", 0) for inc in g.get("include", {}).values())) / 1e6
        if mb > MAX_MODEL_MB:
            raise ValueError(f"model {name} má {mb:.0f} MB (> {MAX_MODEL_MB})")
        _get(g["url"], os.path.join(base, os.path.basename(g["url"])))
        for rel, inc in g.get("include", {}).items():
            _get(inc["url"], os.path.join(base, rel))
        _log(name, "model", g["url"])
        path = os.path.join(base, os.path.basename(g["url"]))
    return path


def ph_texture(name, maps=("diff", "nor_gl", "rough")):
    out = {}
    files = None
    for m in maps:
        path = f"{PH}/textures/{name}_{m}_1k.jpg"
        if not os.path.exists(path):
            files = files or _files(name)
            key = {"diff": ["Diffuse", "diff"], "nor_gl": ["nor_gl"], "rough": ["Rough", "rough"], "disp": ["Displacement", "disp"]}[m]
            k = next((x for x in key if x in files), None)
            if k is None:
                continue
            f = files[k]["1k"].get("jpg") or files[k]["1k"].get("png")
            _get(f["url"], path)
            _log(name, "texture", f["url"])
        out[m] = path
    return out
