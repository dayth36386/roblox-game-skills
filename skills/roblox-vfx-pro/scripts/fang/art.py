"""Hard-edged brush strokes for the close-combat skill Fangrush: white paint, a coloured rim, a soft glow behind it.
blender -b --factory-startup -P art.py -- OUT_FOLDER      writes _sheet.png and upload/FangKit.glb (8 pictures, no models)"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
import bpy
from vfx_kit import Tools
A = sys.argv[sys.argv.index("--") + 1:]; R = Tools(A[0]); ONLY = A[1].split(",") if len(A) > 1 else None      # e.g. Burst,Rush draws just these
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
CYAN, DEEP, PINK = (hexc("5CE4FF"), hexc("1B6CE0")), (hexc("3F9BE8"), hexc("123A86")), (hexc("FF6BD6"), hexc("C01E9A"))
noise = {s: R.tex_noise(512, s, 4, s) for s in (3, 6, 14)}
def rough(x, y, s, k): return R.tex_sample(noise[s], x * .5 + .5 + k * .37, y * .5 + .5 + k * .71) - .5

def stroke(field, x, y, p, q, w, bow=0, fat=.35, torn=.35, k=0):
    """one pull of the brush from p to q: pointed at both ends, fattest at `fat`, its edge torn along the way. Inside is > 0."""
    n = x.shape[0]; m = abs(bow) + w * (1 + 1.2 * torn) + .2                                    # only the part of the picture it touches
    c0, c1 = (int(np.clip((v_ + 1) / 2 * n, 0, n)) for v_ in (min(p[0], q[0]) - m, max(p[0], q[0]) + m)); r0, r1 = (int(np.clip((1 - v_) / 2 * n, 0, n)) for v_ in (max(p[1], q[1]) + m, min(p[1], q[1]) - m))
    if c1 - c0 < 1 or r1 - r0 < 1: return
    whole, field = field, field[r0:r1, c0:c1]; x, y = x[r0:r1, c0:c1], y[r0:r1, c0:c1]
    d = np.subtract(q, p); long = math.hypot(*d) + 1e-9; d = d / long
    s = ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / long; off = (y - p[1]) * d[0] - (x - p[0]) * d[1] - bow * 4 * s * (1 - s)
    c = np.clip(s, 0, 1); shape = (c / fat) ** .7 * (c < fat) + np.clip((1 - c) / (1 - fat), 0, 1) ** .9 * (c >= fat)
    lines = R.tex_sample(noise[14], s * long * .35 + k * .31, off / w * .16 + k * .17) - .5        # bristles run along it
    v = (shape * (1 + torn * 2.2 * lines) - np.abs(off) / w) * w; v = np.where((s < 0) | (s > 1), -np.hypot(np.maximum(np.maximum(-s, s - 1), 0) * long, np.maximum(np.abs(off) - w * .2, 0)), v)
    np.maximum(field, v, out=field)
def paint(v, px, colours=CYAN, rim=.012, glow=.05, body=1.0):
    """field -> picture. px = size of a pixel, for clean edges"""
    a = R.tex_edge(v, 0, px * 1.2); core = R.tex_edge(v, rim, rim * .5)
    halo = np.exp(np.clip(v, -9, 0) / glow) * .42
    rgb = colours[0] * (1 - core[..., None]) + np.ones(3) * core[..., None]
    rgb = colours[1] * (1 - a[..., None]) + rgb * a[..., None]
    return np.dstack([rgb, np.clip(np.maximum(a * body, halo), 0, 1)])
def half(im): n = im.shape[0] // 2; pre = im.copy(); pre[..., :3] *= im[..., 3:]; o = pre.reshape(n, 2, n, 2, 4).mean((1, 3)); o[..., :3] /= np.maximum(o[..., 3:], 1e-4); return o
def big(n): return R.tex_coords(n * 2) + (1 / n,)
def frame_edge(x, y, at=.96): return R.tex_edge(at - np.maximum(np.abs(x), np.abs(y)), .02, .02)

def burst(t, n):                                                                       # a blow: splashes shoot out of the point, hollow out and tear off
    x, y, px = big(n); rng = np.random.default_rng(4); v = np.full(x.shape, -9.); go = 1 - (1 - t) ** 3
    for i in range(17):
        a = i / 17 * 2 * math.pi + rng.uniform(-.17, .17); L = rng.uniform(.42, .86) * (1 if i % 3 else 1.08); w = rng.uniform(.06, .135)
        r0, r1 = .02 + (L * .84) * go ** 1.6, .12 + (L - .12) * min(go * 1.5 + .12, 1)
        if r1 - r0 < .03: r0 = r1 - .03
        thin = 1 - .62 * t ** 1.3; e = np.array([math.cos(a), math.sin(a)]); s = np.array([-e[1], e[0]])
        stroke(v, x, y, e * r0, e * r1 + s * rng.uniform(-.07, .07), w * (thin * 1.05 + .06) * (.5 + r1), rng.uniform(-.05, .05), .62, .5, i)
        if i % 2: b = a + rng.uniform(-.1, .1); e = np.array([math.cos(b), math.sin(b)]); stroke(v, x, y, e * (r1 + .02), e * min(r1 + .09 * (1 + t), .93), .018 * thin + .002, 0, .5, .2, i)
    heart = .20 * (1 - np.clip(t / .3, 0, 1)) - np.hypot(x, y) + rough(x, y, 6, 1) * .12
    if t < .3: np.maximum(v, heart, out=v)
    v = v - .055 * np.clip((t - .5) / .5, 0, 1) ** 1.5 * (.75 + 1.3 * rough(x, y, 14, 2))
    im = paint(v, px, rim=.02, glow=.04); im[..., 3] *= frame_edge(x, y); return half(im)
def rush(n):                                                                           # speed: long level strokes, blue ones and a few dark slivers between the white
    x, y, px = big(n); rng = np.random.default_rng(8); white, blue, dark = (np.full(x.shape, -9.) for _ in range(3))
    for i in range(30):
        yy = np.clip(rng.normal(0, .36), -.84, .84); L = rng.uniform(.5, 1.5) * (1.15 - abs(yy) * .7); x0 = rng.uniform(-.94, .94 - L)
        kind = (white, white, blue, dark, blue)[i % 5]; w = rng.uniform(.012, .06) * (1.2 - abs(yy)) * (1.3 if kind is white else 1)
        stroke(kind, x, y, (x0, yy), (x0 + L, yy + rng.uniform(-.02, .02)), w, rng.uniform(-.015, .015), rng.uniform(.55, .85), .8, i)
    a, b, c = paint(blue, px, DEEP, .03, .03), paint(white, px, CYAN, .010, .035), R.tex_edge(dark, 0, px * 1.5)
    k = c[..., None] * .8; rgb = a[..., :3] * (1 - k) + hexc("071226") * k; al = np.maximum(a[..., 3] * .8, c * .8)
    m = b[..., 3:]; rgb = rgb * (1 - m) + b[..., :3] * m; al = np.maximum(al, b[..., 3]); return half(np.dstack([rgb, al * R.tex_edge(.985 - np.abs(x), .01, .01) * R.tex_edge(.96 - np.abs(y), .02, .02)]))
def claw(t, n):                                                                        # thin loops the hand leaves in the air; 4 pictures
    x, y, px = big(n); k = int(round(t * 3)); rng = np.random.default_rng(30 + k); v = np.full(x.shape, -9.)
    for i in range(4):
        tilt, cx = rng.uniform(-.35, .35), rng.uniform(-.4, .4); c, s = math.cos(tilt), math.sin(tilt); u, w = (x - cx) * c + y * s, -(x - cx) * s + y * c
        rx, ry = rng.uniform(.08, .22), rng.uniform(.5, .76); a = np.arctan2(w / ry, u / rx) / (2 * math.pi) + .5; cut = rng.uniform(0, 1); s1 = (a + cut) % 1; long = rng.uniform(.5, .8)
        r = np.hypot(u / rx, w / ry); g = np.hypot(u / rx ** 2, w / ry ** 2) / np.maximum(r, 1e-6); dist = np.abs(r - 1) / np.maximum(g, 1e-6)
        width = .022 * np.clip(np.sin(np.pi * np.clip(s1 / long, 0, 1)), 0, 1) ** .7; np.maximum(v, np.where(s1 < long, width - dist, -9), out=v)
    im = paint(v, px, CYAN, .007, .03); im[..., 3] *= frame_edge(x, y); return half(im)
def crest(n):                                                                          # the slam from above: dark ring, splinters inside, tongues of light outside
    x, y, px = big(n); rng = np.random.default_rng(12); r = np.hypot(x, y); a = np.arctan2(y, x); v, ins = np.full(x.shape, -9.), np.full(x.shape, -9.)
    for i in range(38):
        b = i / 38 * 2 * math.pi + rng.uniform(-.06, .06); e = np.array([math.cos(b), math.sin(b)]); s = np.array([-e[1], e[0]]); L = rng.uniform(.70, .93)
        stroke(v, x, y, e * .55, e * L + s * rng.uniform(-.06, .06), rng.uniform(.04, .085), rng.uniform(-.03, .03), .25, .5, i)
    for i in range(46):
        b = rng.uniform(0, 2 * math.pi); e = np.array([math.cos(b), math.sin(b)]); q = rng.uniform(.04, .3); stroke(ins, x, y, e * q, e * min(q + rng.uniform(.1, .3), .52), rng.uniform(.008, .03), 0, .7, .3, i)
    o, q = paint(v, px, CYAN, .022, .05), paint(ins, px, CYAN, .008, .03)
    disc = R.tex_edge(.55 - r, 0, .01); rgb = hexc("BFEFFF") * disc[..., None] * .9 + hexc("2E86D8") * (1 - disc[..., None]); al = disc * (.30 + .35 * np.exp(-((r - .5) / .06) ** 2))
    for im in (q, o): m = im[..., 3:] * np.where((im is q), 1., R.tex_edge(r, .53, .012))[..., None]; rgb = rgb * (1 - m) + im[..., :3] * m; al = np.maximum(al, m[..., 0])
    for at, w, h, g in ((.555, .017, "0B1E44", .95), (.50, .006, "1B4C92", .7)): m = (R.tex_edge(w - np.abs(r - at + rough(np.cos(a), np.sin(a), 6, 3) * .006), 0, px * 2) * g)[..., None]; rgb = rgb * (1 - m) + hexc(h) * m; al = np.maximum(al, m[..., 0])
    return half(np.dstack([rgb, al * R.tex_edge(.97 - r, .02, .02)]))
def bolt_line(x, y, pts, w):                                                           # a jagged closed or open line
    d = np.full(x.shape, 9.)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-9), 0, 1); np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)), out=d)
    return w - d
def scrap(t, n):                                                                       # a torn piece of the air with a live edge; 4 pictures
    x, y, px = big(n); k = int(round(t * 3)); rng = np.random.default_rng(50 + k); P = []; m = (4, 5, 4, 6)[k]
    for i in range(m * 2):
        b = i / (m * 2) * 2 * math.pi + rng.uniform(-.34, .34); r = (rng.uniform(.52, .88) if i % 2 == 0 else rng.uniform(.34, .56)); P.append((math.cos(b) * r * .85, math.sin(b) * r))
    P.append(P[0]); Q = []
    for p, q in zip(P[:-1], P[1:]): Q += [p, ((p[0] + q[0]) / 2 + rng.uniform(-.05, .05), (p[1] + q[1]) / 2 + rng.uniform(-.05, .05))]
    Q.append(Q[0]); inside = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(Q[:-1], Q[1:]): hit = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax); inside ^= hit
    line = paint(bolt_line(x, y, Q, .030 + .03 * (rough(x, y, 14, k) + .1)), px, CYAN, .008, .05); fill = inside * (.34 + .5 * np.clip(rough(x, y, 6, k + 4), -.3, .5)); g = line[..., 3:]
    return half(np.dstack([hexc("2F9BE6") * (1 - g) + line[..., :3] * g, np.maximum(fill, line[..., 3]) * frame_edge(x, y)]))
def weave(n):                                                                          # walls of the tunnel: ropes of light that cross and split. Tiles from left to right
    x, y, px = big(n); u = x * .5 + .5; v = np.full(x.shape, -9.); rng = np.random.default_rng(21); per = lambda f, p: np.sin(2 * math.pi * (f * u + p))
    big_, small = R.tex_noise(n * 2, 5, 5, 61), R.tex_noise(n * 2, 13, 4, 62)
    for i in range(9):
        f = int(rng.integers(1, 3)); path = rng.uniform(-.62, .62) + rng.uniform(.10, .26) * per(f, rng.random()) + .07 * per(f + 2, rng.random()) + .16 * (big_ - .5) * (1 if i % 2 else -1); w = rng.uniform(.008, .026)
        np.maximum(v, w * (.55 + 1.3 * small) - np.abs(y - path) * .8, out=v)
    vein = .016 - np.abs(big_ - .5) * .16; vein = vein - .05 * np.clip((np.abs(y) - .3) / .4, 0, 1) ** 1.5; im = paint(np.maximum(v, vein * .55), px, CYAN, .010, .055)
    mist = np.clip(small * 1.3 - .45, 0, 1) * .5; g = im[..., 3:]; im = np.dstack([hexc("1C7FD6") * (1 - g) + im[..., :3] * g, np.maximum(im[..., 3], mist)]); im[..., 3] *= R.tex_edge(.93 - np.abs(y) + rough(x * 0 + per(2, .1), y, 6, 2) * .1, .05, .06); return half(im)
def veil(t, n):                                                                        # wide pale sweeps of air behind the blows; 4 pictures
    x, y, px = big(n); k = int(round(t * 3)); rng = np.random.default_rng(70 + k); r = np.hypot(x, y); a = (np.arctan2(y, x) / (2 * math.pi) + rng.random()) % 1; v = np.full(x.shape, -9.)
    for i in range(3):
        rr, w, s0, L = rng.uniform(.42, .84), rng.uniform(.03, .10), rng.uniform(0, .5), rng.uniform(.25, .48); s = np.clip((a - s0) / L, 0, 1); on = (a > s0) & (a < s0 + L)
        lines = R.tex_sample(noise[14], a * .8, r * 2.6 + i) - .5; np.maximum(v, np.where(on, w * np.sin(np.pi * s ** 1.6) ** .8 * (1 + 1.1 * lines) - np.abs(r - rr), -9), out=v)
    al = R.tex_edge(v, 0, px * 1.5) * np.clip(.55 + 6 * v, 0, .95); return half(np.dstack([np.broadcast_to(hexc("DDF0FF"), x.shape + (3,)), al * frame_edge(x, y)]))
def spear(t, n):                                                                       # the hand itself: a flame with claws, pink round white; 4 pictures
    x, y, px = big(n); k = int(round(t * 3)); rng = np.random.default_rng(90 + k); v = np.full(x.shape, -9.)
    stroke(v, x, y, (-.80, rng.uniform(-.04, .04)), (.90, 0), .20, rng.uniform(-.04, .04), .38, .45, k)
    for i in range(9):
        s = 1 if i % 2 else -1; x0 = rng.uniform(-.8, .1); L = rng.uniform(.45, .85); stroke(v, x, y, (x0, s * rng.uniform(0, .10)), (min(x0 + L, .86), s * rng.uniform(.08, .36)), rng.uniform(.03, .07), s * rng.uniform(-.08, .02), .4, .5, i + 7 * k)
        if i < 5: p = (rng.uniform(-.8, .3), s * rng.uniform(.25, .5)); stroke(v, x, y, p, (p[0] + rng.uniform(.1, .3), p[1] * 1.05), .016, 0, .5, .2, i)
    im = paint(v, px, PINK, .035, .06); im[..., 3] *= frame_edge(x, y); return half(im)

JOBS = {"Burst": (burst, 4), "Rush": (rush, 0), "Crest": (crest, 0), "Weave": (weave, 0), "Claw": (claw, 2), "Scrap": (scrap, 2), "Veil": (veil, 2), "Spear": (spear, 2)}
for name, (fn, grid) in JOBS.items():
    if ONLY and name not in ONLY: continue
    R.draw_flipbook("Fang_" + name, fn, grid, 24) if grid else R.draw_texture("Fang_" + name, fn, 1024)
files = [f"{R.FILES_DIR}/vfx/Fang_{n}{'.flipbook' if g else ''}.png" for n, (_, g) in JOBS.items()]
if not ONLY or "pack" in ONLY:
    col = bpy.data.collections.new("Fang"); bpy.context.scene.collection.children.link(col)
    R.sheet(files, cols=4, tile=480, bg=(28, 44, 84)); R.pack("FangKit", "Fang", images=files)
