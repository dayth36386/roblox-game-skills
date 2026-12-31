"""Skyfall images + effect meshes. Stock Blender:  Blender -b --factory-startup -P art.py -- OUTDIR [name ...]"""
import sys, os, zlib, struct, math
import numpy as np
a_ = sys.argv[sys.argv.index("--") + 1:]; OUT, ONLY = a_[0], a_[1:]
F = np.float32
def png(path, a):
    a = np.clip(a, 0, 1); h, w = a.shape[:2]
    d = (np.random.default_rng(1).random((h, w, 1)) - .5) * (a > .002)
    q = (np.clip(a * 255 + .5 + d, 0, 255)).astype(np.uint8)
    raw = b"".join(b"\0" + r.tobytes() for r in q); c = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[a.shape[2]], 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 6)) + c(b"IEND", b""))
def noise3(n=96, beta=3.6, seed=0):
    k = np.fft.fftfreq(n) * n; kz = np.fft.rfftfreq(n) * n
    kk = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None] ** 2); kk[0, 0, 0] = 1
    amp = kk ** (-beta / 2); amp[0, 0, 0] = 0
    v = np.fft.irfftn(np.fft.rfftn(np.random.default_rng(seed).standard_normal((n,) * 3)) * amp, s=(n,) * 3)
    return ((v - v.mean()) / v.std()).astype(F)
def tap(v, x, y, z):
    n = v.shape[0]; ax = []; out = 0
    for c in (x, y, z):
        c = np.asarray(c, F) * n; i = np.floor(c); f = c - i; i = i.astype(np.int32) % n; ax.append((i, (i + 1) % n, f * f * (3 - 2 * f)))
    (x0, x1, fx), (y0, y1, fy), (z0, z1, fz) = ax
    for xi, wx in ((x0, 1 - fx), (x1, fx)):
        for yi, wy in ((y0, 1 - fy), (y1, fy)): out = out + wx * wy * (v[xi, yi, z0] * (1 - fz) + v[xi, yi, z1] * fz)
    return out
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s):
    b = a if a.ndim == 3 else a[..., None]; p = int(s * 3) + 1; b = np.pad(b, ((p, p), (p, p), (0, 0)))
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None, None], np.fft.rfftfreq(b.shape[1])[None, :, None]
    b = np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2)), s=b.shape[:2], axes=(0, 1))[p:-p, p:-p]
    return (b if a.ndim == 3 else b[..., 0]).astype(F)
def ramp(t, stops=((0, 0, 0), (.20, .004, .02), (.62, .015, .05), (1, .10, .13), (1, .45, .38), (1, .90, .84))):
    S = np.array(stops, F); t = np.clip(t, 0, 1) * (len(S) - 1); i = np.minimum(t.astype(int), len(S) - 2); f = (t - i)[..., None]
    return S[i] * (1 - f) + S[i + 1] * f
def straight(C, A=None):
    l = C.max(-1); a = np.clip(l if A is None else np.maximum(A, l), 0, 1)
    soft = blur(C, 6) / np.maximum(blur(a, 6), 1e-3)[..., None]; w = sm(0, .06, a)[..., None]
    return np.dstack([np.clip(C / np.maximum(a, 1e-3)[..., None] * w + soft * (1 - w), 0, 1), a])
def polar(n):
    c = ((np.arange(n) + .5) / n * 2 - 1).astype(F); x, y = np.meshgrid(c, -c); return x, y, np.hypot(x, y), np.arctan2(y, x)
def uv(w, h): return np.meshgrid(((np.arange(w) + .5) / w).astype(F), 1 - ((np.arange(h) + .5) / h).astype(F))

