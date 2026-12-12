"""Stáhne zdrojová data továren mimo git (velká, opakovatelně): MakeHuman MPFB2 (CC0) a vybrané klipy CMU mocap.

python3 tools/fetch_sources.py [--dest /home/claude/cache]
Commity jsou připnuté, aby se sprity daly vyrobit znovu stejně.
"""
import argparse
import os
import subprocess

MPFB = ("https://github.com/makehumancommunity/mpfb2", "3dd4b202ab5c2f1ac47e391d89302e0258ca3803", [
    "LICENSE*", "/src/mpfb/data/3dobjs/*", "/src/mpfb/data/mesh_metadata/*", "/src/mpfb/data/rigs/standard/rig.cmu_mb.json",
    "/src/mpfb/data/rigs/standard/weights.cmu_mb.json", "/src/mpfb/data/poses/cmu_mb_fk/*", "/src/mpfb/data/textures/*"] + [
    f"/src/mpfb/data/targets/{d}/*" for d in ("macrodetails", "torso", "stomach", "arms", "legs", "head", "neck", "chin",
                                              "eyebrows", "nose", "cheek", "eyes", "mouth", "forehead", "ears", "expression")])
CMU = ("https://github.com/sfd158/cmu-mocap", "09a07f54f3bbb58797325f009282d0b2048a2871", [
    "/READMEFIRST.txt", "/cmu-mocap-index-text.rtf", "/data/014/14_0[1-3].bvh", "/data/090/*", "/data/114/114_0[1-3].bvh",
    "/data/118/118_0[1-5].bvh", "/data/127/127_0[3-9].bvh", "/data/135/*", "/data/144/*",
    # 2026-12-11: výskok s natažením (hák), akrobacie (salta, točené kopy), breakdance (podmet), vstávání ze zad
    "/data/014/14_0[7-9].bvh", "/data/013/13_1[0-2].bvh", "/data/085/85_1[2-5].bvh", "/data/085/85_0[5-7].bvh",
    "/data/087/87_0[1-5].bvh", "/data/088/88_0[1-6].bvh", "/data/088/88_08.bvh", "/data/089/89_0[3-5].bvh",
    "/data/139/139_1[6-8].bvh", "/data/140/140_0[1-4].bvh", "/data/140/140_0[8-9].bvh",
    # 2026-12-11 b: zásahy a zakopnutí, hod (popadnout a mrštit), vítězství (předvádění svalů), úvod (úklona,
    # protažení, rozcvička), závrať (opilá chůze), pád na obličej
    "/data/022/22_12.bvh", "/data/023/23_12.bvh", "/data/056/56_0[2-4].bvh", "/data/079/79_94.bvh",
    "/data/111/111_02.bvh", "/data/113/113_02.bvh", "/data/042/42_01.bvh", "/data/014/14_06.bvh",
    "/data/091/91_09.bvh", "/data/091/91_59.bvh", "/data/137/137_16.bvh", "/data/090/90_16.bvh",
    "/data/085/85_07.bvh", "/data/104/104_13.bvh", "/data/077/77_18.bvh", "/data/076/76_04.bvh"])


def sparse(url, commit, paths, dest):
    if not os.path.isdir(os.path.join(dest, ".git")):
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", url, dest], check=True)
    subprocess.run(["git", "-C", dest, "sparse-checkout", "set", "--no-cone", *paths], check=True)
    subprocess.run(["git", "-C", dest, "checkout", commit], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="/home/claude/cache")
    a = ap.parse_args()
    sparse(*MPFB, os.path.join(a.dest, "mpfb2"))
    sparse(*CMU, os.path.join(a.dest, "cmu"))
    print("hotovo:", a.dest)
