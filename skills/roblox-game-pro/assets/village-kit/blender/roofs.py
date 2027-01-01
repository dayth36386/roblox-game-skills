"""roofs.py : one pitch for every roof (6 up on 5 in), so that slopes, gables, dormers and chimneys of any house fit each other.
A slope piece is 10 long and reaches from the eave to the ridge; it comes for houses 20, 30 and 40 deep. The frame of a slope, a gable and a verge is
that of the wall under it, at the height of the wall's top. Rows of tiles lie half over the joint, so one does not see where a piece ends."""
from core import *
from walls import piece, PIECES, Hole, glazing, band, band_in, reveal, bar, bow, knee, HALF

PITCH, OVER, VERGE = 1.2, 2.6, 2.3
TILE, ROW = 2.5, 2.05


def zs(u):
    """height of the roof over the top of the wall, u = how far in from the wall"""
    return .95 + PITCH * u + (.08 * (1 - u) ** 2 if u < 1 else 0)


class Way:
    """a curve one can walk along by length"""
    def __init__(s, P):
        s.P = np.asarray(P, float)
        s.L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))])
        s.len = s.L[-1]

    def __call__(s, t):
        return np.array([np.interp(t, s.L, s.P[:, i]) for i in range(s.P.shape[1])])

    def dir(s, t):
        return unit(s(min(t + .05, s.len)) - s(max(t - .05, 0)))


def eaveway(h):
    u = np.concatenate([np.linspace(-OVER, 1.2, 9), [h]])
    return Way([(a, zs(a)) for a in u])


def tile(s, S, N, x0, x1, t0, row, lo=None, hi=None, thick=.34, tag=None, over=.36, round_=.22):
    """one tile between x0 and x1 with its foot at t0. S(x, t) gives the place, N(x, t) the way up; lo and hi cut it off"""
    m, hw = (x0 + x1) / 2, (x1 - x0) / 2 * .975
    lift, tw = s.r.uniform(-.03, .05), s.r.uniform(-.03, .03)
    top, low = [], []
    for a, q in ((-1, 1), (-1, round_), (-.62, .05), (0, 0), (.62, .05), (1, round_), (1, 1)):
        t = t0 + row * (1 + over) * q + tw * a * (1 - q)
        x = m + a * hw
        lo_, hi_ = (lo(t) if callable(lo) else lo), (hi(t) if callable(hi) else hi)
        x = max(x, lo_) if lo_ is not None else x
        x = min(x, hi_) if hi_ is not None else x
        n = N(x, t)
        p = S(x, t) + n * (.05 + (thick + lift) * (1 - q) + .10 * (1 - a * a) * (.35 + .65 * (1 - q)))
        top.append(p)
        low.append(p - n * (thick * .95 * (.12 + .88 * (1 - q))))
    P = np.array(top + low)
    F = [(0, 1, 2, 3, 4, 5, 6)] + [(i, i + 7, i + 8, i + 1) for i in range(1, 5)] + [(0, 7, 8, 1), (5, 12, 13, 6)]
    nn = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, 6))
    if nn @ N(m, t0 + row * .5) < 0:
        F = [f[::-1] for f in F]
    k = 1 + s.r.uniform(-.09, .08)
    s.raw(P, F, tag or ("tile", "tile", "tile2", "tile3")[s.r.integers(4)], [k] + [k * .90] * (len(F) - 1), np.concatenate([[.90, 1.0, 1.05, 1.07, 1.05, 1.0, .90], [.72] * 7]))


def rows_of(L):
    n = max(2, round(L / ROW))
    return n, L / n


def cap(s, A, B, r=.86, tag="cap", up=(0, 0, 1), m=8):
    """a half round tile from A to B, a little wider at B"""
    A, B = np.asarray(A, float), np.asarray(B, float)
    T = unit(B - A)
    u = unit(np.asarray(up, float) - T * (T @ np.asarray(up, float)))
    x = np.cross(u, T)
    V = []
    for p, q in ((A, r * .90), (A + (B - A) * .12, r), (B - (B - A) * .06, r * 1.07), (B, r)):
        V += [p + x * math.cos(a) * q + u * (math.sin(a) * q * .95 - .40) for a in np.linspace(-.35, math.pi + .35, m)]
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(3) for j in range(m - 1)]
    F += [tuple(range(m))[::-1], tuple(3 * m + j for j in range(m))]
    n = np.cross(np.array(V[1]) - V[0], np.array(V[m]) - V[0])
    if n @ (np.array(V[0]) - A) < 0:
        F = [f[::-1] for f in F]
    s.raw(V, F, tag, 1 + s.r.uniform(-.05, .08))


