"""The black things of Abyss Torrent, sculpted and painted: Core (a ball of spiked fluid), Rope (one length of the beam, repeats),
Maw (its front), Thorns (what the ground throws up), Tendril (creeps out of the shadow). Writes <Name>.png and <Name>.blend.
blender -b --factory-startup -P shapes.py -- OUT_FOLDER NAME [draft]        one name per run, so several can run side by side
The beam points to -Y here, which is -Z (forward) in Roblox."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "joyquake"))
from cel import *
A = sys.argv[sys.argv.index("--") + 1:]; OUT = os.path.abspath(os.path.expanduser(A[0])); WHAT = A[1]; DRAFT = "draft" in A
clear(); cycles(12 if DRAFT else 40, (0, 0, 0, 1)); fine = 1.7 if DRAFT else 1.2
rng = np.random.default_rng(23); TAU = 2 * np.pi; PERIOD = 4.0

def ink(o, heat=None, gap=.22, glow=1.0, veins=False):
    """wet black: a violet sheen, two hard glints, light that leaks out of the gaps, and heat (0..1 per point) painted on top"""
    M = Paint(o.name); N = M.N
    key, side, low = M.dot((-.45, -.55, .72)), M.dot((.80, -.10, .35)), M.dot((.1, .2, -1))
    occ = M.ao(gap); edge = M.geo.outputs["Pointiness"]; n = M.val("SUBTRACT", M.noise(5.5), .5)
    k = M.val("ADD", key, M.mul(n, .25))
    c = M.over("030106", "0E0520", M.step(k, .40, .45)); c = M.over(c, "2A0D5C", M.mul(M.step(k, .80, .20), .85))
    c = M.over(c, "1E083E", M.mul(M.step(side, .62, .32), .7)); c = M.over(c, "38072E", M.mul(M.step(low, .60, .4), .5))
    c = M.over(c, "6B2BE0", M.mul(M.step(edge, .60, .05), .55))                          # ridges catch the light
    c = M.over(c, "C9A0FF", M.step(key, .955, .02)); c = M.over(c, "FFFFFF", M.step(key, .988, .006))
    c = M.over(c, "9A5BFF", M.mul(M.step(side, .965, .02), .8))
    deep = M.no(occ)
    c = M.over(c, "5A12C8", M.mul(M.step(deep, .52 / glow, .16), 1)); c = M.over(c, "D63BFF", M.step(deep, .70 / glow, .10)); c = M.over(c, "FFD9FF", M.step(deep, .86 / glow, .06))
    if heat is not None:
        mask(o, "ink", heat); h = M.mul(M.mask("ink"), M.val("ADD", .62 if veins else 1.0, M.mul(M.step(M.noise(3.4, (1, .55, 1)), .58, .10), .38 if veins else 0.0)))
        c = M.over(c, "6A18E0", M.step(h, .30, .20)); c = M.over(c, "E24BFF", M.step(h, .58, .14)); c = M.over(c, "FFF2FF", M.step(h, .82, .10))
    M.done(c, o)
def finish(o, name, tris, size, views):
    low = light(o, name, tris, os.path.join(OUT, name + ".png"), size // (2 if DRAFT else 1), cage=.05); bpy.data.objects.remove(o)
    keep = low.data.materials[0]; low.data.materials[0] = look(low, os.path.join(OUT, name + ".png"), "L" + name)
    next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.10, .05, .16, 1)
    for i, (w, aim) in enumerate(views): shoot(os.path.join(OUT, f"_{name}_{i}.png"), w, aim, (760, 620))
    low.data.materials[0] = keep; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend")); print("done", name, round(time.time() - T0, 1), "s")
def horn(root, way, bend, long, thick, n=9, power=1.25):
    n = n * 2 - 1                                                                         # enough steps that no rings show
    """a thorn: starts thick, leans over towards bend, ends in a needle"""
    p, w, b = np.array(root, float), np.array(unit(way)), np.array(bend, float); pts, r = [p], []
    for i in range(n):
        u = i / (n - 1); r.append(thick * (1 - u) ** power + .006); d = w + b * u ** 1.4; p = p + d / np.linalg.norm(d) * long / (n - 1); pts.append(p)
    return pts[:n], r

if WHAT == "Core":
    F = Field((-1.6,) * 3, (1.6,) * 3, .021 * fine); body = F.ball((0, 0, 0), .70); n = 58
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.39996; q = np.sqrt(1 - z * z); d = np.array((np.cos(a) * q, np.sin(a) * q, z)) + rng.normal(0, .07, 3); d /= np.linalg.norm(d)
        far = rng.choice((1.06, 1.18, 1.42), p=(.45, .35, .2)); side = np.cross(d, rng.normal(0, 1, 3)); pts, r = horn(d * .56, d, side * .35, far - .56, .19, 7, .95)
        body = join(body, F.rope(pts, r, .02), .20)
    o = F.mesh("_Core", body, 2); P = points(o); R = np.linalg.norm(P, axis=1)
    ink(o, np.clip((.80 - R) / .13, 0, 1) ** 1.3, .20); finish(o, "Core", 9000, 1024, [((-2.4, -5.2, 1.6), (0, 0, 0))])

if WHAT == "Rope":
    F = Field((-1.55, -2.15, -1.55), (1.55, 2.15, 1.55), .023 * fine); Y = F.Y / PERIOD * TAU
    wob = lambda s, a: a * np.sin(Y + s) + a * .6 * np.sin(2 * Y + s * 2.3); cx, cz = wob(.4, .06), wob(2.9, .06)
    body = np.hypot(F.X - cx, F.Z - cz) - (.46 + .05 * np.sin(2 * Y + 1))
    for i, (turn, rad, thick, ph) in enumerate(((1, .62, .22, 0), (1, .60, .19, 2.1), (1, .64, .20, 4.2), (2, .74, .115, 1.0), (2, .76, .10, 4.1), (-1, .80, .085, .6), (-1, .82, .075, 3.4), (3, .70, .07, 2.6))):
        th = turn * Y + ph + .35 * np.sin(Y + i); R = rad + .10 * np.sin(2 * Y + i * 1.7); t = thick * (1 + .38 * np.sin(Y * (1 + i % 3) + i * 2.1))
        d = (np.hypot(F.X - R * np.cos(th), F.Z - R * np.sin(th)) - t) / np.sqrt(1 + (turn * TAU / PERIOD * rad) ** 2) * 1.12; body = join(body, d, .07)
    for i in range(30):                                                                   # barbs that lie back along the beam
        y, a = rng.uniform(-2, 2), i * 2.39996; d = np.array((np.cos(a), 0, np.sin(a))); pts, r = horn(d * .60 + np.array((0, y, 0)), d * .75 + np.array((0, .75, 0)), np.array((0, .9, 0)) - d * .35, rng.uniform(.55, 1.05), rng.uniform(.10, .16), 8)
        for s in (-PERIOD, 0, PERIOD):
            q = [p + np.array((0, s, 0)) for p in pts]
            if q[-1][1] > -2.3 and q[0][1] < 2.3: body = join(body, F.rope(q, r, .02), .09)
    body = np.maximum(body, np.abs(F.Y) - 2.03)
    o = F.mesh("_Rope", body, 2); P = points(o); R = np.hypot(P[:, 0], P[:, 2]); ink(o, np.where(np.abs(P[:, 1]) < 2.0, np.clip((.64 - R) / .16, 0, 1), .5), .24, veins=True)
    finish(o, "Rope", 8000, 1024, [((-5.6, -3.4, 2.2), (0, 0, 0)), ((-5.4, 3.6, 1.0), (0, 0, 0))])

if WHAT == "Maw":
    F = Field((-1.95, -2.35, -1.95), (1.95, 3.1, 1.95), .027 * fine); body = F.ball((0, .45, 0), .80, (1, 1.15, 1)); body = np.maximum(body, -F.ball((0, -.75, 0), .78, (.80, 1.1, .80)))
    for i in range(7):                                                                    # claws: out, forward, and in again
        a = (i + .5) / 7 * TAU + rng.uniform(-.12, .12); d = np.array((np.cos(a), 0, np.sin(a))); s = rng.uniform(.88, 1.14)
        pts = [d * rr + np.array((0, y * s, 0)) + np.cross(d, (0, 1, 0)) * tw for y, rr, tw in ((.55, .62, 0), (.15, .92, .04), (-.35, 1.10, .10), (-.85, 1.10, .18), (-1.30, .92, .26), (-1.68, .64, .32), (-1.95, .34, .34))]
        body = join(body, F.rope(pts, [.30, .30, .27, .22, .155, .085, .010], .04), .10)
        q, w = horn(pts[2], d + np.array((0, .5, 0)), np.array((0, 1.0, 0)), .75, .13, 7); body = join(body, F.rope(q, w, .02), .08)
    for i in range(20):                                                                   # and a mane that streams back
        a = i * 2.39996; d = np.array((np.cos(a), 0, np.sin(a))); q, w = horn(d * .55 + np.array((0, .6 + .4 * (i % 3), 0)), d * .9 + np.array((0, .7, 0)), np.array((0, 1.6, 0)) - d * .7, rng.uniform(1.3, 2.2), rng.uniform(.13, .22), 10); body = join(body, F.rope(q, w, .03), .10)
    o = F.mesh("_Maw", body, 2); P = points(o); R = np.hypot(P[:, 0], P[:, 2]); throat = np.clip((.86 - np.sqrt(P[:, 0] ** 2 + P[:, 2] ** 2 + ((P[:, 1] + .75) / 1.1) ** 2)) / .16 + .15, 0, 1) * (P[:, 1] > -.6)
    ink(o, throat, .30); finish(o, "Maw", 12000, 1024, [((-3.6, -6.2, 1.8), (0, .2, 0)), ((-7.0, 1.2, 1.4), (0, .3, 0))])

if WHAT == "Thorns":
    F = Field((-1.75, -1.75, -.12), (1.75, 1.75, 2.75), .0185 * fine); body = F.ball((0, 0, -.12), .55, (1.35, 1.35, .75))
    for ring, (n, lean, long, thick, base) in enumerate(((3, .12, 2.55, .215, .14), (6, .40, 2.05, .185, .38), (9, .80, 1.50, .145, .58), (13, 1.20, .95, .100, .70))):
        for i in range(n):
            a = (i + .5 * (ring % 2) + rng.uniform(-.25, .25)) / n * TAU; d = np.array((np.cos(a), np.sin(a), 0)); t = lean * rng.uniform(.75, 1.2)
            pts, r = horn(d * base * .9 + np.array((0, 0, -.05)), d * np.sin(t) + np.array((0, 0, np.cos(t))), d * rng.uniform(-.5, .5) + np.cross(d, (0, 0, 1)) * rng.uniform(-.4, .4), long * rng.uniform(.70, 1.15), thick * rng.uniform(.85, 1.15), 9, .95)
            body = join(body, F.rope(pts, r, .03), .06)
            for k in (6, 10):
                q, w = horn(pts[k], np.array(pts[k + 1]) - pts[k] + rng.normal(0, .16, 3), rng.normal(0, .3, 3), long * .20, r[k] * .55, 3, 1); body = join(body, F.rope(q, w, .02), .04)
    body = np.maximum(body, -F.Z)
    o = F.mesh("_Thorns", body, 1); P = points(o); ink(o, np.clip(1 - P[:, 2] / .34, 0, 1) * np.clip(1.35 - np.hypot(P[:, 0], P[:, 1]), 0, 1) ** .5, .20)
    finish(o, "Thorns", 12000, 1024, [((0, -7.4, 1.4), (0, 0, 1.1)), ((4.2, -4.4, 4.2), (0, 0, .8))])

if WHAT == "Tendril":
    F = Field((-.75, -.95, -.05), (.75, 1.30, 3.1), .0165 * fine); pts, r = [], []
    for i in range(22):
        u = i / 21; a = u * 2.6; pts.append(np.array((.16 * np.sin(u * 7), .55 * np.sin(a * 1.25) * u ** .7 - .35 * u * u, 2.75 * u - .55 * max(u - .75, 0) * 4 * (u - .75) * 4 * .9))); r.append(.235 * (1 - u) ** .75 * (1 + .10 * np.sin(u * 40)) + .008)
    body = F.rope(pts, r, .04)
    for k in range(3):                                                                    # strands wound round it
        q = [pts[i] + r[i] * .92 * np.array((np.cos(i * .55 + k * 2.1), np.sin(i * .55 + k * 2.1), 0)) for i in range(20)]; body = join(body, F.rope(q, [v * .36 + .004 for v in r[:20]], .02), .03)
    for i in range(3, 19, 2):
        a = i * 2.2; d = np.array((np.cos(a), np.sin(a), .5)); q, w = horn(pts[i], d, np.array((0, 0, 1.0)), .26 + r[i], r[i] * .55, 6); body = join(body, F.rope(q, w, .02), .04)
    for i in range(7): a = i / 7 * TAU; q, w = horn((0, 0, .10), (np.cos(a), np.sin(a), .12), (0, 0, -.12), .66, .15, 6); body = join(body, F.rope(q, w, .02), .10)
    body = np.maximum(body, -F.Z)
    o = F.mesh("_Tendril", body, 2); P = points(o); ink(o, np.clip(1 - P[:, 2] / .22, 0, 1) * .8, .12); finish(o, "Tendril", 4500, 512, [((-5.5, -4.5, 2.2), (0, 0, 1.4))])
