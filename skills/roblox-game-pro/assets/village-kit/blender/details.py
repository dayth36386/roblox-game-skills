"""details.py : small things that make a wall or a roof look lived in. They hang on the pieces of walls.py and roofs.py and have the same origin."""
from core import *
from walls import piece, greens, blossom, WIN, SHOP, bow
from roofs import lean, zs, Way, eaveway, PITCH


def leaf3(s, p, n, r, g, flat=.25):
    """a folded leaf with a tip, lying roughly on a surface with the normal n"""
    n = unit(np.asarray(n, float) + g.uniform(-flat, flat, 3))
    d = unit(np.cross(n, g.uniform(-1, 1, 3)))
    d = unit(d + np.array([0, 0, -.7]))
    d = unit(d - n * (d @ n))
    w = np.cross(n, d)
    P = [p, p + d * r * .45 + w * r * .52 - n * r * .10, p + d * r * 1.15 + n * r * .05, p + d * r * .45 - w * r * .52 - n * r * .10]
    P = [q + n * .08 for q in P]
    F = [(0, 1, 2), (0, 2, 3)]
    if np.cross(P[1] - P[0], P[2] - P[0]) @ n < 0:                # Roblox draws only the side that looks out
        F = [f[::-1] for f in F]
    s.raw(P, F, ("leafy", "leafy2", "leafy3", "leafy")[g.integers(4)], g.uniform(.85, 1.15))


def climb(s, where, n, seed, r=(.34, .62), bloom=(), spots=0):
    """leaves where where(g) gives (place, normal) or None"""
    g = np.random.default_rng(seed)
    k = 0
    with s.soft((0, 1.5, 4), .3):
        for _ in range(n * 6):
            q = where(g)
            if q is None:
                continue
            leaf3(s, np.asarray(q[0], float), q[1], g.uniform(*r), g)
            k += 1
            if k >= n:
                break
    for _ in range(spots * 5):
        q = where(g)
        if q is not None and spots > 0:
            p = np.asarray(q[0], float) + unit(q[1]) * .22
            blossom(s, p[0], p[1], p[2], g.uniform(.17, .25), bloom[g.integers(len(bloom))])
            spots -= 1


@piece()
def Ivy(s):
    """climbs up the left half of a wall without a window, thick at the foot, thin at the top"""
    stems = [curve([(-4.4, 0, 0), (-3.8, 0, 4), (-4.2, 0, 8), (-3.0, 0, 13.2)], 24), curve([(-3.6, 0, 0), (-2.0, 0, 3.6), (-2.4, 0, 7), (-.6, 0, 10.4)], 24), curve([(-2.6, 0, 0), (-.4, 0, 2.6), (.6, 0, 5.4), (1.9, 0, 6.6)], 24)]
    for c in stems:
        s.tube([(x, -.72, z) for x, _, z in c[::3]], [.13, .04], "dark", 5)

    def where(g):
        c = stems[g.choice(3, p=(.42, .34, .24))]
        i = g.integers(len(c))
        t = i / len(c)
        w = 1.25 * (1 - t) ** .7 + .28
        x, z = c[i][0] + g.normal(0, .5) * w, c[i][2] + g.uniform(-.4, .4)
        if z < .1 or z > 13.9 or abs(x) > 4.95:
            return None
        return (x, -.70 - g.uniform(0, .22) * (1 - t * .6), z), (0, -1, .25)
    climb(s, where, 560, 3, (.40, .72))


@piece()
def Rose(s):
    """a climbing rose round a door: up both posts and over the arch, with blossoms"""
    def where(g):
        a = g.uniform(0, 1)
        q = g.choice((-1, 1))
        if a < .62:
            t = a / .62
            x, z = q * (4.75 + g.normal(0, .30) * (1.2 - .4 * t)), t * 10.0
        else:
            b = (a - .62) / .38 * math.pi / 2
            x, z = q * (4.75 * math.cos(b) + g.normal(0, .22)), 10.0 + 1.9 * math.sin(b) + g.normal(0, .22)
        if abs(x) < 3.75 and z < 9.4:
            return None
        return (x, -1.18 - g.uniform(0, .25), max(z, .1)), (0, -1, .2)
    for q in (-1, 1):
        s.tube(curve([(q * 4.9, -1.15, 0), (q * 4.5, -1.2, 4), (q * 4.9, -1.2, 8), (q * 3.6, -1.2, 11), (q * .6, -1.2, 12)], 16), [.13, .05], "dark", 5)
    climb(s, where, 560, 8, (.36, .62), ("bloomA", "bloomA", "bloomC", "pinkc"), 46)