# ==================================================================== slopes
def slope(s, h, u0=None):
    W = eaveway(h)
    S = lambda x, t: np.array([x, *W(t)])

    def N(x, t):
        d = W.dir(t)
        return np.array([0, -d[1], d[0]])
    n, row = rows_of(W.len)
    first = 0                                                # the rows are those of the whole slope, so the pieces meet without a gap
    while u0 is not None and W((first + .6) * row)[0] < u0:
        first += 1
    for j in range(first, n):
        for i in range(4):
            c = -5 + TILE * (i + (.5 if j % 2 == 0 else 0))
            tile(s, S, N, c - TILE / 2, c + TILE / 2, j * row, row)
    # underside: boards on rafters, a gutter board, the plate on the wall
    k = 6
    ts = np.concatenate([np.linspace(.05, W.len * .30, 4), [W.len - .02]]) if first == 0 else np.array([first * row + .3, W.len - .02])
    V = [S(x, t) - N(0, t) * .30 for t in ts for x in (-5, 5)]
    s.raw(V, [(2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3)[::1] for i in range(len(ts) - 1)], "under", .96, grain=(1, 0, 0))
    if u0 is not None:
        s.ramp(-5, 5, u0, zs(u0) + .5, h, zs(h) + .5, .8)
        return
    for x in (-3.33, 0, 3.33):
        P = [S(x, t) - N(0, t) * .62 for t in np.concatenate([np.linspace(.12, 5.0, 6), [W.len - .3]])]
        s.sweep(P, .52, .66, "beam", up=(0, 0, 1))
    y, z = W(0)
    s.fbox(-5, 5, y - .10, y + .12, z - .62, z + .02, "beam2", bev=.06)
    s.fbox(-5, 5, -.42, .34, -.05, .30, "beam2", bev=0)
    s.ramp(-5, 5, -OVER, zs(-OVER) + .5, h, zs(h) + .5, .8)


for h_ in (10, 15, 20):
    def f(s, h=h_):
        slope(s, h)
    f.__name__ = f"Slope{h_ * 2}"
    f.__doc__ = f"half of a roof over a house {h_ * 2} deep"
    piece()(f)


@piece()
def SlopeHigh30(s):
    """only the upper part of the slope of a house 30 deep, from 9.4 on: behind a tower that stands in the roof"""
    slope(s, 15, 9.4)


@piece()
def SlopeIn20(s):
    """no eave: for the end of a roof 20 wide that runs into another roof"""
    slope(s, 10, 0.0)


@piece()
def SlopeIn30(s):
    """no eave: where another roof comes out of this one"""
    slope(s, 15, 0.0)


@piece()
def Ridge(s):
    """10 studs of ridge tiles; its origin lies on the ridge"""
    for i in range(4):
        cap(s, (-5 + 2.5 * i, 0, .05), (-5 + 2.5 * (i + 1) + .22, 0, .05))
    s.fbox(-5, 5, -.35, .35, -1.35, -.55, "beam2", bev=.06)


# ==================================================================== gables
def gableskin(s, h, y, out, tag, hole=None, drop=.32):
    top = lambda x: zs(h - abs(x)) - drop
    xs = list(np.linspace(-h, h, round(2 * h / 1.25) + 1))
    if hole:
        xs = sorted([x for x in xs if abs(x - hole.x) > hole.R + .05] + list(np.linspace(hole.x - hole.R, hole.x + hole.R, 15)))
    for a, b in zip(xs[:-1], xs[1:]):
        m = (a + b) / 2
        segs = [(0, 0, top(a), top(b))]
        if hole and abs(m - hole.x) < hole.R:
            c = lambda x: math.sqrt(max(hole.R ** 2 - (x - hole.x) ** 2, 0))
            zc = hole.z + hole.R
            segs = [(0, 0, zc - c(a), zc - c(b)), (zc + c(a), zc + c(b), top(a), top(b))]
        for z0, z1, z2, z3 in segs:
            n = max(1, round(max(z2 - z0, z3 - z1) / 2.6))
            V = [(x, y, p + (q - p) * i / n) for i in range(n + 1) for x, p, q in ((a, z0, z2), (b, z1, z3))]
            F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
            s.raw(V, F if out < 0 else [f[::-1] for f in F], tag)


