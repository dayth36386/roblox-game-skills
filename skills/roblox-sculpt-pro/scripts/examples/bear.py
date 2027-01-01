"""the moss-stone bear. Measures from ref/bear.png (91.3 points = 1 stud). Base body first, then locks of fur, slabs of stone, moss."""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from paintover import *
S = Studio("Bear")
C = S.clay((-3.1, -4.75, -.12), (3.1, 4.75, 6.6), .0215, mirror=True)
rng = np.random.default_rng(5)
# ---- 1. the bare body: everything .25 inside the drawn outline, the fur brings it out
C.add(rope(curve([(0, -1.5, 3.55), (0, -.5, 3.95), (0, .6, 3.75), (0, 1.8, 3.25), (0, 2.9, 2.75)]), [1.45, 1.66, 1.66, 1.56, 1.10], .3), .3, "fur")
C.add(rope(curve([(0, -1.3, 2.75), (0, .3, 2.65), (0, 2.0, 2.45)]), [1.10, 1.12, 1.05], .3), .4, "fur")
C.add(ball((1.05, -1.15, 3.45), 1.28, (.95, 1, 1.15)), .35, "fur"); C.add(ball((.95, 2.45, 2.65), 1.25, (.95, 1.05, 1.12)), .35, "fur")
C.add(rope(curve([(1.25, -1.2, 3.0), (1.38, -1.25, 1.9), (1.40, -1.35, 1.1), (1.40, -1.45, .5)]), [1.10, .86, .66, .60], .2), .25, "fur")
C.add(rope(curve([(1.10, 2.35, 2.7), (1.30, 2.30, 1.8), (1.32, 2.75, 1.0), (1.32, 2.80, .5)]), [1.20, .98, .68, .60], .2), .25, "fur")
C.add(ball((0, 3.45, 3.05), .42, (1, 1, 1.1)), .15, "fur")
for y in (-1.72, 2.50):                                                                    # paws
    C.add(ball((1.40, y, .34), .66, (1.16, 1.15, .70)), .15, "fur")
    for x in (-.50, -.17, .17, .50):
        C.add(ball((1.40 + x, y - .58 - .10 * (abs(x) < .3), .25), .215, (.86, 1.3, 1.05)), .05, "fur")
        C.add(rope(curve([(1.40 + x, y - .78 - .10 * (abs(x) < .3), .33), (1.40 + x * 1.06, y - 1.02 - .10 * (abs(x) < .3), .27), (1.40 + x * 1.08, y - 1.14 - .10 * (abs(x) < .3), .06)]), [.098, .078, .012], .02), .012, "claw")
