"""Skyfall greatsword. Stock Blender only:  Blender -b --factory-startup -P sword.py -- OUTDIR
Sword points down -Z. Blade 0..-7.2, hilt above 0. Blade is cut into pieces that shatter later; one skin for all of them."""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, noise
OUT = sys.argv[sys.argv.index("--") + 1]
SIZE = 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils
addon_utils.enable("cycles")
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 24, True
L = 7.2

def width(z):  # half width of the blade; z from 0 (guard) to L (tip)
    t = z / L
    w = .50 - .13 * t + .05 * math.sin(t * math.pi)
    if z < .55:
        w = .30 + (w - .30) * max(0, min(1, (z - .30) / .22)) ** .6        # ricasso
    if .52 <= z < .95:
        w += .20 * max(0, 1 - (z - .52) / .43) ** 1.6                      # barbs
    if t > .84:
        w *= max(0, 1 - ((t - .84) / .16) ** 1.55)
    return max(w, .0)

COLS = [-1, -.80, -.77, -.34, -.27, -.20, 0, .20, .27, .34, .77, .80, 1]   # edge, bevel line, flat, fuller
def thick(s, z):
    a, t = abs(s), z / L
    k = 1 - .45 * t
    if a >= .80:
        y = .115 * (1 - a) / .20
    elif a >= .34:
        y = .115 + .035 * (.80 - a) / .46
    else:
        full = max(0, min(1, (z - .75) / .15)) * max(0, min(1, (L * .74 - z) / .5))
        y = .15 + .01 * (1 - a / .34) - .085 * full * max(0, min(1, (.34 - a) / .12))
    return max(y * k * min(1, width(z) / .30), .0)

def new(name, bm):
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o

# ---- blade: two relief faces, uv: left half of the image is the front, right half the back
bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
zs = sorted(set([round(v, 4) for v in list(np.linspace(0, L * .84, 46)) + [.30, .36, .42, .50, .52, .54, .60, .70, .82, .95] + list(L * .84 + L * .16 * np.linspace(0, 1, 16) ** .85)]))
zs[-1] = L
rows = {}
for side in (1, -1):
    for i, z in enumerate(zs):
        for j, s in enumerate(COLS):
            edge = j in (0, len(COLS) - 1)
            key = (i, j, 0 if edge else side)
            if key not in rows:
                rows[key] = bm.verts.new((s * width(z), side * thick(s, z) if not edge else 0, -z))
for side in (1, -1):
    for i in range(len(zs) - 1):
        for j in range(len(COLS) - 1):
            idx = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            vs = [rows[(a, b, 0 if b in (0, len(COLS) - 1) else side)] for a, b in idx]
            if side == 1:
                vs, idx = vs[::-1], idx[::-1]
            f = bm.faces.new(vs)
            for lp, (a, b) in zip(f.loops, idx):
                x = COLS[b] * .5 * (width(zs[a]) / .72)
                lp[uv].uv = ((.25 if side == 1 else .75) + x * .47, .985 - .97 * zs[a] / L)
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
blade = new("Blade", bm)

# ---- hilt
bm = bmesh.new()
def loft(sections, close=True):
    prev = None; first = None
    for ring in sections:
        cur = [bm.verts.new(p) for p in ring]
        if prev:
            n = len(cur)
            for k in range(n):
                bm.faces.new((prev[k], prev[(k + 1) % n], cur[(k + 1) % n], cur[k]))
        else:
            first = cur
        prev = cur
    if close:
        bm.faces.new(first[::-1]); bm.faces.new(prev)
def diamond(c, axis, up, hu, hd, th, flat=.35):  # section across a spine: tall in `up`, thin in y
    side = Vector((0, 1, 0)); c = Vector(c)
    return [c + up * hu, c + up * hu * flat + side * th, c - up * hd * flat + side * th, c - up * hd, c - up * hd * flat - side * th, c + up * hu * flat - side * th]
for sx in (1, -1):  # swept wings, three blades of metal each
    for (reach, lift, tall, start, y) in ((2.35, -.62, .36, .0, .30), (1.75, .10, .24, .32, .22), (1.15, .62, .17, .55, .16)):
        secs = []
        for k in range(21):
            t = k / 20
            x = .12 + reach * t
            z = .18 + start * .8 + lift * t ** 1.8 + .16 * math.sin(t * math.pi)
            d = Vector((reach, 0, lift * 1.8 * max(t, .02) ** .8 + .16 * math.pi * math.cos(t * math.pi))).normalized()
            up = Vector((-d.z, 0, d.x))
            taper = (1 - t) ** .62 if t < 1 else 0
            h = tall * (.50 + .50 * math.sin(min(t * 2.2, 1) * math.pi / 2)) * taper + .008
            ring = diamond((x, 0, z), d, up, h * .8, h * 1.05, y * (.25 + .75 * taper) + .004)
            secs.append([Vector((p.x * sx, p.y, p.z)) for p in ring])
        loft(secs)
