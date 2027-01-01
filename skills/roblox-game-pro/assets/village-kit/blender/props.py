"""props.py : what stands outside the houses. The ground is z = 0 and a piece stands on its origin; what has a front looks to -y."""
from core import *
from walls import piece, greens, planks, baluster, knee
from roofs import lean, tile, cap, Way

ring_ = lambda r, n, a0=0.0: [(r * math.cos(a), r * math.sin(a)) for a in np.arange(n) / n * TAU + a0]


def hoop(s, r, z, tag="iron", h=.22, t=.08, n=14):
    s.lathe([(r, z - h / 2), (r + t, z - h / 2), (r + t, z + h / 2), (r, z + h / 2)], tag, n, cap=False)


def rim(s, r0, r1, y0, y1, tag, n=24):
    """a flat ring in the xz plane"""
    A = np.arange(n + 1) / n * TAU
    q = [(r1, y1), (r1, y0), (r0, y0), (r0, y1)]
    V = [(r * math.cos(a), y, r * math.sin(a)) for a in A for r, y in q]
    F = [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j)[::-1] for i in range(n) for j in range(4)]
    s.raw(V, F, tag, uv=[[(j * .9, r1 * A[i]), (j * .9 + .9, r1 * A[i]), (j * .9 + .9, r1 * A[i + 1]), (j * .9, r1 * A[i + 1])][::-1] for i in range(n) for j in range(4)])


def cask(s, h=4.2, r=1.45, lid=True, n=14):
    prof = [(r * .80, 0), (r * .95, h * .22), (r, h * .5), (r * .95, h * .78), (r * .80, h)]
    s.lathe(prof, ["board", "board2", "board2", "board"], n, cap=False)
    for z, k in ((.12, .85), (h * .27, .985), (h * .73, .985), (h - .12, .85)):
        hoop(s, r * k, z, "iron", .26, .06, n)
    if lid:
        s.lathe([(r * .74, h - .16), (.01, h - .16)], "board3", n, cap=False)


@piece()
def Barrel(s):
    cask(s)
    s.hit(-1.2, 1.2, -1.2, 1.2, 0, 4.2)


@piece()
def BarrelBloom(s):
    """half a cask full of flowers"""
    cask(s, 2.3, 1.6, False)
    s.lathe([(1.36, 2.05), (.01, 2.25)], "soil", 12, cap=False)
    for i, (x, y) in enumerate(((0, 0), (.75, .3), (-.75, .2), (.2, -.75), (-.3, .8))):
        greens(s, x - .5, x + .5, y - .35, y + .35, 2.25 + (.35 if i == 0 else 0), 3, 11 + i, (("bloomA", "bloomC", "bloomD"), ("bloomB", "bloomE", "bloomC"))[i % 2], r=(.34, .5))
    s.hit(-1.3, 1.3, -1.3, 1.3, 0, 2.3)


def crate(s, w, h, tag="board", lid=True):
    e = w / 2
    n = 3
    s.fbox(-e + .18, e - .18, -e + .18, e - .18, .05, h * (.95 if lid else .5), "dark", bev=0)
    for q in range(4):
        with s.at(yaw=90 * q):
            for i in range(n):
                s.fbox(-e + .1, e - .1, -e + .02, -e + .16, h * i / n + .04, h * (i + 1) / n - .04, ("board", "board2", "board3")[s.r.integers(3)], bev=.04)
            s.fbox(-e, -e + .34, -e - .06, -e + .12, 0, h, "beam", bev=.05)
            s.fbox(e - .34, e, -e - .04, -e + .12, 0, h, "beam", bev=.05)
            if lid:
                s.beam((-e + .3, -e - .02, .3), (e - .3, -e - .02, h - .3), .3, .12, "beam", up=(0, -1, 0))
    if lid:
        planks(s, -e, e, -e, e, h, ("board", "board3", "board2"), w=e * 2 / 4, t=.14)
    else:
        s.raw([(-e, -e, h * .55), (e, -e, h * .55), (e, e, h * .55), (-e, e, h * .55)], [(0, 1, 2, 3)], "dark")


@piece()
def Crate(s):
    crate(s, 3.2, 3.0)
    s.hit(-1.6, 1.6, -1.6, 1.6, 0, 3.1)


def heap(s, w, d, z, tags_, r, n, seed=3, sq=1.0):
    """fruit in a box"""
    g = np.random.default_rng(seed)
    nx, ny = max(2, round(w / r / 1.85)), max(1, round(d / r / 1.85))
    for i in range(nx):
        for j in range(ny):
            x, y = -w / 2 + w * (i + .5) / nx, -d / 2 + d * (j + .5) / ny
            s.blob((x + g.uniform(-.06, .06), y + g.uniform(-.06, .06), z + g.uniform(-.05, .12) + .25 * (1 - (2 * x / w) ** 2)), r, tags_[g.integers(len(tags_))], squash=sq)


def box_of(s, w, d, h, tags_, r, seed=3, sq=1.0):
    for q, (a, b) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        with s.at(yaw=90 * q):
            s.fbox(-a / 2, a / 2, -b / 2, -b / 2 + .12, 0, h * .46, "board3", bev=.03)
            s.fbox(-a / 2, a / 2, -b / 2, -b / 2 + .12, h * .54, h, "board", bev=.03)
    heap(s, w - .3, d - .3, h * .8, tags_, r, 9, seed, sq)


