"""paint.py -- OUT [NAME...] : hand-painted surfaces that repeat without a seam (stone blocks, roof tiles, planks, plaster, paving ...).
Every picture is painted in grey between 0 (deep shade) and 1 (highlight): the game turns grey into colour with a ramp of three colours,
so one picture serves walls and roofs of every colour. Pictures that carry their own colours (rugs, paving with gold) are kept as they are.
Runs on Blender's own Python (numpy only)."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.expanduser("~/.claude/skills/roblox-vfx-pro/scripts")]
import kitio
from pil_lite import read_png, write_png

TAU = math.tau
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
MADE = {}


def picture(f):
    MADE[f.__name__] = f
    return f


# ------------------------------------------------------------------ noise that repeats
def cloud(h, w, size, seed, stretch=(1, 1), soft=1.6):
    """soft blotches about `size` points wide, repeating at the edges, mean 0 and spread 1. stretch: (across, down)"""
    r = np.random.default_rng(seed)
    f = np.fft.rfft2(r.standard_normal((h, w)))
    ky, kx = np.fft.fftfreq(h)[:, None] * stretch[1], np.fft.rfftfreq(w)[None, :] * stretch[0]
    k = np.hypot(ky, kx) * size
    f *= np.exp(-k ** soft * 2.2)
    f[0, 0] = 0
    a = np.fft.irfft2(f, (h, w))
    return a / max(a.std(), 1e-9)


def blur(a, s):
    h, w = a.shape[:2]
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2 * (math.pi * s) ** 2 * (kx ** 2 + ky ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * g, (h, w))


def strokes(h, w, n, length, wide, seed, angle=0.0, spread=.5, amp=.5, curve=.15):
    """brush strokes laid one over the other, repeating at the edges; every stroke has a value of its own around 0"""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for i in range(n):
        L, W = length * r.uniform(.6, 1.35), wide * r.uniform(.6, 1.4)
        a = angle + r.normal(0, spread)
        R = int(math.ceil(math.hypot(L, W) / 2)) + 2
        y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        v = v + curve * (u / L * 2) ** 2 * W * r.uniform(-1, 1)
        t = np.clip(u / L + .5, 0, 1)
        half = W / 2 * (.55 + .45 * np.sqrt(np.clip(np.sin(math.pi * np.clip(t * 1.1, 0, 1)), 0, 1)))
        hair = .72 + .28 * np.sin(v / W * 9 + r.uniform(0, 6)) * (.3 + .7 * t)                # the hairs of the brush show at the end
        m = sm(half + .8, half - 1.0, np.abs(v)) * sm(0, .08, t) * sm(1.0, .72, t) * hair
        cy, cx = r.integers(h), r.integers(w)
        iy, ix = np.arange(cy - R, cy + R + 1) % h, np.arange(cx - R, cx + R + 1) % w
        q = np.ix_(iy, ix)
        k = r.normal(0, amp)
        out[q] = out[q] * (1 - m * .72) + k * m * .72
    return out


def wrap(d, n):
    return (d + n / 2) % n - n / 2


# ------------------------------------------------------------------ stones, tiles, boards
def blocks(h, w, rows, seed, wide=(1.5, 2.6), gap=2.6, round_=9, wob=1.6, bevel=9, offset=None):
    """cut stones in courses. Gives (value of each stone, height towards the edge 0..1, along u 0..1, along v 0..1)"""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wx, wy = cloud(h, w, 60, seed + 1) * wob, cloud(h, w, 60, seed + 2) * wob
    X, Y = x + wx, (y + wy) % h
    ch = h / rows
    who, edge, U, V = np.zeros((h, w), int), np.zeros((h, w), np.float32), np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    n = 0
    for i in range(rows):
        cuts, t = [], 0.0
        while t < w - ch * wide[0] * .8:
            cuts.append(t)
            t += ch * r.uniform(*wide)
        cuts = np.array(cuts) * (w / t if t > w * 1.02 or t < w * .98 else 1)
        cuts = cuts / (cuts[-1] + (w - cuts[-1])) if len(cuts) else np.array([0.0])
        cuts = cuts * w + r.uniform(0, w)
        ends = np.roll(cuts, -1)
        ends[-1] += w
        row = (Y >= i * ch) & (Y < (i + 1) * ch)
        for a, b in zip(cuts, ends):
            m, half = (a + b) / 2, (b - a) / 2
            dx = np.abs(wrap(X - m, w))
            inside = row & (dx <= half)
            dy = np.abs(Y - (i + .5) * ch)
            qx, qy = dx - (half - gap / 2 - round_), dy - (ch / 2 - gap / 2 - round_)
            d = round_ - (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0))
            edge[inside] = d[inside]
            who[inside] = n
            U[inside] = (wrap(X - m, w)[inside] / half + 1) / 2
            V[inside] = ((Y - i * ch) / ch)[inside]
            n += 1
    return who, np.clip(edge / bevel, -1, 1), U, V, n


@picture
def Block(n=1024):
    """big pale cut stones for city walls and castles: 8 courses in one picture"""
    who, e, U, V, m = blocks(n, n, 8, 11, wide=(1.55, 2.5), gap=3.4, round_=9, bevel=13)
    r = np.random.default_rng(3)
    tone = r.normal(0, .045, m)[who]
    v = .70 + tone
    v += strokes(n, n, 1500, 120, 26, 5, 0.1, .5, .060)
    v += strokes(n, n, 900, 60, 13, 6, .3, .9, .050)
    v += (1 - V) * .05 - .03                                                              # light from above
    top = sm(.55, .16, e) * (V < .5) * sm(.0, .12, e)
    low = sm(.62, .10, e) * (V >= .5)
    left = sm(.5, .12, e) * (U < .10)
    v += top * .15 + left * .06 - low * .10
    chip = cloud(n, n, 16, 8) > 2.35
    v -= blur(chip.astype(float), 1.2) * .13 * (e > .4)
    v = np.where(e < .06, v * 0 + .30 + .03 * cloud(n, n, 12, 9), v)
    return blur(v, .55)


@picture
def Brick(n=512):
    """smaller, softer stones for ground floors and towers: 8 courses"""
    who, e, U, V, m = blocks(n, n, 8, 31, wide=(1.4, 2.2), gap=2.6, round_=7, bevel=8, wob=1.0)
    r = np.random.default_rng(4)
    v = .69 + r.normal(0, .06, m)[who] + strokes(n, n, 700, 60, 14, 5, .1, .6, .06)
    v += sm(.6, .15, e) * (V < .5) * .15 - sm(.62, .1, e) * (V >= .5) * .10
    v = np.where(e < .05, .31, v)
    return blur(v, .5)


@picture
def Plaster(n=512):
    """a smooth lime wall with the marks of a wide brush"""
    v = .74 + strokes(n, n, 520, 150, 46, 1, .2, .9, .040) + strokes(n, n, 420, 70, 20, 2, .5, 1.2, .034)
    v += cloud(n, n, 190, 3) * .013
    return blur(v, .9)


@picture
def Tile(n=512):
    """round-ended roof tiles in 8 rows of 8; every second row is moved by half a tile"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    rows, cols = 8, 8
    h, w = n / rows, n / cols
    r = np.random.default_rng(9)
    v = np.full((n, n), .16, np.float32)
    grain = strokes(n, n, 900, 46, 9, 4, math.pi / 2, .18, .075)
    # rows are painted from the bottom of the roof (last row) upwards, each one covers the head of the row below
    for i in list(range(rows - 1, -1, -1)) + [rows - 1]:
        for j in range(cols):
            cx = (j + .5 + (i % 2) * .5) * w
            dx = np.abs(wrap(x - cx, n))
            top = i * h
            t = ((y - top) % n) / h                                                       # 0 at the head of the tile, about 1.32 at its foot
            if i == rows - 1:
                pass
            half = w * .487
            foot = 1.0 + .30 * np.sqrt(np.clip(1 - (dx / half) ** 2, 0, 1))
            m = (dx < half) & (t < foot)
            q = r.normal(0, .055)
            u = dx / half
            col = .60 + q + .14 * (1 - u ** 2) - .10 * sm(.75, 1, u) + grain
            col += .17 * sm(.15, .05, foot - t) * sm(-.005, .02, foot - t)                 # the light rim at the foot
            col -= .26 * sm(.30, .0, t)                                                    # shade under the row above
            v = np.where(m, col, v)
    # rows overlap: the foot of a row hides the head of the next one, so do it once more in order, upper rows last
    out = np.full((n, n), .16, np.float32)
    r = np.random.default_rng(9)
    tones = r.normal(0, .06, (rows, cols))
    for i in range(rows - 1, -1, -1):
        for k in ((0,) if i < rows - 1 else (0,)):
            for j in range(cols):
                cx = (j + .5 + (i % 2) * .5) * w
                dx = np.abs(wrap(x - cx, n))
                t = ((y - i * h) % n) / h
                half = w * .487
                foot = 1.0 + .30 * np.sqrt(np.clip(1 - (dx / half) ** 2, 0, 1))
                m = (dx < half) & (t < foot)
                u = dx / half
                col = .60 + tones[i, j] + .13 * (1 - u ** 2) - .10 * sm(.75, 1, u) + grain
                col += .18 * sm(.15, .05, foot - t) * sm(-.005, .02, foot - t)
                col -= .28 * sm(.34, .02, t)
                out = np.where(m, col, out)
    # the last row's feet hang over the first row of the next copy
    i = rows - 1
    for j in range(cols):
        cx = (j + .5 + (i % 2) * .5) * w
        dx = np.abs(wrap(x - cx, n))
        t = (y + h) / h
        half = w * .487
        foot = 1.0 + .30 * np.sqrt(np.clip(1 - (dx / half) ** 2, 0, 1))
        m = (dx < half) & (t < foot) & (y < h)
        u = dx / half
        col = .60 + tones[i, j] + .13 * (1 - u ** 2) - .10 * sm(.75, 1, u) + grain + .18 * sm(.15, .05, foot - t)
        out = np.where(m, col, out)
    return blur(out, .55)


