"""walls.py : walls, posts, floors, stairs, doors and what hangs on a wall.
THE GRID: a cell is 10 x 10 studs, a storey is 14 from floor to floor, a wall stands with its middle ON the grid line. A wall piece has its
origin in the middle of the cell edge at floor height and looks to -y; floors and stairs have it in the middle of the cell. The ground lies 1.2
below the ground floor. Posts stand on the grid points and cover every joint."""
from core import *

HALF, HIGH = 5.0, 14.0
FACE = .30                                  # how far the plaster lies from the grid line
PIECES = {}


def piece(ground=False, **k):
    def f(fn):
        PIECES[fn.__name__] = (fn, dict(ground=ground, **k))
        return fn
    return f


class Hole:
    """a way through a wall: x its middle, z its foot, w wide, h high at the crown, arch = how much of h is bent"""
    def __init__(s, x, z, w, h, arch=0.0):
        s.x, s.z, s.w, s.h, s.arch, s.R, s.zs = x, z, w, h, arch, w / 2, z + h - arch

    def top(s, a, more=0.0):
        r = s.R + more
        return s.zs + (s.arch + more) * math.sqrt(max(1 - (a / r) ** 2, 0)) if s.arch else s.zs + more

    def line(s, more=0.0, n=None, foot=True):
        """the outline from the foot on the right over the crown to the foot on the left"""
        r, n = s.R + more, n or (14 if s.w > 3 else 7)
        top = [(s.x + r * math.cos(q), s.zs + (s.arch + more) * math.sin(q)) for q in np.linspace(0, math.pi, n + 1)] if s.arch else [(s.x + r, s.zs + more), (s.x - r, s.zs + more)]
        return ([(s.x + r, s.z)] if foot else []) + top + ([(s.x - r, s.z)] if foot else [])


def sheet(s, x0, x1, z0, z1, y, out, tag, cell=1.3):
    if x1 - x0 < .02 or z1 - z0 < .02:
        return
    nu, nv = max(1, round((x1 - x0) / cell)), max(1, round((z1 - z0) / cell))
    V = [(x0 + (x1 - x0) * i / nu, y, z0 + (z1 - z0) * j / nv) for i in range(nu + 1) for j in range(nv + 1)]
    F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    s.raw(V, F if out < 0 else [f[::-1] for f in F], tag)


def skin(s, y, out, tag, hole=None, x0=-HALF, x1=HALF, z0=0.0, z1=HIGH, cell=1.3):
    """one side of a wall with its hole"""
    if not hole:
        return sheet(s, x0, x1, z0, z1, y, out, tag, cell)
    a, b = hole.x - hole.R, hole.x + hole.R
    sheet(s, x0, a, z0, z1, y, out, tag, cell)
    sheet(s, b, x1, z0, z1, y, out, tag, cell)
    sheet(s, a, b, z0, hole.z, y, out, tag, cell)
    n = max(6, round(hole.w / 1.0)) if hole.arch else max(1, round(hole.w / cell))
    n = n * (2 if hole.arch and hole.w < 5 else 1)
    q = np.linspace(-hole.R, hole.R, n + 1)
    m = max(1, round((z1 - hole.zs - hole.arch * .5) / cell))
    V = [(hole.x + e, y, hole.top(e) + (z1 - hole.top(e)) * j / m) for j in range(m + 1) for e in q]
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
    s.raw(V, F if out < 0 else [f[::-1] for f in F], tag)


def reveal(s, hole, y0, y1, tag, sill=True):
    L = hole.line()
    if sill:
        L = L + [L[0]]
    n = len(L)
    s.raw([(x, y0, z) for x, z in L] + [(x, y1, z) for x, z in L], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], tag, .96)


def band(s, hole, w, y0, y1, tag, gap=0.0, foot=True, sill=False):
    """a frame of timber round a hole, w wide, from y0 (front) to y1"""
    I, O = hole.line(gap), hole.line(gap + w)
    if not foot:
        pass
    if sill:
        z = hole.z - gap - w
        I = [(I[0][0], hole.z - gap)] + I[1:-1] + [(I[-1][0], hole.z - gap)]
        O = [(O[0][0], z)] + O[1:-1] + [(O[-1][0], z)]
        I, O = I + [I[0]], O + [O[0]]
    b = min(.08, w * .2, (y1 - y0) * .2)
    n = len(I)
    V, F = [], []
    for (a, c), (d, e) in zip(I, O):
        t = unit(np.array([d - a, e - c]))
        V += [(a, y1, c), (a, y0 + b, c), (a + t[0] * b, y0, c + t[1] * b), (d - t[0] * b, y0, e - t[1] * b), (d, y0 + b, e), (d, y1, e)]
    for i in range(n - 1):
        for j in range(5):
            F.append((i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j))
        F.append((i * 6 + 5, i * 6, (i + 1) * 6, (i + 1) * 6 + 5))
    # along the frame is the way of the grain
    al = np.concatenate([[0], np.cumsum([math.dist(O[i], O[i + 1]) for i in range(n - 1)])])
    ac = [0, b * 1.2 + (y1 - y0), 0, 0, 0, 0]
    ac = np.cumsum([0, y1 - y0 - b, b * 1.4, w - 2 * b, b * 1.4, y1 - y0 - b, w])
    uv = [[(ac[j], al[i]), (ac[j + 1], al[i]), (ac[j + 1], al[i + 1]), (ac[j], al[i + 1])] for i in range(n - 1) for j in range(6)]
    s.raw(V, F, tag, [1.10 if j in (1, 3) else 1 for i in range(n - 1) for j in range(6)], uv=uv)


def voussoirs(s, hole, w=1.15, y0=-.95, y1=-.2, tags_=("stone", "stone3", "stone2"), key=True):
    """cut stones round an arch"""
    n = max(7, round(math.pi * (hole.R + w / 2) / 1.5) | 1)
    for i in range(n):
        a, b = math.pi * i / n + .015, math.pi * (i + 1) / n - .015
        k = i == n // 2 and key
        o = w + (.45 if k else s.r.uniform(-.06, .08))
        A = lambda q, m: (hole.x + (hole.R + m) * math.cos(q), hole.zs + (hole.arch + m) * math.sin(q))
        s.prism([A(a, 0), A(a, o), A((a + b) / 2, o + .04), A(b, o), A(b, 0), A((a + b) / 2, 0)], y0 - (.22 if k else 0), y1, tags_[s.r.integers(3)], .10, 1 + s.r.uniform(-.06, .06))
    z, i = hole.z, 0
    m = max(2, round((hole.zs - hole.z) / 1.55))
    for i in range(m):
        o = w + (.38 if i % 2 else 0)
        a, b = hole.z + (hole.zs - hole.z) * i / m, hole.z + (hole.zs - hole.z) * (i + 1) / m
        for q in (-1, 1):
            s.box((hole.x + q * (hole.R + o / 2), (y0 + y1) / 2, (a + b) / 2), (o / 2, (y1 - y0) / 2, (b - a) / 2 - .025), tags_[s.r.integers(3)], bev=.10, wob=.02)


