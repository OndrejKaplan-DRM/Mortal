"""Forge – jedno místo pro všechny továrny MORTAL (postavy, pohyby, arény, zvuky, frame data, build).

python3 tools/forge/forge.py list [--json]
python3 tools/forge/forge.py run <recept> [argumenty…] [--dry]
Prohlížečová část: Forge v dev režimu hry (F1), záložka Factory volá tentýž seznam přes tools/forge/server.mjs.

Python pro Blender (bpy 5.2.2, scipy, scikit-image): proměnná MORTAL_BPY, jinak /home/claude/venv-bl/bin/python,
jinak aktuální interpret. Recepty jen skládají příkazy existujících skriptů; nic nepíšou samy.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_VENV = "/home/claude/venv-bl/bin/python"
BPY = os.environ.get("MORTAL_BPY") or (_VENV if os.path.exists(_VENV) else sys.executable)
PY = sys.executable
NODE = "node"
SAFE = re.compile(r"^[A-Za-z0-9_.,:=+-]+$")


def _fighter(a):
    fid = a[0]
    return [[BPY, "tools/fighters/render.py", fid, "--samples", "16", "--resume"], [BPY, "tools/fighters/pack.py", fid]]


def _anim(a):
    fid, anims = a[0], a[1]
    return [[BPY, "tools/fighters/render.py", fid, "--samples", "16", "--anims", anims], [BPY, "tools/fighters/pack.py", fid]]


RECIPES = {
    # name: (popis, argumenty, funkce argumenty → seznam příkazů)
    "look": ("náhled kostýmu postavy z více úhlů (/tmp/look_<id>.png)", "<id> [--poses stance:0,HK:4]",
             lambda a: [[BPY, "tools/fighters/lookdev.py", *a]]),
    "fighter": ("postava celá: render všech pohybů (pokračuje, kde skončil) + atlas a palety", "<id>", _fighter),
    "anim": ("jen vybrané pohyby postavy znovu + atlas (ladění pohybu)", "<id> <anim,anim>", _anim),
    "pack": ("jen přebalit atlas a palety z hotových renderů", "<id>", lambda a: [[BPY, "tools/fighters/pack.py", *a]]),
    "arena": ("aréna z 3D scény do assets/arenas/<id> + náhledy", "<id> [--samples 24]",
              lambda a: [[BPY, "tools/arenas/scene3d.py", *a]]),
    "arena-preview": ("aréna jen jako náhled (do /tmp/forge-arena, hra se nemění)", "<id>",
                      lambda a: [[BPY, "tools/arenas/scene3d.py", *a, "--samples", "8", "--out", "/tmp/forge-arena",
                                  "--preview", "/tmp/forge-arena/preview"]]),
    "ambience": ("zvuky prostředí syntézou + zvuková banka", "", lambda a: [[BPY, "tools/sfx/ambgen.py"], [PY, "tools/sfx/bank.py"]]),
    "bank": ("zvuková banka assets/sfx/bank.json z tools/sfx/bank.py", "", lambda a: [[PY, "tools/sfx/bank.py"]]),
    "tts": ("hlasatel: vybrané hlášky znovu (Kokoro)", "<klíč,klíč>", lambda a: [[PY, "tools/sfx/tts.py", "--only", *a]]),
    "frames": ("frame data ze simulace → docs/FRAMEDATA.md", "[id…]", lambda a: [[NODE, "tools/forge/framedata.mjs", *a]]),
    "build": ("hra do dist/ (esbuild)", "", lambda a: [[NODE, "tools/build.mjs"]]),
    "test": ("jednotkové testy (data, mechaniky, arény, zvuky)", "", lambda a: [[NODE, "test/run.mjs", "unit"]]),
}


def commands(name, args):
    if name not in RECIPES:
        raise SystemExit(f"neznámý recept: {name} (python3 tools/forge/forge.py list)")
    bad = [x for x in args if not SAFE.match(x)]
    if bad:
        raise SystemExit(f"nepovolené znaky v argumentech: {bad}")
    need = RECIPES[name][1].count("<")
    if len(args) < need:
        raise SystemExit(f"{name} potřebuje: {RECIPES[name][1]}")
    return RECIPES[name][2](args)


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] == "list":
        rows = [{"name": k, "what": v[0], "args": v[1]} for k, v in RECIPES.items()]
        if "--json" in argv:
            print(json.dumps(rows, ensure_ascii=False))
        else:
            for r in rows:
                print(f"{r['name']:14} {r['args']:32} {r['what']}")
        return
    if argv[0] != "run" or len(argv) < 2:
        raise SystemExit(__doc__)
    dry = "--dry" in argv
    args = [x for x in argv[2:] if x != "--dry"]
    for cmd in commands(argv[1], args):
        print("$", " ".join(cmd), flush=True)
        if dry:
            continue
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            raise SystemExit(r.returncode)
    print("forge: hotovo", flush=True)


if __name__ == "__main__":
    main()
