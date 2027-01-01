"""rooms.py : furniture. The floor is z = 0. What stands at a wall has its back at y = 0 and looks to -y; what hangs from a ceiling hangs from z = 0."""
from core import *
from walls import piece, greens, planks, baluster
from props import cask, hoop, lantern, heap, box_of


def leg(s, x, y, h, r=.22, tag="beam"):
    with s.at(x, y, 0):
        s.lathe([(r * .9, 0), (r * 1.15, .12), (r * .7, h * .22), (r * 1.2, h * .5), (r * .7, h * .78), (r * 1.1, h)], tag, 8, cap=False)


def candle(s, x, y, z, h=.7, r=.13):
    with s.at(x, y, z):
        s.lathe([(r * 2.4, 0), (r * 2.6, .08), (r * 1.1, .12)], "gold", 8)
        s.lathe([(r, .1), (r * .95, h)], "ivory", 7)
        s.lathe([(.02, h + .02), (.085, h + .16), (.01, h + .42)], "glow", 6, cap=False)


def mug(s, x, y, z, t="board3"):
    with s.at(x, y, z):
        s.lathe([(.24, 0), (.27, .5), (.21, .5), (.20, .40), (.01, .42)], [t, t, t, "cream"], 8, cap=False)
        with s.at(.28, 0, .26):
            s.ringtube(.15, .04, t, 8, 4)


def plate(s, x, y, z, food=None):
    with s.at(x, y, z):
        s.lathe([(.26, 0), (.55, .08), (.50, .09), (.01, .05)], "ivory", 12, cap=False)
        if food == "bread":
            with s.at(0, 0, .2, pitch=90, yaw=30):
                s.lathe([(.04, -.42), (.20, -.3), (.24, 0), (.20, .3), (.04, .42)], "bread", 7)
        if food == "fruit":
            for a, t in ((0, "red"), (2.1, "gold_"), (4.2, "leafy2")):
                s.blob((.2 * math.cos(a), .2 * math.sin(a), .24), .19, t)


@piece()
def Table(s):
    """round, 4.8 across"""
    n = 18
    s.lathe([(2.2, 2.78), (2.4, 2.86), (2.4, 3.02), (2.32, 3.08), (.01, 3.08)], ["beam2", "beam", "beam", "board3"], n, cap=False)
    s.lathe([(2.0, 2.78), (.01, 2.78)][::-1], "beam2", n, cap=False)
    s.lathe([(.42, .4), (.55, .7), (.30, 1.1), (.44, 1.8), (.28, 2.3), (.60, 2.8)], "beam", 10, cap=False)
    for i in range(4):
        with s.at(yaw=90 * i + 45):
            s.sweep(curve([(.2, 0, .8), (.9, 0, .55), (1.5, 0, .16)], 6), .34, .30, "beam2")
    s.lathe([(1.25, 3.09), (1.3, 3.10), (.01, 3.11)], "clothT", 16, cap=False)
    candle(s, 0, 0, 3.1)
    mug(s, -1.3, -.9, 3.08)
    mug(s, 1.4, .6, 3.08)
    plate(s, .4, -1.5, 3.08, "bread")
    plate(s, -.7, 1.4, 3.08, "fruit")
    s.hit(-1.8, 1.8, -1.8, 1.8, 0, 3.1)


@piece()
def Chair(s):
    for x in (-.85, .85):
        s.beam((x, -.85, 0), (x, -.85, 1.95), .28, .28, "beam", up=(0, -1, 0))
        s.beam((x, .85, 0), (x, 1.05, 4.3), .28, .28, "beam", up=(0, -1, 0))
    s.fbox(-1.05, 1.05, -1.08, 1.02, 1.90, 2.10, "board3", bev=.07)
    s.fbox(-.92, .92, -.95, .82, 2.10, 2.28, "clothT", bev=.09)
    for z, h in ((2.75, .12), (4.05, .24)):
        s.box((0, .93 + (z - 2.7) * .05, z), (.78, .09, h), "beam", bev=.05)
    for x in (-.45, 0, .45):
        s.box((x, .95, 3.35), (.10, .06, .6), "board3", bev=.03)
    for y in (-.85, .85):
        s.fbox(-.8, .8, y - .07, y + .07, .8, .98, "beam2", bev=.03)
    s.hit(-1, 1, -1, 1, 0, 2.25)


