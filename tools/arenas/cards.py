"""Karty objektů pro arény: model z boku přes Cycles -> RGBA, normála v pohledu a maska materiálu (.npz).

/home/claude/venv-bl/bin/python tools/arenas/cards.py [karty ...] [--samples 48] [--out /home/claude/cache/arena_cards]

Karta = jeden model v jednom natočení. Pole v .npz: rgba (premultiplied, float16), n (normála v pohledu:
x vpravo, y nahoru, z ke kameře), m (0 nic, 1 listí/jehličí, 2 dřevo, 3 kámen, 4 sníh/světlo), mpp (metry na pixel),
anchor (x, řádek země v pixelech). Osvětlení je neutrální (nebe + slunce zleva shora zepředu); náladu arény
dodává compose.py podle normál. Rekvizity bez modelu (rotunda, hradby, menhiry) staví props.py stejným rendrem.
"""
import argparse
import math
import os
import sys
import time

import bpy  # noqa: E402  (bpy musí být první kvůli addon_utils)
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

PH = "/home/claude/cache/ph"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# název karty: model, výška karty v px, natočení (°), třídy materiálů podle podřetězce jména
CARDS = {
    "island_tree_02": {"px": 560, "rots": [0, 120, 240]},
    "fir_tree_01": {"px": 640, "rots": [0, 150]},
    "boulder_01": {"px": 240, "rots": [0, 90, 200]},
    "coastal_cliff_02": {"px": 720, "rots": [0, 90, 180, 270]},
    "dead_tree_trunk": {"px": 300, "rots": [0, 110]},
    "fern_02": {"px": 200, "rots": [0, 100, 220]},
    "grass_medium_01": {"px": 150, "rots": [0, 130]},
    # Behemoth's Lair
    "rock_face_01": {"px": 700, "rots": [0, 120, 240]},
    "rock_face_02": {"px": 700, "rots": [0, 180]},
    "namaqualand_cliff_02": {"px": 700, "rots": [0, 90, 200]},
    "bull_head": {"px": 280, "rots": [0, 90, 270]},
    "gothic_statue": {"px": 560, "rots": [0, 90, 270]},
    "stone_fire_pit": {"px": 260, "rots": [0]},
}
CLASSES = [("leaves", 1), ("twig", 1), ("fern", 1), ("grass", 1), ("bark", 2), ("trunk", 2), ("branch", 2),
           ("dead", 2), ("tree", 2), ("cliff", 3), ("boulder", 3), ("rock", 3), ("stone", 3), ("wall", 3),
           ("snow", 4), ("glow", 4)]
SUN_DIR = Vector((1.0, 0.75, -0.9)).normalized()  # směr šíření světla: zleva, zepředu, shora


def mat_class(name):
    low = name.lower()
    for key, cls in CLASSES:
        if key in low:
            return cls
    return 2


def reset_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.use_compositing = True
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(f"{PH}/hdris/kloppenheim_02_puresky_2k.hdr")
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = math.radians(4)
    sun.rotation_euler = SUN_DIR.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    sc.collection.objects.link(cam)
    sc.camera = cam
    vl = sc.view_layers[0]
    vl.use_pass_normal = True
    vl.use_pass_material_index = True
    vl.pass_alpha_threshold = 0.4
    return sc, cam


def setup_outputs(sc, tmp):
    ng = bpy.data.node_groups.new("cards", "CompositorNodeTree")
    sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    fo = ng.nodes.new("CompositorNodeOutputFile")
    fo.directory = tmp
    fo.file_name = "pass_"
    fo.format.media_type = "IMAGE"
    fo.format.file_format = "OPEN_EXR"
    fo.format.color_depth = "32"
    fo.format.exr_codec = "ZIP"
    outs = {o.name: o for o in rl.outputs}
    idx = outs.get("IndexMA") or outs.get("Material Index") or outs.get("MaterialIndex")
    for name, kind, sock in (("Image", "RGBA", outs["Image"]), ("Normal", "VECTOR", outs["Normal"]), ("IndexMA", "FLOAT", idx)):
        if sock is None:
            raise KeyError(f"výstup {name} chybí: {list(outs)}")
        fo.file_output_items.new(kind, name)
        ng.links.new(sock, fo.inputs[name])
    return fo


