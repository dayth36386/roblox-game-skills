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
    """thick line through the points. radii: one number, or a list that is stretched along the line. k rounds the corners; where the line runs on straight
    nothing is blended, so a dense curve() stays as smooth as a wire instead of swelling at every point"""
    pts = np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, np.size(radii)), np.atleast_1d(radii))
    parts = [cone(pts[i], pts[i + 1], r[i], r[i + 1], flat) for i in range(len(pts) - 1)]
    way = np.array([unit(v) for v in np.diff(pts, axis=0)])
    bend = np.clip(np.linalg.norm(np.diff(way, axis=0), axis=1) * 1.2 - .25, 0, 1)

    def fn(X, Y, Z):
        out = parts[0].fn(X, Y, Z)
        for p, b in zip(parts[1:], bend):
            out = soft_min(out, p.fn(X, Y, Z), min(k, .5 * r.max()) * b)
        return out
    return Shape(np.min([p.lo for p in parts], 0), np.max([p.hi for p in parts], 0), fn)


def twisted(pts, thick, strands=3, turn=None, closed=False):
    """a laid rope: strands that wind round the line. thick: half the thickness of the whole; turn: studs for one winding. Returns a list of Shapes for add()"""
    pts = np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    turn = turn or thick * 7
    rounds = L[-1] / turn
    rounds = max(1, round(rounds)) if closed else rounds
    n = max(int(rounds * 14), 8)
    u = np.linspace(0, L[-1], n)
    p = np.stack([np.interp(u, L, pts[:, k]) for k in range(3)], 1)
    t = np.gradient(p, axis=0) if not closed else np.roll(p[:-1], -1, 0)[np.r_[0:n - 1, 0]] - np.roll(p[:-1], 1, 0)[np.r_[0:n - 1, 0]]
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    mid = p[:-1].mean(0) if closed else p[0] - unit(np.cross(t[0], (.3, .2, .9))) * 1e3
    a = (p - mid) - t * ((p - mid) * t).sum(1, keepdims=True)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(t, a)
    w = u / L[-1] * rounds * TAU
    return [rope(p + (a * np.cos(w + s)[:, None] + b * np.sin(w + s)[:, None]) * thick * .48, [thick * .56], 0) for s in np.arange(strands) / strands * TAU]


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


def frame(way, out):
    """three directions: along, across, outward"""
    a, n = unit(way), np.asarray(out, float)
    n = n - a * (n @ a)
    if np.linalg.norm(n) < 1e-6:
        n = np.cross(a, (0, 0, 1)) if abs(a[2]) < .9 else np.cross(a, (1, 0, 0))
    n = unit(n)
    return a, np.cross(n, a), n


def placed(shape, root, way, out):
    """a shape made flat at the origin (x across, y along, z outward) set onto a skin: root, the way it points, the way it faces"""
    a, b, c = frame(way, out)
    r, M = np.asarray(root, float), np.stack([b, a, c])
    corners = np.array([[(shape.lo, shape.hi)[k >> i & 1][i] for i in range(3)] for k in range(8)]) @ M + r

    def fn(X, Y, Z):
        p = (X - r[0], Y - r[1], Z - r[2])
        return shape.fn(*[m[0] * p[0] + m[1] * p[1] + m[2] * p[2] for m in M])
    return Shape(corners.min(0), corners.max(0), fn)


def leaf(root, way, out, length, width, thick, curl=0.0, wide=.32, tip=.85, keel=0.0):
    """a lock of fur, a feather, a petal, a leaf: rounded at the root, pointed at the end. curl lifts the tip, keel > 0 gives it a sharp ridge"""
    a, b, c = frame(way, out)
    r, swell = np.asarray(root, float), math.log(.5) / math.log(wide)
    corner = np.array([r + a * length * u + b * width * v + c * (thick * w + curl * length * z) for u in (0, 1) for v in (-1, 1) for w in (-1, 1) for z in (0, 1)])

    def fn(X, Y, Z):
        p = (X - r[0], Y - r[1], Z - r[2])
        u, v, w = ((p[0] * k[0] + p[1] * k[1] + p[2] * k[2]) for k in (a, b, c))
        t = np.clip(u / length, 0, 1)
        w = w - curl * length * t * t
        h = np.sin(math.pi * np.clip(.04 + .96 * t, 0, 1) ** swell) ** tip                          # one smooth swell, fullest at wide
        hw, ht = np.maximum(width * h, 2e-3), np.maximum(thick * h ** .7, 2e-3)
        if keel:
            d = (np.abs(v / hw) * keel + np.abs(w / ht) + (1 - keel) * (v / hw) ** 2 - 1) / np.sqrt(1 / hw ** 2 + 1 / ht ** 2)
        else:
            d = (np.sqrt((v / hw) ** 2 + (w / ht) ** 2 + .25 * np.abs(v / hw * w / ht)) - 1) / np.sqrt(1 / hw ** 2 + 1 / ht ** 2) * 1.2
        return np.maximum(d, np.maximum(-u, u - length))
    return Shape(corner.min(0), corner.max(0), fn)


def facets(c, size, n=16, seed=0, round=.03, jitter=.22, flat=()):
    """a hewn stone: a body cut by n flat faces, each a little nearer or farther. size: half sizes. flat: extra (direction, distance) faces"""
    r, c, s = np.random.default_rng(seed), np.asarray(c, float), np.asarray(size, float) * np.ones(3)
    i = np.arange(n) + .5
    z, a = 1 - 2 * i / n, i * 2.39996 + r.uniform(0, TAU)
    D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1) + r.normal(0, .16, (n, 3))
    faces = []
    for d in D:
        d = d / s
        k = np.linalg.norm(d)
        faces.append((d / k, (1 - r.uniform(0, jitter)) / k))
    faces += [(unit(d), q) for d, q in flat]

    def fn(X, Y, Z):
        p, out = (X - c[0], Y - c[1], Z - c[2]), None
        for d, q in faces:
            f = p[0] * d[0] + p[1] * d[1] + p[2] * d[2] - q
            out = f if out is None else -soft_min(-out, -f, round)
        return out
    return Shape(c - s * 1.25, c + s * 1.25, fn)