@piece()
def StreetLamp(s):
    """15 high, a stone foot, two lanterns on curled arms"""
    s.box((0, 0, .35), (1.15, 1.15, .35), "stone3", bev=.14)
    s.box((0, 0, 1.15), (.85, .85, .50), "stone", bev=.14)
    s.lathe([(.62, 1.6), (.66, 1.9), (.40, 2.2), (.34, 2.6)], "iron", 10)
    s.box((0, 0, 7.6), (.26, .26, 5.2), "beam2", bev=.08)
    for z in (3.0, 11.6):
        s.box((0, 0, z), (.36, .36, .16), "gold", bev=.05)
    s.lathe([(.34, 12.8), (.40, 13.0), (.20, 13.3), (.34, 13.65), (.30, 14.0), (.04, 14.9)], "gold", 8)
    for q in (-1, 1):
        s.tube(curve([(0, 0, 10.2), (q * .9, 0, 10.6), (q * 1.6, 0, 11.7), (q * 2.4, 0, 12.0), (q * 2.65, 0, 11.4)], 12), [.13, .10], "iron", 6)
        s.tube(curve([(q * .1, 0, 11.9), (q * .8, 0, 11.75), (q * 1.25, 0, 11.2), (q * 1.0, 0, 10.9)], 8), [.09, .06], "iron", 5)
        with s.at(q * 2.65, 0, 9.0):
            lantern(s, 1.0)
        s.lamp((q * 2.65, 0, 9.6), 30, 1.1)
    s.hit(-.9, .9, -.9, .9, 0, 13)


def lantern(s, k=1.0):
    """hangs from its upper end at z = 2.4 k"""
    with s.at(k=k):
        s.lathe([(.10, -.22), (.26, -.05), (.62, .02), (.66, .16), (.60, .20)], "iron", 6)
        s.lathe([(.44, .20), (.62, 1.28)], "glow", 6, cap=False)
        for i in range(6):
            a = TAU * i / 6
            s.beam((.46 * math.cos(a), .46 * math.sin(a), .16), (.66 * math.cos(a), .66 * math.sin(a), 1.32), .11, .11, "iron", up=(math.cos(a), math.sin(a), 0), bev=0)
        s.lathe([(.66, 1.26), (.88, 1.30), (.84, 1.44), (.34, 1.92), (.16, 2.02), (.16, 2.2), (.05, 2.4)], "iron", 6)


@piece()
def Bench(s):
    for q in (-1, 1):
        x = q * 2.7
        s.fbox(x - .28, x + .28, -1.0, -.45, 0, 1.75, "beam2")
        s.beam((x, .62, 0), (x, 1.0, 4.0), .56, .5, "beam2", up=(1, 0, 0))
        s.fbox(x - .24, x + .24, -1.0, .75, 1.35, 1.75, "beam2")
        s.fbox(x - .30, x + .30, -1.15, .8, 2.75, 3.02, "beam", bev=.08)
        s.fbox(x - .22, x + .22, -.95, -.55, 1.7, 2.78, "beam", bev=.06)
    for i, y in enumerate((-.86, -.30, .26)):
        s.fbox(-3.2, 3.2, y - .25, y + .25, 1.75, 1.98, ("painted", "painted2", "painted")[i], bev=.07)
    for z, y in ((2.55, .60), (3.15, .66), (3.72, .72)):
        s.box((0, y, z), (3.15, .10, .24), "painted", pitch=-6, bev=.07)
    s.hit(-3.2, 3.2, -1.1, .9, 0, 1.98)
    s.hit(-3.2, 3.2, .5, 1.1, 1.98, 4.0)


@piece()
def Well(s):
    """the middle of the village: a round shaft under a roof of its own, eight steps round it"""
    n = 16
    s.lathe([(5.6, 0), (5.6, .42), (5.4, .55), (4.6, .55)], ["stone2", "stone3", "stone3"], 20)
    for row in range(3):
        for i in range(n):
            a = TAU * (i + (.5 if row % 2 else 0)) / n
            r = 3.35
            s.box((r * math.cos(a), r * math.sin(a), 1.05 + row * .95), (.42, r * math.pi / n * .94, .45), ("stone", "stone2", "stone3", "stone4")[s.r.integers(4)], yaw=math.degrees(a), bev=.13)
    s.lathe([(2.95, 1.0), (2.95, 3.5)], "mortar", 20, cap=False)
    s.raw([(x, y, z) for z, r in ((3.5, 2.92), (.9, 2.92)) for x, y in ring_(r, 20)], [(i, 20 + i, 20 + (i + 1) % 20, (i + 1) % 20)[::-1] for i in range(20)], "stone2", .7)
    s.raw([(x, y, 2.2) for x, y in ring_(2.95, 20)], [tuple(range(20))], "pane")
    s.raw([(x, y, 1.1) for x, y in ring_(2.95, 20)], [tuple(range(20))], "blue", .8)
    for i in range(12):
        a = TAU * i / 12
        s.box((3.35 * math.cos(a), 3.35 * math.sin(a), 3.72), (.66, .86, .20), "stone3", yaw=math.degrees(a), bev=.08)
    for q in (-1, 1):
        s.box((q * 3.35, 0, 6.6), (.38, .38, 3.6), "beam2", bev=.10)
        s.box((q * 3.35, 0, 4.1), (.56, .56, .22), "beam", bev=.08)
        for e in (-1, 1):
            s.beam((q * 3.35, 0, 8.4), (q * 3.35, e * 1.8, 10.0), .4, .4, "beam", up=(1, 0, 0))
    s.tube([(-3.9, 0, 7.4), (4.6, 0, 7.4)], .30, "board2", 8)
    s.tube([(-1.0, 0, 7.4), (1.0, 0, 7.4)], .50, "rope", 8)
    s.tube([(4.6, 0, 7.4), (4.75, 0, 6.3)], .12, "iron", 6)
    s.tube([(4.6, 0, 6.3), (5.5, 0, 6.3)], .16, "pale", 6)
    s.tube([(.45, 0, 7.0), (.45, 0, 5.4)], .08, "rope", 5)
    with s.at(.45, 0, 4.1):
        s.lathe([(.50, 0), (.68, 1.0)], "board3", 10)
        hoop(s, .55, .25, "iron", .14, .05, 10)
        hoop(s, .66, .85, "iron", .14, .05, 10)
        with s.at(0, 0, 1.0):
            s.ringtube(.6, .06, "iron", 12, 4)
    for q in (0, 180):
        with s.at(yaw=q):
            W = Way([(-3.6, 9.55), (-2.6, 10.3), (0, 13.0)])
            S = lambda x, t: np.array([x, *W(t)])
            N = lambda x, t: np.array([0, -W.dir(t)[1], W.dir(t)[0]])
            k = round(W.len / 1.25)
            for j in range(k):
                for i in range(6):
                    a = -4.9 + 9.8 * (i - (.5 if j % 2 else 0)) / 5
                    if a < 4.8:
                        tile(s, S, N, a, a + 1.96, j * W.len / k, W.len / k, -4.9, 4.9, .24)
            s.raw([(-4.85, -3.5, 9.35), (4.85, -3.5, 9.35), (4.85, 0, 12.75), (-4.85, 0, 12.75)], [(3, 2, 1, 0)], "under", .95, grain=(1, 0, 0))
            for x in (-4.95, 4.95):
                s.sweep([S(x, t) - N(x, t) * .16 for t in np.linspace(0, W.len, 6)], .26, .60, "beam2", up=(0, 0, 1))
    for i in range(5):
        cap(s, (-5.1 + 2.04 * i, 0, 13.05), (-5.1 + 2.04 * (i + 1) + .15, 0, 13.05), .56)
    s.fbox(-4.4, 4.4, -.3, .3, 9.9, 10.5, "beam", bev=.08)
    for q in (-1, 1):
        s.fbox(q * 3.35 - .3, q * 3.35 + .3, -3.1, 3.1, 9.55, 10.0, "beam", bev=.08)
        with s.at(q * 5.0, 0, 13.6):
            s.lathe([(.30, -.4), (.34, 0), (.14, .3), (.30, .6), (.30, .85), (.04, 1.7)], "gold", 8)
    for q in range(3):
        with s.at(yaw=60 * q):
            s.hit(-3.7, 3.7, -2.2, 2.2, 0, 3.9)
    for q in (0, 45):
        with s.at(yaw=q):
            s.hit(-5.2, 5.2, -5.2 * (1 if q else .42), 5.2 * (1 if q else .42), 0, .55) if q == 0 else None
    s.hit(-3.9, 3.9, -3.9, 3.9, 0, .55)


