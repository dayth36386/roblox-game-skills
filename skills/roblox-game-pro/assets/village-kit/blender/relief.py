"""relief.py -- OUT [NAME...] : how high and how rough the painted surfaces are (blender/paint.py), so that light and shine fall on every stone,
tile and board. Writes out/Relief.kit: N_Block = the slopes of Block (OpenGL way round), R_Block = its roughness, M_Metal = what is metal.
Runs on Blender's own Python (numpy only)."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kitio
import paint
from paint import TAU, blocks, blur, cloud, read_png, sm, strokes, wrap, write_png

MADE = {}
SHEET = []


def surface(f):
    MADE[f.__name__] = f
    return f


def grey(name, out):
    return np.asarray(read_png(f"{out}/paint/{name}.png"), float)[..., 0] / 255


def stones(n, args, tilt, rough, seed, dome=.25, **k):
    """height of cut stones: rounded edges, every stone lies a little differently, hewn faces"""
    who, e, U, V, m = blocks(n, n, *args, **k)
    r = np.random.default_rng(seed)
    a, b, c = (r.normal(0, tilt, m)[who] for _ in range(3))
    face = sm(0, 1, np.clip(e, 0, 1)) ** .8
    h = face * (1 + dome * np.sin(math.pi * np.clip(U, 0, 1)) * np.sin(math.pi * np.clip(V, 0, 1)) + a * (U - .5) * 2 + b * (V - .5) * 2 + c * .7)
    h += face * rough * (cloud(n, n, 46, seed + 1) * .45 + cloud(n, n, 15, seed + 2) * .33 + cloud(n, n, 5, seed + 3) * .22)
    pit = sm(1.7, 2.6, cloud(n, n, 7, seed + 4)) + sm(2.0, 2.8, cloud(n, n, 17, seed + 5))
    h -= face * pit * rough * 1.0
    return h, face, who, m, r


# every function gives (height, how many points deep one unit is, roughness, metal or None)
@surface
def Block(out, n=1024):
    h, face, who, m, r = stones(n, (8, 11), .10, .13, 71, wide=(1.55, 2.5), gap=3.4, round_=9, bevel=13)
    return h, 9.0, .80 + .06 * cloud(n, n, 40, 3) + .12 * (1 - face) - r.uniform(0, .16, m)[who] * face, None


@surface
def Brick(out, n=512):
    h, face, who, m, r = stones(n, (8, 31), .12, .16, 72, wide=(1.4, 2.2), gap=2.6, round_=7, bevel=8, wob=1.0)
    return h, 6.0, .86 + .05 * cloud(n, n, 30, 3) + .1 * (1 - face) - r.uniform(0, .1, m)[who] * face, None


@surface
def Slabs(out, n=1024):
    h, face, who, m, r = stones(n, (8, 41), .05, .07, 73, dome=.06, wide=(1.5, 1.500001), gap=3.2, round_=7, bevel=10, wob=.8)
    worn = cloud(n, n, 150, 5)
    return h, 7.0, .66 - .10 * sm(-.3, 1.4, worn) + .05 * cloud(n, n, 30, 3) + .2 * (1 - face) - r.uniform(0, .14, m)[who] * face, None


@surface
def Cobble(out, n=512):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.random.default_rng(8)
    g = 15
    P = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2) + .5) / g
    P = P + np.where((np.arange(g).repeat(g) % 2 == 1)[:, None], [.5 / g, 0], 0) + r.uniform(-.17, .17, (g * g, 2)) / g
    P = P % 1 * n
    best, second = np.full((n, n), 1e9), np.full((n, n), 1e9)
    for p in P:
        d = np.hypot(wrap(x - p[0], n), wrap(y - p[1], n))
        second = np.where(d < best, best, np.minimum(second, d))
        best = np.minimum(best, d)
    e = (second - best) / 2
    h = np.sqrt(np.clip(e / 13, 0, 1)) + .10 * cloud(n, n, 20, 4) + .05 * cloud(n, n, 6, 5)
    return blur(h, .7), 8.0, .74 + .14 * sm(5, 1, e) + .05 * cloud(n, n, 30, 6), None


@surface
def Plaster(out, n=512):
    h = strokes(n, n, 520, 150, 46, 1, .2, .9, .30) + strokes(n, n, 420, 70, 20, 2, .5, 1.2, .26) + .22 * cloud(n, n, 34, 4) + .07 * cloud(n, n, 5, 5)
    pit = sm(2.4, 3.1, cloud(n, n, 7, 6))
    return blur(h, 1.7) - pit * .20, 2.2, .90 + .03 * cloud(n, n, 40, 7), None


@surface
def Tile(out, n=512):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    rows, cols = 8, 8
    hh, w = n / rows, n / cols
    r = np.random.default_rng(9)
    lift = r.normal(0, .07, (rows, cols))
    H = np.zeros((n, n), np.float32)
    for turn, i in enumerate(list(range(rows - 1, -1, -1)) + [rows - 1]):
        for j in range(cols):
            dx = np.abs(wrap(x - (j + .5 + (i % 2) * .5) * w, n))
            t = ((y - i * hh) % n) / hh
            if turn == rows:                                                                   # only the feet that hang over the next copy
                t = np.where(y < hh * .5, t, 9)
            half = w * .487
            u = dx / half
            foot = 1.0 + .30 * np.sqrt(np.clip(1 - u ** 2, 0, 1))
            m = (dx < half) & (t < foot)
            z = .25 + .55 * t / 1.3 + .34 * (1 - u ** 2) + lift[i, j] * t - .30 * sm(.09, .0, foot - t) - .15 * sm(.86, 1, u)
            H = np.where(m, z, H)
    H += .03 * cloud(n, n, 12, 5) + .02 * cloud(n, n, 5, 6)
    return blur(H, .8), 15.0, .62 + .07 * cloud(n, n, 30, 3) + .2 * sm(.35, .15, H), None


@surface
def Plank(out, n=512):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    k, r = 4, np.random.default_rng(12)
    w = n / k
    X = (x + cloud(n, n, 90, 2) * .9) % n
    j = (X // w).astype(int) % k
    u = (X % w) / w
    e = np.minimum(u, 1 - u) * w
    h = sm(.5, 9, e) * (1 + np.array([.10, -.12, .05, -.04])[j] + (u - .5) * np.array([.2, -.24, .16, -.2])[j])
    wave = cloud(n, n, 70, 7, (1, 6)) * 9
    for f, a in ((.30, .20), (.62, .12)):
        h -= (np.sin((u * w + wave) * f + np.array([0, 2.1, 4.4, 1.0])[j]) * .5 + .5) ** 4 * a
    h += .10 * cloud(n, n, 8, 9, (.25, 3.0))
    for a, cut in enumerate((.22, .71, .46, .93)):
        d = np.abs(wrap(y - cut * n, n))
        h = np.where(j == a, h - .9 * sm(3.4, .6, d), h)
        for s in (-12, 12):
            q = np.hypot(wrap(y - cut * n - s, n), (np.abs(u - .5) - .28) * w)
            h = np.where(j == a, h + .35 * sm(4.4, 2.6, q), h)
    return blur(h, .5), 5.0, .70 + .08 * cloud(n, n, 12, 5, (.3, 3)) + .2 * sm(3, 1, e), None


@surface
def Grain(out, n=256):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    wave = cloud(n, n, 60, 7, (1, 6)) * 1.6
    h = -.55 * (np.sin(x / n * TAU * 5 + wave) * .5 + .5) ** 4 - .32 * (np.sin(x / n * TAU * 11 + wave * 1.7) * .5 + .5) ** 4 + .20 * cloud(n, n, 6, 9, (.25, 3.0))
    return blur(h, .5), 2.6, .64 + .07 * cloud(n, n, 10, 5, (.3, 3)), None


@surface
def Lacquer(out, n=256):
    """paint on wood: smooth, a soft shine, the grain hardly shows"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    wave = cloud(n, n, 60, 27, (1, 6)) * 1.2
    h = -.20 * (np.sin(x / n * TAU * 4 + wave) * .5 + .5) ** 4 + .12 * cloud(n, n, 7, 29, (.25, 3.0)) + .10 * cloud(n, n, 40, 30, (.6, 2.0))
    return blur(h, .7), 1.7, .46 + .06 * cloud(n, n, 14, 25, (.3, 3)), None