@piece()
def LongTable(s):
    """10 long, laid for a feast, with a bench on both sides"""
    planks(s, -5, 5, -1.7, 1.7, 3.1, ("board3", "board", "board3"), w=.85, t=.26)
    for x in (-3.8, 3.8):
        s.fbox(x - .26, x + .26, -1.4, 1.4, 2.6, 2.86, "beam2")
        s.fbox(x - .26, x + .26, -1.4, 1.4, 0, .34, "beam2")
        for q in (-1, 1):
            s.beam((x, q * 1.1, .2), (x, -q * .9, 2.8), .4, .3, "beam", up=(1, 0, 0))
    s.fbox(-3.8, 3.8, -.18, .18, 1.2, 1.6, "beam2")
    for q in (-1, 1):
        planks(s, -4.7, 4.7, q * 3.0 - .6, q * 3.0 + .6, 1.95, ("board", "board3"), w=.6, t=.2)
        for x in (-3.6, 3.6):
            s.fbox(x - .22, x + .22, q * 3 - .5, q * 3 + .5, 0, 1.75, "beam2")
    s.raw([(-4.9, -.62, 3.12), (4.9, -.62, 3.12), (4.9, .62, 3.12), (-4.9, .62, 3.12)], [(0, 1, 2, 3)], "clothT")
    for x in (-3.0, 3.0):
        candle(s, x, 0, 3.12, .9)
    with s.at(0, 0, 3.12):
        s.lathe([(.5, 0), (1.0, .35), (.92, .38), (.01, .2)], "copper", 12, cap=False)
        heap(s, 1.4, 1.2, .5, ("red", "gold_", "leafy2", "bloomE"), .27, 8, 5)
    for i, x in enumerate((-4.0, -1.7, 1.7, 4.0)):
        for q in (-1, 1):
            plate(s, x, q * 1.12, 3.11, ("bread", "fruit", None)[(i + (q > 0)) % 3])
            mug(s, x + .8, q * 1.05, 3.11, ("board3", "copper")[i % 2])
    s.hit(-5, 5, -1.7, 1.7, 0, 3.1)
    for q in (-1, 1):
        s.hit(-4.7, 4.7, min(q * 2.4, q * 3.6), max(q * 2.4, q * 3.6), 0, 1.95)


@piece()
def Bed(s):
    """5.4 wide, 9 long; its head is at y = 0"""
    for x in (-2.55, 2.55):
        for y, h in ((-.3, 5.0), (-8.7, 3.4)):
            s.box((x, y, h / 2), (.26, .26, h / 2), "beam2", bev=.08)
            with s.at(x, y, h):
                s.lathe([(.30, 0), (.36, .16), (.22, .34), (.30, .56), (.05, .86)], "gold", 8)
        s.fbox(x - .18, x + .18, -8.7, -.3, 1.0, 1.7, "beam", bev=.06)
    P = [(-2.35, 1.0), (2.35, 1.0), (2.35, 3.9)] + [(2.35 * math.cos(a), 3.9 + 1.0 * math.sin(a)) for a in np.linspace(.2, math.pi - .2, 9)] + [(-2.35, 3.9)]
    s.prism(P, -.42, -.18, "painted", .08, back=True)
    with s.at(0, -.46, 4.1):
        s.prism([(.45 * math.sin(TAU * i / 10) * (1 if i % 2 else .45), .45 * math.cos(TAU * i / 10) * (1 if i % 2 else .45)) for i in range(10)], -.08, .05, "gold", .04)
    s.prism([(-2.35, 1.0), (2.35, 1.0), (2.35, 2.6)] + [(2.35 * math.cos(a), 2.6 + .5 * math.sin(a)) for a in np.linspace(.2, math.pi - .2, 7)] + [(-2.35, 2.6)], -8.82, -8.58, "painted", .08, back=True)
    s.fbox(-2.35, 2.35, -8.5, -.45, 1.3, 2.15, "ivory", bev=.2)
    n, m = 10, 12
    def quilt(u, v):
        x = -2.62 + 5.24 * u
        y = -8.45 + 5.6 * v
        e = max(abs(x) - 2.2, 0)
        return x * (1 if e < .3 else .985), y, 2.42 - (e / .42) ** 2 * .75 + .05 * math.sin(u * 5 * TAU / 2) * math.sin(v * 6 * TAU / 2)
    s.grid(quilt, n, m, "clothT", both=.1)
    s.box((0, -2.75, 2.46), (2.55, .34, .12), "cream", bev=.08)
    for x in (-1.15, 1.15):
        s.box((x, -1.35, 2.5), (.98, .62, .30), "ivory", pitch=10, bev=.24)
    s.hit(-2.6, 2.6, -8.8, -.1, 0, 2.4)