def crystal(root, way, length, thick, sides=6, tip=.34, seed=0, round=.004):
    """a cut crystal: a prism that widens a little and ends in a slanting point"""
    r = np.random.default_rng(seed)
    a, b, c = frame(way, (.31, .2, .93))
    o, t0 = np.asarray(root, float), r.uniform(0, TAU)
    side = [(math.cos(t0 + i * TAU / sides), math.sin(t0 + i * TAU / sides), thick * r.uniform(.86, 1.08)) for i in range(sides)]
    slope = [length * r.uniform(1 - tip * 1.5, 1 - tip * .6) for _ in side]

    def fn(X, Y, Z):
        p = (X - o[0], Y - o[1], Z - o[2])
        u, v, w = ((p[0] * k[0] + p[1] * k[1] + p[2] * k[2]) for k in (a, b, c))
        out = np.maximum(-u, u - length * 1.02)
        for (x, y, q), s in zip(side, slope):
            f = v * x + w * y
            out = -soft_min(-out, -(f - q * (.80 + .20 * np.clip(u / length, 0, 1))), round)
            k = q / max(length - s, 1e-3)                                    # the face that leans over to the point
            out = -soft_min(-out, -((f + (u - s) * k - q) / math.hypot(1, k)), round)
        return out
    e = np.array([o + a * length * u + (b * v + c * w) * thick * 1.15 for u in (0, 1.02) for v in (-1, 1) for w in (-1, 1)])
    return Shape(e.min(0), e.max(0), fn)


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

    def skin(self, p, way, last=True):
        """walks from p (inside) along way and returns where it leaves the clay, and the outward direction there, averaged over a hand's breadth.
        For putting a stone, a crystal, a buckle ON the surface instead of guessing. last=False: the first way out, not the outermost"""
        p, way = np.asarray(p, float), unit(way)
        t = np.arange(0, float(np.linalg.norm(np.array(self.d.shape) * self.step)), self.step)
        i = np.round((p + t[:, None] * way - self.lo) / self.step).astype(int)
        ok = ((i >= 0) & (i < self.d.shape)).all(1)
        inside = np.zeros(len(t), bool)
        inside[ok] = self.d[tuple(i[ok].T)] < 0
        j = np.nonzero(inside)[0]
        if not len(j):
            return p, way
        j = j[-1] if last else (np.nonzero(~inside[j[0]:])[0][0] + j[0] - 1)
        q, r = i[min(j, ok.sum() - 1)], 9
        box_ = tuple(slice(max(a - r, 0), a + r + 1) for a in q)
        part = self.d[box_] < 0
        g = np.stack(np.nonzero(part), 1) + [b.start for b in box_]                       # the clay lies on the other side of its own middle
        n = unit(q - g.mean(0)) if len(g) else way
        return p + t[j] * way, unit(n + way * .25)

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
        o = make(name, p * self.step + self.lo, faces)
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


def skin_points(C, gap, where=None, seed=1):
    """places on the clay's skin, about gap apart (a number, or how(P) for a gap of its own everywhere), and the outward direction of each.
    Only the half at +X of mirrored clay. where(P, N) says yes or no per place"""
    i = np.nonzero(np.abs(C.d[1:-1, 1:-1, 1:-1]) < C.step * .55)
    i = tuple(k + 1 for k in i)
    P = np.stack([C.ax[k][i[k]] for k in range(3)], 1).astype(float)
    N = np.stack([C.d[tuple(i[m] + (m == k) for m in range(3))] - C.d[tuple(i[m] - (m == k) for m in range(3))] for k in range(3)], 1)
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    ok = P[:, 0] >= -C.step * .5 if C.mirror else np.ones(len(P), bool)
    if where is not None:
        ok &= where(P, N)
    P, N = P[ok], N[ok]
    G = gap(P) if callable(gap) else np.full(len(P), float(gap))
    cell, kept, grid = float(G.max()), [], {}
    for q in np.random.default_rng(seed).permutation(len(P)):
        p, key = P[q], tuple(np.floor(P[q] / cell).astype(int))
        if all((p - P[o]) @ (p - P[o]) >= G[q] ** 2 for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for o in grid.get((key[0] + x, key[1] + y, key[2] + z), ())):
            grid.setdefault(key, []).append(q)
            kept.append(q)
    return P[kept], N[kept]


def laid(C, pts, way, width, thick, sink=.35, lift=0.0, n=14, **kw):
    """one strand() laid ON the clay along a roughly drawn line: every point is moved along way (or its own way) until it lies on the skin"""
    p = curve(pts, n)
    w = np.broadcast_to(np.asarray(way, float), p.shape) if np.ndim(way) == 1 else np.stack([np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(way)), np.asarray(way, float)[:, k]) for k in range(3)], 1)
    on = [C.skin(a, b, last=False) for a, b in zip(p, w)]                                       # the FIRST way out: further on a tail or an arm may stand
    q, o = np.array([a for a, _ in on]), np.array([b for _, b in on])
    for _ in range(2):                                                                         # the clay is bumpy: the lock is not
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        o[1:-1] = (o[:-2] + 2 * o[1:-1] + o[2:]) / 4
    q += o * (thick * (.5 - sink) + lift * np.linspace(0, 1, len(q))[:, None] ** 2)
    return strand(q, o, width, thick, **kw)


def coat(C, P, N, flow, make, tag="base", k=.012, seed=3, order=None, wild=.10):
    """lays one thing per place over the skin, tips over roots: fur, scales, shingles, feathers, leaves, plates of rock.
    flow(P) is the way they point; make(i, p, n, way, rng) returns a Shape (or a list); order(P): small = laid first, lies undermost"""
    r = np.random.default_rng(seed)
    F = flow(P) if callable(flow) else np.tile(np.asarray(flow, float), (len(P), 1))
    todo = np.argsort(order(P)) if order is not None else range(len(P))
    for i in todo:
        flat_ = F[i] - N[i] * (F[i] @ N[i])
        if np.linalg.norm(flat_) < .30 * np.linalg.norm(F[i]):                           # where the flow runs straight out of the skin a lock would stand up like a horn
            continue
        f = unit(unit(flat_) + r.normal(0, wild, 3))
        C.add(make(i, P[i], N[i], f, r), k, tag)
    return len(P)