def bar(s, x0, z0, x1, z1, w=.8, out=.34, tag="beam", y=-FACE, bev=.09):
    """a timber on the outer face, from one place to another"""
    s.beam((x0, y - out / 2 + .06, z0), (x1, y - out / 2 + .06, z1), w, out + .12, tag, bev=bev, var=.06)
    a, b = np.array([x0, z0]), np.array([x1, z1])
    d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    if w > .6 and np.linalg.norm(b - a) > 2.4:                                            # two wooden pegs at each joint
        for e, q in ((a, 1), (b, -1)):
            for k in (-1, 1):
                c = e + d * q * .42 + np.array([-d[1], d[0]]) * k * w * .22
                peg(s, c[0], y - out, c[1])


def peg(s, x, y, z, r=.10, tag="dark"):
    s.raw([(x - r, y, z), (x, y, z - r), (x + r, y, z), (x, y, z + r), (x, y - r * .8, z)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tag)


def bow(s, x, z, rx, rz, w=.7, out=.30, tag="beam", y=-FACE, n=7):
    """a bent brace: from (x, z + rz) on a post it swings to (x + rx, z)... signs of rx and rz turn it"""
    P = [(x + rx * (1 - math.cos(q)), y - out / 2 + .08, z + rz * (1 - math.sin(q))) for q in np.linspace(0, math.pi / 2, n)]
    s.sweep(P, w, out, tag, up=(0, -1, 0))


def knee(s, x, z, d, h, w=.62, y=-.35, a="beam2", b="beam"):
    """carries what stands out from a wall by d: a leg h high, an arm at height z, a bent brace"""
    s.fbox(x - w / 2, x + w / 2, y - .42, y + .1, z - h, z, a, bev=.08)
    s.fbox(x - w / 2, x + w / 2, y - d, y, z - .55, z, a, bev=.08)
    P = [(x, y - .30 - (d - .85) * (1 - math.cos(q)), z - .45 - (h - 1.0) * (1 - math.sin(q))) for q in np.linspace(0, math.pi / 2, 9)]
    s.sweep(P, w * .82, .50, b, up=(0, -.7, .7))
    s.box((x, y - .22, z - h - .1), (w * .42, .22, .22), "gold", roll=0, bev=.08)


def studs(s, hole=None, z0=1.0, z1=13.0):
    """sill and head beam of a timber wall"""
    if hole and hole.z <= 0:
        for a, b in ((-HALF, hole.x - hole.R - .35), (hole.x + hole.R + .35, HALF)):
            s.fbox(a, b, -.74, -.2, 0, 1.0, "beam2")
    else:
        s.fbox(-HALF, HALF, -.74, -.2, 0, 1.0, "beam2")
    s.fbox(-HALF, HALF, -.74, -.2, 13.0, 14.0, "beam2")


def inside(s, hole=None, wains=True):
    """the side that looks into the room: warm plaster, boards as high as a table, a beam under the ceiling"""
    y = FACE
    skin(s, y, 1, "inner", hole, z1=HIGH)
    s.fbox(-HALF, HALF, y - .05, y + .52, 12.1, 13.05, "beam")
    way = hole and hole.z < 3.9
    gaps = [(-HALF, hole.x - hole.R - .45), (hole.x + hole.R + .45, HALF)] if way else [(-HALF, HALF)]
    for a, b in gaps:
        if b - a < .2:
            continue
        s.fbox(a, b, y - .05, y + .30, 3.35, 3.75, "beam", bev=.07)
        s.fbox(a, b, y - .05, y + .26, 0, .62, "beam", bev=.07)
        n = max(1, round((b - a) / 1.25))
        for i in range(n):
            u, v = a + (b - a) * i / n + .025, a + (b - a) * (i + 1) / n - .025
            s.fbox(u, v, y - .05, y + .12, .5, 3.4, ("board", "board2", "board")[s.r.integers(3)], bev=.04)
    if way and hole.z > 0:                                                    # a low sill: boards go on under it
        a, b = hole.x - hole.R - .45, hole.x + hole.R + .45
        s.fbox(a, b, y - .05, y + .26, 0, .62, "beam", bev=.07)
        s.fbox(a, b, y - .05, y + .12, .5, hole.z - .3, "board2", bev=.04)
    # the collision of the wall: one stud thick, open where the hole is a door
    if hole and hole.z <= 0:
        s.hit(-HALF, hole.x - hole.R, -.5, .5, 0, HIGH)
        s.hit(hole.x + hole.R, HALF, -.5, .5, 0, HIGH)
        s.hit(hole.x - hole.R, hole.x + hole.R, -.5, .5, hole.z + hole.h, HIGH)
    else:
        s.hit(-HALF, HALF, -.5, .5, 0, HIGH)


def glazing(s, hole, wood="beam", lattice=0.0, bars=(1, 2), y=0.0, f=.34, t=.20):
    """frame, bars or a lattice of lead, and the glass: one looks through it from both sides"""
    fr = Hole(hole.x, hole.z + f, hole.w - 2 * f, hole.h - 2 * f, max(hole.arch - f, 0) if hole.arch else 0)
    band(s, fr, f, y - t, y + t, wood, sill=True)
    # the back of the frame
    I, O = fr.line() + [fr.line()[0]], fr.line(f)
    O = [(O[0][0], hole.z)] + O[1:-1] + [(O[-1][0], hole.z)]
    O = O + [O[0]]
    m = len(I)
    s.raw([(a, y + t, b) for a, b in I] + [(a, y + t, b) for a, b in O], [(i, i + 1, m + i + 1, m + i)[::-1] for i in range(m - 1)], wood)
    P = [(a, y, b) for a, b in fr.line()]
    q = tuple(range(len(P)))
    s.raw(P, [q[::-1]], "pane")
    s.raw([(a, b + .02, c) for a, b, c in P], [q], "pane")
    if lattice:
        g, W, H_ = lattice, fr.w, fr.h
        for e in (1, -1):
            k = 1.35                                                          # the diamonds are higher than wide
            for i in range(-int(H_ / k / g) - 2, int(W / g) + 2):
                pts = []
                for u in np.linspace(0, 1, 41):
                    a, b = -W / 2 + g * (i + .5) + u * H_ / k, u * H_
                    if -W / 2 <= a <= W / 2 and b <= fr.top(a) - fr.z:
                        pts.append((a, b))
                if len(pts) > 1:
                    (a0, b0), (a1, b1) = pts[0], pts[-1]
                    if math.hypot(a1 - a0, b1 - b0) > .3:
                        s.beam((fr.x + e * a0, y, fr.z + b0), (fr.x + e * a1, y, fr.z + b1), .075, .14, "iron", bev=0)
        for i in range(bars[0]):
            a = -fr.R + fr.w * (i + 1) / (bars[0] + 1)
            s.fbox(fr.x + a - .13, fr.x + a + .13, y - t * .9, y + t * .9, fr.z, fr.top(a), wood, bev=.04)
    else:
        for i in range(bars[0]):
            a = -fr.R + fr.w * (i + 1) / (bars[0] + 1)
            s.fbox(fr.x + a - .11, fr.x + a + .11, y - t * .8, y + t * .8, fr.z, fr.top(a), wood, bev=.04)
        for i in range(bars[1]):
            b = fr.z + (fr.zs - fr.z if fr.arch else fr.h) * (i + 1) / (bars[1] + (0 if fr.arch else 1))
            s.fbox(fr.x - fr.R, fr.x + fr.R, y - t * .7, y + t * .7, b - .09, b + .09, wood, bev=.03)


def sill(s, hole, wood="beam", y0=-1.12, y1=.80, h=.42, more=.55):
    s.fbox(hole.x - hole.R - more, hole.x + hole.R + more, y0, -.2, hole.z - h, hole.z, wood, bev=.09)
    s.fbox(hole.x - hole.R - .3, hole.x + hole.R + .3, .2, y1, hole.z - .25, hole.z, wood, bev=.06)


DOOR = Hole(0, 0, 7.0, 10.0, 3.5)
WIN = Hole(0, 4.0, 4.4, 6.4, 1.5)
SHOP = Hole(0, 2.6, 7.4, 8.0, 1.2)


# ==================================================================== timber walls
def timber(s, hole=None):
    skin(s, -FACE, -1, "wall", hole)
    studs(s, hole)
    inside(s, hole)


def rosette(s, x, y, z, r, petal="ivory", mid="gold", n=8):
    """a carved flower on a crossing of timbers"""
    s.prism([(x + r * math.cos(a), z + r * math.sin(a)) for a in np.arange(12) / 12 * TAU], y - .12, y + .1, "beam2", .06)
    for i in range(n):
        a = TAU * i / n
        d, w = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        c = np.array([x, z])
        P = [c + d * r * .22, c + d * r * .58 - w * r * .20, c + d * r * .92, c + d * r * .58 + w * r * .20]
        V = [(p[0], y - .13, p[1]) for p in P] + [(*(c + d * r * .58)[:1], y - .22, (c + d * r * .58)[1])]
        s.raw(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], petal)
    peg(s, x, y - .13, z, r * .26, mid)