def roundwin(s, hole, wood="beam", glass=True, spokes=8):
    x, z, R = hole.x, hole.z + hole.R, hole.R
    n = 24
    A = np.arange(n + 1) / n * TAU
    for y0, y1, r0, r1, t in ((-.92, -.2, 0, .62, wood), (.2, .60, 0, .5, wood), (-.16, .16, -.26, 0, "ivory")):
        q = [(R + r0, y1), (R + r0, y0), (R + r1, y0), (R + r1, y1)]
        V = [(x + r * math.cos(a), y, z + r * math.sin(a)) for a in A for r, y in q]
        F = [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j) for i in range(n) for j in range(4)]
        al = R * A
        uv = [[(j * .5, al[i]), (j * .5 + .5, al[i]), (j * .5 + .5, al[i + 1]), (j * .5, al[i + 1])] for i in range(n) for j in range(4)]
        s.raw(V, [f[::-1] for f in F], t, [1.06 if j == 1 else .96 for i in range(n) for j in range(4)], uv=uv)
    s.raw([(x + R * math.cos(a), y, z + R * math.sin(a)) for y in (-.3, .3) for a in A], [(i, i + 1, n + 2 + i, n + 1 + i)[::-1] for i in range(n)], "beam2")
    for i in range(spokes):
        a = TAU * i / spokes
        r0 = R * .42 if i % 2 else 0
        s.beam((x + r0 * math.cos(a), 0, z + r0 * math.sin(a)), (x + R * math.cos(a), 0, z + R * math.sin(a)), .14, .22, "ivory", bev=0)
    with s.at(x, -.02, z):
        s.ringtube(R * .42, .10, "gold", 16, 5)
    P = [(x + R * math.cos(a), 0, z + R * math.sin(a)) for a in A[:-1]]
    q = tuple(range(n))
    s.raw(P, [q], "pane")
    s.raw([(a, .02, c) for a, b, c in P], [q[::-1]], "pane")


def gable(s, h):
    rise = zs(h)
    R = {10: 1.75, 15: 2.3, 20: 2.7}[h]
    hole = Hole(0, {10: 3.0, 15: 5.0, 20: 7.4}[h], 2 * R, 2 * R, R)
    for y, out, t in ((-.30, -1, "wall"), (.30, 1, "inner")):
        gableskin(s, h, y, out, t, hole)
    roundwin(s, hole)
    zc = hole.z + R
    s.fbox(-h, h, -.78, -.2, -.05, .85, "beam2")
    top = lambda x: zs(h - abs(x)) - .75
    for q in (-1, 1):
        s.beam((q * (h - .1), -.48, top(h - .1) - .15), (0, -.48, top(0) - .15), 1.0, .50, "beam2", up=(0, -1, 0))
        s.beam((q * (h - .5), .50, top(h - .5) - .15), (0, .50, top(0) - .15), .9, .40, "beam", up=(0, 1, 0))
    lines = []
    if h == 10:
        lines = [(q * 2.55, .85, q * 2.55, top(2.55) - .2) for q in (-1, 1)] + [(q * 6.0, .85, q * 6.0, top(6.0) - .2) for q in (-1, 1)] + [(-2.2, 7.7, 2.2, 7.7)]
        s.bows = [(q * 2.95, .85, q * 2.7, 2.6) for q in (-1, 1)]
    if h == 15:
        z1 = 4.3
        lines = [(-(15 - (z1 - .3) / 1.2), z1, 15 - (z1 - .3) / 1.2, z1), (-5.0, 10.6, 5.0, 10.6)]
        lines += [(q * x, a, q * x, top(x) - .2 if b is None else b) for q in (-1, 1) for x, a, b in ((3.2, .85, None), (7.6, .85, None), (11.2, .85, None))]
        lines += [(0, .85, 0, 3.9), (0, 11.0, 0, top(0) - .6)]
        s.bows = [(q * 7.2, 4.6, -q * 3.5, 3.6) for q in (-1, 1)] + [(q * 2.8, .85, -q * 2.3, 2.9) for q in (-1, 1)] + [(q * 8.0, .85, q * 2.8, 2.9) for q in (-1, 1)]
    if h == 20:
        z1, z2 = 6.2, 14.2
        lines = [(-(20 - (z1 - .3) / 1.2), z1, 20 - (z1 - .3) / 1.2, z1), (-(20 - (z2 - .3) / 1.2), z2, 20 - (z2 - .3) / 1.2, z2)]
        lines += [(q * x, a, q * x, top(x) - .2 if b is None else b) for q in (-1, 1) for x, a, b in ((3.8, .85, None), (8.4, .85, None), (13.0, .85, None), (16.6, .85, None))]
        lines += [(0, .85, 0, 5.8), (0, 14.6, 0, top(0) - .6)]
        s.bows = [(q * 8.0, 6.6, -q * 3.6, 4.6) for q in (-1, 1)] + [(q * 3.4, .85, -q * 2.9, 4.4) for q in (-1, 1)] + [(q * 4.2, .85, q * 3.7, 4.4) for q in (-1, 1)] + [(q * 13.4, .85, q * 2.7, 3.6) for q in (-1, 1)]
    for a, b, c, d in lines:
        bar(s, a, b, c, d, .8, .32)
    for x, z, rx, rz in s.bows:
        bow(s, x, z, rx, rz, .66, .26)
    # what runs up to the ridge behind it: collar and king post one sees from the room
    zc = hole.z + 2 * R + .9
    x = h - (zc + .6 - .95) / PITCH
    if x > .8:
        s.fbox(-x, x, .2, .66, zc, zc + .7, "beam", bev=.07)
    n = 5
    for i in range(n):
        a, b = zs(h) * i / n, zs(h) * (i + 1) / n
        w = h - max((a + b) / 2 - .95, 0) / PITCH
        s.hit(-w, w, -.45, .45, a, b)


