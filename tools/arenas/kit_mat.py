"""Materiály továrny arén: jednobarevné s šumem a hrboly, textury Poly Haven v box projekci, láva s puklinami,
tónování modelu. Mixin pro scene3d.Kit (self.mats = mezipaměť materiálů)."""
import bpy  # noqa: I001

from polyhaven import ph_texture


class MatMixin:
    def mat(self, name, color=(0.5, 0.5, 0.5), rough=0.7, metal=0.0, emit=None, strength=0.0, alpha=1.0, transmission=0.0,
            noise=0.0, noise_scale=4.0, bump=0.0):
        key = ("flat", name)
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if transmission:
            b.inputs["Transmission Weight"].default_value = transmission
        if alpha < 1:
            b.inputs["Alpha"].default_value = alpha
        if emit:
            b.inputs["Emission Color"].default_value = (*emit, 1)
            b.inputs["Emission Strength"].default_value = strength
        if noise or bump:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = noise_scale
            nz.inputs["Detail"].default_value = 8.0
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            if noise:
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.inputs["A"].default_value = (*(c * (1 - noise) for c in color), 1)
                mix.inputs["B"].default_value = (*(min(1, c * (1 + noise)) for c in color), 1)
                nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"])
                nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
                if emit:  # i záře má skvrny (měsíc, láva, krystaly)
                    me = nt.nodes.new("ShaderNodeMix")
                    me.data_type = "RGBA"
                    me.inputs["A"].default_value = (*(c * (1 - noise) for c in emit), 1)
                    me.inputs["B"].default_value = (*emit, 1)
                    nt.links.new(nz.outputs["Fac"], me.inputs["Factor"])
                    nt.links.new(me.outputs["Result"], b.inputs["Emission Color"])
            if bump:
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value = bump
                nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
                nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        self.mats[key] = m
        return m

    def lava_mat(self, name, base, scale=0.3, tint=(0.5, 0.4, 0.3), crack_scale=1.2, width=0.06, strength=4.0, color=(1.0, 0.32, 0.05)):
        """Rozpukaná láva / čedič: textura podkladu + žhnoucí síť puklin (Voronoi hrany) jako záře."""
        m = self.tex(base, scale=scale, tint=tint).copy()
        m.name = name
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = crack_scale
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (*color, 1)
        e[1].position, e[1].color = width, (0, 0, 0, 1)
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = strength
        return m

    def tex(self, name, scale=1.0, tint=(1, 1, 1), rough=None, bump=1.0, metal=0.0, emit=None, strength=0.0):
        """Textura Poly Haven v box projekci (bez UV): scale = počet opakování na metr."""
        key = ("tex", name, scale, tuple(tint), rough, bump, metal, emit)
        if key in self.mats:
            return self.mats[key]
        files = ph_texture(name)
        m = bpy.data.materials.new(f"{name}_{len(self.mats)}")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        def img(path, data=False):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(path, check_existing=True)
            if data:
                n.image.colorspace_settings.name = "Non-Color"
            n.projection = "BOX"
            n.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
            return n
        d = img(files["diff"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["B"].default_value = (*tint, 1)
        nt.links.new(d.outputs["Color"], mul.inputs["A"])
        nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
        if rough is None and "rough" in files:
            nt.links.new(img(files["rough"], True).outputs["Color"], b.inputs["Roughness"])
        else:
            b.inputs["Roughness"].default_value = 0.8 if rough is None else rough
        if bump and "nor_gl" in files:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = bump
            nt.links.new(img(files["nor_gl"], True).outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Metallic"].default_value = metal
        if emit:
            b.inputs["Emission Color"].default_value = (*emit, 1)
            b.inputs["Emission Strength"].default_value = strength
        self.mats[key] = m
        return m

    # --- objekty ---

    def _tinted(self, m, tint):
        m = m.copy()
        m["tinted"] = 1
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            return m
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["B"].default_value = (*tint, 1)
        src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
        if src is not None:
            nt.links.new(src, mul.inputs["A"])
        else:
            mul.inputs["A"].default_value = b.inputs["Base Color"].default_value
        nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
        return m
