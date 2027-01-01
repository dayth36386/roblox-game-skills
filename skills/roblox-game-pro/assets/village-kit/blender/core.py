"""core.py : a piece of the kit. Shapes come from build.py (one unit = one stud, the front looks at -y, z is up).
Every colour tag names a strip of the shared sheet and a class: W, R, P, C are coloured by the house (plaster, roof tiles, painted wood, cloth),
F keeps its colours (timber, stone, iron), G is window glass, L gives light. One class = one MeshPart, so a wall is two parts, not six."""
CLASSES = dict(W="Wall", R="Roof", P="Paint", C="Cloth", F="Fix", G="Pane", L="Glow")
import math, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Euler, Vector, Matrix
from mathutils.bvhtree import BVHTree
import build, kitio
from build import Build, TAGS, PAINT, TAU, rad
from sculpt import curve, noise, say, unit
from strips import STRIPS, SIZE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + "/out"
WIDE = {n: SIZE / q[2] * q[3] for n, q in STRIPS.items()}                     # studs until the strip repeats
KIND = {}                                                                     # tag -> (strip, class)
build.modern = lambda: None
TAGS.clear()
PAINT.clear()


def tags(strip, cls="F", **cols):
    for n, c in cols.items():
        TAGS[n] = ("Neon" if cls == "L" else "SmoothPlastic", c)
        KIND[n] = (strip, cls)
        if strip:
            PAINT[n] = (strip, 1.0, False)


# W wall, R roof, P painted wood, C cloth: white here, the colour comes with the house
tags("Plaster", "W", wall="FFFFFF", wall2="F1EAE4")
tags("Stone", "R", tile="FFFFFF", tile2="E9DADA", tile3="F6EEE8", cap="E2D2D2")
tags("Wood", "P", painted="FFFFFF", painted2="E4DEE0")
tags("Cloth", "C", clothT="FFFFFF")
tags("Plaster", inner="FFF0D4", inner2="F6E2C0")
tags("Wood", beam="B4743F", beam2="965A30", beam3="A2683A", dark="6E452C", board="C98F58", board2="B87C48", board3="D8A46C", floor="D19A62", floor2="C48A54", floor3="DEAC76", pale="E6C08A", under="A87446", ivory="FFF3DC")
tags("Stone", stone="E2D7C6", stone2="CDC3B8", stone3="F2E8D6", stone4="D8C8B0", mortar="A79D9A", slab="E4DBCB", slab2="D3CABD", slab3="EFE8DA", clay="D98455", clay2="C06F45", brick="D98A6A", brick2="C6745A", brick3="E6A182", coal="3E3A44", bread="E0A050")
tags("Cloth", cream="FFF4DC", red="E2503E", blue="3F74D0", teal="2FA39A", gold_="F2B63C", linen="F4E6C8", sack="DDBB86", pinkc="F08CB0", rope="D2A868", leafy="6FB046", leafy2="8CCB55", leafy3="4F8E3C")
tags("Metal", iron="565A68", gold="F2B844", copper="D98A54", steel="B8C2CC")
tags(None, bloomA="FF8FB4", bloomB="FFD24A", bloomC="FFFDF4", bloomD="A892F4", bloomE="FF7E62", soil="7A5238")
tags(None, "G", pane="BFE6F6")
tags(None, "L", glow="FFD27A", ember="FF8A2A", crystal="7FE3FF")
HARD = {"stone", "stone2", "stone3", "stone4", "slab", "coal"}
build.HARD = HARD
GOLDISH = {"gold", "copper", "steel", "iron"}
SOFTLIGHT = {t for t, (st, c) in KIND.items() if c == "L" or t == "pane"}