def locks(length, width, thick=.10, lift=.16, curl=.05, sink=.35, vary=.28, **kw):
    """for coat(): locks of fur. length and width are numbers or how(p) in studs. lift over .15 looks like a hedgehog: .05 to .10 lies like fur"""
    size = lambda v, p: float(v(p)) if callable(v) else v

    def make(i, p, n, f, r):
        l, w = size(length, p) * (1 + r.uniform(-vary, vary)), size(width, p) * (1 + r.uniform(-vary, vary) * .7)
        t = size(thick, p)
        return leaf(p - n * t * sink - f * l * .18, unit(f + n * lift), n, l, w, t * (.8 + .4 * r.random()), curl, **kw)
    return make


def strand(pts, out, width, thick, wide=.42, tip=.8, keel=.25, root=.04):
    """a long lock that follows a drawn line: hair, a wisp of tail fur, a blade of seaweed, a flame, a fold of cloth. pts: the line from root to tip;
    out: which way its back looks (one direction, or one for every point). width and thick are halves, at the fullest place, or a list of them for every point
    (then wide and tip do nothing). leaf() is the short straight one"""
    p = np.asarray(pts, float)
    o = np.broadcast_to(np.asarray(out, float), p.shape)
    T = np.gradient(p, axis=0)
    T = T / np.linalg.norm(T, axis=1, keepdims=True)
    B = np.cross(o, T)
    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-9)
    O = np.cross(T, B)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    swell = math.log(.5) / math.log(wide)

    def fn(X, Y, Z):
        near = at = None
        for i in range(len(p) - 1):
            a, ab = p[i], p[i + 1] - p[i]
            x, y, z = X - a[0], Y - a[1], Z - a[2]
            q = np.clip((x * ab[0] + y * ab[1] + z * ab[2]) / (ab @ ab), 0, 1)
            d = (x - q * ab[0]) ** 2 + (y - q * ab[1]) ** 2 + (z - q * ab[2]) ** 2
            if near is None:
                near, at = d, q
            else:
                at = np.where(d < near, i + q, at)
                near = np.minimum(near, d)
        i = np.minimum(at.astype(int), len(p) - 2)
        f = at - i
        mix = lambda V: [V[i, k] * (1 - f) + V[i + 1, k] * f for k in range(3)]
        c = mix(p)
        q = (X - c[0], Y - c[1], Z - c[2])
        v, w, e = (sum(q[k] * n[k] for k in range(3)) for n in (mix(B), mix(O), mix(T)))
        t = (L[i] * (1 - f) + L[i + 1] * f) / L[-1]
        if np.ndim(width):
            hw, ht = (np.maximum(np.asarray(V)[i] * (1 - f) + np.asarray(V)[i + 1] * f, 2e-3) for V in (width, thick))
        else:
            h = np.sin(math.pi * np.clip(root + (1 - root) * t, 0, 1) ** swell) ** tip
            hw, ht = np.maximum(width * h, 2e-3), np.maximum(thick * h ** .7, 2e-3)
        d = (np.abs(v / hw) * keel + np.abs(w / ht) * keel + (1 - keel) * np.sqrt((v / hw) ** 2 + (w / ht) ** 2) - 1) / np.sqrt(1 / hw ** 2 + 1 / ht ** 2) * 1.2
        return np.maximum(d, np.abs(e) - .3 * hw)
    big = max(np.max(width), np.max(thick)) * 1.1
    return Shape(p.min(0) - big, p.max(0) + big, fn)


