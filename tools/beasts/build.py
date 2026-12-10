"""Továrna šelem pro Animality: kanec (Attila), vlčice (Vesna), medvěd (Dzich). Tělo jako SDF z anatomických
primitiv (species.py, sdf.py: zaoblené kužely a elipsoidy, hladké sjednocení, marching cubes), srst částicemi
(vlasy, Principled Hair v Cycles) s délkou a hustotou po primitivech, pózy počítané z úhlů nohou.

/home/claude/venv-bl/bin/python tools/beasts/build.py [boar wolf bear] [--samples 32] [--out assets/beasts]
Potřebuje bpy a scikit-image (pip install scikit-image) ve stejném prostředí.
Výstup: assets/beasts/<druh>.png (atlas RGBA, sRGB, snímky vedle sebe) a beasts.json (snímky, kotva, sady).
Snímky: stand, roar0, roar1, run0..run3, bite0, bite1. Kotva = zem pod plecí, 1 px = 1/88,2 m (jako bojovníci).
"""
import argparse
import json
import math
import os
import sys

import bpy
import addon_utils
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import sdf  # noqa: E402
from species import POSES, SPECIES, posed  # noqa: E402

PPM = 88.2
W, H, AX, AY = 270, 150, 130, 138  # plátno 1× a kotva (zem pod plecí); medvěd ve cvalu potřebuje 2,9 m šířky
THETA = 18.0  # natočení k divákovi


def reset(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x, sc.render.resolution_y = W * 2, H * 2
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = W / PPM
    cam.location = ((W / 2 - AX) / PPM, -10.0, (AY - H / 2) / PPM)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    for name, d, energy, color in [("key", (0.42, 0.78, -0.52), 4.0, (1.0, 0.96, 0.9)),
                                   ("fill", (-0.75, 0.55, -0.25), 0.6, (0.8, 0.88, 1.0)),
                                   ("rim", (-0.55, -0.70, -0.45), 3.0, (1.0, 0.94, 0.85))]:
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sc.collection.objects.link(light)
        from mathutils import Vector
        light.rotation_euler = Vector(d).normalized().to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.color, light.data.angle = energy, color, math.radians(8)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.16, 0.18, 1)
    return sc


def skin_material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.7
    return m


