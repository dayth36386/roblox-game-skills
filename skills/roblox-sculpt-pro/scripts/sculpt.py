"""Sculpting by code for Roblox, on stock Blender alone. Import it from your own script:

    Blender -b --factory-startup -P my_model.py -- OUT_FOLDER [draft]

    import sys; sys.path.insert(0, "<skill>/scripts")
    from sculpt import *
    S = Studio("Axe")                                      # reads OUT_FOLDER and draft from the command line
    C = S.clay((-2, -1, 0), (2, 1, 5), .02, mirror=True)   # mirror: whatever you do at +X also happens at -X
    C.add(ball((0, 0, 1), .8), tag="stone")
    C.cut(rope([(0, -.8, .4), (0, -.8, 1.6)], [.05, .05]), .03, tag="groove")
    high = C.mesh()
    S.clay_sheet(high)                                     # look at the FORM before any colour
    S.paint(high, C, {"stone": ("20242E", "5B6472", "B9C3CC"), "groove": ("0A0C12", "1B2030", "39425A")})
    low = S.bake(high, tris=8000, size=1024)
    S.check(low); S.sheet(low); S.pack([low])

One Blender unit is one stud. The model faces -Y, which becomes the front (-Z) in Roblox. +Z is up."""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

T0, TAU, FAR = time.time(), 2 * math.pi, 1e3
V = lambda *a: np.array(a, np.float32)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def say(*a):
    print(*a, f"[{time.time() - T0:.1f}s]", flush=True)


# ---------------------------------------------------------------- shapes: distance to a surface, with the box it lives in
class Shape:
    def __init__(self, lo, hi, fn):
        self.lo, self.hi, self.fn = np.asarray(lo, float), np.asarray(hi, float), fn

    def turned(self, axis, degrees, about=(0, 0, 0)):
        """turned round an axis ('X', 'Y', 'Z' or a vector) through a point"""
        m = np.array(Matrix.Rotation(math.radians(degrees), 3, axis if isinstance(axis, str) else Vector(axis)))
        c = np.asarray(about, float)
        corners = np.array([[(self.lo, self.hi)[k >> i & 1][i] for i in range(3)] for k in range(8)])
        q = (corners - c) @ m.T + c

        def fn(X, Y, Z):
            p = [X - c[0], Y - c[1], Z - c[2]]
            return self.fn(*[m[0][i] * p[0] + m[1][i] * p[1] + m[2][i] * p[2] + c[i] for i in range(3)])
        return Shape(q.min(0), q.max(0), fn)

    def moved(self, by):
        return Shape(self.lo + by, self.hi + by, lambda X, Y, Z: self.fn(X - by[0], Y - by[1], Z - by[2]))

    def plus(self, other, k=0.0):
        return Shape(np.minimum(self.lo, other.lo), np.maximum(self.hi, other.hi), lambda *p: soft_min(self.fn(*p), other.fn(*p), k))

    def minus(self, other, k=0.0):
        return Shape(self.lo, self.hi, lambda *p: -soft_min(-self.fn(*p), other.fn(*p), k))

    def within(self, other, k=0.0):
        return Shape(np.maximum(self.lo, other.lo), np.minimum(self.hi, other.hi), lambda *p: -soft_min(-self.fn(*p), -other.fn(*p), k))


