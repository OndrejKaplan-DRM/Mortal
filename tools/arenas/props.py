"""Rekvizity arén stavěné kódem v bpy: rotunda, hradba, žárová mísa, menhiry, modla, palisáda, závěj.

Každá funkce postaví objekty v počátku (země z = 0, pohled kamery po +Y) a vrátí jejich seznam; cards.py je
vyrenderuje jako kartu. Materiály: textury Poly Haven v box projekci; jméno materiálu nese třídu pro masku
(wall/stone = kámen, bark/wood = dřevo, glow = světlo, snow = sníh), viz cards.CLASSES.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

PH = "/home/claude/cache/ph"
TEX = {
    "slate": f"{PH}/textures/castle_wall_slates_diff_1k.jpg",
    "rock": f"{PH}/textures/aerial_rocks_02_diff_1k.jpg",
    "bark": f"{PH}/models/fir_tree_01/textures/fir_tree_01_bark_diff_1k.jpg",
    "snow": f"{PH}/textures/snow_02_diff_1k.jpg",
}


def _nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def tex_material(name, tex, scale=1.0, tint=(1, 1, 1), rough=0.85, bump=0.25, metal=0.0):
    """Obrázková textura v box projekci (bez UV) s tónem a reliéfem z jasu."""
    m, nt, bsdf = _nodes(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(TEX[tex], check_existing=True)
    img.projection = "BOX"
    img.projection_blend = 0.3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = tint
    nt.links.new(img.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs["Vector"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if bump > 0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(img.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def plaster_material(name="wall_plaster"):
    """Omítka/pískovec: šum v jasu, jemný reliéf."""
    m, nt, bsdf = _nodes(name)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.46, 0.42, 0.36, 1)
    ramp.color_ramp.elements[1].color = (0.72, 0.68, 0.6, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def flat_material(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0):
    m, nt, bsdf = _nodes(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    return m


def obj_from_bm(bm, name, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cyl(name, mat, r1, r2, h, z0=0.0, seg=32, x=0.0, y=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                          matrix=Matrix.Translation((x, y, z0 + h / 2)))
    return obj_from_bm(bm, name, mat, smooth)


def box(name, mat, sx, sy, sz, loc, rot=None):
    bm = bmesh.new()
    mtx = Matrix.Translation(loc) @ (rot or Matrix()) @ Matrix.Diagonal((sx, sy, sz, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    return obj_from_bm(bm, name, mat)


def sphere(name, mat, r, loc, scale=(1, 1, 1), seg=16, half=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    if half:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1e-4], context="VERTS")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return obj_from_bm(bm, name, mat, True)


def displaced(name, mat, dims, loc, strength=0.12, noise=0.7, subdiv=4, seed=0, taper=0.0):
    """Hrubý kámen: dělená krychle, posun šumem, zúžení nahoru."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=subdiv, use_grid_fill=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], (v.co.z + 0.5) * dims[2]))
        k = 1 - taper * (v.co.z / dims[2])
        v.co.x *= k
        v.co.y *= k
    ob = obj_from_bm(bm, name, mat, True)
    tex = bpy.data.textures.new(f"{name}_n", "CLOUDS")
    tex.noise_scale = noise
    tex.noise_depth = 2
    mod = ob.modifiers.new("disp", "DISPLACE")
    mod.texture = tex
    mod.strength = strength
    mod.mid_level = 0.5
    emp = bpy.data.objects.new(f"{name}_seed", None)  # posun šumu podle semínka
    emp.location = (seed * 13.7, seed * 7.3, seed * 3.1)
    bpy.context.scene.collection.objects.link(emp)
    mod.texture_coords = "OBJECT"
    mod.texture_coords_object = emp
    ob.location = loc
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    return ob


# --- rekvizity -------------------------------------------------------------------------------------------------