def fur_material(name, color, rough=0.4):
    """Srst: Principled Hair s přímou barvou (šedý vlk nejde melaninem, ten dává jen hnědé)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    hair = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.parametrization = "COLOR"
    hair.inputs["Color"].default_value = (*color, 1)
    hair.inputs["Roughness"].default_value = rough
    nt.links.new(hair.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def solid(name, color, rough=0.4, emit=0.0):
    """Pevný materiál doplňků (kly, zuby, drápy, oči; oči mohou žhnout)."""
    m = skin_material(name, color)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def body_mesh(nodes, edges, name):
    """Kostra hran → modifikátor Skin (poloměry uzlů) + dělení → skutečná síť (pro srst z ploch)."""
    me = bpy.data.meshes.new(name + "_g")
    me.from_pydata([n[0] for n in nodes], edges, [])
    ob = bpy.data.objects.new(name + "_g", me)
    bpy.context.scene.collection.objects.link(ob)
    sk = ob.modifiers.new("skin", "SKIN")
    sk.use_smooth_shade = True
    for i, n in enumerate(nodes):
        me.skin_vertices[0].data[i].radius = (n[1], n[1] * n[2])
    me.skin_vertices[0].data[0].use_root = True
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    dg = bpy.context.evaluated_depsgraph_get()
    real = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    body = bpy.data.objects.new(name, real)
    bpy.context.scene.collection.objects.link(body)
    for p in real.polygons:
        p.use_smooth = True
    return body


def sdf_body(prims, h, name, mats):
    """Tělo ze SDF primitiv: síť, materiály stěn (kůže, rohovina, rypák) a skupiny vrcholů pro srst; vrací (objekt, max délka)."""
    V, Fc, fur, den, mat = sdf.mesh(prims, h)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], Fc.tolist())
    me.update()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mat.astype(np.int32).tolist())
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    top = float(fur.max())
    for gname, w in (("furlen", fur / top), ("furden", den)):
        g = ob.vertex_groups.new(name=gname)
        q = np.round(np.clip(w, 0, 1) * 40).astype(int)
        for level in np.unique(q):
            g.add(np.nonzero(q == level)[0].tolist(), level / 40.0, "REPLACE")
    print(f"{name}: {len(V)} vrcholů, {len(Fc)} trojúhelníků", flush=True)
    return ob, top


def add_fur(body, fur, seed, fur_slot, len_scale=1.0):
    mod = body.modifiers.new("fur", "PARTICLE_SYSTEM")
    ps = mod.particle_system
    ps.seed = seed
    st = ps.settings
    st.type = "HAIR"
    st.count = fur["count"]
    st.hair_length = fur["len"] * len_scale
    st.emit_from = "FACE"
    st.use_emit_random = True
    st.material = fur_slot  # číslo slotu od 1
    st.child_type = "INTERPOLATED"
    st.child_percent = st.rendered_child_count = fur.get("children", 12)
    st.clump_factor = fur.get("clump", 0.35)
    # drsnost v metrech: úměrná délce srsti (0,12 m dělalo z vlka chlupatý mrak)
    st.roughness_1 = fur.get("rough", 0.12) * fur["len"]
    st.roughness_1_size = 0.05
    st.roughness_endpoint = fur.get("rough_end", 0.06) * fur["len"]
    st.roughness_2 = 0.0
    st.factor_random = fur.get("random", 0.25) * st.normal_factor  # náhodný směr jako podíl délky (absolutní 0,25 m = metrové chlupy)
    st.root_radius = fur.get("root", 0.0018)
    st.tip_radius = 0.0
    st.radius_scale = 1.0
    if body.vertex_groups.get("furlen"):
        ps.vertex_group_length = "furlen"
        ps.vertex_group_density = "furden"
    return ps


def tube(points, radii, mat, name):
    """Kel / zub / ucho: zúžená trubka (Skin na řetězu uzlů)."""
    nodes = [(p, r, 1.0) for p, r in zip(points, radii)]
    ob = body_mesh(nodes, [(i, i + 1) for i in range(len(points) - 1)], name)
    ob.data.materials.append(mat)
    return ob


def render_frame(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build_species(kind, samples, out, only=None, clay=False):
    """Všechny pózy druhu → atlas; clay = rychlý náhled tvaru (Workbench, bez srsti)."""
    spec = SPECIES[kind]
    frames, clipped = [], []
    for pose_name, pose in POSES.items():
        if only and pose_name not in only:
            continue
        sc = reset(samples)
        if clay:
            sc.render.engine = "BLENDER_WORKBENCH"
            sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "MATERIAL"
        prims, extras = posed(kind, pose_name)
        mats = [skin_material("skin", spec["skin"] if not clay else (0.5, 0.46, 0.42)), solid("keratin", (0.04, 0.035, 0.03), 0.35),
                solid("snout", (0.3, 0.17, 0.15), 0.55), fur_material("fur", spec["fur"]["color"], spec["fur"].get("hair_rough", 0.35))]
        body, top = sdf_body(prims, spec["h"], kind, mats)
        if not clay:
            add_fur(body, spec["fur"], seed=7, fur_slot=4, len_scale=top)
        for i, (pts, rad, col, rough, emit) in enumerate(extras):
            tube(pts, rad, solid(f"x{i}", col, rough, emit), f"x{i}")
        for ob in list(sc.collection.objects):
            if ob.type == "MESH":
                ob.rotation_euler = (0, 0, math.radians(-THETA))
        tmp = f"/tmp/beast_{kind}_{pose_name}.png"
        render_frame(sc, tmp)
        im = Image.open(tmp).convert("RGBA")
        a = np.asarray(im)[:, :, 3]
        if max(a[0].max(), a[:, 0].max(), a[:, -1].max()) > 25:  # šelma přesahuje plátno (zem dole je v pořádku)
            clipped.append(pose_name)
            print(f"POZOR {kind} {pose_name}: přesahuje okraj plátna", flush=True)
        frames.append((pose_name, im.resize((W, H), Image.LANCZOS)))
        print(kind, pose_name, flush=True)
    atlas = Image.new("RGBA", (W * len(frames), H))
    for i, (_, im) in enumerate(frames):
        atlas.paste(im, (i * W, 0))
    atlas.save(os.path.join(out, f"{kind}.png"))
    return {"img": f"{kind}.png", "w": W, "h": H, "anchor": [AX, AY], "frames": [n for n, _ in frames], "clipped": clipped}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kinds", nargs="*", default=list(SPECIES))
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--out", default="assets/beasts")
    ap.add_argument("--poses", default="", help="jen tyto pózy (náhled do /tmp), atlas hry se neuloží")
    ap.add_argument("--clay", action="store_true", help="náhled tvaru bez srsti (Workbench, sekundy)")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    jpath = os.path.join(a.out, "beasts.json")
    doc = json.load(open(jpath)) if os.path.exists(jpath) else {"about": "Šelmy Animality (tools/beasts/build.py).", "beasts": {}}
    if a.poses or a.clay:
        only = a.poses.split(",") if a.poses else None
        for kind in a.kinds:
            build_species(kind, a.samples, "/tmp", only, a.clay)
        print("NÁHLED /tmp/<druh>.png")
        return
    for kind in a.kinds:
        doc["beasts"][kind] = build_species(kind, a.samples, a.out)
    with open(jpath, "w") as fh:
        json.dump(doc, fh, indent=1)
    print("HOTOVO", a.kinds)


if __name__ == "__main__":
    main()