@surface
def Marble(out, n=512):
    a = cloud(n, n, 130, 4) + .35 * cloud(n, n, 46, 5)
    h = .10 * cloud(n, n, 90, 8) + .05 * cloud(n, n, 14, 9) - .12 * sm(.03, 0, np.abs(a))
    return h, 2.6, .46 + .07 * cloud(n, n, 60, 3), None


@surface
def Metal(out, n=256):
    """beaten metal: hardly any relief, soft and shiny"""
    h = .16 * cloud(n, n, 60, 3) + .05 * cloud(n, n, 26, 4)
    return h, 1.2, .30 + .06 * sm(-.5, 2, cloud(n, n, 50, 5)), np.full((n, n), .30)             # all metal it would only mirror the blue sky: olive gold


@surface
def Steel(out, n=256):
    """forged and brushed iron: this one does mirror the sky, that is what makes it cold"""
    lines = strokes(n, n, 520, 150, 5, 3, 0, .05, .30)
    h = .22 * cloud(n, n, 44, 13) + .5 * lines
    return h, 1.3, .34 + .10 * sm(-.5, 2, cloud(n, n, 50, 15)) + .30 * np.abs(lines), np.full((n, n), .78)


@surface
def Pane(out, n=512):
    """old window glass: the light on it swims a little"""
    h = .5 * cloud(n, n, 120, 7, (1.3, .8)) + .06 * cloud(n, n, 34, 8, (1.5, .7))
    return h, 1.6, np.full((n, n), .04), None