# head
H = np.array((0, -2.78, 4.02)); h = lambda *p: tuple(H + np.array(p))
C.add(rope(curve([(0, -1.5, 3.85), (0, -2.2, 3.98), h(0, 0, 0)]), [1.35, 1.15, .96]), .3, "fur")
C.add(ball(h(0, -.10, .12), 1.04, (1.08, .95, .86)), .2, "fur"); C.add(ball(h(.60, -.16, -.26), .62, (1, .95, 1)), .2, "fur")
C.add(rope(curve([h(0, -.70, .12), h(0, -1.05, .02), h(0, -1.34, -.02)]), [.46, .385, .315], .05), .12, "tan")                  # muzzle, upper jaw
C.add(rope(curve([h(.20, -.70, -.14), h(.26, -1.00, -.18), h(.17, -1.30, -.17)]), [.32, .27, .20], .05), .08, "tan")
C.add(rope(curve([h(0, -.30, -.86), h(0, -.75, -.93), h(0, -1.02, -.90)]), [.44, .33, .22], .05, (2, 1.35)), .10, "tan")       # lower jaw, open
C.cut(rope(curve([h(0, -.25, -.52), h(0, -.75, -.58), h(0, -1.50, -.62)]), [.26, .285, .36], .05, (0, .78)), .05, "mouth")
C.add(ball(h(0, -.72, -.77), .21, (1.0, 1.6, .42)), .03, "tongue"); C.cut(rope([h(0, -.95, -.67), h(0, -.50, -.66)], [.018, .018]), .03, "tongue")
C.add(ball(h(0, -1.56, .10), .205, (1.40, .78, .86)), .025, "nose"); C.cut([ball(h(.110, -1.72, .06), .056, (1.25, 1, .8))], .02, "mouth")
C.cut(rope([h(0, -1.68, -.08), h(0, -1.60, -.28)], [.014, .014]), .02, "mouth")
def fang(p, way, bend, l, t): C.add(horn(h(*p), way, bend, l, t, 12), .008, "tooth")
fang((.335, -1.05, -.26), (.04, -.10, -1), (-.10, .10, 0), .60, .098); fang((.235, -.98, -.80), (.10, -.10, 1), (-.10, .05, 0), .42, .082)
for x, y, l in ((.10, -1.33, .12), (.20, -1.25, .14), (.36, -.84, .15), (.37, -.70, .13)): fang((x, y, -.33), (0, -.05, -1), (0, .1, 0), l, .042)
for x, y, l in ((.07, -1.16, .11), (.16, -1.11, .12), (.30, -.72, .13), (.32, -.58, .12)): fang((x, y, -.80), (0, -.05, 1), (0, .1, 0), l, .040)
C.add(rope(curve([h(.03, -1.46, -.25), h(.25, -1.28, -.30), h(.42, -.92, -.30), h(.46, -.55, -.48), h(.42, -.52, -.72), h(.30, -.90, -.86), h(.04, -1.18, -.84)], 26), [.045, .055, .060, .06, .055, .05, .04], .02), .03, "lip")
C.cut(ball(h(.42, -.985, .315), .165, (1.25, 1, .74)), .04, "mouth"); C.add(ball(h(.405, -.905, .305), .158, (1.10, 1, .9)), 0, "eye"); C.add(ball(h(.395, -1.040, .310), .040, (.8, .8, 1.4)), 0, "mouth")      # eyes
C.add(rope(curve([h(.10, -1.08, .285), h(.26, -1.10, .395), h(.48, -1.00, .50), h(.72, -.70, .60)]), [.075, .115, .125, .05], .03), .05, "fur")   # angry brow
C.add(rope(curve([h(.25, -1.06, .200), h(.42, -1.04, .175), h(.60, -.88, .27)]), [.030, .045, .028], .02), .03, "fur")
C.add(rope(curve([h(.13, -1.06, .17), h(.18, -1.10, .05)]), [.05, .03]), .04, "tan")
C.add(ball(h(.90, .0, .96), .42, (1, .58, 1)), .06, "fur"); C.cut(ball(h(.92, -.25, .94), .275, (1, .80, 1)), .05, "ear")       # ears
C.add([leaf(h(.82 + .09 * i, -.07, .72 + .02 * i), (.10 * (i - .5), -.12, 1), (0, -1, 0), .26, .075, .05, .02) for i in range(3)], .020, "ear")
# ---- 2. fur
nose = np.array(h(0, -1.25, -.05))
def flow(P):
    head = np.clip((1.75 - np.linalg.norm(P - H - (0, .1, 0), axis=1)) / .40, 0, 1)[:, None]
    away = P - nose; away = away / np.linalg.norm(away, axis=1, keepdims=True); away = away + np.array((0, .35, -.25)); away[:, 0] += .15
    legs = np.clip((2.2 - P[:, 2]) / .8, 0, 1)[:, None]
    body = np.stack([.10 * np.ones(len(P)), np.full(len(P), .55), np.full(len(P), -.95)], 1) * (1 - legs) + np.array((0, .22, -1)) * legs
    return away * head + body * (1 - head)