for h_ in (10, 15, 20):
    def f(s, h=h_):
        gable(s, h)
    f.__name__ = f"Gable{h_ * 2}"
    f.__doc__ = f"the wall under the end of a roof {h_ * 2} wide, with a round window"
    piece()(f)


def verge(s, h):
    """the rim of a roof before its gable: tiles, a carved board, purlins, a golden finial"""
    W = eaveway(h)
    n, row = rows_of(W.len)
    for q in (-1, 1):
        S = lambda d, t: np.array([q * (h - W(t)[0]), -d, W(t)[1]])

        def N(d, t):
            v = W.dir(t)
            return np.array([q * v[1], 0, v[0]])
        for j in range(n):
            if j % 2 == 0:
                R = [(0, 2.5)]
            else:
                R = [(1.25, 3.75)] + ([(-1.25, 1.25)] if q < 0 else [])
            for a, b in R:
                tile(s, S, N, a, b, j * row, row, None, VERGE)
        ts = np.concatenate([np.linspace(.05, W.len * .3, 4), [W.len - .02]])
        V = [S(d, t) - N(0, t) * .30 for t in ts for d in (0, VERGE)]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ts) - 1)]
        c = np.cross(V[1] - V[0], V[2] - V[0])
        s.raw(V, F if c[2] < 0 else [f[::-1] for f in F], "under", .92, grain=(0, 1, 0))
        P = [S(VERGE + .16, t) - N(0, t) * .28 for t in np.concatenate([np.linspace(-.0, 4.6, 7), np.linspace(6, W.len + .15, 5)])]
        s.sweep(P, .46, 1.30, "beam2", up=N(0, W.len / 2))
        P = [p + np.array([0, -.30, 0]) - N(0, W.len * .5) * .12 for p in P]
        s.sweep(P[1:], .20, .46, "painted", up=N(0, W.len / 2))
        a = S(VERGE + .16, 0) - N(0, 0) * .30
        s.prism([(a[0] + .86 * math.cos(b), a[2] + .86 * math.sin(b)) for b in np.arange(14) / 14 * TAU], a[1] - .42, a[1] + .36, "beam2", .10, back=True)
        s.prism([(a[0] + .42 * math.cos(b), a[2] + .42 * math.sin(b)) for b in np.arange(10) / 10 * TAU], a[1] - .56, a[1] - .3, "gold", .08)
        for u in ([h * .5] if h < 15 else [h * .36, h * .70]):
            z = zs(u) - .95
            s.fbox(q * (h - u) - .42, q * (h - u) + .42, -VERGE - .05, .2, z - .55, z + .35, "beam", bev=.08)
        s.fbox(q * h - .5, q * h + .5, -VERGE - .05, .2, -.62, .18, "beam", bev=.08)
    z = zs(h)
    s.fbox(-.45, .45, -VERGE - .1, .2, z - 1.75, z - .75, "beam", bev=.08)
    cap(s, (0, .0, z + .05), (0, -VERGE - .55, z + .05))
    y = -VERGE - .16
    s.box((0, y - .10, z - .55), (.92, .42, .92), "beam2", roll=45, bev=.12)
    s.box((0, y - .46, z - .55), (.50, .16, .50), "gold", roll=45, bev=.10)
    with s.at(0, y + .2, z + .72):
        s.lathe([(.50, -.35), (.55, 0), (.26, .28), (.22, .62), (.50, .95), (.58, 1.30), (.42, 1.68), (.14, 2.05), (.12, 2.9), (.02, 3.7)], "gold", 8)
    with s.at(0, y - .1, z - 2.05):
        s.lathe([(.03, -1.2), (.24, -.92), (.30, -.62), (.14, -.30), (.34, 0), (.36, .5)], "beam2", 8)


for h_ in (10, 15, 20):
    def f(s, h=h_):
        verge(s, h)
    f.__name__ = f"Verge{h_ * 2}"
    f.__doc__ = f"the rim of a roof {h_ * 2} wide"
    piece()(f)