def circle(z, rx, ry=None, n=24):
    return [Vector((rx * math.cos(k / n * math.tau), (ry or rx) * math.sin(k / n * math.tau), z)) for k in range(n)]
loft([circle(z, rx, ry) for z, rx, ry in ((-.12, .30, .20), (-.05, .40, .30), (.12, .46, .36), (.40, .44, .35), (.62, .30, .28), (.72, .22, .22))])  # block
grip = []
for k in range(61):  # wound grip
    t = k / 60; r = .165 + .035 * math.sin(t * math.pi) + .022 * abs(math.sin(t * math.pi * 11))
    grip.append(circle(.70 + 1.55 * t, r, r * .86))
loft(grip)
loft([circle(z, r) for z, r in ((2.20, .19), (2.24, .27), (2.32, .28), (2.38, .20))])
R0, r0, cz = .40, .085, 2.86  # pommel ring
tor = []
for a in range(49):
    A = a / 48 * math.tau
    tor.append([Vector(((R0 + r0 * math.cos(b / 10 * math.tau)) * math.sin(A), r0 * 1.25 * math.sin(b / 10 * math.tau), cz + (R0 + r0 * math.cos(b / 10 * math.tau)) * math.cos(A))) for b in range(10)])
loft(tor, close=False)
for a in range(3):  # small spikes on the ring
    A = (a - 1) * .75
    d = Vector((math.sin(A), 0, math.cos(A))); s = Vector((d.z, 0, -d.x)); c = Vector((0, 0, cz)) + d * (R0 + .05)
    loft([[c + s * .10, c + Vector((0, .07, 0)), c - s * .10, c - Vector((0, .07, 0))], [c + d * .34 + s * .004, c + d * .34 + Vector((0, .004, 0)), c + d * .34 - s * .004, c + d * .34 - Vector((0, .004, 0))]])
metal = len(bm.faces)
def gem(c, rx, ry, rz):
    c = Vector(c); top, bot = c + Vector((0, 0, rz)), c - Vector((0, 0, rz))
    mid = [c + Vector((rx * math.cos(k / 6 * math.tau), ry * math.sin(k / 6 * math.tau), 0)) for k in range(6)]
    T, B, M = bm.verts.new(top), bm.verts.new(bot), [bm.verts.new(p) for p in mid]
    for k in range(6):
        bm.faces.new((M[k], M[(k + 1) % 6], T)); bm.faces.new((M[(k + 1) % 6], M[k], B))
gem((0, 0, cz), .17, .14, .27)
gem((0, 0, .27), .27, .66, .46)
bm.faces.ensure_lookup_table()
for i, f in enumerate(bm.faces):
    zc = f.calc_center_median().z; f.material_index = 1 if i >= metal else (2 if .74 < zc < 2.18 and abs(f.calc_center_median().x) < .24 else 0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
hilt = new("Hilt", bm)
bpy.context.view_layer.objects.active = hilt; hilt.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.006); bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
bpy.ops.object.select_all(action="DESELECT"); blade.select_set(True); bpy.context.view_layer.objects.active = blade
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(12))
# ---- skins
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree
    return m, t, next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