@piece()
def TPlain(s):
    """two studs, a rail, and a pair of bent braces under the head"""
    timber(s)
    for x in (-1.75, 1.75):
        bar(s, x, 1.0, x, 13.0, .8, .32)
    for a, b in ((-4.4, -2.1), (-1.4, 1.4), (2.1, 4.4)):
        bar(s, a, 6.4, b, 6.4, .75, .28, "beam")
    for q in (-1, 1):
        bow(s, q * 4.35, 13.0, -q * 2.3, -3.4)
        bow(s, q * 4.35, 1.0, -q * 2.3, 3.2)


@piece()
def TCross(s):
    """a row of crosses at the foot, a big bow above"""
    timber(s)
    bar(s, -4.4, 5.2, 4.4, 5.2, .85, .36)
    bar(s, 0, 1.0, 0, 13.0, .85, .36)
    for q in (-1, 1):
        a, b = q * .42, q * 4.35
        bar(s, a, 1.1, b, 4.8, .62, .24)
        bar(s, a, 4.8, b, 1.1, .62, .20)
        bow(s, q * .42, 13.0, q * 3.6, -5.2, .72)
        bow(s, q * 4.35, 5.6, -q * 3.6, 4.6, .62, .24)
    rosette(s, 0, -.70, 5.2, .62)


@piece()
def TDiamond(s):
    """lozenges between two rails: the show piece of a rich house"""
    timber(s)
    for z in (3.6, 10.4):
        bar(s, -4.4, z, 4.4, z, .8, .36)
    for x in (-2.2, 2.2):
        bar(s, x, 1.0, x, 3.3, .7, .30)
        bar(s, x, 10.7, x, 13.0, .7, .30)
    bar(s, 0, 4.0, 0, 10.0, .7, .20)
    for q in (-1, 1):
        for a, b in (((q * .2, 4.0), (q * 2.2, 7.0)), ((q * 2.2, 7.0), (q * .2, 10.0)), ((q * 4.35, 4.0), (q * 2.4, 7.0)), ((q * 2.4, 7.0), (q * 4.35, 10.0))):
            bar(s, *a, *b, .62, .28)
        with s.at(q * 2.3, -.66, 7.0):
            rosette(s, 0, 0, 0, .56)


def windowwall(s, hole, lattice, bars=(1, 2)):
    timber(s, hole)
    reveal(s, hole, -FACE, FACE, "beam2")
    glazing(s, hole, "ivory", lattice, bars)
    band(s, hole, .55, -.78, -.2, "beam")
    band_in(s, hole, .45)
    sill(s, hole)


def band_in(s, hole, w=.45, y0=.2, y1=.66, tag="beam"):
    """the casing on the inner side of a wall"""
    with s.at(0, 0, 0, yaw=180):
        band(s, Hole(-hole.x, hole.z, hole.w, hole.h, hole.arch), w, -y1, -y0, tag)


@piece()
def TWindow(s):
    """an arched window with leaded panes; shutters and a flower box fit beside and under it"""
    windowwall(s, WIN, .92, (1, 0))
    for q in (-1, 1):
        a, b = q * 2.55, q * 4.35
        bow(s, q * 4.35, 13.0, -q * 1.7, -2.6, .62)
    bar(s, -4.4, 3.1, 4.4, 3.1, .75, .32)
    for x in (-2.75, 0, 2.75):
        bar(s, x, 1.0, x, 2.8, .7, .28)
    bar(s, 0, 11.0, 0, 13.0, .7, .28)


@piece()
def TWindowTwin(s):
    """a wide window of three lights for a hall or a guest room"""
    h = Hole(0, 3.6, 7.0, 6.4, 0)
    windowwall(s, h, 0, (2, 2))
    bar(s, -4.4, 10.95, 4.4, 10.95, .6, .30)
    for q in (-1, 1):
        bar(s, q * .45, 1.0, q * 4.35, 2.9, .6, .22)
        bar(s, q * 1.7, 11.2, q * 1.7, 13.0, .7, .28)
    bar(s, 0, 1.0, 0, 3.1, .75, .30)


def way(s, stone=False):
    """what every door has: the lining of the opening and a floor stone that is level with the room"""
    reveal(s, DOOR, -.5 if not stone else -.6, FACE, "beam2" if not stone else "stone2", sill=False)
    band_in(s, DOOR, .55)
    s.spot("door", (0, 0, 0))


@piece()
def TDoor(s):
    timber(s, DOOR)
    way(s)
    band(s, DOOR, .85, -.98, -.2, "beam")
    for q in (-1, 1):                                                         # carved feet and a boss at the crown
        s.fbox(q * 3.45, q * 4.55, -1.15, -.2, 0, 1.5, "beam2", bev=.12)
        s.fbox(q * 3.45, q * 4.55, -1.12, -.2, 6.1, 6.8, "beam2", bev=.10)
    s.box((0, -.85, 10.55), (.62, .34, .62), "gold", roll=45, bev=.12)
    bar(s, -4.4, 12.0, -2.9, 12.0, .6, .24)
    bar(s, 2.9, 12.0, 4.4, 12.0, .6, .24)


@piece()
def TShop(s):
    """a shop window nearly as wide as the cell, over painted boards"""
    timber(s, SHOP)
    reveal(s, SHOP, -FACE, FACE, "beam2")
    glazing(s, SHOP, "ivory", 0, (3, 2))
    band(s, SHOP, .7, -.92, -.2, "beam")
    band_in(s, SHOP, .5)
    sill(s, SHOP, more=.75, y0=-1.45, y1=1.3)
    for i in range(6):
        a = -4.35 + 8.7 * i / 6
        s.fbox(a + .06, a + 8.7 / 6 - .06, -.60, -.2, .95, 2.2, "painted", bev=.08)
        s.fbox(a + .30, a + 8.7 / 6 - .30, -.70, -.5, 1.2, 1.95, "painted2", bev=.06)
    for q in (-1, 1):
        bow(s, q * 4.35, 13.0, -q * 1.8, -1.9, .55)