def rotunda():
    """Rotunda sv. Martina (zjednodušeně): loď, apsida, kuželová střecha, lucerna, okna se světlem."""
    plaster = plaster_material()
    slate = tex_material("wall_slate_roof", "slate", scale=0.45, tint=(0.42, 0.42, 0.46), rough=0.7)
    stone = tex_material("stone_plinth", "rock", scale=0.6, tint=(0.75, 0.72, 0.66))
    glow = flat_material("glow_window", (0.9, 0.6, 0.3), emit=(1.0, 0.62, 0.28), strength=9.0)
    wood = tex_material("wood_door", "bark", scale=1.2, tint=(0.5, 0.36, 0.26))
    obs = [cyl("plinth", stone, 3.12, 3.12, 0.55),
           cyl("nave", plaster, 3.0, 3.0, 5.6, 0.55),
           cyl("cornice", plaster, 3.12, 3.12, 0.22, 5.9),
           cyl("roof", slate, 3.4, 0.5, 2.6, 6.1),
           cyl("lantern", plaster, 0.55, 0.55, 1.05, 8.6, 16),
           cyl("lroof", slate, 0.72, 0.04, 1.0, 9.6, 16),
           box("cross_v", flat_material("iron_cross", (0.08, 0.08, 0.08), 0.5, 0.8), 0.07, 0.07, 0.95, (0, 0, 11.0)),
           cyl("apse", plaster, 1.9, 1.9, 3.9, 0.55, 28, x=2.9),
           cyl("aroof", slate, 2.1, 0.2, 1.4, 4.45, 28, x=2.9)]
    obs.append(box("cross_h", obs[6].data.materials[0], 0.5, 0.07, 0.07, (0, 0, 11.15)))
    for i, ang in enumerate((-58, -25, 25, 58)):  # okna na přední polokouli lodi
        a = math.radians(ang - 90)
        x, y = 3.02 * math.cos(a), 3.02 * math.sin(a)
        rot = Matrix.Rotation(a + math.pi / 2, 4, "Z")
        obs.append(box(f"win{i}", glow, 0.34, 0.06, 0.95, (x, y, 3.9), rot))
        obs.append(sphere(f"wint{i}", glow, 0.17, (x, y, 4.38), (1, 0.35, 1), 12))
    obs.append(box("door", wood, 1.0, 0.12, 2.0, (-0.2, -3.0, 1.55)))
    obs.append(sphere("doort", wood, 0.5, (-0.2, -3.0, 2.55), (1, 0.24, 1), 16))
    obs.append(box("win_apse", glow, 0.25, 0.06, 0.7, (2.9 + 1.0, -1.62, 2.9), Matrix.Rotation(math.radians(-30), 4, "Z")))
    return obs


def wall():
    """Hradba: 12 m parapetu se zuby a krycími kameny."""
    slate = tex_material("wall_stone", "slate", scale=0.38, tint=(0.82, 0.8, 0.78))
    cap = tex_material("wall_cap", "rock", scale=0.8, tint=(0.62, 0.6, 0.58))
    obs = [box("wall_body", slate, 12.0, 1.4, 1.5, (0, 0, 0.75)),
           box("wall_cap", cap, 12.2, 1.55, 0.16, (0, 0, 1.58))]
    for i in range(6):
        x = -5.0 + i * 2.0
        obs.append(box(f"merlon{i}", slate, 1.05, 1.3, 0.95, (x, 0, 2.12)))
        obs.append(box(f"mcap{i}", cap, 1.15, 1.42, 0.12, (x, 0, 2.65)))
    return obs


def parapet():
    """Nízký parapet (1,2 m) bez zubů, 8 m."""
    slate = tex_material("wall_stone_low", "slate", scale=0.38, tint=(0.82, 0.8, 0.78))
    cap = tex_material("wall_cap_low", "rock", scale=0.8, tint=(0.62, 0.6, 0.58))
    return [box("par_body", slate, 8.0, 1.2, 1.05, (0, 0, 0.525)),
            box("par_cap", cap, 8.15, 1.35, 0.15, (0, 0, 1.12))]


def brazier():
    """Žárová mísa na trojnožce se žhavým uhlím (světlo dělá compose + pulse)."""
    iron = flat_material("iron_brazier", (0.05, 0.045, 0.04), 0.45, 0.85)
    coal = flat_material("glow_coal", (0.3, 0.08, 0.02), 0.8, 0.0, emit=(1.0, 0.35, 0.06), strength=14.0)
    obs = [sphere("bowl", iron, 0.48, (0, 0, 1.12), (1, 1, 0.62), 24, half=True),
           cyl("rim", iron, 0.5, 0.5, 0.05, 1.1, 24)]
    for i in range(3):
        a = math.radians(120 * i + 30)
        top = Vector((0.26 * math.cos(a), 0.26 * math.sin(a), 1.0))
        bot = Vector((0.62 * math.cos(a), 0.62 * math.sin(a), 0.0))
        d = top - bot
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.035, radius2=0.03, depth=d.length,
                              matrix=Matrix.Translation((bot + top) / 2) @ rot)
        obs.append(obj_from_bm(bm, f"leg{i}", iron, True))
    for i in range(9):
        a = i * 2.4
        r = 0.08 + 0.05 * (i % 4)
        obs.append(sphere(f"coal{i}", coal, 0.11, (r * math.cos(a), r * math.sin(a), 1.12 + 0.03 * (i % 3)), (1, 1, 0.7), 8))
    return obs