def plume(line, r, n=7, twist=.35, flat=(1, 1), face=(0, 1, 0), bold=1.0, lift=.18, seed=1, fine=1.0):
    """a bushy tail, a plume, a tongue of flame: n thick locks from root to tip that wind round each other, thin ones in the valleys between them, and a few points
    that break out of the outline. line: its middle (dense, from curve()); r: thickness along it, drawn out long towards the tip; flat: (towards face, across);
    twist: turns round it from root to tip; bold: how deep the valleys are; fine: how thick the thin ones are. Returns a list of Shapes for C.add(..., .02).
    NOT shingles: coat() over a tail looks like a pine cone, and low strands on a fat core look like a cucumber"""
    rng = np.random.default_rng(seed)
    p = np.asarray(line, float)
    m = len(p)
    r = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(r)), r)
    T = np.gradient(p, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.asarray(face, float) - T * (T @ np.asarray(face, float))[:, None]
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    at = lambda V, t: np.stack([np.interp(t, np.linspace(0, 1, m), V[:, k]) for k in range(3)], 1)
    (fa, fb), out = flat, [rope(p, list(r * .62 * min(flat)), 0)]

    def lock(t0, t1, a0, where, w, h, off, end):
        u = np.linspace(0, 1, 20)
        t = t0 + (t1 - t0) * u
        R = np.interp(t, np.linspace(0, 1, m), r)
        a = a0 + TAU * twist * t + .20 * np.sin(u * math.pi * 1.6 + rng.uniform(0, 6))
        x, y, k = np.cos(a), np.sin(a), R * (where + off * u ** 4)
        q = at(p, t) + at(A, t) * (x * k * fa)[:, None] + at(B, t) * (y * k * fb)[:, None]
        o = at(A, t) * (x / fa)[:, None] + at(B, t) * (y / fb)[:, None]
        close = np.clip((1 - u) / end, .02, 1) ** .75 * np.clip(u / .10 + .55, 0, 1)
        return strand(q, o, R * w * (fa + fb) / 2 * close, R * h * close, keel=.38)
    for i in range(n):                                                                         # the thick ones
        out.append(lock(0, 1 - .05 * (i % 3) - rng.uniform(0, .03), TAU * (i + rng.uniform(-.12, .12)) / n, .62, 2.55 / n * rng.uniform(.9, 1.15), .34 * bold, lift * (i % 3 > 0), .22))
    for i in range(n * 2):                                                                     # thin ones, in the valleys and over the backs
        t0 = rng.uniform(.08, .45)
        out.append(lock(t0, min(t0 + rng.uniform(.35, .55), .97), TAU * (i / 2 + rng.uniform(.10, .30)) / n, .80, 1.0 / n * fine * rng.uniform(.8, 1.3), .15 * bold, lift * rng.uniform(.6, 1.6), .45))
    return out


def timber(pts, wide, deep, out, round=.07, grain=.022, worn=.05, seed=0, least=0.0):
    """a wooden beam with four sides along a line (two points: straight; more: through curve(), bent like grown wood): grain that runs along it, edges worn
    unevenly, here and there a split. wide: across, deep: in the direction out; numbers, or lists stretched along the line. Also planks, frames, door posts.
    least: the clay's step, so that no groove gets finer than the clay can hold (it would eat holes into thin laths)"""
    p = np.asarray(pts, float)
    p = p if len(p) < 3 else curve(p, max(3, 5 * len(p)))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    size = lambda v: np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, np.size(v)), np.atleast_1d(v)) / 2
    W, D, o = size(wide), size(deep), unit(out)
    r0, thin = float(np.hypot(W.max(), D.max())), float(min(W.min(), D.min()))
    round, worn, grain = min(round, thin * .5), min(worn, thin * .5), min(grain, thin * .14)
    gap = max(W.max() * 2, .12, least * 18)

    def fn(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        best, keep_ = np.full(X.shape, 1e9, np.float32), None
        u_, v_, w_, a_, b_ = (np.zeros(X.shape, np.float32) for _ in range(5))
        for i in range(len(p) - 1):
            e = p[i + 1] - p[i]
            l = float(np.linalg.norm(e))
            t = e / l
            n = unit(o - t * (o @ t))
            s = np.cross(t, n)
            q = (X - p[i][0], Y - p[i][1], Z - p[i][2])
            dot = lambda k: q[0] * k[0] + q[1] * k[1] + q[2] * k[2]
            a = dot(t)
            h = np.clip(a, 0, l)
            x, y, k = np.abs(dot(s)), np.abs(dot(n)), h / l
            ww, dd = W[i] + (W[i + 1] - W[i]) * k, D[i] + (D[i + 1] - D[i]) * k
            d = np.maximum(np.maximum(x - ww, y - dd), np.maximum(-a - (round if i else 0), a - l - (round if i < len(p) - 2 else 0)))
            m = d < best
            best = np.where(m, d, best)
            for have, v in ((u_, h + L[i]), (v_, dot(s)), (w_, dot(n)), (a_, ww), (b_, dd)):
                have[m] = np.broadcast_to(v, X.shape)[m]
        near = best < max(round, worn) * 2.5
        out_ = best.copy()
        P = np.stack([u_[near], v_[near], w_[near]], 1)
        fine = P / gap * (.11, 1, 1)
        rub = round * .55 + worn * np.clip(noise(P, 1.6 / max(gap, .2), 2, seed) - .35, 0, 1) * 1.5
        qx, qy = np.abs(P[:, 1]) - a_[near] + rub, np.abs(P[:, 2]) - b_[near] + rub
        qx = np.maximum(qx, -np.minimum(P[:, 0], L[-1] - P[:, 0]) + rub)                  # the ends are worn too
        d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rub
        g = noise(fine + np.c_[np.zeros(len(P)), .20 * np.sin(fine[:, 0] * 8 + seed), .1 * np.sin(fine[:, 0] * 6)], 3.2, 2, seed + 1)
        groove = np.clip(1 - np.abs(g - .5) / max(.045, 1.7 * least / gap), 0, 1)
        out_[near] = np.maximum(d, best[near]) + grain * (1.0 * groove - .9 * (g - .5))
        return out_
    e = r0 + .02
    return Shape(p.min(0) - e, p.max(0) + e, fn)


def shingle(length, width, thick, seed=0, square=.0):
    """for placed(): one wooden or clay roof tile with a rounded lower end, a little bent, split and worn. Lies at the origin: across X, down the roof along Y"""
    r = np.random.default_rng(seed)
    w, bow, lean, cut = width / 2, r.uniform(-.03, .03) * length, r.uniform(-.04, .04), r.uniform(-.6, .6) * width * .5
    R = w * (1 + square)

    def fn(X, Y, Z):
        x = X - lean * Y - bow * np.sin(Y / length * 3)
        yy = np.maximum(Y - (length - R), 0)
        side = np.where(Y > length - R, np.hypot(np.maximum(np.abs(x) - (w - min(w, R)), 0), yy) - min(w, R), np.abs(x) - w)
        side = np.maximum(side, -Y)
        split = .03 * width - np.abs(x - cut)
        side = np.maximum(side, np.where(Y > length * .62, split, -1))
        z = Z - .10 * thick * np.cos(x / w * 2.2) + .25 * thick * (x / w) ** 2
        top = np.abs(z) - thick / 2
        return -soft_min(-side, -top, thick * .35) * .9
    return Shape((-w * 1.25, -.02, -thick), (w * 1.25, length + .03, thick), fn)


def stones(C, a, b, z0, z1, out, seed, big=1.45, deep=.42, tag="stone"):
    """a row of fitted field stones from a to b (two places in X, Y), between the heights z0 and z1. big: how long one is, deep: how far they stand out from the line"""
    r = np.random.default_rng(seed)
    a, b, out = np.array(a, float), np.array(b, float), unit(out)
    L = np.linalg.norm(b - a)
    t = np.r_[(b - a) / L, 0]
    n = max(1, round(L / big))
    cuts = np.r_[0, np.cumsum(r.uniform(.72, 1.28, n))]
    cuts *= L / cuts[-1]
    for i in range(n):
        w, h = (cuts[i + 1] - cuts[i]) / 2, (z1 - z0) / 2 * r.uniform(.93, 1.08)
        m = np.r_[a, (z0 + z1) / 2] + t * (cuts[i] + w) + out * r.uniform(-.06, .06)
        half = np.abs(t) * (w + .05) + np.abs(out) * (deep + .1)
        C.add(facets(m, (half[0], half[1], h + .05), 16, seed * 31 + i, .055, .15,
                     [(t, w - .02), (-t, w - .02), ((0, 0, 1), h - .02), ((0, 0, -1), h - .02), (out, deep * r.uniform(.86, 1.08))]), .012, tag)


def cushion(C, p, way, out, wide, rng, tag="moss", fringe=7, fat=1.0):
    """a soft cushion of moss (snow, slime) at p, wide across way, that hangs over an edge with a fringe of small tips.
    Afterwards once: C.rough(fluff, tag)"""
    way, out = unit(way), unit(out)
    side = np.cross(way, out)
    for _ in range(6):
        C.add(ball(p + side * rng.uniform(-.75, .75) * wide + way * rng.uniform(-.12, .30) * wide * .6 - out * .05 * fat, rng.uniform(.30, .46) * min(wide, .7) * fat, (1, 1, .62 + .38 * abs(way[2]))), .07, tag)
    for u in np.linspace(-.85, .85, fringe):
        q = p + side * u * wide + way * min(wide, .7) * (.34 + .20 * rng.random() - .25 * u * u) + out * .015
        C.add(leaf(q, unit(way + side * u * .35 + rng.normal(0, .12, 3)), out, rng.uniform(.28, .46) * max(min(wide, .8), .42) * fat, .095 * fat, .055 * fat, -.10, wide=.42, tip=.7), .030, tag)


def fluff(P):
    """for C.rough(): the soft lumps of moss"""
    return .055 * (noise(P, 6.5, 2, 3) - .5) + .030 * (noise(P, 15, 1, 4) - .5)


def tufts(C, tag="moss", gap=.115, seed=6, drop=-.6, k=.020):
    """covers everything of one tag with small soft tips, so that moss looks like moss and not like dough"""
    at = lambda P: C.tag[tuple(np.clip(((P - C.lo) / C.step + .5).astype(int), 0, np.array(C.d.shape) - 1).T)] == C._number(tag)
    P, N = skin_points(C, gap, lambda P, N: at(P) & (N[:, 2] > -.35), seed)
    return coat(C, P, N, lambda P: np.stack([.5 * np.sign(P[:, 0]), np.full(len(P), .3), np.full(len(P), drop)], 1), locks(gap * 1.7, gap * .53, gap * .38, lift=.16, curl=-.04, wide=.5, tip=.65, sink=.5), tag, k, seed, lambda P: -P[:, 2], .40)


def leaves(C, root, way, out, size, tag="gold", n=5, spread=70, thick=.055, k=.01, broad=.19):
    """a carved fan of leaves with veins: ornament for doors, posts, gables, shields. n leaves spread over +-spread degrees, the middle one longest.
    broad: half the width of one for its length (.19 slender, .28 like a maple)"""
    a, b, c = frame(way, out)
    for j in sorted(range(n), key=lambda q: -abs(q - (n - 1) / 2)):
        t = 0 if n == 1 else (j / (n - 1) * 2 - 1)
        d = unit(a * math.cos(math.radians(t * spread)) + b * math.sin(math.radians(t * spread)))
        l = size * (1 - .30 * abs(t))
        C.add(leaf(root, d, c, l, size * broad, thick * size, .05, wide=.48, tip=.85, keel=.35), k, tag)
        m = lambda u, v=0.0: np.asarray(root, float) + d * l * u + np.cross(c, d) * v * size * broad + c * (thick * size * (1.02 - .55 * u) + .05 * l * u * u)
        C.add(rope([m(u) for u in np.linspace(0, .9, 6)], [thick * size * .42, thick * size * .15]), k * .5, tag)
        for u in np.linspace(.22, .66, 3):
            for s in (-1, 1):
                C.cut(rope([m(u, s * .10), m(u + .10, s * .50), m(u + .16, s * .78)], [thick * size * .22, thick * size * .14]), k * .5)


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
    """faces: a list, or a list of arrays (n x 3, n x 4), which is many times faster"""
    m = bpy.data.meshes.new(name)
    if len(faces) and isinstance(faces[0], np.ndarray):
        loops = np.concatenate([f.ravel() for f in faces]).astype(np.int32)
        sizes = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in faces])
        m.vertices.add(len(p))
        m.vertices.foreach_set("co", np.asarray(p, np.float32).ravel())
        m.loops.add(len(loops))
        m.loops.foreach_set("vertex_index", loops)
        m.polygons.add(len(sizes))
        m.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
        m.update(calc_edges=True)
    else:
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