def books(s, x0, x1, y, z, h, g):
    x = x0
    while x < x1 - .15:
        w = g.uniform(.16, .34)
        k = h * g.uniform(.68, .95)
        t = ("red", "blue", "teal", "gold_", "board2", "leafy3", "clay2", "pinkc")[g.integers(8)]
        if g.uniform() < .12:
            x += .4
            continue
        lean_ = 10 if g.uniform() < .12 else 0
        s.box((x + w / 2, y, z + k / 2), (w / 2, .42, k / 2), t, roll=lean_, bev=.03)
        s.box((x + w / 2, y - .425, z + k * .78), (w / 2, .012, .05), "gold", roll=lean_, bev=0)
        x += w + .02


def pot(s, x, y, z, t, r=.34, k=1.0):
    with s.at(x, y, z):
        s.lathe([(r * .7, 0), (r, r * .8), (r * .9, r * 1.6), (r * .55, r * 1.95), (r * .66, r * 2.2)], t, 9)


@piece()
def Shelf(s):
    """books and jars, 6.6 wide, 9 high"""
    g = np.random.default_rng(7)
    s.fbox(-3.2, 3.2, -.14, 0, 0, 8.6, "dark", bev=0)
    for x in (-3.2, 3.2):
        s.fbox(x - .16, x + .16, -1.3, 0, 0, 8.7, "beam", bev=.06)
    for z in (.3, 2.5, 4.5, 6.5, 8.55):
        s.fbox(-3.1, 3.1, -1.25, 0, z - .12, z + .06, "board3", bev=.04)
    s.fbox(-3.5, 3.5, -1.5, .0, 8.6, 8.95, "beam2", bev=.10)
    s.fbox(-3.3, 3.3, -1.38, -1.15, 0, .42, "beam2", bev=.05)
    books(s, -3.0, .4, -.62, .36, 1.9, g)
    pot(s, 1.1, -.65, .36, "teal", .42)
    pot(s, 2.2, -.65, .36, "clay", .46)
    books(s, -1.0, 3.0, -.62, 2.56, 1.75, g)
    pot(s, -2.4, -.65, 2.56, "gold_", .40)
    pot(s, -1.6, -.6, 2.56, "blue", .30)
    books(s, -3.0, 3.0, -.62, 4.56, 1.7, g)
    for i, t in enumerate(("red", "teal", "gold_", "pinkc", "leafy2")):
        with s.at(-2.5 + 1.2 * i, -.65, 6.56):
            s.lathe([(.32, 0), (.36, .3), (.36, .8), (.22, 1.0)], t, 8, cap=False)
            s.lathe([(.26, 1.0), (.26, 1.22), (.01, 1.26)], "rope", 8, cap=False)
    s.hit(-3.3, 3.3, -1.4, 0, 0, 8.9)


@piece()
def Cupboard(s):
    """a dresser with painted doors and plates, 6 wide, 9 high"""
    s.fbox(-2.9, 2.9, -1.6, 0, .3, 3.3, "beam", bev=.06)
    for x in (-1.4, 1.4):
        s.fbox(x - 1.25, x + 1.25, -1.74, -1.55, .55, 3.05, "painted", bev=.06)
        s.fbox(x - .85, x + .85, -1.80, -1.70, .95, 2.65, "painted2", bev=.05)
        s.blob((x + (.95 if x < 0 else -.95), -1.86, 1.8), .11, "gold")
    s.fbox(-3.1, 3.1, -1.85, 0, 3.3, 3.55, "board3", bev=.08)
    for x in (-2.6, 2.6):
        for y in (-1.4, -.25):
            s.fbox(x - .22, x + .22, y - .2, y + .2, 0, .35, "beam2", bev=.05)
    s.fbox(-2.8, 2.8, -.14, 0, 3.55, 8.6, "board2", bev=0)
    for x in (-2.8, 2.8):
        s.fbox(x - .13, x + .13, -.95, 0, 3.55, 8.6, "beam", bev=.05)
    for z in (5.2, 6.9):
        s.fbox(-2.7, 2.7, -.9, 0, z - .1, z + .06, "board3", bev=.04)
    s.fbox(-3.15, 3.15, -1.15, 0, 8.6, 8.95, "beam2", bev=.1)
    for z in (5.26, 6.96):
        for i in range(4):
            with s.at(-2.0 + 1.33 * i, -.42, z + .62, pitch=0):
                n = 14
                P = [(.60 * math.cos(a), .60 * math.sin(a)) for a in np.arange(n) / n * TAU]
                s.prism(P, -.09, .02, ("ivory", "teal", "ivory", "blue")[(i + (z > 6)) % 4], .05)
                P = [(.34 * math.cos(a), .34 * math.sin(a)) for a in np.arange(10) / 10 * TAU]
                s.prism(P, -.13, -.05, ("blue", "ivory", "red", "ivory")[(i + (z > 6)) % 4], .04)
    pot(s, -2.0, -.9, 3.55, "clay", .42)
    pot(s, -1.0, -.8, 3.55, "teal", .34)
    mug(s, .2, -1.1, 3.55, "copper")
    mug(s, .9, -.9, 3.55, "copper")
    with s.at(2.0, -.9, 3.55):
        s.lathe([(.5, 0), (.75, .4), (.68, .42), (.01, .25)], "board", 10, cap=False)
        heap(s, .9, .8, .45, ("red", "gold_"), .22, 4, 2)
    s.hit(-3, 3, -1.8, 0, 0, 8.9)


