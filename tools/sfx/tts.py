"""Hlasatel MORTAL: anglické hlášky syntetizované modelem Kokoro-82M (Apache-2.0) přes kokoro-onnx, zhrublé
(posun výšky dolů), s ozvěnou arény a kompresí. Výstup assets/sfx/announcer_tts/<hlas>_<klíč>.ogg + záznamy
v manifest.json (own: true).

python3 tools/sfx/tts.py [--model /home/claude/cache/kokoro] [--voices am_onyx bm_george]
Model (325 MB) a hlasy se stahují z github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0), mimo git.
"""
import argparse
import json
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "sfx")
# klíč -> text, nebo ("ph", IPA) pro jména, která anglický převod zkomolí (Dzich = /dzɪx/, česky)
LINES = {
    "fight": "Fight!", "round1": "Round one!", "round2": "Round two!", "round3": "Round three!",
    "round4": "Round four!", "round5": "Round five!", "final_round": "Final round!",
    "finish_him": "Finish him!", "finish_her": "Finish her!", "fatality": "Fatality!", "animality": "Animality!",
    "flawless": "Flawless victory!", "wins": "Wins!", "vs": "Versus!", "draw": "Draw!", "double_ko": "Double knockout!",
    "name_attila": "Bigot Attila Devast!", "attila_wins": "Bigot Attila Devast wins!",
    "name_dzich": ("ph", "dzˈɪx!"), "dzich_wins": ("ph", "dzˈɪx wˈɪnz!"),
    "name_sarka": "Vesna!", "sarka_wins": "Vesna wins!",
    "name_behemoth": "Behemoth!", "behemoth_wins": "Behemoth wins!", "realms": "Blood of the Realms!",
    "p1_wins": "Player one wins!", "p2_wins": "Player two wins!", "excellent": "Excellent!", "outstanding": "Outstanding!",
    "superb": "Superb!", "brutal": "Brutal!", "choose": "Choose your warrior!", "tournament": "Tournament!",
    "ready": "Ready?", "begin": "Begin!", "game_over": "Game over!", "continue": "Continue?", "mortal": "Mortal!",
    "time": "Time!", "victory": "Victory!", "defeat": "Defeat!", "combo": "Combo!", "training": "Training!",
    "versus_mode": "Versus mode!", "endurance": "Endurance!",
    # mechaniky 2026-12-11 (parafráze MK a SF)
    "overkill": "Overkill!", "infantality": "Infantality!", "truce": "Truce!", "mercy": "Mercy!", "counter": "Counter!",
    "punish": "Punish!", "first_blood": "First blood!", "reversal": "Reversal!", "deflect": "Deflect!", "escape": "Escape!",
    "guard_crush": "Guard crush!", "bone_breaker": "Bone breaker!", "death_blow": "Death blow!", "bloodlust": "Bloodlust!",
    "sizzle": "Sizzle!", "prove": "Prove your strength!", "dizzy": "Dizzy!", "challenger": "A shadow challenges you!",
    "kombo": "Brutal kombo!", "breaker": "Breaker!", "arena_kill": "Arena kill!", "wood": "Wood!", "stone": "Stone!",
    "iron": "Iron!", "obsidian": "Obsidian!", "crystal": "Crystal!", "congratulations": "Congratulations!",
}
PITCH = 0.86  # posun výšky (~ -2,6 půltónu), délka zachovaná
FILTER = (f"asetrate=24000*{PITCH},aresample=48000,atempo={1 / PITCH:.4f},"
          "acompressor=threshold=0.12:ratio=4:attack=4:release=90,"
          "aecho=0.85:0.6:55|110|190:0.32|0.2|0.1")


def process(samples):
    """Kokoro 24 kHz -> zhrublý hlas s ozvěnou, 48 kHz float32."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "-",
                        "-af", FILTER, "-f", "f32le", "-ar", "48000", "-ac", "1", "-"],
                       input=samples.astype(np.float32).tobytes(), capture_output=True, check=True)
    y = np.frombuffer(r.stdout, np.float32).copy()
    y = y / max(1e-6, float(np.abs(y).max())) * 0.89
    tail = min(len(y), 4800)
    y[-tail:] *= np.linspace(1, 0, tail)
    return y


def encode(y, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-",
                    "-c:a", "libopus", "-b:a", "48k", "-vbr", "on", path], input=y.tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/home/claude/cache/kokoro")
    ap.add_argument("--voices", nargs="*", default=["am_onyx", "bm_george"])
    ap.add_argument("--speed", type=float, default=0.86)
    ap.add_argument("--only", nargs="*", help="jen tyto klíče (ostatní soubory a záznamy zůstanou)")
    a = ap.parse_args()
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(a.model, "kokoro-v1.0.onnx"), os.path.join(a.model, "voices-v1.0.bin"))
    mpath = os.path.join(OUT, "manifest.json")
    doc = json.load(open(mpath, encoding="utf-8"))
    keep = (lambda f: not any(f == f"announcer_tts/{v}_{k}.ogg" for v in a.voices for k in a.only)) if a.only \
        else (lambda f: not f.startswith("announcer_tts/"))
    sounds = [s for s in doc["sounds"] if keep(s["file"])]
    for v in a.voices:
        for key, text in LINES.items():
            if a.only and key not in a.only:
                continue
            ph = isinstance(text, tuple)
            s, sr = k.create(text[1] if ph else text, voice=v, speed=a.speed, lang="en-us", is_phonemes=ph)
            text = text[1] if ph else text
            y = process(np.asarray(s, np.float32))
            rel = f"announcer_tts/{v}_{key}.ogg"
            encode(y, os.path.join(OUT, rel))
            sounds.append({"file": rel, "category": "announcer", "license": "CC-BY-4.0",
                           "author": "Kristína (Claude) – syntéza Kokoro-82M (Apache-2.0), hlas " + v,
                           "source": "vlastní výstup (tools/sfx/tts.py)", "orig": text, "dur": round(len(y) / 48000, 3),
                           "tags": ["tts", key], "own": True})
            print(rel, round(len(y) / 48000, 2), flush=True)
    sounds.sort(key=lambda s: s["file"])
    cats = {}
    for s in sounds:
        cats[s["category"]] = cats.get(s["category"], 0) + 1
    doc.update({"count": len(sounds), "categories": dict(sorted(cats.items())), "sounds": sounds})
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=0)
    print("zvuků celkem", len(sounds))


if __name__ == "__main__":
    main()
