"""Effect meshes for Roblox, built in stock Blender with painted skins.

    import vfx_meshes
    vfx_meshes.build(R, "Void", {
        "Dome":  ("dome",  dict(radius=10),                       "Void_MeshBarrier.png"),
        "Swirl": ("swirl", dict(radius=5, top_radius=9, height=24, width=4, turns=1.75), "Void_MeshWind.png"),
        "Wave":  ("wave",  dict(radius=8, top_radius=11, height=2.5), "Void_MeshWind.png"),
        "Spikes":("spikes",dict(radius=4, reach=11, height=7),    "Void_MeshWind.png"),
    })
    # R is a vfx_kit.Tools. Look with R.look("Void"), hand over with R.pack("VoidKit", "Void")

Everything is an open sheet, so open edges are expected here.
"""
import math
import os

import bpy


def _spikes(R, name, radius=4, reach=11, height=7, points=14, seed=1):
    """Jagged crown bursting out of the ground, uneven like a real impact."""
    import random
    rnd = random.Random(seed)
    tall = [rnd.uniform(.45, 1.0) for _ in range(points)]

    def point(u, v):
        f = u * points
        k, frac = int(f) % points, f - int(f)
        peak = (1 - abs(frac * 2 - 1)) * tall[k]
        rad = radius + (reach - radius) * v * peak
        ang = u * math.tau
        return (math.cos(ang) * rad, math.sin(ang) * rad, height * v * peak)
    return R.vfx_surface(name, point, columns=points * 4, rows=4)


def _beamtube(R, name, radius=2, height=40):
    return R.vfx_cone(name, radius, height, tip_radius=radius * .35, segments=32)


def _disc(R, name, radius=13):
    """Flat square card for round painted art; tilt it and Spin it in Studio."""
    return R.vfx_surface(name, lambda u, v: ((u - .5) * 2 * radius, (v - .5) * 2 * radius, 0), columns=2, rows=2)


def _rock(R, name, radius=1, seed=3, detail=4):
    """Weathered stone: noise-pushed sphere, smooth shaded. Give it a stone Material in Studio, no texture."""
    import bmesh
    import bpy
    from mathutils import Vector, noise
    mesh, bm = bpy.data.meshes.new(name), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    off = Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    for v in bm.verts:
        n = v.co.normalized()
        d = 1 + .42 * noise.noise(n * .9 + off) + .20 * noise.noise(n * 2.3 + off) + .07 * noise.noise(n * 6 + off)
        planes = max(0, n.dot(Vector((.5, .3, .8)).normalized()) - .72) + max(0, n.dot(Vector((-.7, .5, -.3)).normalized()) - .70)
        v.co = n * (d - planes * .55) * radius  # two worn-flat faces keep it from reading as a ball
        v.co.z *= .78
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


SHAPES = {
    "rock": _rock,
    "disc": _disc,
    "dome": lambda R, n, radius=10, **k: R.vfx_shell(n, radius, segments=48, rings=16, dome=True, **k),
    "sphere": lambda R, n, radius=6, segments=48, rings=24, **k: R.vfx_shell(n, radius, segments=segments, rings=rings, dome=False, **k),
    "swirl": lambda R, n, radius=5, height=24, width=4, turns=1.75, top_radius=9: R.vfx_swirl(
        n, radius, height, width, turns=turns, top_radius=top_radius, segments=128),
    "wave": lambda R, n, radius=8, height=2.5, top_radius=11: R.vfx_ring(
        n, radius, width=3, height=height, top_radius=top_radius, segments=64),
    "slash": lambda R, n, radius=9, width=3.5, sweep=190: R.vfx_arc(n, radius, width, sweep=sweep, segments=48),
    "spikes": _spikes,
    "tube": _beamtube,
}


def _material(R, name, png, folder):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = next((n for n in nodes if n.type == "TEX_IMAGE"), None) or nodes.new("ShaderNodeTexImage")
    path = png if os.path.isabs(png) else os.path.join(R.FILES_DIR, folder, png)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.reload()  # a redrawn PNG under the same name is otherwise served from memory
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])  # without it the import arrives opaque
    nodes.active = tex
    return mat


def build(R, collection, parts, folder="vfx"):
    """Build every part into `collection`, stand it on the ground, save <collection>.blend."""
    col = bpy.data.collections.get(collection) or bpy.data.collections.new(collection)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for name, (shape, args, png) in parts.items():
        SHAPES[shape](R, name, **args)
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.data.materials.clear()
        if png:  # None: plain part, coloured in Studio (e.g. the black core of a black hole)
            obj.data.materials.append(_material(R, collection + "_" + name, png, folder))
        obj.location = (0, 0, 0)
        low = min(v.co.z for v in obj.data.vertices)
        if shape != "sphere":
            obj.location.z = -low
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        print(f"{name}: {shape}, {tris} tris, size {tuple(round(d, 1) for d in obj.dimensions)}, "
              f"height offset {round(-low, 2)}")
    path = os.path.join(R.FILES_DIR, collection + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path
