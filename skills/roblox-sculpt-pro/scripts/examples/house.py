"""the village house, in four pieces with a picture each. Measures from ref/house.png (56 points = 1 stud). Front is -Y.
Words: clay = stop after the pictures for Codex; walls / front / roof / extra = only that piece"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from paintover import *
S = Studio("House")
only = [w for w in ("walls", "front", "roof", "extra") if w in sys.argv] or ["walls", "front", "roof", "extra"]
FY, BY = -5.0, 5.7                                                              # the two gable walls
CY = (FY + BY) / 2
V = lambda *p: np.array(p, float)
bare = timber
def timber(*a, **k): return bare(*a, least=C.step, **k)                            # C: the clay in hand
clays = {}
ROOF = curve([V(0, 0, 13.05), V(.9, 0, 12.55), V(2.2, 0, 11.10), V(3.9, 0, 9.35), V(5.8, 0, 8.25), V(7.1, 0, 7.72), V(8.25, 0, 7.42)], 60)[:, [0, 2]]
rl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ROOF, axis=0), axis=1))]
def roof_at(s):
    x, z = np.interp(s, rl, ROOF[:, 0]), np.interp(s, rl, ROOF[:, 1]); e = .15
    t = unit(V(np.interp(s + e, rl, ROOF[:, 0]) - np.interp(s - e, rl, ROOF[:, 0]), 0, np.interp(s + e, rl, ROOF[:, 1]) - np.interp(s - e, rl, ROOF[:, 1]))); return x, z, t, V(-t[2], 0, t[0])
sag = lambda y, x=0.0: .020 * (y - CY) ** 2 * (1 - .55 * np.clip(x / 8.2, 0, 1))                                  # the ridge hangs in the middle
GLOWY = lambda c, hx, hz, y, C: C.add(box((c[0], y, c[1]), (hx, .10, hz), .03), 0, "glow")
def window(C, at, out, wide, high, seed, boards=3):
    """frame, cross, panes, arched head, shutters with a heart, all proud of the wall"""
    at, out = np.asarray(at, float), unit(out); side = unit(np.cross(V(0, 0, 1), out)); up = V(0, 0, 1); w, h = wide / 2, high / 2; p = lambda u, v, d=0: at + side * u + up * v + out * d
    half = np.abs(side) * (w + .02) + np.abs(out) * .14 + up * (h + .1); C.add(box(at, half, .03), 0, "glow")
    C.add(timber([p(-w - .02, -h - .15, .1), p(-w - .02, h + .05, .1)], .26, .42, out, seed=seed), .01, "wood"); C.add(timber([p(w + .02, -h - .15, .1), p(w + .02, h + .05, .1)], .26, .42, out, seed=seed + 1), .01, "wood")
    C.add(timber([p(-w - .32, h + .02, .14), p(0, h + .26, .14), p(w + .32, h + .02, .14)], .34, .52, out, seed=seed + 2), .01, "wood"); C.add(timber([p(-w - .25, -h - .12, .12), p(w + .25, -h - .12, .12)], .26, .50, out, seed=seed + 3), .01, "wood")
    C.add(timber([p(0, -h, .13), p(0, h + .1, .13)], .12, .16, out, .03, .010, .02, seed), .006, "wood"); C.add(timber([p(-w, .05, .13), p(w, .05, .13)], .12, .16, out, .03, .010, .02, seed), .006, "wood")
    for s in (-1, 1):
        for j in range(boards): C.add(timber([p(s * (w + .31 + j * .28), -h - .18, .30), p(s * (w + .31 + j * .28), h + .10, .30)], .29, .22, out, .05, .012, .02, seed + 5 + j), .004, "shutter")
        c = p(s * (w + .31 + .14 * (boards - 1)), .16, .40)
        for a, b in ((-.10, .06), (.10, .06)): C.cut(ball(c + side * a + up * b, .135, np.abs(side) + np.abs(up) + np.abs(out) * .9), .012, "dark")
        C.cut(cone(c + up * .01, c - up * .24, .15, .012), .012, "dark")
        for v in (-h + .10, h - .16): C.add(timber([p(s * (w + .14), v, .42), p(s * (w + .20 + .24 * (boards - 1)), v, .42)], .13, .09, out, .02, .004, .01, 3), .004, "iron"); C.add(ball(p(s * (w + .18 + .24 * (boards - 1)), v, .47), .065), .004, "iron")
def flowers(C, at, out, wide, seed):
    """a box full of flowers"""
    at, out = np.asarray(at, float), unit(out); side = unit(np.cross(V(0, 0, 1), out)); r = np.random.default_rng(seed); p = lambda u, v, d: at + side * u + V(0, 0, v) + out * d; w = wide / 2
    for j, z in enumerate((-.22, .08)): C.add(timber([p(-w + .10 - .06 * j, z, .62), p(w - .10 + .06 * j, z, .62)], .32, .14, out, .04, .016, .03, seed + j), .006, "box")
    for s in (-1, 1): C.add(timber([p(s * (w - .10), -.05, .05), p(s * (w - .10), -.05, .66)], .58, .14, side, .04, .016, .03, seed + 7), .006, "box")
    C.add(box(at + out * .33 + V(0, 0, -.06), np.abs(side) * (w - .1) + np.abs(out) * .33 + V(0, 0, .26), .04), 0, "box"); leaves(C, p(0, -.06, .70), side, out, .46, "gold", 2, 14); leaves(C, p(0, -.06, .70), -side, out, .46, "gold", 2, 14)
    for i in range(int(wide * 17)):
        q = p(r.uniform(-w, w), .24 + r.uniform(-.02, .22), r.uniform(.15, .80)); d = unit(side * r.normal(0, .8) + out * r.uniform(.1, 1) + V(0, 0, r.uniform(-.5, .5))); C.add(leaf(q, d, V(0, 0, 1) + out * .5, r.uniform(.32, .48), .10, .035, -.2, wide=.45), .012, "green")
    n = int(wide * 7)
    for i in range(n):
        u = (i + .5) / n * 2 - 1; q = p(u * w * .96 + r.normal(0, .04), .42 + .26 * (1 - u * u) * r.uniform(.3, 1.15) + .12 * (i % 2), .42 + .36 * r.random() - .10 * (i % 2)); o = unit(out * 1.0 + V(0, 0, r.uniform(.15, .75)) + side * r.normal(0, .35)); a, b, c = frame(V(0, 0, 1) + side * r.normal(0, .5), o); R = r.uniform(.17, .22); t = ("pink", "white", "rose")[int(r.integers(0, 3))]
        for k in range(5): e = a * math.cos(k * TAU / 5) + b * math.sin(k * TAU / 5); C.add(ball(q + e * R * .55 + o * .02, R * .52, (1, 1, 1)), .012, t)
        C.add(ball(q + o * R * .50, R * .30), .006, "yolk")

# ================================================================ 1. walls
if "walls" in only:
    C = clays["walls"] = S.clay((-8.25, -6.3, -.1), (8.25, 7.0, 13.3), .046, mirror=True)
    C.add(box((0, CY, .75), (7.15, (BY - FY) / 2 + .25, .78), .08), 0, "mortar")
    for k, (z0, z1, big) in enumerate(((0, .86, 1.55), (.84, 1.52, 1.25))):
        stones(C, (0, FY - .32), (7.45, FY - .32), z0, z1, (0, -1, 0), 3 + k, big); stones(C, (0, BY + .32), (7.45, BY + .32), z0, z1, (0, 1, 0), 7 + k, big); stones(C, (7.22, FY - .6), (7.22, BY + .6), z0, z1, (1, 0, 0), 12 + k, big)
    hull = np.vstack([[(0, 1.3), (6.75, 1.3), (6.35, 7.2)], [(x, z - .16) for x, z in ROOF[::-3] if x < 6.3]]); hull[-1, 0] = 0; hull = np.vstack([hull, (hull * (-1, 1))[::-1][1:-1]])
    C.add(plate(hull, (BY - FY) / 2, axis=1, at=CY, round=.03), .01, "plaster")
    C.rough(lambda P: .050 * (noise(P, .9, 3, 2) - .5) + .020 * np.clip(noise(P, 3.0, 2, 5) - .58, 0, 1) * 4 - .020 * np.clip(1 - np.abs(noise(P, .42, 3, 9) - .5) / .006, 0, 1), "plaster")
    O = {"f": V(0, -1, 0), "b": V(0, 1, 0), "s": V(1, 0, 0)}
    def beam(pts, w, face, d=.55, seed=0, lift=.13, tag="wood"): C.add(timber([V(*p) + O[face] * lift for p in pts], w, d, O[face], .08, .026, .07, seed), .012, tag)
    fy, by = FY - .0, BY + .0
    sx = lambda z: np.interp(z, [1.3, 7.6], [6.75, 6.35])
    # corner posts, grown thicker at the foot
    for y, f in ((FY + .05, -1), (BY - .05, 1)): C.add(timber([V(6.78, y + f * .05, 1.45), V(6.70, y, 2.6), V(6.36, y, 4.6), V(6.30, y, 6.2), V(6.55, y, 7.5)], [1.42, 1.30, 1.08, 1.05, 1.22], [1.42, 1.30, 1.08, 1.05, 1.22], (0, f, 0), .14, .034, .10, 5 + f), .02, "wood")
    # front
    beam([(0, fy, 8.33), (5.2, fy, 8.33)], .66, "f", .70, 1); beam([(2.4, fy, 1.85), (6.3, fy, 1.85)], .52, "f", .6, 2); beam([(2.30, fy, 8.6), (2.05, fy, 9.5), (1.55, fy, 10.9)], .46, "f", .5, 3); beam([(5.9, fy, 7.25), (4.2, fy, 7.72), (3.0, fy, 7.95)], .42, "f", .5, 4); beam([(5.9, fy, 5.9), (5.35, fy, 6.9), (4.35, fy, 7.75)], .34, "f", .48, 6); beam([(4.45, fy, 1.9), (4.45, fy, 3.2)], .50, "f", .46, 7)
    beam([(0, fy, 11.25), (0, fy, 12.4)], .40, "f", .5, 8)
    C.add(ring((0, fy - .12, 9.95), 1.26, .30, 1), .02, "wood"); C.add(ring((0, fy - .30, 9.95), 1.12, .11, 1), .01, "wood"); C.add(ball((0, fy - .02, 9.95), 1.08, (1, .14, 1)), 0, "glow")
    beam([(0, fy, 8.95), (0, fy, 10.95)], .15, "f", .22, 9, .17); beam([(0, fy, 9.95), (1.0, fy, 9.95)], .15, "f", .22, 10, .17)
    window(C, (4.36, fy - .02, 5.28), (0, -1, 0), 1.20, 1.85, 20, 2)
    # side
    beam([(sx(1.9), FY, 1.9), (sx(1.9), BY, 1.9)], .54, "s", .6, 11); beam([(sx(7.2), FY, 7.2), (sx(7.2), BY, 7.2)], .60, "s", .7, 12)
    for m in (-1, 1):
        q = lambda d, z: (sx(z), CY + m * d, z); beam([q(4.6, 3.55), q(3.5, 3.15), q(2.6, 2.05)], .52, "s", .5, 13 + m); beam([q(4.6, 5.3), q(4.0, 6.1), q(2.9, 7.0)], .50, "s", .5, 16 + m)
    window(C, (sx(5.2) + .02, CY, 5.15), (1, 0, 0), 1.95, 1.95, 30)
    flowers(C, (sx(3.4) + .28, CY, 3.55), (1, 0, 0), 2.9, 9)
    # back
    beam([(0, by, 7.55), (6.0, by, 7.55)], .80, "b", .7, 40); beam([(0, by, 1.9), (6.2, by, 1.9)], .62, "b", .6, 41); beam([(0, by, 1.9), (0, by, 7.4)], .78, "b", .50, 42, .06); beam([(0, by, 7.8), (0, by, 12.0)], .80, "b", .56, 43)
    beam([(-.15, by, 4.62), (4.7, by, 2.25)], .62, "b", .56, 44, .17); beam([(-.15, by, 4.62), (4.3, by, 7.1)], .62, "b", .56, 46, .17); beam([(5.7, by, 5.4), (5.1, by, 6.4), (3.9, by, 7.2)], .46, "b", .5, 45)
    # carved leaves on the posts
    for p, o in ((V(6.62, FY - .66, 2.1), O["f"]), (V(6.62, BY + .66, 2.1), O["b"]), (V(7.44, FY + .05, 2.1), O["s"]), (V(7.44, BY - .05, 2.1), O["s"])): leaves(C, p, (0, 0, 1), unit(o + V(0, 0, .12)), 1.25, "gold", 5, 48)
    for p, o in ((V(6.35, BY + .54, 5.9), O["b"]), (V(6.88, FY, 5.9), O["s"]), (V(6.88, BY, 5.9), O["s"])): leaves(C, p, (0, 0, 1), o, .80, "gold", 3, 50); leaves(C, p, (0, 0, -1), o, .80, "gold", 3, 50)
    rng = np.random.default_rng(8)
    for x, y, o in ((7.3, FY - .75, (.5, -1, 0)), (5.6, FY - .72, (0, -1, 0)), (7.6, -3.6, (1, 0, 0)), (7.6, 1.2, (1, 0, 0)), (7.5, BY + .5, (.7, .7, 0)), (5.9, BY + .72, (0, 1, 0)), (1.6, BY + .72, (0, 1, 0)), (7.62, 4.4, (1, 0, 0))):
        o = unit(o); cushion(C, V(x, y, 1.52) - o * .12, unit(o * .35 + V(0, 0, -1)), unit(o + V(0, 0, .5)), rng.uniform(.5, .8), rng); cushion(C, V(x, y, .22) + np.cross(V(0, 0, 1), o) * rng.uniform(-.6, .6), (0, 0, -1), unit(o + V(0, 0, .3)), rng.uniform(.5, .8), rng, fringe=5)
    C.rough(fluff, "moss"); tufts(C, "moss", .20); C.flat_bottom(0)
# ================================================================ 2. the front door with its steps, flower boxes
if "front" in only:
    C = clays["front"] = S.clay((-6.5, -8.05, -.1), (6.5, -4.7, 9.6), .035, mirror=True); y0 = FY - .10
    arch = [V(2.78, y0 - .25, .3), V(2.58, y0 - .25, 2.0), V(2.48, y0 - .25, 3.6), V(2.45, y0 - .25, 4.75)] + [V(2.45 * math.cos(a), y0 - .25, 4.75 + 2.58 * math.sin(a)) for a in np.radians((15, 30, 45, 60, 75, 90, 105, 120))]
    C.add(timber(arch, [.94, .74, .70, .70, .70, .72, .76, .76, .72], .95, (0, -1, 0), .12, .032, .08, 3), .02, "arch")
    C.add(rope([V(2.20, y0 - .74, .9), V(2.12, y0 - .74, 2.4)] + [V(2.10 * math.cos(a), y0 - .74, 4.75 + 2.22 * math.sin(a)) for a in np.radians(np.linspace(0, 96, 24))], [.085], .01), .02, "arch")
    door = np.vstack([[(2.15, 1.5)], [(2.15 * math.cos(a), 4.75 + 2.30 * math.sin(a)) for a in np.linspace(0, math.pi, 24)], [(-2.15, 1.5)]])
    C.add(plate(door, .12, axis=1, at=y0 - .10), 0, "dark")
    for j, x in enumerate((.0, .72, 1.44, 2.14)):
        top = 4.75 + 2.30 * math.sqrt(max(0, 1 - (min(x + .1, 2.1) / 2.15) ** 2)); C.add(timber([V(x, y0 - .24, 1.55), V(x, y0 - .24, top - .02)], .70, .20, (0, -1, 0), .05, .012, .03, 60 + j), .004, "door")
    for z in (5.55, 2.85):
        C.add(timber([V(-.1, y0 - .38, z), V(1.55, y0 - .38, z)], .30, .10, (0, -1, 0), .03, .006, .02, 5), .004, "iron"); C.add(plate([(1.45, z - .30), (1.72, z - .12), (2.02, z), (1.72, z + .12), (1.45, z + .30), (1.58, z)], .055, axis=1, at=y0 - .38), .006, "iron")
        C.add([ball((x, y0 - .44, z), .075, (1, .7, 1)) for x in (0, .5, 1.0, 1.45)], .004, "iron")
    yp = y0 - .40
    C.add([ball((.0, yp, 3.95), .44, (1, .42, .86)), ball((.30, yp, 3.72), .27, (1, .6, .9))], .14, "gold"); C.add(ball((.22, yp, 4.78), .215, (.82, .62, 1.2)), .01, "gold"); C.add(ball((.66, yp, 4.48), .195, (.86, .62, 1.15)), .01, "gold")
    leaves(C, V(0, y0 - .72, 7.42), (0, 0, 1), (0, -1, .1), 1.15, "gold", 7, 88); C.add(ball((0, y0 - .74, 7.46), .20, (1, .7, 1)), .02, "gold")
    # scroll brackets beside the arch
    C.add(timber([V(3.02, y0 - .20, 5.5), V(3.05, y0 - .24, 6.6), V(3.15, y0 - .28, 7.5)], [.46, .50, .74], .60, (0, -1, 0), .09, .026, .06, 70), .02, "arch"); C.add(ball((3.30, y0 - .36, 7.52), .52, (1, .62, .92)), .05, "arch"); C.add(ring((3.30, y0 - .62, 7.52), .33, .085, 1), .02, "arch"); leaves(C, V(3.30, y0 - .70, 7.30), (.1, 0, 1), (0, -1, 0), .62, "gold", 3, 55)
    for z0, z1, hx, yy in ((.0, .84, 2.95, -7.55), (.80, 1.62, 2.40, -6.55)):
        C.add(box((0, (yy + y0) / 2, (z0 + z1) / 2), (hx - .45, (y0 - yy) / 2 - .45, (z1 - z0) / 2), .04), 0, "mortar"); stones(C, (0, yy + .30), (hx, yy + .30), z0, z1, (0, -1, 0), int(hx * 10), 1.5, .40, "step"); stones(C, (hx - .36, yy), (hx - .36, y0), z0, z1, (1, 0, 0), int(hx * 10) + 1, 1.1, .36, "step")
        C.add(box((0, (yy + y0) / 2 + .1, z1 - .10), (hx - .40, (y0 - yy) / 2 - .36, .09), .05), .03, "step")
    flowers(C, (4.45, FY - .30, 3.62), (0, -1, 0), 2.45, 5)
    rng = np.random.default_rng(3)
    for p, w in ((V(2.35, -7.5, .84), .45), (V(.9, -6.5, 1.62), .35), (V(2.2, -6.45, 1.60), .40), (V(2.8, -7.0, .84), .35)): cushion(C, p, (.1, -.5, -1), (0, -.8, .8), w, rng, fringe=4, fat=.8)
    C.rough(fluff, "moss"); tufts(C, "moss", .20); C.flat_bottom(0)
# ================================================================ 3. the roof with its ears
if "roof" in only:
    C = clays["roof"] = S.clay((-9.1, -7.1, 5.9), (9.1, 8.3, 17.0), .050, mirror=True); rng = np.random.default_rng(6)
    Y0, Y1 = -6.05, 7.05
    def under(X, Y, Z):                                                         # the boards the shingles lie on
        x = np.abs(X + 0 * Y); z = np.interp(x.ravel(), ROOF[:, 0], ROOF[:, 1]).reshape(x.shape) + sag(Y, x); d = (Z - z) * .78
        return np.maximum(np.maximum(d, -d - .30), np.maximum(np.abs(Y - (Y0 + Y1) / 2) - (Y1 - Y0) / 2 + .25, x - 8.0))
    # ears: a grown cone, cut open in front
    P = curve([V(3.45, -3.75, 9.9), V(3.75, -4.15, 11.7), V(4.35, -4.80, 13.7), V(4.90, -5.30, 15.2), V(5.20, -5.55, 16.2)], 80); R = [2.05, 1.86, 1.20, .52, .04]
    C.add(rope(P, R, .02), .10, "tile"); cutp = V(3.6, -5.02, 11.0); cn = unit(V(.10, -1, -.10))
    front_ = lambda X, Y, Z: -((X - cutp[0]) * cn[0] + (Y - cutp[1]) * cn[1] + (Z - cutp[2]) * cn[2])
    C.cut(Shape((.5, -7.2, 7.0), (7.6, -3.6, 16.9), lambda X, Y, Z: front_(X, Y, Z)), .03, "tile")
    bowl = rope(P + V(0, -.45, -.35), [v * .80 for v in R[:-1]] + [.02], .02); C.cut(bowl.within(Shape((0, -7, 9), (8, 0, 17), lambda X, Y, Z: np.maximum(front_(X, Y, Z) * 0 - 1, 10.4 - Z))), .05, "pink")
    def below(X, Y, Z):                                                         # nothing of the ears under the roof
        x = np.abs(X + 0 * Y); return (Z - np.interp(x.ravel(), ROOF[:, 0], ROOF[:, 1]).reshape(x.shape) - sag(Y, x) + .12) * .78
    C.cut(Shape((0, -7, 5.9), (8.9, 1, 14.5), below), 0)
    C.add(Shape((-8.1, Y0, 6.6), (8.1, Y1, 14.6), under), 0, "tile")
    # barge boards at both gables, rafter under the eaves
    for y, o, sd in ((Y0 + .20, -1, 1), (Y1 - .20, 1, 2)):
        pts = [V(x, y, z + sag(y, x) - .42) for x, z in ROOF[[0, 8, 16, 24, 32, 40, 48, 55]]]; pts[0] = pts[0] + V(-.15, 0, .05); pts.append(V(8.15, y, ROOF[-1][1] + sag(y, 8.2) - .40)); C.add(timber(pts, [.84, .80, .78, .82, .92], .58, (0, o, 0), .10, .034, .08, sd), .02, "wood")
    C.add(timber([V(8.02, Y0 + .3, 7.05 + sag(Y0, 8)), V(8.02, CY, 7.02), V(8.02, Y1 - .3, 7.05 + sag(Y1, 8))], .62, .46, (1, 0, -.1), .09, .032, .07, 7), .02, "wood")
    # shingles row on row, from the eaves up
    rows = np.linspace(rl[-1] - 1.02, .10, 9); step = rows[0] - rows[1]
    for i, s in enumerate(rows):
        n = 14 if i % 2 else 15; wv = (Y1 - Y0 + .30) / 14.2
        for j in range(n):
            y = Y0 - .05 + (j + (.5 if i % 2 else 0) + .1) * wv + rng.normal(0, .035); s_ = s + rng.normal(0, .05); x, z, t, o = roof_at(max(s_, .05)); L = step * 1.42
            dy = (sag(y + .2, x) - sag(y - .2, x)) / .4; o = unit(o - V(0, dy, 0)); t = unit(t - o * (t @ o) + V(0, .05 * (y - CY) / 6, 0) + rng.normal(0, .012, 3))
            C.add(placed(shingle(L, wv * rng.uniform(.96, 1.06), .20, i * 40 + j, .0), V(x, y, z + sag(y, x)) + o * .09, unit(t + o * .085), o), .006, ("tile", "tile", "tileb", "tilec")[int(rng.integers(0, 4))])
    n = 11; yy = np.linspace(Y0 - .12, Y1 + .12, n + 1)                            # the ridge: rounded caps, each over the end of the next
    for k in range(n):
        a, b = yy[k] - .10, yy[k + 1] + .10; C.add(rope([V(0, a, 12.98 + sag(a)), V(0, b, 12.92 + sag(b))], [.46, .38] if k % 2 else [.39, .45], 0), .012, ("tile", "tileb", "tilec")[k % 3])
        y = Y0 + .25 + k * (Y1 - Y0 - .6) / 12; C.add(placed(shingle(1.45, 1.05, .22, 700 + k, 0), V(.0, y - .55, 13.20 + sag(y)), unit(V(.0, 1, .12)), (.55, 0, 1)), .02, "tile")
    P_, N_ = skin_points(C, .60, lambda P, N: (P[:, 2] > 8.4) & (P[:, 2] < 15.5) & (P[:, 1] > -6.2) & (N @ cn < .55) & (np.linalg.norm(P[:, None, :2] - np.array([np.interp(P[:, 2], [9.9, 11.7, 13.7, 15.2, 16], [v[i] for v in ((3.45, -3.75), (3.75, -4.15), (4.35, -4.80), (4.90, -5.30), (5.2, -5.55))]) for i in (0, 1)]).T[:, None], axis=2).min(1) > np.interp(P[:, 2], [9.9, 11.7, 13.7, 15.2, 16], R) * .80) & (np.linalg.norm(P[:, :2] - np.array([np.interp(P[:, 2], [9.9, 11.7, 13.7, 15.2, 16], [v[i] for v in ((3.45, -3.75), (3.75, -4.15), (4.35, -4.80), (4.90, -5.30), (5.2, -5.55))]) for i in (0, 1)]).T, axis=1) < np.interp(P[:, 2], [9.9, 11.7, 13.7, 15.2, 16], R) * 1.12 + .25) & (P[:, 2] > np.interp(np.abs(P[:, 0]), ROOF[:, 0], ROOF[:, 1]) + sag(P[:, 1]) + .30), 4)
    def tile_(i, p, n, f, r): k = float(np.interp(p[2], [11, 15.5], [1, .62])); return placed(shingle(1.30 * k, .86 * k, .17, 900 + i, 0), p - f * .45 * k + n * .05, unit(f + n * .10), n)
    coat(C, P_, N_, lambda P: np.tile(V(.0, .10, -1), (len(P), 1)), tile_, "tileb", .010, 5, lambda P: P[:, 2], .05)
    for i in range(22):                                                         # a fan of soft fur in the ear, long in the middle, from behind to the front
        u = ((i * 7) % 22) / 21 * 2 - 1; row = i // 8; a = -u * 46 + rng.normal(0, 4); l = (3.0 - 1.5 * abs(u)) * (1, .78, .56)[row] * rng.uniform(.9, 1.1)
        d = unit(V(-math.sin(math.radians(a)) + .20, -.12 - .05 * row, math.cos(math.radians(a)))); C.add(leaf(V(3.62 + u * 1.15, -4.74 - .10 * row, 10.15 + .40 * abs(u) + .45 * max(-u, 0)), d, (0, -1, .1), l, .27, .13, .07, wide=.42, tip=.95), .03, "cream")
    # golden leaves on both gables
    for y, o in ((Y0 - .16, -1), (Y1 + .16, 1)):
        z = 13.0 + sag(y); C.add(ball((0, y + .05 * o, z), .34, (1, .7, 1)), .02, "gold"); leaves(C, V(0, y, z), (0, 0, 1), (0, o, .1), 1.18, "gold", 5, 92); leaves(C, V(0, y, z), (0, 0, -1), (0, o, 0), 1.75, "gold", 3, 24)
    # moss along the eaves and the barge boards
    for y in np.linspace(Y0 + .2, Y1 - .2, 9): x, z, t, o = roof_at(rl[-1] - .12); cushion(C, V(x + .04, y + rng.normal(0, .2), z + sag(y, 8.2) + .22), unit(V(1, 0, -.9)), unit(V(.35, 0, 1)), rng.uniform(.55, .95), rng, fringe=6, fat=1.15)
    for y, o in ((Y0 - .0, -1), (Y1 + .0, 1)):
        for s in (1.9, 3.3, 5.1, 6.3, 7.8, 8.9): x, z, t, n = roof_at(s + rng.normal(0, .2)); cushion(C, V(x, y, z + sag(y, x) + .10), unit(V(.25, o * .5, -1)), unit(V(.2, o, .8)), rng.uniform(.30, .62), rng, fringe=5, fat=.95)
    C.rough(fluff, "moss"); tufts(C, "moss", .20)
# ================================================================ 4. what stands on one side only: chimney, lantern, door ring
if "extra" in only:
    C = clays["extra"] = S.clay((-3.9, -7.25, 2.6), (8.3, 6.6, 15.9), .052); rng = np.random.default_rng(2); cx, cy = 5.65, 3.75
    C.add(box((cx, cy, 11.1), (.72, 1.10, 3.3), .05), 0, "mortar")
    z = 8.0; k = 0
    while z < 13.7:
        h = (.92, 1.05, .78)[k % 3]; stones(C, (cx - .95, cy - 1.28), (cx + .95, cy - 1.28), z, z + h, (0, -1, 0), 50 + k, .95, .34); stones(C, (cx - .95, cy + 1.28), (cx + .95, cy + 1.28), z, z + h, (0, 1, 0), 70 + k, .95, .34)
        stones(C, (cx + .78, cy - 1.45), (cx + .78, cy + 1.45), z, z + h, (1, 0, 0), 90 + k, 1.05, .34); stones(C, (cx - .78, cy - 1.45), (cx - .78, cy + 1.45), z, z + h, (-1, 0, 0), 110 + k, 1.05, .34); z += h; k += 1
    for z0, z1, g in ((z - .05, z + .75, .26), (z + .72, z + 1.22, -.12)):
        for s in (-1, 1): stones(C, (cx - 1.0 - g, cy + s * (1.20 + g)), (cx + 1.0 + g, cy + s * (1.20 + g)), z0, z1, (0, s, 0), 130 + int(z0 * 3) + s, 1.1, .42, "step"); stones(C, (cx + s * (.72 + g), cy - 1.3 - g), (cx + s * (.72 + g), cy + 1.3 + g), z0, z1, (s, 0, 0), 150 + int(z0 * 3) + s, 1.25, .42, "step")
    C.add(box((cx, cy, z + .45), (.85, 1.2, .5), .05), 0, "dark"); C.cut(box((cx, cy, z + 1.35), (.42, .72, .5), .05), .02, "dark")
    for a in np.arange(12) / 12 * TAU:
        x, y = cx + math.cos(a) * 1.30, cy + math.sin(a) * 1.75; zz = float(np.interp(x, ROOF[:, 0], ROOF[:, 1])) + sag(y, x) + .32; cushion(C, V(x, y, zz), unit(V(math.cos(a) * .7 + .35, math.sin(a) * .7, -.7)), unit(V(.3, 0, 1)), rng.uniform(.42, .70), rng, fringe=5, fat=1.1)
    for p, o in ((V(cx + 1.2, cy - .6, z + .0), (1, 0, 0)), (V(cx - .2, cy - 1.7, z + .78), (0, -1, 0)), (V(cx + 1.1, cy + .9, z - 2.4), (1, 0, 0))): cushion(C, p, (0, 0, -1), unit(V(*o) + V(0, 0, .6)), .45, rng, fringe=5)
    C.rough(fluff, "moss"); tufts(C, "moss", .20)
    lx, ly = -2.95, -6.35                                                       # lantern on its hook
    hook = curve([V(lx, FY - .7, 7.25), V(lx, FY - .95, 7.75), V(lx, ly + .2, 8.10), V(lx, ly - .22, 7.95), V(lx, ly - .26, 7.62), V(lx, ly - .02, 7.50), V(lx, ly + .10, 7.68)], 30); C.add(rope(hook, [.12, .11, .10, .09, .075, .06], .01), .01, "iron"); C.add(ball(V(lx, FY - .66, 7.22), .20, (1, .8, 1.3)), .02, "iron")
    C.add(ring(V(lx, ly, 7.36), .13, .045, 0), .006, "iron")
    L = lambda prof, k, tag: C.add(lathe(prof, c=(lx, ly)), k, tag)
    L([(.02, 7.30), (.10, 7.28), (.16, 7.10), (.34, 6.98), (.56, 6.80), (.60, 6.70), (.50, 6.68), (.02, 6.68)][::-1], .006, "iron"); L([(.02, 5.72), (.34, 5.72), (.43, 5.95), (.47, 6.25), (.45, 6.68), (.02, 6.68)], 0, "glow"); L([(.02, 5.36), (.09, 5.38), (.10, 5.48), (.24, 5.56), (.40, 5.62), (.42, 5.74), (.02, 5.76)], .006, "iron")
    for a in np.arange(6) / 6 * TAU: C.add(rope(curve([V(lx + math.cos(a) * r, ly + math.sin(a) * r, z_) for r, z_ in ((.38, 5.72), (.47, 5.95), (.505, 6.25), (.49, 6.70))], 8), [.045], .006), .006, "iron")
    C.add(ring(V(lx, ly, 6.25), .475, .035, 2), .006, "iron")
    C.add(ring((1.58, FY - .68, 3.30), .36, .085, 1), .01, "gold"); C.add(ball((1.58, FY - .60, 3.70), .17, (1, 1, 1.2)), .01, "iron")
# ================================================================ meshes, pictures, baking
LOOK = {"wood": ("341404", "9C541F", "E29A52"), "arch": ("45200A", "B8702A", "F4B462"), "door": ("240D04", "7A3C16", "C27A3C"), "shutter": ("341404", "96501E", "DC9048"), "box": ("2C1004", "8A4518", "CE8040"), "plaster": ("8A6A48", "F0DDB8", "FFF8E6"), "mortar": ("3A342C", "7E7464", "B4AA98"), "stone": ("2E3240", "848A96", "D2D6DC"), "step": ("4A443C", "A8A294", "E4E0D2"),
        "moss": ("2C4A06", "88A81E", "D8E65A"), "glow": ("E88A10", "FFCB38", "FFF6B4"), "gold": ("6A3804", "E0A02C", "FFE890"), "iron": ("100E10", "46424A", "98949E"), "dark": ("0C0604", "2A160C", "5A3820"), "green": ("163E0A", "4C8E28", "A8D85A"), "pink": ("A83A4A", "EE7E86", "FFC4BE"), "rose": ("A02A58", "EC5C92", "FFB0CC"), "white": ("B8909C", "FFF2F4", "FFFFFF"), "yolk": ("B86A08", "FFC83A", "FFF0A0"),
        "cream": ("A8804E", "FBE8C0", "FFFCF0"), "tile": ("06302E", "1E8C7E", "7EE0C4"), "tileb": ("062A2C", "1A7E76", "6CD2BA"), "tilec": ("0A3A34", "2C9C86", "90E8CC")}
highs = {k: C.mesh(name="High_" + k, smooth=1) for k, C in clays.items()}
say("sculpted", {k: len(h.data.vertices) for k, h in highs.items()})
if len(only) < 4:
    S.name = "House_" + only[0]; S.clay_sheet(list(highs.values())); portrait(S, list(highs.values()), None, LOOK, ("three", "front"), clays=list(clays.values())); raise SystemExit
S.clay_sheet(list(highs.values()))
faces = portrait(S, list(highs.values()), None, LOOK, ("front", "left", "back", "roofl", "roofr", "three"), clays=list(clays.values()))
if "clay" in sys.argv or waiting(S, faces): raise SystemExit
lows = []
for k, tris in (("walls", 11000), ("front", 11000), ("roof", 12000), ("extra", 6000)):
    h, C = highs[k], clays[k]
    S.paint(h, C, LOOK, extra=lambda M, c: thrown(S, M, c, h, C, faces, palette=LOOK, others=[(highs[q], clays[q]) for q in clays]))
    cut = {"walls": {"back": lambda P: P[:, 1] > .6, "front": None}, "front": None, "roof": {"back": lambda P: P[:, 1] > .6, "front": None}, "extra": None}[k]   # large faces get two pictures
    got = S.bake(h, tris=tris, size=1024, name="House_" + k, cut=cut)
    lows += got if isinstance(got, list) else [got]
S.check(lows); S.sheet(lows); S.pack(lows)