@piece()
def RoofVine(s):
    """falls from the ridge side of a slope down over its eave, purple blossoms; origin as a slope of any depth"""
    W = eaveway(10)

    def where(g):
        t = g.beta(1.1, 1.6) * 11.5
        w = 3.3 * (1 - t / 13) + .5
        x = 1.6 + g.normal(0, .42) * w + .8 * math.sin(t * .6)
        if abs(x) > 4.8:
            return None
        d = W.dir(t)
        p = W(t)
        return np.array([x, p[0], p[1]]) + np.array([0, -d[1], d[0]]) * (.46 + g.uniform(0, .3)), (0, -d[1], d[0])
    climb(s, where, 520, 5, (.48, .82), ("bloomD", "bloomD", "pinkc"), 26)
    g = np.random.default_rng(6)
    for i in range(9):                                                                   # strings that hang from the eave
        x, L = -1.2 + .62 * i + g.uniform(-.1, .1), g.uniform(1.2, 3.4)
        p = W(0)
        for j in range(int(L / .28)):
            q = np.array([x + g.uniform(-.12, .12), p[0] - .16 + g.uniform(-.1, .1), p[1] - .1 - j * .28])
            leaf3(s, q, (0, -1, .1), .40, g)
            if j > 2 and j % 2:
                blossom(s, q[0], q[1] - .12, q[2], .17, ("bloomD", "pinkc")[g.integers(2)])


@piece()
def Curtain(s):
    """behind the arched window, tied to both sides"""
    for q in (-1, 1):
        def f(u, v):
            z = 10.2 - 5.9 * v
            pinch = .55 + .45 * abs((v - .68) / (.68 if v < .68 else .5)) ** 1.3
            x = 2.35 - 1.65 * u * min(pinch, 1)
            return q * x, .72 + .10 * math.sin(u * 5 * math.pi) * (1 - .3 * v), z
        s.grid(f if q < 0 else (lambda u, v, f=f: f(1 - u, v)), 10, 7, "clothT", both=.04)
        s.box((q * 1.75, .72, 6.2), (.52, .16, .14), "gold_", bev=.05)
    s.tube([(-2.7, .74, 10.3), (2.7, .74, 10.3)], .08, "gold", 6)


@piece()
def CurtainWide(s):
    """a short frill over the broad window and the shop window"""
    n = 18
    s.tube([(-3.7, .74, 10.5), (3.7, .74, 10.5)], .08, "gold", 6)
    s.grid(lambda u, v: (-3.6 + 7.2 * u, .72 + .09 * math.sin(u * n * math.pi), 10.5 - v * (1.5 + .25 * abs(math.sin(u * 6 * math.pi)))), n * 2, 3, "clothT", both=.04)