@picture
def Plank(n=512):
    """boards that run down the picture: 4 boards"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.random.default_rng(12)
    k = 4
    w = n / k
    X = (x + cloud(n, n, 90, 2) * .9) % n
    j = (X // w).astype(int) % k
    u = (X % w) / w
    v = .63 + np.array([.05, -.05, .03, -.02])[j]
    wave = cloud(n, n, 70, 7, (1, 6)) * 9                                                  # long slow bends along the board
    for f, a in ((.30, .10), (.62, .05)):
        ring = np.sin((u * w + wave) * f + np.array([0, 2.1, 4.4, 1.0])[j]) * .5 + .5
        v -= ring ** 4 * a
    v += strokes(n, n, 1100, 150, 8, 8, math.pi / 2, .04, .075)
    e = np.minimum(u, 1 - u) * w
    v += sm(9, 4, e) * sm(1.5, 3.4, e) * np.where(u < .5, .15, -.05)
    v = np.where(e < 2.0, .20, v)
    for a, cut in enumerate((.22, .71, .46, .93)):                                         # where one board ends and the next begins
        d = np.abs(wrap(y - cut * n, n))
        v = np.where((j == a) & (d < 1.7), .22, v)
        for s in (-12, 12):
            q = np.hypot(wrap(y - cut * n - s, n), (np.abs(u - .5) - .28) * w)
            v = np.where((j == a) & (q < 2.6), .28, v)
    return blur(v, .5)


@picture
def Grain(n=256):
    """one piece of wood, the grain runs down the picture"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    wave = cloud(n, n, 60, 7, (1, 6)) * 1.6
    v = .65 - .10 * (np.sin(x / n * TAU * 5 + wave) * .5 + .5) ** 4 - .05 * (np.sin(x / n * TAU * 11 + wave * 1.7) * .5 + .5) ** 4
    v += strokes(n, n, 380, 110, 7, 8, math.pi / 2, .04, .07)
    return blur(v, .5)


