"""Shared tools for drawn-looking models: distance fields for the sculpting, a cel shader made of hard steps, and baking
onto a light mesh. Everything is painted as emission, so what you see here is what arrives in Roblox."""
import sys, os, math, time
import numpy as np, bpy
from mathutils import Vector
T0 = time.time()
sc = bpy.context.scene
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)

class Field:
    """a box of space; every shape is an array of distances to its surface"""
    def __init__(self, lo, hi, step):
        self.lo, self.step = np.array(lo, float), step
        n = np.ceil((np.array(hi) - self.lo) / step).astype(int)
        self.X, self.Y, self.Z = np.meshgrid(*[np.arange(k, dtype=np.float32) * step + l for k, l in zip(n, lo)], indexing="ij", copy=False)
    def cone(self, a, b, ra, rb, flat=None):
        """rounded cone from a to b; flat = (axis, factor) squashes it"""
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        px, py, pz = self.X - a[0], self.Y - a[1], self.Z - a[2]; d = b - a
        h = np.clip((px * d[0] + py * d[1] + pz * d[2]) / max(float(d @ d), 1e-9), 0, 1)
        q = [px - d[0] * h, py - d[1] * h, pz - d[2] * h]
        if flat: q[flat[0]] = q[flat[0]] * flat[1]
        return np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2) - (ra + (rb - ra) * h)
    def ball(self, c, r, s=(1, 1, 1)):
        return (np.sqrt(((self.X - c[0]) / s[0]) ** 2 + ((self.Y - c[1]) / s[1]) ** 2 + ((self.Z - c[2]) / s[2]) ** 2) - r) * min(s)
    def rope(self, pts, radii, k=.05):
        """a string of cones through the points"""
        out = None
        for i in range(len(pts) - 1):
            c = self.cone(pts[i], pts[i + 1], radii[i], radii[i + 1]); out = c if out is None else join(out, c, k)
        return out
    def mesh(self, name, body, smooth=3):
        import openvdb
        g = openvdb.FloatGrid(); g.copyFromArray(np.clip(body, -6 * self.step, 6 * self.step).astype(np.float32) - 6 * self.step * 0)
        p, tris, quads = g.convertToPolygons(0.0, 0.0)
        o = make(name, p * self.step + self.lo, [tuple(int(i) for i in q[::-1]) for q in quads] + [tuple(int(i) for i in q[::-1]) for q in tris])
        active(o); sm = o.modifiers.new("s", "SMOOTH"); sm.factor, sm.iterations = .5, smooth; bpy.ops.object.modifier_apply(modifier="s"); bpy.ops.object.shade_smooth()
        outward(o); print(name, len(p), "points", round(time.time() - T0, 1), "s"); return o
def join(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25
def make(name, p, faces):
    m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(p, float).tolist(), [], faces); m.update()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
def active(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
def outward(o):
    """turns the faces out: the signed volume tells"""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); v = b.calc_volume(signed=True); b.free()
    if v < 0: o.data.flip_normals()
def points(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def mask(o, name, values):
    a = o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(values, np.float32))