@piece()
def Fans(s):
    """carved half suns on the band between two storeys, painted"""
    for i in range(4):
        x = -3.75 + 2.5 * i
        with s.at(x, -.98, -.72):
            s.prism([(1.08 * math.cos(a), 1.08 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], -.10, .3, "painted", .05)
            for k in range(7):
                a = math.pi * (k + .5) / 7
                s.beam((.30 * math.cos(a), -.10, .30 * math.sin(a)), (.98 * math.cos(a), -.10, .98 * math.sin(a)), .20, .16, "ivory", up=(0, -1, 0), bev=.04)
            s.prism([(.30 * math.cos(a), .30 * math.sin(a)) for a in np.linspace(0, math.pi, 7)], -.26, .1, "gold", .06)


@piece()
def Patch(s):
    """where the plaster has come off and the bricks look out; low in the left field of TPlain"""
    g = np.random.default_rng(5)
    for j in range(6):
        for i in range(4):
            x = -4.3 + .84 * i + (.42 if j % 2 else 0)
            z = 7.4 + .46 * j
            if ((x + 3.05) / 1.12) ** 2 + ((z - 8.6) / 1.35) ** 2 > 1:
                continue
            s.fbox(x - .38, x + .38, -.42 - g.uniform(0, .05), -.2, z - .19, z + .19, ("brick", "brick2", "brick3")[g.integers(3)], bev=.06)
    P = [(-3.05 + 1.55 * (1 + .10 * math.sin(5 * a)) * math.cos(a), 8.6 + 1.75 * (1 + .09 * math.cos(4 * a)) * math.sin(a)) for a in np.arange(20) / 20 * TAU]
    s.prism([(max(x, -4.4), z) for x, z in P], -.335, -.2, "mortar", .03)


@piece()
def Basket(s):
    """a basket of flowers on an iron arm, 9.6 above the floor"""
    with s.at(0, -.62, 11.2):
        s.box((0, .02, -.2), (.16, .08, .7), "iron", bev=.04)
        s.tube(curve([(0, 0, .3), (0, -.9, .55), (0, -1.9, .30), (0, -2.05, -.05), (0, -1.8, -.05)], 10), [.09, .06], "iron", 5)
        s.tube(curve([(0, 0, -.7), (0, -.7, -.35), (0, -1.1, .42)], 6), .06, "iron", 5)
        for a in (0, 2.1, 4.2):
            s.tube([(0, -1.85, .0), (.75 * math.cos(a), -1.85 + .75 * math.sin(a), -1.6)], .03, "iron", 4)
        with s.at(0, -1.85, -2.35):
            s.lathe([(.12, -.1), (.55, .1), (.82, .5), (.88, .78), (.74, .74)], "rope", 10, cap=False)
            for i in range(5):
                a = TAU * i / 5
                greens(s, .4 * math.cos(a) - .35, .4 * math.cos(a) + .35, .4 * math.sin(a) - .3, .4 * math.sin(a) + .3, .78, 2, 20 + i, (("bloomA", "bloomC"), ("bloomE", "bloomB"), ("bloomD", "bloomC"))[i % 3], hang=1.2, r=(.32, .46))


@piece()
def Hood(s):
    """a little tiled roof over the arched window"""
    lean(s, -3.2, 3.2, -2.3, -.42, 11.35, 12.95, 1.6, 1.15)
    for q in (-1, 1):
        s.fbox(q * 2.7 - .2, q * 2.7 + .2, -2.0, -.3, 10.95, 11.3, "beam", bev=.06)
        P = [(q * 2.7, -.45 - 1.35 * (1 - math.cos(t)), 11.0 - 1.5 * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 7)]
        s.sweep(P, .34, .30, "beam2", up=(0, -.7, .7))


@piece()
def Vane(s):
    """a golden cock over an arrow, 6 high; stands on a ridge or a spire"""
    s.tube([(0, 0, -.6), (0, 0, 4.0)], .10, "iron", 6)
    s.lathe([(.4, -.5), (.46, -.1), (.2, .2), (.34, .6), (.1, .9)], "gold", 8)
    for a, b in (((-1.5, 0, 2.2), (1.5, 0, 2.2)), ((0, -1.5, 2.2), (0, 1.5, 2.2))):
        s.beam(a, b, .10, .10, "iron", bev=0)
    s.beam((-1.9, 0, 3.2), (1.6, 0, 3.2), .14, .12, "gold", bev=0)
    s.prism([(1.5, 2.8), (2.4, 3.2), (1.5, 3.6)], -.07, .07, "gold", back=True)
    s.prism([(-2.3, 3.7), (-1.6, 3.2), (-2.3, 2.7), (-1.7, 2.7), (-1.1, 3.2), (-1.7, 3.7)], -.07, .07, "gold", back=True)
    # a moon that holds a star
    A = np.linspace(.75, TAU - .75, 17)
    P = [(1.15 * math.cos(a), 4.9 + 1.15 * math.sin(a)) for a in A] + [(.38 + .86 * math.cos(a), 4.9 + .86 * math.sin(a)) for a in np.linspace(TAU - .98, .98, 13)]
    m = len(A)
    V = [(x, y, z) for y in (-.09, .09) for x, z in P]
    k = len(P)
    F = []
    for i in range(m - 1):
        a0, a1 = i, i + 1
        b0, b1 = k - 1 - round(i * 12 / (m - 1)), k - 1 - round((i + 1) * 12 / (m - 1))
        for q in ([(a0, a1, b1, b0)] if b0 != b1 else [(a0, a1, b0)]):
            F += [q[::-1], tuple(j + k for j in q)]
    F += [(i, (i + 1) % k, (i + 1) % k + k, i + k)[::-1] for i in range(k)]
    s.raw(V, F, "gold")
    s.raw([V[i] for i in range(len(V))], [f[::-1] for f in F], "gold")
    s.prism([(.42 + (.52 if i % 2 == 0 else .22) * math.sin(TAU * i / 10), 4.9 + (.52 if i % 2 == 0 else .22) * math.cos(TAU * i / 10)) for i in range(10)], -.09, .09, "gold", .04, back=True)


@piece()
def Ladder(s):
    """leans on a wall, 11 high"""
    for q in (-1, 1):
        s.beam((q * .85, -3.0, 0), (q * .7, -.95, 11.0), .26, .22, "beam", up=(0, -1, 0))
    for i in range(9):
        t = (i + .7) / 9.4
        s.beam((-.8, -3.0 + 2.05 * t, 11 * t), (.8, -3.0 + 2.05 * t, 11 * t), .18, .18, "board3", up=(0, -1, 0), bev=.04)


@piece()
def OldWheel(s):
    """a cart wheel leaning on the wall"""
    from props import wheel
    with s.at(0, -1.35, 2.1, pitch=-12):
        wheel(s, 2.15, .34)


@piece()
def Ridgecomb(s):
    """a row of golden points on the ridge of a great house, 10 long"""
    s.fbox(-5, 5, -.09, .09, .42, .62, "gold", bev=.03)
    for i in range(8):
        x = -4.375 + 1.25 * i
        s.prism([(x - .42, .6), (x + .42, .6), (x + .16, .95), (x, 1.75), (x - .16, .95)], -.08, .08, "gold", .03, back=True)
        s.blob((x + .62, 0, .78), .15, "gold")


@piece()
def Banner(s):
    """a long cloth on an arm, for towers: 3 wide, 9 long"""
    s.tube([(-1.9, -1.0, 12.4), (1.9, -1.0, 12.4)], .12, "gold", 6)
    for q in (-1, 1):
        s.tube([(q * 1.5, -.3, 12.4), (q * 1.5, -1.0, 12.4)], .09, "iron", 5)
        s.blob((q * 2.0, -1.0, 12.4), .22, "gold")
    def f(u, v):
        x = -1.5 + 3 * u
        tail = 1.5 * abs(2 * u - 1) if v == 1 else 0
        return x, -1.0 - .16 * math.sin(v * 5 + u) * v, 12.35 - 8.0 * v - (tail if v == 1 else 0) + (.0)
    s.grid(f, 4, 8, "clothT", both=.05)
    for x in (-1.38, 1.38):
        s.grid(lambda u, v, x=x: (x - .1 + .2 * u, -1.12 - .16 * math.sin(v * 5 + (x + 1.5) / 3) * v, 12.35 - 7.9 * v), 1, 8, "gold_")
    with s.at(0, -1.22, 8.6):
        s.prism([(1.0 * math.sin(TAU * i / 16) * (1 if i % 2 == 0 else .55), 1.0 * math.cos(TAU * i / 16) * (1 if i % 2 == 0 else .55)) for i in range(16)], -.08, .1, "gold", .03)


def bush(s, rx, ry, h, n, seed, bloom=(), spots=0, x0=0.0):
    """a cushion of leaves round a dark heart"""
    m = 10
    P = [(1.0, .10), (1.04, .35), (.88, .66), (.5, .90), (.01, .96)]
    V = [(x0 + rx * .84 * r * math.cos(a), ry * .84 * r * math.sin(a), h * z * .90) for r, z in P for a in np.arange(m) / m * TAU]
    s.raw(V, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(4) for j in range(m)], "leafy3", .70)

    def where(g):
        a, t = g.uniform(0, TAU), math.acos(g.uniform(-.12, 1))
        d = np.array([math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)])
        k = 1 + .10 * math.sin(3 * a + 2 * t) + g.uniform(-.08, .05)
        p = np.array([x0 + rx * d[0] * k, ry * d[1] * k, max(h * (.12 + .86 * max(d[2], 0)) * k, .15)])
        return p, d + [0, 0, .25]
    climb(s, where, n, seed, (.50, .86), bloom, spots)