@piece()
def Arcade(s):
    """an open bay: a beam on bent braces, posts stand on both sides"""
    s.fbox(-HALF, HALF, -.62, .62, 12.4, 14.0, "beam2", bev=.12)
    s.fbox(-HALF, HALF, -.76, .76, 13.3, 13.75, "beam", bev=.08)
    for q in (-1, 1):
        P = [(q * (4.6 - 3.7 * (1 - math.cos(a))), 0, 12.5 - 4.6 * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, 9)]
        s.sweep(P, .85, .85, "beam", up=(0, -1, 0))
    for x in (-2.6, 0, 2.6):
        s.box((x, 0, 13.52), (.34, .86, .34), "gold" if x == 0 else "pale", roll=45, bev=.08)
    s.hit(-HALF, HALF, -.6, .6, 12.4, 14)


# ==================================================================== stone walls
def rubble(s, hole=None, x0=-HALF, x1=HALF, z0=0.0, z1=HIGH, y=-FACE, course=1.75, w=0.0):
    """stones of a wall, cut to fit round a hole"""
    if hole:
        m = w
        inside_ = lambda x, z: abs(x - hole.x) < hole.R + m and hole.z - m < z < (hole.top(x - hole.x, m) if abs(x - hole.x) < hole.R + m else -1)
        s.stones(x0, x1, z0, z1, (inside_,), course, .30, y, (1.9, 4.0), False, ("stone", "stone", "stone4", "stone3", "stone2"))
    else:
        s.stones(x0, x1, z0, z1, (), course, .30, y, (1.9, 4.0), False, ("stone", "stone", "stone4", "stone3", "stone2"))


def stonewall(s, hole=None, w=0.0):
    skin(s, -FACE, -1, "mortar", hole)
    rubble(s, hole, z1=13.0, w=w)
    s.fbox(-HALF, HALF, -.80, -.2, 13.05, 14.0, "stone3", bev=.12)
    inside(s, hole)


@piece()
def SPlain(s):
    stonewall(s)


@piece()
def SWindow(s):
    stonewall(s, WIN, .8)
    reveal(s, WIN, -.6, FACE, "stone2")
    glazing(s, WIN, "ivory", .92, (1, 0))
    voussoirs(s, WIN, .85, -.88)
    band_in(s, WIN)
    s.fbox(-3.3, 3.3, -1.15, -.2, 3.45, 4.0, "stone3", bev=.12)
    s.fbox(-2.5, 2.5, .2, .8, 3.75, 4.0, "beam", bev=.06)


@piece()
def SDoor(s):
    stonewall(s, DOOR, 1.0)
    way(s, True)
    voussoirs(s, DOOR, 1.05, -1.0)


@piece()
def SArch(s):
    """an open arch: a passage, a porch, a cellar"""
    h = Hole(0, 0, 7.6, 11.4, 3.8)
    skin(s, -FACE, -1, "mortar", h)
    skin(s, FACE, 1, "mortar", h)
    rubble(s, h, z1=13.0, w=.9)
    with s.at(yaw=180):
        rubble(s, h, z1=13.0, w=.9)
        voussoirs(s, h, 1.0, -.92)
        s.fbox(-HALF, HALF, -.80, -.2, 13.05, 14.0, "stone3", bev=.12)
    s.fbox(-HALF, HALF, -.80, -.2, 13.05, 14.0, "stone3", bev=.12)
    voussoirs(s, h, 1.0, -.92)
    reveal(s, h, -.6, .6, "stone2", sill=False)
    s.hit(-HALF, -h.R, -.5, .5, 0, HIGH)
    s.hit(h.R, HALF, -.5, .5, 0, HIGH)
    s.hit(-h.R, h.R, -.5, .5, 11.4, HIGH)


# ==================================================================== boarded walls
def boards(s, hole=None):
    skin(s, -FACE + .1, -1, "beam3", hole)
    n = 9
    for i in range(n):
        a, b = 1.0 + 12.0 * i / n, 1.0 + 12.0 * (i + 1) / n
        cuts = [(-HALF, HALF)]
        if hole and b > hole.z - .5 and a < hole.z + hole.h + .4:
            c = hole.R + .3
            if a > hole.zs:
                c = min(c, hole.R * math.sqrt(max(1 - ((a - hole.zs) / max(hole.arch, .01)) ** 2, 0)) + .3) if hole.arch else c
            cuts = [(-HALF, hole.x - c), (hole.x + c, HALF)]
        for u, v in cuts:
            with s.at((u + v) / 2, -.36, a, pitch=-5.5):
                s.box((0, 0, (b - a) / 2 + .05), ((v - u) / 2, .10, (b - a) / 2 + .10), ("painted", "painted", "painted2")[s.r.integers(3)], bev=.05, var=.05)
    s.fbox(-HALF, HALF, -.74, -.2, 13.0, 14.0, "beam2")
    if hole and hole.z <= 0:
        pass
    else:
        s.fbox(-HALF, HALF, -.74, -.2, 0, 1.0, "beam2")
    inside(s, hole)


@piece()
def BPlain(s):
    boards(s)
    for x in (-2.5, 2.5):
        bar(s, x, 1.0, x, 13.0, .7, .46)


@piece()
def BWindow(s):
    boards(s, WIN)
    reveal(s, WIN, -FACE, FACE, "beam2")
    glazing(s, WIN, "ivory", 0, (1, 2))
    band(s, WIN, .6, -.86, -.2, "beam")
    band_in(s, WIN)
    sill(s, WIN)


# ==================================================================== posts and what runs along a wall
@piece()
def PostT(s):
    """stands on every grid point of a timber house; covers the joint of two walls"""
    s.box((0, 0, 7.0), (.76, .76, 6.95), "beam", bev=.16)
    for a, b, w in ((0, .36, 1.14), (.36, 1.25, .94), (12.75, 13.62, .94), (13.62, 14.0, 1.14)):
        s.box((0, 0, (a + b) / 2), (w, w, (b - a) / 2), "beam2", bev=.10)
    s.hit(-.76, .76, -.76, .76, 0, HIGH)


@piece()
def PostS(s):
    """the same in stone: long and short blocks in turn"""
    n = 9
    for i in range(n):
        a, b = 13.55 * i / n, 13.55 * (i + 1) / n
        w, d = (1.28, .98) if i % 2 else (.98, 1.28)
        s.box((0, 0, (a + b) / 2), (w, d, (b - a) / 2 - .02), ("stone", "stone3", "stone2")[s.r.integers(3)], bev=.13, wob=.02)
    s.box((0, 0, 13.78), (1.34, 1.34, .24), "stone3", bev=.12)
    s.hit(-.95, .95, -.95, .95, 0, HIGH)


