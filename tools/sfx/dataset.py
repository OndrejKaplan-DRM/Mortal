"""Zvukový dataset: z balíčků OpenGameArt (packs.py) udělá assets/sfx/<kategorie>/*.ogg a manifest.json.

python3 -I tools/sfx/dataset.py --src /home/claude/dl/oga/files [--out assets/sfx] [--only slug ...]

Každý zvuk: mono 44,1 kHz, ořez ticha, špička -1 dBFS (ambient -3 dBFS), Ogg Opus 40 kb/s (ambient 28 kb/s, max 24 s,
ostatní max 8 s). Soubory s více zvuky (split) se dělí podle ticha. Stejný zvuk v několika formátech se bere
jednou (wav > flac > ogg > mp3). Vlastní zvuky (own: true, z tts.py a synth.py) v manifestu zůstávají.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packs import PACKS  # noqa: E402

SR = 44100
WIN = SR // 100  # 10 ms
AUDIO = (".wav", ".flac", ".ogg", ".mp3")
PREF = {".wav": 0, ".flac": 1, ".ogg": 2, ".mp3": 3}
FORMAT_DIR = re.compile(r"(^|[^a-z])(ogg|mp3|wav|flac)([^a-z]|$)", re.I)


def decode(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace")[:200])
    return np.frombuffer(r.stdout, np.float32).copy()


def encode(x, path, kbps):
    """Ogg Opus (prohlížeče i Electron ho dekódují; ve stejné kvalitě asi o 40 % menší než Vorbis)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-ar", "48000", "-c:a", "libopus", "-b:a", f"{kbps}k", "-vbr", "on", "-application", "audio",
                        path], input=x.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace")[:200])


def envelope(x):
    n = len(x) // WIN
    return np.sqrt((x[:n * WIN].reshape(n, WIN) ** 2).mean(1) + 1e-12) if n else np.zeros(1)


