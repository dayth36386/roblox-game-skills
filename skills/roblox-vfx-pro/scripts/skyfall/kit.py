"""Collects sword + effect sheets into one GLB (stock Blender). Writes kit.json: centre and size of every part in Roblox axes."""
import bpy, bmesh, math, json, sys, os
W = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=W + "/sword.blend"); sc = bpy.context.scene
for o in [o for o in sc.objects if o.type != "MESH"]: bpy.data.objects.remove(o)
def mat(name, png, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{W}/{png}.png"); t.links.new(i.outputs["Color"], b.inputs["Base Color"])
    if alpha: t.links.new(i.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0, 1
    return m
def surf(name, fn, cols, rows, m, uvf=None):
    bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap"); g = [[bm.verts.new(fn(c / cols, r / rows)) for c in range(cols + 1)] for r in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            q = [(c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1)]; f = bm.faces.new([g[b][a] for a, b in q]); f.smooth = True
            for lp, (a, b) in zip(f.loops, q): lp[L].uv = uvf(a / cols, b / rows) if uvf else (a / cols, b / rows)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
def dish(u, v):  # storm deck: funnel mouth sagging at the lip, square grid with a planar skin
    x, y = u * 2 - 1, v * 2 - 1; r = math.hypot(x, y); return (x * 10, y * 10, -1.5 * math.exp(-((r - .20) / .16) ** 2) - .9 * math.exp(-(r / .55) ** 2) + .35 * math.sin(math.atan2(y, x) * 3 + r * 5) * r)
flat = lambda u, v: ((u - .5) * 20, (v - .5) * 20, 0)
surf("Cloud", dish, 40, 40, mat("Cloud", "Cloud", True)); surf("Cracks", flat, 1, 1, mat("Cracks", "Cracks", True)); surf("Seal", flat, 1, 1, mat("Seal", "Seal", True))
def tube(r0, r1, h, p=1): return lambda u, v: ((r0 + (r1 - r0) * v ** p) * math.cos(u * math.tau), (r0 + (r1 - r0) * v ** p) * math.sin(u * math.tau), v * h)
surf("Dust", tube(10, 12.2, 4, 1.8), 64, 6, mat("Dust", "Dust", True), lambda u, v: (u * 2, v)); surf("Wind", tube(1.0, 2.1, 10, 1.5), 40, 8, mat("Wind", "Wind", True), lambda u, v: (u * 2, v))
for k, n in enumerate(("Shaft", "White", "BladeGlow", "HiltGlow")): o = surf("Tex" + n, lambda u, v: (u - .5, v - .5, 0), 1, 1, mat("Tex" + n, n, n == "Shaft"))
info = {}
for o in sc.objects:
    c = [o.matrix_world @ v.co for v in o.data.vertices]; lo = [min(p[i] for p in c) for i in range(3)]; hi = [max(p[i] for p in c) for i in range(3)]
    m, s = [(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)]; info[o.name] = [round(q, 4) for q in (m[0], m[2], -m[1], s[0], s[2], s[1])]
json.dump(info, open(W + "/kit.json", "w")); sc.collection
bpy.ops.object.select_all(action="SELECT"); [setattr(o, "hide_render", False) for o in sc.objects]
os.makedirs(W + "/upload", exist_ok=True)
bpy.ops.export_scene.gltf(filepath=W + "/upload/SkyfallKit.glb", export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_image_format="AUTO", export_animations=False)
print("KIT", len(info), sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects)); print(json.dumps(info))