def uv_folds(T, n=1024):
    """True for the triangles that lie on top of another one: of two, the smaller"""
    P = T * n
    size = np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0]))
    own, bad = np.full((n, n), -1, np.int64), np.zeros(len(T), bool)
    for f in np.argsort(-size):
        (a, b, c), lo, hi = P[f], np.floor(P[f].min(0)).astype(int), np.ceil(P[f].max(0)).astype(int)
        lo, hi = np.clip(lo, 0, n - 1), np.clip(hi, 1, n)
        y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + .5
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or not x.size:
            continue
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d
        v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
        e = .6 / max(size[f] ** .5, 1)                                                     # the shared rim of two neighbours is no fold
        inside = (u > e) & (v > e) & (u + v < 1 - e)
        here = own[lo[1]:hi[1], lo[0]:hi[0]]
        if (here[inside] >= 0).any():
            bad[f] = True
        else:
            here[inside] = f
    return bad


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


def crisp(a, much=.35):
    """sharpens a picture (h x w x c, colours in light). A point never gets much lighter or darker than its neighbours, so no halos appear"""
    if much <= 0:
        return a
    g = np.clip(a, 0, 1) ** (1 / 2.2)
    return np.clip(sharper(g, much), 0, 1) ** 2.2


def sharper(g, much, over=.25):
    soft, low, high = g, g, g
    for ax in (0, 1):
        a, b = np.roll(soft, 1, ax), np.roll(soft, -1, ax)
        soft = .25 * a + .5 * soft + .25 * b
        low, high = np.minimum(low, np.minimum(np.roll(low, 1, ax), np.roll(low, -1, ax))), np.maximum(high, np.maximum(np.roll(high, 1, ax), np.roll(high, -1, ax)))
    room = (high - low) * over
    return np.clip(g + (g - soft) * much * 2, low - room, high + room)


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

    def picture(self, img, right, up, centre, scale):
        """a flat picture thrown onto the model from straight ahead: right, up = its two directions, scale = studs it is wide"""
        uv = self.node("ShaderNodeCombineXYZ")
        for i, d in enumerate((right, up)):
            q = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
            self.W.new(self.geo.outputs["Position"], q.inputs[0])
            q.inputs[1].default_value = tuple(d)
            self.W.new(self.val("ADD", self.val("DIVIDE", self.val("SUBTRACT", q.outputs["Value"], float(np.dot(centre, d))), float(scale)), .5), uv.inputs[i])
        t = self.node("ShaderNodeTexImage", image=img, interpolation="Linear", extension="EXTEND")
        self.W.new(uv.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]

    def grey(self, colour):
        q = self.node("ShaderNodeRGBToBW")
        self.W.new(colour, q.inputs[0])
        return q.outputs[0]

    def done(self, colour, o, rough=None, metal=None, bump=.0, height=None):
        """what the bake reads: the colour, and (show) the slopes with the paint's own relief, and gloss and metal. bump: studs"""
        self.colour, self.out = colour, self.node("ShaderNodeOutputMaterial")
        self.flat = self.node("ShaderNodeEmission")
        self.W.new(colour, self.flat.inputs["Color"])
        self.skin = self.node("ShaderNodeBsdfDiffuse")
        if bump:
            b = self.node("ShaderNodeBump")
            b.inputs["Distance"].default_value = bump
            b.inputs["Strength"].default_value = 1.0
            self.W.new(self.grey(colour) if height is None else height, b.inputs["Height"])
            self.W.new(b.outputs[0], self.skin.inputs["Normal"])
        mix = self.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((rough, metal)):
            if v is None or isinstance(v, (int, float)):
                mix.inputs[i].default_value = (.8, 0)[i] if v is None else v
            else:
                self.W.new(v, mix.inputs[i])
        self.gloss = self.node("ShaderNodeEmission")
        self.W.new(mix.outputs[0], self.gloss.inputs["Color"])
        o.data.materials.clear()
        o.data.materials.append(self.mat)
        self.show("colour")

    def show(self, what):
        self.W.new({"colour": self.flat, "slopes": self.skin, "gloss": self.gloss}[what].outputs[0], self.out.inputs["Surface"])