def read_exr(path, channels):
    img = bpy.data.images.load(path)
    w, h = img.size
    buf = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, img.channels)[::-1]
    bpy.data.images.remove(img)
    return arr[..., :channels]


def find_pass(tmp, name):
    for f in sorted(os.listdir(tmp)):
        if name in f and f.endswith(".exr"):
            return os.path.join(tmp, f)
    raise FileNotFoundError(f"{name} v {tmp}: {os.listdir(tmp)}")


def bounds(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def classify_materials(objs):
    for o in objs:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if m is not None:
                m.pass_index = mat_class(m.name)


def import_model(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{PH}/models/{name}/{name}_1k.gltf")
    objs = [o for o in bpy.data.objects if o not in before]
    classify_materials(objs)
    return objs


def render_card(sc, cam, objs, rot_deg, px, out_path, tmp):
    """Natočí model, nastaví kameru podle obalu a uloží kartu."""
    roots = [o for o in objs if o.parent is None]
    saved = {o.name: o.matrix_world.copy() for o in roots}
    rz = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    for o in roots:
        o.matrix_world = rz @ saved[o.name]
    bpy.context.view_layer.update()
    lo, hi = bounds(objs)
    w, h = hi.x - lo.x, hi.z - lo.z
    mpp = h * 1.04 / px
    res_x = int(math.ceil(w * 1.04 / mpp)) + 2
    res_y = px
    cx, cz = (lo.x + hi.x) / 2, (lo.z + hi.z) / 2
    cam.location = (cx, lo.y - 40, cz)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.ortho_scale = max(res_x, res_y) * mpp
    cam.data.clip_end = (hi.y - lo.y) + 100
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    t0 = time.time()
    bpy.ops.render.render(write_still=False)
    rgba = read_exr(find_pass(tmp, "Image"), 4)
    nrm = read_exr(find_pass(tmp, "Normal"), 3)
    idx = read_exr(find_pass(tmp, "IndexMA"), 1)[..., 0]
    alpha = rgba[..., 3]
    # normála ve světě -> v pohledu kamery (dívá se po +Y): x = X, y = Z, z = -Y
    n = np.stack([nrm[..., 0], nrm[..., 2], -nrm[..., 1]], -1)
    n[alpha < 0.02] = 0
    left = cx - res_x * mpp / 2
    top = cz + res_y * mpp / 2
    anchor = np.array([(0 - left) / mpp, (top - lo.z) / mpp], np.float32)
    np.savez_compressed(out_path, rgba=rgba.astype(np.float16), n=n.astype(np.float16),
                        m=np.rint(idx).astype(np.uint8), mpp=np.float32(mpp), anchor=anchor,
                        size_m=np.array([w, h], np.float32))
    for o in roots:
        o.matrix_world = saved[o.name]
    print(f"karta {os.path.basename(out_path)} {res_x}x{res_y} mpp={mpp:.4f} {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cards", nargs="*")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--out", default="/home/claude/cache/arena_cards")
    ap.add_argument("--props", action="store_true", help="i rekvizity z props.py")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(a.out, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    names = a.cards or list(CARDS)
    for name in names:
        if name not in CARDS:
            continue
        spec = CARDS[name]
        todo = [r for r in spec["rots"] if a.force or not os.path.exists(f"{a.out}/{name}_{r}.npz")]
        if not todo:
            continue
        sc, cam = reset_scene(a.samples)
        setup_outputs(sc, tmp)
        objs = import_model(name)
        for r in todo:
            render_card(sc, cam, objs, r, spec["px"], f"{a.out}/{name}_{r}.npz", tmp)
    if a.props or any(n not in CARDS for n in names):
        import props
        for name, build in props.PROPS.items():
            if a.cards and name not in a.cards:
                continue
            for r in build.get("rots", [0]):
                path = f"{a.out}/{name}_{r}.npz"
                if os.path.exists(path) and not a.force:
                    continue
                sc, cam = reset_scene(a.samples)
                setup_outputs(sc, tmp)
                objs = build["fn"]()
                render_card(sc, cam, objs, r, build["px"], path, tmp)


if __name__ == "__main__":
    main()
