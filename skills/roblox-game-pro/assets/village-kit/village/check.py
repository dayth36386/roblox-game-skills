"""check.py : looks for faults in the plan before anything is sent: what stands in what, what blocks a door or a stair, what hangs over the ground or sinks into it."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import land
from world import info, turn, ROOT
V = json.load(open(ROOT + "/out/village.json"))
HOUSE = {"Hall", "Inn", "Bakery", "Starshop", "Poppy", "Mill", "Sea", "Rosehip", "Honey", "Farm", "Tower"}
SOFT = ("Shrub", "Ivy", "Rose", "Hedge", "Reeds", "Fern", "Meadow", "Lupin", "Daisy", "Roof", "Curtain", "Rug", "StepStones", "Flags", "PaveRing", "Slope", "Beam")
B = []                                                         # solid boxes: (model, item number, piece, is furniture, x, y, z0, z1, hx, hy, turn)
for h in V:
    for n, t in enumerate(h["items"]):
        if "door" in t:
            continue
        for x, y, z, hx, hy, hz, yaw in info(t["p"])["solid"]:
            u, v = turn(x, y, t["yaw"])
            u, v = turn(t["x"] + u, t["y"] + v, h["yaw"])
            Z = h["z"] + t["z"] + z
            B.append((h["name"], n, t["p"], bool(t.get("fur")), h["x"] + u, h["y"] + v, Z - hz, Z + hz, hx, hy, (yaw + t["yaw"] + h["yaw"]) % 360))
GRID = {}
for i, b in enumerate(B):
    r = math.hypot(b[8], b[9])
    for a in range(int((b[4] - r) // 12), int((b[4] + r) // 12) + 1):
        for c in range(int((b[5] - r) // 12), int((b[5] + r) // 12) + 1):
            GRID.setdefault((a, c), []).append(i)


def deep(a, b):
    """how far two upright boxes stand in one another (0 = not)"""
    d = min(a[7], b[7]) - max(a[6], b[6])
    if d <= 0:
        return 0
    for w in (a[10], a[10] + 90, b[10], b[10] + 90):
        ux, uy = math.cos(math.radians(w)), math.sin(math.radians(w))
        r = 0
        for q in (a, b):
            c, s = math.cos(math.radians(q[10])), math.sin(math.radians(q[10]))
            r += q[8] * abs(c * ux + s * uy) + q[9] * abs(-s * ux + c * uy)
        d = min(d, r - abs((a[4] - b[4]) * ux + (a[5] - b[5]) * uy))
        if d <= 0:
            return 0
    return d


found = {}
def say(kind, text): found.setdefault(kind, set()).add(text)


done = set()
for L in GRID.values():
    for m, i in enumerate(L):
        for j in L[m + 1:]:
            a, b = B[i], B[j]
            if (i, j) in done or (a[0], a[1]) == (b[0], b[1]) or a[2].startswith(SOFT) or b[2].startswith(SOFT):
                continue
            done.add((i, j))
            if a[0] == b[0] and not a[3] and not b[3] and a[0] in HOUSE:
                continue                                       # walls of one house join on purpose
            d = deep(a, b)
            if d > .32 and not (a[0] == b[0] and "Fireplace" in (a[2], b[2]) and "FloorWood" in (a[2], b[2])):
                say("stands in", f"{a[0]}.{a[2]} in {b[0]}.{b[2]} {d:.2f} at {a[4]:.0f} {a[5]:.0f} {a[6]:.1f}")
# doors and the way through them
for h in V:
    for t in h["items"]:
        if t.get("door") is None or not t["p"].startswith("Leaf"):
            continue
        u, v = turn(t["x"], t["y"], h["yaw"])
        w = math.radians(t["yaw"] + h["yaw"])
        side = 1.9 if t["p"] == "LeafL" else -1.9
        X, Y, Z = h["x"] + u, h["y"] + v, h["z"] + t["z"]
        q = ("door", 0, "way", False, X + side * math.cos(w), Y + side * math.sin(w), Z + .8, Z + 5.5, 1.5, 5.0, (t["yaw"] + h["yaw"]) % 360)
        for i in set(GRID.get((int(q[4] // 12), int(q[5] // 12)), ())) | set(GRID.get((int(q[4] // 12) + 1, int(q[5] // 12)), ())) | set(GRID.get((int(q[4] // 12) - 1, int(q[5] // 12)), ())) | set(GRID.get((int(q[4] // 12), int(q[5] // 12) + 1), ())) | set(GRID.get((int(q[4] // 12), int(q[5] // 12) - 1), ())):
            d = deep(q, B[i])
            if d > .1:
                say("in the way of a door", f"{h['name']} {t['door']}: {B[i][0]}.{B[i][2]} {d:.2f} at {B[i][4]:.0f} {B[i][5]:.0f} {B[i][6]:.1f}")
# feet on the ground
for h in V:
    if h["name"] in HOUSE:
        continue
    for t in h["items"]:
        for x, y, z, hx, hy, hz, yaw in info(t["p"])["solid"]:
            if z - hz > 1.5 or t["p"] in ("Bridge", "Jetty", "Flags", "FlagsB", "PaveRing", "LowWall"):
                continue
            G = []
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                u, v = turn(sx * hx, sy * hy, yaw)
                u, v = turn(x + u, y + v, t["yaw"])
                G.append(land.height(t["x"] + u, t["y"] + v))
            foot = t["z"] + z - hz
            if foot - min(G) > .5 and t["p"][:4] not in ("Rock",):
                say("hangs over the ground", f"{h['name']}.{t['p']} {foot - min(G):.2f} at {t['x']:.0f} {t['y']:.0f}")
            if max(G) - foot > 1.6 and not t["p"].startswith(("Rock", "Oak", "Birch", "Pine", "Apple")):
                say("sinks", f"{h['name']}.{t['p']} {max(G) - foot:.2f} at {t['x']:.0f} {t['y']:.0f}")
for k, v in found.items():
    print(f"\n{k}: {len(v)}")
    print("\n".join("  " + x for x in sorted(v)[:40]))
print("\nchecked", len(B), "boxes")