GLOSS = [(("steel", "blade", "silver"), .30, .80), (("gold", "brass", "copper"), .34, .62), (("iron", "metal"), .48, .60), (("gem", "crystal", "glass", "eye", "ice"), .16, 0), (("enamel", "glaze"), .24, .15),
         (("nose", "tongue", "mouth", "wet"), .35, 0), (("leather", "horn", "tooth", "claw", "bone"), .52, 0), (("wood", "door"), .72, 0), (("stone", "rock", "plaster"), .82, 0), (("cloth", "fur", "moss", "leaf"), .90, 0)]
"""how glossy and how metallic a tag is when nothing is said, by the words in its name: (words, roughness, metal).
Full metal shows only what stands around it: gold turns green on a meadow. At .6 it keeps its own colour and still shines"""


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
    def paint(self, o, clay, palette, style="painted", glow=(), key=None, edge=1.0, grain=None, extra=None, gloss=None, bump=None):
        """palette: {tag: (shadow, middle, light)}. style:
        painted = hand-painted, soft light baked in, for parts that Roblox lights as well
        cel     = hard steps and dark lines in the grooves, anime
        lit     = strong baked light, for Material Neon, which takes no shading of its own
        glow: tags that keep their colour whatever the light. extra(M, colour) may paint on top and returns the colour.
        gloss: {tag: (roughness, metal)} where the names do not say it (see GLOSS). bump: studs of relief taken from light and dark of the paint"""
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
        rough = metal = None
        for t in clean:
            a, b = (gloss or {}).get(t) or next(((q, m) for words, q, m in GLOSS if any(w in t.lower() for w in words)), (.8, 0))
            here = M.mask("t_" + t)
            rough = M.mul(here, a) if rough is None else M.plus(rough, M.mul(here, a))
            metal = M.mul(here, float(b)) if metal is None else M.plus(metal, M.mul(here, float(b)))
        rough = M.plus(rough, M.mul(M.val("SUBTRACT", .5, M.grey(colour)), .22))                # dark, dirty places shine less, worn ones more
        M.done(colour, o, rough, metal, size * .0016 if bump is None else bump)
        self.skin = M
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

    def lighten(self, o, tris, name=None, mirror="", cut=None):
        """a copy with about that many triangles and a UV map. mirror: only the half on the + side, the rest follows after baking. cut: see bake"""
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
        label = np.zeros(len(low.data.polygons), np.int32)                                # which picture a triangle belongs to; the first name that wants it gets it
        if cut:
            at = np.empty(len(low.data.loops), np.int32)
            low.data.loops.foreach_get("vertex_index", at)
            mid = points(low)[at].reshape(-1, 3, 3).mean(1)
            label[:] = len(cut) - 1
            for k, wants in reversed(list(enumerate(cut.values()))):
                if wants is not None:
                    label[np.asarray(wants(mid), bool)] = k
            b = bmesh.new()
            b.from_mesh(low.data)
            pairs = np.array([[f.index for f in e.link_faces] for e in b.edges if len(e.link_faces) == 2])
            b.free()
            for _ in range(20):                                                           # a tip that reaches over the cut stays with its root: small islands join their biggest neighbour
                same = label[pairs[:, 0]] == label[pairs[:, 1]]
                isle = pieces(len(label), pairs[same])
                size_ = np.bincount(isle, minlength=isle.max() + 1)[isle]
                over = np.vstack([pairs[~same], pairs[~same][:, ::-1]])
                over = over[(size_[over[:, 0]] < 40) & (size_[over[:, 1]] > size_[over[:, 0]])]
                if not len(over):
                    break
                moved = set()
                for i, j in over[np.lexsort((-size_[over[:, 1]], size_[over[:, 0]]))]:
                    if isle[i] not in moved and isle[j] not in moved:
                        label[isle == isle[i]] = label[j]
                        moved.add(isle[i])
        uv, used = np.zeros((len(label), 3, 2), np.float32), []
        for k in range(len(cut or [0])):
            mine = label == k
            if not mine.any():
                raise ValueError(f"cut: nothing is left for '{list(cut)[k]}'")
            twin = low
            if cut:
                twin = low.copy()
                twin.data = low.data.copy()
                self.sc.collection.objects.link(twin)
                b = bmesh.new()
                b.from_mesh(twin.data)
                bmesh.ops.delete(b, geom=[f for f, m in zip(b.faces[:], mine) if not m], context="FACES")
                b.to_mesh(twin.data)
                b.free()
            flat, share = self._unwrap(twin, list(cut)[k] if cut else "")
            uv[mine] = flat.reshape(-1, 3, 2)
            used.append(share)
            if cut:
                bpy.data.objects.remove(twin)
        active(low)
        layer = low.data.uv_layers.active or low.data.uv_layers.new()
        layer.data.foreach_set("uv", uv.ravel())
        low.data.polygons.foreach_set("material_index", label)
        low["used"], low["uses"] = min(used), used
        low.data.shade_smooth()
        return low

    def _unwrap(self, low, what=""):
        """the best UV map found for this mesh, and how much of the picture it uses"""
        active(low)
        # the UV map: a smoothed twin is cut into pieces (bumpy skin would fall into thousands), for two degrees of smoothing; the fuller map stays.
        # Where a piece folds over itself the folded triangles are taken out and laid beside it: two places on one spot of the picture
        # show up as dark slashes and patches of a wrong colour
        kept, best = points(low), None

        def edit(*does):
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            for d in does:
                d()
            bpy.ops.object.mode_set(mode="OBJECT")

        def read():
            uv = np.empty(len(low.data.loops) * 2, np.float32)
            low.data.uv_layers.active.data.foreach_get("uv", uv)
            return uv
        smart = lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003, correct_aspect=True, scale_to_bounds=False)
        pack = lambda: (bpy.ops.uv.select_all(action="SELECT"), bpy.ops.uv.average_islands_scale(), bpy.ops.uv.pack_islands(margin=.003))
        for rounds in (14, 7, 0):
            if best and best[2] > .38:
                break
            if rounds:
                m = low.modifiers.new("s", "SMOOTH")
                m.factor, m.iterations = .5, rounds
                apply(low, "s")
            edit(smart)
            low.data.vertices.foreach_set("co", kept.ravel())
            low.data.update()
            edit(pack)
            for _ in range(5):
                bad = uv_folds(read().reshape(-1, 3, 2))
                if not bad.any():
                    break
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_all(action="DESELECT")
                bpy.ops.object.mode_set(mode="OBJECT")
                low.data.polygons.foreach_set("select", bad)
                bpy.ops.object.mode_set(mode="EDIT")
                smart()
                bpy.ops.mesh.select_all(action="SELECT")
                pack()
                bpy.ops.object.mode_set(mode="OBJECT")
            uv = read()
            used, twice = uv_cover(uv.reshape(-1, 3, 2))
            edit(lambda: bpy.ops.uv.select_all(action="SELECT"), lambda: bpy.ops.uv.pack_islands(margin=.003, margin_method="FRACTION", shape_method="CONCAVE"))      # slower, sometimes much fuller
            uv2 = read()
            used2, twice2 = uv_cover(uv2.reshape(-1, 3, 2))
            if used2 > used:
                uv, used, twice = uv2, used2, twice2
            say(f"UV map {what}, smoothed {rounds}: {used * 100:.0f} % used, {twice * 100:.2f} % overlapping")
            score = used - 20 * twice
            if best is None or score > best[0] + .01:
                best = score, uv, used
        return best[1], best[2]

    def bake(self, high, tris=8000, size=1024, name=None, cage=None, mirror=None, maps=True, sharp=.6, slope=1.15, cut=None):
        """a light copy of high with its paint in one picture, and beside it NAME_n (slopes), NAME_rough and NAME_metal for SurfaceAppearance.
        The high one is hidden afterwards. maps=False: only the colour. sharp: how much the finished picture is sharpened. slope: strength of the relief.
        mirror: "X" or "Y" when both halves are alike: they share the picture, so it is twice as sharp. Set by itself for mirrored clay;
        pass "" to turn it off, for writing or a patch on one side only.
        cut: {"head": test, "body": None}: every name gets a picture of its own and becomes a part of its own, so the whole is sharper at the same
        number of triangles. test(P) says which points belong to it, None takes the rest. Then a list comes back. The parts fit edge to edge.
        size: Roblox brings pictures down to 1024, so more is wasted. It is painted at double size and brought down, for smooth lines."""
        mirror = high.get("mirror", "") if mirror is None else mirror
        if not self.draft:
            size *= 2
        low = self.lighten(high, tris, name, mirror, cut)
        half = len(low.data.polygons)
        if mirror:                                                                        # mirrored BEFORE baking, so that the slopes at the seam are right;
            m = low.modifiers.new("m", "MIRROR")                                          # the other half waits beside the picture meanwhile
            m.use_axis = [a == mirror for a in "XYZ"]
            m.use_clip = m.use_mirror_merge = True
            m.merge_threshold = 1e-4
            m.offset_u = 1
            apply(low, "m")
        low.data.shade_smooth()
        self._cycles(4)                                                                   # times four: it is painted at double size
        high.hide_render = False
        for o in self.sc.objects:
            o.hide_render = o not in (high, low)
        cage = cage or max(high.dimensions) * .012
        b = self.sc.render.bake
        b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin = True, cage, cage * 3, 24 if not self.draft else 12
        names = [low.name + "_" + k for k in cut] if cut else [low.name]
        label = np.empty(len(low.data.polygons), np.int32)
        low.data.polygons.foreach_get("material_index", label)
        low.data.materials.clear()
        mats = []
        for k in names:
            mat = bpy.data.materials.new(k)
            mat.use_nodes = True
            low.data.materials.append(mat)
            mats.append(mat)
        low.data.polygons.foreach_set("material_index", label)
        paint = getattr(self, "skin", None)
        jobs = [("colour", "EMIT", ""), ("slopes", "NORMAL", "_n"), ("gloss", "EMIT", "_g")] if maps and hasattr(paint, "gloss") else [("colour", "EMIT", "")]
        made = [{} for _ in names]
        for what, kind, tail in jobs:
            big, waits = size if what != "gloss" else size // 2, []
            for k, mat in zip(names, mats):
                img = bpy.data.images.new(k + "Skin" + tail, big, big, float_buffer=what == "slopes")
                if what != "colour":
                    img.colorspace_settings.name = "Non-Color"
                t = mat.node_tree.nodes.new("ShaderNodeTexImage")
                t.image = img
                mat.node_tree.nodes.active = t
                waits.append((mat, t, img))
            if len(jobs) > 1:
                paint.show(what)
            bpy.ops.object.select_all(action="DESELECT")
            high.select_set(True)
            low.select_set(True)
            bpy.context.view_layer.objects.active = low
            bpy.ops.object.bake(type=kind, **({"normal_space": "TANGENT"} if kind == "NORMAL" else {}))
            for (mat, t, img), into in zip(waits, made):
                n = big
                a = np.empty(n * n * 4, np.float32)
                img.pixels.foreach_get(a)
                a = a.reshape(n, n, 4)
                if not self.draft:                                                        # average in light, not in sRGB: thin bright lines keep their strength
                    n //= 2
                    a = a.reshape(n, 2, n, 2, 4).mean((1, 3))
                if what == "colour":
                    a[..., :3] = crisp(a[..., :3], sharp)
                elif what == "slopes":
                    v = sharper(a[..., :3], sharp * .7) * 2 - 1
                    v[..., :2] *= slope
                    a[..., :3] = v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6) * .5 + .5
                a[..., 3] = 1
                into[what] = a
                mat.node_tree.nodes.remove(t)
                bpy.data.images.remove(img)
        if len(jobs) > 1:
            paint.show("colour")
        shown = [self._dress(mat, k, m) for mat, k, m in zip(mats, names, made)]
        low["picture"] = shown[0]
        high.hide_render = True
        if mirror:                                                                        # and back onto the same picture
            uv = np.empty(len(low.data.loops) * 2, np.float32)
            low.data.uv_layers.active.data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)
            uv[uv[:, 0] > 1.0001, 0] -= 1
            low.data.uv_layers.active.data.foreach_set("uv", uv.ravel())
        say(low.name, triangles(low), "triangles, pictures", len(names), "x", made[0]["colour"].shape[0], list(made[0]))
        return self._apart(low, names, shown) if cut else low

    def _apart(self, low, names, shown):
        """one object for every picture. The light falls across the cut as if there were none: the slopes of the whole are kept"""
        uses = list(low["uses"])
        b = bmesh.new()
        b.from_mesh(low.data)
        open_before = sum(e.is_boundary for e in b.edges)
        b.free()
        b = bmesh.new()
        b.from_mesh(low.data)
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")       # points without a triangle, left over from the mirroring
        b.to_mesh(low.data)
        b.free()
        low.data.normals_split_custom_set_from_vertices(normals(low).tolist())
        active(low)
        before = set(bpy.data.objects)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")
        out = {}
        for o in [low] + [o for o in bpy.data.objects if o not in before]:
            k = names.index(next(m.name for m in o.data.materials if m and m.name in names) if len(o.data.materials) == 1 else o.data.materials[o.data.polygons[0].material_index].name)
            mat = bpy.data.materials[names[k]]
            o.data.materials.clear()
            o.data.materials.append(mat)
            o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
            o["used"], o["picture"] = uses[k], shown[k]
            out[k] = o
        for k, o in out.items():
            o.name = names[k] + "_"
        seams = 0
        for k, o in out.items():
            o.name = o.data.name = names[k]
            b = bmesh.new()
            b.from_mesh(o.data)
            bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
            b.to_mesh(o.data)
            o["seam"] = sum(e.is_boundary for e in b.edges)                                # the rim of the cut is no hole
            seams += o["seam"]
            b.free()
        out = [out[k] for k in sorted(out)]
        out[0]["seam"] -= open_before                                                      # holes that were there before still count
        return out

    def _dress(self, mat, name, made):
        """the finished pictures as files and in the material"""
        N, W = mat.node_tree.nodes, mat.node_tree.links
        bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")

        def keep(a, tail, colour=False):
            img = bpy.data.images.new(name + "Skin" + tail, a.shape[1], a.shape[0])
            if not colour:
                img.colorspace_settings.name = "Non-Color"
            img.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
            img.filepath_raw, img.file_format = self.file(name + tail + ".png"), "PNG"
            img.save()
            t = N.new("ShaderNodeTexImage")
            t.image = img
            return t
        t = keep(made["colour"], "", True)
        W.new(t.outputs[0], bsdf.inputs["Base Color"])
        if "slopes" in made:
            n = N.new("ShaderNodeNormalMap")
            W.new(keep(made["slopes"], "_n").outputs[0], n.inputs["Color"])
            W.new(n.outputs[0], bsdf.inputs["Normal"])
            g = made["gloss"]
            for k, tail in ((0, "_rough"), (1, "_metal")):                                # what SurfaceAppearance wants, one picture each
                q = bpy.data.images.new("g", g.shape[1], g.shape[0])
                q.colorspace_settings.name = "Non-Color"
                q.pixels.foreach_set(np.dstack([np.clip(g[..., k:k + 1], 0, 1).repeat(3, 2), np.ones(g.shape[:2], np.float32)]).astype(np.float32).ravel())
                q.filepath_raw, q.file_format = self.file(name + tail + ".png"), "PNG"
                q.save()
                bpy.data.images.remove(q)
            orm = np.ones_like(g)
            orm[..., 1], orm[..., 2] = g[..., 0], g[..., 1]
            sep = N.new("ShaderNodeSeparateColor")
            W.new(keep(orm, "_orm").outputs[0], sep.inputs[0])
            W.new(sep.outputs[1], bsdf.inputs["Roughness"])
            W.new(sep.outputs[2], bsdf.inputs["Metallic"])
        N.active = t
        return t.image.name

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
            n, open_edges = triangles(o), sum(e.is_boundary for e in b.edges) - o.get("seam", 0)
            e = np.array([[v.index for v in q.verts] for q in b.edges])
            parts = np.bincount(pieces(len(b.verts), e))
            parts = parts[parts > 0]
            if n > limit:
                bad.append(f"{n} triangles, the limit is {limit} for one part")
            if "seam" not in o and b.calc_volume(signed=True) < 0:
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
            img = bpy.data.images.get(o.get("picture", "")) or next(n for n in me.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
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