def picket(s, x, h=3.3, w=.52):
    s.prism([(x - w / 2, .3), (x + w / 2, .3), (x + w / 2, h - .45), (x, h), (x - w / 2, h - .45)], -.30, -.12, ("painted", "painted2")[s.r.integers(2)], .05, back=True)


@piece()
def Fence(s):
    """10 long; posts at its left end only, so a row of them has one post at each joint"""
    for i in range(12):
        picket(s, -4.45 + i * .81 + s.r.uniform(-.03, .03), 3.25 + s.r.uniform(-.08, .08))
    for z in (.95, 2.35):
        s.fbox(-5, 5, -.12, .08, z - .20, z + .20, "beam", bev=.05)
    s.hit(-5, 5, -.3, .3, 0, 4.5)


@piece()
def FencePost(s):
    s.box((0, 0, 1.85), (.34, .34, 1.85), "beam2", bev=.08)
    s.box((0, 0, 3.80), (.44, .44, .12), "beam", bev=.05)
    s.lathe([(.26, 3.9), (.34, 4.15), (.22, 4.45), (.02, 4.6)], "painted", 6)


@piece()
def LowWall(s):
    """a garden wall of field stones, 10 long, 2.6 high"""
    for row, z in enumerate((0, .85, 1.65)):
        x = -5.0
        while x < 4.7:
            w = min(s.r.uniform(1.0, 1.9), 5.0 - x)
            if 5.0 - x - w < .6:
                w = 5.0 - x
            s.fbox(x + .03, x + w - .03, -.75 + .06 * row, .75 - .06 * row, z + .02, z + .80, ("stone", "stone2", "stone3", "stone4")[s.r.integers(4)], bev=.18, wob=.05)
            x += w
    for i in range(5):
        s.fbox(-5 + 2 * i + .03, -5 + 2 * i + 1.97, -.85, .85, 2.42, 2.78, "stone3", bev=.12)
    s.hit(-5, 5, -.8, .8, 0, 2.75)


@piece()
def SignPost(s):
    s.box((0, 0, 4.4), (.30, .30, 4.4), "beam2", bev=.08)
    s.lathe([(.42, 8.8), (.46, 9.0), (.20, 9.4), (.02, 10.0)], "gold", 6)
    for i in range(5):
        a = TAU * i / 5
        s.box((.7 * math.cos(a), .7 * math.sin(a), .3), (.42, .36, .36), "stone", yaw=math.degrees(a), bev=.12)
    for z, yaw, t in ((7.4, 12, "painted"), (6.1, 200, "pale"), (4.8, -48, "painted")):
        with s.at(0, 0, z, yaw=yaw):
            s.prism([(.1, -.48), (3.0, -.48), (3.7, 0), (3.0, .48), (.1, .48)], -.42, -.22, t, .06, back=True)
            s.fbox(.5, 2.7, -.47, -.40, .02, .14, "dark", bev=0)
            s.fbox(.5, 2.1, -.47, -.40, -.22, -.12, "dark", bev=0)
    s.hit(-.5, .5, -.5, .5, 0, 9)