@surface
def Cloth(out, n=512):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    a, b = np.sin(x / n * TAU * 84), np.sin(y / n * TAU * 84)
    h = .10 * np.maximum(a, 0) * (b > 0) + .10 * np.maximum(b, 0) * (b <= 0) + 1.5 * cloud(n, n, 92, 4, (1.6, .7)) + .35 * cloud(n, n, 40, 14, (.6, 1.8))
    return blur(h, .5), 2.0, .90 + .04 * cloud(n, n, 60, 6), None


def _painted(name, deep, soft, rough):
    def f(out):
        v = grey(name, out)
        return blur(v, soft) * 3 + (v - blur(v, 14)) * 1.5, deep, np.full(v.shape, rough) - (v - v.mean()) * .15, None
    f.__name__ = name
    return f


def rockface(n=512):
    """broken rock: big faces that lean every way, ledges, cracks. (height, crack)"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.random.default_rng(83)
    x_, y_ = (x + 13 * cloud(n, n, 60, 84) + 4 * cloud(n, n, 16, 85)) % n, (y + 13 * cloud(n, n, 60, 86) + 4 * cloud(n, n, 16, 87)) % n
    h, edge = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    for m, much, sx in ((22, 1.0, 1.0), (90, .42, .8)):                                          # large blocks, and the pieces that broke off them
        P = r.uniform(0, n, (m, 2))
        a, b, c = r.normal(0, .9, m), r.normal(-.35, .8, m), r.normal(0, .55, m)
        best, second, who = np.full((n, n), 1e9, np.float32), np.full((n, n), 1e9, np.float32), np.zeros((n, n), int)
        for i, p in enumerate(P):
            d = np.hypot(wrap(x_ - p[0], n) * sx, wrap(y_ - p[1], n))
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            who = np.where(near, i, who)
            best = np.where(near, d, best)
        u, v = wrap(x_ - P[who, 0], n) / n * math.sqrt(m), wrap(y_ - P[who, 1], n) / n * math.sqrt(m)
        h += much * (a[who] * u + b[who] * v + c[who])
        edge = np.maximum(edge, much * sm(5.5, .6, (second - best) / 2))
    rough = np.abs(cloud(n, n, 34, 88)) * .30 + np.abs(cloud(n, n, 13, 89)) * .16 + cloud(n, n, 5, 90) * .06
    return blur(h - rough, .8) - blur(edge, .7) * .55, edge


@surface
def Rock(out, n=512):
    h, edge = rockface(n)
    return h, 6.0, .88 + .06 * edge, None


for _n, _d, _s, _r in (("Leaf", 2.4, .8, .80), ("Bark", 4.0, .8, .92)):
    MADE[_n] = _painted(_n, _d, _s, _r)


@surface
def Lifebark(out):
    """the bark of the Tree of Life: painted in its colours (tools/lifeart.py), ropes of wood with deep furrows"""
    h = grey("Lifebark_h", out)
    return h, 20.0, .95 - .12 * h, None


@surface
def Elderbark(out):
    """the bark of the giants in the old wood: the same ropes, calmer (tools/elderbark.py)"""
    h = grey("Elderbark_h", out)
    return h, 12.0, .96 - .08 * h, None


def carved(name, deep, stone=.42):
    """a carving in its own colours (tools/carved.py): the gold shines like Metal, the stone or the enamel round it as rough as `stone` says"""
    def f(out):
        h, gold = grey(name + "_h", out), grey(name + "_g", out)
        return h, deep, stone + (.30 - stone) * gold + .10 * (.6 - h), .30 * gold
    MADE[name] = f


CARVED = dict(Liftcol=("DDA93F", 15.0, .34), Liftband=("DDA93F", 15.0, .24), Stairside=("EFE3CE", 15.0, .44), Forgeplate=("B9772E", 15.0, .36), Forgeband=("B9772E", 15.0, .34), Icecarve=("D5DEF2", 15.0, .44),
              Iceshaft=("D5DEF2", 15.0, .42))
for _n, (_, _d, _r) in CARVED.items():
    carved(_n, _d, _r)


# ------------------------------------------------------------------ what is painted over the plain colour: shade, light, stains, a tone for every stone
class Layer:
    """a see-through picture, painted one coat after the other"""
    def __init__(s, shape):
        s.c, s.a = np.zeros((*shape, 3)), np.zeros(shape)

    def coat(s, colour, a):
        a = np.clip(a, 0, 1) * np.ones(s.a.shape)
        c = np.asarray(colour, float) / 255
        n = a + s.a * (1 - a)
        s.c = (c * a[..., None] + s.c * (s.a * (1 - a))[..., None]) / np.maximum(n, 1e-6)[..., None]
        s.a = n
        return s


DARK, LIGHT = (58, 44, 74), (255, 255, 255)


def shade(v, dark=.78, light=.5, tone=DARK, top=LIGHT, mid=.7):
    """the brush work in grey, as shade and light"""
    q = Layer(v.shape)
    q.coat(tone, np.clip((1 - v / mid) * dark, 0, 1))
    q.coat(top, np.clip((v - mid) / (1 - mid) * light, 0, 1))
    return q


def tones(q, who, m, face, seed, much=.16, colours=((206, 150, 84), (120, 128, 176), (214, 140, 128), (255, 246, 226), (96, 84, 104))):
    """every stone a little different in colour, as they come out of the quarry"""
    r = np.random.default_rng(seed)
    pick, a = r.integers(0, len(colours), m), np.abs(r.normal(0, much, m)).clip(0, much * 2.4)
    c = np.array(colours, float)[pick][who]
    a = a[who] * face
    n = a + q.a * (1 - a)
    q.c = (c / 255 * a[..., None] + q.c * (q.a * (1 - a))[..., None]) / np.maximum(n, 1e-6)[..., None]
    q.a = n
    return q


def cracks(n, seed, size, wide=.03, much=1.0):
    a = cloud(n, n, size, seed) + .30 * cloud(n, n, size * .3, seed + 1)
    return sm(wide, 0, np.abs(a)) * sm(much, much + .9, cloud(n, n, size * 1.4, seed + 2))


def L_stones(name, args, seed, much, **k):
    def f(out):
        v = grey(name, out)
        n = v.shape[0]
        who, e, U, V, m = blocks(n, n, *args, **k)
        face = sm(.05, .5, e)
        q = shade(v, .70, .5)
        tones(q, who, m, face, seed, much)
        q.coat((150, 112, 70), .16 * sm(.4, 2.0, cloud(n, n, 90, seed + 1, (1.6, .7))) * face)                         # rain has washed over it
        q.coat((74, 66, 96), .20 * sm(.7, 2.2, cloud(n, n, 60, seed + 2)))
        q.coat((62, 48, 70), .55 * cracks(n, seed + 3, n / 9, .022, .7) * face)
        q.coat((255, 250, 238), .24 * sm(1.5, 2.6, cloud(n, n, 6, seed + 4)) * face)                                   # crystals in the stone
        q.coat((66, 52, 78), .11 * sm(1.8, 2.8, cloud(n, n, 5, seed + 5)) * face)
        return q
    return f


def L_Cobble(out):
    v = grey("Cobble", out)
    n = v.shape[0]
    q = shade(v, .72, .45)
    big = cloud(n, n, 34, 31)
    q.coat((196, 146, 92), .16 * sm(.4, 1.6, big)).coat((104, 116, 170), .18 * sm(.4, 1.6, -big))
    q.coat((96, 132, 66), .30 * sm(.30, .12, v) * sm(.2, 1.2, cloud(n, n, 90, 32)))
    return q


def L_Plaster(out):
    v = grey("Plaster", out)
    n = v.shape[0]
    q = shade(v, 1.0, .5, mid=.72)
    a = cloud(n, n, 120, 41)
    q.coat((214, 160, 96), .10 * sm(.1, 1.8, a)).coat((130, 132, 186), .10 * sm(.1, 1.8, -a))
    q.coat((150, 116, 92), .10 * sm(.6, 2.2, cloud(n, n, 44, 42, (1.8, .5))))
    q.coat((92, 74, 92), .26 * cracks(n, 43, n / 5, .010, 1.2))
    return q


def L_Tile(out):
    v = grey("Tile", out)
    n = v.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    rows = cols = 8
    h, w = n / rows, n / cols
    who = np.zeros((n, n), int)
    for turn, i in enumerate(list(range(rows - 1, -1, -1)) + [rows - 1]):
        for j in range(cols):
            dx = np.abs(wrap(x - (j + .5 + (i % 2) * .5) * w, n))
            t = ((y - i * h) % n) / h
            if turn == rows:
                t = np.where(y < h * .5, t, 9)
            u = dx / (w * .487)
            who = np.where((u < 1) & (t < 1.0 + .30 * np.sqrt(np.clip(1 - u ** 2, 0, 1))), i * cols + j, who)
    q = shade(v, .85, .42)
    tones(q, who, rows * cols, np.ones((n, n)), 51, .17, ((255, 214, 120), (108, 40, 70), (70, 52, 96), (255, 190, 150), (150, 60, 50)))
    q.coat((255, 246, 214), .20 * sm(1.6, 2.6, cloud(n, n, 8, 52)))
    q.coat((60, 44, 70), .26 * sm(1.4, 2.6, cloud(n, n, 9, 53)))
    q.coat((150, 168, 96), .30 * sm(1.9, 2.5, cloud(n, n, 22, 54)))
    return q


def _wood(name, seed, k):
    def f(out):
        v = grey(name, out)
        n = v.shape[0]
        q = shade(v, .60, .26, (66, 34, 30), (255, 236, 208), .66)
        fine = cloud(n, n, 5, seed, (.12, 3.0))
        q.coat((54, 28, 24), .15 * sm(.5, 2.0, fine)).coat((255, 230, 190), .10 * sm(.7, 2.2, -fine))
        q.coat((104, 58, 40), .15 * sm(.2, 1.8, cloud(n, n, 60, seed + 1, (1, 4))))
        return q
    return f


def L_Marble(out):
    n = 512
    v = grey("Marble", out)
    q = shade(v, .75, .35, (84, 80, 116), mid=.80)
    a = cloud(n, n, 110, 61) + .35 * cloud(n, n, 34, 62)
    q.coat((112, 112, 156), .34 * sm(.045, 0, np.abs(a)) * sm(0, 1.6, cloud(n, n, 120, 63)))
    q.coat((206, 162, 104), .22 * sm(.030, 0, np.abs(cloud(n, n, 140, 64) + .3 * cloud(n, n, 40, 65))) * sm(.2, 1.6, cloud(n, n, 120, 66)))
    q.coat((176, 170, 200), .10 * sm(.3, 2, cloud(n, n, 80, 67)))
    return q


def L_Metal(out):
    n = 256
    q = Layer((n, n))
    q.coat((60, 34, 30), .14 * sm(-.2, 2.2, cloud(n, n, 62, 3))).coat((255, 255, 255), .16 * sm(.2, 2.4, -cloud(n, n, 62, 3)))
    return q


def L_Steel(out):
    n = 256
    q = Layer((n, n))
    q.coat((24, 28, 48), .30 * sm(-.2, 2.2, cloud(n, n, 62, 13))).coat((255, 255, 255), .20 * sm(.2, 2.4, -cloud(n, n, 62, 13)))
    q.coat((255, 255, 255), .55 * np.clip(strokes(n, n, 60, 60, 2, 4, .5, 1.2, .5), 0, 1))
    return q


def L_Pane(out):
    """see-through: how white it is says how much one sees of the sky in it"""
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    t = (x + y) % 1
    band = lambda a, b, s: sm(a - s, a + s, t) * sm(-b - s, -b + s, -t)
    q = Layer((n, n))
    q.c[:] = (.93, .98, 1.0)
    fade = .45 + .55 * sm(-1.0, 1.0, cloud(n, n, 150, 12))                                  # the streaks come and go along the pane
    q.a[:] = .05 + fade * (.40 * band(.10, .27, .012) + .30 * band(.305, .345, .008) + .22 * band(.64, .76, .02)) + .03 * sm(-1, 2, cloud(n, n, 90, 9))
    return q


def L_Cloth(out):
    v = grey("Cloth", out)
    n = v.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    q = shade(v, .75, .35)
    q.coat((40, 28, 52), .07 * (np.sin(x / n * TAU * 84) * np.sin(y / n * TAU * 84) > .2))
    return q


def L_Lacquer(out):
    """the edges of the brush strokes, and here and there the dust of a few years"""
    v = grey("Lacquer", out)
    n = v.shape[0]
    q = shade(v, .62, .22, (44, 32, 62), (255, 250, 240), .69)
    q.coat((40, 28, 50), .09 * sm(.6, 2.2, cloud(n, n, 5, 96, (.14, 3.0)))).coat((255, 250, 240), .07 * sm(.8, 2.4, cloud(n, n, 6, 97, (.14, 3.0))))
    return q


def L_Leaf(out):
    return shade(grey("Leaf", out), .92, .45, (24, 52, 62), (255, 252, 190), .62)


def L_Rock(out):
    n = 512
    h, edge = rockface(n)
    hollow = h - blur(h, 26)
    q = Layer((n, n))
    q.coat(DARK, np.clip(-hollow * .30, 0, .42)).coat((255, 250, 238), np.clip(hollow * .20, 0, .30))
    q.coat((52, 40, 62), .48 * edge)
    q.coat((120, 126, 168), .16 * sm(.2, 1.6, cloud(n, n, 120, 80)))
    q.coat((190, 142, 96), .18 * sm(.3, 1.8, cloud(n, n, 90, 81, (.6, 2)))).coat((112, 140, 74), .22 * sm(1.0, 2.2, cloud(n, n, 50, 82)))
    return q


def L_Bark(out):
    return shade(grey("Bark", out), .95, .45, (48, 28, 34), (255, 232, 196), .60)


def L_Lifebark(out, base=(201, 152, 104), name="Lifebark"):
    """as see-through as it can be over the colour of the part, so that the shade baked into the points still shows"""
    t = np.asarray(read_png(f"{out}/paint/{name}_c.png"), float)[..., :3] / 255
    b = np.array(base) / 255
    need = np.where(t < b, (b - t) / b, (t - b) / (1 - b)).max(-1)
    a = np.clip(need * 1.05, .42, 1)
    q = Layer(a.shape)
    q.c, q.a = np.clip((t - b * (1 - a[..., None])) / a[..., None], 0, 1), a
    return q


LAYER = dict(Block=L_stones("Block", (8, 11), 21, .15, wide=(1.55, 2.5), gap=3.4, round_=9, bevel=13), Brick=L_stones("Brick", (8, 31), 24, .17, wide=(1.4, 2.2), gap=2.6, round_=7, bevel=8, wob=1.0),
             Slabs=L_stones("Slabs", (8, 41), 27, .10, wide=(1.5, 1.500001), gap=3.2, round_=7, bevel=10, wob=.8), Cobble=L_Cobble, Plaster=L_Plaster, Tile=L_Tile, Plank=_wood("Plank", 91, 4), Grain=_wood("Grain", 94, 1), Lacquer=L_Lacquer,
             Marble=L_Marble, Metal=L_Metal, Steel=L_Steel, Pane=L_Pane, Cloth=L_Cloth, Leaf=L_Leaf, Rock=L_Rock, Bark=L_Bark, Lifebark=L_Lifebark,
             Elderbark=lambda out: L_Lifebark(out, (164, 140, 116), "Elderbark"))
for _n, (_c, _, _) in CARVED.items():
    LAYER[_n] = lambda out, n=_n, c=_c: L_Lifebark(out, [int(c[i:i + 2], 16) for i in (0, 2, 4)], n)
SHOW = dict({n: q[0] for n, q in CARVED.items()}, Lifebark="C99868", Elderbark="A48C74", Block="FFF6E8", Brick="F09A7C", Slabs="FFF4E2", Cobble="E9DCC8", Plaster="FFE6BE", Tile="E8713C", Plank="C08850", Grain="A9683A", Lacquer="42A6A6", Marble="FFFBF2", Metal="F8C448", Steel="B4BECC", Pane="5A7080", Cloth="C23A48", Leaf="7CC04A", Rock="B9AFA8", Bark="9A7050")


def slopes(h, deep):
    """the picture of the slopes. Red leans to the right, green leans up"""
    h = h * deep
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    N = np.stack([-dx, dy, np.ones_like(h)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return N * .5 + .5


def main(out, names=()):
    tex = []
    for n, f in MADE.items():
        h, deep, rough, metal = f(out)
        N = slopes(h, deep)
        R = np.clip(rough, .05, 1)
        q = LAYER[n](out)
        tex.append(("L_" + n, np.dstack([np.clip(q.c, 0, 1), np.clip(q.a, 0, 1)])))
        base = np.array([int(SHOW[n][i:i + 2], 16) / 255 for i in (0, 2, 4)])
        lit = np.clip(((N * 2 - 1) @ np.array([-.45, .55, .70])), 0, 1)[..., None] * 1.05 + .30                              # a look at it in slanting light
        seen = np.clip((base * (1 - q.a[..., None]) + q.c * q.a[..., None]) * lit, 0, 1)
        k = 512 // N.shape[0] if N.shape[0] < 512 else 1
        if n == next(iter(MADE)):
            SHEET.clear()
        SHEET.append(np.tile(seen, (k, k, 1))[:512, :512])
        tex.append(("N_" + n, N))
        tex.append(("R_" + n, np.repeat(R[..., None], 3, 2)))
        if metal is not None:
            tex.append(("M_" + n, np.repeat(np.clip(metal, 0, 1)[..., None], 3, 2)))
        write_png(f"{out}/paint/_relief_{n}.png", (np.hstack([N, np.repeat(R[..., None], 3, 2)]) * 255 + .5).astype(np.uint8))
        print(n, h.shape, "steepest %.2f" % np.abs(N[..., :2] * 2 - 1).max(), "mean lean %.3f" % np.hypot(N[..., 0] * 2 - 1, N[..., 1] * 2 - 1).mean(), "rough %.2f..%.2f" % (R.min(), R.max()), flush=True)
    kitio.write(out + "/Relief.kit", "Relief", [], textures=tex)
    while len(SHEET) % 5:
        SHEET.append(np.ones((512, 512, 3)))
    write_png(f"{out}/paint/_surfaces.png", (np.vstack([np.hstack(SHEET[i:i + 5]) for i in range(0, len(SHEET), 5)]) * 255 + .5).astype(np.uint8))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