# ==================================================================== little roofs
def lean(s, x0, x1, y0, y1, z0, z1, tilew=2.0, row_=1.5, ends=True):
    """tiles from (y0, z0) up to (y1, z1) against a wall, its two ends closed with a board"""
    W = Way([(y0, z0), (y0 + (y1 - y0) * .35, z0 + (z1 - z0) * .28), (y1, z1)])
    S = lambda x, t: np.array([x, *W(t)])
    N = lambda x, t: np.array([0, -W.dir(t)[1], W.dir(t)[0]])
    n = max(2, round(W.len / row_))
    row = W.len / n
    m = max(1, round((x1 - x0) / tilew))
    w = (x1 - x0) / m
    for j in range(n):
        off = .5 if j % 2 else 0
        for i in range(m + (1 if off else 0)):
            a = x0 + (i - off) * w
            tile(s, S, N, a, a + w, j * row, row, x0, x1, .26, over=.30 if j < n - 1 else .06)
    s.raw([(x0, y0 + .1, z0 - .18), (x1, y0 + .1, z0 - .18), (x1, y1, z1 - .3), (x0, y1, z1 - .3)], [(3, 2, 1, 0)], "under", .9, grain=(1, 0, 0))
    s.fbox(x0, x1, y0 - .06, y0 + .12, z0 - .42, z0 - .0, "beam2", bev=.05)
    if ends:
        for x, q in ((x0, -1), (x1, 1)):
            s.sweep([S(x, t) - N(x, t) * .12 for t in np.linspace(0, W.len, 6)], .24, .55, "beam2", up=(0, 0, 1))
            V = [(x, y0 + .3, z0 - .1), (x, y1, z0 - .1), (x, y1, z1 - .1)]
            s.raw(V, [(0, 1, 2) if q > 0 else (2, 1, 0)], "beam3")


@piece()
def Pent(s):
    """a little roof on brackets over a door: 10 wide, 4.6 deep"""
    lean(s, -4.7, 4.7, -5.0, -.45, 11.6, 14.6)
    for q in (-1, 1):
        x = q * 4.0
        knee(s, x, 11.45, 4.2, 5.0)
    s.fbox(-4.6, 4.6, -4.75, -4.25, 11.1, 11.6, "beam", bev=.08)


@piece()
def Dormer(s):
    """a small house on the roof. It stands on the slope: its foot in front is at (0, 0, 0), the slope climbs 1.2 for each stud back"""
    W2, H1 = 3.0, 5.0
    main = lambda y: PITCH * y
    hole = Hole(0, 1.0, 3.6, 4.0, 1.2)
    top = lambda x: H1 + PITCH * (W2 - abs(x))
    n = 12
    xs = np.unique(np.concatenate([np.linspace(-W2, W2, 7), np.linspace(-hole.R, hole.R, 9)]))
    for a, b in zip(xs[:-1], xs[1:]):
        m = (a + b) / 2
        segs = [(-1.6, -1.6, top(a), top(b))]
        if abs(m) < hole.R:
            segs = [(-1.6, -1.6, hole.z, hole.z), (hole.top(a), hole.top(b), top(a), top(b))]
        for p, q, r, t in segs:
            s.raw([(a, 0, p), (b, 0, q), (b, 0, t), (a, 0, r)], [(0, 1, 2, 3)], "wall")
    reveal(s, hole, 0, .5, "beam2")
    glazing(s, hole, "ivory", 0, (1, 2), y=.25, t=.14, f=.26)
    band(s, hole, .45, -.40, .1, "beam")
    s.raw([(-2.6, 1.6, 0), (2.6, 1.6, 0), (2.6, 1.6, 6.4), (-2.6, 1.6, 6.4)], [(0, 1, 2, 3)], "linen", .82)
    s.fbox(-2.4, 2.4, -.72, .1, .62, 1.0, "beam", bev=.08)
    s.fbox(-2.5, 2.5, -.50, .1, -1.2, .64, "beam2", bev=.08)
    for q in (-1, 1):
        s.fbox(q * (W2 - .55), q * (W2 + .12), -.34, .5, -1.6, H1 + .1, "beam", bev=.08)
        s.beam((q * (W2 + .1), -.14, H1 - .1), (0, -.14, top(0) - .45), .6, .42, "beam2", up=(0, -1, 0))
        yb = H1 / PITCH + .3
        V = [(q * W2, 0, -.6), (q * W2, 0, H1 + .3), (q * W2, yb, H1 + .3), (q * W2, .5, 0)]
        c = np.cross(np.subtract(V[1], V[0]), np.subtract(V[2], V[0]))[0] * q
        s.raw(V, [(0, 1, 2, 3) if c > 0 else (3, 2, 1, 0)], "wall2")
    s.fbox(-W2, W2, -.30, .2, H1 - .1, H1 + .4, "beam2", bev=.06)
    ov, fr = .95, -1.1
    A = Way([(-ov, H1 + .35 - PITCH * ov * .78), (.6, H1 + .35 + .6 * PITCH), (W2, H1 + .35 + W2 * PITCH)])
    nr = max(2, round(A.len / 1.55))
    row = A.len / nr
    back = (A(A.len)[1] + 1.0) / PITCH
    for q in (-1, 1):
        S = lambda d, t: np.array([q * (W2 - A(t)[0]), d, A(t)[1]])
        N = lambda d, t: np.array([q * A.dir(t)[1], 0, A.dir(t)[0]])
        for j in range(nr):
            m = 6
            for i in range(m):
                a = fr + 1.9 * (i - (.5 if j % 2 else 0))
                z = A((j + .3) * row)[1]
                if main(a + .3) > z + .3:
                    continue
                tile(s, S, N, a, a + 1.9, j * row, row, fr, None, .26)
        P = [S(fr - .1, t) - N(0, t) * .16 for t in np.linspace(0, A.len + .1, 6)]
        s.sweep(P, .34, .72, "beam2", up=N(0, A.len / 2))
        V = [S(d, t) - N(0, t) * .22 for t in (.05, A.len) for d in (fr, 1.2)]
        c = np.cross(V[1] - V[0], V[2] - V[0])
        s.raw(V, [(0, 1, 3, 2) if c[2] < 0 else (2, 3, 1, 0)], "under", .9)
    z = A(A.len)[1]
    y, L = fr - .35, (z + .4) / PITCH + .4
    k = 4
    for i in range(k):
        cap(s, (0, y + (L - y) * (i + 1) / k + .2, z), (0, y + (L - y) * i / k, z), .62)
    with s.at(0, fr - .1, z + .35):
        s.lathe([(.30, -.2), (.34, .05), (.14, .25), (.30, .55), (.34, .80), (.10, 1.15), (.02, 1.9)], "gold", 8)