def _menhir(seed, dims, taper):
    rock = tex_material(f"stone_menhir{seed}", "rock", scale=0.9, tint=(0.7, 0.7, 0.64), bump=0.4)
    return [displaced(f"menhir{seed}", rock, dims, (0, 0, 0), strength=0.16, noise=0.55, seed=seed, taper=taper)]


def idol():
    """Modla: dřevěný sloup s hlavou, prstenci a čepicí."""
    wood = tex_material("wood_idol", "bark", scale=1.6, tint=(0.62, 0.5, 0.4), bump=0.35)
    dark = tex_material("wood_idol_dark", "bark", scale=2.2, tint=(0.35, 0.27, 0.2), bump=0.3)
    obs = [cyl("post", wood, 0.24, 0.2, 2.6, 0.0, 14),
           cyl("ring1", dark, 0.27, 0.27, 0.12, 1.9, 14),
           cyl("head", wood, 0.27, 0.25, 0.75, 2.55, 14),
           cyl("ring2", dark, 0.3, 0.3, 0.1, 3.28, 14),
           cyl("hat", dark, 0.36, 0.05, 0.5, 3.36, 14)]
    for i, (x, z) in enumerate(((-0.1, 2.98), (0.1, 2.98))):  # oči
        obs.append(sphere(f"eye{i}", dark, 0.045, (x, -0.255, z), (1, 0.6, 0.7), 8))
    obs.append(box("mouth", dark, 0.16, 0.04, 0.03, (0, -0.262, 2.75)))
    obs.append(box("brow", dark, 0.36, 0.05, 0.05, (0, -0.258, 3.08)))
    return obs


def palisade():
    """Plaňkový plot: šest zašpičatělých kůlů a dvě příčky."""
    wood = tex_material("wood_fence", "bark", scale=1.4, tint=(0.55, 0.45, 0.36), bump=0.3)
    obs = []
    for i in range(6):
        h = 1.45 + 0.12 * ((i * 7) % 3)
        x = -1.5 + i * 0.6
        obs.append(cyl(f"pole{i}", wood, 0.085, 0.085, h, 0.0, 10, x=x))
        obs.append(cyl(f"tip{i}", wood, 0.085, 0.01, 0.22, h, 10, x=x))
    obs.append(box("rail1", wood, 3.4, 0.08, 0.1, (0, -0.1, 0.45)))
    obs.append(box("rail2", wood, 3.4, 0.08, 0.1, (0, -0.1, 1.15)))
    return obs


def snowbank():
    """Závěj: hrbolatý val sněhu."""
    snow = tex_material("snow_bank", "snow", scale=0.7, tint=(0.95, 0.97, 1.0), rough=0.55, bump=0.2)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=12, size=1.0)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        h = max(0.0, 1 - y * y) * (0.55 + 0.25 * math.sin(x * 4.1) + 0.12 * math.sin(x * 11.3 + 1))
        v.co = Vector((x * 2.6, y * 0.9, h * max(0.0, 1 - x * x) ** 0.4))
    return [obj_from_bm(bm, "snowbank", snow, True)]


PROPS = {
    "rotunda": {"fn": rotunda, "px": 620, "rots": [0]},
    "wall": {"fn": wall, "px": 300, "rots": [0]},
    "parapet": {"fn": parapet, "px": 160, "rots": [0]},
    "brazier": {"fn": brazier, "px": 200, "rots": [0]},
    "menhir_a": {"fn": lambda: _menhir(1, (0.75, 0.5, 2.7), 0.25), "px": 320, "rots": [0]},
    "menhir_b": {"fn": lambda: _menhir(2, (0.6, 0.45, 1.9), 0.35), "px": 260, "rots": [0]},
    "menhir_c": {"fn": lambda: _menhir(3, (0.95, 0.6, 3.3), 0.3), "px": 360, "rots": [0]},
    "idol": {"fn": idol, "px": 360, "rots": [0]},
    "palisade": {"fn": palisade, "px": 220, "rots": [0]},
    "snowbank": {"fn": snowbank, "px": 160, "rots": [0]},
}