size = lambda p: float(np.interp(-p[1], [1.7, 2.4], [1, .62]) * np.interp(p[2], [.4, 1.6], [.62, 1]))
face = lambda P: (P[:, 1] < H[1] - .60) & (P[:, 2] < H[2] + .66) & (np.abs(P[:, 0]) < .82) & (P[:, 2] > H[2] - 1.15)                          # the mask of the face stays short
P, N = skin_points(C, lambda P: np.where(P[:, 1] < -1.9, .235, np.where(P[:, 2] < 1.0, .24, .345)), lambda P, N: (P[:, 2] > .46) & ~face(P) & ~((P[:, 1] < -.3) & (P[:, 2] < 1.42) & (P[:, 2] > .78)) & ~((P[:, 1] > -1.4) & (P[:, 1] < 2.3) & (np.abs(P[:, 0]) < 1.5) & (P[:, 2] > 4.3)) & ~((P[:, 2] < .75) & (N[:, 2] < -.3)) & (np.linalg.norm((P - h(.90, -.05, .96)) * (1, 1.2, 1), axis=1) > .50), 2)
chest = lambda P: (np.abs(P[:, 0]) < .72 - .20 * (3.1 - P[:, 2])) & (P[:, 1] < -1.15) & (P[:, 2] < 3.10)
ch = chest(P)
order = lambda P: P[:, 2] - .8 * P[:, 1] * (P[:, 1] < -1.8) - .25 * P[:, 1]
mk = locks(lambda p: 1.16 * size(p), lambda p: .235 * size(p), lambda p: .135 * size(p), lift=.055, curl=.035, sink=.25, wide=.46, tip=.80, vary=.22, keel=.25)
coat(C, P[~ch], N[~ch], flow, mk, "fur", .012, 3, order, .075); coat(C, P[ch], N[ch], lambda P: np.array([(.0, -.05, -1)] * len(P)), mk, "tan", .012, 4, order, .07)
Pf, Nf = skin_points(C, .105, lambda P, N: face(P) & (P[:, 2] > H[2] + .10) & (np.linalg.norm((P - h(.42, -.98, .31)) * (.8, 1, 1.1), axis=1) > .20) & (np.isin(C.tag[tuple(np.clip(((P - C.lo) / C.step + .5).astype(int), 0, np.array(C.d.shape) - 1).T)], [C.names.index("fur")])), 4)
coat(C, Pf, Nf, flow, locks(.34, .066, .032, lift=.03, curl=.02, wide=.46, tip=.8), "fur", .010, 5, order, .08)                                          # short hair between the eyes
say("fur on", len(P) + len(Pf))
# ---- 3. slabs of stone: leaf-shaped, laid like shingles from the rump to the neck, every tail over the next root
def slab(root, way, out, L, W, Th, seed):
    r = np.random.default_rng(seed)
    pts = np.array([(-.45, -.02), (-.92, .22), (-.88, .48), (-.36, .86), (.04, 1.10), (.42, .84), (.90, .46), (.96, .20), (.42, -.04)]) * (W, L) + r.normal(0, .025, (9, 2)) * L
    planes = [(unit((math.cos(a) * .26, math.sin(a) * .20, 1)), Th * r.uniform(.74, 1.0)) for a in r.uniform(0, TAU) + np.arange(4) / 4 * TAU]
    def fn(X, Y, Z):
        d = outline(pts, X, Y); out_ = np.maximum(d, -Z - Th * .8)
        for n, q in planes: out_ = -soft_min(-out_, -((X * n[0] + (Y - L * .45) * n[1] + Z * n[2]) - q), .008)
        return -soft_min(-out_, -((d + Z * .75 - Th * .34) * .8), .012)
    return placed(Shape((-W * 1.15, -L * .1, -Th), (W * 1.15, L * 1.12, Th * 1.3), fn), root, way, out)
pads = []
rows = [(2.75, 3.00, (0, 34, 64), 1.15, .46), (2.00, 3.25, (18, 50, 80), 1.35, .54), (1.20, 3.45, (0, 34, 68), 1.50, .60), (.35, 3.55, (17, 50, 84), 1.60, .64), (-.50, 3.60, (0, 32, 66, 98), 1.55, .62), (-1.25, 3.70, (18, 50, 86), 1.30, .54), (-1.85, 3.80, (0, 36, 70), .95, .44)]
for n_, (y, zc, angles, L, W) in enumerate(rows):
    for deg in angles:
        a = math.radians(deg); d = np.array((math.sin(a), 0, math.cos(a))); q, _ = C.skin((0, y, zc), d)
        o = unit(d + (0, float(np.interp(y, [-1.9, -.8, .8, 2.0, 2.8], [-.22, -.05, .08, .42, .80])), 0)); way = unit(np.array((math.cos(a) * .55, 1.0, -math.sin(a) * .95)))
        C.add(slab(q + o * .05 - way * .18, unit(way - o * (way @ o) + o * .13), o, L * rng.uniform(.92, 1.08), W * rng.uniform(.94, 1.06), .20, n_ * 9 + int(deg)), .006, "stone")
        if rng.random() < .80 or deg == 0: pads.append((q + o * .16, unit(way - o * (way @ o)), o, W))
C.rough(lambda P: -.026 * np.clip(1 - np.abs(noise(P, .8, 2, 4) - .5) / .010, 0, 1) + .014 * (noise(P, 6) - .5), "stone")
# cuffs of stone on the forelegs
for i in range(8):
    a = i / 8 * TAU + .2; w = unit((math.cos(a), math.sin(a), 0)); zc = 1.13 + .14 * math.sin(a)
    C.add(facets(np.array((1.40, -1.33, zc)) + w * .86, (.42, .42, .40), 14, 60 + i, .012, .16, [(w, .165), (-w, .3), ((0, 0, 1), .29), ((0, 0, -1), .29)]), .006, "stone")
    pads.append((np.array((1.40, -1.33, zc + .27)) + w * .88, unit(w * .5 + (0, 0, -1)), unit(w + (0, 0, .8)), .30))
