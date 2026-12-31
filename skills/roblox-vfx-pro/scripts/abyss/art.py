"""Pictures for Abyss Torrent: light that turns black where it is strongest. Drawn with LightEmission 0, so the black covers what is behind.
blender -b --factory-startup -P art.py -- OUT_FOLDER [flat] [flame] [smoke]        run the three side by side; smoke simulates an explosion and takes some minutes"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import vfx_realistic as V, vfx_energy as E, vfx_sim as S
from vfx_realistic import blur, smooth, straight, tap
F = np.float32; ARG = sys.argv[sys.argv.index("--") + 1:]; OUT = os.path.abspath(os.path.expanduser(ARG[0])); WHAT = ARG[1:] or ["flat", "flame", "smoke"]
A = V.Real(OUT + "/vfx", prefix="Abyss_", seed=9)
VIO = np.array([[0, 0, 0], [.05, 0, .20], [.24, .03, .74], [.64, .13, 1], [.95, .52, 1], [1, .86, 1], [1, 1, 1]], F)       # for what only shines
DARK = np.array([[0, 0, 0], [.05, 0, .20], [.26, .03, .78], [.74, .16, 1], [1, .70, 1], [.42, .05, .66], [.06, 0, .13], [.012, 0, .028], [.012, 0, .028]], F)
E.RAMP = VIO
def dark(t):
    t = np.clip(t, 0, 1) * (len(DARK) - 1); i = np.minimum(t.astype(np.int32), len(DARK) - 2); f = (t - i)[..., None]
    return DARK[i] * (1 - f) + DARK[i + 1] * f
def ink(g, side=1):
    """intensity -> violet rim, black heart, with an opacity of its own"""
    al = np.clip(g * 1.7, 0, 1) * side; C = dark(1 - np.exp(-np.clip(g, 0, 4) * 1.25)) * al[..., None]
    halo = blur((C * (C.max(-1, keepdims=True) > .25)).astype(F), 9) * .35 * (1 - al[..., None])
    return straight((C + halo).clip(0, 1).astype(F), al.astype(F))

if "flat" in WHAT:
    n = 1024; u, v = E._uv(n); x = u * 2 - 1; B = lambda *a, **k: E._band(A, *a, **k)
    # the beam: torn black, the light only survives along the tears
    q = x + .075 * B(31, v, x, .10, .12) + .030 * B(32, v, x, .22, .4); a, b, c = B(33, v, q, .055, .42), B(34, v, q, .10, .85, 3.8, .3), B(35, v, q, .17, 1.7, 3.6, .7)
    edge = np.clip(.66 + .16 * B(36, v, np.where(x > 0, .2, .7), .16, 1) + .07 * b, .3, .94); r = np.abs(q) / edge
    g = 2.6 * smooth(1.02, .62, r) + .55 * np.exp(-(r / .95) ** 6) * (.6 + .4 * a); g = g - 2.1 * E.ridge(b, 20) * smooth(1.0, .5, r) * .75 - 1.7 * E.ridge(a, 26) * .8
    A._save("Flow", ink(np.clip(g, 0, 4).astype(F), 1 - smooth(.86, .99, np.abs(x))))
    E.flow(A, "Sheath"); E.coil(A, "Coil"); E.trench(A, "Trench"); E.corona(A, "Corona"); E.crater(A, "Crater")
    # the shadow that runs out over the ground: arms with lit rims
    x, y, r, an = A._polar(n); d = np.full((n, n), 9., F); rg = np.random.default_rng(31)
    def arm(p, way, long, wide, turn, deep, k=16):
        global d
        p = np.array(p, float); f = rg.uniform(0, 6.28)
        for s in range(k):
            h = s / k; way += turn / k + .30 * np.sin(h * 9 + f) * (.3 + h); q = p + np.array((np.cos(way), np.sin(way))) * long / k; l = q - p
            t = np.clip(((x - p[0]) * l[0] + (y - p[1]) * l[1]) / (l @ l), 0, 1); w = wide * ((1 - (s + t) / k) ** .8) + .002
            d = np.minimum(d, (np.hypot(x - p[0] - l[0] * t, y - p[1] - l[1] * t) - w).astype(F))
            if deep and s in (5, 8, 11): arm(q, way + rg.choice((-1, 1)) * rg.uniform(.5, .9), long * (1 - h) * .55, wide * (1 - h) * .6, rg.uniform(-1, 1), 0, 9)
            p = q
    for i in range(17): e = (i + rg.uniform(-.3, .3)) / 17 * 6.283; arm((np.cos(e) * .16, np.sin(e) * .16), e, rg.uniform(.42, .74), rg.uniform(.030, .058), rg.uniform(-1.3, 1.3), 1)
    d = np.minimum(d, r - .27) + .006 * tap(A.vol(3.0, 81, 1), x * .9 + .5, y * .9 + .5, .2); vein = E.ridge(tap(A.vol(3.6, 84, 1), x * .8, y * .8, .4), 34) * smooth(.75, .2, r)
    al = smooth(.004, -.004, d); rim = np.exp(-(d / .0065) ** 2); C = VIO[3] * rim[..., None] + VIO[2] * (.55 * np.exp(-np.abs(d) / .030) * (1 - al * .6))[..., None] + E.lit((vein * .8).astype(F)) * al[..., None]
    f = 1 - smooth(.90, .985, r); A._save("Pool", straight((C * f[..., None]).clip(0, 1).astype(F), (np.maximum(al, rim) * .97 * f).astype(F)))
    # lightning with a black heart, two of them, each running up the picture
    X, Y = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5); best = np.full((n, n), 1e4); rg = np.random.default_rng(12)
    def path(p, q, amp, w0, w1, deep):
        global best
        k = 34 if deep == 2 else 14; p, q = np.array(p, float), np.array(q, float); t = np.linspace(0, 1, k + 1); off = np.zeros(k + 1)
        for o in range(5): m = 2 ** o * 2 + 1; off += np.interp(t, np.linspace(0, 1, m), rg.uniform(-1, 1, m)) * .62 ** o
        off *= amp * np.sin(np.pi * t) ** .4; L = q - p; side = np.array((-L[1], L[0])) / np.linalg.norm(L); pts = p + L * t[:, None] + side * off[:, None]
        for s in range(k):
            a, b = pts[s], pts[s + 1]; l = b - a; h = np.clip(((X - a[0]) * l[0] + (Y - a[1]) * l[1]) / max(l @ l, 1e-6), 0, 1); w = w0 + (w1 - w0) * (s + h) / k
            best = np.minimum(best, np.hypot(X - a[0] - l[0] * h, Y - a[1] - l[1] * h) / w)
        if deep:
            for s in rg.choice(np.arange(3, k - 3), 6 if deep == 2 else 2, replace=False):
                e = pts[s] + (rg.choice((-1, 1)) * rg.uniform(70, 230) * (1 if deep == 2 else .4), rg.uniform(20, 170) * (1 if deep == 2 else .5)); lo = min(p[1], q[1]) if deep == 2 else 0
                e = (np.clip(e[0], 50, n - 50), np.clip(e[1], (0 if pts[s][1] < n / 2 else n / 2) + 8, (n / 2 if pts[s][1] < n / 2 else n) - 8)); path(pts[s], e, amp * .30, w0 * .55, .8, deep - 1)
    for h in (0, 1): path((n / 2, h * n / 2 + 2), (n / 2, h * n / 2 + n / 2 - 2), 80, 7.5, 7.5, 2)
    core, body = smooth(1.25, .75, best), smooth(2.3, 1.7, best); glow = np.exp(-np.maximum(best - 2, 0) / 2.6) * .55 + np.exp(-np.maximum(best - 2, 0) / 9) * .16
    C = VIO[2] * (glow * (1 - body))[..., None] + (np.array([.95, .45, 1], F) * body[..., None]) * (1 - core[..., None]) + DARK[-1] * core[..., None]
    f = np.clip((X - 4) / 60, 0, 1) * np.clip((n - 4 - X) / 60, 0, 1); A._save("Bolt", straight((C * f[..., None]).astype(F), (np.maximum(body, glow) * f).astype(F)))

if "flame" in WHAT:
    # fire that burns black: a real burning puff, coloured so that its hottest gas is the darkest
    sim = S.Flame(n=72, seed=11); steps = [2, 4, 6, 8, 10, 13, 16, 19, 22, 26, 30, 34, 38, 43, 48, 54]; sim.run(steps); out = []
    for i, k in enumerate(steps):
        q = S.render(sim.snap[k], 256, hot=.95, thick=15 - 5 * i / 15, soot=(.13, .10, .09), ground=False, expose=1.0); g = np.clip(q[..., :3].mean(-1), 0, 1)
        al = np.clip(q[..., 3], 0, 1) * smooth(.03, .30, g) * (1 - smooth(.62, 1, i / 15) * .95); out.append(S._fit(np.dstack([dark(np.clip(.10 + g * 1.02, 0, 1)), al]).astype(F), 256))
    A._save("Flame", A._tile(out, 4), 4, "OneShot"); 
if "smoke" in WHAT:
    c = S.Blast(n=96, seed=4); use = (3, 9, 16, 24, 40, 59, 79, 99, 119, 139, 159, 184); c.run(use); print("simulated", flush=True); keep, S.heat_ramp = S.heat_ramp, E.ramp
    ims = [S.render(c.snap[k], 512, hot=(1.05 + .004 * min(k, 100)) * (1 - .55 * smooth(95, 185, k)), soot=(.085, .06, .13), dust=(.15, .12, .20), expose=1.15) for k in use]; S.heat_ramp = keep
    ims = [S._fit(q, 512) for q in ims]
    for i in range(0, 12, 4): A._save(f"Burst{i // 4 + 1}", A._tile(ims[i:i + 4], 2), 2, "OneShot")
A.sheet(os.path.join(OUT, "_art_" + "_".join(WHAT) + ".png")); print("done art", WHAT)
