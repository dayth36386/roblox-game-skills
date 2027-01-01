"""lineup.py: several finished models photographed the same way, to compare old with new, or ours with somebody else's.

    Blender -b --factory-startup -P lineup.py -- OUT_FOLDER FILE.glb[=NAME] ... [views=three,front,side,back,close,far] [res=640] [far=90]

Every model is brought to the same height (or to the same longest side with by=size), stands on the same ground in the same sun,
and is seen by the same lens. Writes OUT_FOLDER/NAME_VIEW.png. far=90 is the distance in studs at which the far picture is taken
when the model is TALL studs high (tall=6): the picture is then cut out and enlarged, as the eye does.
turn=NAME:90 turns one model that looks another way, close=NAME:.7:.1 points its close view at 70 % of its height, 10 % to its left.
Metal, roughness and slopes in the files are used, so this is also how SurfaceAppearance will look."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
OUT, files, K = os.path.abspath(a[0]), [], dict(views="three,front,side,back,close,far", res="640", far="90", tall="6", by="height", turn="", close="", samples="32", ground="1")
for w in a[1:]:
    k, _, v = w.partition("=")
    if k in K:
        K[k] = v
    else:
        files.append((k, v or os.path.splitext(os.path.basename(k))[0]))
turn = {q.split(":")[0]: float(q.split(":")[1]) for q in K["turn"].split(",") if q}
near = {q.split(":")[0]: [float(z) for z in q.split(":")[1:]] for q in K["close"].split(",") if q}
os.makedirs(OUT, exist_ok=True)
WAYS = dict(three=(-.72, -1, .34), front=(0, -1, .12), side=(-1, 0, .12), back=(.6, 1, .34), close=(-.50, -1, .22), far=(-.72, -1, .22), top=(-.3, -.5, 1), right=(.72, -1, .34))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"                                            # a second per picture; Cycles takes ten when Studio is open too
sc.eevee.taa_render_samples, sc.view_settings.view_transform = int(K["samples"]), "Standard"
for k, v in dict(use_shadows=True, use_raytracing=True, use_fast_gi=True, fast_gi_distance=3.0).items():
    if hasattr(sc.eevee, k):
        setattr(sc.eevee, k, v)
w = bpy.data.worlds.new("Sky")
sc.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
bg = next(n for n in N if n.type == "BACKGROUND")
co, sep, ramp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
L.new(co.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs[2], ramp.inputs[0]); L.new(ramp.outputs[0], bg.inputs[0])
e = ramp.color_ramp.elements
e[0].position, e[0].color, e[1].position, e[1].color = .0, (.60, .66, .70, 1), .7, (.26, .46, .80, 1)
bg.inputs[1].default_value = .85
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.data.color, sun.data.angle = 3.1, (1, .95, .86), .03
sun.rotation_euler = Vector((-.55, -.75, 1.05)).to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(sun)
if K["ground"] == "1":
    g = bpy.data.meshes.new("Ground")
    g.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    go = bpy.data.objects.new("Ground", g)
    sc.collection.objects.link(go)
    gm = bpy.data.materials.new("Ground")
    gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.20, .27, .16, 1)
    g.materials.append(gm)
cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
cam.data.clip_end, cam.data.sensor_width = 5000, 36
sc.collection.objects.link(cam)
sc.camera = cam
R = int(K["res"])
sc.render.resolution_x = sc.render.resolution_y = R
sc.render.image_settings.file_format = "PNG"


def cloud(objs):
    out = []
    for o in objs:
        P = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", P)
        m = np.array(o.matrix_world)
        out.append(P.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    return np.vstack(out)


for path, name in files:
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in was]
    hub = bpy.data.objects.new("Hub", None)
    sc.collection.objects.link(hub)
    for o in new:
        if o.parent is None:
            o.parent = hub
    bpy.context.view_layer.update()
    mesh = [o for o in new if o.type == "MESH"]
    P = cloud(mesh)
    size = np.ptp(P, 0)
    k = float(K["tall"]) / (size[2] if K["by"] == "height" else size.max())
    mid = (P.max(0) + P.min(0)) / 2
    hub.matrix_world = Matrix.Scale(k, 4) @ Matrix.Rotation(math.radians(turn.get(name, 0)), 4, "Z") @ Matrix.Translation((-mid[0], -mid[1], -P[:, 2].min()))
    bpy.context.view_layer.update()
    P = cloud(mesh)
    tris = sum(len(f.vertices) - 2 for o in mesh for f in o.data.polygons)
    print(f"{name}: {tris} triangles, {len(mesh)} parts, pictures", sorted({tuple(i.image.size) for o in mesh for m in o.data.materials if m and m.use_nodes for i in m.node_tree.nodes if i.type == "TEX_IMAGE" and i.image}), flush=True)
    for view in K["views"].split(","):
        way = Vector(WAYS[view]).normalized()
        q = way.to_track_quat("Z", "Y")
        cam.rotation_euler = q.to_euler()
        M = np.array(q.to_matrix())
        c = (P.max(0) + P.min(0)) / 2
        flat = (P - c) @ M
        shift = (flat.max(0) + flat.min(0)) / 2
        half = max(np.ptp(flat[:, 0]), np.ptp(flat[:, 1])) / 2
        aim = c + M @ np.array([shift[0], shift[1], 0])
        cam.data.lens = 60
        if view == "close":
            z = near.get(name, [.68, 0])
            half *= .36
            aim = np.array([c[0] + z[1] * size[0] * k, c[1], P[:, 2].max() * z[0]])
        sc.render.resolution_percentage = 100
        dist = half * 1.08 / (18 / 60) + flat[:, 2].max() * (.9 if view != "close" else 1)
        if view == "far":                                                       # a player's lens (70 degrees), far away, one pixel of the screen stays one pixel
            dist = float(K["far"])
            screen = 1080 / (2 * dist * math.tan(math.radians(35)))               # pixels for one stud on a 1080 high screen
            px = max(48, int(2.3 * half * screen))
            sc.render.resolution_x = sc.render.resolution_y = px
            cam.data.lens = 18 * dist / (px / screen / 2)
        cam.location = Vector(aim) + way * dist
        sc.render.filepath = f"{OUT}/{name}_{view}.png"
        bpy.ops.render.render(write_still=True)
        sc.render.resolution_x = sc.render.resolution_y = R
    for o in new + [hub]:
        bpy.data.objects.remove(o)
print("done", flush=True)