# ---- 4. moss: soft cushions at the roots of the slabs, with a fringe that hangs over the stone
for p, way, o, W in pads:
    side = np.cross(way, o)
    for m in range(6): C.add(ball(p + side * rng.uniform(-.75, .75) * W + way * rng.uniform(-.12, .30) * W - o * .05, rng.uniform(.30, .46) * W, (1, 1, .62 + .38 * abs(way[2]))), .07, "moss")
C.rough(lambda P: .055 * (noise(P, 6.5, 2, 3) - .5) + .030 * (noise(P, 15, 1, 4) - .5), "moss")
for p, way, o, W in pads:
    side = np.cross(way, o)
    for u in np.linspace(-.85, .85, 7):
        q = p + side * u * W + way * W * (.42 + .20 * rng.random() - .25 * u * u) + o * .015
        C.add(leaf(q, unit(way + side * u * .35 + rng.normal(0, .12, 3)), o, rng.uniform(.28, .46) * max(W, .42), .095, .055, -.10, wide=.42, tip=.7), .030, "moss")
tagged = lambda P, t: C.tag[tuple(np.clip(((P - C.lo) / C.step + .5).astype(int), 0, np.array(C.d.shape) - 1).T)] == C.names.index(t)
Pm, Nm = skin_points(C, .115, lambda P, N: tagged(P, "moss") & (N[:, 2] > .0), 6)
coat(C, Pm, Nm, lambda P: np.stack([.5 * np.sign(P[:, 0]), np.full(len(P), .6), np.full(len(P), -.6)], 1), locks(.19, .060, .042, lift=.16, curl=-.04, wide=.5, tip=.65, sink=.5), "moss", .020, 7, lambda P: -P[:, 1], .35)
say("moss", len(Pm))
# ---- 5. crystals, rooted in the moss of the shoulder
p, n = C.skin((0, -1.55, 3.55), (1, -.12, .55))
for dx, dy, l, t, wx, wy, s in ((0, 0, 1.05, .175, .30, -.10, 1), (.02, -.24, .76, .14, .45, -.50, 2), (.02, .25, .74, .135, .35, .42, 3), (.10, -.12, .52, .105, .95, -.30, 4), (.0, .42, .44, .09, .5, .8, 5), (.06, -.40, .42, .09, .6, -.9, 6)):
    C.add(crystal(p + (dx, dy, -.10 - dx), (wx, wy, 1), l, t, 6, .36, s), .004, "crystal")
for m in range(7): C.add(ball(p + n * .02 + (rng.uniform(-.1, .1), rng.uniform(-.45, .45), -.10), rng.uniform(.13, .19), (1, 1, .7)), .05, "moss")
C.flat_bottom(0)
high = C.mesh(smooth=1)
say("sculpted"); S.clay_sheet(high)
LOOK = {"fur": ("2A130B", "7A4A30", "C08A5E"), "tan": ("6A4222", "D2A468", "F6DEA8"), "lip": ("1A0A0A", "4A2A22", "8A5A48"), "claw": ("5A4634", "E4D6BA", "FFFBEE"), "tooth": ("7A5C3E", "F0E4C6", "FFFDF2"), "mouth": ("14040A", "50121C", "9E3A40"), "tongue": ("5A121E", "C2545A", "F29A94"), "nose": ("08060A", "241E22", "6A5E66"),
        "ear": ("2A140E", "5A342A", "9A6A52"), "eye": ("C04A04", "FFAE1A", "FFF0A0"), "stone": ("2A3048", "7C849A", "CDD4E2"), "moss": ("2A4A08", "8AB81E", "DCF06A"), "crystal": ("0A7A8A", "34DCD8", "DAFFFC")}
faces = portrait(S, high, C, LOOK, ("front", "left", "back", "top", "three", "threeback"))
if "clay" in sys.argv or waiting(S, faces): raise SystemExit
S.paint(high, C, LOOK, extra=lambda M, c: thrown(S, M, c, high, C, faces, palette=LOOK, best={"eye": "front", "nose": ("front", "left")}))
lows = S.bake(high, tris=16000, size=1024, cut={"head": lambda P: (P[:, 1] + 1.95 - .30 * (P[:, 2] - 4.0) < 0) & (P[:, 2] > 2.75), "front": lambda P: P[:, 1] < .45, "rear": None})
S.check(lows); S.sheet(lows); S.pack(lows)
