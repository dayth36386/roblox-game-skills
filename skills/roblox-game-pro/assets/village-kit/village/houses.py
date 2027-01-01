"""houses.py : the houses of the village, each a short description for assemble.py. HOUSES[name]() -> House"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assemble import House, H, C, ROOT, zs

HOUSES = {}


def house(fn):
    HOUSES[fn.__name__] = fn
    return fn


def live(h, k=0, flip=1, bed=True):
    """the one room of a cottage 3 x 3: hearth, bed, table, shelves. flip = -1 mirrors it"""
    R, L = (2, 0) if flip > 0 else (0, 2)
    qr, ql = (1, 3) if flip > 0 else (3, 1)
    h.wallside("Fireplace", k, R, 1, qr)
    h.wallside("Bed", k, L, 2, 2, 0)
    h.wallside("Cupboard", k, L, 1, ql)
    h.wallside("Shelf", k, R, 2, 2)
    h.inroom("Rug", k, flip * 2.0, 0, 90)
    h.inroom("Table", k, -flip * 8.6, -9.2)
    h.inroom("Chair", k, -flip * 8.6, -5.6, 180 + 180)
    h.inroom("Chair", k, -flip * 4.9, -9.6, -90 if flip > 0 else 90)
    h.inroom("PotPlant", k, flip * 12.0, -12.0)
    h.wallside("Picture", k, 1, 2, 2)
    h.light(k, 1, 1)
    return h


@house
def Poppy():
    """the cottage by the bridge: red roof, dormer, a rose round the door"""
    h = House(3, 3, 1, "T", 3, "rust", "Poppy")
    h.door(1, hood=False, lamps=False)
    h.on("Rose", 0, 1, 0, 0)
    live(h)
    h.build(windows=.8)
    h.gableroof(0, 0, 3, 3, 1, "x", dormers=[(-1, 1.5)], chimney=(9, 4.0))
    return h


@house
def Sea():
    """gable to the street, teal roof"""
    h = House(3, 3, 1, "T", 12, "sea", "Sea")
    h.door(1)
    live(h, flip=-1)
    h.build(windows=.75)
    h.gableroof(0, 0, 3, 3, 1, "y", dormers=[(-1, 1.5)], chimney=(8, 4.0), vane=False)
    return h


@house
def Honey():
    """stone below the sill of a loft: field stone walls and a yellow gable"""
    h = House(4, 3, 1, "S", 21, "honey", "Honey")
    h.door(1)
    h.wallside("Fireplace", 0, 3, 1, 1)
    h.wallside("Bed", 0, 0, 2, 2)
    h.wallside("Shelf", 0, 0, 1, 3)
    h.wallside("Cupboard", 0, 2, 2, 2)
    h.inroom("Table", 0, 9.0, -9.0).inroom("Chair", 0, 5.3, -9.0, -90 + 180).inroom("Chair", 0, 12.7, -9.0, -90)
    h.inroom("Rug", 0, 4, 1, 90).inroom("PotPlant", 0, -16.8, -12)
    h.light(0, 1, 1, 5)
    h.build(windows=.7, ivy=.45)
    h.gableroof(0, 0, 4, 3, 1, "x", dormers=[(-1, 1), (-1, 3)], chimney=(14, 4.0))
    return h


@house
def Farm():
    """an L: a wing with its own gable comes out of the long roof"""
    main = {(i, j) for i in range(4) for j in range(3)} | {(i, j) for i in (1, 2) for j in (-1,)}
    h = House(4, 3, 1, "T", 8, "wheat", "Farm", floors=[main])
    h.set(0, 1, -1, 0, "Window").set(0, 2, -1, 0, "Window")
    h.door(0, 0)
    h.door(3, 2, 2, hood=True)
    h.wallside("Fireplace", 0, 3, 1, 1)
    h.wallside("Bed", 0, 0, 2, 2)
    h.wallside("Shelf", 0, 0, 1, 3)
    h.wallside("Cupboard", 0, 1, 2, 2)
    h.inroom("LongTable", 0, 0, -16.5)
    h.inroom("Rug", 0, 4, 2, 90).inroom("PotPlant", 0, 16.8, -12)
    h.light(0, 1, 1, 5).light(0, 1, -1, 5)
    h.build(windows=.8)
    h.gableroof(0, 0, 4, 3, 1, "x", chimney=(14, 4.0), swap={(-1, 1): "SlopeIn30", (-1, 2): "SlopeIn30"})
    h.novine = {(-1, 0), (1, 0), (-1, 1), (1, 1)}
    h.gableroof(1, -1, 2, 2, 1, "y", ends=(True, None), into=(0, 1), vine=0)
    h.put("Valley20", 10, -15, H, 0).put("Valley20", -10, -15, H, -90)
    return h


@house
def Rosehip():
    """two narrow storeys, the upper one white, with a balcony"""
    h = House(3, 3, 2, "ST", 31, "rose", "Rosehip")
    h.door(0)
    h.door(1, 0, 0, k=1, hood=False, lamps=False, steps=False)
    h.on("Balcony", 1, 1, 0, 0)
    h.stair()
    h.wallside("Fireplace", 0, 0, 1, 3)
    h.wallside("Cupboard", 0, 0, 2, 2)
    h.inroom("Table", 0, .2, .8).inroom("Chair", 0, -3.6, .8, 90)
    h.inroom("Stool", 0, .2, -2.6)
    h.light(0, 1, 1)
    h.wallside("Bed", 1, 0, 0, 3)
    h.wallside("Shelf", 1, 0, 2, 2)
    h.inroom("Desk", 1, 9.6, -11.6, 180).inroom("Stool", 1, 9.6, -8.4)
    h.light(1, 1, 1, -5, -3)
    h.build(windows=.8)
    h.gableroof(0, 0, 3, 3, 2, "x", dormers=[(1, 1.5)], chimney=(-9, 4.0))
    return h


@house
def Bakery():
    """a shop: two shop windows under striped cloth, a loaf on the sign"""
    h = House(4, 3, 2, "TT", 41, "poppy", "Bakery")
    h.door(1, hood=False)
    for i in (0, 2):
        h.set(0, i, 0, 0, "Shop")
        h.on("Awning", 0, i, 0, 0)
    h.on("SignLoaf", 0, 3, 0, 0, dx=0)
    h.set(0, 3, 0, 0, "Plain")
    h.bare.add((0, 3, 0, 0))
    h.stair()
    h.wallside("Fireplace", 0, 0, 2, 2)
    h.wallside("Shelf", 0, 0, 1, 3)
    h.inroom("Counter", 0, -4, 1.5)
    h.inroom("Sacks", 0, -1.8, 12.0)
    h.light(0, 0, 0, 5, 2).light(0, 1, 2, 0, -3)
    h.wallside("Bed", 1, 0, 2, 2)
    h.wallside("Cupboard", 1, 0, 1, 3)
    h.inroom("Table", 1, -3, -8).inroom("Chair", 1, -6.8, -8, 90).inroom("Chair", 1, .8, -8, -90)
    h.inroom("Rug", 1, -3, 2.5).wallside("Shelf", 1, 3, 0, 1)
    h.light(1, 1, 1)
    h.build(windows=.85, ivy=0)
    h.gableroof(0, 0, 4, 3, 2, "x", dormers=[(-1, 1), (-1, 3)], chimney=(-13, 4.0))
    return h


@house
def Starshop():
    """the shop of the star reader: stone below, a round tower on the corner"""
    h = House(4, 3, 2, "ST", 52, "plum", "Starshop")
    h.door(2)
    h.on("SignStar", 0, 3, 0, 0)
    h.set(0, 3, 0, 0, "Plain")
    h.bare.add((0, 3, 0, 0))
    h.turret(0, 0, 1, 2, 1)
    h.set(1, 2, 0, 0, "Plain").on("Bay", 1, 2, 0, 0)
    h.stair()
    h.wallside("Fireplace", 0, 0, 1, 3)
    h.wallside("Shelf", 0, 0, 2, 2).wallside("Shelf", 0, 1, 2, 2)
    h.inroom("Counter", 0, -5, 3.0)
    h.inroom("PotPlant", 0, -16.6, -11.8)
    h.light(0, 1, 1, -4, -4)
    h.wallside("Bed", 1, 0, 2, 2)
    h.wallside("Shelf", 1, 0, 1, 3)
    h.inroom("Desk", 1, -5, -8.5, 180).inroom("Stool", 1, -5, -5.2)
    h.inroom("Rug", 1, -4, 2.0).wallside("Cupboard", 1, 3, 0, 1)
    h.light(1, 1, 1)
    h.build(windows=.8, ivy=.35)
    h.novine = {(-1, 0)}
    h.gableroof(0, 0, 4, 3, 2, "x", dormers=[(-1, 2.5)], chimney=(12, 5.0))
    return h


@house
def Inn():
    """the inn: an open arcade, guest rooms, a balcony over the square, the steepest roof"""
    h = House(6, 4, 2, "ST", 61, "crown", "Inn", arcade=[(i, 0) for i in range(6)])
    h.style[0] = "T"
    h.door(2, 1, hood=False, steps=False)
    for i in (1, 3, 4):
        h.set(0, i, 1, 0, "Shop")
    for i in (1, 2, 4):
        h.on("Steps", 0, i, 0, 0)
    h.on("SignMug", 0, 0, 0, 0, dx=-5, out=.3)
    h.door(2, 0, 0, k=1, hood=False, lamps=False, steps=False).door(3, 0, 0, k=1, hood=False, lamps=False, steps=False)
    h.on("Balcony", 1, 2, 0, 0).on("Balcony", 1, 3, 0, 0)
    h.stair()
    h.wallside("Fireplace", 0, 0, 2, 3)
    h.wallside("Kegs", 0, 1, 3, 2).wallside("Shelf", 0, 2, 3, 2)
    h.inroom("Counter", 0, -9, 9.5)
    for x, y in ((-16.5, -3.4), (4.6, -1.6)):
        h.inroom("LongTable", 0, x, y)
    h.inroom("Table", 0, 21, -4.5).inroom("Chair", 0, 17.2, -4.5, 90)
    h.inroom("PotPlant", 0, -26.8, -7)
    h.light(0, 1, 1, -1, 2).light(0, 3, 1, 0, 2).light(0, 1, 3, 5, -1)
    # upstairs: two rooms at the front, a wall of their own
    for i in (0, 1, 2, 3):
        h.inner(1, i, 1, 2, "TDoor" if i in (1, 2) else "TPlain")
    for j in (0, 1):
        h.inner(1, 1, j, 1, "TPlain")
        h.inner(1, 3, j, 1, "TPlain")
    for i, q in ((0, 3),):
        h.wallside("Bed", 1, 0, 1, 3).wallside("Cupboard", 1, 0, 0, 3)
    h.inroom("Bed", 1, 9.15, -5.0, -90).inroom("Table", 1, -7.3, -10.4).inroom("Stool", 1, -7.3, -13.6)
    h.inroom("Rug", 1, -20, -12)
    h.inroom("Table", 1, 20, -10).inroom("Chair", 1, 16.2, -10, 90).inroom("Chair", 1, 23.8, -10, -90).inroom("PotPlant", 1, 26.6, -16.6)
    h.wallside("Shelf", 1, 1, 3, 2)
    h.light(1, 0, 0, 5, 5).light(1, 2, 0, 5, 5).light(1, 4, 1, 5).light(1, 1, 2)
    h.build(windows=.8, ivy=.2, fans=1)
    h.gableroof(0, 0, 6, 4, 2, "x", dormers=[(-1, 1), (-1, 3), (-1, 5), (1, 1.5), (1, 3.5)], chimney=(-23, 5.0), vane=True)
    return h


@house
def Mill():
    """stands in the stream with its back: stone below, boards above, the wheel"""
    h = House(4, 3, 2, "SB", 71, "fern", "Mill")
    h.door(1)
    h.set(0, 2, 0, 0, "Window")
    for i in range(4):
        h.set(0, i, 2, 2, "Plain")
        h.bare.add((0, i, 2, 2))
        x, y, a = h.edge(i, 2, 2)
        h.put("SPlain", x, y, -H, a)
    for x in range(5):
        h.put("PostS", x * C - 20, 15, -H)
    for q in (1, 3):
        i = 3 if q == 1 else 0
        for j in (1, 2):
            x, y, a = h.edge(i, j, q)
            h.put("SPlain", x, y, -H, a)
    h.put("MillWheel", -6, 18.75, 4.6, 0, wheel=True)
    h.stair()
    h.inroom("Millstones", 0, -6, 8.5)
    h.wallside("Sacks", 0, 0, 0, 3, gap=2.2, bare=False).inroom("Sacks", 0, -15.6, -4.0, 40)
    h.inroom("Barrel", 0, -17.0, 12.4).inroom("Crate", 0, -16.6, 6.0, 12)
    h.light(0, 1, 0, 5, 4)
    h.wallside("Bed", 1, 0, 2, 2).wallside("Cupboard", 1, 0, 1, 3)
    h.inroom("Table", 1, -4, -8).inroom("Chair", 1, -7.8, -8, 90).inroom("Rug", 1, -3, 2.5)
    h.light(1, 1, 1)
    h.build(windows=.6, ivy=.35, ground="Stone")
    h.gableroof(0, 0, 4, 3, 2, "x", dormers=[(-1, 2)], chimney=(13, 4.0))
    return h


@house
def Hall():
    """the landmark: a hall with a clock tower in the middle of its front, two round towers on its corners"""
    main = {(i, j) for i in range(6) for j in range(3)} | {(2, -1), (3, -1)}
    tower = {(i, j) for i in (2, 3) for j in (-1, 0)}
    h = House(6, 3, 4, "SSTT", 81, "crown", "Hall", floors=[main, main, tower, tower])
    h.style = ["S", "T", "S", "T"]
    h.door(2, -1, hood=False, lamps=True).door(3, -1, hood=False, lamps=False)
    h.on("WallLamp", 0, 3, -1, 0, dx=5, out=.12)
    h.door(2, -1, 0, k=1, hood=False, lamps=False, steps=False).door(3, -1, 0, k=1, hood=False, lamps=False, steps=False).on("Balcony", 1, 2, -1, 0).on("Balcony", 1, 3, -1, 0)
    for i, j, q in ((2, -1, 3), (3, -1, 1)):
        h.set(1, i, j, q, "Plain")
        h.on("Banner", 1, i, j, q)
    for i, j, q in ((2, -1, 0), (3, -1, 0)):
        h.set(2, i, j, q, "Window")
    for c in tower:                                                                       # above the roof of the hall
        for q in range(4):
            if (2, *c, q) in h.wall and c[1] == 0:
                h.set(2, *c, q, "Plain")
    for c in tower:
        for q in range(4):
            if (3, *c, q) in h.wall:
                h.set(3, *c, q, "Plain")
    h.turret(0, 0, 1, 2, 1)
    h.turret(6, 0, 1, 2, 1)
    h.stair()
    h.wallside("Fireplace", 0, 0, 1, 3)
    h.wallside("Shelf", 0, 0, 2, 2).wallside("Shelf", 0, 1, 2, 2).wallside("Shelf", 0, 2, 2, 2)
    h.inroom("Desk", 0, -10, 6.6)
    h.inroom("Table", 0, -19, -9.5).inroom("Chair", 0, -15.2, -9.5, -90)
    h.inroom("Rug", 0, 0, -12, 90).inroom("Rug", 0, 0, 2, 90)
    h.inroom("Table", 0, 19, -9.5).inroom("Chair", 0, 15.2, -9.5, 90)
    h.light(0, 2, 0, 5, -5).light(0, 0, 1, 5).light(0, 4, 0, 0, 3)
    h.inroom("LongTable", 1, -12, 2).inroom("LongTable", 1, -1, 2)
    h.wallside("Fireplace", 1, 1, 2, 2)
    h.wallside("Shelf", 1, 2, 2, 2)
    h.inroom("PotPlant", 1, 0, -22.6)
    h.light(1, 1, 1, 0, 2).light(1, 3, 1, 0, 2).light(1, 2, -1, 5)
    h.build(windows=1.0, ivy=0, fans=1, ground="Stone", boxes=.8, shutters=.4)
    h.novine = {(-1, 0), (-1, 5)}
    h.gableroof(0, 0, 6, 3, 2, "x", dormers=[(-1, 1), (-1, 5), (1, 1), (1, 3), (1, 5)], chimney=(-23, 5.0), swap={(-1, 2): "SlopeHigh30", (-1, 3): "SlopeHigh30"}, comb=True, vine=0)
    for x, y, a in ((0, -25, 0), (10, -15, 90), (-10, -15, -90), (0, -5, 180)):
        h.put("Clock", x, y, 3 * H, a)
    h.spire(2, -1, 4)
    return h


@house
def Tower():
    """the star reader's tower on the hill"""
    h = House(2, 2, 4, "SSTT", 93, "plum", "Tower")
    h.style = ["S", "S", "T", "T"]
    h.door(0)
    h.door(1, 0, 0, k=3, hood=False, lamps=False, steps=False).on("Balcony", 3, 1, 0, 0)
    h.set(3, 0, 0, 0, "Window")
    h.on("Banner", 1, 0, 0, 0)
    h.set(1, 0, 0, 0, "Plain")
    h.turret(2, 2, 2, 2, 1)
    h.wallside("Shelf", 0, 0, 1, 2).wallside("Shelf", 0, 1, 1, 2)
    h.inroom("Desk", 0, 4.2, -1.5, -90).inroom("Stool", 0, 7.2, -1.5)
    h.light(0, 0, 0, 5, 5)
    h.build(windows=.75, ivy=.5, ground="Stone", shutters=.3)
    h.spire(0, 0, 4)
    return h


if __name__ == "__main__":
    out, x = [], 0
    names = sys.argv[1:] or list(HOUSES)
    for i, n in enumerate(names):
        e = HOUSES[n]().export()
        e["x"], e["y"] = (i % 4) * 90, (i // 4) * 110
        out.append(e)
        print(n, len(e["items"]), "pieces")
    json.dump(out, open(ROOT + "/out/houses.json", "w"))