def sheet_uv(faces, uvs, tags_, calls):
    """studs -> places on the sheet. Wood: v is the way of the grain"""
    out = []
    rnd = {}
    for f, q, t, c in zip(faces, uvs, tags_, calls):
        strip = KIND[t][0]
        if not strip:
            out.append(np.full((len(f), 2), .5 / SIZE))
            continue
        _, top, rows, high, turn = STRIPS[strip]
        q = np.asarray(q, float)
        a, b = (q[:, 1], q[:, 0]) if turn else (q[:, 0], q[:, 1])              # along the strip, across it
        if strip != "Plaster":
            if c not in rnd:
                h = (c * 2654435761) % 4294967296
                rnd[c] = ((h % 997) / 997, (h // 997 % 991) / 991)
            a, b = a + rnd[c][0] * WIDE[strip], b + rnd[c][1] * high
        pad = 2.5 / rows * high
        span = b.max() - b.min()
        b = b - math.floor((b.min() + 1e-6) / high) * high
        if span > high - 2 * pad:                                              # too big for the strip: squeezed
            b = pad + (b - b.min()) / max(span, 1e-6) * (high - 2 * pad)
        elif b.max() > high - pad:
            b = b - (b.max() - high + pad)
        elif b.min() < pad:
            b = b + pad - b.min()
        out.append(np.stack([a / WIDE[strip] - math.floor(a.min() / WIDE[strip]), 1 - (top + rows - b / high * rows) / SIZE], 1))
    return out


class Piece(Build):
    def __init__(s, name, seed=1):
        super().__init__(name, seed)
        s.calls, s.call = [], 0
        s.info = {}
        s.cold = (.60, .52, .64)

    def raw(s, P, F, tag, k=1.0, kv=None, uv=None, grain=None):
        n = len(s.F)
        super().raw(P, F, tag, k, kv, uv, grain)
        s.call += 1
        s.calls += [s.call] * (len(s.F) - n)

    # ---------------------------------------------------------------- small helpers
    def fbox(s, x0, x1, y0, y1, z0, z1, tag, bev=.08, **k):
        s.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2), tag, bev=bev, **k)

    def hit(s, x0, x1, y0, y1, z0, z1):
        s.block(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))

    def ramp(s, x0, x1, y0, z0, y1, z1, t=.6):
        """a smooth slope to walk on, from (y0, z0) up to (y1, z1): its upper side runs through both"""
        L, a = math.hypot(y1 - y0, z1 - z0), math.degrees(math.atan2(z1 - z0, y1 - y0))
        n = (-math.sin(rad(a)), math.cos(rad(a)))
        p = s.world(((x0 + x1) / 2, (y0 + y1) / 2 - n[0] * t / 2, (z0 + z1) / 2 - n[1] * t / 2))
        s.solid_ramps = getattr(s, "solid_ramps", [])
        s.solid_ramps.append([*map(float, p), (x1 - x0) / 2, L / 2, t / 2, s.turn(), a])

    # ---------------------------------------------------------------- finish
    def done(s, far=3.2, rays=22, ground=False, smooth=38, strength=.80, write=True):
        P, kv = np.vstack(s.V), np.concatenate(s.kv)
        UV = np.vstack(sheet_uv(s.F, s.uv, s.t, s.calls))
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(P.tolist(), [], s.F)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=rad(smooth))
        me.calc_loop_triangles()
        vn = np.zeros(len(P) * 3, np.float32)
        me.vertices.foreach_get("normal", vn)
        N, No = vn.reshape(-1, 3), np.vstack(s.No)
        own = np.linalg.norm(No, axis=1) > .5
        N = np.where(own[:, None], No, N)
        tree = BVHTree.FromPolygons(P.tolist(), s.F)
        D = np.random.default_rng(1).normal(size=(rays, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        low = P[:, 2].min()

        def light(Q, M, d0):
            a = np.zeros(len(Q))
            for i, (p, n) in enumerate(zip(Q, M)):
                d = d0 + n * 1.05
                d /= np.linalg.norm(d, axis=1)[:, None]
                q, t = Vector((p + n * .05).tolist()), 0
                for w in d:
                    h = tree.ray_cast(q, Vector(w.tolist()), far)[3]
                    if ground and w[2] < -.05:
                        g = max(p[2] - low + .02, 0) / -w[2]
                        h = g if g < far and (h is None or g < h) else h
                    t += 1 if h is None else (h / far) ** .7
                a[i] = t / len(d0)
            return np.clip(a * 1.14, 0, 1) ** 1.15
        key, first, back = np.unique(np.round(np.hstack([P * 64, N * 6])).astype(int), axis=0, return_index=True, return_inverse=True)
        A = light(P[first], N[first], D)[back.reshape(-1)]
        shade = lambda a: np.array(s.cold) + (1 - np.array(s.cold)) * (1 - (1 - a) * strength)[:, None]
        nl = len(me.loops)
        get = lambda what, name, w, t: (lambda b: (what.foreach_get(name, b), b)[1])(np.empty(len(what) * w, t))
        lv = get(me.loops, "vertex_index", 1, np.int32)
        cn = get(me.corner_normals, "vector", 3, np.float32).reshape(-1, 3)
        cn = np.where(own[lv][:, None], No[lv], cn)
        T = get(me.loop_triangles, "loops", 3, np.int32).reshape(-1, 3)
        tp = get(me.loop_triangles, "polygon_index", 1, np.int32)
        ls, lt = get(me.polygons, "loop_start", 1, np.int32), get(me.polygons, "loop_total", 1, np.int32)
        fn = get(me.polygons, "normal", 3, np.float32).reshape(-1, 3)
        lp = np.repeat(np.arange(len(ls)), lt)
        names = sorted(set(s.t))
        num = {t: i for i, t in enumerate(names)}
        ft = np.array([num[t] for t in s.t])
        base = np.array([np.minimum(build.rgb(TAGS[t][1]) / (1 if t in SOFTLIGHT else .93), 1) for t in names])
        plain = np.array([t in SOFTLIGHT for t in names])
        # large plain faces are looked at a little inside, or the timber on their rim would blacken them
        area = get(me.polygons, "area", 1, np.float32)
        flat_ = np.array([KIND[t][0] == "Plaster" for t in names])[ft]
        big = np.nonzero(((area > 1.4) | flat_)[lp])[0]
        S = shade(A)[lv]
        if len(big):
            mid = np.add.reduceat(P[lv], ls, axis=0) / lt[:, None]
            Q = P[lv] + (mid[lp] - P[lv]) * .34 + fn[lp] * np.where(flat_[lp], .22, .04)[:, None]
            f = light(Q[big], fn[lp][big], D[:12])
            k2 = np.unique(np.hstack([np.round(P[lv][big] * 64), np.round(fn[lp][big] * 6)]).astype(int), axis=0, return_inverse=True)[1].reshape(-1)
            f = (np.bincount(k2, f) / np.bincount(k2))[k2]
            soft = flat_[lp][big]
            warm = np.array([.74, .62, .66])
            S[big] = np.where(soft[:, None], warm + (1 - warm) * (1 - (1 - f) * .72)[:, None], shade(f))
        blot = 1 + .10 * (noise(P, .22, 3, 2) - .5) + .06 * (noise(P, 1.3, 2, 5) - .5)
        C = base[ft[lp]] * (np.array(s.k, float)[lp] * kv[lv] * blot[lv])[:, None] * S
        C = np.clip(np.where(plain[ft[lp]][:, None], base[ft[lp]], C), 0, 1)
        # ---- for Blender
        me.uv_layers.new(name="UV").data.foreach_set("uv", UV.astype(np.float32).ravel())
        me.color_attributes.new("C", "FLOAT_COLOR", "CORNER").data.foreach_set("color_srgb", np.hstack([C, np.ones((nl, 1))]).astype(np.float32).ravel())
        cls = np.array(["WRPCFGL".index(KIND[t][1]) for t in s.t])
        for c in CLASSES:
            me.materials.append(stuff(c))
        me.polygons.foreach_set("material_index", cls.astype(np.int32))
        o = bpy.data.objects.new(s.name, me)
        # ---- for Roblox
        parts = []
        for i, c in enumerate(CLASSES):
            sel = np.isin(tp, np.nonzero(cls == i)[0])
            if not sel.any():
                continue
            c3 = T[sel].ravel()
            uv = UV[c3]
            uv = uv - np.floor(uv.reshape(-1, 3, 2).min(1)).repeat(3, 0) if c in "WRPCF" else None
            q = kitio.weld(P[lv[c3]], cn[c3], np.arange(len(c3)).reshape(-1, 3), uv, C[c3] if c in "WRPCF" else None)
            extra = dict(pic="Sheet") if c in "WRPCF" else dict(shadow=False, tint=TAGS["pane" if c == "G" else next(t for t in s.t if KIND[t][1] == "L")][1])
            if c == "G":
                extra["trans"] = .62
            parts.append(dict(name=CLASSES[c], mat="Neon" if c == "L" else "SmoothPlastic", **q, **extra))
        flat = lambda p: [round(-p[0], 3), round(p[2], 3), round(p[1], 3)]
        s.info.update(solid=[[round(v, 3) for v in q[:7]] for q in s.solid] if not callable(s.solid) else [], ramps=[[round(v, 3) for v in q] for q in getattr(s, "solid_ramps", [])],
                      lamps=[[round(v, 3) for v in q[:5]] for q in s.lamps], spots={k: [round(x, 3) for x in v] for k, v in s.spots.items()},
                      tris=int(len(T)), lo=P.min(0).round(3).tolist(), hi=P.max(0).round(3).tolist(), parts=len(parts))
        if write:
            os.makedirs(OUT + "/kit", exist_ok=True)
            kitio.write(f"{OUT}/kit/{s.name}.kit", s.name, parts)
            json.dump(s.info, open(f"{OUT}/kit/{s.name}.json", "w"))
        return o


_ST = {}


def stuff(c):
    """how the four classes look in Blender. The colour of a placed piece is the colour of its object"""
    if c in _ST:
        return _ST[c]
    m = _ST[c] = bpy.data.materials.new("Kit" + c)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    out, col = new("ShaderNodeOutputMaterial"), new("ShaderNodeVertexColor")
    col.layer_name = "C"

    def times(a, b):
        x = new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs[0].default_value = 1
        link(a, x.inputs[6])
        link(b, x.inputs[7])
        return x.outputs[2]
    if c in "WRPCF":
        im, uv = new("ShaderNodeTexImage"), new("ShaderNodeUVMap")
        im.image, uv.uv_map = bpy.data.images.load(OUT + "/paint/Sheet.png"), "UV"
        link(uv.outputs[0], im.inputs[0])
        x = times(im.outputs[0], col.outputs[0])
        if c != "F":
            own = new("ShaderNodeAttribute")
            own.attribute_type, own.attribute_name = "OBJECT", "tint" + c
            x = times(x, own.outputs["Color"])
        sh = new("ShaderNodeBsdfDiffuse")
        link(x, sh.inputs[0])
        nm, ni = new("ShaderNodeNormalMap"), new("ShaderNodeTexImage")
        ni.image = bpy.data.images.load(OUT + "/paint/SheetN.png")
        ni.image.colorspace_settings.name = "Non-Color"
        nm.uv_map = "UV"
        link(uv.outputs[0], ni.inputs[0])
        link(ni.outputs[0], nm.inputs[1])
        link(nm.outputs[0], sh.inputs["Normal"])
        link(sh.outputs[0], out.inputs[0])
    elif c == "L":
        sh = new("ShaderNodeEmission")
        link(col.outputs[0], sh.inputs[0])
        sh.inputs[1].default_value = 1.4
        link(sh.outputs[0], out.inputs[0])
    else:
        sh, clear, both = new("ShaderNodeEmission"), new("ShaderNodeBsdfTransparent"), new("ShaderNodeMixShader")
        link(col.outputs[0], sh.inputs[0])
        both.inputs[0].default_value = .30
        link(clear.outputs[0], both.inputs[1])
        link(sh.outputs[0], both.inputs[2])
        link(both.outputs[0], out.inputs[0])
        m.surface_render_method = "BLENDED"
    return m


# -------------------------------------------------------------------- looking
def camera(eye, at, lens=35, res=(960, 640), ortho=None):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if not cam.users_collection:
        sc.collection.objects.link(cam)
    sc.camera = cam
    w = np.asarray(eye, float) - np.asarray(at, float)
    cam.rotation_euler, cam.location = Vector(w.tolist()).to_track_quat("Z", "Y").to_euler(), eye
    cam.data.type, cam.data.lens, cam.data.clip_start, cam.data.clip_end = ("ORTHO" if ortho else "PERSP"), lens, .1, 5000
    if ortho:
        cam.data.ortho_scale = ortho
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    return cam


def snap(eye, at, lens=35, res=(960, 640), ortho=None):
    build.daylight()
    camera(eye, at, lens, res, ortho)
    sc = bpy.context.scene
    tmp = f"{OUT}/_tmp{os.getpid()}.png"
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(tmp)
    a = np.array(i.pixels[:], np.float32).reshape(res[1], res[0], 4)[::-1, :, :3]
    bpy.data.images.remove(i)
    os.remove(tmp)
    return a


def save(path, tiles, cols):
    h, w = tiles[0].shape[:2]
    rows = math.ceil(len(tiles) / cols)
    a = np.ones((rows * h, cols * w, 4), np.float32)
    for i, t in enumerate(tiles):
        a[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w, :3] = t
    img = bpy.data.images.new("b", a.shape[1], a.shape[0])
    img.pixels.foreach_set(a[::-1].ravel())
    img.filepath_raw, img.file_format = path, "JPEG"
    img.save()
    say("look at", path)


LOOKS = dict(Wall="FBE7C2", Roof="E8693C", Paint="3F8F8A", Cloth="E2553F")


def dye(o, colours):
    """the colours of a house on one of its pieces (Blender only)"""
    for c, n in CLASSES.items():
        if c in "WRPC":
            h = colours.get(n, LOOKS[n])
            o["tint" + c] = [float(((v + .055) / 1.055) ** 2.4 if v > .04 else v / 12.92) for v in build.rgb(h)]


def look(objects, path, views=((-.75, -1, .45),), res=(420, 420), cols=6, tint=None):
    """one tile for every piece and view"""
    sc = bpy.context.scene
    tiles = []
    for o in objects:
        if not o.users_collection:
            sc.collection.objects.link(o)
        for x in sc.objects:
            x.hide_render = x is not o and x.type != "LIGHT"
        dye(o, tint or {})
        P = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3)
        mid = (P.max(0) + P.min(0)) / 2
        for way in views:
            w = unit(way)
            m = np.array(Vector(w).to_track_quat("Z", "Y").to_matrix())
            f = (P - mid) @ m
            half = max(np.ptp(f[:, 0]) / 2, np.ptp(f[:, 1]) / 2 * res[0] / res[1])
            c = mid + m @ np.array([(f[:, 0].max() + f[:, 0].min()) / 2, (f[:, 1].max() + f[:, 1].min()) / 2, 0])
            tiles.append(snap(c + w * (half * 1.12 / (18 / 60) + f[:, 2].max() * .75), c, 60, res))
    save(path, tiles, cols)