@piece()
def Belt(s):
    """the ends of the ceiling beams look out between two storeys"""
    s.fbox(-HALF, HALF, -1.10, -.2, -.36, .36, "beam", bev=.10)
    for i in range(4):
        x = -3.75 + 2.5 * i
        with s.at(x, -.2, -.36, yaw=-90):
            s.prism([(0, 0), (0, -1.1), (.45, -1.05), (.95, -.62), (1.18, -.30), (1.18, 0)], -.36, .36, "beam2", .06, back=True)


@piece(ground=True)
def Foot(s):
    """the stone foot under a wall. It goes three studs into the ground"""
    s.fbox(-HALF, HALF, -.62, .5, -4.0, -.2, "mortar", bev=0)
    s.stones(-HALF, HALF, -4.0, -.34, (), 1.22, .34, -.62, (1.7, 3.6), False, ("stone2", "stone", "stone4", "stone"))
    s.fbox(-HALF, HALF, -1.14, .5, -.36, 0, "stone3", bev=.10)
    s.hit(-HALF, HALF, -.95, .5, -4, 0)


@piece(ground=True)
def FootCorner(s):
    for i, (a, b) in enumerate(((-4.0, -2.8), (-2.8, -1.6), (-1.6, -.36))):
        w = 1.22 if i % 2 else 1.10
        s.box((0, 0, (a + b) / 2), (w, w, (b - a) / 2 - .02), ("stone", "stone2", "stone4")[i], bev=.14, wob=.02)
    s.box((0, 0, -.17), (1.24, 1.24, .19), "stone3", bev=.10)
    s.hit(-1.1, 1.1, -1.1, 1.1, -4, 0)


@piece(ground=True)
def Steps(s):
    """from the ground up to a door: a landing and one step, broad enough to turn on"""
    for x0, x1, y0, y1, a, b, t in ((-4.4, 4.4, -3.1, -1.1, -2.4, 0, "slab3"), (-5.2, 5.2, -4.5, -1.1, -2.4, -.6, "slab")):
        n = 3
        for i in range(n):
            u, v = x0 + (x1 - x0) * i / n + .03, x0 + (x1 - x0) * (i + 1) / n - .03
            s.fbox(u, v, y0, y1, a, b, (t, "slab2", "slab")[(i + (a < -2.5)) % 3], bev=.12)
    s.ramp(-4.4, 4.4, -5.0, -1.2, -2.6, 0.0)
    s.hit(-4.4, 4.4, -2.7, -.9, -2.4, 0)


# ==================================================================== floors and stairs
def planks(s, x0, x1, y0, y1, z, tags_=("floor", "floor2", "floor", "floor3"), w=1.25, t=.12, along="x", joint=True):
    """floor boards one sees from above only: a face with four cut edges"""
    n = max(1, round(((y1 - y0) if along == "x" else (x1 - x0)) / w))
    for i in range(n):
        if along == "x":
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            cut = [x0, x0 + (x1 - x0) * ((i * .382 + .2) % .8 + .1), x1] if joint and x1 - x0 > 6 else [x0, x1]
            R = [(u, v, a, b) for u, v in zip(cut[:-1], cut[1:])]
        else:
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            R = [(a, b, y0, y1)]
        for u, v, c, d in R:
            e = .045
            V = [(u, c, z - t), (v, c, z - t), (v, d, z - t), (u, d, z - t), (u + e, c + e, z), (v - e, c + e, z), (v - e, d - e, z), (u + e, d - e, z)]
            k = 1 + s.r.uniform(-.06, .06)
            s.raw(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tags_[s.r.integers(len(tags_))], [k, .7, .7, .7, .7], grain=(1, 0, 0) if along == "x" else (0, 1, 0))


@piece()
def FloorWood(s):
    """boards above, beams below: the floor of one room is the ceiling of the next"""
    planks(s, -HALF, HALF, -HALF, HALF, 0)
    s.raw([(-5, -5, -.40), (5, -5, -.40), (5, 5, -.40), (-5, 5, -.40)], [(3, 2, 1, 0)], "under", .92, grain=(0, 1, 0))
    for y in (-2.5, 2.5):
        s.fbox(-HALF, HALF, y - .42, y + .42, -1.0, -.36, "beam", bev=.08)
    s.hit(-HALF, HALF, -HALF, HALF, -.95, 0)


@piece()
def FloorStone(s):
    r = s.r
    xs = [-5, -1.7, 1.6, 5]
    for i, (c, d) in enumerate(((-5, -1.66), (-1.66, 1.66), (1.66, 5))):
        cut = [-5, -2.6, .9, 5] if i % 2 else [-5, -.9, 2.5, 5]
        for a, b in zip(cut[:-1], cut[1:]):
            e = .07
            V = [(a, c, -.14), (b, c, -.14), (b, d, -.14), (a, d, -.14), (a + e, c + e, 0), (b - e, c + e, 0), (b - e, d - e, 0), (a + e, d - e, 0)]
            k = 1 + r.uniform(-.07, .07)
            s.raw(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], ("slab", "slab2", "slab3")[r.integers(3)], [k, .72, .72, .72, .72])
    s.hit(-HALF, HALF, -HALF, HALF, -.95, 0)


def baluster(s, x, y, z0, z1, w=.30, tag="pale"):
    h = z1 - z0
    with s.at(x, y, z0):
        s.lathe([(w * .62, 0), (w * .62, h * .10), (w * .32, h * .16), (w * .72, h * .36), (w * .40, h * .62), (w * .62, h * .84), (w * .5, h)], tag, 6, cap=False)