@piece()
def Stall(s):
    """a market stall, 12 wide, 7 deep: striped cloth, fruit, bread"""
    for x in (-5.6, 5.6):
        for y, h in ((-3.2, 8.1), (3.0, 9.9)):
            s.box((x, y, h / 2), (.28, .28, h / 2), "beam2", bev=.07)
        s.fbox(x - .2, x + .2, -3.2, 3.0, 2.0, 2.5, "beam")
    n = 10
    def roof(u, v):
        x = -6.2 + 12.4 * u
        y = -4.5 + 8.2 * v
        z = 8.15 + 2.15 * (v * 8.2 / 7.4) - .55 * math.sin(math.pi * min(v * 1.05, 1)) * .8
        return x, y, z - .10 * abs(math.sin(u * n * math.pi))
    s.grid(roof, n * 2, 5, ["clothT", "clothT", "cream", "cream"], both=.08)
    for i in range(n * 1):
        a, b = -6.2 + 1.24 * i, -6.2 + 1.24 * (i + 1)
        P = [(a, 0), (a, -.85)] + [((a + b) / 2 + .62 * math.cos(q), -.85 - .42 * math.sin(q)) for q in np.linspace(math.pi, 0, 5)][1:-1] + [(b, -.85), (b, 0)]
        with s.at(0, -4.48, 8.12):
            s.prism(P, -.05, .05, ("clothT", "cream")[i % 2], back=True)
    s.fbox(-6.0, 6.0, -3.45, -3.0, 7.75, 8.15, "beam", bev=.06)
    s.fbox(-6.0, 6.0, 2.8, 3.25, 9.6, 10.0, "beam", bev=.06)
    planks(s, -5.6, 5.6, -3.6, -.4, 3.05, ("board", "board3", "board2"), w=.8, t=.2)
    for i in range(9):
        s.fbox(-5.55 + 1.235 * i, -5.55 + 1.235 * i + 1.2, -3.35, -3.15, .3, 2.85, ("painted", "painted2")[i % 2], bev=.06)
    for x, t, r, sd, sq in ((-4.2, ("red", "red", "bloomE"), .34, 1, 1), (-1.4, ("gold_", "bloomB"), .36, 2, 1), (1.4, ("leafy2", "leafy"), .52, 3, .85), (4.2, ("bread", "clay"), .40, 4, .7)):
        with s.at(x, -2.0, 3.05, pitch=0):
            box_of(s, 2.5, 2.6, .85, t, r, sd, sq)
    planks(s, -5.2, 5.2, 1.6, 3.0, 4.6, ("board", "board3"), w=.7, t=.16)
    for x, t in ((-4.2, "teal"), (-3.0, "red"), (-1.7, "gold_"), (.2, "blue"), (1.4, "red"), (3.0, "teal"), (4.3, "gold_")):
        with s.at(x, 2.3, 4.6):
            s.lathe([(.36, 0), (.46, .5), (.40, .95), (.24, 1.15), (.28, 1.35)], t, 8)
            s.lathe([(.32, 1.35), (.32, 1.5), (.10, 1.6)], "rope", 8)
    s.hit(-5.8, 5.8, -3.6, -.3, 0, 3.1)
    s.hit(-5.8, 5.8, 1.6, 3.2, 0, 5.8)
    for x in (-5.6, 5.6):
        s.hit(x - .3, x + .3, -3.5, 3.3, 0, 8.4)
    with s.at(0, -2.6, 5.6):
        lantern(s, .8)
    s.tube([(0, -2.6, 7.5), (0, -2.6, 8.3)], .05, "iron", 5)
    s.lamp((0, -2.6, 6.2), 20, .9)


def wheel(s, r, w=.34, n=12):
    rim(s, r - .34, r, -w / 2, w / 2, "beam", n * 2)
    rim(s, r, r + .07, -w / 2 - .02, w / 2 + .02, "iron", n * 2)
    for i in range(n // 2):
        a = math.pi * i / (n // 2)
        s.beam((-(r - .2) * math.cos(a), 0, -(r - .2) * math.sin(a)), ((r - .2) * math.cos(a), 0, (r - .2) * math.sin(a)), .20, .20, "board3", bev=0)
    with s.at(0, 0, 0, pitch=90):
        s.lathe([(.14, -.42), (.36, -.34), (.40, 0), (.36, .34), (.14, .42)], "beam2", 8)


@piece()
def Cart(s):
    """a farm cart with hay and pumpkins; the shafts point to -y"""
    planks(s, -2.3, 2.3, -3.4, 3.4, 2.7, ("board", "board3", "board2"), w=.92, t=.2, along="y")
    for q in (-1, 1):
        x = q * 2.35
        s.fbox(x - .16, x + .16, -3.4, 3.4, 2.2, 2.7, "beam2")
        for z in (3.1, 3.85):
            s.fbox(x - .10, x + .10, -3.4, 3.4, z - .26, z + .26, "painted", bev=.06)
        for y in (-3.2, 0, 3.2):
            s.fbox(x - .17, x + .17, y - .17, y + .17, 2.5, 4.35, "beam", bev=.06)
        with s.at(q * 3.05, .4, 2.15, yaw=90):
            wheel(s, 2.15, .36)
        s.sweep(curve([(q * 1.6, -3.0, 2.45), (q * 1.6, -5.2, 2.2), (q * 1.5, -7.2, 1.45), (q * 1.45, -8.6, .2)], 9), .28, .28, "beam")
    s.tube([(-3.1, .4, 2.15), (3.1, .4, 2.15)], .2, "iron", 6)
    for y in (-3.4, 3.4):
        for z in (3.1, 3.85):
            s.fbox(-2.3, 2.3, y - .1, y + .1, z - .26, z + .26, "painted2", bev=.06)
    g = np.random.default_rng(5)
    hay(s, 0, 1.0, 2.8, 2.1, 2.2, 2.4, g)
    for x, y, r in ((-1.3, -1.9, .85), (.4, -2.3, .75), (1.5, -1.5, .7), (-.2, -1.2, .8)):
        pumpkin(s, x, y, 2.75, r)
    s.hit(-2.5, 2.5, -3.5, 3.5, 0, 4.6)


def pumpkin(s, x, y, z, r):
    n = 9
    with s.at(x, y, z):
        for i in range(n):
            a = TAU * i / n
            with s.at(yaw=math.degrees(a)):
                P = [(r * .52 + r * .5 * math.cos(b), 0, r * .72 + r * .72 * math.sin(b)) for b in np.linspace(-1.9, 1.9, 7)]
                s.sweep(P, r * .66, r * .28, "clay" if i % 2 else "bloomE", up=(1, 0, 0), k=1.05)
        s.tube([(0, 0, r * 1.2), (.05, .02, r * 1.55), (.18, .05, r * 1.75)], [r * .16, r * .10], "leafy3", 6)


def hay(s, x, y, z, a, b, h, g, n=70):
    with s.at(x, y, z):
        P = [(1, 0), (1.04, .25), (.92, .55), (.6, .85), (.2, 1.0), (.01, 1.02)]
        m = 14
        V = [(a * r * math.cos(t) * (1 + .05 * math.sin(5 * t + 9 * q)), b * r * math.sin(t) * (1 + .05 * math.cos(4 * t + 7 * q)), h * q) for r, q in P for t in np.arange(m) / m * TAU]
        s.raw(V, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(P) - 1) for j in range(m)], "gold_", .95)
        for i in range(n):
            t, q = g.uniform(0, TAU), g.uniform(.05, .95)
            r = np.interp(q, [p[1] for p in P], [p[0] for p in P])
            p = np.array([a * r * math.cos(t), b * r * math.sin(t), h * q])
            d = unit(np.array([math.cos(t) * .6 + g.uniform(-.6, .6), math.sin(t) * .6 + g.uniform(-.6, .6), g.uniform(-.7, .5)]))
            w = unit(np.cross(d, (.1, .2, 1))) * .05
            l = g.uniform(.5, 1.0)
            s.raw([p - w, p + w, p + d * l], [(0, 1, 2), (2, 1, 0)], ("gold_", "bloomB", "rope")[g.integers(3)], g.uniform(.9, 1.15))


