"""Tool belt for the painters and mesh makers. Needs stock Blender and nothing else: no add-on, no server.

    Blender -b --factory-startup -P my_effect.py -- OUTDIR

my_effect.py:

    import sys; sys.path.insert(0, "<skill>/scripts")
    import vfx_kit, vfx_textures, vfx_meshes
    R = vfx_kit.Tools(sys.argv[-1])                    # everything is written below OUTDIR
    T = vfx_textures.Kit(R, prefix="Void_", seed=21)
    T.sigil(points=5); T.impact(); T.burst(); T.mesh_barrier()
    vfx_meshes.build(R, "Void", {"Dome": ("dome", dict(radius=10), "Void_MeshBarrier.png")})
    R.sheet()                                          # _sheet.png: look at it before going on
    R.look("Void")                                     # _look_Void.png: the meshes from the side
    R.pack("VoidKit", "Void")                          # upload/VoidKit.glb: meshes and every image in ONE file

One GLB means one import and one permission. Each image rides on a small card called Tex_<file name>;
assets/luau/ReadKit.luau turns the imported model into a table of ids.
"""
import json
import math
import os
import re

import numpy as np

from pil_lite import Image

TAU = 2 * np.pi


class Tools:
    def __init__(self, folder):
        self.FILES_DIR = os.path.abspath(os.path.expanduser(folder))
        self.made = []
        os.makedirs(self.FILES_DIR, exist_ok=True)

    # ---------- images ----------
    def _write(self, name, rgba, folder):
        where = os.path.join(self.FILES_DIR, folder or "vfx")
        os.makedirs(where, exist_ok=True)
        path = os.path.join(where, name + ".png")
        Image.fromarray(np.clip(rgba * 255 + .5, 0, 255).astype(np.uint8), "RGBA").save(path)
        if path not in self.made:
            self.made.append(path)
        return path

    @staticmethod
    def _rgba(image):
        """alpha, (alpha, value), RGB or RGBA -> RGBA"""
        if isinstance(image, tuple):
            alpha, value = image
            return np.dstack([value, value, value, alpha]).astype(np.float32)
        if image.ndim == 2:
            return np.dstack([np.ones(image.shape + (3,)), image]).astype(np.float32)
        if image.shape[2] == 3:
            return np.dstack([image, np.ones(image.shape[:2])]).astype(np.float32)
        return image.astype(np.float32)

    def draw_texture(self, name, image, size=1024, folder=None):
        return self._write(name, self._rgba(image(size) if callable(image) else image), folder)

    def draw_flipbook(self, name, frame, grid=4, fps=24, folder=None, size=1024):
        """frame(t, size) with t from 0 to 1 returns alpha or (alpha, value). 1024 is the largest image Roblox keeps whole."""
        n, cell = grid * grid, size // grid
        out = np.zeros((size, size, 4), np.float32)
        for i in range(n):
            tile = self._rgba(frame(i / (n - 1), cell))
            y, x = i // grid * cell, i % grid * cell
            out[y:y + cell, x:x + cell] = tile
            rim = max(tile[0, :, 3].max(), tile[-1, :, 3].max(), tile[:, 0, 3].max(), tile[:, -1, 3].max())
            if rim > .05:
                print(f"WARNING {name}: frame {i} touches the edge of its cell ({rim:.2f}); it will bleed into the next one")
        path = self._write(name + ".flipbook", out, folder)
        json.dump({"grid": grid, "fps": fps}, open(path[:-4] + ".json", "w"))
        return path

    @staticmethod
    def tex_coords(size):
        """x to the right, y up, both -1..1"""
        c = (np.arange(size) + .5) / size * 2 - 1
        return np.meshgrid(c, -c)

    @staticmethod
    def tex_noise(size, scale=4, octaves=4, seed=0):
        """Tiling cloud noise, 0..1 around .5. scale: lumps across the image."""
        rng = np.random.default_rng(seed)
        k = np.hypot(np.fft.fftfreq(size)[:, None], np.fft.rfftfreq(size)[None]) * size
        out = np.zeros((size, size))
        for o in range(octaves):
            f = scale * 2 ** o
            layer = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((size, size))) * np.exp(-((k - f) / (f * .45)) ** 2), s=(size, size))
            out += layer / (layer.std() + 1e-9) * .5 ** o
        lo, hi = np.percentile(out, (1, 99))
        return np.clip((out - lo) / (hi - lo), 0, 1)

    @staticmethod
    def tex_sample(n, u, v):
        """Read a tiling image at u, v (1 = once across)."""
        h, w = n.shape
        x, y = np.asarray(u) * w, np.asarray(v) * h
        x0, y0 = np.floor(x), np.floor(y)
        fx, fy = x - x0, y - y0
        x0, y0 = x0.astype(int) % w, y0.astype(int) % h
        x1, y1 = (x0 + 1) % w, (y0 + 1) % h
        return (n[y0, x0] * (1 - fx) + n[y0, x1] * fx) * (1 - fy) + (n[y1, x0] * (1 - fx) + n[y1, x1] * fx) * fy

    @staticmethod
    def tex_edge(d, at=0, soft=.01):
        """0 below `at`, 1 above it, blended over `soft` to each side"""
        t = np.clip((np.asarray(d) - at + soft) / (2 * soft + 1e-9), 0, 1)
        return t * t * (3 - 2 * t)

    def tex_warp(self, x, y, amount=.1, scale=3, seed=0, t=0):
        """Push coordinates about with noise; moving t makes it crawl."""
        size = x.shape[0]
        a, b = self.tex_noise(size, scale, 3, seed + 71), self.tex_noise(size, scale, 3, seed + 72)
        u, v = x * .5 + .5, y * .5 + .5
        return x + (self.tex_sample(a, u, v + t) - .5) * 2 * amount, y + (self.tex_sample(b, u + t, v) - .5) * 2 * amount

    @staticmethod
    def tex_ease(t, power=3):
        """fast, then slowing"""
        return 1 - (1 - np.clip(t, 0, 1)) ** power

    def sheet(self, paths=None, tile=400, cols=4, bg=(92, 104, 118)):
        """Contact sheet on grey, so white-on-alpha art can be judged. Prints the order: there are no labels."""
        paths = paths or self.made
        s = Image.new("RGB", (cols * tile, -(-len(paths) // cols) * tile), bg)
        for i, p in enumerate(paths):
            im = Image.open(p)
            if im.a.shape[2] == 1:
                im = Image.fromarray(np.repeat(im.a, 3, 2))
            im = im.resize((tile - 10, tile - 10), Image.LANCZOS)
            s.paste(im, (i % cols * tile + 5, i // cols * tile + 5), im)
            print(f"sheet row {i // cols + 1} column {i % cols + 1}: {os.path.basename(p)}")
        path = os.path.join(self.FILES_DIR, "_sheet.png")
        s.save(path)
        return path

    # ---------- meshes (open sheets, painted skin, z up) ----------
    @staticmethod
    def vfx_surface(name, fn, columns=32, rows=8):
        """fn(u, v) -> (x, y, z), u and v 0..1; v = 1 is the top of the image"""
        import bmesh
        import bpy
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        grid = [[bm.verts.new(fn(c / columns, r / rows)) for c in range(columns + 1)] for r in range(rows + 1)]
        for r in range(rows):
            for c in range(columns):
                q = [(c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1)]
                f = bm.faces.new([grid[b][a] for a, b in q])
                f.smooth = True
                for loop, (a, b) in zip(f.loops, q):
                    loop[uv].uv = (a / columns, b / rows)
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def vfx_cone(self, name, radius, height, tip_radius=0, segments=32):
        def at(u, v):
            r = radius + (tip_radius - radius) * v
            return r * math.cos(u * math.tau), r * math.sin(u * math.tau), height * v
        return self.vfx_surface(name, at, segments, 6)

    def vfx_shell(self, name, radius, segments=48, rings=16, dome=True):
        def at(u, v):
            a = v * math.pi / 2 if dome else (v - .5) * math.pi
            a = min(a, math.pi / 2 - .004)  # an exact pole folds faces onto one point
            return radius * math.cos(a) * math.cos(u * math.tau), radius * math.cos(a) * math.sin(u * math.tau), radius * math.sin(a)
        return self.vfx_surface(name, at, segments, rings)

    def vfx_swirl(self, name, radius, height, width, turns=1.75, top_radius=None, segments=128):
        top = radius if top_radius is None else top_radius

        def at(u, v):
            r, a = radius + (top - radius) * u, u * turns * math.tau
            return r * math.cos(a), r * math.sin(a), (height - width) * u + width * v
        return self.vfx_surface(name, at, segments, 4)

    def vfx_ring(self, name, radius, width=3, height=2.5, top_radius=None, segments=64):
        """Wall that leans out to top_radius (or by `width`)."""
        top = radius + width if top_radius is None else top_radius

        def at(u, v):
            r = radius + (top - radius) * v ** 1.6
            return r * math.cos(u * math.tau), r * math.sin(u * math.tau), height * v
        return self.vfx_surface(name, at, segments, 6)

    def vfx_arc(self, name, radius, width, sweep=190, segments=48):
        """Flat crescent, pointed at both ends, sharp edge outside."""
        def at(u, v):
            a = math.radians(sweep) * (u - .5)
            r = radius - width * math.sin(math.pi * u) ** .75 * (1 - v)
            return r * math.cos(a), r * math.sin(a), 0
        return self.vfx_surface(name, at, segments, 4)

    # ---------- look and hand over ----------
    def look(self, collection, name=None, size=(1100, 700), direction=(.55, -1, .45)):
        """Picture of a collection as Studio will show it: flat painted skins on dark grey."""
        import bpy
        from mathutils import Vector
        scene, objects = bpy.context.scene, [o for o in bpy.data.collections[collection].objects if o.type == "MESH"]
        step, x = 0, 0
        home = {o: o.location.copy() for o in objects}
        for o in objects:  # side by side
            o.location.x = x + max(o.dimensions.x, 1) / 2
            x += max(o.dimensions.x, 1) * 1.12
        bpy.context.view_layer.update()
        points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
        mid = sum(points, Vector()) / len(points)
        camera = bpy.data.objects.new("LookCamera", bpy.data.cameras.new("LookCamera"))
        scene.collection.objects.link(camera)
        way = Vector(direction).normalized()
        camera.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
        camera.data.type, camera.data.clip_end = "ORTHO", 1e5
        camera.location = mid + way * 1e3
        bpy.context.view_layer.update()
        turned = [camera.matrix_world.inverted() @ p for p in points]
        wide, tall = (max(abs(p[i]) for p in turned) * 2 for i in (0, 1))
        camera.data.ortho_scale = max(wide, tall * size[0] / size[1]) * 1.08
        scene.camera = camera
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light, scene.display.shading.color_type = "FLAT", "TEXTURE"
        scene.view_settings.view_transform = "Standard"
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = *size, 100
        shown = {o: o.hide_render for o in scene.objects}
        for o in scene.objects:
            o.hide_render = o not in objects
        path = os.path.join(self.FILES_DIR, "_look_" + (name or collection) + ".png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        for o, h in shown.items():
            o.hide_render = h
        for o, p in home.items():
            o.location = p
        bpy.data.objects.remove(camera)
        return path

    def pack(self, name, *collections, images=None):
        """Writes upload/<name>.glb and <name>.json (centre and size of every part, in Roblox axes)."""
        import bpy
        scene = bpy.context.scene
        objects = [o for c in collections for o in bpy.data.collections[c].objects if o.type == "MESH"]
        cards = []
        for path in self.made if images is None else images:
            tag = "Tex_" + re.sub(r"\.flipbook$", "", os.path.basename(path)[:-4])
            card = self.vfx_surface(tag, lambda u, v: (u - .5, v - .5, 0), 1, 1)
            card.data.materials.append(self.skin(tag, path))
            cards.append(card)
        info = {}
        bpy.context.view_layer.update()
        for o in objects + cards:
            points = [o.matrix_world @ v.co for v in o.data.vertices]
            lo, hi = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
            m, s = [(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)]
            info[o.name] = [round(q, 4) for q in (m[0], m[2], -m[1], s[0], s[2], s[1])]
            o.data.name = o.name  # the importer names parts after the mesh data
            tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
            if tris > 20000:
                print(f"WARNING {o.name}: {tris} triangles, Roblox takes 20000 per part")
        for o in scene.objects:
            o.select_set(o in objects or o in cards)
        os.makedirs(os.path.join(self.FILES_DIR, "upload"), exist_ok=True)
        path = os.path.join(self.FILES_DIR, "upload", name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                                  export_image_format="AUTO", export_animations=False)
        json.dump(info, open(os.path.join(self.FILES_DIR, name + ".json"), "w"))
        for card in cards:
            bpy.data.objects.remove(card)
        print(f"{path}: {len(objects)} meshes, {len(cards)} images, {os.path.getsize(path) / 1e6:.1f} MB")
        return path

    @staticmethod
    def skin(name, png):
        """Material with the image as colour and alpha, which is what survives the trip into Roblox."""
        import bpy
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        tex = next((n for n in nodes if n.type == "TEX_IMAGE"), None) or nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(png, check_existing=True)
        tex.image.reload()  # a redrawn PNG under the same name is otherwise served from memory
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        nodes.active = tex
        return mat