def flight(s, down=0.0):
    """ten steps, seven studs up, closed underneath. The wall is on its right side (+x), the rail on its left. down: how far the body goes on below"""
    X0, X1 = -4.2, 4.72
    n, r, g = 10, .7, 1.0
    for i in range(n):
        y, z = -5 + g * i, r * (i + 1)
        s.fbox(X0 - .10, X1, y - .14, y + g + .02, z - .20, z, ("floor", "floor3")[i % 2], bev=.06)
        s.raw([(X0, y, z - r), (X1, y, z - r), (X1, y, z - .18), (X0, y, z - .18)], [(0, 1, 2, 3)], "beam", .96, grain=(1, 0, 0))
    # the open side: a string board that follows the steps, panels below it
    O = [(-5.0, -down), (5.0, -down), (5.0, 7.0)]
    pts = [(-5.0, -down)] + [(5.0, -down), (5.0, 6.8)] + [q for i in range(n - 1, -1, -1) for q in ((-5 + g * i, r * (i + 1) - .2), (-5 + g * i, r * i - .2 if i else -down if down else 0))]
    lo = -down
    for i in range(n):
        a, b = -5 + g * i, -5 + g * (i + 1)
        s.raw([(X0, a, lo), (X0, b, lo), (X0, b, r * (i + 1) - .18), (X0, a, r * (i + 1) - .18)], [(3, 2, 1, 0)], ("board", "board2")[i % 2], .95, grain=(0, 0, 1))
    with s.at(X0, 0, 0):
        s.beam((-.08, -5.0, .15), (-.08, 5.0, 6.75), 1.0, .16, "beam", up=(-1, 0, 0), bev=.05)
        s.fbox(-.20, 0, -5, 5, lo, lo + .55, "beam", bev=.06)
        if down:
            s.fbox(-.20, 0, -5, 5, lo + 5.9, lo + 6.4, "beam", bev=.06)
            for y in (-4.7, 0, 4.7):
                s.fbox(-.20, 0, y - .3, y + .3, lo, 0 if y < 0 else 3.2 if y == 0 else 6.2, "beam", bev=.06)
    if down:                                                                  # the high end looks into the room
        s.raw([(X0, 5, lo), (X1, 5, lo), (X1, 5, 6.9), (X0, 5, 6.9)], [(3, 2, 1, 0)], "board2", .95, grain=(0, 0, 1))
        for a, b, c, d in ((X0, X1, lo, lo + .6), (X0, X1, lo + 9.4, lo + 10.0), (X0, X1, 6.1, 6.9)):
            s.fbox(a, b, 4.95, 5.18, c, d, "beam", bev=.06)
        for x in (X0 + .3, .26, X1 - .35):
            s.fbox(x - .3, x + .3, 4.95, 5.18, lo, 6.9, "beam", bev=.06)
    # rail
    x = X0 + .22
    for i in range(1, n, 1):
        y, z = -4.5 + g * i, r * (i + 1)
        baluster(s, x, y, z - .02, z + 2.75 + (.0), .26)
    s.sweep([(x, -4.55, .7 + 3.0), (x, 4.6, .7 * 10 + 3.0 - .3)], .42, .36, "beam", cap=True)
    s.box((x, -4.55, 2.35), (.42, .42, 2.35), "beam2", bev=.10)
    with s.at(x, -4.55, 4.7):
        s.lathe([(.30, 0), (.52, .10), (.56, .42), (.34, .80), (.05, .95)], "gold", 8)
    if down:
        s.box((x, 4.72, 8.6), (.36, .27, 1.7), "beam2", bev=.08)
    # collision: a slope over the steps, the closed body, the rail
    s.ramp(X0, X1, -5.7, 0.0 if not down else .0, 5.0, 7.0)
    m = 5
    for i in range(m):
        a, b = -5 + 10 * i / m, -5 + 10 * (i + 1) / m
        top = 7 * i / m
        if top - .3 > lo:
            s.hit(X0, X1, a, b, lo, top - .15)
        s.hit(X0, X0 + .45, a, b, max(top, 0), top + 1.4 + 3.4)


@piece()
def StairLow(s):
    flight(s)


@piece()
def StairHigh(s):
    flight(s, 7.0)


@piece()
def Landing(s):
    """the corner where a stair turns: it stands seven studs over the floor"""
    planks(s, -5, 4.72, -5, 4.72, 0, along="y")
    s.fbox(-5, 4.72, -5, 4.72, -.9, -.1, "beam", bev=0)
    s.hit(-5, 4.72, -5, 4.72, -7, 0)


@piece()
def Rail(s):
    """along an opening in a floor, on a porch, on a balcony"""
    s.fbox(-HALF, HALF, -.30, .30, -1.06, .10, "beam", bev=.08)
    s.fbox(-HALF, HALF, -.26, .26, 3.05, 3.40, "beam", bev=.09)
    s.fbox(-HALF, HALF, -.18, .18, .42, .68, "beam2", bev=.06)
    for i in range(9):
        baluster(s, -4.0 + i, 0, .66, 3.08, .30)
    s.hit(-HALF, HALF, -.3, .3, 0, 3.6)


@piece()
def Newel(s):
    s.box((0, 0, 1.45), (.46, .46, 2.55), "beam2", bev=.10)
    s.box((0, 0, 4.1), (.60, .60, .16), "beam", bev=.07)
    with s.at(0, 0, 4.24):
        s.lathe([(.30, 0), (.46, .10), (.50, .42), (.30, .78), (.05, .92)], "gold", 8)
    s.hit(-.46, .46, -.46, .46, -1, 4.2)


# ==================================================================== what hangs on a wall
def leaf(s, side):
    """one half of the door, its hinge at the origin; closed it reaches to the middle"""
    q = -side
    W = 3.46
    top = lambda a: 6.5 + math.sqrt(max(3.62 ** 2 - (3.46 - a) ** 2, 0)) + .05
    n = 4
    for i in range(n):
        a, b = W * i / n + .02, W * (i + 1) / n - .02
        P = [(a, .06), (b, .06)] + [(x, top(x) - .05) for x in np.linspace(b, a, 4)]
        s.prism([(q * x, z) for x, z in P], -.20, .20, "painted" if i % 2 else "painted2", .06, 1 + s.r.uniform(-.05, .05), back=True)
    for y in (-.28, .28):
        for z in (1.7, 6.2):
            s.box((q * 1.45, y, z), (1.40, .07, .22), "iron", bev=.04)
            for i in range(3):
                s.bit((q * (.35 + i * 1.0), y * 1.25, z), .12, "gold")
        with s.at(q * 2.85, y * 1.15, 4.6):
            s.ringtube(.36, .075, "gold", 12, 5)
            s.bit((0, 0, .36), .16, "gold")
    P = [(0, .06), (0, top(0) - .05)] + [(x, top(x) - .05) for x in np.linspace(.01, W, 9)] + [(W, .06)]
    s.info["door"] = True


@piece()
def LeafL(s):
    leaf(s, -1)


@piece()
def LeafR(s):
    leaf(s, 1)


@piece()
def Shutters(s):
    """a pair for the arched window"""
    for q in (-1, 1):
        with s.at(q * 2.85, -.80, 4.0, yaw=q * 6):
            c = q * .82
            s.box((c, 0, 3.0), (.80, .12, 3.05), "painted", bev=.06)
            for a, b in ((.35, 2.75), (3.25, 5.65)):
                for i in range(5):
                    z = a + (b - a) * (i + .5) / 5
                    s.box((c, -.15, z), (.56, .09, .20), "painted2", pitch=22, bev=.03)
                for e in (-1, 1):
                    s.box((c + e * .66, -.14, (a + b) / 2), (.11, .08, (b - a) / 2 + .1), "painted", bev=.03)
            for z in (.9, 5.1):
                s.box((c - q * .15, -.24, z), (.62, .05, .11), "iron", bev=.02)


def blossom(s, x, y, z, r, colour):
    """a bloom of five petals that looks up and to the front"""
    for i in range(5):
        a = TAU * i / 5
        s.bit((x + r * .62 * math.cos(a), y - r * .2, z + r * .62 * math.sin(a)), r * .52, colour)
    s.bit((x, y - r * .5, z), r * .34, "bloomB" if colour != "bloomB" else "bloomE")