@picture
def Lacquer(n=256):
    """painted wood: the brush went along the grain, one only guesses the wood under it"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    wave = cloud(n, n, 60, 27, (1, 6)) * 1.2
    v = .70 - .030 * (np.sin(x / n * TAU * 4 + wave) * .5 + .5) ** 4
    v += strokes(n, n, 300, 120, 9, 28, math.pi / 2, .03, .034)
    return blur(v, .6)


@picture
def Marble(n=512):
    """polished pale stone with a few soft veins"""
    v = .80 + strokes(n, n, 260, 170, 60, 1, .8, .4, .022)
    a = cloud(n, n, 130, 4) + .35 * cloud(n, n, 46, 5)
    b = cloud(n, n, 170, 14) + .35 * cloud(n, n, 50, 15)
    v -= .13 * sm(.075, 0, np.abs(a)) * sm(-.4, 1.2, cloud(n, n, 150, 6)) + .07 * sm(.05, 0, np.abs(b)) * sm(-.2, 1.2, cloud(n, n, 150, 7))
    return blur(v, .7)


@picture
def Leaf(n=512):
    """small overlapping leaves for hedges and crowns: dark between, light at the tips"""
    r = np.random.default_rng(21)
    out = np.full((n, n), .20, np.float32)
    for i in range(2600):
        t = i / 2600
        L, W = r.uniform(26, 40) * (1.12 - .2 * t), r.uniform(13, 19)
        a = r.uniform(0, TAU)
        R = int(L) + 2
        y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        u, v = (x * math.cos(a) + y * math.sin(a)) / L + .5, (-x * math.sin(a) + y * math.cos(a)) / W
        half = np.clip(np.sin(math.pi * np.clip(u, 0, 1) ** .8), 0, 1) * .5
        m = (np.abs(v) < half) & (u > 0) & (u < 1)
        lit = .34 + .36 * t + r.normal(0, .05) + .16 * u + np.where(v > 0, .045, -.045) + .10 * sm(.86, 1.0, np.abs(v) / np.maximum(half, 1e-3))
        lit -= .08 * sm(.05, .02, np.abs(v))
        q = np.ix_(np.arange(-R, R + 1) + r.integers(n), np.arange(-R, R + 1) + r.integers(n))
        q = (q[0] % n, q[1] % n)
        out[q] = np.where(m, lit, out[q])
    return blur(out, .6)


@picture
def Rock(n=512):
    """a cliff: broad brush planes, layers that lie almost flat, dark cracks"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    v = .56 + strokes(n, n, 420, 150, 54, 3, .25, .35, .13) + strokes(n, n, 620, 70, 22, 4, 1.2, .5, .09)
    a = cloud(n, n, 120, 5, (2.6, .8)) + .16 * cloud(n, n, 36, 6, (2, .9))                # long layers, almost level
    line = sm(.05, .0, np.abs(a)) * sm(-.9, .4, cloud(n, n, 90, 9))
    v = v - .20 * line + .09 * sm(.0, .05, a) * sm(.22, .06, a) * sm(-.9, .4, cloud(n, n, 90, 9))
    return blur(v, .7)