@piece()
def Haystack(s):
    hay(s, 0, 0, 0, 3.0, 2.8, 4.2, np.random.default_rng(2), 130)
    s.beam((1.9, -2.8, 0), (.6, -1.6, 6.0), .2, .2, "beam")
    s.hit(-2.2, 2.2, -2.0, 2.0, 0, 4)


@piece()
def Logs(s):
    """fire wood under a little roof, 8 long; its back leans on a wall"""
    g = np.random.default_rng(4)
    for x in (-4.0, 4.0):
        s.fbox(x - .22, x + .22, -2.3, -1.9, 0, 4.6, "beam2")
        s.fbox(x - .22, x + .22, -.5, -.1, 0, 5.8, "beam2")
    s.fbox(-4.2, 4.2, -2.4, 0, 0, .3, "beam")
    for j in range(5):
        for i in range(9 - j % 2):
            x = -3.55 + .86 * (i + (.5 if j % 2 else 0)) + g.uniform(-.04, .04)
            z = .75 + j * .74
            r = g.uniform(.36, .43)
            with s.at(x, 0, z, pitch=90):
                s.lathe([(r, .25), (r, 2.25)], "dark", 8, cap=False)
                s.lathe([(r, 2.25), (.01, 2.27)], "pale", 8, cap=False)
    lean(s, -4.7, 4.7, -3.2, -.05, 4.7, 6.3, 1.9, 1.3)
    s.hit(-4.3, 4.3, -2.5, 0, 0, 5)


@piece()
def Planter(s):
    """a stone trough with flowers, 5 long"""
    s.box((0, 0, .85), (2.5, .95, .85), "stone", bev=.16, taper=1.06)
    s.box((0, 0, 1.75), (2.75, 1.15, .16), "stone3", bev=.08)
    s.box((0, 0, 1.88), (2.35, .78, .08), "soil", bev=0)
    greens(s, -2.2, 2.2, -.7, .1, 2.0, 9, 5, ("bloomA", "bloomC", "bloomD"))
    greens(s, -2.2, 2.2, -.1, .8, 2.25, 9, 8, ("bloomB", "bloomE", "bloomC"))
    s.hit(-2.7, 2.7, -1.1, 1.1, 0, 2.2)