# ==================================================================== towers
@piece()
def Spire(s):
    """the roof of a tower of two by two cells: 20 x 20, hollow slopes, 32 high"""
    R0, H = 12.4, 32.0
    v = np.linspace(0, 1, 60)
    rad_ = R0 * (.46 * (1 - v) + .54 * (1 - v) ** 4)
    W = Way(np.stack([rad_, -.62 + (H + .62) * v ** 1.0], 1))
    n = round(W.len / 2.1)
    row = W.len / n
    for q in range(4):
        with s.at(yaw=90 * q):
            S = lambda x, t: np.array([x, -W(t)[0], W(t)[1]])

            def N(x, t):
                d = W.dir(t)
                return np.array([0, -d[1], -d[0]])
            for j in range(n):
                r = W((j + .4) * row)[0]
                if r < .5:
                    continue
                m = max(1, round(2 * r / 2.35))
                w = 2 * r / m
                off = .5 if j % 2 else 0
                lim = lambda t: W(min(t, W.len))[0]
                for i in range(m + (1 if off else 0)):
                    a = -r + (i - off) * w
                    tile(s, S, N, a, a + w, j * row, row, lambda t: -lim(t), lim, .34 if r > 3 else .24)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        k = 15
        ts = np.linspace(-.1, W.len * .985, k)
        for i in range(k - 1):
            A, B = W(max(ts[i + 1], 0)), W(max(ts[i], 0))
            p, q = np.array([sx * A[0], sy * A[0], A[1]]), np.array([sx * B[0], sy * B[0], B[1]])
            q = q + unit(q - p) * .22
            f = .84 if i < 9 else .62
            cap(s, p, q, f, up=(sx, sy, .9), m=7)
        e = np.array([sx * (R0 + .25), sy * (R0 + .25), -.35])
        with s.at(*e):
            s.lathe([(.10, -.75), (.42, -.35), (.46, .1), (.26, .5), (.05, .85)], "gold", 8)
    e = R0 - .1
    for q in range(4):
        with s.at(yaw=90 * q):
            s.fbox(-e, e, -e - .02, -e + .26, -1.25, -.62, "beam2", bev=.06)
            s.raw([(-e, -e, -.95), (e, -e, -.95), (9.5, -9.5, -.95), (-9.5, -9.5, -.95)], [(3, 2, 1, 0)], "under", .95, grain=(0, 1, 0))
            for x in (-7.5, -2.5, 2.5, 7.5):
                with s.at(x, -10.4, -.95, yaw=-90):
                    s.prism([(0, 0), (0, -2.6), (.4, -2.4), (1.3, -.9), (1.75, 0)], -.36, .36, "beam", .07, back=True)
    s.raw([(-10, -10, -.05), (10, -10, -.05), (10, 10, -.05), (-10, 10, -.05)], [(3, 2, 1, 0)], "under", .92, grain=(1, 0, 0))
    for y in (-6, 0, 6):
        s.fbox(-9.6, 9.6, y - .5, y + .5, -.85, -.03, "beam", bev=.08)
    with s.at(0, 0, H - 1.0):
        s.lathe([(.95, -.6), (1.05, 0), (.50, .5), (.42, 1.2), (.95, 1.9), (1.10, 2.6), (.80, 3.3), (.24, 3.9), (.18, 5.6)], "gold", 10)
        P = [((1.75 if i % 2 == 0 else .66) * math.sin(TAU * i / 8), (1.75 if i % 2 == 0 else .66) * math.cos(TAU * i / 8)) for i in range(8)]
        with s.at(0, 0, 6.8):
            s.prism(P, -.20, .20, "gold", .10, back=True)
    m = 6
    for i in range(m):
        a, b = W(W.len * i / m), W(W.len * (i + 1) / m)
        w = (a[0] + b[0]) / 2
        s.hit(-w, w, -w, w, max(a[1], 0), b[1])