def soft_min(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def ball(c, r, s=(1, 1, 1)):
    """s squashes it: (1, 1.4, .8) is long in Y and flat in Z"""
    c, s = np.asarray(c, float), np.asarray(s, float)

    def fn(X, Y, Z):
        x, y, z = (X - c[0]) / s[0], (Y - c[1]) / s[1], (Z - c[2]) / s[2]
        q = np.sqrt(x * x + y * y + z * z)
        g = np.sqrt((x / s[0]) ** 2 + (y / s[1]) ** 2 + (z / s[2]) ** 2)
        return (q - r) * q / np.maximum(g, 1e-6) if s.min() != s.max() else (q - r) * s[0]
    return Shape(c - r * s, c + r * s, fn)


def cone(a, b, ra, rb, flat=None):
    """rounded cone from a to b; flat = (axis 0-2, factor > 1) makes it thinner along that axis"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d, r = b - a, max(ra, rb)

    def fn(X, Y, Z):
        p = [X - a[0], Y - a[1], Z - a[2]]
        h = np.clip((p[0] * d[0] + p[1] * d[1] + p[2] * d[2]) / max(float(d @ d), 1e-9), 0, 1)
        q = [p[i] - d[i] * h for i in range(3)]
        if flat:
            q[flat[0]] = q[flat[0]] * flat[1]
        out = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2) - (ra + (rb - ra) * h)
        return out / flat[1] ** .5 if flat else out
    return Shape(np.minimum(a, b) - r, np.maximum(a, b) + r, fn)


def curve(pts, n=24):
    """a smooth line through the points (Catmull-Rom): n points along it"""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for u in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(u)
        t = u - i
        a, b, c, d = p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def rope(pts, radii, k=.03, flat=None):
    """thick line through the points. radii: one number, or a list that is stretched along the line"""
    pts = np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, np.size(radii)), np.atleast_1d(radii))
    parts = [cone(pts[i], pts[i + 1], r[i], r[i + 1], flat) for i in range(len(pts) - 1)]

    def fn(X, Y, Z):
        out = parts[0].fn(X, Y, Z)
        for p in parts[1:]:
            out = soft_min(out, p.fn(X, Y, Z), min(k, .5 * r.max()))
        return out
    return Shape(np.min([p.lo for p in parts], 0), np.max([p.hi for p in parts], 0), fn)


def horn(root, way, bend, length, thick, n=20, power=.9, flat=None):
    """horn, claw, spike, tooth: starts thick, leans towards bend, ends in a point"""
    p, w, b, pts, r = np.asarray(root, float), unit(way), np.asarray(bend, float), [], []
    for i in range(n):
        u = i / (n - 1)
        pts.append(p)
        r.append(thick * (1 - u) ** power + .006)
        p = p + unit(w + b * u ** 1.2) * length / (n - 1)
    return rope(pts, r, .02, flat)


def box(c, half, round=.03):
    c, h = np.asarray(c, float), np.asarray(half, float) - round

    def fn(X, Y, Z):
        q = [np.abs(X - c[0]) - h[0], np.abs(Y - c[1]) - h[1], np.abs(Z - c[2]) - h[2]]
        out = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q))
        return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - round
    return Shape(c - half, c + half, fn)


def ring(c, R, r, axis=2):
    """torus lying flat across the axis"""
    c = np.asarray(c, float)
    o = [i for i in range(3) if i != axis]

    def fn(*p):
        q = [p[i] - c[i] for i in range(3)]
        return np.sqrt((np.sqrt(q[o[0]] ** 2 + q[o[1]] ** 2) - R) ** 2 + q[axis] ** 2) - r
    e = np.full(3, R + r)
    e[axis] = r
    return Shape(c - e, c + e, fn)


def outline(pts, x, y):
    """signed distance to a closed 2D outline (inside is negative)"""
    p = np.asarray(pts, float)
    best, inside = np.full(np.broadcast(x, y).shape, 1e9, np.float32), np.zeros(np.broadcast(x, y).shape, bool)
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a
        h = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(float(d @ d), 1e-12), 0, 1)
        best = np.minimum(best, (x - a[0] - d[0] * h) ** 2 + (y - a[1] - d[1] * h) ** 2)
        if a[1] != b[1]:
            inside ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(inside, -1, 1) * np.sqrt(best)


def plate(pts, thick, axis=1, bevel=0.0, edge=.01, at=0.0, round=.01):
    """a cut-out: a 2D outline given thickness across the axis. Blades, wings, leaves, armour, letters.
    bevel is how far in from the edge it reaches full thickness; edge is the half thickness left at the rim.
    The outline is read as (X, Z) for axis 1, (Y, Z) for axis 0, (X, Y) for axis 2."""
    p = np.asarray(pts, float)
    o = [i for i in range(3) if i != axis]
    lo, hi = np.full(3, at - thick), np.full(3, at + thick)
    lo[o], hi[o] = p.min(0), p.max(0)

    def fn(*q):
        a, b = q[o[0]], q[o[1]]
        if a.shape[axis] == 1 and b.shape[axis] == 1:       # lying straight: one slice is enough
            d = np.expand_dims(outline(p, np.squeeze(a, axis), np.squeeze(b, axis)), axis)
        else:                                               # turned: every cell for itself
            d = outline(p, a, b)
        h = edge + (thick - edge) * np.clip(-d / bevel, 0, 1) if bevel > 0 else thick
        side = (np.abs(q[axis] - at) - h) / (math.hypot(1, (thick - edge) / bevel) if bevel > 0 else 1)
        return -soft_min(-d, -side, round)
    return Shape(lo, hi, fn)


def lathe(profile, c=(0, 0), axis=2):
    """turned on a wheel: profile is (radius, height) from bottom to top. Pots, columns, handles, bases, gems"""
    p = np.asarray(profile, float)
    closed = np.vstack([[-1e-3, p[0][1]], p, [-1e-3, p[-1][1]]])
    o = [i for i in range(3) if i != axis]
    lo, hi = np.zeros(3), np.zeros(3)
    for i, v in zip(o, c):
        lo[i], hi[i] = v - p[:, 0].max(), v + p[:, 0].max()
    lo[axis], hi[axis] = p[:, 1].min(), p[:, 1].max()

    def fn(*q):
        rad = np.sqrt((q[o[0]] - c[0]) ** 2 + (q[o[1]] - c[1]) ** 2)
        return outline(closed, rad, q[axis])
    return Shape(lo, hi, fn)


def around(n, make, start=0.0):
    """list of shapes set round the Z axis: make(angle, direction, i)"""
    return [make(a, V(math.cos(a), math.sin(a), 0), i) for i in range(n) for a in [start + i / n * TAU]]


# ---------------------------------------------------------------- noise, for places given as points
def noise(P, scale=1.0, octaves=3, seed=0):
    """0..1 per point"""
    r = np.random.default_rng(seed)
    table, out, amp, total = r.random((32, 32, 32)).astype(np.float32), np.zeros(len(P), np.float32), 1.0, 0.0
    for o in range(octaves):
        q = P * scale * 2 ** o + 7.3 * o + 100
        i = np.floor(q).astype(int)
        f = q - i
        f = f * f * (3 - 2 * f)
        v = 0
        for k in range(8):
            b = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
            w = np.prod(np.where(b, f, 1 - f), axis=1)
            j = (i + b) % 32
            v = v + w * table[j[:, 0], j[:, 1], j[:, 2]]
        out += v * amp
        total += amp
        amp *= .5
    return out / total


def cells(P, scale=1.0, seed=0, stretch=(1, 1, 1)):
    """scales, stones, cracks: (distance to the cell's middle, distance to its border, number of the cell) per point"""
    q = P * np.asarray(stretch) * scale + 50
    i = np.floor(q).astype(int)
    r = np.random.default_rng(seed)
    jit = r.random((24, 24, 24, 3)).astype(np.float32) * .8 + .1
    d1, d2, who = np.full(len(P), 9., np.float32), np.full(len(P), 9., np.float32), np.zeros(len(P), int)
    for k in range(27):
        b = np.array([k % 3 - 1, k // 3 % 3 - 1, k // 9 - 1])
        c = i + b
        j = c % 24
        d = np.linalg.norm(c + jit[j[:, 0], j[:, 1], j[:, 2]] - q, axis=1)
        near = d < d1
        d2 = np.where(near, d1, np.minimum(d2, d))
        who = np.where(near, j[:, 0] * 576 + j[:, 1] * 24 + j[:, 2], who)
        d1 = np.where(near, d, d1)
    return d1, d2 - d1, who


# ---------------------------------------------------------------- the clay
class Clay:
    """a block of space that holds the model. Each stroke only touches the box round its own shape, so hundreds are fine"""
    def __init__(self, lo, hi, step, mirror=False):
        self.step, self.mirror, lo, hi = step, mirror, np.asarray(lo, float), np.asarray(hi, float)
        if mirror:
            hi[0] = max(abs(lo[0]), abs(hi[0]))
            lo[0] = -hi[0]
        n = np.ceil((hi - lo) / step).astype(int) + 1
        self.lo, self.ax = lo, [(lo[i] + np.arange(n[i]) * step).astype(np.float32) for i in range(3)]
        self.d, self.tag, self.names = np.full(n, FAR, np.float32), np.zeros(n, np.uint8), ["base"]
        say(f"clay {n[0]}x{n[1]}x{n[2]} = {n.prod() / 1e6:.0f} M cells")
        if n.prod() > 90e6:
            say("WARNING: very large block, use a bigger step or a tighter box")

    def _where(self, shape, pad):
        lo, hi = shape.lo - pad, shape.hi + pad
        if self.mirror:
            hi[0] = max(abs(lo[0]), abs(hi[0]))
            lo[0] = -hi[0]
        a = [max(int((lo[i] - self.lo[i]) / self.step), 0) for i in range(3)]
        b = [min(int((hi[i] - self.lo[i]) / self.step) + 2, self.d.shape[i]) for i in range(3)]
        if any(q <= p for p, q in zip(a, b)):
            return None, None
        s = tuple(slice(p, q) for p, q in zip(a, b))
        X, Y, Z = (self.ax[i][s[i]].reshape([-1 if j == i else 1 for j in range(3)]) for i in range(3))
        return s, (np.abs(X) if self.mirror else X, Y, Z)

    def _number(self, tag):
        if tag not in self.names:
            self.names.append(tag)
        return self.names.index(tag)

    def _each(self, shapes, k, pad, do):
        for shape in shapes if isinstance(shapes, (list, tuple)) else [shapes]:
            s, p = self._where(shape, pad)
            if s:
                do(s, np.broadcast_to(shape.fn(*p), self.d[s].shape).astype(np.float32))
        return self

    def add(self, shapes, k=.05, tag="base"):
        """k: how softly it melts into what is there. 0 is a hard seam, .3 is flesh"""
        t = self._number(tag)

        def do(s, new):
            self.tag[s] = np.where(new < self.d[s], t, self.tag[s])
            self.d[s] = soft_min(self.d[s], new, k)
        return self._each(shapes, k, max(k, 6 * self.step), do)

    def cut(self, shapes, k=.02, tag=None):
        """takes the shape away; tag colours the wall of the cut"""
        t = None if tag is None else self._number(tag)

        def do(s, new):
            if t is not None:
                self.tag[s] = np.where(-new > self.d[s] - 1.5 * self.step, t, self.tag[s])
            self.d[s] = -soft_min(-self.d[s], new, k)
        return self._each(shapes, k, max(k, 6 * self.step), do)

    def colour(self, shapes, tag):
        """changes the tag inside the shape and leaves the form alone"""
        t = self._number(tag)

        def do(s, new):
            self.tag[s] = np.where(new < 0, t, self.tag[s])
        return self._each(shapes, 0, 0, do)

    def flat_bottom(self, z=0.0):
        self.d = np.maximum(self.d, z - self.ax[2].reshape(1, 1, -1))
        return self

    def rough(self, how, tag=None, reach=5):
        """moves the skin: how(P, tag numbers) gives studs per point, + is outward. Only cells near the skin are worked out"""
        near = np.abs(self.d) < reach * self.step
        if tag is not None:
            near &= np.isin(self.tag, [self.names.index(t) for t in ([tag] if isinstance(tag, str) else tag) if t in self.names])
        i = np.nonzero(near)
        P = np.stack([self.ax[k][i[k]] for k in range(3)], 1)
        if self.mirror:
            P[:, 0] = np.abs(P[:, 0])
        limit = (reach - 1) * self.step
        self.d[i] -= np.clip(np.asarray(how(P), np.float32), -limit, limit)              # further than that and it tears
        return self

    def mesh(self, name="High", smooth=2, crumbs=.004):
        """the clay as a mesh. Loose pieces with less than this share of the points are thrown away, and counted"""
        import openvdb
        band = 6 * self.step
        g = openvdb.FloatGrid(band)
        g.copyFromArray(np.clip(self.d, -band, band))
        p, tris, quads = g.convertToPolygons(0.0, 0.0)
        if not len(p):
            raise SystemExit("the clay is empty: is every shape inside the block?")
        size = np.array(self.d.shape) - 1
        if (p.min(0) < 1.5).any() or (p.max(0) > size - 1.5).any():
            say("WARNING: the model touches the wall of the block and is cut off there: make lo/hi larger")
        faces = [np.asarray(f, np.int64)[:, ::-1] for f in (quads, tris) if len(f)]
        part = pieces(len(p), np.vstack([np.stack([f[:, i], f[:, (i + 1) % f.shape[1]]], 1) for f in faces for i in range(f.shape[1])]))
        count = np.bincount(part)
        keep = count[part] >= crumbs * len(p)
        if not keep.all():
            say(f"{int((count[count > 0] < crumbs * len(p)).sum())} crumbs thrown away, {len(p) - keep.sum()} points")
            new = np.cumsum(keep) - 1
            p, faces = p[keep], [new[f[keep[f[:, 0]]]] for f in faces]
        o = make(name, p * self.step + self.lo, [f for q in faces for f in q.tolist()])
        o["mirror"] = "X" if self.mirror else ""
        m = o.modifiers.new("s", "SMOOTH")
        m.factor, m.iterations = .5, smooth
        apply(o, "s")
        b = bmesh.new()
        b.from_mesh(o.data)
        if b.calc_volume(signed=True) < 0:
            o.data.flip_normals()
        b.free()
        o.data.shade_smooth()
        say(name, len(p), "points")
        return o

    def share(self, P, tag):
        """0..1 per point: how much of this tag is there (soft over one cell, so borders bake clean)"""
        if tag not in self.names:
            return np.zeros(len(P), np.float32)
        t, q = self.names.index(tag), np.clip((P - self.lo) / self.step, 0, np.array(self.d.shape) - 1.001)
        i, out = q.astype(int), 0
        f = q - i
        for k in range(8):
            b = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
            j = i + b
            out = out + np.prod(np.where(b, f, 1 - f), axis=1) * (self.tag[j[:, 0], j[:, 1], j[:, 2]] == t)
        return out.astype(np.float32)


# ---------------------------------------------------------------- small helpers on Blender objects
def pieces(n, edges):
    """number of the connected piece for each of n points"""
    a, b, part = edges[:, 0], edges[:, 1], np.arange(n)
    while True:
        low, was = np.minimum(part[a], part[b]), part.copy()
        np.minimum.at(part, a, low)
        np.minimum.at(part, b, low)
        part = part[part]
        if (part == was).all():
            return part


def make(name, p, faces):
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.asarray(p, float).tolist(), [], faces)
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    return o


def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply(o, modifier):
    active(o)
    bpy.ops.object.modifier_apply(modifier=modifier)


def points(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def normals(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("normal", a)
    return a.reshape(-1, 3)


def triangles(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def uv_cover(T, n=512):
    """T: triangles x 3 x 2. Share of the picture that is covered, and the share that two or more faces fight over"""
    hit = np.zeros((n, n), np.int16)
    for t in T * n:
        lo, hi = np.maximum(np.floor(t.min(0)).astype(int), 0), np.minimum(np.ceil(t.max(0)).astype(int), n)
        if (hi <= lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
        v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
        hit[lo[1]:hi[1], lo[0]:hi[0]] += (u > 0) & (v > 0) & (u + v < 1)
    return float((hit > 0).mean()), float((hit > 1).mean())


def mask(o, name, values):
    old = o.data.attributes.get(name)
    if old:
        o.data.attributes.remove(old)
    o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(values, np.float32))


def relief(o, rounds=12):
    """how far each point stands out of its surroundings, in studs: + on ridges, - in grooves"""
    P, N, n = points(o), normals(o), len(o.data.vertices)
    e = np.empty(len(o.data.edges) * 2, np.int32)
    o.data.edges.foreach_get("vertices", e)
    a, b = e[::2], e[1::2]
    count = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    q = P.astype(float)
    for _ in range(rounds):
        q = np.stack([(np.bincount(a, q[b, i], n) + np.bincount(b, q[a, i], n)) / count for i in range(3)], 1)
    return ((P - q) * N).sum(1)


def lin(h):
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)


class Paint:
    """a material built from masks. Everything is emission: what you see is what lands in the picture"""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.N, self.W = self.mat.node_tree.nodes, self.mat.node_tree.links
        self.N.clear()
        self.geo = self.node("ShaderNodeNewGeometry")

    def node(self, kind, **kw):
        q = self.N.new(kind)
        for k, v in kw.items():
            setattr(q, k, v)
        return q

    def dot(self, way):
        """1 where the skin faces this way, -1 where it faces away"""
        d = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.W.new(self.geo.outputs["Normal"], d.inputs[0])
        d.inputs[1].default_value = tuple(unit(way))
        return d.outputs["Value"]

    def val(self, op, a, b):
        q = self.node("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                self.W.new(v, q.inputs[i])
        return q.outputs[0]

    def mul(self, *v):
        out = v[0]
        for q in v[1:]:
            out = self.val("MULTIPLY", out, q)
        return out

    def plus(self, *v):
        out = v[0]
        for q in v[1:]:
            out = self.val("ADD", out, q)
        return out

    def no(self, v):
        return self.val("SUBTRACT", 1.0, v)

    def step(self, v, at, soft=.012):
        """0 below, 1 above; soft is half the width of the change. Tiny = drawn, wide = airbrushed"""
        q = self.node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = at - soft, at + soft
        self.W.new(v, q.inputs["Value"])
        return q.outputs["Result"]

    def over(self, base, top, how):
        q = self.node("ShaderNodeMix", data_type="RGBA")
        if isinstance(how, (int, float)):
            q.inputs[0].default_value = how
        else:
            self.W.new(how, q.inputs[0])
        for i, v in ((6, base), (7, top)):
            if isinstance(v, str):
                q.inputs[i].default_value = lin(v)
            else:
                self.W.new(v, q.inputs[i])
        return q.outputs[2]

    def ao(self, far):
        q = self.node("ShaderNodeAmbientOcclusion", samples=16)
        q.inputs["Distance"].default_value = far
        return q.outputs["AO"]

    def noise(self, scale, stretch=(1, 1, 1)):
        m = self.node("ShaderNodeMapping")
        m.inputs["Scale"].default_value = stretch
        self.W.new(self.geo.outputs["Position"], m.inputs[0])
        q = self.node("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value = scale
        self.W.new(m.outputs[0], q.inputs["Vector"])
        return q.outputs[0]

    def mask(self, name):
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]

    def done(self, colour, o):
        em, out = self.node("ShaderNodeEmission"), self.node("ShaderNodeOutputMaterial")
        self.W.new(colour, em.inputs["Color"])
        self.W.new(em.outputs[0], out.inputs["Surface"])
        o.data.materials.clear()
        o.data.materials.append(self.mat)


# ---------------------------------------------------------------- the workshop
class Studio:
    def __init__(self, name, out=None, draft=None):
        a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        self.name, self.out = name, os.path.abspath(os.path.expanduser(out or (a[0] if a else ".")))
        self.draft = "draft" in a if draft is None else draft
        os.makedirs(self.out, exist_ok=True)
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        self.sc = bpy.context.scene
        self.sc.view_settings.view_transform = "Standard"

    def file(self, name):
        return os.path.join(self.out, name)

    def clay(self, lo, hi, step, mirror=False):
        return Clay(lo, hi, step * (1.8 if self.draft else 1), mirror)

    # ---------- colour
    def paint(self, o, clay, palette, style="painted", glow=(), key=None, edge=1.0, grain=None, extra=None):
        """palette: {tag: (shadow, middle, light)}. style:
        painted = hand-painted, soft light baked in, for parts that Roblox lights as well
        cel     = hard steps and dark lines in the grooves, anime
        lit     = strong baked light, for Material Neon, which takes no shading of its own
        glow: tags that keep their colour whatever the light. extra(M, colour) may paint on top and returns the colour."""
        grain = (.25 if style == "cel" else 1.0) if grain is None else grain            # blotches spoil a drawn look
        key = key or ((0, -.55, .80) if clay.mirror else (-.45, -.55, .75))               # both halves share one picture
        clean = [t for t in clay.names if t in palette]
        for t in clay.names:
            if t not in palette and (clay.tag == clay.names.index(t)).any():
                say(f"note: no colour for tag '{t}', it takes the first one")
        P, r = points(o), relief(o, 8 if self.draft else 22)
        size = float(np.linalg.norm(P.max(0) - P.min(0)))
        share, width = {t: clay.share(P, t) for t in clean}, np.full(len(P), 1e-5)
        for t in clean:                                  # each part is measured against itself: tall horns must not flatten small scales
            mine = share[t] > .5
            if mine.any():
                width[mine] = max(float(np.percentile(np.abs(r[mine]), 85)), size * 2e-5)
        mask(o, "ridge", np.clip(r / width, 0, 1.5))
        mask(o, "groove", np.clip(-r / width, 0, 1.5))
        mask(o, "high", (P[:, 2] - P[:, 2].min()) / max(np.ptp(P[:, 2]), 1e-6))
        for t in clean:
            mask(o, "t_" + t, share[t])
        M = Paint(self.name)
        near, wide, k = M.ao(size * .025), M.ao(size * .12), M.dot(key)
        n = M.val("SUBTRACT", M.noise(14 / size, (1, 1, 1)), .5)
        fine = M.val("SUBTRACT", M.noise(60 / size), .5)
        lift = {"painted": (.30, .42, .16), "cel": (.42, .30, .10), "lit": (.55, .34, .10)}[style]
        light = M.plus(M.mul(M.plus(k, 1.0), .5 * lift[0]), M.mul(wide, lift[1]), M.mul(near, .18), M.mul(M.mask("high"), lift[2]), M.mul(n, .22 * grain), M.mul(fine, .10 * grain))
        soft = {"painted": .20, "cel": .012, "lit": .16}[style]
        colour = None
        for t in clean:
            dark, mid, bright = palette[t]
            if t in glow:
                c = M.over(dark, mid, M.step(M.plus(M.mul(M.plus(k, 1.0), .5), M.mul(n, .3)), .30, .35))
                c = M.over(c, bright, M.mul(M.step(k, .82, .14), .9))
            else:
                c = M.over(dark, mid, M.step(light, .46, soft))
                c = M.over(c, bright, M.mul(M.step(light, .80, soft), .85))
                worn = M.mul(M.step(M.plus(M.mask("ridge"), M.mul(n, .9 * grain)), .72, .05 if style == "cel" else .26), min(edge, 1))
                c = M.over(c, bright, worn)
                sunk = M.step(M.mask("groove"), .62, .05 if style == "cel" else .34)
                c = M.over(c, dark, M.mul(sunk, .95 if style == "cel" else .75))
            colour = c if colour is None else M.over(colour, c, M.mask("t_" + t))
        if extra:
            colour = extra(M, colour)
        M.done(colour, o)
        return M

    def _cycles(self, samples):
        sc = self.sc
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = samples, False
        try:
            pr = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
                try:
                    pr.compute_device_type = kind
                    break
                except TypeError:
                    pass
            pr.get_devices()
            for d in pr.devices:
                d.use = True
            sc.cycles.device = "GPU"
        except Exception as e:
            say("no GPU, the processor bakes:", e)

    def lighten(self, o, tris, name=None, mirror=""):
        """a copy with about that many triangles and a UV map. mirror: only the half on the + side, the rest follows after baking"""
        active(o)
        bpy.ops.object.duplicate()
        low = bpy.context.active_object
        low.name = low.data.name = name or self.name
        if mirror:
            b, axis = bmesh.new(), "XYZ".index(mirror)
            b.from_mesh(low.data)
            way = [0, 0, 0]
            way[axis] = 1
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=way, clear_inner=True)
            b.to_mesh(low.data)
            b.free()
            tris //= 2
        count = triangles(low)
        if count > tris:
            low.modifiers.new("d", "DECIMATE").ratio = tris / count
            apply(low, "d")
        if mirror:                                                                        # the open rim back onto the plane
            b = bmesh.new()
            b.from_mesh(low.data)
            for v in b.verts:
                if v.is_boundary:
                    v.co[axis] = 0
            b.to_mesh(low.data)
            b.free()
        for a in list(low.data.attributes):
            if a.name in ("ridge", "groove", "high") or a.name.startswith("t_"):
                low.data.attributes.remove(a)
        b = bmesh.new()
        b.from_mesh(low.data)
        bmesh.ops.dissolve_degenerate(b, dist=1e-5, edges=b.edges[:])
        bmesh.ops.triangulate(b, faces=b.faces[:])
        b.to_mesh(low.data)
        b.free()
        low.data.validate()
        # the UV map is cut twice, on a smoothed twin and on the skin itself, and the fuller one stays: bumpy skin falls into
        # thousands of islands unless it is smoothed first, while thin blades shrink away when it is
        kept, best = points(low), None
        for rounds in (14, 0):
            if rounds:
                m = low.modifiers.new("s", "SMOOTH")
                m.factor, m.iterations = .5, rounds
                apply(low, "s")
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.uv.pack_islands(margin=.003)
            bpy.ops.object.mode_set(mode="OBJECT")
            low.data.vertices.foreach_set("co", kept.ravel())
            low.data.update()
            uv = np.empty(len(low.data.loops) * 2, np.float32)
            low.data.uv_layers.active.data.foreach_get("uv", uv)
            T = uv.reshape(-1, 3, 2)
            used, twice = uv_cover(T)                                                     # smoothing can fold a flap over what lies behind it
            say(f"UV map, smoothed {rounds}: {used * 100:.0f} % used, {twice * 100:.1f} % overlapping")
            score = used - 20 * twice
            if best is None or score > best[0] + .03:
                best = score, uv, used
        low.data.uv_layers.active.data.foreach_set("uv", best[1])
        low["used"] = best[2]
        low.data.shade_smooth()
        return low

    def bake(self, high, tris=8000, size=1024, name=None, cage=None, mirror=None):
        """a light copy of high with its paint in one picture. The high one is hidden afterwards.
        mirror: "X" or "Y" when both halves are alike: they share the picture, so it is twice as sharp. Set by itself for mirrored clay;
        pass "" to turn it off, for writing or a patch on one side only.
        size: Roblox brings pictures down to 1024, so more is wasted. It is painted at double size and brought down, for smooth lines."""
        mirror = high.get("mirror", "") if mirror is None else mirror
        if not self.draft:
            size *= 2
        low = self.lighten(high, tris, name, mirror)
        self._cycles(8)
        img = bpy.data.images.new(low.name + "Skin", size, size)
        mat = bpy.data.materials.new(low.name)
        mat.use_nodes = True
        N, W = mat.node_tree.nodes, mat.node_tree.links
        t = N.new("ShaderNodeTexImage")
        t.image = img
        N.active = t
        low.data.materials.clear()
        low.data.materials.append(mat)
        high.hide_render = False
        for o in self.sc.objects:
            o.hide_render = o not in (high, low)
        bpy.ops.object.select_all(action="DESELECT")
        high.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        cage = cage or max(high.dimensions) * .012
        b = self.sc.render.bake
        b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin = True, cage, cage * 3, 12
        bpy.ops.object.bake(type="EMIT")
        a = np.array(img.pixels[:], np.float32).reshape(size, size, 4)
        if not self.draft:                                                                # average in light, not in sRGB: thin bright lines keep their strength
            size //= 2
            a = a.reshape(size, 2, size, 2, 4).mean((1, 3))
            img.scale(size, size)
            img.pixels.foreach_set(a.ravel())
        img.filepath_raw, img.file_format = self.file(low.name + ".png"), "PNG"
        img.save()
        W.new(t.outputs[0], next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        high.hide_render = True
        if mirror:
            m = low.modifiers.new("m", "MIRROR")
            m.use_axis = [a == mirror for a in "XYZ"]
            m.use_clip = m.use_mirror_merge = True
            m.merge_threshold = 1e-4
            apply(low, "m")
        low.data.shade_smooth()
        say(low.name, triangles(low), "triangles, picture", size)
        return low

    # ---------- looking
    def _shot(self, objects, way, res, mode, up=0.0):
        sc = self.sc
        for o in sc.objects:
            o.hide_render = o not in objects
        cam = bpy.data.objects.get("LookCamera") or bpy.data.objects.new("LookCamera", bpy.data.cameras.new("LookCamera"))
        if not cam.users_collection:
            sc.collection.objects.link(cam)
        cam.hide_render = False
        P = np.vstack([points(o) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation) for o in objects])
        mid, way = (P.max(0) + P.min(0)) / 2, unit(way)
        q = Vector(way).to_track_quat("Z", "Y")
        cam.rotation_euler, flat = q.to_euler(), (P - mid) @ np.array(q.to_matrix())
        cam.data.type, cam.data.lens = "PERSP", 70
        shift = (flat.max(0) + flat.min(0)) / 2
        half = max(np.ptp(flat[:, 0]) / 2 * res[1] / res[0], np.ptp(flat[:, 1]) / 2)
        mid = mid + np.array(q.to_matrix()) @ np.array([shift[0], shift[1], 0])
        cam.location = mid + way * (half * 1.06 / (18 / 70 * res[1] / max(res)) + flat[:, 2].max() * .7)
        cam.data.clip_end = 1e4
        sc.camera = cam
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.show_cavity = sh.show_shadows = sh.show_object_outline = False
        sh.show_specular_highlight = False
        sh.background_type, sh.background_color = "VIEWPORT", (.22, .25, .30)
        if mode == "clay":
            sh.light, sh.color_type, sh.single_color = "STUDIO", "SINGLE", (.62, .58, .54)
            sh.show_cavity, sh.cavity_type, sh.show_specular_highlight = True, "BOTH", True
            sh.cavity_ridge_factor = sh.curvature_ridge_factor = 1.0
            sh.cavity_valley_factor = sh.curvature_valley_factor = 1.0
        elif mode == "shape":
            sh.light, sh.color_type, sh.single_color, sh.background_color = "FLAT", "SINGLE", (0, 0, 0), (1, 1, 1)
        elif mode == "neon":
            sh.light, sh.color_type = "FLAT", "TEXTURE"
        else:
            sh.light, sh.color_type = "STUDIO", "TEXTURE"
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *res, 100
        sc.render.film_transparent = False
        sc.render.image_settings.file_format = "PNG"
        path = self.file(f"_{self.name}_tmp.png")                   # own name: two models can run side by side
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        a = np.array(img.pixels[:], np.float32).reshape(res[1], res[0], 4)[::-1, :, :3]
        bpy.data.images.remove(img)
        os.remove(path)
        return a

    def _board(self, tiles, cols, name):
        h, w = tiles[0].shape[:2]
        rows = math.ceil(len(tiles) / cols)
        a = np.full((rows * h, cols * w, 4), 1, np.float32)
        for i, t in enumerate(tiles):
            a[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w, :3] = t
        img = bpy.data.images.new("board", cols * w, rows * h)
        img.pixels.foreach_set(a[::-1].ravel())
        path = self.file(name)
        img.filepath_raw, img.file_format = path, "PNG"
        img.save()
        bpy.data.images.remove(img)
        say("look at", path)
        return path

    VIEWS = {"front": (0, -1, .08), "three": (-.75, -1, .35), "side": (-1, 0, .08), "back": (.6, 1, .35), "top": (0, -.35, 1), "low": (.6, -1, -.30)}

    def clay_sheet(self, objects, name=None, res=(520, 520), views=None):
        """grey clay from six sides, then its outline and the outline at the size a player sees"""
        objects = objects if isinstance(objects, list) else [objects]
        views = views or self.VIEWS
        tiles = [self._shot(objects, w, res, "clay") for w in views.values()]
        big = self._shot(objects, self.VIEWS["three"], res, "shape")
        small = np.ones_like(big)
        k = 6
        s = big[:res[1] // k * k, :res[0] // k * k].reshape(res[1] // k, k, res[0] // k, k, 3).mean((1, 3))
        y, x = (res[1] - s.shape[0]) // 2, (res[0] - s.shape[1]) // 2
        small[y:y + s.shape[0], x:x + s.shape[1]] = s
        return self._board(tiles + [big, small], 4, name or f"_{self.name}_clay.png")

    def sheet(self, objects, name=None, res=(520, 520), mode="day", views=None):
        """the finished light model from six sides, its triangles, and a close look. mode: day (Roblox lights it) or neon"""
        objects = objects if isinstance(objects, list) else [objects]
        tiles = [self._shot(objects, w, res, mode) for w in (views or self.VIEWS).values()]
        wires = []
        for o in objects:
            active(o)
            bpy.ops.object.duplicate()
            w = bpy.context.active_object
            m = w.modifiers.new("w", "WIREFRAME")
            m.thickness, m.use_even_offset = max(o.dimensions) * .0022, False
            apply(w, "w")
            wires.append(w)
        tiles.append(self._shot(wires, self.VIEWS["three"], res, "clay"))
        for w in wires:
            bpy.data.objects.remove(w)
        big = self._shot(objects, self.VIEWS["three"], (res[0] * 2, res[1] * 2), mode)
        y = res[1] // 4
        tiles.append(big[y:y + res[1], res[0] // 2:res[0] // 2 + res[0]])
        return self._board(tiles, 4, name or f"_{self.name}_done.png")

    # ---------- checking and handing over
    def check(self, objects, limit=20000):
        """prints what would go wrong in Roblox; returns True when nothing would"""
        fine = True
        for o in objects if isinstance(objects, list) else [objects]:
            b, bad = bmesh.new(), []
            b.from_mesh(o.data)
            n, open_edges = triangles(o), sum(e.is_boundary for e in b.edges)
            e = np.array([[v.index for v in q.verts] for q in b.edges])
            parts = np.bincount(pieces(len(b.verts), e))
            parts = parts[parts > 0]
            if n > limit:
                bad.append(f"{n} triangles, the limit is {limit} for one part")
            if b.calc_volume(signed=True) < 0:
                bad.append("inside out")
            crumbs = int((parts < 12).sum())
            if crumbs:
                bad.append(f"{crumbs} loose crumbs: something thinner than the step broke up")
            if o.get("used", 1) < .35:
                bad.append(f"only {o['used'] * 100:.0f} % of the picture is used")
            uv = o.data.uv_layers.active
            if not uv:
                bad.append("no UV map")
            if open_edges > n * .01:
                bad.append(f"{open_edges} open edges: holes")
            b.free()
            d = o.dimensions
            say(f"{o.name}: {n} triangles, {d.x:.2f} x {d.z:.2f} x {d.y:.2f} studs (wide, tall, deep), {len(parts)} pieces, {open_edges} open edges, {o.get('used', 0) * 100:.0f} % of the picture used", "| " + "; ".join(bad) if bad else "| OK")
            fine &= not bad
        return fine

    def _peek(self, objects, name):
        """<name>.peek: the same thing as plain numbers, for preview.py"""
        head, body = [], b""
        every = np.vstack([points(o) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation) for o in objects])
        whole, floor = np.ptp(every, 0), float(every[:, 2].min())
        for o in objects:
            me = o.data
            me.calc_loop_triangles()
            P = points(o) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
            P = np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1).astype(np.float32)
            c = (P.max(0) + P.min(0)) / 2
            tri = np.array([t.loops for t in me.loop_triangles], np.int32)
            at, uv = np.empty(len(me.loops), np.int32), np.empty(len(me.loops) * 2, np.float32)
            me.loops.foreach_get("vertex_index", at)
            me.uv_layers.active.data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)
            uv[:, 1] = 1 - uv[:, 1]
            U, back = np.unique(np.round(uv, 5), axis=0, return_inverse=True)
            img = next(n for n in me.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
            w, h = img.size
            a = (np.clip(np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1], 0, 1) * 255 + .5).astype(np.uint8)
            P = P - c                                    # Roblox does not centre the points of an EditableMesh by itself
            data = [P.astype(np.float32).tobytes(), U.astype(np.float32).tobytes(), at[tri].astype(np.int32).tobytes(), back.reshape(-1)[tri].astype(np.int32).tobytes(), a.tobytes()]
            head.append(dict(name=o.name, centre=[float(v) for v in c], floor=floor, whole=[float(whole[0]), float(whole[2]), float(whole[1])], points=len(P), uvs=len(U), triangles=len(tri), picture=[w, h], start=len(body)))
            body += b"".join(data)
        with open(self.file(name + ".peek"), "wb") as f:
            f.write(json.dumps(head).encode() + b"\n" + body)

    def pack(self, objects, name=None):
        """one GLB for File > Import, and a json with the centre and size of every part in Roblox axes"""
        name, info = name or self.name, {}
        bpy.context.view_layer.update()
        for o in self.sc.objects:
            o.select_set(o in objects)
        for o in objects:
            P = points(o) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
            m, s = (P.max(0) + P.min(0)) / 2, np.ptp(P, 0)
            info[o.name] = dict(centre=[round(float(q), 4) for q in (-m[0], m[2], m[1])], size=[round(float(q), 4) for q in (s[0], s[2], s[1])], triangles=triangles(o))
            o.data.name = o.name
        self._peek(objects, name)
        path = self.file(name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False)
        json.dump(info, open(self.file(name + ".json"), "w"), indent=1)
        bpy.ops.wm.save_as_mainfile(filepath=self.file(name + ".blend"))
        say(f"{path}: {len(objects)} parts, {os.path.getsize(path) / 1e6:.1f} MB")
        return path
