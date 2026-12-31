"""Sculpts the giant cartoon fist and paints it like black lacquer in an anime cel. Writes Fist.png and Fist.blend.
blender -b --factory-startup -P fist.py -- OUT_FOLDER [draft]
Blender axes: the punch goes along -Y, the back of the hand is +Z, the thumb is at -X (a right hand)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cel import *
OUT = os.path.abspath(os.path.expanduser(sys.argv[sys.argv.index("--") + 1])); DRAFT = "draft" in sys.argv
os.makedirs(OUT, exist_ok=True); clear()
VIEW = unit((-.50, -.86, -.06))      # where the camera stands while the fist comes down: the rims are painted for it
F = Field((-1.65, -1.50, -1.40), (1.40, 2.45, 1.20), .022 if DRAFT else .0125)
XS = [-.74, -.25, .24, .70]; LONG = [.97, 1.04, 1.0, .88]; R = [.295, .305, .292, .262]
J = []
for x, s, r in zip(XS, LONG, R):
    J.append(dict(m=(x * .98, -.52 - .36 * (s - .9), .46 * s), p=(x * 1.02, -.90 * s, -.40 * s), d=(x * .98, -.44, -.80 * s), t=(x * .93, .02, -.50), r=r))
hand = None
for i, (x, j) in enumerate(zip(XS, J)):   # back of the hand: one bone for each finger
    bone = F.cone((x * .62, 1.05, .06), (j["m"][0], j["m"][1] + .10, j["m"][2] - .02), .34, .275)
    hand = bone if hand is None else join(hand, bone, .16)
hand = join(hand, F.ball((0, .28, -.10), .60, (1.45, 1.35, .95)), .30)
hand = join(hand, F.ball((-.62, -.05, -.22), .36, (1.0, 1.3, 1.05)), .22)                    # web between thumb and first finger
hand = join(hand, F.ball((-.52, .55, -.28), .40, (1.0, 1.35, .9)), .22)                     # ball of the thumb
hand = join(hand, F.cone((0, .85, -.02), (0, 1.55, -.02), .62, .60, (2, 1.18)), .30)         # wrist
hand = join(hand, F.cone((0, 1.55, -.02), (0, 2.6, -.02), .62, .80, (2, 1.08)), .35)
fingers = None
for j in J:
    f = join(F.cone(j["m"], j["p"], j["r"] * 1.0, j["r"] * .94), F.ball(j["m"], j["r"] * 1.13), .10)
    f = join(f, F.ball((j["p"][0], j["p"][1] + .02, j["p"][2]), j["r"] * 1.05), .08)
    f = join(f, join(F.cone(j["p"], j["d"], j["r"] * .95, j["r"] * .86), F.cone(j["d"], j["t"], j["r"] * .88, j["r"] * .78), .05), .05)
    fingers = f if fingers is None else join(fingers, f, .022)
body = join(hand, fingers, .075)
c, a, b, t = (-.62, .80, -.20), (-1.08, .14, -.28), (-1.00, -.70, -.56), (-.08, -1.08, -.74)
thumb = join(F.cone(c, a, .34, .285), F.ball(a, .315), .12)
thumb = join(thumb, F.cone(a, b, .300, .275), .08)
thumb = join(thumb, F.ball(b, .300), .08)
thumb = join(thumb, F.cone(b, t, .280, .245), .06)
body = join(body, thumb, .030)
high = F.mesh("High", body)

# ---------- drawn lines: folds over the joints, the nail
P = points(high); ink = np.zeros(len(P)); 
def line(d, wide=.017): global ink; ink = np.maximum(ink, np.clip((wide - d) / (wide * .45), 0, 1))
for j in J:
    p, r = np.array(j["p"]), j["r"]; m = np.array(j["m"]); q = P - p; w = np.abs(q[:, 0]) / r
    front = q[:, 1] < -r * .30
    for k, reach in ((-.13, .42), (-.035, .66), (.065, .50)):      # three folds, bowed like brackets
        line(np.where(front & (w < reach), np.abs(q[:, 2] - k - .10 * w ** 2 * (1 if k > 0 else -1)) + np.maximum(w - reach + .18, 0) * .06, 1))
    q = P - m; w = np.abs(q[:, 0]) / r
    for k in (.05, .13): line(np.where((q[:, 2] > r * .5) & (w < .42), np.abs(q[:, 1] - k - .08 * w ** 2) + np.maximum(w - .22, 0) * .05, 1), .013)
b3, t3 = np.array(b), np.array(t)
h = np.clip(((P - b3) @ (t3 - b3)) / ((t3 - b3) @ (t3 - b3)), 0, 1); ink[np.linalg.norm(P - b3 - h[:, None] * (t3 - b3), axis=1) < .315] = 0      # the thumb lies over the other folds
along = (t3 - b3) / np.linalg.norm(t3 - b3); up = np.array([0, -.80, .60]); up -= along * (up @ along); up /= np.linalg.norm(up); across = np.cross(along, up)
q = P - (b3 + (t3 - b3) * .84); n0, n1, n2 = q @ along, q @ across, q @ up
shape = np.sqrt((n0 / .19) ** 2 + (n1 / .150) ** 2) ** 1.0; nail = np.where(n2 > .08, np.clip((1 - shape) / .04, 0, 1), 0)
line(np.where(n2 > .08, np.abs(shape - 1) * .15, 1), .018)
q = P - b3; s0 = q @ along
for k in (-.05, .04): line(np.where(((q @ up) > .14) & (np.abs(q @ across) < .16), np.abs(s0 - k - 1.2 * (q @ across) ** 2), 1), .014)
ink[(shape < .86) & (n2 > .05)] = 0
mask(high, "ink", ink); mask(high, "nail", nail)

# ---------- the paint
M = Paint("Lacquer"); occ, wide = M.ao(.16), M.ao(.55); key = M.dot((-.55, -.25, .80)); step, mul, over, no = M.step, M.mul, M.over, M.no
c = over("04050E", "0B1230", step(key, .02)); c = over(c, "15296C", step(key, .58))
c = over(c, "245FBE", mul(step(M.dot((.25, -.35, -.90)), .66), step(wide, .45)))          # light thrown back from below
back = step(M.y, .10, .25)
grain = M.noise(2.2, (5, .35, 5))                                                      # breaks the long streaks on the arm
for way in ((-.80, 0, .60), (.80, 0, .60), (-.75, 0, -.66)):
    d = M.dot(way); c = over(c, "3A9CF0", mul(back, step(M.val("ADD", d, M.val("MULTIPLY", grain, .05)), 1.006, .002))); c = over(c, "E9FAFF", mul(back, step(M.val("ADD", d, M.val("MULTIPLY", grain, .05)), 1.016, .002)))
front = no(step(M.y, .05, .10))
g = M.dot(half(VIEW, (-.45, -.30, .85))); c = over(c, "4DB6FF", mul(front, step(g, .930, .006))); c = over(c, "F2FDFF", mul(front, step(g, .957, .006)))
c = over(c, "3696EA", mul(front, step(M.dot(half(VIEW, (.95, -.25, .30))), .974, .004)))
rim = no(M.dot(VIEW)); band = mul(step(rim, .60), step(no(rim), .10), front, step(occ, .52))
c = over(c, "3FAEFF", band); c = over(c, "E8FBFF", mul(band, step(rim, .70), step(no(rim), .17)))
c = over(c, "7FD0FF", mul(M.mask("nail"), step(key, -.2))); c = over(c, "F6FEFF", mul(M.mask("nail"), step(g, .86)))
c = over(c, "02030A", no(step(occ, .47, .03))); c = over(c, "02030A", step(M.mask("ink"), .5, .25))
M.done(c, high)
cycles(12 if DRAFT else 32)
eye = tuple(np.array(VIEW) * 6.4); VIEWS = [("a", eye), ("b", (-6, 1.5, 1.6)), ("c", (3.0, -5.4, 1.6))]
if not DRAFT:
    low = light(high, "Fist", 14000, os.path.join(OUT, "Fist.png"), 2048); high.hide_render = True
    keep = low.data.materials[0]; low.data.materials[0] = look(low, os.path.join(OUT, "Fist.png"), "Look"); sc.cycles.samples = 16
for k, w in VIEWS: shoot(os.path.join(OUT, f"_fist_{k}.png"), w, (0, .1, -.1))
if not DRAFT:
    low.data.materials[0] = keep; bpy.data.objects.remove(high); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Fist.blend"))
print("done", round(time.time() - T0, 1), "s")
