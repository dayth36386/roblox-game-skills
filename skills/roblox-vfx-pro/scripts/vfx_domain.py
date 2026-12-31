"""Art for a domain skill: a painted cube sky, a dome that is already cut into shards, engraved rings, drops and ripples.

    import vfx_domain as G
    G.sky(folder, "Dom_")                 # six 1024 px faces: Front Right Back Left Up Down
    G.ring_skin(folder, "Dom_"); G.drop(folder, "Dom_"); G.ripple(folder, "Dom_")
    G.meshes(R, "Domain", folder + "/Dom_Front.png", folder + "/Dom_Ring.png", radius=100)

Face axes are Roblox axes seen from the inside. The shards of one panel are reused for all five panels:
turn them with CFrame.Angles(0, -90 deg, 0) for Right, 180 Back, 90 Left and Angles(90 deg, 0, 0) for Up.
"""
import math
import os

import numpy as np
try:
    from PIL import Image
except ImportError:  # Blender's own Python has no Pillow
    from pil_lite import Image

F = np.float32
TAU = 2 * math.pi
FACES = {  # forward, right, up
    "Front": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "Right": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "Back": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "Left": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "Up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "Down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
_T = np.random.default_rng(5).random((64, 64, 64)).astype(F)


def _s(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)  # a > b falls instead of rising
    return x * x * (3 - 2 * x)


def noise(x, y, z):
    ix, iy, iz = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = [f * f * (3 - 2 * f) for f in (fx, fy, fz)]
    out = 0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                w = (fx if i else 1 - fx) * (fy if j else 1 - fy) * (fz if k else 1 - fz)
                out = out + w * _T[(ix + i) & 63, (iy + j) & 63, (iz + k) & 63]
    return out


def fbm(x, y, z, octaves=5):
    out, amp, total = 0, 1.0, 0
    for o in range(octaves):
        out, total = out + amp * noise(x * 2 ** o + o * 7.1, y * 2 ** o + o * 3.7, z * 2 ** o + o * 5.3), total + amp
        amp *= .5
    return out / total


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def _dirs(face, size):
    f, r, u = [np.array(v, F) for v in FACES[face]]
    a = (np.arange(size, dtype=F) + .5) / size * 2 - 1
    x, y = np.meshgrid(a, -a)
    d = f + x[..., None] * r + y[..., None] * u
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _aurora(d):
    """Light curtains, summed through a slab of air so they lean with perspective."""
    up = np.maximum(np.abs(d[..., 1]), .03)
    out = np.zeros(d.shape, F)
    low, mid, high = _rgb("2FE0A6"), _rgb("5FD9D0"), _rgb("F08FB0")
    for h in np.linspace(0, 1, 26):
        k = (1 + h * .55) / (up + .10)
        x, z = d[..., 0] * k, d[..., 2] * k
        bend = noise(x * .42 + 9, z * .42, 0 * x) * 2.6
        field = np.sin(z * 1.15 + bend * 2.2 + x * .35)
        curtain = np.exp(-(field / .11) ** 2) * _s(.22, .62, noise(x * .35, z * .35 + 20, 0 * x))
        rays = .35 + .9 * noise(x * 9, z * 2.4, 0 * x + 4)
        glow = math.exp(-h * 1.7) * min(1, h * 9 + .15)
        tint = low * (1 - h) + mid * h if h < .5 else mid * (2 - 2 * h) + high * (2 * h - 1)
        out += (curtain * rays * glow)[..., None] * tint
    return out / 26 * 11 * _s(.05, .26, up)[..., None]


def _face(face, size, stars):
    d = _dirs(face, size)
    y = np.abs(d[..., 1])  # the lower half mirrors the upper one
    m = np.stack([d[..., 0], y, d[..., 2]], -1)
    sun = np.array([0, .115, -1], F)
    sun /= np.linalg.norm(sun)
    ang = np.degrees(np.arccos(np.clip((m * sun).sum(-1), -1, 1)))
    side = np.exp(-ang / 42)
    keys = [(0, "FFD0A0"), (.05, "E79A86"), (.14, "8E6480"), (.30, "2F3F66"), (.55, "12253F"), (1, "081422")]
    img = np.stack([np.interp(y, [k for k, _ in keys], [_rgb(c)[i] for _, c in keys]) for i in range(3)], -1).astype(F)
    img *= (.40 + .75 * side + .25 * _s(.3, .8, y))[..., None]

    # long flat clouds, lit from the horizon
    q = m / (y + .16)[..., None]
    warp = fbm(q[..., 0] * .7, q[..., 2] * .7, y * 0 + 2, 3) * .7
    c = fbm(q[..., 0] * .55 + warp, q[..., 2] * 1.5 + warp, y * 0 + 8, 6)
    cloud = _s(.50, .74, c) * _s(.0, .05, y) * (1 - _s(.30, .62, y))
    edge = _s(.50, .60, c) * (1 - _s(.60, .74, c)) * _s(0, .05, y) * (1 - _s(.28, .6, y))
    img = img * (1 - .62 * cloud[..., None]) + _rgb("41304E") * (.40 * cloud)[..., None]
    img += _rgb("FFB58C") * (edge * (.16 + .85 * side))[..., None]

    small = _aurora(np.stack([_dirs(face, size // 2)[..., i] for i in range(3)], -1))
    au = np.stack([np.asarray(Image.fromarray(small[..., i]).resize((size, size), Image.BICUBIC)) for i in range(3)], -1)
    img = 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(au * (1 - .55 * cloud[..., None]), 0, 1))

    # low sun behind the haze, with two fine halos
    disc = 1 - _s(6.0, 6.35, ang)
    bars = 1 - .55 * _s(.35, .7, np.sin(y * 210) * .5 + .5) * (1 - _s(.02, .16, y))
    img += _rgb("FFD9A6") * (disc * bars * .62)[..., None] + _rgb("FFB27E") * (np.exp(-np.maximum(ang - 6, 0) / 5) * .55)[..., None]
    for at, w, k in ((13, .10, .42), (21, .07, .26)):
        img += _rgb("FFE2C0") * (np.exp(-((ang - at) / w) ** 2) * k)[..., None]

    # engraved circles in the sky, with ticks
    for n, off, count, k in (((.35, .80, .48), .22, 180, .34), ((-.62, .55, .56), -.12, 120, .26), ((.1, .98, -.15), .72, 90, .40)):
        n = np.array(n, F) / np.linalg.norm(n)
        a = np.cross(n, [0, 0, 1])
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        h = (m * n).sum(-1) - off
        turn = np.arctan2((m * b).sum(-1), (m * a).sum(-1)) / TAU * count
        near = np.abs(turn - np.round(turn)) / count * TAU
        long = np.where(np.round(turn) % 10 == 0, .030, .013)
        line = np.exp(-(h / .0012) ** 2) + .55 * np.exp(-((h - .036) / .0009) ** 2)
        line += np.exp(-(near / .0011) ** 2) * (h > 0) * (h < long) * .8
        img += _rgb("FFD9A8") * (line * k * _s(.08, .3, y) * (1 - .8 * cloud))[..., None]

    f, r, u = [np.array(v, F) for v in FACES[face]]
    glow = np.zeros((size, size), F)
    for s, power in stars:
        depth = s @ f
        if depth > .2:
            px, py = ((s @ r) / depth + 1) / 2 * size, (1 - (s @ u) / depth) / 2 * size
            i, j = int(px), int(py)
            if 4 < i < size - 5 and 4 < j < size - 5:
                yy, xx = np.mgrid[j - 4:j + 5, i - 4:i + 5]
                rr = (xx + .5 - px) ** 2 + (yy + .5 - py) ** 2
                glow[j - 4:j + 5, i - 4:i + 5] += power * np.exp(-rr / (.55 + power * .9))
    img += (glow * _s(.12, .45, y) * (1 - cloud))[..., None] * _rgb("EAF6FF")
    img *= np.where(d[..., 1] < 0, .82, 1)[..., None]
    img = np.clip(img, 0, None)
    img = np.where(img > .8, .8 + .2 * np.tanh((img - .8) / .2), img)
    img += (np.random.default_rng(1).random((size, size, 1)) - .5) / 160  # breaks up banding
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def sky(folder, prefix, size=1024, faces=FACES):
    rng = np.random.default_rng(8)
    v = rng.normal(size=(1500, 3)).astype(F)
    v[:, 1] = np.abs(v[:, 1])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    stars = list(zip(v, rng.random(1500) ** 5 * .95 + .12))
    for name in faces:
        Image.fromarray(_face(name, size, stars)).save(os.path.join(folder, prefix + name + ".png"))


def ring_skin(folder, prefix, w=1024, h=256):
    """Rose-gold band with grooves, ticks and simple marks; tiles left to right."""
    ss = 2
    x, y = np.meshgrid((np.arange(w * ss) + .5) / (w * ss), (np.arange(h * ss) + .5) / (h * ss))
    grain = fbm(np.cos(x * TAU) * 6 + 9, np.sin(x * TAU) * 6 + 9, y * 40, 4)
    v = .62 + .22 * np.cos((y - .4) * 5) + .25 * (grain - .5)
    cut = np.zeros_like(x)
    aa = 1.6 / (h * ss)
    groove = lambda at, half: 1 - _s(half - aa, half + aa, np.abs(y - at))
    for at, half in ((.07, .012), (.13, .005), (.87, .005), (.93, .012), (.40, .006)):
        cut = np.maximum(cut, groove(at, half))
    for count, y0, y1, half in ((96, .13, .20, .0007), (24, .13, .27, .0012), (8, .13, .40, .0018)):
        t = np.abs(x * count - np.round(x * count)) / count
        cut = np.maximum(cut, (1 - _s(half, half + .0008, t)) * (y > y0) * (y < y1))
    aspect = w / h
    rng = np.random.default_rng(12)
    for i in range(16):
        cx, cy, kind = (i + .5) / 16, .635, i % 4
        dx, dy = ((x - cx + .5) % 1 - .5) * aspect, y - cy
        r = np.hypot(dx, dy)
        if kind == 0:
            s = np.abs(r - .105)
        elif kind == 1:
            s = np.abs(np.abs(dx) + np.abs(dy) * .8 - .105)
        elif kind == 2:
            s = np.where(r < .15, np.abs(np.maximum(np.abs(dx) * .87 + dy * .5, -dy) - .055), 1)
        else:
            s = np.where(dy < .05, np.abs(r - .10), 1)
        cut = np.maximum(cut, 1 - _s(.010, .018, s))
        for _ in range(2):
            ex, ey = rng.uniform(-.05, .05), rng.uniform(-.05, .05)
            cut = np.maximum(cut, (1 - _s(.012, .020, np.hypot(dx - ex, dy - ey))) * (kind < 2))
    glow = Image.fromarray((np.clip(cut, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    glow = glow.convert("L").point(lambda k: int(46 + k * .82))  # dim metal, bright engraving: a flat white mask looks like painted card
    glow.convert("RGB").save(os.path.join(folder, prefix + "RingGlow.png"))
    lo, mid, hi = _rgb("170E14"), _rgb("8A5840"), _rgb("FFD9A6")
    edge = np.exp(-(np.minimum(y, 1 - y) / .022) ** 2)
    v = np.clip(v - .12 + .75 * edge, 0, 1)[..., None]
    img = np.where(v < .55, lo + (mid - lo) * v / .55, mid + (hi - mid) * (v - .55) / .45)
    img = img * (1 - .25 * cut[..., None]) + (_rgb("BFFFE6") - img * .75) * cut[..., None] * .95
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    out.save(os.path.join(folder, prefix + "Ring.png"))


def _rgba(path, rgb, alpha):
    a = np.concatenate([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)[..., None]], -1)
    Image.fromarray((a * 255).astype(np.uint8), "RGBA").save(path)


def drop(folder, prefix, size=256):
    """A hanging water drop: dark clear middle, bright rim, the horizon upside down inside."""
    x, y = np.meshgrid(np.linspace(-1, 1, size), np.linspace(1, -1, size))
    yy = (y + .12) / .74
    half = .52 * np.sqrt(np.clip(1 - yy ** 2, 0, 1)) * np.where(yy > 0, (1 - np.clip(yy, 0, 1)) ** .55, 1)
    inside = _s(-.02, .03, half - np.abs(x)) * _s(1.0, .97, np.abs(yy))
    e = np.clip(np.abs(x) / np.maximum(half, 1e-3), 0, 1)
    rim = np.maximum(e, np.clip(-yy, 0, 1) ** 2) ** 5
    warm = np.exp(-((y + .22 + x * x * .5) / .10) ** 2)
    glint = np.exp(-(((x + .17) / .06) ** 2 + ((y + .20) / .13) ** 2)) + .6 * np.exp(-(((x - .2) / .04) ** 2 + ((y + .45) / .06) ** 2))
    rgb = _rgb("BFEFE6") * (.45 + .6 * rim)[..., None] + _rgb("FFC79A") * warm[..., None] * .7 + glint[..., None]
    _rgba(os.path.join(folder, prefix + "Drop.png"), rgb, inside * np.clip(.20 + .75 * rim + .5 * warm + glint, 0, 1))


def glitter(folder, prefix, w=512, h=1024, count=1500):
    """Sun road on water: flat glints, packed towards the middle; tiles top to bottom."""
    rng, a = np.random.default_rng(21), np.zeros((h, w), F)
    for _ in range(count):
        cx, cy = w / 2 + rng.normal() * w * .15, rng.uniform(0, h)
        lx, ly, k = rng.uniform(5, 34), rng.uniform(.8, 2.6), rng.random() ** 2
        x0, x1 = int(max(cx - lx, 0)), int(min(cx + lx, w - 1))
        for dy in range(-4, 5):
            row = int(cy + dy) % h
            x = np.arange(x0, x1 + 1)
            a[row, x0:x1 + 1] += k * np.clip(1 - ((x - cx) / lx) ** 2, 0, 1) * math.exp(-(dy / ly) ** 2)
    a = np.clip(a, 0, 1) * _s(0, .22, np.linspace(0, 1, w)) * _s(1, .78, np.linspace(0, 1, w))
    _rgba(os.path.join(folder, prefix + "Glitter.png"), np.ones((h, w, 3)), a)


def bead_skin(folder, prefix, w=512, h=256):
    """What a hanging drop shows: the world upside down, squeezed towards a dark rim, with the sun as a sharp spark."""
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)  # v = 0 at the top of the drop
    keys = [(0, "0A1420"), (.18, "16283A"), (.36, "5A4658"), (.46, "D98E72"), (.50, "FFE3BC"), (.54, "C98A80"), (.66, "2C5C6A"), (.80, "3FBF9C"),
            (.90, "BFF5E4"), (1, "F4FFFB")]
    img = np.stack([np.interp(v, [k for k, _ in keys], [_rgb(c)[i] for _, c in keys]) for i in range(3)], -1)
    n = fbm(np.cos(u * TAU) * 2 + 9, np.sin(u * TAU) * 2 + 9, v * 7, 4)
    img *= (.72 + .56 * n)[..., None]
    for at in (.0, .25, .5, .75, 1):  # one spark for every side it can be seen from
        for off, y, s, k in ((.03, .27, .020, 1.3), (-.05, .73, .011, .8)):
            r = np.hypot((u - at - off) * 2, v - y)
            img += (k * np.exp(-(r / s) ** 2) + .16 * np.exp(-(r / (s * 4)) ** 2))[..., None]
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(folder, prefix + "Bead.png"))


def rock_skin(folder, prefix, n=256):
    """Palette for island(): left to right = facing down, sideways, up; bottom to top = shaded to lit; the top strip is crystal."""
    u, v = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n)
    keys = [(0, "2A1B33"), (.25, "5A3048"), (.45, "E08A5C"), (.58, "C78A78"), (.75, "4F7480"), (1, "8FD0C4")]
    img = np.stack([np.interp(u, [k for k, _ in keys], [_rgb(c)[i] for _, c in keys]) for i in range(3)], -1)
    img *= (.10 + 1.0 * np.clip(v / .85, 0, 1) ** 1.4)[..., None]
    gem = np.stack([np.interp(u, [0, .6, 1], [_rgb(c)[i] for c in ("1FA98A", "7CF5D2", "F2FFFB")]) for i in range(3)], -1)
    img = np.where((v > .88)[..., None], gem, img)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(folder, prefix + "Rock.png"))


def island(seed=5):
    """Floating rock with a flat top, a torn underside and crystals. Light is baked through the UVs, so it only ever turns about its own axis."""
    import bmesh
    from mathutils import Matrix, Vector
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    p = np.array([q.co[:] for q in bm.verts])
    big, fine = fbm(p[:, 0] * 1.6 + 7, p[:, 1] * 1.6 + 7, p[:, 2] * 1.6 + 7, 3), fbm(p[:, 0] * 5 + 3, p[:, 1] * 5 + 3, p[:, 2] * 1.2 + 3, 4)
    low = np.clip(-p[:, 2], 0, 1)
    r = 1 + .9 * (big - .5) + .35 * (fine - .5)
    x, y = p[:, 0] * r * (1 - .45 * low ** 1.5), p[:, 1] * r * (1 - .45 * low ** 1.5)
    z = np.where(p[:, 2] > 0, p[:, 2] * .28 + .16 * (fine - .5), p[:, 2] * (1.1 + 1.5 * (fine - .3) * low))
    for q, c in zip(bm.verts, np.stack([x, y, z], -1)):
        q.co = c
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    cave = {q: float(np.clip(.62 + 1.5 * (f - .5), .15, .85)) for q, f in zip(bm.verts, fine)}
    for f in bm.faces:
        f.smooth = True
        for loop in f.loops:
            up = (loop.vert.normal * .45 + f.normal * .55).z
            loop[uv].uv = (min(max(up * .5 + .5, .02), .98), cave[loop.vert] * .98)
    for i in range(9):
        a, d, long = rng.uniform(0, TAU), rng.uniform(.15, .6), rng.uniform(.28, .75)
        down = i < 6
        at = Vector((math.cos(a) * d, math.sin(a) * d, -.75 if down else .12))
        aim = Vector((math.cos(a) * .5, math.sin(a) * .5, -1 if down else 1)).normalized()
        turn = Vector((0, 0, 1)).rotation_difference(aim).to_matrix().to_4x4()
        made = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.06 + .13 * long, radius2=.014, depth=long * 1.9, matrix=Matrix.Translation(at) @ turn)
        faces = {f for q in made["verts"] for f in q.link_faces}
        for f in faces:
            tone = rng.uniform(.25, .75)
            for loop in f.loops:
                loop[uv].uv = (min(tone + (.25 if (loop.vert.co - at).dot(aim) > 0 else -.15), .98), .95)
    return bm


def white(folder, prefix):
    """Emissive mask for the sky: all of it shines."""
    Image.new("RGB", (64, 64), (255, 255, 255)).save(os.path.join(folder, prefix + "White.png"))


def ripple(folder, prefix, size=1024):
    """Fine rings on still water: crest light, trough dark, broken up a little round the circle."""
    a = np.linspace(-1, 1, size)
    x, y = np.meshgrid(a, a)
    r, t = np.hypot(x, y), np.arctan2(y, x)
    n = fbm(np.cos(t) * 2.2 + 9, np.sin(t) * 2.2 + 9, r * 3, 4)
    q = r + (n - .5) * .010
    out = 0
    for at, w, k in ((.93, .006, 1), (.875, .009, .55), (.80, .012, .36), (.70, .016, .22), (.55, .02, .12)):
        out = out + k * np.exp(-((q - at) / w) ** 2) * (.45 + 1.1 * _s(.3, .7, n))
    out *= 1 - _s(.95, .995, r)
    _rgba(os.path.join(folder, prefix + "Ripple.png"), np.ones((size, size, 3)), out)


def _cells(count, seed):
    """Voronoi cells of the unit square as polygons, smaller near the middle like a struck pane."""
    rng = np.random.default_rng(seed)
    pts = [(.5 + math.cos(i * 2.4) * .62 * math.sqrt((i + .5) / count), .5 + math.sin(i * 2.4) * .62 * math.sqrt((i + .5) / count)) for i in range(count)]
    pts = [(min(max(px + rng.uniform(-.07, .07), .03), .97), min(max(py + rng.uniform(-.07, .07), .03), .97)) for px, py in pts]
    for i, (px, py) in enumerate(pts):
        poly = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for j, (qx, qy) in enumerate(pts):
            if i == j:
                continue
            nx, ny = qx - px, qy - py
            c = (qx * qx + qy * qy - px * px - py * py) / 2
            new = []
            for k, a in enumerate(poly):
                b = poly[(k + 1) % len(poly)]
                da, db = a[0] * nx + a[1] * ny - c, b[0] * nx + b[1] * ny - c
                if da <= 0:
                    new.append(a)
                if da * db < 0:
                    s = da / (da - db)
                    new.append((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s))
            poly = new
        yield poly


def meshes(R, collection, face_png, ring_png, radius=100, shards=16, seed=4):
    import bmesh
    import bpy
    import vfx_meshes as M
    col = bpy.data.collections.get(collection) or bpy.data.collections.new(collection)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o)

    def add(name, bm, png):
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        col.objects.link(o)
        mesh.materials.append(M._material(R, collection + "_" + os.path.basename(png), png, ""))
        return o

    def to3d(u, v, k=1.0):  # Roblox forward (-Z) is Blender +Y
        a, b = u * 2 - 1, v * 2 - 1
        s = radius * k / math.sqrt(1 + a * a + b * b)
        return (a * s, s, b * s)

    for i, poly in enumerate(_cells(shards, seed)):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((u, v, 0)) for u, v in poly])
        while True:
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            long = [e for e in bm.edges if e.calc_length() > .10]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        flat = [[(p.co.x, p.co.y) for p in f.verts] for f in bm.faces]
        rim = [[(p.co.x, p.co.y) for p in e.verts] for e in bm.edges if e.is_boundary]
        bm.free()
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        cache = {}

        def vert(q, k):
            key = (round(q[0], 5), round(q[1], 5), k)
            if key not in cache:
                cache[key] = bm.verts.new(to3d(q[0], q[1], k))
            return cache[key]

        def face(corners):
            f = bm.faces.new([vert(q, k) for q, k in corners])
            for loop, (q, _) in zip(f.loops, corners):
                loop[uv].uv = q
            return f
        centre = to3d(sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly))
        for tri in flat:
            f = face([(q, 1.0) for q in tri])
            f.normal_update()
            if f.normal.dot(centre) > 0:
                f.normal_flip()
            f = face([(q, 1.012) for q in tri])
            f.normal_update()
            if f.normal.dot(centre) < 0:
                f.normal_flip()
        for a, b in rim:
            face([(a, 1.0), (b, 1.0), (b, 1.012), (a, 1.012)])
        add(f"Shard{i + 1}", bm, face_png)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n, tile = 160, 20  # one tile is 4:1, so the marks keep their shape
    prof = [(1, .02), (.925, .02), (.925, -.02), (1, -.02)]  # (radius, height)
    band = [((0, 1), (0, 1)), ((1, 2), (.02, .45)), ((2, 3), (1, 0)), ((3, 0), (.02, .45))]
    ringv = [[bm.verts.new((math.cos(TAU * k / n) * r * 10, math.sin(TAU * k / n) * r * 10, z * 10)) for r, z in prof] for k in range(n)]
    for k in range(n):
        for (i, j), (va, vb) in band:
            f = bm.faces.new([ringv[k][i], ringv[(k + 1) % n][i], ringv[(k + 1) % n][j], ringv[k][j]])
            for loop, q in zip(f.loops, ((k, va), (k + 1, va), (k + 1, vb), (k, vb))):
                loop[uv].uv = (q[0] / n * tile, q[1])
            f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    add("Ring", bm, ring_png)
    bm = bmesh.new()  # one water bead, wrapped in bead_skin
    uv = bm.loops.layers.uv.new("UVMap")
    n, m = 20, 12
    grid = [[bm.verts.new((math.cos(TAU * k / n) * math.sin(math.pi * j / m), math.sin(TAU * k / n) * math.sin(math.pi * j / m), math.cos(math.pi * j / m)))
             for k in range(n)] for j in range(m + 1)]
    for j in range(m):
        for k in range(n):
            q = [(j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1)]
            if j == 0:
                q = q[:3]
            if j == m - 1:
                q = [q[0], q[1], q[3]]
            f = bm.faces.new([grid[a][b % n] for a, b in q])
            f.smooth = True
            for loop, (a, b) in zip(f.loops, q):
                loop[uv].uv = (b / n, 1 - a / m)
    bmesh.ops.remove_doubles(bm, verts=grid[0] + grid[m], dist=1e-4)
    add("Bead", bm, os.path.join(os.path.dirname(ring_png), os.path.basename(ring_png).replace("Ring", "Bead")))
    add("Island", island(), os.path.join(os.path.dirname(ring_png), os.path.basename(ring_png).replace("Ring", "Rock")))
    path = os.path.join(R.FILES_DIR, collection + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for o in col.objects:
        print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [round(v, 1) for v in o.dimensions])
