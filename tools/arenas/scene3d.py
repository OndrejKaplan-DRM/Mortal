"""Továrna arén ze 3D scén (2026-12-11): scéna v Blenderu (modely, textury a HDRI z Poly Haven, CC0; vlastní
geometrie) se vyrenderuje po pásech hloubky do paralaxních vrstev arena.json.

/home/claude/venv-bl/bin/python tools/arenas/scene3d.py <id> [<id> …] [--samples 24] [--preview DIR] [--out assets/arenas]

Kamera = kamera hry (dírková, vodorovná): horizont na řádku 180, rovina bojovníků Z0 = F_PX / PPM = 6,28 m před
kamerou, oko 1,77 m nad zemí. Blender: X vpravo (střed jeviště = 0), Y od roviny bojovníků do hloubky, Z nahoru.
Pás (vrstva) s paralaxou f leží v hloubce Z0 / f; vykreslí se jen jeho objekty (ostatní dál vrhají stíny a svítí),
obraz má šířku 640 + 960 f, takže posun vrstvy ve hře odpovídá pohybu kamery. Podlaha (řádky 258–360) je pohled
na zem pod kamerou, stejný formát jako floor.py. Předpis arény: modul scenes/<id>.py s META a build(K).
"""
import argparse
import importlib
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np
from PIL import Image

import motion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scenes"))

import bpy  # noqa: E402,I001  (bpy první: nastaví cesty k addon_utils)
import addon_utils  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from compose import Layer, VIEW_H, VIEW_W, layer_w, preview  # noqa: E402
from floor import F_PX, GROUND_Y, HORIZON, PPM, Z0  # noqa: E402
from paint import Canvas, premul, save_layer, smoothstep, to_lin  # noqa: E402
import water  # noqa: E402
from kit_geo import GeoMixin, f_of_y, y_of_f  # noqa: E402,F401
from kit_mat import MatMixin  # noqa: E402
from polyhaven import ph_hdri, ph_model  # noqa: E402

CAM_H = (GROUND_Y - HORIZON) / PPM  # výška oka (m)
FLOOR_TOP = 258  # horní řádek podlahy (f = 0,5)




# ------------------------------------------------------------------------------------------------ stavebnice