def unit(v): v = np.array(v, float); return tuple(v / np.linalg.norm(v))
def half(view, light): return unit(np.array(unit(view)) + np.array(unit(light)))
def lin(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)
class Paint:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name); self.mat.use_nodes = True
        self.N, self.W = self.mat.node_tree.nodes, self.mat.node_tree.links; self.N.clear()
        self.geo = self.node("ShaderNodeNewGeometry"); p = self.node("ShaderNodeSeparateXYZ"); self.W.new(self.geo.outputs["Position"], p.inputs[0])
        self.x, self.y, self.z = p.outputs
    def node(self, kind, **kw):
        q = self.N.new(kind)
        for k, v in kw.items(): setattr(q, k, v)
        return q
    def dot(self, vec):
        d = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); self.W.new(self.geo.outputs["Normal"], d.inputs[0]); d.inputs[1].default_value = unit(vec); return d.outputs["Value"]
    def val(self, op, a, b, c=None):
        q = self.node("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: self.W.new(v, q.inputs[i])
        return q.outputs[0]
    def mul(self, *v):
        out = v[0]
        for q in v[1:]: out = self.val("MULTIPLY", out, q)
        return out
    def no(self, v): return self.val("SUBTRACT", 1.0, v)
    def step(self, v, at, soft=.012):
        q = self.node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = at - soft, at + soft
        self.W.new(v, q.inputs["Value"]); return q.outputs["Result"]
    def over(self, base, col, fac):
        q = self.node("ShaderNodeMix", data_type="RGBA"); self.W.new(fac, q.inputs[0])
        for i, v in ((6, base), (7, col)):
            if isinstance(v, str): q.inputs[i].default_value = lin(v)
            else: self.W.new(v, q.inputs[i])
        return q.outputs[2]
    def ao(self, far):
        q = self.node("ShaderNodeAmbientOcclusion", samples=24); q.inputs["Distance"].default_value = far; return q.outputs["AO"]
    def noise(self, scale, stretch=(1, 1, 1)):
        m = self.node("ShaderNodeMapping"); m.inputs["Scale"].default_value = stretch; self.W.new(self.geo.outputs["Position"], m.inputs[0])
        q = self.node("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = scale; self.W.new(m.outputs[0], q.inputs["Vector"]); return q.outputs[0]
    def mask(self, name): return self.node("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]
    def done(self, colour, o):
        em = self.node("ShaderNodeEmission"); self.W.new(colour, em.inputs["Color"]); self.W.new(em.outputs[0], self.node("ShaderNodeOutputMaterial").inputs["Surface"])
        o.data.materials.clear(); o.data.materials.append(self.mat)

def cycles(samples, back=(.10, .12, .30, 1)):
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.pixel_filter_type = "GAUSSIAN"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = "GPU"
    except Exception as e: print("cpu", e)
    sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("W"); w.use_nodes = True; sc.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = back
def shoot(path, where, aim, res=(900, 800), lens=60):
    cam = sc.camera
    if not cam: cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens; cam.location = where; cam.rotation_euler = (Vector(aim) - Vector(where)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def light(o, name, tris, png, size, cage=.04, margin=12):
    """a mesh of about that many triangles with the paint of o baked onto it"""
    active(o); bpy.ops.object.duplicate(); low = bpy.context.active_object; low.name = low.data.name = name
    count = sum(len(p.vertices) - 2 for p in low.data.polygons)
    if count > tris:
        d = low.modifiers.new("d", "DECIMATE"); d.ratio = tris / count; bpy.ops.object.modifier_apply(modifier="d")
    for a in list(low.data.attributes):
        if a.name in ("ink", "nail"): low.data.attributes.remove(a)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=.004); bpy.ops.object.mode_set(mode="OBJECT"); bpy.ops.object.shade_smooth()
    img = bpy.data.images.new(name + "Skin", size, size); mat = bpy.data.materials.new(name); mat.use_nodes = True
    t = mat.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; mat.node_tree.nodes.active = t
    low.data.materials.clear(); low.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    sc.render.bake.use_selected_to_active, sc.render.bake.cage_extrusion, sc.render.bake.max_ray_distance = True, cage, cage * 2.5
    sc.render.bake.margin = margin; bpy.ops.object.bake(type="EMIT")
    img.filepath_raw = png; img.file_format = "PNG"; img.save()
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); mat.node_tree.links.new(t.outputs[0], bsdf.inputs["Base Color"])
    print(name, sum(len(p.vertices) - 2 for p in low.data.polygons), "triangles, baked", round(time.time() - T0, 1), "s"); return low
def look(o, png, name):
    """shows the light mesh with its baked picture, unlit"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear()
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(png); e = N.new("ShaderNodeEmission"); q = N.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(t.outputs[0], e.inputs[0]); m.node_tree.links.new(e.outputs[0], q.inputs[0]); return m