@piece()
def Counter(s):
    """of a shop or an inn: 10 long, 2.6 deep, 3.7 high; the guests stand at -y"""
    s.fbox(-4.9, 4.9, -1.15, 1.15, .2, 3.4, "beam", bev=.06)
    for i in range(4):
        x = -3.67 + 2.45 * i
        s.fbox(x - 1.05, x + 1.05, -1.30, -1.10, .65, 3.05, "painted", bev=.07)
        s.fbox(x - .70, x + .70, -1.38, -1.26, 1.0, 2.7, "painted2", bev=.06)
        s.box((x, -1.40, 1.85), (.26, .07, .26), "gold", roll=45, bev=.05)
    s.fbox(-5.0, 5.0, -1.4, 1.25, 0, .3, "beam2", bev=.06)
    planks(s, -5.2, 5.2, -1.6, 1.4, 3.7, ("board3", "board"), w=1.0, t=.3)
    with s.at(-3.6, -.1, 3.7):
        box_of(s, 2.0, 1.7, .6, ("bread", "clay"), .32, 4, .75)
    with s.at(-1.2, 0, 3.7):
        s.lathe([(.55, 0), (.60, .08), (.10, .12), (.10, .6), (.85, .66), (.85, .72), (.01, .74)], "ivory", 14, cap=False)
        s.lathe([(.66, .74), (.66, 1.15), (.60, 1.25), (.01, 1.27)], ["pinkc", "cream", "cream"], 12, cap=False)
        for i in range(6):
            s.blob((.48 * math.cos(TAU * i / 6), .48 * math.sin(TAU * i / 6), 1.32), .11, "red")
    with s.at(1.6, 0, 3.7):
        s.box((0, 0, .1), (.5, .4, .1), "beam2", bev=.04)
        s.tube([(0, 0, .2), (0, 0, 1.5)], .07, "gold", 6)
        s.beam((-.8, 0, 1.45), (.8, 0, 1.45), .1, .1, "gold")
        for q in (-1, 1):
            s.tube([(q * .75, 0, 1.45), (q * .75, 0, .85)], .025, "gold", 4)
            with s.at(q * .75, 0, .62):
                s.lathe([(.08, 0), (.36, .2), (.32, .22), (.01, .1)], "gold", 10, cap=False)
    mug(s, 3.2, -.5, 3.7, "copper")
    mug(s, 3.9, .1, 3.7, "copper")
    candle(s, 4.6, -.4, 3.7, .8)
    s.hit(-5, 5, -1.4, 1.2, 0, 3.7)