@piece()
def Shrub(s):
    bush(s, 1.9, 1.7, 2.9, 330, 2)


@piece()
def ShrubRose(s):
    bush(s, 1.8, 1.8, 2.7, 300, 4, ("bloomA", "bloomC", "pinkc"), 30)


@piece()
def ShrubBlue(s):
    """hydrangea: big heads of small blossoms"""
    bush(s, 2.1, 1.8, 2.8, 300, 6, ("bloomD", "bloomD", "bloomC"), 38)


@piece()
def Hedge(s):
    """10 long, 3.4 high, clipped"""
    s.fbox(-4.75, 4.75, -.95, .95, 0, 3.05, "leafy3", bev=.35)

    def where(g):
        a = g.uniform()
        if a < .38:
            return (g.uniform(-4.9, 4.9), g.uniform(-1, 1), 3.12), (0, 0, 1)
        if a < .92:
            q = g.choice((-1, 1))
            return (g.uniform(-4.9, 4.9), q * 1.02, g.uniform(.1, 3.1)), (0, q, .2)
        q = g.choice((-1, 1))
        return (q * 4.85, g.uniform(-1, 1), g.uniform(.1, 3.1)), (q, 0, .2)
    climb(s, where, 760, 9, (.48, .78))
    s.hit(-4.9, 4.9, -1, 1, 0, 3.2)