def metalmat(name, base, dark, rough, scale):
    m, t, b = nodes(name)
    tc = t.nodes.new("ShaderNodeTexCoord"); mp = t.nodes.new("ShaderNodeMapping"); nz = t.nodes.new("ShaderNodeTexNoise"); rp = t.nodes.new("ShaderNodeValToRGB")
    geo = t.nodes.new("ShaderNodeNewGeometry"); edge = t.nodes.new("ShaderNodeValToRGB"); mix = t.nodes.new("ShaderNodeMix"); bump = t.nodes.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = scale; nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 9
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (*dark, 1), (*base, 1)
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .32, .66
    edge.color_ramp.elements[0].position, edge.color_ramp.elements[1].position = .51, .60
    mix.data_type = "RGBA"; bump.inputs["Strength"].default_value = .25
    k = t.links.new
    k(tc.outputs["Object"], mp.inputs[0]); k(mp.outputs[0], nz.inputs["Vector"]); k(nz.outputs[0], rp.inputs[0]); k(geo.outputs["Pointiness"], edge.inputs[0])
    k(edge.outputs[0], mix.inputs[0])
    A, B_ = [i for i in mix.inputs if i.type == "RGBA"][:2]
    k(rp.outputs[0], A); B_.default_value = (*[min(1, c * 2.2 + .1) for c in base], 1)
    k([o for o in mix.outputs if o.type == "RGBA"][0], b.inputs["Base Color"]); k(nz.outputs[0], bump.inputs["Height"]); k(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = .85, rough
    return m
steel = metalmat("Steel", (.42, .44, .52), (.10, .10, .15), .33, (6, 6, .8))
silver = metalmat("Silver", (.62, .55, .52), (.16, .11, .13), .30, (4, 4, 4))
wrap = metalmat("Wrap", (.12, .02, .03), (.03, .005, .01), .7, (8, 8, 20))
wrap.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0
gemm, t, b = nodes("Gem"); b.inputs["Base Color"].default_value = (.25, .0, .01, 1); b.inputs["Specular IOR Level"].default_value = .25; b.inputs["Emission Color"].default_value = (1, .03, .06, 1); b.inputs["Emission Strength"].default_value = .8
blade.data.materials.append(steel)
for m in (silver, gemm, wrap): hilt.data.materials.append(m)
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
grad, tc, rp, mp = (w.node_tree.nodes.new(n) for n in ("ShaderNodeTexNoise", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeMapping"))
grad.inputs["Scale"].default_value = 2.2; grad.inputs["Detail"].default_value = 2
el = rp.color_ramp.elements; el[0].position, el[0].color = .38, (.02, .02, .05, 1); el[1].position, el[1].color = .66, (1.0, .92, .95, 1)
e = el.new(.52); e.color = (.42, .10, .16, 1)
w.node_tree.links.new(tc.outputs["Generated"], grad.inputs["Vector"]); w.node_tree.links.new(grad.outputs[0], rp.inputs[0]); w.node_tree.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.7
for loc, col, en in (((-7, 6, 3), (1, .95, .98), 900), ((7, -6, 3), (1, .95, .98), 900), ((7, 5, -9), (1, .22, .28), 700), ((-7, -5, -9), (1, .22, .28), 700)):
    ld = bpy.data.lights.new("K", "AREA"); ld.energy, ld.color, ld.size = en, col, 4
    lo = bpy.data.objects.new("K", ld); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -2)) - lo.location).to_track_quat("-Z", "Y").to_euler()
def bake(o, name):
    img = bpy.data.images.new(name, SIZE, SIZE)
    for m in o.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.render.bake.margin = 8
    bpy.ops.object.bake(type="COMBINED")
    a = np.array(img.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[::-1]
    return np.clip(a[..., :3], 0, 1)
A = bake(blade, "BladeSkin"); H = bake(hilt, "HiltSkin")
def grade(a, dark, mid, light, gain, power):  # keep the baked light, repaint the metal: a red bounce on everything reads as pink plastic
    lum = np.clip((a @ np.array([.25, .60, .15])) * gain, 0, 1) ** power
    warm = np.clip(a[..., 0] - a[..., 1], 0, 1)[..., None]
    lum = lum[..., None]; dark, mid, light = map(np.array, (dark, mid, light))
    return np.where(lum < .5, dark + (mid - dark) * lum * 2, mid + (light - mid) * (lum * 2 - 1)) + warm * np.array([.20, .01, .04])
gemmask = np.clip((H[..., 0] - np.maximum(H[..., 1], H[..., 2]) * 1.7 - .25) * 4, 0, 1)
A = grade(A, (.015, .018, .035), (.20, .22, .30), (.95, .97, 1.0), 1.05, 1.5)
H0 = H; H = grade(H, (.03, .022, .03), (.42, .36, .36), (1.0, .96, .90), .92, 1.45)
H = H * (1 - gemmask[..., None]) + np.clip(H0 * 1.1, 0, 1) * gemmask[..., None]

# ---- glow masks painted in blade space
v, u = np.meshgrid((np.arange(SIZE) + .5) / SIZE, (np.arange(SIZE) + .5) / SIZE, indexing="ij")
z = (.985 - (1 - v)) / .97 * L; z = np.clip((v - .015) / .97 * L, 0, L)
half = np.where(u < .5, u - .25, u - .75) / .47 * 2 * .72  # x in studs
wz = np.interp(z, np.linspace(0, L, 600), [width(q) for q in np.linspace(0, L, 600)])
ed = wz - np.abs(half)
edge = np.exp(-np.clip(ed, 0, 9) / .030) * (ed > -.06) * np.clip((z - .5) / .2, 0, 1)
line = lambda d, w_: np.clip(1 - (np.abs(d) - w_) / .008, 0, 1)
gly = np.zeros_like(u); rnd = random.Random(11)
zc = 1.15
while zc < L * .70:  # tall narrow marks, cut from straight strokes
    s = .30 * (1 - .25 * zc / L); p = lambda x, y: (x * .105, zc + y * s)
    segs = [((0, 0), (0, 1))]
    for _ in range(rnd.randint(2, 3)):
        y0 = rnd.choice((.1, .3, .5, .7, .9)); sx = rnd.choice((-1, 1)); segs.append(((0, y0), (sx * .95, y0 + rnd.choice((-.22, .22)))))
        if rnd.random() < .5: segs.append(((sx * .95, y0), (sx * .95, y0 + .25)))
    for a, b_ in segs:
        (x1, z1), (x2, z2) = p(*a), p(*b_); dx, dz = x2 - x1, z2 - z1
        k = np.clip(((half - x1) * dx + (z - z1) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
        gly = np.maximum(gly, line(np.hypot(half - x1 - k * dx, z - z1 - k * dz), .010))
    zc += s * 1.45
rail = np.maximum(line(np.abs(half) - wz * .30, .004), 0) * (z > .9) * (z < L * .74)
red, hot = np.array([1, .10, .16]), np.array([1, .86, .84])
halo = np.exp(-np.abs(half) / .07) * (z > .95) * (z < L * .72) * .35
col = A * 1.05
g = np.maximum(gly, rail * .7)[..., None]
col = col * (1 - g) + (red * .55 + hot * .45) * g + halo[..., None] * red * .5
col = col * (1 - edge[..., None]) + hot * edge[..., None]
mask = np.clip(.34 + .9 * np.maximum(gly, edge) + .5 * rail + .5 * halo, 0, 1)
gm = gemmask
def png(path, a):
    import zlib, struct
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    raw = b"".join(b"\0" + r.tobytes() for r in a); c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 2 if a.shape[2] == 3 else 6, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 6)) + c(b"IEND", b""))
col[-10:, -10:] = np.array([1, .35, .34]); mask[-10:, -10:] = 1  # swatch for the broken faces
png(OUT + "/Blade.png", col); png(OUT + "/BladeGlow.png", mask); png(OUT + "/Hilt.png", H * 1.1); png(OUT + "/HiltGlow.png", np.clip(.36 + .64 * gm, 0, 1))