TR = 4.3


@piece()
def TurretFoot(s):
    """a round bracket that carries a corner tower; its top is at the floor of the storey, the corner of the house in its middle"""
    n = 16
    prof = [(.35, -8.6), (.62, -8.2), (.55, -7.6), (1.0, -7.0), (1.25, -6.0), (2.0, -4.6), (2.1, -4.1), (3.0, -2.8), (3.15, -2.2), (4.0, -1.1), (4.55, -.75), (4.65, -.1), (4.45, 0)]
    s.lathe(prof, ["gold", "stone2", "stone3", "stone", "stone", "stone3", "stone", "stone3", "stone", "stone3", "beam2", "beam2"], n, cap=False)
    s.hit(-2.2, 2.2, -2.2, 2.2, -4.6, 0)


@piece()
def TurretBody(s):
    """one storey of a corner tower: eight sides with a window each"""
    turret(s)


@piece()
def TurretOut(s):
    """the same, but the room lies behind it towards +x +y: only the sides outside of the house"""
    turret(s, True)


def turret(s, room=False):
    r = TR
    a0 = math.pi / 8
    c = [(r / math.cos(a0) * math.cos(a), r / math.cos(a0) * math.sin(a)) for a in (np.arange(8) + .5) * TAU / 8]
    wide = 2 * r * math.tan(a0)
    for i in range(8):
        if room and i == 3:
            continue
        with s.at(yaw=i * 45):
            with s.at(0, -r, 0):
                h = Hole(0, 3.6, 2.2, 7.0, 1.1)
                w = wide / 2
                if room and i in (2, 4):                                                  # half of it, up to the wall of the house
                    a, b = (-w, -.35) if i == 2 else (.35, w)
                    from walls import skin
                    skin(s, 0, -1, "wall", None, a, b, 0, 14, 2.0)
                    for z0, z1, d in ((0, .9, .38), (13.0, 14.0, .38), (11.4, 12.0, .24)):
                        s.fbox(a, b, -d, .1, z0, z1, "beam2")
                    continue
                skin2(s, -w, w, 0, 14, h)
                reveal(s, h, 0, .5, "beam2")
                glazing(s, h, "ivory", 0, (1, 3), y=.25, f=.22, t=.12)
                band(s, h, .36, -.34, .1, "beam")
                s.fbox(-1.5, 1.5, -.55, .1, 3.2, 3.6, "beam", bev=.07)
                s.fbox(-w, w, -.38, .1, 0, .9, "beam2")
                s.fbox(-w, w, -.38, .1, 13.0, 14.0, "beam2")
                s.fbox(-w + .1, w - .1, -.24, .1, 11.4, 12.0, "beam", bev=.06)
                s.fbox(-1.15, 1.15, -.22, .1, 1.2, 2.7, "painted", bev=.08)
                s.raw([(-w, 1.7, 0), (w, 1.7, 0), (w, 1.7, 14), (-w, 1.7, 14)], [(0, 1, 2, 3)], "linen", .80)
    for x, y in c:
        if room and x > .5 and y > .5:
            continue
        a = math.degrees(math.atan2(y, x))
        s.box((x, y, 7), (.36, .36, 6.98), "beam", yaw=a, bev=.10)
    if room:
        s.hit(-r * .72, r * .72, -r * .72, 0, 0, 14)
        s.hit(-r * .72, 0, -r * .72, r * .72, 0, 14)
    else:
        s.hit(-r * .72, r * .72, -r * .72, r * .72, 0, 14)


