"""The white, drawn things: the burst of the awakening, two clouds, the floating scarf of cloud. Writes <Name>.png and Shapes.blend.
blender -b --factory-startup -P shapes.py -- OUT_FOLDER [draft]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cel import *
OUT = os.path.abspath(os.path.expanduser(sys.argv[sys.argv.index("--") + 1])); DRAFT = "draft" in sys.argv
clear(); cycles(12 if DRAFT else 32, (.05, .07, .16, 1)); fine = 1.8 if DRAFT else 1
rng = np.random.default_rng(5)

def tongue(root, way, long, thick, hook, turn, n=9):
    """a flame drawn with one stroke: swells, narrows, hooks over at the tip"""
    way = np.array(unit(way)); side = np.array(unit(np.cross(way, (0, 0, 1)) + 1e-6)) * np.cos(turn) + np.array((0, 0, 1)) * np.sin(turn); pts, r = [np.array(root, float)], []
    for i in range(n):
        u = i / (n - 1); r.append(thick * (1 + .35 * np.sin(u * np.pi * .9)) * (1 - u ** 1.7) + .008)
        a = hook * u ** 2.2; pts.append(pts[-1] + (way * np.cos(a) + side * np.sin(a)) * long / n)
    return pts[:n], r
def swirl(P, N, c, r, turns=1.35, wide=.02):
    """distance to a spiral drawn on the lump around c, seen from outside"""
    d = P - np.array(c); out = np.array(unit(c if np.linalg.norm(c) > .05 else (0, -1, 0)))
    e1 = np.array(unit(np.cross(out, (0, 0, 1)) + 1e-6)); e2 = np.cross(out, e1); x, y, z = d @ e1, d @ e2, d @ out
    q = np.hypot(x, y); a = (np.arctan2(y, x) / (2 * np.pi)) % 1; best = np.ones(len(P))
    for k in range(3):
        u = (k + a) / turns; best = np.where((u < 1) & (z > r * .25), np.minimum(best, np.abs(q - r * .66 * u) + np.maximum(u - .85, 0) * .1), best)
    return np.clip((wide - best) / (wide * .5), 0, 1)
def white(o, name, warm=None, lines=None):
    M = Paint(name); key = M.dot((-.45, -.55, .75)); occ, wide = M.ao(.12), M.ao(.6)
    wob = M.val("ADD", key, M.val("MULTIPLY", M.val("SUBTRACT", M.noise(2.6), .5), .35))      # the edge of the shadow is drawn by hand
    c = M.over("7F78C8", "BDB8EC", M.step(wob, -.52)); c = M.over(c, "DEDCFA", M.step(wob, -.18)); c = M.over(c, "FFFFFF", M.step(wob, .10))
    c = M.over(c, "A9A2E2", M.no(M.step(wide, .36, .02)))
    if warm: c = M.over(c, warm[0], M.mul(M.no(M.step(M.z, warm[1], .02)), M.step(wob, -.18)))
    c = M.over(c, "4A3F8F", M.no(M.step(occ, .36, .03)))
    if lines is not None: mask(o, "ink", lines); c = M.over(c, "6F66BE", M.step(M.mask("ink"), .5, .2))
    M.done(c, o)
made = []
def finish(o, tris, size, views):
    for q in made: q[0].hide_render = True                                                   # or they throw shadows on this one
    low = light(o, o.name[1:], tris, os.path.join(OUT, o.name[1:] + ".png"), size // (2 if DRAFT else 1)); o.hide_render = True
    keep = low.data.materials[0]; low.data.materials[0] = look(low, os.path.join(OUT, low.name + ".png"), "L" + low.name)
    for q in made: q[0].hide_render = True
    for k, (w, aim) in enumerate(views): shoot(os.path.join(OUT, f"_{low.name}_{k}.png"), w, aim, (700, 620))
    low.data.materials[0] = keep; made.append((low,)); bpy.data.objects.remove(o)

# ---------- the burst: a crown of flames that bends outward
F = Field((-1.75, -1.75, -.12), (1.75, 1.75, 2.75), .0175 * fine); body = F.ball((0, 0, .10), .60, (1.15, 1.15, .95))
for ring, (n, lean, long, thick, base) in enumerate(((4, .16, 2.25, .235, .20), (7, .42, 2.00, .200, .44), (11, .78, 1.45, .150, .60), (15, 1.22, .85, .100, .70))):
    for i in range(n):
        a = (i + .5 * (ring % 2) + rng.uniform(-.18, .18)) / n * 2 * np.pi; tilt = lean * rng.uniform(.82, 1.15); d = np.array((np.cos(a), np.sin(a), 0))
        pts, r = tongue(d * base + np.array((0, 0, .08)), d * np.sin(tilt) + np.array((0, 0, np.cos(tilt))), long * rng.uniform(.78, 1.12), thick * rng.uniform(.85, 1.1), rng.choice((-1, 1)) * rng.uniform(.25, 1.0), rng.uniform(-.4, .4))
        k = rng.integers(3, 6); q, w = tongue(pts[k], np.array(pts[k + 1]) - pts[k] + d * .10 + rng.uniform(-.05, .05, 3), long * .42, thick * .50, rng.choice((-1, 1)) * .8, 0, 6)
        body = join(body, F.rope(q, w, .03), .04)      # every flame splits once
        body = join(body, F.rope(pts, r, .05), .06)
body = np.maximum(body, -F.Z)
o = F.mesh("_Burst", body, 2); white(o, "Burst"); finish(o, 13000, 1024, [((0, -7.4, 1.2), (0, 0, 1.1)), ((4.2, -4.4, 4.2), (0, 0, .9))])

# ---------- clouds
for name, seed, s, n in (("CloudA", 3, (1.45, .80, .62), 26), ("CloudB", 8, (1.05, .85, .85), 22)):
    g = np.random.default_rng(seed); F = Field((-1.95, -1.35, -1.15), (1.95, 1.35, 1.45), .0165 * fine); body = F.ball((0, 0, 0), .62, s); balls = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.39996 + g.uniform(-.3, .3); q = np.sqrt(1 - z * z); r = g.uniform(.20, .44) * (1.12 if z > 0 else .85)
        c = np.array((np.cos(a) * q * s[0], np.sin(a) * q * s[1], z * s[2])) * .72; c[2] = max(c[2], -.42); balls.append((c, r)); body = join(body, F.ball(c, r), .035)
    o = F.mesh("_" + name, body, 2); P = points(o); ink = np.zeros(len(P))
    for c, r in sorted(balls, key=lambda b: -b[1])[:9]: ink = np.maximum(ink, swirl(P, None, c, r))
    white(o, name, None, ink); finish(o, 9000, 1024, [((-2.0, -6.0, 1.2), (0, 0, .05)), ((5.0, 3.4, .4), (0, 0, .05))])

# ---------- the scarf: behind the neck, over both shoulders, both ends rise and curl
F = Field((-2.1, -.95, -.45), (2.1, 1.35, 2.75), .017 * fine); body = None
def curl(sx, tall, out, n=13):
    pts, r = [np.array((sx * .92, .12, .10))], [.25]
    for i in range(1, n):
        u = i / (n - 1); a = u * 2.9; pts.append(np.array((sx * (.92 + out * np.sin(u * 2.4) * .8), .12 + .30 * np.sin(u * 3), .10 + tall * u)) + np.array((sx * .20 * np.sin(a * 2.2), 0, 0))); r.append(.29 * (1 - u ** 1.8) * (1 + .34 * np.sin(u * 17)) + .010)
    c = pts[-1]
    for k in range(1, 9):
        a = k / 8 * 4.6; q = .26 * (1 - k / 11); pts.append(c + np.array((sx * (.26 - q * np.cos(a)), 0, q * np.sin(a)))); r.append(.055 * (1 - k / 9) + .010)
    return pts, r
neck = [np.array((x, .12 + .46 * (1 - (x / .92) ** 2), .10 + .10 * np.cos(x * 9))) for x in np.linspace(-.92, .92, 11)]
body = F.rope(neck, [.25 + .05 * np.sin(i * 2.3) for i in range(11)], .06)
for p, r in (curl(-1, 1.75, .55), curl(1, 2.05, .42)): body = join(body, F.rope(p, r, .05), .05)
for i in range(14): x = rng.uniform(-1, 1); body = join(body, F.ball((x * .95, .15 + .45 * (1 - x * x) + rng.uniform(-.08, .12), .12 + rng.uniform(-.05, .22)), rng.uniform(.15, .30)), .03)
for q, r in (((-1.62, .3, 1.35), .13), ((1.55, .35, 1.75), .11), ((-.62, .5, 1.02), .09), ((1.75, .2, .75), .08)): body = np.minimum(body, F.rope([np.array(q), np.array(q) + (.05, 0, .16), np.array(q) + (.16, 0, .30)], [r, r * .7, .012], .03))
o = F.mesh("_Scarf", body, 2); white(o, "Scarf"); finish(o, 9000, 1024, [((0, -7.4, 1.4), (0, 0, 1.0)), ((4.0, 5.6, 1.8), (0, 0, 1.0))])
for (q,) in made: q.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Shapes.blend")); print("done", round(time.time() - T0, 1), "s")