@piece()
def Fireplace(s):
    """8 wide, open fire, a chimney breast up to 13.9; its light flickers"""
    for q in (-1, 1):
        for i in range(4):
            s.fbox(q * 3.0 - .95, q * 3.0 + .95, -2.6 + .05 * (i % 2), 0, i * 1.35 + .02, (i + 1) * 1.35 - .02, ("stone", "stone2", "stone4", "stone3")[(i + (q > 0)) % 4], bev=.14)
    s.fbox(-2.05, 2.05, -.35, 0, 0, 5.4, "coal", bev=0)
    for q in (-1, 1):
        s.fbox(q * 2.0 - .08, q * 2.0 + .08, -2.4, -.1, 0, 5.4, "coal", bev=0)
    m = 7
    for i in range(m):
        a, b = math.pi * i / m, math.pi * (i + 1) / m
        P = [(-r * math.cos(t), 3.9 + r * .62 * math.sin(t)) for t, r in ((a, 2.05), (b, 2.05), (b, 3.2), (a, 3.2))]
        s.prism(P, -2.72 - (.12 if i == m // 2 else 0), -.2, ("stone3", "stone")[i % 2], .10, back=True)
    s.fbox(-3.95, 3.95, -2.45, 0, 5.38, 6.0, "stone2", bev=.1)
    s.fbox(-4.3, 4.3, -3.0, 0, 6.0, 6.55, "beam2", bev=.12)
    s.fbox(-4.1, 4.1, -2.75, 0, 5.75, 6.05, "beam", bev=.08)
    n = 5
    for i in range(n):
        z0, z1 = 6.55 + (13.9 - 6.55) * i / n, 6.55 + (13.9 - 6.55) * (i + 1) / n
        w = 2.9 - .22 * i
        k = 2 + i % 2
        for j in range(k):
            s.fbox(-w + 2 * w * j / k + .02, -w + 2 * w * (j + 1) / k - .02, -2.1 + .10 * i, 0, z0 + .02, z1 - .02, ("stone", "stone2", "stone3", "stone4")[(i * 2 + j) % 4], bev=.13)
    s.fbox(-4.2, 4.2, -4.4, 0, -.02, .22, "slab2", bev=.1)
    for x, y, yaw in ((-.5, -1.3, 12), (.5, -1.2, -10), (0, -1.5, 80)):
        with s.at(x * .3, y, .62 + (.45 if yaw == 80 else 0), yaw=yaw, pitch=90):
            s.lathe([(.26, -1.15), (.28, 0), (.24, 1.15)], "dark", 7)
    for x, y, h, r, t in ((0, -1.35, 2.5, .52, "ember"), (-.65, -1.25, 1.7, .36, "ember"), (.6, -1.3, 1.9, .38, "ember"), (.05, -1.6, 1.6, .32, "glow"), (-.3, -1.6, 1.1, .24, "glow"), (.4, -1.55, 1.2, .24, "glow")):
        with s.at(x, y, .55, yaw=s.r.uniform(0, 60)):
            s.lathe([(r * .5, 0), (r, h * .25), (r * .7, h * .55), (r * .25, h * .82), (.01, h)], t, 6, cap=False)
    s.lamp((0, -2.6, 2.6), 24, 1.5, "FF9A4A")
    candle(s, -3.3, -1.6, 6.55, .9)
    candle(s, 3.3, -1.6, 6.55, .7)
    pot(s, -2.0, -1.5, 6.55, "teal", .40)
    pot(s, 2.0, -1.4, 6.55, "gold_", .34)
    with s.at(0, -1.95, 9.2):
        P = [(1.15 * math.cos(a), 1.15 * math.sin(a)) for a in np.arange(8) / 8 * TAU + math.pi / 8]
        s.prism(P, -.22, .1, "gold", .08)
        P = [(.9 * math.cos(a), .9 * math.sin(a)) for a in np.arange(8) / 8 * TAU + math.pi / 8]
        s.prism(P, -.28, -.1, "clothT", .05)
    s.hit(-4.0, 4.0, -2.7, 0, 0, 13.9)


@piece()
def Rug(s):
    """13 x 9, with a woven border and fringes"""
    for x, y, z, t in ((6.5, 4.5, .06, "clothT"), (5.9, 3.9, .085, "cream"), (5.5, 3.5, .10, "clothT")):
        s.raw([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(0, 1, 2, 3)], t)
    for i in range(5):
        x = -4.2 + 2.1 * i
        for k, r, t in ((.112, 1.25, "cream"), (.122, .85, "gold_" if i % 2 else "teal"), (.132, .42, "cream")):
            s.raw([(x - r * .78, 0, k), (x, -r * 1.5, k), (x + r * .78, 0, k), (x, r * 1.5, k)], [(0, 1, 2, 3)], t)
    for q in (-1, 1):
        for i in range(18):
            y = -4.4 + 8.8 * i / 17
            s.raw([(q * 6.5, y - .10, .05), (q * 6.5, y + .10, .05), (q * 7.05, y + .03, .03), (q * 7.05, y - .03, .03)], [(0, 1, 2, 3)[::-1] if q > 0 else (0, 1, 2, 3)], "cream")


@piece()
def Chandelier(s):
    """a wheel of candles; hangs 5 below its origin"""
    s.lathe([(.5, -.25), (.42, 0)], "iron", 8)
    s.tube([(0, 0, -.2), (0, 0, -2.6)], .07, "iron", 5)
    for i in range(4):
        a = TAU * i / 4 + .4
        s.tube([(0, 0, -2.4), (1.9 * math.cos(a), 1.9 * math.sin(a), -4.3)], .05, "iron", 4)
    s.lathe([(1.8, -4.6), (2.15, -4.6), (2.15, -4.2), (1.8, -4.2), (1.8, -4.6)], "beam", 18, cap=False)
    hoop(s, 2.15, -4.4, "iron", .14, .05, 18)
    for i in range(8):
        a = TAU * i / 8
        candle(s, 1.98 * math.cos(a), 1.98 * math.sin(a), -4.2, .7, .14)
    s.lamp((0, 0, -3.6), 30, 1.3)


@piece()
def Kegs(s):
    """three casks on a rack, taps to -y, 7 wide"""
    for x, z in ((-1.75, 2.0), (1.75, 2.0), (0, 4.95)):
        with s.at(x, -1.9, z, pitch=90):
            for k, (h, r) in enumerate(((3.4, 1.5),)):
                s.lathe([(r * .8, -h / 2), (r * .97, -h * .2), (r, 0), (r * .97, h * .2), (r * .8, h / 2)], ["board", "board2", "board2", "board"], 14, cap=False)
                for q, f in ((-.46, .84), (-.2, .985), (.2, .985), (.46, .84)):
                    hoop(s, r * f, q * h, "iron", .22, .06, 14)
                s.lathe([(r * .76, h / 2 - .12), (.01, h / 2 - .12)], "board3", 14, cap=False)
                s.lathe([(r * .76, -h / 2 + .12), (.01, -h / 2 + .12)], "board3", 14, cap=False)
        s.tube([(x, -3.5, z - .75), (x, -4.0, z - .75), (x, -4.05, z - 1.0)], .09, "gold", 6)
        s.box((x, -3.85, z - .52), (.06, .06, .18), "gold", bev=.02)
    for y in (-.8, -3.0):
        s.fbox(-3.6, 3.6, y - .2, y + .2, 0, .62, "beam2")
        for x in (-3.4, 0, 3.4):
            s.beam((x, y, .5), (x * .82, y, 1.4), .4, .4, "beam", up=(0, -1, 0))
    s.hit(-3.5, 3.5, -3.6, 0, 0, 6)


@piece()
def Desk(s):
    """with papers, ink and a small lamp, 6 wide; one sits at -y"""
    planks(s, -3, 3, -1.5, 1.5, 3.05, ("board3", "board"), w=1.0, t=.22)
    for x in (-2.3, 2.3):
        s.fbox(x - .6, x + .6, -1.2, 1.3, .2, 2.85, "beam", bev=.06)
        for z in (.75, 1.6, 2.4):
            s.fbox(x - .48, x + .48, -1.30, -1.15, z - .34, z + .34, "painted", bev=.05)
            s.blob((x, -1.36, z), .09, "gold")
    s.fbox(-1.8, 1.8, .9, 1.1, 1.0, 2.8, "board2")
    for x, y, yaw in ((-.6, -.4, 8), (.2, -.2, -12), (-.2, .3, 22)):
        with s.at(x, y, 3.06 + .01 * x, yaw=yaw):
            s.raw([(-.45, -.6, .02), (.45, -.6, .02), (.45, .6, .02), (-.45, .6, .02)], [(0, 1, 2, 3)], "ivory")
    pot(s, 1.4, .6, 3.05, "blue", .24)
    s.tube([(1.4, .6, 3.5), (1.8, .9, 4.5)], .04, "ivory", 4)
    books(s, -2.7, -1.5, .7, 3.06, 1.1, np.random.default_rng(3))
    candle(s, 2.4, .5, 3.05, .8)
    s.hit(-3, 3, -1.4, 1.5, 0, 3.05)


@piece()
def PotPlant(s):
    s.lathe([(.7, 0), (1.0, 1.3), (1.12, 1.35), (1.12, 1.6), (.95, 1.6)], "clay", 12, cap=False)
    s.lathe([(.95, 1.45), (.01, 1.55)], "soil", 12, cap=False)
    g = np.random.default_rng(4)
    for i in range(22):
        a, up = g.uniform(0, TAU), g.uniform(.5, 1.5)
        L = g.uniform(1.6, 3.0)
        d = np.array([math.cos(a), math.sin(a), 0])
        w = np.array([-math.sin(a), math.cos(a), 0]) * g.uniform(.22, .34)
        p = [np.array([0, 0, 1.5]) + d * L * t * .75 + np.array([0, 0, L * (up * t - .85 * t * t * up)]) for t in (0, .35, .7, 1)]
        t = ("leafy", "leafy2", "leafy3")[g.integers(3)]
        V = [p[0] - w * .3, p[0] + w * .3, p[1] - w, p[1] + w, p[2] - w * .8, p[2] + w * .8, p[3]]
        F = [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)]
        s.raw(V, F + [f[::-1] for f in F], t, g.uniform(.9, 1.1))
    s.hit(-.9, .9, -.9, .9, 0, 2.5)


@piece()
def Picture(s):
    """a small landscape in a golden frame, its middle 7 above the floor"""
    with s.at(0, -.06, 7.0):
        s.fbox(-1.7, 1.7, -.20, 0, -1.25, 1.25, "gold", bev=.12)
        s.fbox(-1.4, 1.4, -.24, -.1, -.95, .95, "blue", bev=0)
        s.prism([(-1.4, -.95), (1.4, -.95), (1.4, -.1), (.6, .25), (-.1, -.15), (-.8, .35), (-1.4, .05)], -.26, -.2, "teal")
        s.prism([(-1.4, -.95), (1.4, -.95), (1.4, -.45), (.2, -.2), (-1.4, -.5)], -.28, -.2, "leafy2")
        s.prism([(.85 + .22 * math.cos(a), .55 + .22 * math.sin(a)) for a in np.arange(10) / 10 * TAU], -.27, -.2, "bloomB")


@piece()
def Stool(s):
    s.lathe([(.85, 1.75), (.95, 1.82), (.95, 1.98), (.01, 2.02)], ["beam", "beam", "board3"], 12, cap=False)
    s.lathe([(.8, 1.75), (.01, 1.75)][::-1], "beam2", 12, cap=False)
    for i in range(3):
        a = TAU * i / 3 + .5
        s.beam((.85 * math.cos(a), .85 * math.sin(a), 0), (.45 * math.cos(a), .45 * math.sin(a), 1.8), .22, .22, "beam", up=(-math.sin(a), math.cos(a), 0))


@piece()
def Millstones(s):
    """what the wheel turns: two stones in a round wooden tub, a hopper above, 7 across"""
    s.lathe([(3.5, 0), (3.5, 1.2), (3.3, 1.3), (.01, 1.3)], ["beam", "beam2", "board3"], 18, cap=False)
    s.lathe([(2.9, 1.3), (2.9, 2.2), (2.75, 2.35), (.01, 2.35)], ["stone", "stone3", "stone3"], 18, cap=False)
    s.lathe([(2.75, 2.45), (2.75, 3.4), (2.6, 3.55), (.6, 3.55), (.5, 3.2)], ["stone2", "stone3", "stone3", "stone"], 18, cap=False)
    s.tube([(0, 0, 3.2), (0, 0, 13.6)], .34, "beam2", 8)
    for x in (-3.2, 3.2):
        s.fbox(x - .3, x + .3, -.3, .3, 0, 7.6, "beam")
    s.fbox(-3.6, 3.6, -.34, .34, 7.4, 8.0, "beam2")
    for q in range(4):
        with s.at(0, 0, 4.4, yaw=90 * q):
            V = [(-.6, -.6, 0), (.6, -.6, 0), (1.9, -1.9, 2.2), (-1.9, -1.9, 2.2)]
            s.raw(V, [(0, 1, 2, 3), (3, 2, 1, 0)], "board")
    s.raw([(-1.7, -1.7, 6.3), (1.7, -1.7, 6.3), (1.7, 1.7, 6.3), (-1.7, 1.7, 6.3)], [(0, 1, 2, 3)], "gold_")
    s.hit(-3.3, 3.3, -3.3, 3.3, 0, 3.5)


# ---------------------------------------------------------------- what hangs on the inner side of a wall: back at y = 0, looks to -y
@piece()
def WallShelf(s):
    """two boards with jars, a plant and pans under them"""
    for z, n in ((6.2, 5), (8.4, 4)):
        s.fbox(-2.4, 2.4, -1.0, 0, z - .1, z + .08, "board3", bev=.05)
        for x in (-1.9, 1.9):
            s.sweep([(x, -.08, z - .9), (x, -.35, z - .45), (x, -.85, z - .12)], .16, .16, "beam", up=(0, -.7, .7))
        for i in range(n):
            x = -1.9 + 3.8 * i / (n - 1)
            pot(s, x, -.5, z + .08, ("teal", "clay", "gold_", "blue", "ivory", "pinkc")[(i * 2 + n) % 6], .24 + .06 * (i % 3))
    for i, x in enumerate((-1.2, 0, 1.2)):
        s.tube([(x, -.6, 6.1), (x, -.6, 5.5)], .035, "iron", 4)
        with s.at(x, -.6, 5.1 - .1 * (i % 2)):
            s.lathe([(.16, .42), (.46, .1), (.42, -.12), (.01, -.18)], "copper", 10)


@piece()
def Coats(s):
    """a board with hooks: a cloak, a hat, a bag"""
    s.fbox(-2.2, 2.2, -.22, 0, 7.2, 7.8, "beam", bev=.07)
    for x in (-1.6, -.5, .6, 1.6):
        s.tube([(x, -.2, 7.55), (x, -.6, 7.4), (x, -.65, 7.65)], .06, "gold", 5)
    def cloak(u, v):
        w = .35 + .85 * v ** .6
        return -1.05 + w * (2 * u - 1), -.34 - .28 * math.sin(math.pi * u) - .10 * math.cos(u * 5 * TAU / 2) * v, 7.5 - 3.9 * v
    s.grid(cloak, 12, 6, "clothT", both=.05)
    s.box((-1.05, -.66, 7.05), (.16, .06, .16), "gold", roll=45, bev=.05)
    with s.at(1.6, -.5, 7.2, pitch=68):
        s.lathe([(.98, 0), (.95, .08), (.46, .12), (.40, .6), (.2, .72), (.01, .74)], "rope", 12, cap=False)
        hoop(s, .47, .2, "clothT", .16, .04, 12)
    with s.at(.55, -.42, 6.2):
        s.box((0, 0, 0), (.48, .20, .42), "clay2", bev=.12)
        s.box((0, -.20, .12), (.48, .05, .28), "board2", bev=.05)
        s.tube([(-.35, 0, .4), (0, 0, 1.25), (.35, 0, .4)], .04, "board2", 4)


@piece()
def Herbs(s):
    """bunches that dry on a rod"""
    s.tube([(-2.3, -.45, 8.6), (2.3, -.45, 8.6)], .09, "beam", 6)
    for x in (-2.0, 2.0):
        s.fbox(x - .12, x + .12, -.55, 0, 8.45, 8.8, "beam2", bev=.04)
    g = np.random.default_rng(6)
    for i in range(6):
        x = -1.75 + .7 * i
        s.tube([(x, -.45, 8.6), (x, -.45, 8.0)], .05, "rope", 4)
        for j in range(9):
            a, L = g.uniform(0, TAU), g.uniform(.9, 1.5)
            d = np.array([math.cos(a) * .32, math.sin(a) * .22, -1.0])
            w = np.array([-math.sin(a), math.cos(a), 0]) * .12
            p = np.array([x, -.45, 8.0])
            s.raw([p - w * .3, p + d * L * .5 - w, p + d * L, p + d * L * .5 + w], [(0, 1, 2, 3), (3, 2, 1, 0)], ("leafy", "leafy3", "bloomD", "leafy2", "bloomB", "leafy")[i])


@piece()
def Wreath(s):
    """on a wall or a gable: leaves, berries and a bow"""
    g = np.random.default_rng(3)
    with s.at(0, -.18, 7.6):
        for i in range(64):
            a = TAU * i / 64 + g.uniform(-.05, .05)
            r = 1.0 + g.uniform(-.16, .16)
            d = np.array([-math.sin(a), 0, math.cos(a)]) + g.uniform(-.5, .5, 3)
            d = unit(d)
            w = unit(np.cross(d, [0, -1, 0])) * .17
            p = np.array([r * math.cos(a), g.uniform(-.2, 0), r * math.sin(a)])
            s.raw([p - w * .2, p + d * .3 - w, p + d * .62, p + d * .3 + w], [(0, 1, 2, 3), (3, 2, 1, 0)], ("leafy", "leafy3", "leafy2")[i % 3])
        for i in range(12):
            a = TAU * i / 12 + .2
            s.bit((1.0 * math.cos(a), -.26, 1.0 * math.sin(a)), .12, "red")
        for q in (-1, 1):
            s.box((q * .32, -.30, -1.0), (.30, .08, .17), "clothT", roll=q * -14, bev=.06)
            s.box((q * .22, -.28, -1.45), (.11, .05, .36), "clothT", roll=q * 16, bev=.03)
        s.box((0, -.36, -1.0), (.11, .10, .11), "gold", bev=.05)