# ---- cut the blade into pieces
rnd = random.Random(5); cuts = []
q = .75
while q < L - .5:
    cuts.append((Vector((0, 0, -q)), Vector((rnd.uniform(-.75, .75), rnd.uniform(-.25, .25), 1)).normalized())); q += rnd.uniform(.48, .66)
pieces = []
for i in range(len(cuts) + 1):
    bm = bmesh.new(); bm.from_mesh(blade.data); uv = bm.loops.layers.uv.active
    for k, keepbelow in ((i - 1, True), (i, False)):
        if 0 <= k < len(cuts):
            co, no = cuts[k]
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=keepbelow, clear_inner=not keepbelow)
            ring = [e for e in bm.edges if e.is_boundary]
            made = bmesh.ops.holes_fill(bm, edges=ring, sides=0)["faces"]
            for f in made:
                for lp in f.loops: lp[uv].uv = (.997, .003)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); pieces.append(new(f"Piece{i + 1:02d}", bm))
for name, png_, o_s in (("SkinB", "Blade.png", pieces), ("SkinH", "Hilt.png", [hilt])):
    m, t, b = nodes(name); n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(OUT + "/" + png_); t.links.new(n.outputs[0], b.inputs["Base Color"])
    t.links.new(n.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .9; b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    for o in o_s: o.data.materials.clear(); o.data.materials.append(m); [setattr(p, "material_index", 0) for p in o.data.polygons]
blade.name = "BladeWhole"; blade.data.materials.clear(); blade.data.materials.append(bpy.data.materials["SkinB"])
[setattr(p, "material_index", 0) for p in blade.data.polygons]
blade.hide_render = True
print("PIECES", len(pieces), "TRIS", sum(len(p.data.polygons) for p in pieces), sum(len(f.vertices) - 2 for f in hilt.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/sword.blend")

# ---- look at it
for o in [o for o in sc.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
bg.inputs[1].default_value = .08
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
sc.view_settings.view_transform = "Standard"; sc.cycles.samples = 6
def shot(name, eye, at, scale, rx, ry):
    cam.location = eye; cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = rx, ry, OUT + "/" + name; bpy.ops.render.render(write_still=True)
if "--look" in sys.argv: shot("look_front.png", (0, -30, -2), (0, 0, -2), 11.2, 420, 900)
shot("look_hilt.png", (6, -22, 5), (0, 0, .6), 5.4, 640, 800)