@piece()
def Bridge(s):
    """a stone bridge along y, 48 long, 14 wide between its walls, high enough for a stream 26 wide"""
    L, W, RISE = 24.0, 7.0, 3.6
    deck = lambda y: RISE * .5 * (1 + math.cos(math.pi * max(-1, min(1, y / L))))
    AW, BOT = 13.0, -6.5
    crown = RISE - 1.7
    def arch(y):
        return BOT if abs(y) >= AW else BOT + (crown - BOT) * math.sqrt(max(1 - (y / AW) ** 2, 0)) ** .92
    Y = np.linspace(-L, L, 33)
    # the way: slabs in rows across
    ny = 24
    for j in range(ny):
        y0, y1 = -L + 2 * L * j / ny, -L + 2 * L * (j + 1) / ny
        k = 5 if j % 2 else 4
        for i in range(k):
            x0, x1 = -W + .1 + (2 * W - .2) * i / k, -W + .1 + (2 * W - .2) * (i + 1) / k
            z0, z1 = deck(y0) + .04, deck(y1) + .04
            g = .05
            V = [(x0 + g, y0 + g, z0), (x1 - g, y0 + g, z0), (x1 - g, y1 - g, z1), (x0 + g, y1 - g, z1)]
            V += [(x0, y0, z0 - .12), (x1, y0, z0 - .12), (x1, y1, z1 - .12), (x0, y1, z1 - .12)]
            s.raw(V, [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], ("slab", "slab2", "slab3", "slab")[s.r.integers(4)], 1 + s.r.uniform(-.05, .05))
    # the arch from below
    A = np.linspace(-AW, AW, 25)
    s.raw([(x, y, arch(y)) for y in A for x in (-W - .3, W + .3)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(24)], "stone2", .72)
    for q in (-90, 90):
        with s.at(yaw=q):
            y0, y1 = -W - .95, -W - .1
            m = 21                                                                       # the stones of the arch
            for i in range(m):
                a, b = math.pi * i / m, math.pi * (i + 1) / m
                P = []
                for t, o in ((a, 0), (b, 0), (b, 1.5), (a, 1.5)):
                    P.append((-(AW + o) * math.cos(t), BOT + (crown - BOT + o) * math.sin(t) ** .92 if 0 < t < math.pi else BOT))
                s.prism(P, y0 - (.35 if i == m // 2 else .15), y1, ("stone3", "stone", "stone4")[i % 3], .12)
            ring = lambda u: BOT if abs(u) >= AW + 1.45 else BOT + (crown - BOT + 1.45) * math.sqrt(max(1 - (u / (AW + 1.45)) ** 2, 0)) ** .92
            z = BOT
            row = 0
            while z < RISE:
                u = -L - (1.6 if row % 2 else 0)
                while u < L:
                    w = s.r.uniform(2.4, 3.6)
                    a, b = max(u, -L), min(u + w, L)
                    u += w
                    if b - a < .5:
                        continue
                    xs = np.linspace(a + .04, b - .04, 5)
                    lo = [max(z + .04, ring(x) if abs(x) < AW + 1.4 else z + .04) for x in xs]
                    hi = [min(z + 1.66, deck(x) - .05) for x in xs]
                    ok = [i for i in range(5) if hi[i] - lo[i] > .22]
                    if len(ok) < 2 or ok != list(range(ok[0], ok[-1] + 1)):
                        continue
                    s.prism([(xs[i], lo[i]) for i in ok] + [(xs[i], hi[i]) for i in ok[::-1]], y0 + s.r.uniform(-.05, .05), y1, ("stone", "stone2", "stone3", "stone4")[s.r.integers(4)], .13)
                z += 1.7
                row += 1
            U = np.linspace(-L, L, 41)                                                   # what one sees between the stones
            V = [(u, y0 + .28, zz) for u in U for zz in ((BOT if abs(u) >= AW + 1 else ring(u) - .3), deck(u) - .05)]
            s.raw(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(40)], "mortar", .8)
            # the wall beside the way
            n = 16
            for i in range(n):
                a, b = -L + 2 * L * i / n, -L + 2 * L * (i + 1) / n
                for h0, h1, t, o in ((0, 1.0, "stone", 0), (1.0, 2.0, "stone2", 0), (2.0, 2.42, "stone3", .16)):
                    e = (b - a) * (.0 if h0 != 1.0 else .5)
                    p, q_ = a + e, min(b + e, L)
                    if q_ - p < .3:
                        continue
                    s.prism([(p + .03, deck(p) + h0 + .02), (q_ - .03, deck(q_) + h0 + .02), (q_ - .03, deck(q_) + h1), (p + .03, deck(p) + h1)], y0 + .02 - o, y1 + .10 + o, ("stone", "stone3", "stone4", "stone2")[s.r.integers(4)] if h0 != 2.0 else t, .09, back=True)
            for u in (-L + .5, L - .5):
                with s.at(u, -W - .48, 0):
                    z = deck(u)
                    s.box((0, 0, z + .2), (1.0, 1.0, 3.2), "stone", bev=.16)
                    s.box((0, 0, z + 3.55), (1.25, 1.25, .22), "stone3", bev=.09)
                    with s.at(0, 0, z + 3.77):
                        lantern(s, 1.15)
                    s.lamp((0, 0, z + 4.6), 26, 1.0)
    k = 8
    for i in range(k):
        a, b = -L + 2 * L * i / k, -L + 2 * L * (i + 1) / k
        s.ramp(-W, W, a, deck(a) + .04, b, deck(b) + .04, 1.0)
        for q in (-1, 1):
            s.hit(min(q * (W - .1), q * (W + 1)), max(q * (W - .1), q * (W + 1)), a, b, min(deck(a), deck(b)) - 1, max(deck(a), deck(b)) + 5)


@piece()
def MillWheel(s):
    """the wheel of the water mill, 21 across, 4.4 wide; it turns round the y axis through its origin"""
    R, w = 10.5, 2.2
    for q in (-1, 1):
        rim(s, R - 1.5, R - .55, q * w - .22, q * w + .22, "beam", 24)
        rim(s, R * .5, R * .5 + .6, q * w - .16, q * w + .16, "beam2", 16)
        for i in range(8):
            a = TAU * i / 8
            s.beam((.5 * math.cos(a), q * w, .5 * math.sin(a)), ((R - .8) * math.cos(a), q * w, (R - .8) * math.sin(a)), .62, .34, "beam2", up=(0, q, 0))
        with s.at(0, q * w, 0, pitch=90):
            s.lathe([(1.2, -.3), (1.3, 0), (1.2, .3)], "iron", 12)
    for i in range(16):
        a = TAU * (i + .5) / 16
        d, t = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        s.beam(d * (R - 1.1) + [0, -w - .1, 0], d * (R - 1.1) + [0, w + .1, 0], .26, 2.3, ("board", "board2", "board3")[i % 3], up=t)
        s.beam(d * (R - .15) + t * .55 + [0, -w - .1, 0], d * (R - .15) + t * .55 + [0, w + .1, 0], .22, 1.3, "board2", up=unit(t * .4 + d))
    with s.at(0, 0, 0, pitch=90):
        s.lathe([(.55, -3.6), (.62, -3.3), (.62, 3.3), (.55, 3.6)], "beam2", 10)


@piece()
def Trough(s):
    """carries the water to the wheel: a wooden gutter on trestles, 20 long along x, its bed 12 above the ground"""
    for y in (-1.3, 1.3):
        s.fbox(-10, 10, y - .16, y + .16, 11.6, 13.2, "board", bev=.05)
    planks(s, -10, 10, -1.3, 1.3, 11.8, ("board2", "board"), w=.9, t=.2)
    s.raw([(-10, -1.2, 12.7), (10, -1.2, 12.7), (10, 1.2, 12.7), (-10, 1.2, 12.7)], [(0, 1, 2, 3)], "pane")
    s.raw([(-10, -1.2, 12.1), (10, -1.2, 12.1), (10, 1.2, 12.1), (-10, 1.2, 12.1)], [(0, 1, 2, 3)], "blue", 1.1)
    for x in (-7, 3):
        for q in (-1, 1):
            s.beam((x, q * 2.4, -4), (x, q * 1.2, 11.5), .6, .6, "beam2", up=(1, 0, 0))
        s.fbox(x - .3, x + .3, -1.9, 1.9, 11.1, 11.6, "beam")
        s.beam((x, -2.0, 3), (x, 1.6, 9), .4, .3, "beam", up=(1, 0, 0))
        s.hit(x - .4, x + .4, -2.4, 2.4, -4, 9)


@piece()
def Bunting(s):
    """little flags on a string, 24 long, hanging 2.4 deep"""
    f = lambda u: np.array([-12 + 24 * u, 0, -2.4 * 4 * u * (1 - u)])
    s.tube([f(u) for u in np.linspace(0, 1, 13)], .06, "rope", 4)
    c = ("red", "gold_", "teal", "cream", "blue", "pinkc")
    for i in range(15):
        a, b = f((i + .15) / 15), f((i + .85) / 15)
        m = (a + b) / 2 - [0, 0, 1.5]
        s.raw([a, b, m], [(0, 1, 2), (2, 1, 0)], c[i % 6])


@piece()
def Pole(s):
    """12 high, for the strings of flags"""
    s.box((0, 0, 6.2), (.24, .24, 6.2), "painted", bev=.07)
    s.box((0, 0, .5), (.7, .7, .5), "stone3", bev=.14)
    s.lathe([(.36, 12.4), (.42, 12.7), (.2, 13.1), (.02, 14.0)], "gold", 8)
    s.hit(-.5, .5, -.5, .5, 0, 12)


@piece()
def Sacks(s):
    for x, y, r, h, t in ((-.9, 0, .95, 1.9, "sack"), (.9, .2, .9, 2.1, "linen"), (.1, -1.1, .8, 1.5, "sack")):
        with s.at(x, y, 0, yaw=s.r.uniform(0, 90)):
            s.lathe([(r * .75, 0), (r, h * .3), (r * .92, h * .62), (r * .5, h * .84), (r * .28, h * .9), (r * .5, h * 1.06)], t, 9)
            hoop(s, r * .28, h * .9, "rope", .16, .08, 8)
    s.hit(-1.8, 1.8, -1.6, 1.0, 0, 1.8)


def rock(s, x, y, z, r, squash=.72, seed=1, n=22, tag="stone"):
    """a boulder with broken faces: the hull of points on an egg"""
    import bmesh
    g = np.random.default_rng(seed)
    bm = bmesh.new()
    for i in range(n):
        d = unit(g.normal(0, 1, 3))
        k = g.uniform(.86, 1.08)
        bm.verts.new((x + d[0] * r * k, y + d[1] * r * k * .9, z + d[2] * r * squash * k))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.verts.index_update()
    P = [v.co[:] for v in bm.verts]
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    s.raw(P, F, tag)


@piece()
def Rocks(s):
    for i, (x, y, z, r, t) in enumerate(((0, 0, .7, 1.7, "stone2"), (1.9, .5, .4, 1.05, "stone4"), (-1.8, .9, .3, .95, "stone"), (.7, -1.7, .2, .75, "stone2"), (-1.2, -1.3, .1, .5, "stone4"))):
        rock(s, x, y, z, r, .74, 11 + i, 26, t)
    s.hit(-1.5, 1.5, -1.3, 1.3, 0, 1.8)


@piece()
def RockBig(s):
    for i, (x, y, z, r, t) in enumerate(((0, 0, 1.6, 3.6, "stone2"), (3.2, 1.0, .9, 2.2, "stone4"), (-2.9, -1.0, .6, 1.8, "stone"), (1.2, -3.0, .3, 1.2, "stone2"))):
        rock(s, x, y, z, r, .86, 31 + i, 34, t)
    s.hit(-3, 3, -2.6, 2.6, 0, 4.2)
    s.hit(1.5, 5, -.8, 2.6, 0, 2.6)


def slabs(s, cells, tag=("slab", "slab2", "slab3", "stone4"), z=.16, gap=.09):
    """flat stones: outlines in the xy plane"""
    for P in cells:
        P = np.asarray(P, float)
        c = P.mean(0)
        k = s.r.uniform(-.03, .03)
        top = c + (P - c) * (1 - gap / max(np.linalg.norm(P - c, axis=1).mean(), .3))
        low = c + (P - c) * (1 - gap * .35 / max(np.linalg.norm(P - c, axis=1).mean(), .3))
        n = len(P)
        V = [(x, y, z + k) for x, y in top] + [(x, y, 0) for x, y in low]
        F = [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        a = np.array(V[1]) - V[0]
        b = np.array(V[2]) - V[0]
        if np.cross(a, b)[2] < 0:
            F = [f[::-1] for f in F]
        s.raw(V, F, tag[s.r.integers(len(tag))], 1 + s.r.uniform(-.06, .05))


@piece()
def PaveRing(s):
    """an eighth of the paving round the well, from 5.7 to 27 out; eight of them close the ring"""
    r = 5.7
    rings = (1.7, 2.1, 1.2, 2.3, 2.3, 1.2, 2.4, 2.4, 1.2, 2.5, 2.0)
    for j, w in enumerate(rings):
        thin = w < 1.5
        n = max(3, round((r + w / 2) * math.pi / 4 / (1.5 if thin else 2.5)))
        for i in range(n):
            a, b = math.pi / 4 * i / n, math.pi / 4 * (i + 1) / n
            k = 3
            P = [((r + w) * math.cos(t), (r + w) * math.sin(t)) for t in np.linspace(a, b, k)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(b, a, k)]
            slabs(s, [P], ("clay", "clay2", "brick") if thin else ("slab", "slab2", "slab3", "stone4"), .18)
        r += w


def flagfield(s, w, d, seed, keep):
    """broken flagstones over w x d; keep(x, y) thins them out at the rim"""
    g = np.random.default_rng(seed)
    nx, ny = round(w / 2.6), round(d / 2.2)
    X = np.array([[-w / 2 + w * i / nx for i in range(nx + 1)] for j in range(ny + 1)]) + g.uniform(-.42, .42, (ny + 1, nx + 1))
    Y = np.array([[-d / 2 + d * j / ny for i in range(nx + 1)] for j in range(ny + 1)]) + g.uniform(-.38, .38, (ny + 1, nx + 1))
    for j in range(ny):
        for i in range(nx):
            P = [(X[a, b], Y[a, b]) for a, b in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
            c = np.mean(P, 0)
            if g.uniform() > keep(*c):
                continue
            slabs(s, [P], z=.16, gap=.13)


@piece()
def Flags(s):
    """a stretch of the street, 12 long along x, 11 wide, broken at the rims"""
    flagfield(s, 12, 11, 3, lambda x, y: 1 if abs(y) < 3.6 else .55)


@piece()
def FlagsB(s):
    flagfield(s, 12, 11, 8, lambda x, y: 1 if abs(y) < 3.2 else .5)


@piece()
def StepStones(s):
    """a garden path, 10 long along y, 3 wide"""
    g = np.random.default_rng(2)
    for i in range(5):
        c = np.array([g.uniform(-.35, .35), -4 + 2 * i])
        n = 7
        slabs(s, [[(c[0] + g.uniform(1.0, 1.3) * math.cos(a), c[1] + g.uniform(.72, .9) * math.sin(a)) for a in np.arange(n) / n * TAU]], z=.2)


@piece()
def Patchbed(s):
    """a bed of cabbages, carrots and pumpkins, 9 x 5, framed with boards"""
    s.raw([(-4.4, -2.4, .42), (4.4, -2.4, .42), (4.4, 2.4, .42), (-4.4, 2.4, .42)], [(0, 1, 2, 3)], "soil")
    for q in (-1, 1):
        s.fbox(-4.6, 4.6, q * 2.5 - .12, q * 2.5 + .12, 0, .75, "board", bev=.05)
        s.fbox(q * 4.5 - .12, q * 4.5 + .12, -2.5, 2.5, 0, .75, "board2", bev=.05)
    for i in range(4):
        s.raw([(-4.3, -1.8 + 1.2 * i - .3, .43), (4.3, -1.8 + 1.2 * i - .3, .43), (4.3, -1.8 + 1.2 * i, .72), (-4.3, -1.8 + 1.2 * i, .72)], [(0, 1, 2, 3)], "soil", 1.12)
        s.raw([(-4.3, -1.8 + 1.2 * i, .72), (4.3, -1.8 + 1.2 * i, .72), (4.3, -1.8 + 1.2 * i + .3, .43), (-4.3, -1.8 + 1.2 * i + .3, .43)], [(0, 1, 2, 3)], "soil", .9)
    g = np.random.default_rng(3)
    for i in range(6):                                                                     # cabbages
        x, y = -3.6 + 1.42 * i, -1.8
        s.blob((x, y, 1.02), .36, "leafy2")
        for j in range(7):
            a = TAU * j / 7 + g.uniform(-.2, .2)
            d, w = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            p = np.array([x, y, .72])
            V = [p, p + d * .5 - w * .34 + [0, 0, .18], p + d * .78 + [0, 0, .42], p + d * .5 + w * .34 + [0, 0, .18]]
            s.raw(V, [(0, 1, 2, 3), (3, 2, 1, 0)], ("leafy", "leafy2")[j % 2])
    for i in range(9):                                                                     # carrots
        x, y = -3.9 + .97 * i, -.6
        s.bit((x, y, .74), .16, "clay")
        for j in range(4):
            a = g.uniform(0, TAU)
            d = np.array([math.cos(a) * .35, math.sin(a) * .35, 1])
            w = np.array([-math.sin(a), math.cos(a), 0]) * .09
            p = np.array([x, y, .78])
            s.raw([p - w * .3, p + d * .5 - w, p + d * .95, p + d * .5 + w], [(0, 1, 2, 3), (3, 2, 1, 0)], "leafy", 1.05)
    for i, x in enumerate((-3.2, -.6, 1.9, 3.6)):
        pumpkin(s, x, .6 + .9 * (i % 2), .6, .55 + .12 * (i % 2))
    greens(s, -4.0, 4.0, .9, 2.0, .62, 9, 4, ("bloomB",), r=(.2, .3))


@piece()
def Jetty(s):
    """a small landing of planks over the water, 6 wide, 10 long towards -y"""
    planks(s, -3, 3, -10, 0, 0, ("board", "board2", "board3"), w=1.0, t=.25, along="x")
    for x in (-2.7, 2.7):
        for y in (-9.4, -4.8, -.6):
            s.box((x, y, -1.4), (.34, .34, 3.0), "beam2", bev=.08)
    s.hit(-3, 3, -10, 0, -.6, 0)
