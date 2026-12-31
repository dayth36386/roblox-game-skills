"""Flat pictures for Joyquake: skins of the rubber arm, sun, lightning, comic star, shock ring, speed lines, floor wave.
blender -b --factory-startup -P art.py -- OUT_FOLDER"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from vfx_kit import Tools
R = Tools(sys.argv[sys.argv.index("--") + 1]); E = R.tex_edge; TAU = 2 * np.pi
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def lay(img, col, a): return img * (1 - a[..., None]) + rgb(col) * a[..., None]
def png(name, img, alpha=None, folder="flat"):
    img = np.clip(img, 0, 1); a = np.ones(img.shape[:2]) if alpha is None else np.clip(alpha, 0, 1); R._write(name, np.dstack([img, a]), folder)

# ---------- the arm: u goes round it (0 = top), v runs from the shoulder (bottom of the picture) to the fist
n = 512; u, v = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n); ang = (u + .5) % 1 - .5   # -.5 .. .5, 0 on top
def ripple(a, k, s): return a * np.sin(v * TAU * k + s)
def skin():
    c = np.ones((n, n, 3)) * rgb("FFD9B8"); d = np.abs(ang)
    c = lay(c, "E8A982", E(d, .27, .004)); c = lay(c, "B9765F", E(d, .43, .004)); c = lay(c, "FFF4E4", E(.045 - np.abs(ang + .10), 0, .004)); return c
def iron():
    c = np.ones((n, n, 3)) * rgb("0B1230"); d = np.abs(ang)
    c = lay(c, "15296C", E(.17 - d, 0, .004)); c = lay(c, "04050E", E(d, .33, .004)); c = lay(c, "245FBE", E(.035 - np.abs(d - .455), 0, .004))
    for at, w in ((-.115, .034), (.20, .016), (-.27, .012)): c = lay(c, "4DB6FF", E(w - np.abs(ang - at), 0, .003)); c = lay(c, "F2FDFF", E(w * .55 - np.abs(ang - at), 0, .003))
    return c
png("SegSkin", skin()); png("SegIron", iron())
edge = .50 + .17 * np.abs(((u * 9 + .15 * np.sin(u * TAU * 2)) % 1) * 2 - 1) + .10 * np.abs(((u * 23 + .3) % 1) * 2 - 1)      # black flames eat into the skin; the pattern closes round the arm
j = E(v - edge, 0, .006); png("SegEdge", skin() * (1 - j[..., None]) + iron() * j[..., None])
j2 = E(.022 - np.abs(v - edge + .012), 0, .006); png("SegEdge", lay(skin() * (1 - j[..., None]) + iron() * j[..., None], "D8404E", j2))

# ---------- floor wave: grey, takes the colour of the floor in the game. v from the inside to the outside
w = v + .02 * np.sin(u * TAU * 7) + .012 * np.sin(u * TAU * 17); c = np.ones((n, n, 3)) * rgb("B9BCC8"); c = lay(c, "FFFFFF", E(.12 - np.abs(w - .46), 0, .006)); c = lay(c, "7E8296", E(w, .74, .006)); c = lay(c, "8D91A4", E(.17 - w, 0, .006)); png("Wave", c)

n = 1024; x, y = R.tex_coords(n); r, a = np.hypot(x, y), np.arctan2(y, x)
# ---------- sun: a paper-white disc in rings of light
c = np.ones((n, n, 3)) * rgb("FFFFFF"); al = np.zeros((n, n))
for at, col, s in ((.96, "7FC4FF", .10), (.80, "A9DCFF", .20), (.66, "D6F0FF", .40), (.52, "FFF6CF", .85)):
    k = E(at + .012 * np.sin(a * 5 + at * 30) - r, 0, .010); c = lay(c, col, k); al = np.maximum(al, k * s)
k = E(.40 - r, 0, .006); c = lay(c, "FFFFFF", k); al = np.maximum(al, k); png("Sun", c, al, "vfx")
# ---------- comic star of the hit
rng = np.random.default_rng(4); m = 22; tip = np.where(np.arange(m) % 2 == 0, rng.uniform(.72, .97, m), rng.uniform(.34, .44, m)); f = (a / TAU % 1) * m; i = np.floor(f).astype(int) % m; q = f % 1
t0, t1 = np.arange(m)[i] / m * TAU, (np.arange(m)[i] + 1) / m * TAU; x0, y0, x1, y1 = tip[i] * np.cos(t0), tip[i] * np.sin(t0), tip[(i + 1) % m] * np.cos(t1), tip[(i + 1) % m] * np.sin(t1)
d = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / np.hypot(x1 - x0, y1 - y0)
c = np.ones((n, n, 3)) * rgb("1C1442"); c = lay(c, "9FD8FF", E(d, .020, .004)); c = lay(c, "FFFFFF", E(d, .055, .004)); c = lay(c, "FFF1B0", E(d, .21, .004)); png("Star", c, E(d, 0, .004), "vfx")
# ---------- shock ring, brush drawn
wob = .80 + .018 * np.sin(a * 3 + 1) + .010 * np.sin(a * 11); wide = .060 + .030 * np.sin(a * 4 + .7) + .016 * np.sin(a * 9 + 2); k = np.abs(r - wob)
c = np.ones((n, n, 3)) * rgb("2A2060"); c = lay(c, "BFE4FF", E(wide - k, .016, .004)); c = lay(c, "FFFFFF", E(wide - k, .032, .004)); png("Ring", c, E(wide - k, 0, .005), "vfx")
# ---------- speed lines, open in the middle
f = np.zeros((n, n)); g = np.random.default_rng(9)
for _ in range(120):
    at, s, inner = g.uniform(-np.pi, np.pi), g.uniform(.004, .022), g.uniform(.42, .85); da = np.abs((a - at + np.pi) % TAU - np.pi); f = np.maximum(f, E(s * np.clip((r - inner) / .5, 0, 1) - da, 0, .0016) * (r > inner))
png("Lines", np.ones((n, n, 3)), f, "vfx")
# ---------- lightning: two bolts, one above the other, each running up the picture
def bolts(name, core, body, glow, seed, heavy):
    g = np.random.default_rng(seed); X, Y = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5); best = np.full((n, n), 1e4); fat = np.full((n, n), 1.)
    def path(p, q, amp, w0, w1, deep):
        nonlocal best, fat
        k = 13; pts = [np.array(p, float)]; way = 1
        for s in range(1, k):
            way = -way if g.random() < .72 else way; far = g.choice((.25, .5, 1.0, 1.5), p=(.3, .3, .25, .15)) * g.uniform(.7, 1.2)      # long and short strokes, never a regular saw
            pts.append(np.array(p) + (np.array(q) - p) * (s + g.uniform(-.42, .42)) / k + (far * amp * way, 0))
        pts.append(np.array(q, float))
        for s in range(k):
            A, B = pts[s], pts[s + 1]; L = B - A; h = np.clip(((X - A[0]) * L[0] + (Y - A[1]) * L[1]) / (L @ L), 0, 1); w = w0 + (w1 - w0) * (s + h) / k
            dd = np.hypot(X - A[0] - L[0] * h, Y - A[1] - L[1] * h) / w; best = np.minimum(best, dd)
        if deep:
            for s in (3, 5, 8, 10):
                way = 1 if s % 2 else -1; b = pts[s] + (way * g.uniform(120, 230), g.uniform(-120, 120)); path(pts[s], np.array((np.clip(b[0], 60, n - 60), np.clip(b[1], min(p[1], q[1]) + 8, max(p[1], q[1]) - 8))), amp * .32, w0 * .55, 1.0, False)
    for h in (0, 1): path((n / 2, h * n / 2 + 2), (n / 2, h * n / 2 + n / 2 - 2), 95, heavy, heavy, True)
    c = np.ones((n, n, 3)) * rgb(glow); c = lay(c, body, E(2.1 - best, 0, .12)); c = lay(c, core, E(1.0 - best, 0, .12)); al = np.maximum(E(2.1 - best, 0, .12), .55 * np.exp(-np.maximum(best - 2, 0) / 1.9))
    al *= np.clip((X - 4) / 60, 0, 1) * np.clip((n - 4 - X) / 60, 0, 1); png(name, c, al, "vfx")
bolts("BoltRed", "14000A", "FF2436", "FF1030", 3, 11); bolts("BoltBlue", "FFFFFF", "7FDCFF", "2F8BFF", 6, 9)
R.sheet([os.path.join(R.FILES_DIR, f, q + ".png") for f, q in (("flat", "SegSkin"), ("flat", "SegEdge"), ("flat", "SegIron"), ("flat", "Wave"), ("vfx", "Sun"), ("vfx", "Star"), ("vfx", "Ring"), ("vfx", "Lines"), ("vfx", "BoltRed"), ("vfx", "BoltBlue"))], cols=5)
