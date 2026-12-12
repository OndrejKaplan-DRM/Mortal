"""Stavba bojovníka v Blenderu: tělo (makro morfy), kostra cmu_mb, váhy, kostým po oblastech, vlasy, materiály.

Oblasti kostýmu se určují podle dominantní kosti vrcholu a výšky v klidové póze, látka se „nafoukne“
po normále (volné kalhoty), vlasy a vous jsou posunuté slupky. ID barvy materiálů slouží druhému
průchodu (Workbench), ze kterého pack.py skládá palety po skupinách.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import mh
import rig

GROUP_ID = {"skin": (1, 0, 0), "hair": (0, 1, 0), "clothA": (0, 0, 1), "clothB": (1, 1, 0), "leather": (1, 0, 1),
            "metal": (0, 1, 1), "accent": (1, 1, 1)}  # ID průchod: čisté kanály (barevná správa je nezmění)


def material(name, color, rough=0.6, group="skin", sss=0.0, sheen=0.0, noise=0.0, coat=0.0, emit=0.0, metal=0.0,
             bump=0.0, scale=40.0, rough_var=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Subsurface Weight"].default_value = sss
    if sss:
        bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
        bsdf.inputs["Subsurface Scale"].default_value = 0.012
    bsdf.inputs["Sheen Weight"].default_value = sheen
    bsdf.inputs["Coat Weight"].default_value = coat  # mastný / mokrý lesk (vlasy, pot)
    bsdf.inputs["Metallic"].default_value = metal
    if emit:  # žhnoucí oči
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    tex = None
    if noise or bump or rough_var:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 8.0
        tex.inputs["Roughness"].default_value = 0.6
    if noise:  # nepravidelnost barvy (látka, kůže, kožešina): světlejší a tmavší skvrny kolem základní barvy
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*(c * (1 - noise) for c in color), 1)
        mix.inputs["B"].default_value = (*(min(1.0, c * (1 + 0.6 * noise)) for c in color), 1)
        nt.links.new(tex.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if bump:  # povrch: vazba látky, zrno kůže, chomáče kožešiny, oděrky kovu
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    if rough_var:  # kov: matná a lesklá místa
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = max(0.05, rough - rough_var)
        mr.inputs["To Max"].default_value = min(1.0, rough + rough_var)
        nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    m.diffuse_color = (*GROUP_ID[group], 1)  # barva pro ID průchod (Workbench, MATERIAL)
    m["group"] = group
    return m


def dominant_bones(weights, n_global):
    best = np.full(n_global, -1.0)
    name = np.empty(n_global, dtype=object)
    for bone, pairs in weights.items():
        for gi, w in pairs:
            if w > best[gi]:
                best[gi], name[gi] = w, bone
    return name


def build_fighter(spec):
    """spec: dict z tools/fighters/specs/<id>.py. Vrací (arm, body, Retarget, info)."""
    v, faces, groups = mh.build_vertices(spec["body"], spec["body"].get("extra", []))
    v = v * spec["body"].get("scale", 1.0)  # obr (boss): celé tělo i kostra větší
    vg = mh.vertex_groups()
    r, weights, tpose = mh.load_rig("cmu_mb")
    joints = mh.joint_positions(v, r, vg)
    vb = mh.to_blender(v)
    ground = -vb[: mh.BODY_LAST + 1, 2].min()
    dom = dominant_bones(weights, len(v))

    keep = {"body", "helper-l-eye", "helper-r-eye"} | set(spec.get("helpers", []))
    if spec.get("face_filter"):  # např. zkrácení sukně tuniky
        jz = {k: (h[2] + ground, t[2] + ground) for k, (h, t) in joints.items()}
        ok = [spec["face_filter"](g, vb[f][:, 2] + ground, jz) for f, g in zip(faces, groups)]
        faces = [f for f, k in zip(faces, ok) if k]
        groups = [g for g, k in zip(groups, ok) if k]
    arm, order = rig.build_armature(joints, r, name=spec["id"] + "_rig")
    obj, remap = rig.build_mesh(v, faces, groups, keep, name=spec["id"])
    rig.skin(obj, arm, weights, remap)
    arm.location.z = ground

    # materiály
    # 2026-12-11: barvy nových specifikací v sRGB (jak je vidí oko), převod na lineární hodnoty shaderu
    lin = (lambda col: tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in col)) if spec.get("srgb") \
        else (lambda col: col)
    mats = {k: material(k, **dict(m, color=lin(m["color"]))) for k, m in spec["materials"].items()}
    names = list(mats)
    for k in names:
        obj.data.materials.append(mats[k])
    slot = {k: i for i, k in enumerate(names)}

    me = obj.data
    inv = {li: gi for gi, li in remap.items()}
    co = np.array([vb[inv[i]] for i in range(len(me.vertices))])
    co[:, 2] += ground  # výška nad zemí
    info = {"srgb": bool(spec.get("srgb")), "ground": ground, "joints": {k: (h + [0, 0, ground], t + [0, 0, ground]) for k, (h, t) in joints.items()}}
    region = np.array(["skin"] * len(me.vertices), dtype=object)
    gname = np.array([groups_of(inv[i], vg) for i in range(len(me.vertices))], dtype=object)
    dname = np.array([dom[inv[i]] for i in range(len(me.vertices))], dtype=object)
    ctx = dict(co=co, dom=dname, grp=gname, J=info["joints"], height=co[:, 2].max())
    for rule in spec["regions"]:
        mask = rule["where"](ctx)
        region[mask] = rule["mat"]
    region[(gname == "helper-l-eye") | (gname == "helper-r-eye")] = "eyes" if "eyes" in mats else "hair"

    for p in me.polygons:
        vs = [region[i] for i in p.vertices]
        p.material_index = slot.get(max(set(vs), key=vs.count), 0)

    # boty: chodidlo oblasti zprůměrované v prostoru (koule `radius`), prsty splynou do tvaru boty;
    # Laplace po hranách prsty nesmaže (jsou to nízké frekvence sítě), prostorový průměr ano
    for mat_name, (radius, z_max) in spec.get("smooth", {}).items():
        pos = np.array([vx.co[:] for vx in me.vertices])
        sel = np.where((region == mat_name) & (co[:, 2] < z_max))[0]
        if not len(sel):
            continue
        P = pos[sel]
        d2 = ((P[:, None, :] - P[None, :, :]) ** 2).sum(axis=2)
        w = np.exp(-d2 / (2 * (radius / 2) ** 2)) * (d2 < radius * radius)
        avg = (w @ P) / w.sum(axis=1, keepdims=True)
        for i, p in zip(sel, avg):
            me.vertices[i].co = Vector(p)
        me.update()

    # nafouknutí oblastí (volná látka, vlasy, vous) po normále vrcholu
    me.update()
    normals = np.array([vx.normal[:] for vx in me.vertices])
    puff = np.zeros(len(me.vertices))
    for mat_name, amount in spec.get("puff", {}).items():
        puff[region == mat_name] = amount
    if spec.get("puff_fn"):
        puff = spec["puff_fn"](ctx, region, puff)
    for i, vx in enumerate(me.vertices):
        if puff[i]:
            vx.co = Vector(vx.co) + Vector(normals[i]) * float(puff[i])
    me.update()

    make_fists(me, ctx, info)
    sub = obj.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    obj.modifiers.move(len(obj.modifiers) - 1, 0)  # dělení před kostrou

    info["ctx"] = ctx  # oblasti pro stavebnici kostýmu (costume.Kit)
    for extra in spec.get("extras", []):
        extra(arm, info, mats)

    rt = rig.Retarget(arm, order, tpose)
    return arm, obj, rt, info


_VG_CACHE = {}


def groups_of(gi, vg):
    if not _VG_CACHE:
        for name, idx in vg.items():
            if name.startswith("helper") or name == "body":
                for i in idx:
                    _VG_CACHE[int(i)] = name
    return _VG_CACHE.get(gi, "body")


def braid(arm, bone, points, radius, mat, name="braid"):
    """Cop / culík z koulí podél bodů (svět, klidová póza); váha 1 na jednu kost, deformuje se s kostrou."""
    import bmesh
    bm = bmesh.new()
    for p, rad in zip(points, radius):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=rad)
        for vx in ret["verts"]:
            vx.co.z *= 1.25
            vx.co += Vector(p) - Vector((0, 0, arm.location.z))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    vgr = ob.vertex_groups.new(name=bone)
    vgr.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    mod = ob.modifiers.new("arm", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    return ob


def tube(arm, bone, points, radius, mat, out=None, flat=1.0, segs=8, name="tube"):
    """Zúžená uzavřená trubka podél bodů (pramen vlasů, knír). out = směr „ven“ (od hlavy): průřez se v něm
    zploští na `flat`, takže pramen leží na hlavě jako stužka. Váha 1 na jednu kost, deformuje se s kostrou."""
    import bmesh
    bm = bmesh.new()
    off = Vector((0, 0, arm.location.z))
    P = [Vector(p) - off for p in points]
    rings = []
    for i, (p, r) in enumerate(zip(P, radius)):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        o = Vector(out) if out is not None else d.orthogonal()
        a = d.cross(o).normalized()
        b = a.cross(d).normalized()
        rings.append([bm.verts.new(p + a * (math.cos(t) * r) + b * (math.sin(t) * r * flat))
                      for t in (2 * math.pi * k / segs for k in range(segs))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    for ring, p, q in ((rings[0], P[0], P[1]), (rings[-1], P[-1], P[-2])):  # špičky
        tip = bm.verts.new(p + (p - q).normalized() * radius[0 if ring is rings[0] else -1] * 0.6)
        for k in range(segs):
            bm.faces.new((ring[k], ring[(k + 1) % segs], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # uzavřená síť: orientace ven je jednoznačná
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    vgr = ob.vertex_groups.new(name=bone)
    vgr.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    mod = ob.modifiers.new("arm", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    return ob


def make_fists(me, ctx, info, curl_deg=235.0):
    """Sevře prsty v pěst: ohyb prstů kolem kloubů směrem k dlani (jako modifikátor Bend)."""
    co = np.array([v.co[:] for v in me.vertices])
    for side in ("Left", "Right"):
        idx = np.where(ctx["dom"] == side + "HandFinger1")[0]
        if len(idx) < 10:
            continue
        h, t = (np.array(x) - [0, 0, info["ground"]] for x in info["joints"][side + "HandFinger1"])
        D = (t - h) / np.linalg.norm(t - h)
        rel = co[idx] - h
        rel_p = rel - np.outer(rel @ D, D)
        _, _, vt = np.linalg.svd(rel_p - rel_p.mean(axis=0), full_matrices=False)
        N = vt[-1] - (vt[-1] @ D) * D
        N /= np.linalg.norm(N)
        if N[0] * np.sign(h[0]) > 0:  # dlaň míří ke středu těla
            N = -N
        s = rel @ D
        length = max(1e-3, s.max())
        R = length / math.radians(curl_deg)
        C = h + N * R
        for k, i in enumerate(idx):
            if s[k] <= 0:
                continue
            hh = rel[k] @ N
            w = rel[k] - s[k] * D - hh * N
            th = s[k] / R
            p = C + (R - hh) * (math.sin(th) * D - math.cos(th) * N) + w
            me.vertices[i].co = Vector(p)
    me.update()