@picture
def Bark(n=256):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    v = .52 + strokes(n, n, 420, 110, 13, 3, math.pi / 2, .10, .16)
    a = cloud(n, n, 34, 5, (1, 4))
    v -= .26 * sm(.20, 0, np.abs(a)) - .08 * sm(.2, .32, a) * sm(.6, .34, a)
    return blur(v, .6)


@picture
def Metal(n=256):
    v = .62 + strokes(n, n, 240, 110, 18, 3, .15, .25, .11) + strokes(n, n, 60, 90, 9, 4, .15, .2, .25)
    return blur(v, .6)


@picture
def Steel(n=256):
    """forged and brushed: fine lines along, a few scratches"""
    v = .66 + strokes(n, n, 520, 150, 5, 3, 0, .05, .07) + strokes(n, n, 60, 60, 2, 4, .5, 1.2, .10)
    return blur(v, .5)


@picture
def Cloth(n=512):
    """close woven: the threads show only from very near, what one sees are soft folds"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    v = .69 + strokes(n, n, 240, 180, 48, 3, math.pi / 2, .3, .045)
    v += .018 * np.sin(x / n * TAU * 84) * np.sin(y / n * TAU * 84)
    return blur(v, .4)


@picture
def Glass(n=256):
    """a window seen from outside: the sky in it, with two bright strokes. Runs from bottom to top, does not repeat"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    v = .40 + .34 * (1 - y)
    for c, w, k in ((.36, .10, .34), (.56, .035, .26), (1.12, .13, .30), (1.36, .04, .2)):
        d = np.abs(x + y * .75 - c)
        v += k * sm(w, w * .82, d)
    v += strokes(n, n, 60, 90, 30, 3, .9, .3, .03)
    return blur(np.clip(v, 0, 1), .5)