def greens(s, x0, x1, y0, y1, z, n, seed=1, colours=("bloomA", "bloomC", "bloomA", "bloomD"), hang=0.0, r=(.30, .46)):
    """a cushion of leaves with blossoms"""
    g = np.random.default_rng(seed)
    with s.soft(((x0 + x1) / 2, (y0 + y1) / 2 + .6, z - .8), .5):
        for i in range(n):
            x, y = x0 + (x1 - x0) * (i + .5) / n + g.uniform(-.1, .1), g.uniform(y0, y1)
            for j in range(3):
                a, l = g.uniform(0, TAU), g.uniform(.45, .85)
                p = np.array([x, y, z + g.uniform(-.05, .3)])
                d = np.array([math.cos(a) * .8, math.sin(a) * .8 - .25, g.uniform(.2, .9)])
                d /= np.linalg.norm(d)
                w = np.cross(d, (0, 0, 1))
                w = w / max(np.linalg.norm(w), .1) * .20
                t = ("leafy", "leafy2", "leafy3")[g.integers(3)]
                s.raw([p, p + d * l * .5 - w, p + d * l + [0, 0, -.12], p + d * l * .5 + w], [(0, 1, 2, 3), (3, 2, 1, 0)], t, 1 + g.uniform(-.1, .1))
        if hang:
            for i in range(max(2, n // 2)):
                x = x0 + (x1 - x0) * (i + g.uniform(.2, .8)) / max(2, n // 2)
                L = hang * g.uniform(.5, 1)
                for j in range(int(L / .32)):
                    p = np.array([x + g.uniform(-.1, .1), y0 - .12 - .05 * j ** .5, z - .1 - j * .32])
                    e = g.choice([-1, 1])
                    s.raw([p, p + [e * .28, -.10, .05], p + [e * .34, -.14, -.22], p + [e * .06, -.08, -.26]], [(0, 1, 2, 3), (3, 2, 1, 0)], ("leafy", "leafy2", "leafy3")[g.integers(3)])
    for i in range(round(n * 1.3)):
        blossom(s, g.uniform(x0, x1), g.uniform(y0 - .15, (y0 + y1) / 2), z + g.uniform(.25, .62), g.uniform(*r) * .62, colours[g.integers(len(colours))])


@piece()
def FlowerBox(s):
    """under the arched window; its rim lies level with the sill"""
    with s.at(0, 0, 3.55):
        for y in (-1.95, -1.05):
            s.fbox(-2.7, 2.7, y - .08, y + .08, -.95, 0, "board3", bev=.05)
        for q in (-1, 1):
            s.fbox(q * 2.62, q * 2.80, -2.08, -.92, -1.0, .06, "beam", bev=.05)
            s.beam((q * 1.7, -.72, -2.1), (q * 1.7, -1.75, -.98), .26, .28, "beam2", up=(1, 0, 0), bev=.05)
        s.fbox(-2.6, 2.6, -1.9, -1.1, -.95, -.80, "beam2", bev=0)
        s.raw([(-2.6, -1.9, -.12), (2.6, -1.9, -.12), (2.6, -1.1, -.12), (-2.6, -1.1, -.12)], [(0, 1, 2, 3)], "soil")
        greens(s, -2.5, 2.5, -1.85, -1.2, -.05, 13, 4, hang=1.5)


@piece()
def Awning(s):
    """striped cloth over a shop: 9 wide, 4.4 deep"""
    n, W, D, Z0, Z1 = 9, 9.2, 4.4, 12.6, 10.2
    path = [(-.70, Z0), (-1.9, Z0 - .55), (-3.2, Z0 - 1.25), (-.7 - D, Z1)]
    for i in range(n):
        a, b = -W / 2 + W * i / n, -W / 2 + W * (i + 1) / n
        t = "clothT" if i % 2 == 0 else "cream"
        bulge = lambda u: -.12 * math.sin(math.pi * u)
        cols = np.linspace(0, 1, 4)
        V = [(a + (b - a) * u, y, z - bulge(u) * 1.2) for y, z in path for u in cols]
        F = [(r * 4 + c + 4, r * 4 + c + 5, r * 4 + c + 1, r * 4 + c) for r in range(len(path) - 1) for c in range(3)]
        s.raw(V, F, t, grain=(0, 1, 0))
        s.raw([(x, y + .02, z - .06) for x, y, z in V], [f[::-1] for f in F], t, .80, grain=(0, 1, 0))
        m = [(a + (b - a) * u, -1.05 * math.sin(math.pi * (.12 + .76 * u)) ** .6) for u in np.linspace(0, 1, 7)]
        y = -.7 - D
        P = [(a, y, Z1 + .02), (b, y, Z1 + .02)] + [(x, y - .04, Z1 + d) for x, d in m[::-1]]
        q = tuple(range(len(P)))
        s.raw(P, [q[::-1]], t)
        s.raw([(x, yy + .05, z) for x, yy, z in P], [q], t, .82)
    s.fbox(-W / 2 - .15, W / 2 + .15, -.95, -.5, Z0 - .18, Z0 + .22, "beam", bev=.08)
    s.fbox(-W / 2 - .1, W / 2 + .1, -.62 - D, -.42 - D, Z1 - .22, Z1 + .02, "beam", bev=.06)
    for q in (-1, 1):
        s.beam((q * (W / 2 - .1), -.62, Z1 - 1.6), (q * (W / 2 - .1), -.5 - D, Z1 - .15), .22, .26, "beam2", up=(1, 0, 0), bev=.05)


def hangsign(s, draw):
    """a round board on a curled iron arm; draw() paints its emblem on both sides, middle at (0, 0, 0), looking to -y"""
    with s.at(0, -.7, 11.6):
        s.box((0, .02, 0), (.24, .10, .95), "iron", bev=.05)
        s.tube(curve([(0, -.05, .55), (0, -1.6, .95), (0, -3.6, .62), (0, -4.7, .70), (0, -4.95, 1.08), (0, -4.62, 1.22)], 14), [.12, .12, .10, .06], "iron", 6)
        s.tube(curve([(0, -.05, -.75), (0, -1.1, -.45), (0, -1.75, .30), (0, -1.45, .80)], 8), [.09, .07], "iron", 5)
        for y in (-1.95, -4.05):
            s.tube([(0, y, .85), (0, y, -.10)], .045, "iron", 5)
        with s.at(0, -3.0, -1.75, yaw=90):
            for y0, y1, r, t in ((-.16, .16, 1.62, "beam"), (-.20, .20, 1.38, "clothT")):
                P = [(r * 1.08 * math.cos(a), r * math.sin(a)) for a in np.arange(20) / 20 * TAU]
                s.prism(P, y0, y1, t, .05, back=True)
            for yaw in (0, 180):
                with s.at(0, 0, 0, yaw=yaw):
                    with s.at(0, -.22, 0):
                        draw()


@piece()
def SignMug(s):
    def draw():
        s.box((-.12, -.10, -.18), (.48, .10, .56), "pale", bev=.06)
        for z in (-.55, .12):
            s.box((-.12, -.14, z), (.52, .10, .07), "gold", bev=.02)
        with s.at(.52, -.10, -.18):
            s.ringtube(.28, .08, "pale", 10, 5)
        for x, r in ((-.45, .24), (-.12, .30), (.22, .24)):
            s.blob((x, -.14, .52), r, "cream", squash=.8)
    hangsign(s, draw)


@piece()
def SignLoaf(s):
    def draw():
        with s.at(0, -.08, 0, roll=28):
            s.lathe([(.05, -.95), (.30, -.72), (.40, 0), (.30, .72), (.05, .95)], "bread", 8)
            for z in (-.45, 0, .45):
                s.box((0, -.36, z), (.26, .06, .06), "cream", roll=24, bev=0)
    hangsign(s, draw)


@piece()
def SignStar(s):
    def draw():
        P = [((.98 if i % 2 == 0 else .42) * math.sin(TAU * i / 10), (.98 if i % 2 == 0 else .42) * math.cos(TAU * i / 10)) for i in range(10)]
        s.prism(P, -.16, .05, "gold", .07)
    hangsign(s, draw)


@piece()
def WallLamp(s):
    """an iron lantern beside a door"""
    with s.at(0, -.72, 8.4):
        s.box((0, .02, .35), (.22, .10, .75), "iron", bev=.05)
        s.tube(curve([(0, 0, .85), (0, -.55, 1.35), (0, -1.25, 1.30), (0, -1.40, .95)], 9), [.09, .08, .06], "iron", 6)
        with s.at(0, -1.40, 0):
            s.lathe([(.05, .95), (.72, .50), (.74, .38), (.52, .36)], "iron", 6)
            s.lathe([(.40, -.62), (.52, .36)], "glow", 6)
            s.lathe([(.05, -.98), (.28, -.86), (.48, -.68), (.48, -.58)], "iron", 6)
            for a in np.arange(6) / 6 * TAU:
                s.beam((.43 * math.cos(a), .43 * math.sin(a), -.62), (.56 * math.cos(a), .56 * math.sin(a), .38), .09, .09, "iron", bev=0)
        s.lamp((0, -1.5, 0), 18, 1.0)


@piece()
def Balcony(s):
    """before a door of an upper storey: 10 wide, 5 deep"""
    planks(s, -4.9, 4.9, -5.3, -.6, 0, along="y")
    s.fbox(-4.9, 4.9, -5.3, -.5, -.75, -.10, "beam2", bev=.08)
    for x in (-4.0, 0, 4.0):
        knee(s, x, -.72, 4.5, 4.6)
    for a, b in (((-4.7, -5.1), (4.7, -5.1)), ((-4.7, -5.1), (-4.7, -.7)), ((4.7, -5.1), (4.7, -.7))):
        a, b = np.array(a), np.array(b)
        L = np.linalg.norm(b - a)
        yaw = math.degrees(math.atan2(*(b - a)[::-1]))
        with s.at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0, yaw=yaw):
            s.fbox(-L / 2, L / 2, -.22, .22, 3.0, 3.34, "beam", bev=.08)
            s.fbox(-L / 2, L / 2, -.14, .14, .36, .60, "beam2", bev=.05)
            n = round(L)
            for i in range(n):
                baluster(s, -L / 2 + L * (i + .5) / n, 0, .58, 3.02, .28)
    for x in (-4.7, 4.7):
        s.box((x, -5.1, 1.8), (.40, .40, 2.05), "beam2", bev=.09)
        with s.at(x, -5.1, 3.85):
            s.lathe([(.28, 0), (.46, .10), (.48, .42), (.28, .76), (.05, .90)], "gold", 8)
    s.hit(-4.9, 4.9, -5.3, -.5, -.75, 0)
    s.hit(-4.9, 4.9, -5.3, -4.9, 0, 3.6)
    s.hit(-4.9, -4.5, -5.3, -.5, 0, 3.6)
    s.hit(4.5, 4.9, -5.3, -.5, 0, 3.6)


@piece()
def Clock(s):
    """a dial for a tower, 7.4 across; its middle is 7 above the floor"""
    with s.at(0, -.35, 7.0):
        n = 28
        ring = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in np.arange(n) / n * TAU]
        s.prism(ring(3.7), -.55, 0, "beam2", .12)
        s.prism(ring(3.2), -.72, 0, "ivory", .06)
        for R, r in ((3.45, .20), (2.35, .07)):
            with s.at(0, -.72, 0):
                s.ringtube(R, r, "gold", 28, 6)
        for i in range(12):
            a = TAU * i / 12
            L = .42 if i % 3 == 0 else .24
            s.beam((2.78 * math.sin(a) - 0, -.78, 2.78 * math.cos(a)), ((2.78 - L * 1.3) * math.sin(a), -.78, (2.78 - L * 1.3) * math.cos(a)), .20 if i % 3 == 0 else .12, .10, "blue", bev=0)
        for h, L, w in ((10.17 / 12, 1.55, .26), (10 / 60, 2.25, .18)):
            a = TAU * h
            s.beam((-.3 * math.sin(a), -.86, -.3 * math.cos(a)), (L * math.sin(a), -.86, L * math.cos(a)), w, .08, "iron", bev=0)
        with s.at(0, -.88, 0):
            s.box((0, 0, 0), (.24, .12, .24), "gold", roll=45, bev=.06)


@piece()
def Bay(s):
    """a box window under a little roof of its own: it hangs before a plain wall, 7.6 wide and 2.8 deep"""
    X, Y, z0, z1 = 3.8, -3.1, 3.2, 10.6
    for x in (-2.6, 2.6):
        with s.at(x, -.55, z0, yaw=-90):
            s.prism([(0, 0), (0, -2.4), (.5, -2.2), (1.7, -1.0), (2.3, 0)], -.32, .32, "beam2", .07, back=True)
    s.fbox(-X - .15, X + .15, Y - .15, -.4, z0, z0 + .7, "beam", bev=.10)
    s.fbox(-X - .15, X + .15, Y - .15, -.4, z1 - .7, z1, "beam", bev=.10)
    for x in (-X + .3, -1.25, 1.25, X - .3):
        s.fbox(x - .3, x + .3, Y, Y + .6, z0 + .6, z1 - .6, "beam", bev=.08)
    s.fbox(-X + .1, X - .1, Y + .12, Y + .42, z0 + .6, z0 + 2.2, "painted", bev=.05)
    for a, b in ((-3.4, -1.65), (-.85, .85), (1.65, 3.4)):
        h = Hole((a + b) / 2, z0 + 2.2, b - a, z1 - .7 - z0 - 2.2, 0)
        glazing(s, h, "ivory", 0, (1, 2), y=Y + .28, f=.2, t=.12)
    for q in (-1, 1):
        s.fbox(q * (X - .42), q * (X - .12), Y + .5, -.4, z0 + .6, z0 + 2.2, "painted", bev=.05)
        s.fbox(q * (X - .55), q * (X), -.95, -.4, z0 + .6, z1 - .6, "beam", bev=.08)
        with s.at(q * (X - .28), (Y - .4) / 2, 0, yaw=q * 90):
            glazing(s, Hole(0, z0 + 2.2, -Y - 1.4, z1 - .7 - z0 - 2.2, 0), "ivory", 0, (0, 2), f=.2, t=.12)
    # what one sees inside: a curtain and a sill with a pot
    s.raw([(-X + .4, -.42, z0 + .7), (X - .4, -.42, z0 + .7), (X - .4, -.42, z1 - .7), (-X + .4, -.42, z1 - .7)], [(0, 1, 2, 3)], "linen", .9)
    s.raw([(-X + .3, Y + .4, z0 + 2.0), (X - .3, Y + .4, z0 + 2.0), (X - .3, -.42, z0 + 2.0), (-X + .3, -.42, z0 + 2.0)], [(0, 1, 2, 3)], "board")
    # three rows of tiles
    rows = 3
    for j in range(rows):
        for q, L in ((0, 2 * X + 1.4), (1, 3.4), (-1, 3.4)):
            pass
    import roofs
    roofs.lean(s, -X - .6, X + .6, Y - .7, -.45, z1 - .15, z1 + 2.0)
    s.hit(-X, X, Y, -.5, z0, z1)