def Cloud(n=1024):  # torn hole in a rotating storm, crimson light pouring round its lip
    x, y, r, a = polar(n); turn = 1.7 * np.exp(-r / .40) + .35 * r
    X, Y = x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)
    big, mid = noise3(beta=3.8, seed=41), noise3(beta=3.7, seed=42)
    wx, wy = tap(big, X * .5, Y * .5, .1) * .06, tap(big, X * .5 + .4, Y * .5, .6) * .06
    h = sum(w * tap(mid, (X + wx) * f + .3 * f, (Y + wy) * f, .17 * f) for f, w in ((.28, 1.), (.6, .6), (1.25, .34), (2.6, .19), (5.2, .09)))
    h = (h / h.std()).astype(F)
    gx, gy = np.gradient(blur(h, 3)); side = np.clip(-(gx * -y + gy * x) / np.maximum(r, .05) * 26, -1, 1)  # billows lit on the face turned to the hole
    edge = r - .150 - .030 * h
    lit = np.exp(-np.clip(edge, 0, 9) / .13) * np.clip(.55 + .75 * side + .15 * h, .05, 2)
    C = np.array([.085, .080, .105], F) * np.clip(1 + .40 * h + .5 * side, .2, 2.4)[..., None]
    C = C + np.array([1., .16, .17], F) * lit[..., None] * 1.15 + np.array([1, .72, .62], F) * (np.exp(-np.clip(edge, 0, 9) / .022) * 1.0)[..., None]
    A = sm(-.012, .035, edge) * sm(-.3, 1., 1.62 - 1.70 * r + .42 * h) * (1 - sm(.80, .985, r))
    return np.dstack([np.clip(1 - np.exp(-C * 1.35), 0, 1), A])
def Cracks(n=1024):  # fissures radiating from a slot the blade makes
    x, y, r, a = polar(n); rng = np.random.default_rng(8); w = [tap(noise3(beta=3.6, seed=12 + i), x * .6, y * .6, .1 + i * .4) for i in range(2)]
    fine = [tap(noise3(beta=2.6, seed=22 + i), x * 1.2, y * 1.2, .3) for i in range(2)]
    X, Y = x + w[0] * .035 + fine[0] * .007, y + w[1] * .035 + fine[1] * .007
    G = np.zeros_like(r)
    def walk(p, ang, length, width, gen):
        nonlocal G
        p = np.array(p, F); steps = max(3, int(length / .06)); L = 0
        for i in range(steps):
            q = p + np.array([math.cos(ang), math.sin(ang)]) * length / steps
            t0, t1 = 1 - i / steps, 1 - (i + 1) / steps; dx, dy = q - p
            k = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / (dx * dx + dy * dy), 0, 1); d = np.hypot(X - p[0] - k * dx, Y - p[1] - k * dy)
            ww = width * (t0 + (t1 - t0) * k) ** .8 + .0009
            G = np.maximum(G, np.exp(-(d / ww) ** 2) * (.35 + .65 * (t0 + (t1 - t0) * k)))
            if gen < 2 and rng.random() < (.42 if gen == 0 else .25): walk(q, ang + rng.choice((-1, 1)) * rng.uniform(.4, 1.0), length * t1 * rng.uniform(.35, .7) + .03, ww.max() * .6, gen + 1)
            p = q; ang += rng.normal(0, .20)
    for i in range(13):
        an = i / 13 * math.tau + rng.uniform(-.2, .2); walk((.05 * math.cos(an), .05 * math.sin(an)), an, rng.uniform(.48, .88), rng.uniform(.007, .014), 0)
    G = np.maximum(G, np.exp(-(np.maximum(np.abs(x) / .13, np.abs(y) / .045)) ** 4))
    hot = np.clip(G * (1.15 - .55 * r), 0, 1); C = ramp(hot * .97) * (hot * 1.5)[..., None]
    C = C + ramp(blur(hot, 5) * 1.2) * .5 + np.array([1, .06, .08], F) * (blur(hot, 14) * .55 + blur(hot, 42) * .45)[..., None]
    C = 1 - np.exp(-C * 1.25); nn = tap(noise3(beta=3.4, seed=30), x * .7, y * .7, .3); f = 1 - sm(.82, .985, r)
    return straight(C.astype(F) * f[..., None], sm(0, .8, 1.0 - 1.25 * r + .22 * nn) * .80 * f)