class Kit(GeoMixin, MatMixin):
    """Stavebnice scény: pásy (vrstvy), svět, světla, materiály, modely a vlastní geometrie."""

    def __init__(self, seed=11):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        addon_utils.enable("io_scene_gltf2", default_set=True)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 5
        sc.cycles.diffuse_bounces = 2
        sc.cycles.glossy_bounces = 2
        sc.cycles.transparent_max_bounces = 8
        sc.render.use_persistent_data = True
        sc.view_settings.view_transform = "Standard"
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        sc.world = bpy.data.worlds.new("world")
        sc.world.use_nodes = True
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        self.sc, self.cam = sc, cam
        self.rng = np.random.default_rng(seed)
        self.bands = {}  # jméno -> {f, coll, front}
        self.cur = None
        self.fires = []  # (pás, (x, y, z), výška m, barvy)
        self.glows = []  # (pás, (x, y, z), poloměr m, barva, síla)
        self.mats = {}
        self.n = 0
        self.star_cfg = None
        self.fog_cfg = None

    # --- pásy ---
    def band(self, name, f, front=False):
        """Založí (nebo vybere) pás s paralaxou f; další objekty patří do něj."""
        if name not in self.bands:
            coll = bpy.data.collections.new("band_" + name)
            self.sc.collection.children.link(coll)
            self.bands[name] = {"f": f, "coll": coll, "front": front}
        self.cur = name
        lc = bpy.context.view_layer.layer_collection.children["band_" + name]
        bpy.context.view_layer.active_layer_collection = lc
        return self

    def at(self, f, x_screen=320):
        """Světová X souřadnice, která je při kameře uprostřed na obrazovkovém x v hloubce s paralaxou f."""
        return (x_screen - VIEW_W / 2) / (PPM * f)

    @staticmethod
    def span(f, margin=1.08):
        """Polovina šířky (m), kterou musí obsah pásu s paralaxou f pokrýt (celý posun kamery)."""
        return (VIEW_W / 2 + (1600 - VIEW_W) / 2 * f) / (PPM * f) * margin

    @staticmethod
    def depth(f):
        """Blender Y pásu s paralaxou f."""
        return y_of_f(f)

    def _link(self, ob):
        coll = self.bands[self.cur]["coll"]
        if ob.name not in coll.objects:
            for c in ob.users_collection:
                c.objects.unlink(ob)
            coll.objects.link(ob)
        return ob

    def _name(self, base):
        self.n += 1
        return f"{base}_{self.n}"

    # --- svět a světla ---
    def sky_hdri(self, name, strength=1.0, rot=0.0, tint=(1, 1, 1), sat=1.0):
        nt = self.sc.world.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(ph_hdri(name), check_existing=True)
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = sat
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["B"].default_value = (*tint, 1)
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], hs.inputs["Color"])
        nt.links.new(hs.outputs["Color"], mul.inputs["A"])
        nt.links.new(mul.outputs["Result"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def sky_color(self, zenith, horizon, ground=(0.02, 0.02, 0.02), strength=1.0, stars=0.0, sun=None):
        """Přechodová obloha (vesmír, Mars, Venuše): zenit → horizont, volitelně hvězdy a slunce (směr, barva, velikost)."""
        nt = self.sc.world.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.47, (*ground, 1)
        e[1].position, e[1].color = 1.0, (*zenith, 1)
        mid = e.new(0.5)
        mid.color = (*horizon, 1)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])  # Generated z: 0 dole, 1 nahoře
        col = ramp.outputs["Color"]
        if stars > 0:
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = 420.0
            vor.feature = "F1"
            st = nt.nodes.new("ShaderNodeMath")
            st.operation = "LESS_THAN"
            st.inputs[1].default_value = 0.035
            nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
            nt.links.new(vor.outputs["Distance"], st.inputs[0])
            add = nt.nodes.new("ShaderNodeMix")
            add.data_type = "RGBA"
            add.blend_type = "ADD"
            add.inputs["Factor"].default_value = stars
            add.inputs["B"].default_value = (1, 1, 1, 1)
            mulst = nt.nodes.new("ShaderNodeMath")
            mulst.operation = "MULTIPLY"
            nt.links.new(st.outputs[0], mulst.inputs[0])
            mulst.inputs[1].default_value = stars
            nt.links.new(col, add.inputs["A"])
            nt.links.new(mulst.outputs[0], add.inputs["Factor"])
            col = add.outputs["Result"]
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(col, bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def fog(self, color, density=0.01, start=10.0):
        """Vzdušná perspektiva: pás v hloubce d (m) se slije s barvou mlhy o 1 − exp(−(d − start)·density)."""
        self.fog_cfg = (np.asarray(color, np.float32), density, start)

    def _fogged(self, px, f):
        if not self.fog_cfg or f <= 0:
            return px
        col, dens, start = self.fog_cfg
        d = Z0 / f
        k = 1 - math.exp(-max(0.0, d - start) * dens)
        out = px.copy()
        out[..., :3] = px[..., :3] * (1 - k) + col * k * px[..., 3:4]
        return out

    def stars(self, n=420, rows=(0, 175), seed=5):
        """Hvězdy dokreslené do oblohy (deterministicky, různý jas a barva)."""
        self.star_cfg = (n, rows, seed)

    def sun(self, elev, azim, energy=3.0, color=(1, 0.95, 0.88), angle=2.0):
        """Slunce: výška a azimut ve stupních (azimut 0 = světlo od kamery do scény, 90 = zprava)."""
        ld = bpy.data.lights.new(self._name("sun"), "SUN")
        ld.energy, ld.color, ld.angle = energy, color, math.radians(angle)
        ob = bpy.data.objects.new(ld.name, ld)
        self.sc.collection.objects.link(ob)
        el, az = math.radians(elev), math.radians(azim)
        d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el)))  # směr šíření světla
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob

    def light(self, pos, energy=200.0, color=(1, 0.6, 0.3), radius=0.2, kind="POINT"):
        ld = bpy.data.lights.new(self._name("lamp"), kind)
        ld.energy, ld.color = energy, color
        ld.shadow_soft_size = radius
        ob = bpy.data.objects.new(ld.name, ld)
        ob.location = pos
        self.sc.collection.objects.link(ob)
        return ob

    # --- materiály ---
    def model(self, name, pos, rot=0.0, scale=1.0, tint=None, tilt=(0, 0)):
        """Model Poly Haven (glTF 1k), postavený na pos, otočený kolem Z o rot°. Další kopie téhož modelu
        sdílejí síť (instance), jinak by stromy a lodě vyčerpaly paměť."""
        cache = self.__dict__.setdefault("_models", {})
        if name in cache:
            src = cache[name]
            new = []
            for o in src:
                c = o.copy()  # sdílí o.data
                bpy.context.view_layer.active_layer_collection.collection.objects.link(c)
                new.append(c)
            for c, o in zip(new, src):  # rodiče uvnitř modelu
                if o.parent in src:
                    c.parent = new[src.index(o.parent)]
                else:
                    c.parent = None
        else:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=ph_model(name))
            new = [o for o in bpy.data.objects if o not in before]
            cache[name] = new
        root = bpy.data.objects.new(self._name(name), None)
        bpy.context.view_layer.active_layer_collection.collection.objects.link(root)
        self._link(root)
        for o in new:
            self._link(o)
            if o.parent is None or o.parent not in new:
                o.parent = root
        root.location = pos
        root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot))
        root.scale = (scale, scale, scale)
        bpy.context.view_layer.update()  # postavit na zem: nejnižší bod modelu do výšky pos[2]
        zmin = min((o.matrix_world @ Vector(c)).z for o in new if o.type == "MESH" for c in o.bound_box) if any(
            o.type == "MESH" for o in new) else pos[2]
        root.location.z += pos[2] - zmin
        if tint:
            for o in new:
                for slot in getattr(o, "material_slots", []):
                    if slot.material and not slot.material.get("tinted"):
                        slot.material = self._tinted(slot.material, tint)
        return root

    # --- oheň a záře (animované části vrstvy) ---
    def fire(self, pos, h=0.5, energy=120.0, color=(1.0, 0.5, 0.15), light=True):
        """Plamen: ve vrstvě animované snímky + mihotavá záře; ve scéně bodové světlo (osvětlí okolí)."""
        self.fires.append((self.cur, tuple(pos), h))
        if light:
            self.light((pos[0], pos[1], pos[2] + h * 0.6), energy, color, radius=h * 0.4)

    def glow(self, pos, radius, color=(1.0, 0.6, 0.25), strength=0.55, freq=0.06):
        self.glows.append((self.cur, tuple(pos), radius, color, strength, freq))

    # ------------------------------------------------------------------------------------------------ render

    def _camera(self, width):
        sc, cam = self.sc, self.cam
        sc.render.resolution_x, sc.render.resolution_y = width, VIEW_H
        sc.render.resolution_percentage = 100
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.sensor_width = 36.0
        cam.data.lens = F_PX * 36.0 / width
        cam.data.clip_start, cam.data.clip_end = 0.1, 5000
        cam.location = (0, -Z0, CAM_H)
        cam.rotation_euler = (math.radians(90), 0, 0)

    def _show(self, band):
        for name, b in self.bands.items():
            for o in b["coll"].all_objects:
                o.visible_camera = name == band

    def _render(self, path, width, transparent=True):
        self._camera(width)
        self.sc.render.film_transparent = transparent
        self.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
        return premul(to_lin(img[..., :3]), img[..., 3])

    @staticmethod
    def project(pos, f_band, width):
        """Pozice bodu (x, y, z) v obraze vrstvy šířky width (kamera uprostřed)."""
        x, y, z = pos
        d = y + Z0
        return width / 2 + F_PX * x / d, HORIZON - F_PX * (z - CAM_H) / d, F_PX / d

    def render(self, out_dir, samples=24, colors=128, prev_dir=None, meta=None):
        os.makedirs(out_dir, exist_ok=True)
        tmp = os.path.join("/home/claude/scratch/arena3d", os.path.basename(out_dir))
        os.makedirs(tmp, exist_ok=True)
        self.sc.cycles.samples = samples
        t0 = time.time()
        entries = []
        # obloha
        self._show("__none__")
        sky = self._render(os.path.join(tmp, "sky.png"), VIEW_W, transparent=False)
        if self.star_cfg:
            n, rows, seed = self.star_cfg
            r = np.random.default_rng(seed)
            ys = r.integers(rows[0], rows[1], n)
            xs = r.integers(0, VIEW_W, n)
            br = r.random(n) ** 3 * 0.9 + 0.08
            fade = np.clip((rows[1] - ys) / (rows[1] - rows[0]) * 1.6, 0, 1)
            col = np.array([[0.85, 0.9, 1.0], [1.0, 0.92, 0.8], [0.8, 0.85, 1.0]], np.float32)[r.integers(0, 3, n)]
            for x, y_, b_, c, fd in zip(xs, ys, br, col, fade):
                sky[y_, x, :3] = np.maximum(sky[y_, x, :3], c * b_ * fd)
                if b_ > 0.6:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = y_ + dy, x + dx
                        if 0 <= yy < VIEW_H and 0 <= xx < VIEW_W:
                            sky[yy, xx, :3] = np.maximum(sky[yy, xx, :3], c * b_ * fd * 0.35)
        L = Layer("l0_sky", 0.0)
        L.cv.px = sky
        entries.append((0.0, L, False))
        # pásy podle paralaxy (podlaha patří mezi f < 0,5 a f ≥ 0,5)
        for name, b in sorted(self.bands.items(), key=lambda kv: kv[1]["f"]):
            if name == "floor":
                continue
            self._show(name)
            w = layer_w(b["f"])
            px = self._fogged(self._render(os.path.join(tmp, f"{name}.png"), w), b["f"])
            L = Layer(name, b["f"], w=w, **({"front": True} if b["front"] else {}))
            L.cv.px = px
            self._decorate(L, name, b["f"], w)
            entries.append((b["f"], L, b["front"]))
            print(f"  pás {name} f={b['f']} {w} px  {time.time() - t0:.0f} s", flush=True)
        floor = None
        if "floor" in self.bands:
            self._show("floor")
            px = self._render(os.path.join(tmp, "floor.png"), 1760)
            floor = px[FLOOR_TOP:]
        # pořadí: f < 0,5, podlaha, f ≥ 0,5 (zeď na kraji podlahy ji překryje), popředí
        out = []
        idx = 0
        layers_json = []
        placed_floor = False
        for f, L, front in sorted(entries, key=lambda e: (e[2], e[0])):
            if floor is not None and not placed_floor and (f >= 0.5 or front):
                layers_json.append(self._save_floor(out_dir, f"l{idx}_floor", floor, colors, out))
                idx += 1
                placed_floor = True
            L.name = f"l{idx}_{L.name}" if not L.name.startswith("l0_") else L.name
            e, cv = L.save(out_dir, colors)
            layers_json.append(e)
            out.append((e, cv))
            idx += 1
        if floor is not None and not placed_floor:
            layers_json.append(self._save_floor(out_dir, f"l{idx}_floor", floor, colors, out))
        doc = {"id": meta["id"], "name": meta["name"], "horizon": HORIZON, **{k: v for k, v in meta.items() if k not in ("id", "name")},
               "layers": layers_json}
        with open(os.path.join(out_dir, "arena.json"), "w") as fh:
            json.dump(doc, fh, ensure_ascii=False)
        if prev_dir:
            os.makedirs(prev_dir, exist_ok=True)
            for cam in (0, 480, 960):
                preview(out, os.path.join(prev_dir, f"{meta['id']}_cam{cam}.png"), cam)
        print(f"HOTOVO {meta['id']} {time.time() - t0:.0f} s", flush=True)

    def _save_floor(self, out_dir, name, px, colors, out):
        cv = Canvas(px.shape[1], px.shape[0])
        cv.px = px.copy()  # průhledná tam, kde podlaha končí (propast, kyselina, voda za ní)
        save_layer(os.path.join(out_dir, name + ".png"), cv, colors)
        e = {"type": "floor", "img": name + ".png", "y": FLOOR_TOP, "far": 0.5, "near": round((VIEW_H - HORIZON) / (GROUND_Y - HORIZON), 4)}
        out.append((e, cv))
        return e

    def _decorate(self, L, band, f, width):
        """Plameny a záře pásu jako animované části vrstvy."""
        for i, (b, pos, h) in enumerate(self.fires):
            if b != band:
                continue
            x, y, s = self.project(pos, f, width)
            hp = max(6, int(h * s))
            wp = max(4, int(hp * 0.6))
            frames = water.flame_frames(8, hp, wp, self.rng)
            L.add_anim((x - wp / 2, y - hp, wp, hp), frames, ticks=4, phase=i * 3)
            gw = int(hp * 2.6)
            L.add_glow((x - gw / 2, y - hp * 0.5 - gw / 2, gw, gw), water.glow(gw, gw, (1.0, 0.55, 0.2), 0.35),
                       base=0.6, amp=0.35, freq=0.09 + 0.02 * (i % 3), phase=i * 1.7)
        for i, (b, pos, r, col, strength, freq) in enumerate(self.glows):
            if b != band:
                continue
            x, y, s = self.project(pos, f, width)
            gw = max(8, int(2 * r * s))
            L.add_glow((x - gw / 2, y - gw / 2, gw, gw), water.glow(gw, gw, col, strength), base=0.6, amp=0.35, freq=freq, phase=i * 2.1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arenas", nargs="+")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--colors", type=int, default=128)
    ap.add_argument("--preview", default="/home/claude/scratch/arena3d/preview")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "..", "assets", "arenas"))
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    for arena in a.arenas:
        mod = importlib.import_module(arena.replace("-", "_"))
        K = Kit(seed=mod.META.get("seed", 11))
        mod.build(K)
        out = os.path.abspath(os.path.join(a.out, arena))
        K.render(out, a.samples, a.colors, a.preview, {k: v for k, v in mod.META.items() if k not in ("seed", "motion")})
        motion.apply(out, mod.META)  # mlha, kmitání, třpyt (tools/arenas/motion.py)


if __name__ == "__main__":
    main()