# ------------------------------------------------------------------ paving
@picture
def Slabs(n=1024):
    """large clean paving stones in straight rows, 8 x 8 with every second row moved: streets and squares"""
    who, e, U, V, m = blocks(n, n, 8, 41, wide=(1.5, 1.500001), gap=3.2, round_=7, bevel=10, wob=.8)
    r = np.random.default_rng(5)
    v = .72 + r.normal(0, .040, m)[who] + strokes(n, n, 1200, 100, 28, 5, .4, 1.2, .045) + strokes(n, n, 500, 40, 10, 7, .4, 1.2, .04)
    v += sm(.6, .18, e) * np.where((U + V) < 1, .10, -.06)
    v = np.where(e < .05, .40, v)
    return blur(v, .55)


@picture
def Cobble(n=512):
    """small rounded stones in fans, for lanes and yards"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.random.default_rng(8)
    g = 15
    P = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2) + .5) / g
    P = P + np.where((np.arange(g).repeat(g) % 2 == 1)[:, None], [.5 / g, 0], 0) + r.uniform(-.17, .17, (g * g, 2)) / g
    P = P % 1 * n
    best, second, who = np.full((n, n), 1e9), np.full((n, n), 1e9), np.zeros((n, n), int)
    for i, p in enumerate(P):
        d = np.hypot(wrap(x - p[0], n), wrap(y - p[1], n))
        near = d < best
        second = np.where(near, best, np.minimum(second, d))
        who = np.where(near, i, who)
        best = np.where(near, d, best)
    e = (second - best) / 2
    px, py = wrap(x - P[who][..., 0], n), wrap(y - P[who][..., 1], n)
    v = .66 + r.normal(0, .07, len(P))[who] + strokes(n, n, 700, 40, 12, 5, .4, 1.2, .05)
    v += sm(7, 2.5, e) * np.where(px + py < 0, .13, -.09)
    v = np.where(e < 1.9, .33, v)
    return blur(v, .5)


def ramp(v, dark, mid, light):
    h = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    v = np.clip(v, 0, 1)[..., None]
    a, b, c = h(dark), h(mid), h(light)
    return np.where(v < .7, a + (b - a) * v / .7, b + (c - b) * (v - .7) / .3)


@picture
def Runner(h=512, w=256):
    """a long red carpet with a pale border and gold thread: repeats along its length only"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    e = np.minimum(x, w - 1 - x) / w
    base = strokes(h, w, 700, 60, 14, 3, math.pi / 2, .4, .10)
    out = ramp(.64 + base, "6E1430", "B62A3C", "E4584E")
    gold = ramp(.72 + base * .8, "8A5A2A", "E2B45C", "FFE9A8")
    cream = ramp(.74 + base * .6, "B08A6A", "F0DDB4", "FFF6DC")
    dark = ramp(.45 + base, "4A0E26", "8A1C34", "B62A3C")
    out = np.where((e < .045)[..., None], dark, out)
    out = np.where(((e > .085) & (e < .10))[..., None], gold, out)
    out = np.where(((e > .185) & (e < .20))[..., None], gold, out)
    # a chain of diamonds between the two gold lines
    t = (y / h * 16) % 1 - .5
    d = np.abs(t) + np.abs(e - .1425) / .075
    out = np.where((d < .46)[..., None], cream, out)
    out = np.where((d < .20)[..., None], out * 0 + ramp(np.full((h, w), .62), "6E1430", "B62A3C", "E4584E"), out)
    # a quiet pattern in the middle
    u, q = (x / w - .5), (y / h * 4) % 1 - .5
    d = np.abs(q) + np.abs(u) / .42
    out = np.where(((d > .44) & (d < .475))[..., None], gold, out)
    d2 = np.hypot(q, u * 1.0 * w / (h / 4))
    out = np.where(((d2 < .10) & (d2 > .072))[..., None] | (d2 < .035)[..., None], gold, out)
    return np.stack([blur(out[..., i], .5) for i in range(3)], -1)


