"""Hand-held spiral orb: skins and meshes for GyrePalm.luau, in one GLB.
    Blender -b --factory-startup -P kit.py -- OUTDIR [preview]
Everything is brush strokes that follow the spin: a ball of wind reads as wind only if every line on it runs the way it turns."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import bpy
import vfx_kit, vfx_energy as E
from vfx_realistic import blur, smooth, straight

args = sys.argv[sys.argv.index("--") + 1:]
R = vfx_kit.Tools(args[0])
TAU, F, N = math.tau, np.float32, 1024
E.RAMP = np.array([[0, 0, 0], [.004, .035, .24], [.015, .17, .80], [.08, .50, 1.0], [.46, .86, 1.0], [.88, .98, 1.0], [1, 1, 1]], F)


class Brush:
    """Strokes laid down by maximum, so crossings do not blow out. wrap: tile in x (skins that go round)."""
    def __init__(self, wrap=False, size=N):
        self.a, self.wrap, self.n = np.zeros((size, size), F), wrap, size

    def stroke(self, x, y, w, power):
        """x, y in 0..1 (y down), w in pixels: arrays along the stroke"""
        n, last = self.n, None
        for px, py, s, p in zip(np.asarray(x) * n, np.asarray(y) * n, w, power):
            if s < .25 or p < .01:
                continue
            if last is not None and math.hypot(px - last[0], py - last[1]) < s * .28:
                continue
            last = (px, py)
            k = int(s * 2.6) + 2
            ix, iy = int(math.floor(px)), int(math.floor(py))
            y0, y1 = max(iy - k, 0), min(iy + k + 1, n)
            if y0 >= y1:
                continue
            gx = np.arange(ix - k, ix + k + 1)
            g = p * np.exp(-((gx - px)[None] ** 2 + (np.arange(y0, y1) - py)[:, None] ** 2) / (s * s))
            if self.wrap:
                gx = gx % n
            else:
                keep = (gx >= 0) & (gx < n)
                gx, g = gx[keep], g[:, keep]
            self.a[np.ix_(np.arange(y0, y1), gx)] = np.maximum(self.a[np.ix_(np.arange(y0, y1), gx)], g)


def taper(k, head=.12):
    """thin tail, full body, quick point at the head"""
    return np.clip(k / (1 - head), 0, 1) ** 1.3 * np.clip((1 - k) / head, 0, 1) ** .6


def paint(name, g, haze=.35, fill=None, mask=None):
    C = E.lit((g if fill is None else g + fill).astype(F))
    C = C + blur(C, 7) * haze + blur(C, 26) * haze * .6
    if mask is not None:
        C = C * mask[..., None]
    return R.draw_texture(name, straight(C.clip(0, 1).astype(F)))


def ball_skin(name, seed, count, width, slope, haze, fill):
    rng, b = np.random.default_rng(seed), Brush(True)
    for _ in range(count):
        t = np.linspace(0, 1, 420)
        lat = math.asin(rng.uniform(-.985, .985)) / math.pi + .5  # even over the sphere, not over the image
        run = rng.uniform(.16, .62)
        x = rng.random() + run * t
        y = lat + slope * rng.uniform(.5, 1.5) * (t - .5) + .012 * np.sin(t * rng.uniform(3, 8) + rng.random() * 6)
        b.stroke(x, y, width * rng.uniform(.3, 1) ** 1.6 * (.25 + .75 * taper(t)) , rng.uniform(.35, 1.25) * taper(t))
    base = None
    if fill:
        n = R.tex_noise(N, 3, 4, seed + 5)
        base = fill * (.55 + .9 * n)
    return paint(name, b.a, haze, base)


def vane(name="Vane"):
    """Wind seen down its axis: blades on a log spiral, open eye, ragged rim."""
    rng, b = np.random.default_rng(12), Brush()
    for i in range(190):
        t = np.linspace(0, 1, 420)
        r0 = rng.uniform(.10, .70)
        r = r0 + (rng.uniform(.10, .30)) * t
        a = rng.random() * TAU - np.log(r / .1) * 1.9 - t * rng.uniform(.3, 1.0)
        big = rng.random() < .16
        w = (13 if big else 4.2) * rng.uniform(.4, 1) * (.5 + r)
        edge = np.clip((.965 - r) / .10, 0, 1)
        b.stroke(.5 + .5 * r * np.cos(a), .5 + .5 * r * np.sin(a), w * (.2 + .8 * taper(t, .2)), rng.uniform(.3, 1.1) * taper(t, .2) * edge)
    x, y = R.tex_coords(N)
    r = np.hypot(x, y)
    return paint(name, b.a, .30, mask=smooth(.05, .16, r) * (1 - smooth(.90, .99, r)))


def drill(name="Drill"):
    """Tube skin, u goes round: helical streaks, dense at the start (v 0 = bottom of the image)."""
    rng, b = np.random.default_rng(31), Brush(True)
    for i in range(210):
        t = np.linspace(0, 1, 460)
        v = rng.random() ** 1.25
        x = rng.random() + rng.uniform(.30, .85) * t
        y = 1 - (v + rng.uniform(.16, .34) * t - .1)
        big = rng.random() < .15
        b.stroke(x, y, (14 if big else 4.5) * rng.uniform(.4, 1) * (.25 + .75 * taper(t)), rng.uniform(.3, 1.2) * taper(t))
    v = 1 - (np.arange(N) + .5) / N
    return paint(name, b.a, .35, mask=np.repeat((smooth(0, .10, v) * (1 - smooth(.55, .99, v)))[:, None], N, 1))


def band(name="Band"):
    """Ribbon: a bundle of threads that runs to a point at both ends."""
    rng, b = np.random.default_rng(44), Brush()
    t = np.linspace(0, 1, 900)
    env = np.sin(math.pi * t) ** .7
    for i in range(13):
        off = rng.normal(0, .15)
        y = .5 + off * env + .03 * np.sin(t * rng.uniform(5, 12) + rng.random() * 6) * env
        b.stroke(.02 + .96 * t, y, (22 if i < 2 else 9) * rng.uniform(.5, 1) * env, rng.uniform(.5, 1.3) * env ** .6)
    x, y = R.tex_coords(N)
    return paint(name, b.a, .40, mask=1 - smooth(.80, .99, np.abs(y)))


def wisp(name="Wisp"):
    """Particle: one crescent of wind."""
    b, t = Brush(), np.linspace(0, 1, 900)
    a = math.radians(205) + math.radians(130) * t
    for r, w, p in ((.70, 20, 1.2), (.63, 8, .8), (.76, 6, .7), (.57, 4, .5)):
        b.stroke(.5 + .5 * r * np.cos(a), .72 + .5 * r * np.sin(a), w * taper(t, .35), p * taper(t, .35))
    x, y = R.tex_coords(N)
    return paint(name, b.a, .45, mask=1 - smooth(.86, .99, np.maximum(abs(x), abs(y))))


def carve(name="Carve"):
    """Ground bored out in a spiral: soot-dark grooves with light still in the bottom."""
    rng, deep, hot = np.random.default_rng(58), Brush(), Brush()
    x, y = R.tex_coords(N)
    r2, n = np.hypot(x, y), R.tex_noise(N, 5, 5, 3)
    grit = R.tex_noise(N, 14, 4, 8)
    at = lambda px, py: grit[np.clip((py * N).astype(int), 0, N - 1), np.clip((px * N).astype(int), 0, N - 1)]
    for i in range(74):  # 9 deep grooves, the rest are scratches between them: one bore, many teeth
        big = i < 9
        t = np.linspace(0, 1, 900 if big else 420)
        r0 = .05 if big else rng.uniform(.10, .62)
        r = r0 + (rng.uniform(.62, .84) if big else rng.uniform(.10, .32)) * t ** .9
        a = (i / 9 if big else rng.random()) * TAU - np.log(r / .05) * 1.75 + .06 * np.sin(t * rng.uniform(9, 20) + i)
        px, py = .5 + .5 * r * np.cos(a), .5 + .5 * r * np.sin(a)
        g, end = at(px, py), np.clip((1 - t) / .3, 0, 1)
        w = (rng.uniform(15, 27) if big else rng.uniform(3, 8)) * (1 - .6 * t) * (.35 + 1.3 * g)
        deep.stroke(px, py, w * 1.6, (1.3 if big else .85) * end)
        hot.stroke(px, py, w * .24 + .6, (1.35 if big else .7) * end ** 1.4 * np.clip((g - .34) * 3.2, 0, 1))
        for _ in range(12 if big else 0):  # splinters leave the groove on the outside
            k = rng.integers(60, 800)
            q = np.linspace(0, 1, 80)
            way, l = a[k] - rng.uniform(.5, 1.3), rng.uniform(.02, .09)
            deep.stroke(px[k] + l * q * math.cos(way), py[k] + l * q * math.sin(way), 8 * (1 - q) + 1, .9 * (1 - q * .4))
    dark = np.clip(deep.a * (.75 + .6 * n), 0, 1)
    dark = np.maximum(dark, .82 * np.exp(-((r2 + .12 * (n - .5)) / .30) ** 4))
    dark = np.maximum(dark, .42 * (1 - smooth(.35, .92, r2 + .35 * (n - .5))))
    C = E.lit((hot.a * (.6 + .7 * n) + .7 * np.exp(-(r2 / .05) ** 2)).astype(F))
    C = C + blur(C, 6) * .5 + blur(C, 24) * .5 + np.array([.030, .034, .044], F) * dark[..., None]
    edge = 1 - smooth(.88, .99, r2)
    return R.draw_texture(name, straight((C.clip(0, 1) * edge[..., None]).astype(F), (dark * .93 * edge).astype(F)))


# ---------- meshes: unit size, z up ----------
def shell(u, v):
    a = (v - .5) * math.pi * .996
    return math.cos(a) * math.cos(u * TAU), math.cos(a) * math.sin(u * TAU), math.sin(a)


def dish(u, v):
    r, a = .04 + .96 * v, u * TAU
    return r * math.cos(a), r * math.sin(a), .10 * r * r


def tube(u, v):  # narrow at the palm, flaring forward
    r = .42 + .58 * v ** .7
    return r * math.cos(u * TAU), r * math.sin(u * TAU), v


def ribbon(u, v):  # wraps the ball one and a half times from pole to pole, standing a little off it
    lat, a = (u - .5) * math.pi * .74, u * TAU * 1.5
    lat += (v - .5) * .30 * math.sin(math.pi * u) ** .6
    r = 1.0 + .10 * math.sin(math.pi * u)
    return r * math.cos(lat) * math.cos(a), r * math.cos(lat) * math.sin(a), r * math.sin(lat)


thread = ball_skin("Thread", 7, 230, 5.5, .10, .35, 0)
gale = ball_skin("Gale", 19, 170, 17, .16, .30, .20)
van, dri, ban, car = vane(), drill(), band(), carve()
wis = wisp()
R.sheet()
col = bpy.data.collections.new("Gyre")
bpy.context.scene.collection.children.link(col)
flat = lambda u, v: (u * 2 - 1, v * 2 - 1, 0)
DISC_UV = lambda u, v: (.5 + .5 * (.04 + .96 * v) * math.cos(u * TAU), .5 + .5 * (.04 + .96 * v) * math.sin(u * TAU))
for name, fn, c, r, png in (("Thread", shell, 40, 20, thread), ("Gale", shell, 48, 24, gale), ("Vane", dish, 48, 6, van),
                            ("Drill", tube, 40, 8, dri), ("Band", ribbon, 72, 3, ban), ("Carve", flat, 1, 1, car)):
    o = R.vfx_surface(name, fn, c, r)
    if name == "Vane":  # planar skin
        uv, me = o.data.uv_layers[0].data, o.data
        for l in me.loops:
            p = me.vertices[l.vertex_index].co
            uv[l.index].uv = (.5 + .5 * p.x, .5 + .5 * p.y)
    o.data.materials.append(R.skin(name, png))
    bpy.context.scene.collection.objects.unlink(o)
    col.objects.link(o)
R.pack("GyreKit", "Gyre", images=[wis, R.draw_texture("White", np.ones((64, 64)))])  # White: glow mask of every skin

if "preview" in args:  # what the ball looks like put together: same nesting as GyrePalm.luau
    sc = bpy.context.scene
    for o in list(sc.objects):
        o.hide_render = True
    def glow(name, png=None, strength=1.0):
        m = bpy.data.materials.new("p" + name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
        out, mix, em, cl = (t.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeEmission", "ShaderNodeBsdfTransparent"))
        em.inputs["Strength"].default_value = strength
        t.links.new(cl.outputs[0], mix.inputs[1]); t.links.new(em.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs["Surface"])
        if png:
            i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(png, check_existing=True)
            t.links.new(i.outputs["Color"], em.inputs["Color"]); t.links.new(i.outputs["Alpha"], mix.inputs["Fac"])
        else:
            mix.inputs["Fac"].default_value, em.inputs["Color"].default_value = 1, (.75, .95, 1, 1)
        return m
    def put(src, png, scale, rot, at, strength=1.2):
        o = bpy.data.objects.new("p", bpy.data.objects[src].data.copy()); sc.collection.objects.link(o)
        o.data.materials.clear(); o.data.materials.append(glow(src, png, strength)); o.scale = (scale,) * 3 if not isinstance(scale, tuple) else scale; o.rotation_euler, o.location = rot, at
    put("Thread", None, .50, (0, 0, 0), (0, 0, 0), 1.5)
    put("Gale", gale, .74, (.5, .3, 0), (0, 0, 0)); put("Thread", thread, .90, (1.2, .2, 1), (0, 0, 0)); put("Thread", thread, 1.0, (-.4, .9, 2), (0, 0, 0), 1.4)
    put("Band", ban, 1.05, (.4, .2, 0), (0, 0, 0), 1.6); put("Band", ban, 1.10, (1.7, -.5, 1), (0, 0, 0), 1.6)
    put("Vane", van, 1.9, (.25, .1, 0), (0, 0, 0), 1.0)
    put("Gale", gale, 1.0, (.3, .2, 0), (4.2, 0, 0)); put("Thread", thread, 1.04, (1.0, .2, 1), (4.2, 0, 0), 1.4)
    put("Drill", dri, (1.1, 1.1, 3.0), (0, math.radians(90), 0), (6.6, 0, 0))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location, cam.rotation_euler = (3.9, -11.5, 4.2), (math.radians(70), 0, 0)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 12.6
    w = bpy.data.worlds.new("w"); w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.004, .006, .014, 1); sc.world = w
    sc.render.engine, sc.cycles.samples, sc.cycles.transparent_max_bounces, sc.view_settings.view_transform = "CYCLES", 12, 24, "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1500, 620
    sc.render.filepath = os.path.join(R.FILES_DIR, "_preview.png"); bpy.ops.render.render(write_still=True)
