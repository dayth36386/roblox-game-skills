"""plan.py : the whole village. Writes out/village.json: the houses (each a kit house with a place) and what stands between them, all on the ground of land.py."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import land
from assemble import LOOKS, ROOT, rot
from houses import HOUSES

R = random.Random(20)
SITES = {                                                      # x, y, turn (0 = front to -y), floor
    "Hall": (0, 80, 0, 0), "Inn": (-67, 2, 90, 0), "Bakery": (62, 22, 270, 0), "Starshop": (51, -43, 233, 0),
    "Poppy": (31, -181, 180, 0), "Mill": (-58, -84, 180, 0), "Sea": (-68, 68, 47, 0), "Rosehip": (77, 90, 315, 0),
    "Honey": (125, 18, 270, 0), "Farm": (-42, -174, 180, 0), "Tower": (106, -188, 180, 13.2)}

g = lambda x, y: land.FLAT if x * x + y * y < 32 ** 2 else land.height(x, y)
sag = lambda x, y, r=1.7: min(g(x + a * r, y + b * r) for a in (-1, 1) for b in (-1, 1)) - g(x, y)      # how much lower a slope is at the foot of a trunk
CUT = 0
BUSY = []                                                      # (x, y, radius) of what stands already


class Yard:
    """things that belong together: one model in the place"""
    ALL = []

    def __init__(s, name, look="poppy"):
        s.name, s.look, s.items = name, LOOKS[look], []
        Yard.ALL.append(s)

    LOST = set()

    def put(s, p, x, y, yaw=0.0, z=None, up=0.0, r=0.0, **kw):
        if not os.path.exists(f"{ROOT}/out/kit/{p}.json"):         # trees and flowers are not part of the kit: bring your own under these names
            Yard.LOST.add(p)
            return s
        if z is None and p.startswith(("StreetLamp", "Oak", "Birch", "Pine", "Apple", "Cypress")):      # on a slope the lowest side of the foot counts
            z = min(g(x + e, y + f) for e, f in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4)))
        s.items.append(dict(p=p, x=round(x, 3), y=round(y, 3), z=round((g(x, y) if z is None else z) + up, 3), yaw=round(yaw % 360, 2), **kw))
        if r:
            BUSY.append((x, y, r))
        return s


def free(x, y, r, way=1.0, brook=17.5):
    return land.way(x, y) > r + way and land.stream(x, y) > brook + r and all(math.hypot(x - a, y - b) > r + c for a, b, c in BUSY)


def world(site, x, y):
    X, Y, a, z = SITES[site]
    u, v = rot(x, y, a)
    return X + u, Y + v


houses, UNDER, WALK = [], [], []                                        # UNDER: middle of every cell, turn and floor of its house, for the ground
for n, (x, y, a, z) in SITES.items():
    h = HOUSES[n]()
    WALK.append(h)
    e = h.export()
    e.update(x=x, y=y, yaw=a, z=z)
    houses.append(e)
    for c in set().union(*h.cells):                            # a house keeps its cells, and a little round them, for itself
        u, v = h.mid(*c)
        BUSY.append((*world(n, u, v), 8.4))
        UNDER.append((*world(n, u, v), a, z))
    for dx, dy, dz, da in h.doors:
        if dz == 0:
            u, v = rot(0, -8, da)
            BUSY.append((*world(n, dx + u, dy + v), 5.0))

# ------------------------------------------------------------------ the square
sq = Yard("Square", "crown")
sq.put("Well", 0, 0, 20, r=6.5)
for i in range(8):
    sq.put("PaveRing", 0, 0, 45 * i)
for i in range(8):
    a = math.radians(45 * i + 22.5)
    x, y = 31.36 * math.cos(a), 31.36 * math.sin(a)
    sq.put("Pole", x, y, 45 * i + 22.5, r=1.2)
    b = math.radians(45 * i)
    sq.put("Bunting", 28.97 * math.cos(b), 28.97 * math.sin(b), 45 * i + 90, up=12.1)
for a in (45, 135, 225, 315):
    x, y = 23.5 * math.cos(math.radians(a)), 23.5 * math.sin(math.radians(a))
    sq.put("StreetLamp", x, y, a + 90, r=2)
for a in (70, 110, 160, 200, 250, 290, 340, 20):
    x, y = 17.5 * math.cos(math.radians(a)), 17.5 * math.sin(math.radians(a))
    sq.put("Bench", x, y, a - 90 + 180, r=3)
for a in (90, 180, 270, 0):
    x, y = 11.5 * math.cos(math.radians(a + 45)), 11.5 * math.sin(math.radians(a + 45))
    sq.put("Planter", x, y, a + 45 + 90, r=2)
for x, y, a, look in ((-31, -31, 135, "poppy"), (-16, -44, 160, "sea"), (39, -10, 285, "honey")):
    sq.put("Stall", x, y, a, r=7, dye={"Cloth": LOOKS[look]["Cloth"], "Paint": LOOKS[look]["Paint"]})
for p, x, y, a in (("Barrel", -40, -34, 0), ("Crate", -41, -30.6, 12), ("Crate", -23.6, -37.6, 30), ("Sacks", -24.4, -41.6, 60), ("Barrel", 39.2, -17.8, 0), ("Crate", 42.4, -17.2, 8), ("Cart", -46, -40, 220), ("SignPost", 17, -50, 200)):
    sq.put(p, x, y, a, r=2.2)
for x in (-13, 13):
    sq.put("Planter", x, 47, 0, r=2.6)
    sq.put("StreetLamp", x * 1.75, 44, 0, r=2)
    sq.put("ShrubBlue", x * 1.9, 60, 0, r=2.4)
for y in (-20.5, 24.5):
    sq.put("BarrelBloom", -43.6, y, 0, r=1.6)

# ------------------------------------------------------------------ flagstones on the streets, lamps beside them
st = Yard("Streets", "poppy")
n = 0
for name, (pts, w) in land.WAYS.items():
    if name in ("inn", "bakery", "star"):
        continue
    run, last = 0.0, None
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        run += L
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        here = m[1] if name == "main" else 0
        dry = land.stream(*m) > 25.5 and abs(g(*m) - land.FLAT) < .1 and math.hypot(*m) > 27.5
        if dry and (last is None or run - last > (11.6 if w > 6 else 12.4)):
            last = run
            if w > 6:
                st.put(("Flags", "FlagsB")[n % 2], *m, yaw + 180 * (n // 2 % 2))
            else:
                st.put("StepStones", *m, yaw - 90 + 180 * (n % 2))
            n += 1
    side, run = 1, 14.0 if name == "main" else 6.0
    for a, b in zip(pts, pts[1:]):
        run += math.dist(a, b)
        if run > 34 and name != "hall":
            t = math.atan2(b[1] - a[1], b[0] - a[0])
            for sd in (side, -side):
                x, y = a[0] - math.sin(t) * sd * (w + 2.0), a[1] + math.cos(t) * sd * (w + 2.0)
                if land.stream(x, y) > 19 and math.hypot(x - 8, y + 112) > 24 and math.hypot(x, y) > 36 and all(math.hypot(x - u, y - v) > 1.4 + c for u, v, c in BUSY) and land.way(x, y) > .8:
                    st.put("StreetLamp", x, y, math.degrees(t), r=2.0)
                    side, run = -sd, 0.0
                    break
st.put("Bridge", 8, -112, 0, z=land.FLAT)
BUSY += [(8, y, 9) for y in range(-134, -89, 6)]


# ------------------------------------------------------------------ gardens: fences on the grid of the house, bushes at the walls, a path to the door
def garden(site, x0, x1, y0, y1, look, gaps=(), sides="flrb", bushes=()):
    Y = Yard("Garden" + site, look)
    X, Yy, a, z = SITES[site]
    posts = {}
    E = []
    for i in range(x0, x1, 10):
        E += [("f", i + 5, y0, 0), ("b", i + 5, y1, 0)]
    for j in range(y0, y1, 10):
        E += [("l", x0, j + 5, 90), ("r", x1, j + 5, 90)]
    for side, x, y, turn in E:
        if side not in sides or (side, x if turn == 0 else y) in gaps:
            continue
        w = world(site, x, y)
        if land.way(*w) < 3.4 or land.stream(*w) < 22 or any(math.hypot(w[0] - u, w[1] - v) < c + 2.2 for u, v, c in BUSY):
            continue
        ends = [world(site, x + e * (turn == 0), y + e * (turn != 0)) for e in (-5, 5)]
        Y.put("Fence", *w, a + turn, z=min(g(*w), *(g(*e) for e in ends)))
        for e in (-5, 5):
            q = (x + e, y) if turn == 0 else (x, y + e)
            posts[q] = 1
    for q in posts:
        Y.put("FencePost", *world(site, *q), a)
        BUSY.append((*world(site, *q), .8))
    for f in [i for i in Y.items if i["p"] == "Fence"]:
        t = math.radians(f["yaw"])
        for e in (-3, 0, 3):
            BUSY.append((f["x"] + e * math.cos(t), f["y"] + e * math.sin(t), .8))
    for p, x, y, t in bushes:
        Y.put(p, *world(site, x, y), a + t, r=1.8)
    return Y


Y = garden("Poppy", -25, 25, -25, 25, "poppy", gaps={("f", 0)}, bushes=[
    ("ShrubRose", -12.6, -18.6, 0), ("Shrub", 12.4, -18.8, 40), ("ShrubBlue", -18.4, -8, 90), ("Shrub", -18.6, 9, 10), ("ShrubRose", 18.4, 12, 0), ("Patchbed", 0, 20.6, 0), ("Bench", 18.4, 0, 90)])
garden("Sea", -25, 25, -25, 25, "sea", gaps={("f", 0)}, bushes=[
    ("ShrubBlue", -12.6, -18.6, 0), ("ShrubBlue", 12.4, -18.8, 40), ("Shrub", -18.4, -8, 90), ("ShrubRose", -18.6, 9, 10), ("Shrub", 18.4, 12, 0), ("BarrelBloom", 8.0, -17.6, 0), ("Bench", -18.6, 0, 270)])
garden("Rosehip", -25, 25, -25, 25, "rose", gaps={("f", -10)}, bushes=[
    ("ShrubRose", 3, -18.6, 0), ("ShrubRose", 13, -18.8, 40), ("Shrub", -18.4, -8, 90), ("ShrubRose", -18.6, 9, 10), ("Shrub", 18.6, 8, 0), ("Bench", 8, -21.4, 180), ("Patchbed", 0, 20.6, 0)])
garden("Honey", -30, 30, -25, 25, "honey", gaps={("f", -5)}, bushes=[
    ("ShrubRose", -17.6, -18.6, 0), ("ShrubBlue", 5, -18.8, 40), ("Shrub", 15.4, -18.6, 90), ("Shrub", -23.4, 9, 10), ("ShrubBlue", 23.4, 8, 0), ("Patchbed", -10, 20.6, 0), ("Patchbed", 4, 20.6, 0), ("Bench", -23.6, -4, 270)])
garden("Farm", -30, 30, -35, 25, "river", gaps={("f", -15), ("f", -25)}, bushes=[
    ("Shrub", -12.6, -22.4, 0), ("ShrubBlue", 13.2, -18.8, 40), ("ShrubRose", 13.4, -26, 40), ("Shrub", -23.4, 9, 10), ("ShrubRose", 23.4, 8, 0), ("Haystack", 23.4, -24, 0), ("Patchbed", -13, 20.8, 0)])
# a kitchen garden behind the bakery, a clipped hedge walk behind the inn, bushes at the walls of the others
kg = Yard("Kitchen", "honey")
for i, (x, y) in enumerate(((87, 6), (87, 14), (87, 22))):
    kg.put("Patchbed", x, y, 0, r=3.4)
for x, y, a in ((95.6, 14.4, 30), (84, 29.5, 0)):
    kg.put(("Barrel", "Cart")[a == 0], x, y, a, r=2)
for site, L in {"Inn": (("Hedge", -15, 23.4, 0), ("Hedge", -5, 23.4, 0), ("Hedge", 5, 23.4, 0), ("Hedge", 15, 23.4, 0), ("ShrubBlue", 33.6, -8, 0), ("Shrub", 33.8, 4, 0), ("ShrubRose", 33.8, 14, 0), ("ShrubRose", -33.8, 6, 0), ("Shrub", -33.6, 15, 0)),
                "Bakery": (("ShrubRose", -23.4, -6, 0), ("Shrub", -23.4, 6, 0), ("BarrelBloom", 16.8, -17.4, 0), ("Shrub", 23.4, 9, 0)),
                "Starshop": (("ShrubBlue", -23.4, 4, 0), ("ShrubBlue", 14.2, -18.4, 0), ("Shrub", 23.4, 8, 0), ("BarrelBloom", -7.2, -17.6, 0), ("Shrub", 8, 18.6, 0), ("ShrubBlue", -6, 18.6, 0)),
                "Hall": (("ShrubRose", -14.6, -18.4, 0), ("ShrubRose", 14.6, -18.4, 0), ("Hedge", 33.8, 6, 90), ("Hedge", -33.8, 6, 90), ("Hedge", -20, 18.8, 0), ("Hedge", -10, 18.8, 0), ("Hedge", 0, 18.8, 0), ("Hedge", 10, 18.8, 0), ("Hedge", 20, 18.8, 0)),
                "Mill": (("Sacks", -11.6, -18.2, 0), ("Barrel", 3.4, -17.6, 0), ("Crate", 7.2, -17.8, 12), ("Shrub", 17.4, -18.4, 0), ("Cart", 16, -28, 70), ("BarrelBloom", -16.6, -17.4, 0)),
                "Tower": (("ShrubBlue", 7.4, -13.4, 0), ("ShrubRose", -13.4, 4, 0), ("Shrub", 14.0, -3, 0), ("Bench", -13.6, -6.5, 270))}.items():
    if site == "Inn":
        Y = Yard("Greens", "crown")
    for p, x, y, t in L:
        Y.put(p, *world(site, x, y), SITES[site][2] + t, r=1.9)

# ------------------------------------------------------------------ the stream
br = Yard("Stream", "river")
for i in range(0, len(land.STREAM) - 1):
    a, b = land.STREAM[i], land.STREAM[i + 1]
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    for sd in (-1, 1):
        k = R.random()
        d = R.uniform(12.2, 15.5)
        x, y = a[0] - math.sin(t) * sd * d, a[1] + math.cos(t) * sd * d
        if abs(x) > 220 or any(math.hypot(x - u, y - v) < c + 2.5 for u, v, c in BUSY):
            continue
        if k < .22:
            br.put("Rocks", x, y, R.uniform(0, 360), up=-.35, r=2.4)
        elif k < .30:
            br.put("RockBig", x, y, R.uniform(0, 360), up=-.7, r=4)
        elif k < .58:
            br.put("Reeds", *(a[0] - math.sin(t) * sd * 11.2, a[1] + math.cos(t) * sd * 11.2), R.uniform(0, 360), r=2)
for x, y, a in ((-17, -90.6, 0), (27.5, -92.4, 0), (-27, -90.4, 0)):
    if free(x, y, 2, 0, 15):
        br.put("LowWall", x, y, a, r=3)
br.put("Jetty", 70, -109.5, 180, z=land.FLAT - .35, r=3)
gn = Yard("Green", "river")                                    # the grass by the water, east of the bridge
for p, x, y, a in (("Bench", 38, -92.5, 180), ("Bench", 47, -94.5, 185), ("StreetLamp", 42.5, -93.0, 0), ("ShrubBlue", 30, -84, 0), ("Barrel", 74.6, -106.6, 0), ("Crate", 65.4, -106.8, 14), ("ShrubRose", 92, -96, 0), ("Logs", 84, -92, 25), ("BarrelBloom", 23.6, -87.0, 0)):
    gn.put(p, x, y, a, r=2, up=-.5 if p in ("Barrel", "Crate") else 0)

# ------------------------------------------------------------------ trees: some by hand, a ring of wood outside, flowers and grass between
tr = Yard("Trees")
for p, x, y in (("Oak", -28, -66), ("Apple", 92, 32), ("Apple", 81, -6), ("Birch", -96, 40), ("Oak2", 34, 104), ("Birch", -40, 100), ("Oak", -108, -8), ("Apple", -84, -166), ("Apple", -76, -188), ("Oak2", 70, -196), ("Birch", 62, -178),
                ("Oak", 58, -84), ("Birch", 82, -72), ("Oak", 112, -56), ("Birch", 112, 62), ("Oak2", -104, -72), ("Oak", -2, -204), ("Birch", 142, -170), ("Pine", 84, -216), ("Pine", 132, -210), ("Birch", -46, -136)):
    if free(x, y, 4.5, 1.5, 15):
        tr.put(p, x, y, R.uniform(0, 360), up=.1, r=8)
    else:
        print("no room for", p, x, y)
near = far = 0
for _ in range(5200):
    x, y = R.uniform(-262, 262), R.uniform(-292, 222)
    q = math.hypot(x / 1.12, y + 45)
    if q < 118 or q > 240 or not free(x, y, 7.5 if q > 160 else 8, 3, 16):
        continue
    if q < 150 and R.random() > .16:
        continue
    kind = R.choice(("Oak", "Oak2", "Birch", "Pine", "Pine", "Birch") if q > 165 else ("Oak", "Birch", "Oak2"))
    tr.put(kind + ("Far" if q > 158 else ""), x, y, R.uniform(0, 360), up=.1 + sag(x, y), r=6.2 if q > 160 else 9)
    near, far = near + (q <= 158), far + (q > 158)
hills = Yard("Hills")                                          # single trees and groups on the green mountains
for _ in range(2600):
    x, y = R.uniform(-440, 440), R.uniform(-470, 400)
    q = math.hypot(x / 1.12, y + 45)
    if not 245 < q < 420 or math.sin(x / 29) * math.cos(y / 33) < .15 or land.stream(x, y) < 40 or any(math.hypot(x - i["x"], y - i["y"]) < 17 for i in hills.items):
        continue
    hills.put(R.choice(("PineFar", "PineFar", "OakFar", "Oak2Far")), x, y, R.uniform(0, 360), up=-.2 + sag(x, y))
gr = Yard("Flowers")
k = 0
for _ in range(9000):
    x, y = R.uniform(-190, 190), R.uniform(-235, 165)
    v = math.sin(x / 17 + 2) * math.cos(y / 21 + 1) + .4 * math.sin((x + y) / 9)
    if R.random() > .10 + .55 * max(v, 0) or land.way(x, y) < 2.6 or land.stream(x, y) < 17 or math.hypot(x, y) < 38 or any(math.hypot(x - a, y - b) < c + (2.2 if c > 3 else 1.0) for a, b, c in BUSY):
        continue
    p = ("Lupin" if v > .75 else R.choice(("Daisy", "Meadow", "Meadow"))) if v > .2 else R.choice(("Meadow", "Meadow", "Fern", "Daisy"))
    gr.put(p, x, y, R.uniform(0, 360), r=2.6)
    k += 1
    if k >= 420:
        break
print("trees near", near, "far", far, "flowers", k, "lamps", sum(i["p"] == "StreetLamp" for q in Yard.ALL for i in q.items))
out = houses + [dict(name=q.name, look=q.look, items=q.items, x=0, y=0, z=0, yaw=0) for q in Yard.ALL if q.items]
json.dump(out, open(ROOT + "/out/village.json", "w"))
if Yard.LOST:
    print("left out, no such model in out/kit:", *sorted(Yard.LOST))
print(len(out), "models,", sum(len(h["items"]) for h in out), "pieces")

json.dump(UNDER, open(f"{ROOT}/out/under.json", "w"))

def studs(site, x, y, z):
    u, v = world(site, x, y)
    return [round(-u, 2), round(z + SITES[site][3], 2), round(v, 2)]


# the ways a player takes: tests/walk.py goes them all
walks = []
for h in WALK:
    D = []
    for x, y, z, a in h.doors:
        o, i = rot(0, -9, a), rot(0, 5.5, a)
        D.append([studs(h.name, x + o[0], y + o[1], z if z else -1.2), studs(h.name, x, y, z), studs(h.name, x + i[0], y + i[1], z)])
    walks.append(dict(name=h.name, doors=D, stairs=[[studs(h.name, *q) for q in s] for s in h.stairs]))
json.dump(walks, open(f"{ROOT}/out/walks.json", "w"))