def fade(y, ms_in=3, ms_out=20):
    a, b = min(len(y), SR * ms_in // 1000), min(len(y), SR * ms_out // 1000)
    if a:
        y[:a] *= np.linspace(0, 1, a)
    if b:
        y[-b:] *= np.linspace(1, 0, b)
    return y


def trim(x, thr_db=-50.0):
    e = envelope(x)
    idx = np.nonzero(e > e.max() * 10 ** (thr_db / 20))[0]
    if not len(idx):
        return x[:0]
    a = max(0, (idx[0] - 1) * WIN)
    b = min(len(x), (idx[-1] + 6) * WIN)
    return fade(x[a:b].copy())


def split(x, thr_db=-36.0, min_sil=0.22, min_len=0.12):
    """Rozdělí nahrávku s více zvuky podle ticha."""
    e = envelope(x)
    on = e > e.max() * 10 ** (thr_db / 20)
    segs, i, n = [], 0, len(on)
    while i < n:
        if not on[i]:
            i += 1
            continue
        j, sil = i, 0
        while j < n and sil < min_sil * 100:
            sil = sil + 1 if not on[j] else 0
            j += 1
        end = j - sil
        if end - i >= min_len * 100:
            segs.append(x[max(0, (i - 2) * WIN):min(len(x), (end + 6) * WIN)].copy())
        i = j
    return segs


def peak_norm(x, db):
    p = float(np.abs(x).max()) if len(x) else 0.0
    return x * (10 ** (db / 20) / p) if p > 1e-6 else x


def slug_name(s, n=40):
    """ASCII jméno; dlouhé se krátí uprostřed, aby zůstalo číslo varianty na konci."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    if len(s) > n:
        s = s[:n - 14].rstrip("_") + "_" + s[-13:].lstrip("_")
    return s or "x"


def gather(pack, src):
    """Zvukové soubory balíčku, jeden na zvuk (nejlepší formát)."""
    root = os.path.join(src, pack["slug"])
    best = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            ext = os.path.splitext(f)[1].lower()
            if ext not in AUDIO or f.startswith("._") or "__MACOSX" in dp:
                continue
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, root)
            if pack["include"] and not re.search(pack["include"], rel):
                continue
            if pack["exclude"] and re.search(pack["exclude"], rel):
                continue
            stem = f
            while os.path.splitext(stem)[1].lower() in AUDIO:
                stem = os.path.splitext(stem)[0]
            dirs = [d for d in os.path.dirname(rel).split(os.sep) if d and d != "x" and not FORMAT_DIR.search(d)]
            key = "/".join(dirs + [stem]).lower()
            if key not in best or PREF[ext] < PREF[best[key]["ext"]]:
                best[key] = {"full": full, "rel": rel, "ext": ext, "dirs": dirs, "stem": stem}
    items = sorted(best.values(), key=lambda t: t["rel"])
    multi = len({tuple(i["dirs"][-1:]) for i in items}) > 1
    for it in items:
        tail = it["dirs"][-1:] if multi else []
        it["name"] = slug_name("_".join(tail + [it["stem"]]))
    return items


def process(pack, it, out):
    try:
        x = decode(it["full"])
    except RuntimeError as e:
        print("  přeskočeno", it["rel"], str(e)[:80])
        return []
    parts = split(x) if pack["split"] else [x]
    res = []
    for k, p in enumerate(parts):
        y = trim(p)
        cap = SR * (24 if pack["long"] else 8)
        if len(y) > cap:
            y = fade(y[:cap].copy(), 3, 300)
        if len(y) < SR * 0.04:
            continue
        y = peak_norm(y, -3.0 if pack["long"] else -1.0)
        suffix = f"_{k + 1:02d}" if len(parts) > 1 else ""
        rel = f"{pack['category']}/{pack['short']}_{it['name']}{suffix}.ogg"
        encode(y, os.path.join(out, rel), 28 if pack["long"] else 40)
        res.append({"file": rel, "category": pack["category"], "license": pack["license"], "author": pack["author"],
                    "source": pack["url"], "orig": it["rel"] + (f"#{k + 1}" if len(parts) > 1 else ""),
                    "dur": round(len(y) / SR, 3), "tags": pack["tags"]})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="/home/claude/dl/oga/files")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sfx"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    mpath = os.path.join(out, "manifest.json")
    old = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {"sounds": []}
    keep = [s for s in old.get("sounds", []) if s.get("own") or (a.only and not any(s.get("source", "").endswith(o) for o in a.only))]
    for s in old.get("sounds", []):  # soubory přestavovaných balíčků pryč (mohly změnit kategorii či dělení)
        if s not in keep and os.path.exists(os.path.join(out, s["file"])):
            os.remove(os.path.join(out, s["file"]))
    jobs = []
    for pack in PACKS:
        if a.only and pack["slug"] not in a.only:
            continue
        for it in gather(pack, a.src):
            jobs.append((pack, it))
    used = {s["file"] for s in keep}
    for pack, it in jobs:  # jedinečná jména napříč balíčky
        base, k = it["name"], 1
        while f"{pack['category']}/{pack['short']}_{it['name']}.ogg" in used:
            k += 1
            it["name"] = f"{base}_{k}"
        used.add(f"{pack['category']}/{pack['short']}_{it['name']}.ogg")
    sounds = []
    with ThreadPoolExecutor(a.jobs) as ex:
        for res in ex.map(lambda j: process(j[0], j[1], out), jobs):
            sounds.extend(res)
    allsounds = sorted(keep + sounds, key=lambda s: s["file"])
    files = [s["file"] for s in allsounds]
    if len(files) != len(set(files)):
        raise SystemExit("kolize jmen v manifestu: " + str([f for f in set(files) if files.count(f) > 1][:5]))
    for dp, _, fs in os.walk(out):  # osiřelé soubory (stará jména) pryč, jen .ogg v podsložkách
        for f in fs:
            rel = os.path.relpath(os.path.join(dp, f), out).replace(os.sep, "/")
            if f.endswith(".ogg") and "/" in rel and rel not in set(files):
                os.remove(os.path.join(dp, f))
    cats = {}
    for s in allsounds:
        cats[s["category"]] = cats.get(s["category"], 0) + 1
    doc = {"about": "Zvukový dataset MORTAL: každý soubor s licencí, autorem a zdrojem. Vyrábí tools/sfx/dataset.py, "
                    "tts.py a synth.py.", "count": len(allsounds), "categories": dict(sorted(cats.items())),
           "sounds": allsounds}
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=0)
    size = sum(os.path.getsize(os.path.join(out, s["file"])) for s in allsounds)
    print(f"zvuků {len(allsounds)} ({len(sounds)} nově), {size / 1e6:.1f} MB, kategorie {cats}")


if __name__ == "__main__":
    main()
