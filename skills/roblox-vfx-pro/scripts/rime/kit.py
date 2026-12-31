"""Ice for the skill Rimebreaker: three crystal clusters, the shell round a frozen figure and two splinters (one shared picture),
the frozen floor, the front that races over it and a sweep of the blade.
blender -b --factory-startup -P kit.py -- OUT_FOLDER [seed]      writes upload/RimeKit.glb, _look_Rime.png and _sheet.png"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from vfx_kit import Tools
A = sys.argv[sys.argv.index("--") + 1:]
R = Tools(A[0]); OUT = R.FILES_DIR; SEED = int(A[1]) if len(A) > 1 else 8
rng = np.random.default_rng(SEED)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
col = bpy.data.collections.new("Rime"); bpy.context.scene.collection.children.link(col)

# ---------- crystals: flat facets on purpose; the skin draws light along every edge
def crystal(bm, layer, foot, way, long, thick, sides=6):
    turn = Vector((0, 0, 1)).rotation_difference(Vector(way).normalized()).to_matrix() @ Matrix.Rotation(rng.uniform(0, 6.3), 3, "Z")
    ang = (np.arange(sides) + rng.uniform(-.22, .22, sides)) / sides * 2 * math.pi
    rad = rng.uniform(.78, 1.12, sides) * thick
    flat = rng.uniform(.62, .95)
    def ring(z, k, slant):
        vs = []
        for a, r in zip(ang, rad):
            x, y = math.cos(a) * r * k, math.sin(a) * r * k * flat
            v = bm.verts.new(Vector(foot) + turn @ Vector((x, y, z + slant * x)))
            v[layer] = z / long; vs.append(v)
        return vs
    cut = rng.uniform(.62, .8)
    a, b, c = ring(-.06 * long, .78, 0), ring(.2 * long, 1.0, 0), ring(cut * long, .8, rng.uniform(-.9, .9))
    tip = bm.verts.new(Vector(foot) + turn @ Vector((rng.uniform(-.35, .35) * thick, rng.uniform(-.3, .3) * thick, long))); tip[layer] = 1
    for lo, hi in ((a, b), (b, c)):
        for i in range(sides): bm.faces.new((lo[i], lo[(i + 1) % sides], hi[(i + 1) % sides], hi[i]))
    for i in range(sides): bm.faces.new((c[i], c[(i + 1) % sides], tip))
    bm.faces.new(a[::-1])
def group(name, build):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); layer = bm.verts.layers.float.new("along")
    build(bm, layer); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def tall(bm, l):                                                                      # one leader, the rest lean away from it
    crystal(bm, l, (0, 0, 0), (.06, .02, 1), 9.4, .95)
    for i in range(12):                                                                # small ones that break out at the foot
        a = i * 2.4; r = 1.9 + rng.uniform(-.4, .5); lean = .75 + r * .2
        crystal(bm, l, (math.cos(a) * r * .8, math.sin(a) * r * .7, 0), (math.cos(a) * lean, math.sin(a) * lean, 1), rng.uniform(1.4, 3.0), rng.uniform(.26, .46), 5)
    for i in range(10):
        a = i * 2.4 + rng.uniform(-.3, .3); r = rng.uniform(.5, 1.35); lean = .14 + r * .26
        crystal(bm, l, (math.cos(a) * r, math.sin(a) * r * .8, 0), (math.cos(a) * lean, math.sin(a) * lean, 1), 7.4 * (1 - r * .3) * rng.uniform(.6, 1.15), rng.uniform(.42, .74))
def row(bm, l):                                                                       # a broken comb along X, swept to one side like something the blade tore up
    for i in range(12):
        x = -4.4 + i * .8 + rng.uniform(-.25, .25); k = math.sin((i + 1) / 13 * math.pi)
        crystal(bm, l, (x, rng.uniform(-.5, .5), 0), (.42 + rng.uniform(-.12, .2), rng.uniform(-.3, .15), 1), (1.6 + 4.2 * k) * rng.uniform(.55, 1.25), .3 + .36 * k * rng.uniform(.7, 1.1), 5)
        crystal(bm, l, (x + .3, rng.uniform(-.7, .7), 0), (.8 + rng.uniform(-.3, .3), rng.uniform(-.8, .8), 1), rng.uniform(.8, 1.9), rng.uniform(.2, .36), 5)
def low(bm, l):
    for i in range(20):
        a = i * 2.4; r = .2 + 1.9 * math.sqrt(i / 20); lean = .25 + r * .38
        crystal(bm, l, (math.cos(a) * r, math.sin(a) * r, 0), (math.cos(a) * lean, math.sin(a) * lean, 1), rng.uniform(1.4, 3.6) * (1.25 - r * .3), rng.uniform(.28, .52), 5)
def husk(bm, l):                                                                      # grows out of a standing body, 5 tall; its middle is at the hips
    for i in range(34):
        z = 1 - 2 * (i + .5) / 34; a = i * 2.39996; f = math.sqrt(1 - z * z)
        p = Vector((math.cos(a) * f * 1.05, math.sin(a) * f * .75, z * 2.25)); up = .35 + .5 * (z > 0)
        crystal(bm, l, p * .72, (p.x * 1.0, p.y * 1.25, p.z * .22 + up * rng.uniform(.2, 1.1)), rng.uniform(1.3, 2.9), rng.uniform(.2, .46), 5)
def splinter(k):
    def make(bm, l):
        crystal(bm, l, (0, 0, -.9), (.1, 0, 1), 2.0, .42 * k, 5); crystal(bm, l, (.1, .05, -.4), (.55, .2, .6), 1.1, .26 * k, 5)
        crystal(bm, l, (0, 0, -.2), (-.2, .1, -1), 1.0, .3 * k, 5)
    return make
parts = [group(n, f) for n, f in (("Tall", tall), ("Row", row), ("Low", low), ("Husk", husk), ("Chip1", splinter(1)), ("Chip2", splinter(1.5)))]

# ---------- one picture for all of them
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=.0015, area_weight=0)
bpy.ops.object.mode_set(mode="OBJECT")
def lin(h): return [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294 for i in (0, 2, 4)] + [1]
SIZE = 2048
img = bpy.data.images.new("RimeSkin", SIZE, SIZE); mat = bpy.data.materials.new("RimeBake"); mat.use_nodes = True
N, W = mat.node_tree.nodes, mat.node_tree.links; N.clear()
def node(kind, **p):
    n = N.new(kind)
    for k, v in p.items(): setattr(n, k, v)
    return n
def math_(op, a, b=None, c=None, clamp=False):
    n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if hasattr(v, "links"): W.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]
def ramp(x, *stops):
    n = node("ShaderNodeValToRGB"); e = n.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for s, (p, h) in zip(e, stops): s.position, s.color = p, lin(h)
    W.new(x, n.inputs[0]); return n.outputs[0]
def mix(f, a, b, kind="MIX"):
    n = node("ShaderNodeMix", data_type="RGBA", blend_type=kind); inp = [i for i in n.inputs if i.type == "RGBA"]
    if hasattr(f, "links"): W.new(f, n.inputs[0])
    else: n.inputs[0].default_value = f
    for i, v in zip(inp, (a, b)):
        if hasattr(v, "links"): W.new(v, i)
        else: i.default_value = lin(v)
    return next(o for o in n.outputs if o.type == "RGBA")
geo, bev = node("ShaderNodeNewGeometry"), node("ShaderNodeBevel", samples=12); bev.inputs[0].default_value = .075
dot = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); W.new(geo.outputs["Normal"], dot.inputs[0]); W.new(bev.outputs[0], dot.inputs[1])
edge = math_("MULTIPLY", math_("SUBTRACT", 1, dot.outputs["Value"]), 14, clamp=True)
key = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); W.new(geo.outputs["Normal"], key.inputs[0]); key.inputs[1].default_value = Vector((-.45, -.6, .66)).normalized()
along = node("ShaderNodeAttribute", attribute_name="along").outputs["Fac"]
coord = node("ShaderNodeTexCoord").outputs["Object"]
big = node("ShaderNodeTexNoise"); big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 1.1, 5; W.new(coord, big.inputs["Vector"])
fine = node("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 7, 4; W.new(coord, fine.inputs["Vector"])
vor = node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vor.inputs["Scale"].default_value = 1.25
bend = node("ShaderNodeVectorMath", operation="MULTIPLY_ADD"); W.new(big.outputs["Color"], bend.inputs[0]); bend.inputs[1].default_value = (.9,) * 3; W.new(coord, bend.inputs[2]); W.new(bend.outputs[0], vor.inputs["Vector"])
tone = math_("ADD", math_("MULTIPLY", key.outputs["Value"], .36), math_("MULTIPLY", big.outputs["Fac"], .85))                    # every facet its own shade, clouds inside
body = ramp(tone, (.22, "060F28"), (.46, "143062"), (.66, "3A6CB8"), (.86, "9CC4F4"), (1, "EAF5FF"))
crack = math_("MULTIPLY", math_("SUBTRACT", 1, math_("DIVIDE", vor.outputs["Distance"], .035), clamp=True), math_("MULTIPLY", fine.outputs["Fac"], 1.0))
body = mix(math_("MULTIPLY", crack, .75, clamp=True), body, "CFE6FF")
frost = math_("ADD", math_("SUBTRACT", .20, along), math_("MULTIPLY", math_("SUBTRACT", fine.outputs["Fac"], .5), .7))         # snow at the foot, thinning upwards
body = mix(math_("MULTIPLY", frost, 3.2, clamp=True), body, "DCEAFF")
body = mix(math_("MULTIPLY", math_("SUBTRACT", along, .72), 1.6, clamp=True), body, "D8ECFF")                                  # light gathers in the point
body = mix(math_("MULTIPLY", edge, .95, clamp=True), body, "FFFFFF")
emit, out = node("ShaderNodeEmission"), node("ShaderNodeOutputMaterial"); W.new(body, emit.inputs[0]); W.new(emit.outputs[0], out.inputs[0])
t = node("ShaderNodeTexImage", image=img); N.active = t; t.select = True
for o in parts: o.data.materials.append(mat)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples, sc.cycles.use_denoising = 8, False
try:
    pref = bpy.context.preferences.addons["cycles"].preferences; pref.compute_device_type = "METAL"; pref.get_devices(); [setattr(d, "use", True) for d in pref.devices]; sc.cycles.device = "GPU"
except Exception: pass
sc.render.bake.margin = 6
bpy.ops.object.bake(type="EMIT")
a = np.array(img.pixels[:], np.float32).reshape(SIZE, SIZE, 4); used = float((a[..., :3].max(2) > .004).mean())
a = a.reshape(SIZE // 2, 2, SIZE // 2, 2, 4).mean((1, 3)); a[..., 3] = 1
img.scale(SIZE // 2, SIZE // 2); img.pixels.foreach_set(a.ravel()); img.filepath_raw, img.file_format = OUT + "/RimeSkin.png", "PNG"; img.save()
for o in parts: o.data.materials.clear(); o.data.materials.append(R.skin("RimeSkin", OUT + "/RimeSkin.png")); print(o.name, len(o.data.polygons), "triangles", [round(d, 1) for d in o.dimensions])
print(f"{used:.0%} of the picture used")

# ---------- pictures
def cells(x, y, seed):
    """jittered grid: distance to the nearest point, and to the border between two"""
    r = np.random.default_rng(seed); J = r.random((64, 64, 2)); gx, gy = np.floor(x).astype(int), np.floor(y).astype(int); d1, d2 = np.full(x.shape, 9.), np.full(x.shape, 9.)
    for i in range(-1, 2):
        for j in range(-1, 2):
            p = J[(gx + i) % 64, (gy + j) % 64]; d = np.hypot(gx + i + p[..., 0] - x, gy + j + p[..., 1] - y)
            d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d1, d2 - d1
def polar(n):
    x, y = R.tex_coords(n); return x, y, np.hypot(x, y), np.arctan2(y, x) / (2 * math.pi) + .5
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ragged(r, a, n, seed, depth):                                                       # edge of a sheet of ice: long splinters outward, notches between them
    s = R.tex_noise(1024, 9, 4, seed); q = R.tex_sample(s, a, 0 * a + .3)
    d1, _ = cells(a * 40, 0 * a + .5, seed + 1); tooth = 1 - np.clip(d1 / .62, 0, 1)
    d1, _ = cells(a * 113 % 64, 0 * a + 7.5, seed + 2); small = 1 - np.clip(d1 / .62, 0, 1)
    return .70 + depth * ((q - .4) * .55 + tooth * .5 + small * .2)
def floor(n):
    x, y, r, a = polar(n); xw, yw = R.tex_warp(x, y, .05, 4, 3)
    lim = ragged(r, a, n, 11, .24); inside = R.tex_edge(lim - r, 0, .012)
    fern = np.zeros_like(r)
    soft = R.tex_sample(R.tex_noise(1024, 4, 3, 51), xw * .5 + .5, yw * .5 + .5) - .5; lr, aw = np.log(r + .06), a + soft * .05
    for k, (n_, m, w, g) in enumerate(((18, 1.6, .05, .9), (44, 3.4, .08, .8), (96, 7, .12, .55))):     # feathers of frost: cells drawn out along the way the cold ran
        _, e = cells(aw * n_ % 64, lr * m + 40 + soft * 2, 20 + k); fern = np.maximum(fern, (1 - np.clip(e / w, 0, 1)) ** 1.5 * g)
    _, e = cells(xw * 4 + 32, yw * 4 + 32, 77); fern = np.maximum(fern, (1 - np.clip(e / .022, 0, 1)) * .8)     # a few long cracks across
    ray = R.tex_sample(R.tex_noise(1024, 26, 4, 31), a * 2 % 1, r * .22) ** 2.2
    cloud = R.tex_sample(R.tex_noise(1024, 5, 5, 41), xw * .5 + .5, yw * .5 + .5)
    rim = np.exp(-np.clip(lim - r, 0, 9) / .035)
    white = np.clip(fern * (.35 + .65 * cloud) + ray * .5 * cloud * np.clip(1.4 - r, 0, 1) + np.clip(cloud - .52, 0, 1) * 1.5 + rim * .8, 0, 1)
    alpha = inside * np.clip(.42 + .55 * white, 0, 1) * R.tex_edge(1 - r, .02, .02)
    rgb = hexc("16264C") * (1 - white[..., None]) + hexc("DCEBFF") * white[..., None]
    return np.dstack([rgb, alpha])
def front(n):                                                                          # white-hot cold: rays from the middle to a torn, bright lip
    x, y, r, a = polar(n); lim = ragged(r, a, n, 11, .24); inside = R.tex_edge(lim - r, 0, .008)
    ray = R.tex_sample(R.tex_noise(1024, 34, 3, 7), a * 3 % 1, r * .07); ray2 = R.tex_sample(R.tex_noise(1024, 60, 3, 9), a * 2 % 1, r * .12)
    lip = np.exp(-np.clip(lim - r, 0, 9) / .05); wide = np.exp(-np.clip(lim - r, 0, 9) / .22)
    v = lip * (.55 + .6 * ray2) + wide * ray ** 1.6 * .95 + np.exp(-r / .13) * .8 + ray ** 3 * .35 * np.clip(1 - r, 0, 1)
    alpha = np.clip(v * inside, 0, 1) * R.tex_edge(1 - r, .02, .02); hot = np.clip(v - .35, 0, 1)[..., None]
    return np.dstack([hexc("6FA4FF") * (1 - hot) + hexc("FFFFFF") * hot, alpha])
def sweep(n):                                                                          # the path of the blade: razor edge outside, cold streaks trailing inwards; heaviest at its head
    x, y, r, a = polar(n); s = np.clip((a - .10) / .74, 0, 1); body = (a > .10) * (a < .84)
    fat = np.sin(np.pi * s ** 1.5) ** .8 * body; out = .93; w = .02 + .46 * fat; k = np.clip((out - r) / w, 0, 1)
    st = R.tex_sample(R.tex_noise(1024, 40, 4, 17), r * 1.6, a * .16); st2 = R.tex_sample(R.tex_noise(1024, 90, 3, 18), r * 1.3, a * .1)
    v = (r < out) * (np.exp(-k * 13) * 1.15 + (1 - k) ** 1.6 * (np.clip(st * 1.5 - .45, 0, 1) * .8 + np.clip(st2 * 1.4 - .5, 0, 1) * .4)) * R.tex_edge(fat, .08, .08) * R.tex_edge(out - r, 0, .004)
    v += np.exp(-np.abs(r - out) / .012) * .45 * R.tex_edge(fat, .02, .02); alpha = np.clip(v, 0, 1); hot = np.clip(v * 1.2 - .35, 0, 1)[..., None]
    return np.dstack([hexc("7FB0FF") * (1 - hot) + hexc("FFFFFF") * hot, alpha * R.tex_edge(1 - r, .01, .01)])
for name, fn in (("Floor", floor), ("Front", front), ("Sweep", sweep)): R.draw_texture("Rime_" + name, fn, 1024)
R.look("Rime", size=(1800, 700), direction=(.35, -1, .3)); R.sheet(cols=3, tile=640); R.pack("RimeKit", "Rime")
