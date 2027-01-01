"""view.py -- LAYOUT.json OUT.jpg [ex,ey,ez,lx,ly,lz ...] : looks at whole houses put together from the kit (out/kit.blend).
LENS, RES=1200x800, GROUND=0 leaves the green ground away, OPEN=1 opens the doors, CUT=z hides what lies higher"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=OUT + "/kit.blend")
sc = bpy.context.scene
for o in list(sc.objects):
    sc.collection.objects.unlink(o)
data = json.load(open(a[0]))
lo, hi = np.full(3, 1e9), np.full(3, -1e9)
tris = {}
cut = float(os.environ.get("CUT", 1e9))
miss = set()
for h in data:
    M = Matrix.Translation((h.get("x", 0), h.get("y", 0), h.get("z", 0))) @ Matrix.Rotation(rad(h.get("yaw", 0)), 4, "Z")
    for t in h["items"]:
        src = bpy.data.objects.get(t["p"])
        if not src:
            miss.add(t["p"])
            continue
        if t["z"] >= cut:
            continue
        o = bpy.data.objects.new("i", src.data)
        yaw = t["yaw"] + ((80 if t["p"] == "LeafL" else -80) if os.environ.get("OPEN") and t["p"].startswith("Leaf") else 0)
        o.matrix_world = M @ Matrix.Translation((t["x"], t["y"], t["z"])) @ Matrix.Rotation(rad(yaw), 4, "Z")
        dye(o, dict(h["look"], **t.get("dye", {})))
        sc.collection.objects.link(o)
if miss:
    print("NOT MODELLED", miss)
def paint(name, hexes, col=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1
    b.inputs[0].default_value = (*[((int(hexes[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)], 1)
    if col:
        c = m.node_tree.nodes.new("ShaderNodeVertexColor")
        c.layer_name = col
        m.node_tree.links.new(c.outputs[0], b.inputs[0])
    return m


GREEN = {"Oak": (9, 28), "Oak2": (9, 30), "Birch": (6, 34), "Pine": (8, 38), "Apple": (7, 18)}
if miss and os.environ.get("LAND"):                             # plants come from another shelf: here they are only marked
    balls = {}
    for k, (r, h) in GREEN.items():
        me = bpy.data.meshes.new(k)
        n = 12
        V = [(r * w * math.cos(TAU * i / n), r * w * math.sin(TAU * i / n), z * h) for w, z in ((.5, .25), (1, .45), (.85, .7), (.1, 1)) for i in range(n)]
        me.from_pydata(V, [], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)])
        me.materials.append(paint(k, {"Pine": "2F7D4A", "Birch": "8CC63F", "Apple": "6DB33F"}.get(k, "4C9A3A")))
        balls[k] = me
    for h in data:
        for t in h["items"]:
            k = t["p"].replace("Far", "")
            if k in balls:
                o = bpy.data.objects.new("tree", balls[k])
                o.location = (t["x"], t["y"], t["z"])
                sc.collection.objects.link(o)
if os.environ.get("LAND"):
    sys.path.insert(0, ROOT + "/village")
    import land
    N, ST = 150, 4
    pts = [(i * ST, j * ST - 40) for j in range(-N // 2, N // 2 + 1) for i in range(-N // 2, N // 2 + 1)]
    D = [land.stream(x, y) for x, y in pts]
    me = bpy.data.meshes.new("land")
    m = N + 1
    me.from_pydata([(x, y, land.height(x, y, d)) for (x, y), d in zip(pts, D)], [], [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(N) for i in range(N)])
    layer = me.color_attributes.new("C", "FLOAT_COLOR", "POINT")
    for i, ((x, y), d) in enumerate(zip(pts, D)):
        q = land.PAINT[land.cover(x, y, d)][1]
        layer.data[i].color = (*[((int(q[k:k + 2], 16) / 255) ** 2.2) for k in (0, 2, 4)], 1)
    me.materials.append(paint("land", "FFFFFF", "C"))
    sc.collection.objects.link(bpy.data.objects.new("land", me))
    V, F = [], []
    for u, w in zip(land.STREAM, land.STREAM[1:]):
        dx, dy = w[0] - u[0], w[1] - u[1]
        k = 18 / math.hypot(dx, dy)
        n0 = len(V)
        V += [(q[0] - dy * k * s, q[1] + dx * k * s, land.WATER) for q in (u, w) for s in (-1, 1)]
        F.append((n0, n0 + 1, n0 + 3, n0 + 2))
    me = bpy.data.meshes.new("water")
    me.from_pydata(V, [], F)
    me.materials.append(paint("water", "38ABC4"))
    sc.collection.objects.link(bpy.data.objects.new("water", me))
elif os.environ.get("GROUND") != "0":
    me = bpy.data.meshes.new("g")
    me.from_pydata([(-400, -400, -1.2), (400, -400, -1.2), (400, 400, -1.2), (-400, 400, -1.2)], [], [(0, 1, 2, 3)])
    me.materials.append(paint("g", "7CC24A"))
    sc.collection.objects.link(bpy.data.objects.new("g", me))
res = tuple(map(int, os.environ.get("RES", "1200x800").split("x")))
tiles = []
for v in a[2:]:
    q = list(map(float, v.split(",")))
    tiles.append(snap(q[:3], q[3:6], float(os.environ.get("LENS", 32)), res))
save(a[1], tiles, int(os.environ.get("COLS", 2)))