@picture
def Rug(n=512, cols=("23407C", "3C68B0", "7AA8E0")):
    """a round rug: rings, a star of eight points and petals"""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    base = strokes(n, n, 800, 60, 14, 3, .4, 1.2, .09)
    blue, gold = ramp(.62 + base, *cols), ramp(.72 + base * .8, "8A5A2A", "E2B45C", "FFE9A8")
    cream, red = ramp(.74 + base * .6, "B08A6A", "F0DDB4", "FFF6DC"), ramp(.62 + base, "6E1430", "B62A3C", "E4584E")
    out = blue
    out = np.where((r > .86)[..., None], red, out)
    out = np.where(((r > .83) & (r < .86))[..., None] | ((r > .95) & (r < .965))[..., None], gold, out)
    k = np.abs(((a / TAU * 24) % 1) - .5)
    out = np.where(((r > .885) & (r < .93) & (k < .3))[..., None], cream, out)
    star = np.abs(((a / TAU * 8 + .5) % 1) - .5) * 2
    out = np.where((r < .72 - .42 * star ** .8)[..., None], cream, out)
    out = np.where((r < .62 - .40 * star ** .8)[..., None], gold, out)
    out = np.where((r < .54 - .38 * star ** .8)[..., None], red, out)
    star2 = np.abs(((a / TAU * 8) % 1) - .5) * 2
    out = np.where(((r < .74 - .30 * star2) & (r > .70 - .30 * star2) & (r > .30))[..., None], gold, out)
    out = np.where((r < .10)[..., None], gold, out)
    return np.stack([blur(out[..., i], .5) for i in range(3)], -1)


def main(out, names):
    os.makedirs(out + "/paint", exist_ok=True)
    tex = []
    for n, f in MADE.items():
        if names and n not in names:
            continue
        a = np.clip(f(), 0, 1)
        write_png(f"{out}/paint/{n}.png", (a * 255 + .5).astype(np.uint8))
        print(n, a.shape, "from %.2f to %.2f, middle %.2f" % (a.min(), a.max(), a.mean()), flush=True)
        tex.append((n, a if a.ndim == 3 else np.repeat(a[..., None], 3, 2)))
    pack(out)


def pack(out):
    """all pictures into one kit; the game mixes the colours itself"""
    tex = []
    for n in MADE:
        a = np.asarray(read_png(f"{out}/paint/{n}.png"), float)[..., :3] / 255
        tex.append((n, a if n in ("Runner", "Rug") else np.repeat(a[..., :1], 3, 2)))
    for n in ("Signs", "Signs2", "Windows", "WindowsNight", "Deco", "Spines", "View", "ViewNight", "Rugs", "Wares", "Wares2", "Papers", "Inside", "Inside2", "Stained", "Heroes", "Saints", "Sacred", "Stars", "Mages", "Arcane", "Arcane2", "Dome", "Trade", "Trade2", "Royal1", "Royal2", "Arena1", "Mirror1", "Keeps", "Guildwin", "Guildmar", "Notices", "Lifewin", "Lifewin2", "Icevault", "Icebanner", "Meltpool", "Meltflow", "Lavabed", "Icedoor", "Icerose", "Icerunner", "Fortbanner", "Forgebanner", "Fortrose", "Fortrunner", "Grandwin", "Grandfrieze", "Grandsilk", "Grandart", "Grandart2", "Grandrug", "Manorfrieze", "Manorwin", "Seaview"):                                                     # painted by Codex (art/icons), cut to size with sips
        if os.path.exists(f"{out}/paint/{n}.png"):
            tex.append((n, np.asarray(read_png(f"{out}/paint/{n}.png"), float)[..., :3] / 255))
    kitio.write(out + "/Paint.kit", "Paint", [], textures=tex)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1:])