def skin2(s, x0, x1, z0, z1, h):
    from walls import skin
    skin(s, 0, -1, "wall", h, x0, x1, z0, z1, 3.0)


@piece()
def TurretCap(s):
    """the pointed hat of a corner tower, 20 high"""
    R0, H = 6.3, 20.0
    v = np.linspace(0, 1, 50)
    W = Way(np.stack([R0 * (.50 * (1 - v) + .50 * (1 - v) ** 4), -.55 + (H + .55) * v], 1))
    n = round(W.len / 1.75)
    row = W.len / n
    for j in range(n):
        r = W((j + .4) * row)[0]
        if r < .32:
            continue
        m = max(6, round(TAU * r / 1.9))
        S = lambda a, t: np.array([W(t)[0] * math.cos(a), W(t)[0] * math.sin(a), W(t)[1]])

        def N(a, t):
            d = W.dir(t)
            return np.array([d[1] * math.cos(a), d[1] * math.sin(a), -d[0]])
        for i in range(m):
            a = TAU * (i + (.5 if j % 2 else 0)) / m
            tile(s, S, N, a, a + TAU / m, j * row, row, None, None, .28 if r > 2 else .2)
    s.lathe([(R0 - .5, -.98), (R0 - .1, -1.0), (R0 - .02, -.55), (R0 - .4, -.40)], "beam2", 24, cap=False)
    s.raw([((TR - .3) * math.cos(a), (TR - .3) * math.sin(a), -.7) for a in np.arange(24) / 24 * TAU] + [((R0 - .3) * math.cos(a), (R0 - .3) * math.sin(a), -.9) for a in np.arange(24) / 24 * TAU],
          [(24 + i, 24 + (i + 1) % 24, (i + 1) % 24, i)[::-1] for i in range(24)], "under", .95)
    with s.at(0, 0, H - .8):
        s.lathe([(.62, -.5), (.70, 0), (.30, .4), (.28, .9), (.66, 1.4), (.74, 1.9), (.5, 2.5), (.16, 2.9), (.12, 4.4), (.02, 5.4)], "gold", 8)
    for i, w in enumerate((4.2, 2.4, 1.3)):
        s.hit(-w, w, -w, w, i * 6.5, (i + 1) * 6.5)


@piece()
def Chimney(s):
    """ten studs of chimney; pile them up"""
    n = 7
    for i in range(n):
        a, b = 10 * i / n, 10 * (i + 1) / n
        for j in range(4):
            with s.at(yaw=90 * j):
                e = .55 if i % 2 else -.55
                s.fbox(-1.7 if not i % 2 else -.72, .72 if not i % 2 else 1.7, -1.7, -.8, a + .02, b - .02, ("brick", "brick2", "brick3", "brick")[s.r.integers(4)], bev=.10)
    s.fbox(-1.55, 1.55, -1.55, 1.55, 0, 10, "mortar", bev=0)
    s.hit(-1.7, 1.7, -1.7, 1.7, 0, 10)


@piece()
def ChimneyTop(s):
    s.box((0, 0, .35), (2.15, 2.15, .35), "stone3", bev=.12)
    s.box((0, 0, 1.0), (1.85, 1.85, .35), "stone", bev=.10)
    s.box((0, 0, 1.55), (2.25, 2.25, .24), "stone3", bev=.10)
    for x in (-.85, .85):
        with s.at(x, 0, 1.78):
            s.lathe([(.62, 0), (.52, .35), (.48, 1.5), (.66, 1.7), (.66, 1.95), (.44, 1.95), (.40, .9)], "clay", 10, cap=False)
    s.hit(-2.1, 2.1, -2.1, 2.1, 0, 1.8)
    s.spot("smoke", (.85, 0, 4.0))


@piece()
def Valley20(s):
    """where a roof 20 wide runs into another: a gutter of tiles from the inner corner of the walls up to the ridge. It runs to -x +y"""
    n, w = 9, 1.05
    for i in range(n):
        a, b = -1.2 + 11.1 * i / n, -1.2 + 11.1 * (i + 1) / n + .22
        q = 1 / math.sqrt(2)
        up = .56
        P = []
        for t, dz in ((a, .16), (b, .0)):
            for k in (-w, 0, w):
                z = zs(max(t, 0)) + (0 if t > 0 else 1.0 * t) + 1.2 * abs(k) * q * .92 + up + dz
                P.append((-t + k * q, t + k * q, z))
        s.raw(P, [(0, 1, 4, 3), (1, 2, 5, 4)], "tile", .88)
        s.raw([(x, y, z - (.14 if j < 3 else 0)) for j, (x, y, z) in enumerate([P[0], P[1], P[2], P[0], P[1], P[2]])], [(0, 1, 4, 3), (1, 2, 5, 4)], "tile", .7)
