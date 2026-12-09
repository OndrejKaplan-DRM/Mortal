"""Postava v Blenderu: tělo MakeHuman + kostra cmu_mb + váhy, T-póza jako reference, retarget BVH delt.

Volá se z bpy (Blender 5.3 jako modul). Vzorec retargetu (rotace 3×3, armaturní prostor):
  M_b = Y·D_b·A_b       požadovaná orientace kosti (D_b delta BVH od T-pózy, A_b kost v T-póze, Y natočení)
  B_b = Lrel_b⁻¹ · M_p⁻¹ · M_b   lokální póza (matrix_basis), Lrel_b = L_p⁻¹·L_b z klidové pózy.
U potomků se Y vykrátí, takže natočení celé postavy nese jen kořen.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import mh

BVH_ALIAS = {"LeftHandFinger1": "LeftHandIndex1", "RightHandFinger1": "RightHandIndex1"}


def _m3(a):
    return Matrix([list(map(float, row)) for row in a])


def build_armature(joints, rig, name="rig"):
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    order = []
    pending = dict(rig)
    while pending:  # rodiče před potomky
        for bname, spec in list(pending.items()):
            if not spec["parent"] or spec["parent"] in order:
                order.append(bname)
                del pending[bname]
    for bname in order:
        spec = rig[bname]
        eb = arm_data.edit_bones.new(bname)
        head, tail = joints[bname]
        if np.linalg.norm(tail - head) < 1e-4:
            tail = head + np.array([0, 0, 0.02])
        eb.head, eb.tail = Vector(head), Vector(tail)
        eb.roll = spec.get("roll", 0.0)
        if spec["parent"]:
            eb.parent = arm_data.edit_bones[spec["parent"]]
            eb.use_connect = bool(spec.get("use_connect", False))
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm, order


def build_mesh(v_obj, faces, groups, keep_groups, name="body"):
    """Síť z vybraných skupin ploch; vrací objekt a mapu globální index -> lokální index."""
    vb = mh.to_blender(v_obj)
    keep_faces = [f for f, g in zip(faces, groups) if g in keep_groups]
    used = sorted({i for f in keep_faces for i in f})
    remap = {g: k for k, g in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(vb[i]) for i in used], [], [[remap[i] for i in f] for f in keep_faces])
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj, remap


def skin(obj, arm, weights, remap):
    for bone, pairs in weights.items():
        vg = obj.vertex_groups.new(name=bone)
        for gi, w in pairs:
            li = remap.get(gi)
            if li is not None:
                vg.add([li], float(w), "REPLACE")
    mod = obj.modifiers.new("arm", "ARMATURE")
    mod.object = arm
    obj.parent = arm


class Retarget:
    """Drží reference T-pózy a nastavuje pózu kostry z delt BVH."""

    def __init__(self, arm, order, tpose):
        self.arm, self.order = arm, order
        pb = arm.pose.bones
        for b in pb:
            b.rotation_mode = "QUATERNION"
            b.matrix_basis = Matrix.Identity(4)
        for bname, rot in tpose.items():
            if bname in pb:
                pb[bname].rotation_quaternion = Euler(rot, "XYZ").to_quaternion()
        bpy.context.view_layer.update()
        self.A = {b.name: b.matrix.to_3x3().copy() for b in pb}  # T-póza, armaturní prostor
        self.head_t = {b.name: b.head.copy() for b in pb}
        self.tail_t = {b.name: b.tail.copy() for b in pb}
        self.L = {b.name: b.bone.matrix_local.copy() for b in pb}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in pb}
        root = order[0]
        self.root = root
        self.root_rest = self.L[root].to_translation()
        for b in pb:
            b.matrix_basis = Matrix.Identity(4)

    def pose(self, deltas, root_delta, yaw_rad=0.0, scale=1.0):
        Y = Matrix.Rotation(yaw_rad, 3, "Z")
        M = {}
        pb = self.arm.pose.bones
        for bname in self.order:
            key = BVH_ALIAS.get(bname, bname)
            par = self.parent[bname]
            if key in deltas:
                M[bname] = Y @ _m3(deltas[key]) @ self.A[bname]
            else:  # bez dat: drží T-pózu vůči rodiči
                M[bname] = M[par] @ self.A[par].inverted() @ self.A[bname]
            if par is None:
                basis = self.L[bname].to_3x3().inverted() @ M[bname]
            else:
                lrel = (self.L[par].inverted() @ self.L[bname]).to_3x3()
                basis = lrel.inverted() @ M[par].inverted() @ M[bname]
            mat = basis.to_4x4()
            if par is None:
                t = Y @ Vector(root_delta) * scale
                mat.translation = self.L[bname].to_3x3().inverted() @ t
            pb[bname].matrix_basis = mat
        return M


def hips_forward(deltas, yaw_rad=0.0):
    """Směr, kam hledí pánev (T-póza hledí k -Y)."""
    d = Matrix.Rotation(yaw_rad, 3, "Z") @ _m3(deltas["Hips"]) @ Vector((0, -1, 0))
    d.z = 0
    return d.normalized() if d.length > 1e-6 else Vector((0, -1, 0))


def yaw_to_face(deltas, target_deg):
    """Natočení (rad), aby pánev hleděla pod úhlem target_deg v rovině XY (0° = +X, -90° = ke kameře)."""
    f = hips_forward(deltas)
    cur = math.atan2(f.y, f.x)
    return math.radians(target_deg) - cur


def apply(arm, rt, M, root_t):
    """Nastaví pózu kostry z orientací M (3×3, armaturní prostor) a posunu kořene."""
    pb = arm.pose.bones
    for bname in rt.order:
        par = rt.parent[bname]
        Mb = _m3(M[bname])
        if par is None:
            basis = rt.L[bname].to_3x3().inverted() @ Mb
        else:
            lrel = (rt.L[par].inverted() @ rt.L[bname]).to_3x3()
            basis = lrel.inverted() @ _m3(M[par]).inverted() @ Mb
        mat = basis.to_4x4()
        if par is None:
            mat.translation = rt.L[bname].to_3x3().inverted() @ Vector(tuple(float(x) for x in root_t))
        pb[bname].matrix_basis = mat