def Seal(n=1024):  # the mark that calls the blade: a dial of swords, all pointing in
    x, y, r, a = polar(n); px = 2 / n
    ln = lambda d, w: np.clip(1 - (np.abs(d) - w) / (1.6 * px), 0, 1)
    g = np.maximum.reduce([ln(r - .925, .0045), ln(r - .895, .0012), ln(r - .60, .0016), ln(r - .575, .0035), ln(r - .235, .002)])
    N = 12; s = math.tau / N; da = (a + s / 2) % s - s / 2; u, v = r * np.sin(da), r * np.cos(da)   # one sword per sector, tip inwards
    blade = (v > .30) & (v < .70); hw = .020 * np.clip((v - .30) / .10, 0, 1) ** .7
    g = np.maximum(g, np.clip(1 - (np.abs(u) - hw) / (1.6 * px), 0, 1) * blade * (.55 + .45 * (np.abs(u) > hw * .35)))
    g = np.maximum(g, np.clip(1 - (np.abs(v - .705 - np.abs(u) * .35) - .007 * (1 - np.abs(u) / .085)) / (1.6 * px), 0, 1) * (np.abs(u) < .085))
    g = np.maximum(g, ln(u, .006) * (v > .71) * (v < .80)); g = np.maximum(g, ln(np.hypot(u, v - .818) - .013, .004))
    t = 144; ta = (a * t / math.tau) % 1; g = np.maximum(g, ((np.abs(ta - .5) < .10) & (r > .905) & (r < .918)) * .8)
    db = (a) % s - s / 2; g = np.maximum(g, ln(np.abs(r * np.sin(db)) * 1.0 + np.abs(r * np.cos(db) - .42) * .28 - .020, .002) * .9)
    d4 = np.abs(((a / math.tau * 4) % 1) - .5); g = np.maximum(g, np.clip(1 - (d4 * r - .010 * np.clip((.22 - r) / .16, 0, 1)) / (2 * px), 0, 1) * (r < .22) * (r > .03))
    g = g.astype(F); C = ramp(g * .92) * 1.5 * g[..., None] + np.array([1, .06, .08], F) * (blur(g, 4) * .9 + blur(g, 16) * .8)[..., None]
    return straight((1 - np.exp(-C * 1.3)).astype(F) * (1 - sm(.955, .995, r))[..., None])
def Dust(w=1024, h=512):  # rolling wall for the shock ring: tiles sideways
    u, v = uv(w, h); A, B = noise3(beta=4.0, seed=51), noise3(beta=3.6, seed=52)
    wob, wou = .05 * tap(A, u * 3, v * .7, .2), .02 * tap(A, u * 3, v * .7, .7)
    n = tap(A, u * 4 + wou, (v + wob) * .8, .4) + .55 * tap(B, u * 7 + wou, (v + wob) * 1.5, .1) + .28 * tap(B, u * 14, v * 3, .5) + .13 * tap(B, u * 28, v * 6, .7)
    n = n / n.std(); top = .70 + .10 * n
    A_ = sm(.12, -.22, v - top) * sm(0, .04, v) * np.clip(.88 + .12 * n, 0, 1) * (1 - sm(.88, .99, v))
    lx = np.gradient(blur(np.hstack([n, n, n]), 3), axis=0)[:, w:2 * w]; sh = np.clip(.62 - lx * 5 + .12 * n, .18, 1.35)
    C = np.array([.50, .42, .42], F) * sh[..., None] + np.array([1, .15, .13], F) * (np.exp(-v / .15) * (.70 + .22 * n))[..., None]
    return np.dstack([np.clip(C, 0, 1), np.clip(A_, 0, 1)])
def Wind(w=512, h=512):  # torn streaks round the falling blade: tiles sideways, runs along v
    u, v = uv(w, h); A = noise3(beta=2.4, seed=61); B = noise3(beta=3.2, seed=62)
    s = tap(A, u * 4, v * .10, .2) + .6 * tap(A, u * 9, v * .16, .5) + .5 * tap(B, u * 2, v * .5, .3)
    g = np.clip((s - .55) / 1.7, 0, 1) ** 1.15 * sm(0, .10, v) * sm(1, .35, v)
    return np.dstack([np.ones((h, w, 3), F) * np.array([1, .88, .86], F), np.clip(g * 1.25, 0, 1)])
def Shaft(w=256, h=512):  # light falling through the hole, for a Beam
    u, v = uv(w, h); x = np.abs(u * 2 - 1); n = tap(noise3(beta=2.8, seed=71), u * 1.0, .2 + 0 * v, .4) + .5 * tap(noise3(beta=2.4, seed=72), u * 2, v, .4)
    return np.dstack([np.ones((h, w, 3), F), np.clip(np.exp(-(x / .38) ** 2) * (1 - sm(.7, 1, x)) * (.80 + .16 * n), 0, 1)])
def White(n=64): return np.ones((n, n, 3), F)
def Fall(w=256, h=256): return None
def Half(n=64): return np.ones((n, n, 3), F) * .5
for f in (Cloud, Cracks, Seal, Dust, Wind, Shaft, White):
    if not ONLY or f.__name__ in ONLY: png(f"{OUT}/{f.__name__}.png", f()); print("DREW", f.__name__)
