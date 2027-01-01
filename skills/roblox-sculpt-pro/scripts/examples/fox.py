"""the stone fox with three tails: the piece that was not used for training. Measures from ref/fox.png (99.6 points = 1 stud), front is -Y"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from paintover import *
from foxhead import fox
S = Studio("Fox"); QUICK = 1.5 if "quick" in sys.argv else 1                       # quick: a coarser block, for looking at the form
C = S.clay((-3.62, -2.62, -.12), (3.62, 3.95, 8.75), .0265 * QUICK, mirror=True); D = S.clay((-2.0, -.5, 1.6), (2.0, 3.0, 9.95), .0265 * QUICK); rng = np.random.default_rng(7); V = lambda *p: np.array(p, float)
# ---- 1. the pedestal: two worn steps, scrolls and a golden leaf on every side
for half, z0, z1, r in ((2.36, 0, .84, .09), (1.88, .74, 1.66, .08), (1.74, 1.5, 1.84, .07)): C.add(box((0, 0, (z0 + z1) / 2), (half, half, (z1 - z0) / 2), r), .01, "base")
C.cut([box((0, s * 1.90, 1.22), (1.50, .06, .30), .02) for s in (-1, 1)] + [box((1.90, 0, 1.22), (.06, 1.50, .30), .02)], .012)
def chips(P):
    q = np.sort(np.stack([np.abs(np.abs(P[:, 0]) - np.where(P[:, 2] < .84, 2.36, 1.88)), np.abs(np.abs(P[:, 1]) - np.where(P[:, 2] < .84, 2.36, 1.88)), np.minimum(np.abs(P[:, 2] - .84), np.abs(P[:, 2] - 1.84))], 1), 1)[:, 1]
    edge = np.clip(1 - q / .22, 0, 1)                                            # near a corner line, where two faces meet
    return -.20 * edge * np.clip(noise(P, 1.5, 2, 3) - .56, 0, 1) * 4 - .030 * np.clip(1 - np.abs(noise(P, .62, 3, 5) - .5) / .012, 0, 1) + .012 * (noise(P, 5, 2, 8) - .5)
C.rough(chips, "base")
for o in (V(0, -1, 0), V(0, 1, 0), V(1, 0, 0)):
    side = np.cross(V(0, 0, 1), o); f = lambda u, z: o * 1.86 + side * u + V(0, 0, z)
    for s in (-1, 1):
        C.add(rope(curve([f(s * .30, 1.08), f(s * .58, 1.06), f(s * .86, 1.20), f(s * 1.10, 1.38), f(s * 1.32, 1.34), f(s * 1.36, 1.18), f(s * 1.22, 1.12), f(s * 1.16, 1.22)], 40), [.040, .060, .065, .060, .050, .035], 0), .010, "relief")
        C.add(rope(curve([f(s * .62, 1.07), f(s * .80, 1.02), f(s * 1.0, 1.08)], 14), [.050, .045, .012], 0), .010, "relief"); C.add(rope(curve([f(s * .70, 1.12), f(s * .78, 1.28), f(s * .94, 1.36)], 14), [.045, .040, .012], 0), .010, "relief")
    leaves(C, f(0, 1.02) + o * .03, (0, 0, 1), o, .64, "gold", 3, 60, thick=.085, broad=.27); C.add(rope([f(0, 1.04) + o * .03, f(0, .86) + o * .03], [.04, .05]), .006, "gold")
# ---- 2. the body, all smooth masses
Z = 1.84
C.add(rope(curve([V(0, .45, 2.75), V(0, .05, 3.55), V(0, -.50, 4.30), V(0, -.62, 5.0), V(0, -.52, 5.65), V(0, -.55, 6.4)]), [.92, .90, .84, .78, .70, .62], .2), .2, "fox")
C.add(ball((.66, .36, 2.82), .98, (.62, .92, 1.0)), .14, "fox"); C.add(rope(curve([V(.72, .55, 2.15), V(.78, -.1, 2.05), V(.78, -.62, 2.02)]), [.26, .22, .22], .1), .10, "fox")
C.add(rope(curve([V(.40, -.75, 4.15), V(.37, -.95, 3.5), V(.345, -.96, 2.8), V(.345, -.98, 2.1)]), [.40, .29, .215, .205], .1), .10, "fox")
for x, y in ((.345, -1.14), (.79, -.68)):
    C.add(ball((x, y, Z + .17), .25, (1.0, 1.25, .78)), .06, "fox")
    for d in (-.145, 0, .145): C.add(ball((x + d, y - .25 - .045 * (d == 0), Z + .125), .108, (.80, 1.25, 1.0)), .02, "fox")
for pts, w, t in (([(.9, .55, 3.75), (1.0, .98, 3.25), (1.0, 1.15, 2.7), (.95, 1.0, 2.15)], .17, .075), ([(.9, .20, 3.72), (1.1, .62, 3.25), (1.1, .78, 2.7), (1.0, .55, 2.2)], .17, .075), ([(.9, -.12, 3.55), (1.1, .28, 3.15), (1.1, .42, 2.72), (1.0, .25, 2.35)], .15, .06)):
    C.add(laid(C, [V(.15, y, z) for x, y, z in pts], (1, 0, 0), w, t, sink=.45, wide=.5, tip=.7), .05, "fox")      # long soft folds over the thigh
# ---- 3. three tails: full at two thirds, drawn out to a hooked tip; long strands wind round them
line = curve([V(.05, 1.20, 1.95), V(-.12, 1.55, 3.0), V(-.06, 1.72, 4.2), V(.12, 1.62, 5.4), V(.12, 1.28, 6.5), V(-.10, .95, 7.45), V(-.24, .74, 8.25), V(-.08, .72, 8.85), V(.22, .90, 9.35)], 48)
D.add(plume(line, [.32, .52, .84, 1.10, 1.24, 1.16, .86, .56, .30, .12, .02], 7, .42, (.84, 1.08), seed=4, bold=1.15, lift=.24), .02, "tail")
line = curve([V(.50, 1.15, 1.95), V(1.05, 1.60, 2.65), V(1.68, 2.05, 3.5), V(2.16, 2.42, 4.4), V(2.46, 2.66, 5.2), V(2.78, 2.84, 5.85), V(2.86, 2.95, 6.35), V(2.62, 3.02, 6.95)], 44)
C.add(plume(line, [.30, .50, .80, 1.0, 1.04, .84, .50, .26, .10, .02], 7, -.42, seed=9, bold=1.15, lift=.24), .02, "tail")
# ---- 4. neck, chest, head
H, K = V(0, -.33, 6.72), 2.2
def fringe(rows, width, thick, lift):                                             # rows of long locks hung round the neck: from the lowest up, so that the upper lie over them
    for z, n, long, reach in rows:
        for i in range(n):
            a = (i + .5) / n * math.pi; way = V(math.sin(a), -math.cos(a), 0); j = rng.uniform(.88, 1.14) * (1 + .35 * reach * max(-way[1], 0) ** 2)
            pts = [V(way[0] * .05, -.55 + way[1] * .05 + .18 * reach * u * way[1], z - long * j * u) + V(way[0] * .25 * u, 0, 0) for u in (0, .4, .75, 1)]
            C.add(laid(C, pts, way, width * j, thick, lift=lift, wide=.5, tip=.75, keel=.3, n=10), .016, "fox")
fringe(((4.45, 7, 1.00, 1), (4.75, 8, 1.00, 1), (5.02, 9, .90, 1)), .22, .11, .06)
fringe(((6.00, 8, .75, 0), (6.20, 9, .70, 0)), .18, .085, .03)
fox(C, H, K, "fox", nose="slit", inner="inner", calm=True, kind=1, tilt=9, tuft=.05, ruff=False, ears=.90, snout=1.28); q = fox_at = H + V(0, -.74 * K * math.cos(math.radians(9)) - .12 * K * math.sin(math.radians(9)), -.118 * K * math.cos(math.radians(9)) - .735 * K * math.sin(math.radians(9))); C.add(ball(q, .125, (1.25, .85, .85)), .01, "nose")
for way, d, l, w in (((.80, -.06, .14), (.40, .90, .10), .96, .20), ((.80, -.16, -.16), (.46, .84, -.22), 1.02, .21), ((.72, -.18, -.44), (.44, .70, -.56), .92, .19), ((.62, .45, -.05), (.26, .88, -.40), .95, .25), ((.50, .50, -.48), (.24, .62, -.74), .95, .24), ((.16, .80, .10), (.06, .72, -.69), .98, .24), ((.14, .75, -.45), (.05, .50, -.86), .95, .23)):
    q, n = C.skin(H, way, last=False); C.add(leaf(q - n * .02 - unit(V(*d)) * .34, d, n, l, w, .10, .07, wide=.40, tip=.82, keel=.45), .03, "fox")      # three swept locks on each cheek, a mane behind
top, n = C.skin(H + V(0, -.1, .1), (0, -1, .62), last=False); up = unit(np.cross(V(1, 0, 0), n)); up = up * np.sign(up[2]); leaves(C, top + n * .05 - up * .16, unit(up - n * .13), n, .72, "gold", 3, 52, thick=.08, broad=.25); leaves(C, top + n * .045 - up * .12, unit(-up - n * .1), n, .26, "gold", 1, thick=.08, broad=.25)
# ---- 5. the rope and its bell
a = np.linspace(0, TAU, 90); C.mirror = False
ring_ = np.stack([np.sin(a) * .95, -.60 - np.cos(a) * .97, 5.20 - .30 * np.cos(a)], 1); C.add(twisted(ring_, .185, 3, .95, closed=True), .006, "rope"); C.mirror = True
bell = V(0, -1.86, 4.32)
C.add(ring(bell + V(0, .06, .47), .15, .042, 0), .006, "gold"); C.add(ball(bell, .32), .004, "gold"); C.add(ring(bell, .318, .036, 2), .006, "gold"); C.add(ring(bell + V(0, 0, .07), .312, .016, 2), .004, "gold")
C.cut([ball(bell + V(0, -.29, -.10), .060), box(bell + V(0, -.24, -.22), (.022, .14, .12), .01)], .006, "slit"); C.add(rope([bell + V(0, 0, .30), bell + V(0, 0, .36)], [.09, .06]), .01, "gold")
# ---- 6. cracks, moss
C.rough(lambda P: -.020 * np.clip(1 - np.abs(noise(P, .55, 3, 21) - .5) / .0055, 0, 1) * (noise(P, .5, 1, 3) > .5) + .010 * (noise(P, 4.5, 2, 6) - .5), "tail"); C.rough(lambda P: -.016 * np.clip(1 - np.abs(noise(P, .60, 3, 31) - .5) / .005, 0, 1) * (noise(P, .5, 1, 3) > .52), "fox")
for p, w in ((V(1.0, 1.30, 2.0), .55), (V(.35, 1.75, 2.0), .45), (V(1.85, -1.5, .86), .42), (V(1.5, -1.95, .86), .40), (V(1.95, .9, .86), .40), (V(.9, 2.0, .86), .5), (V(1.55, 1.5, 1.84), .35)): cushion(C, p, unit(V(p[0] * .3, p[1] * .3, -.5)), (0, 0, 1), w, rng, fringe=5, fat=.75)
for Q, p, d, w in ((C, (1.9, 2.2, 4.3), (-.45, -.5, .9), .30), (C, (2.45, 2.65, 5.2), (.9, -.2, .5), .24), (D, (0, 1.2, 6.9), (.6, .9, .3), .28), (D, (0, 1.5, 5.0), (.9, .3, .1), .26), (C, (1.3, 1.75, 3.1), (.2, -1, .3), .26), (C, (.66, .36, 2.9), (.5, -.1, 1), .22)):
    q, n = Q.skin(p, d); cushion(Q, q - n * .03, unit(V(.15, .1, -1)), n, w * 1.25, rng, fringe=7, fat=.42)
for p in (V(2.36, -1.9, .62), V(2.02, -2.36, .30), V(1.2, 2.36, .50), V(2.36, 1.1, .34)): o = unit(p * (1, 1, 0) * (np.abs(p) > 2.3)); cushion(C, p - o * .04, (0, 0, -1), unit(o + V(0, 0, .3)), .42, rng, fringe=5, fat=.6)
for Q in (C, D): Q.rough(fluff, "moss"); tufts(Q, "moss", .13)
D.rough(lambda P: -.020 * np.clip(1 - np.abs(noise(P, .55, 3, 21) - .5) / .0055, 0, 1) * (noise(P, .5, 1, 3) > .5) + .010 * (noise(P, 4.5, 2, 6) - .5), "tail")
C.flat_bottom(0); clays = {"body": C, "tail": D}
highs = {k: q.mesh(name="High_" + k, smooth=3) for k, q in clays.items()}
say("sculpted"); S.clay_sheet(list(highs.values()))
LOOK = {"fox": ("6E5C4E", "E2D6C8", "FFFAF0"), "tail": ("6A584A", "DACCBC", "FFF8EC"), "base": ("2E3646", "7E8CA2", "D2DAE2"), "relief": ("5A606C", "B8BEC6", "EEF0F0"), "gold": ("6A3804", "E6A824", "FFEE9A"), "rope": ("4A0A08", "C6301E", "FF8A66"), "slit": ("120A06", "4A3020", "7A5A44"), "nose": ("2A1A14", "6A4A3E", "A88272"), "inner": ("5A3A2E", "B08474", "E0BCAC"), "moss": ("2C4A06", "8CA81E", "DCE65A")}
faces = portrait(S, list(highs.values()), None, LOOK, ("front", "left", "back", "three", "threeback"), clays=list(clays.values()))
if "clay" in sys.argv or waiting(S, faces): raise SystemExit
lows = []
for k, tris in (("body", 15000), ("tail", 5000)):
    h, q = highs[k], clays[k]
    S.paint(h, q, LOOK, extra=lambda M, c: thrown(S, M, c, h, q, faces, palette=LOOK, others=[(highs[j], clays[j]) for j in clays], best={"slit": "three"}))
    got = S.bake(h, tris=tris, size=1024, name="Fox_" + k, cut={"head": lambda P: P[:, 2] - .35 * P[:, 1] > 5.35, "chest": lambda P: P[:, 2] > 1.86, "base": None} if k == "body" else None)
    lows += got if isinstance(got, list) else [got]
S.check(lows); S.sheet(lows); S.pack(lows)
