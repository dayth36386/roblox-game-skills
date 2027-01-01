"""assemble.py : from a short description to a list of placed pieces. No Blender, no Studio: only numbers.

    h = House(w=4, d=3, storeys=2, walls="ST", seed=5, roof="x", door=(0, 1), stair=True)      # stone below, timber above
    h.items -> [dict(p="TWindow", x=, y=, z=, yaw=, by=house)]

A cell is 10 x 10, a storey 14. (i, j) is a cell, i to the right, j to the back; the front looks to -y. Side 0 front, 1 right, 2 back, 3 left.
The origin of a house is the middle of its footprint at floor height, 1.2 over the ground."""
import json, math, os, random

C, H, GROUND = 10.0, 14.0, -1.2
PITCH, OVER = 1.2, 2.6
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YAW = (0, 90, 180, -90)
STEP = ((0, -1), (1, 0), (0, 1), (-1, 0))
rot = lambda x, y, a: (x * math.cos(math.radians(a)) - y * math.sin(math.radians(a)), x * math.sin(math.radians(a)) + y * math.cos(math.radians(a)))
zs = lambda u: .95 + PITCH * u + (.08 * (1 - u) ** 2 if u < 1 else 0)

# plaster, roof, painted wood, cloth: every house takes one
LOOKS = dict(
    poppy=dict(Wall="FFEBC6", Roof="EA6A3E", Paint="3E9A90", Cloth="E2553F"), river=dict(Wall="FFF3DE", Roof="4B86D8", Paint="E9A23C", Cloth="3F78D6"),
    fern=dict(Wall="F4F0CF", Roof="4FA873", Paint="C9573F", Cloth="4FA873"), plum=dict(Wall="FFE4DC", Roof="9068CC", Paint="5B7FD0", Cloth="B06AD0"),
    honey=dict(Wall="FFE6A8", Roof="F0A03C", Paint="4C82C8", Cloth="F0A030"), sea=dict(Wall="E2F1EC", Roof="2FA3A0", Paint="E2705A", Cloth="2FA3A0"),
    rose=dict(Wall="FFDCCB", Roof="C94F5C", Paint="3F8F86", Cloth="F07C9A"), slate=dict(Wall="F2ECE4", Roof="5C6FB8", Paint="D89A3C", Cloth="5C6FB8"),
    rust=dict(Wall="FFF0D8", Roof="C9563C", Paint="3F8F86", Cloth="E2553F"), wheat=dict(Wall="FFF3DE", Roof="B9804E", Paint="4E9A62", Cloth="4E9A62"),
    crown=dict(Wall="FFF6E6", Roof="3D74D4", Paint="E0A63A", Cloth="3D74D4"))


class House:
    def __init__(s, w=3, d=3, storeys=1, walls="T", seed=1, look="poppy", name="house", floors=None, arcade=()):
        """walls: one letter per storey, T timber, S stone, B boards. floors: the cells of every storey, if they differ. arcade: cells that are open below"""
        s.w, s.d, s.n, s.seed, s.look, s.name = w, d, storeys, seed, look, name
        s.r = random.Random(seed)
        s.items, s.fur, s.doors = [], [], []
        s.stairs = []
        s.style = [walls[min(k, len(walls) - 1)] for k in range(storeys)]
        s.cells = floors or [{(i, j) for i in range(w) for j in range(d)} for _ in range(storeys)]
        s.cells = [set(c) for c in s.cells]
        s.arcade = set(arcade)
        s.wall = {}                                        # (storey, i, j, side) -> piece
        s.hole = [set() for _ in range(storeys + 1)]       # cells without a floor
        s.bare = set()                                     # walls without ivy
        s.keep = set()                                     # edges somebody chose
        s.novine = set()
        s.plainwall, s.lived = set(), True
        s.taken = set()                                    # walls with furniture before them
        for k in range(storeys):
            for c in s.cells[k]:
                for q in range(4):
                    o = (c[0] + STEP[q][0], c[1] + STEP[q][1])
                    if o not in s.cells[k]:
                        s.wall[(k, *c, q)] = "Plain"

    # ------------------------------------------------ places
    def mid(s, i, j):
        return (i + .5) * C - s.w * C / 2, (j + .5) * C - s.d * C / 2

    def edge(s, i, j, q):
        x, y = s.mid(i, j)
        return x + STEP[q][0] * C / 2, y + STEP[q][1] * C / 2, YAW[q]

    def put(s, p, x, y, z, yaw=0.0, **k):
        s.items.append(dict(p=p, x=round(x, 4), y=round(y, 4), z=round(z, 4), yaw=yaw % 360, **k))
        return s

    def on(s, p, k, i, j, q, dx=0.0, out=0.0, dz=0.0, **kw):
        """hangs a piece on the wall of a cell: dx along the wall, out from it"""
        x, y, a = s.edge(i, j, q)
        u, v = rot(dx, -out, a)
        s.put(p, x + u, y + v, k * H + dz, a, **kw)
        return s

    # ------------------------------------------------ what one chooses
    def set(s, k, i, j, q, kind):
        s.wall[(k, i, j, q)] = kind
        s.keep.add((k, i, j, q))
        return s

    def door(s, i, j=0, q=0, k=0, hood=True, lamps=True, steps=True, leaves=True):
        s.set(k, i, j, q, "Door")
        if leaves:
            for n, e in (("LeafL", -1), ("LeafR", 1)):
                x, y, a = s.edge(i, j, q)
                u, v = rot(e * 3.47, 0, a)
                s.put(n, x + u, y + v, k * H, a, door=len(s.doors))
        x, y, a = s.edge(i, j, q)
        s.doors.append((x, y, k * H, a))
        if k == 0 and steps:
            s.on("Steps", 0, i, j, q)
        if hood:
            s.on("Pent", k, i, j, q)
        if lamps:
            for e in (-1, 1):
                s.on("WallLamp", k, i, j, q, dx=e * 5, out=.12)
        return s

    def stair(s, k=0):
        """up from storey k: along the right wall to the back, a landing in the corner, on along the back wall to the left"""
        w, d = s.w, s.d
        A, B, D = (w - 1, d - 2), (w - 1, d - 1), (w - 2, d - 1)
        x, y = s.mid(*A)
        s.put("StairLow", x, y, k * H, 0)
        x, y = s.mid(*B)
        s.put("Landing", x, y, k * H + 7, 0)
        x, y = s.mid(*D)
        s.put("StairHigh", x, y, k * H + 7, 90)
        s.hole[k + 1] |= {A, B, D}
        for e in ((k, *A, 1), (k, *B, 1), (k, *B, 2), (k, *D, 2)):
            s.keep.add(e)
            s.taken.add(e)
            s.taken.add((e[0] + 1, *e[1:]))
        up = (w - 3, d - 1)
        a, b, c = s.mid(*A), s.mid(*B), s.mid(*D)
        s.stairs.append([(a[0] + .3, a[1] - 7.5, k * H), (a[0] + .3, a[1] + 1, k * H + 3.5), (b[0], b[1], k * H + 7), (c[0], c[1] + .3, k * H + 10.5), (c[0] - 7.5, c[1] + .3, k * H + H)])  # how one walks up
        s.rail_round(k + 1, {A, B, D}, {(D, up)})
        return s

    def rail_round(s, k, hole, free=()):
        """rails round a hole in floor k, but not where one steps off the stair"""
        pts = {}
        for c in hole:
            for q in range(4):
                o = (c[0] + STEP[q][0], c[1] + STEP[q][1])
                if o in hole or o not in s.cells[min(k, s.n - 1)] or (c, o) in free:
                    continue
                x, y, a = s.edge(*c, q)
                s.put("Rail", x, y, k * H, a)
                for e in (-1, 1):
                    u, v = rot(e * C / 2, 0, a)
                    pts[(round(x + u, 2), round(y + v, 2))] = 1
        ring = s.corners(min(k, s.n - 1))
        for x, y in pts:
            if (x, y) not in ring:
                s.put("Newel", x, y, k * H, 0)

    # ------------------------------------------------ the house itself
    def corners(s, k):
        """grid points on the outline of a storey -> True where the outline turns"""
        out = {}
        for (kk, i, j, q) in s.wall:
            if kk == k:
                x, y, a = s.edge(i, j, q)
                for e in (-1, 1):
                    u, v = rot(e * C / 2, 0, a)
                    out.setdefault((round(x + u, 2), round(y + v, 2)), []).append(a % 180)
        return {p: len(set(a)) > 1 for p, a in out.items()}

    def build(s, windows=.62, boxes=.6, shutters=.6, ground="Wood", top="Wood", ivy=.3, fans=.7, patch=.35, curtains=True):
        r = s.r
        for c in sorted(s.arcade):                                   # behind an open bay the wall stands one cell further in
            for q in range(4):
                o = (c[0] + STEP[q][0], c[1] + STEP[q][1])
                if o in s.cells[0] and o not in s.arcade:
                    s.wall.setdefault((0, *o, (q + 2) % 4), "Plain")
        for k in range(s.n):
            st = s.style[k]
            for (kk, i, j, q), kind in sorted(s.wall.items()):
                if kk != k:
                    continue
                c = (i, j)
                x, y, a = s.edge(i, j, q)
                chosen = (k, i, j, q) in s.keep
                if k == 0 and c in s.arcade:
                    s.put("Arcade" if st != "S" else "SArch", x, y, 0, a)
                    continue
                if kind == "Plain" and not chosen and r.random() < windows:
                    kind = "Window"
                if kind == "None":
                    continue
                outer = (i + STEP[q][0], j + STEP[q][1]) not in s.cells[k]
                inward = (i + STEP[q][0], j + STEP[q][1]) in s.arcade and k == 0
                if kind == "Plain":
                    p = {"T": r.choice(("TPlain", "TCross", "TDiamond", "TCross")), "S": "SPlain", "B": "BPlain"}[st]
                elif kind == "Window":
                    p = {"T": r.choice(("TWindow", "TWindow", "TWindowTwin")), "S": "SWindow", "B": "BWindow"}[st]
                elif kind == "Door":
                    p = {"T": "TDoor", "S": "SDoor", "B": "TDoor"}[st]
                elif kind == "Arch":
                    p = "SArch" if st == "S" else "Arcade"
                elif kind == "Shop":
                    p = "TShop"
                else:
                    p = kind
                s.put(p, x, y, k * H, a)
                if p in ("TPlain", "TCross", "TDiamond", "SPlain", "BPlain"):
                    s.plainwall.add((k, i, j, q))
                below = k < s.n - 1 or s.n == 1 and False
                if p == "TWindow":
                    if r.random() < shutters:
                        s.put("Shutters", x, y, k * H, a)
                    if r.random() < boxes and not inward:
                        s.put("FlowerBox", x, y, k * H, a)
                    if below and outer and r.random() < .4 and (i, j) in s.cells[k + 1]:
                        s.put("Hood", x, y, k * H, a)
                elif p in ("SWindow", "BWindow") and r.random() < boxes * .7 and not inward:
                    s.put("FlowerBox", x, y, k * H, a)
                elif p == "TPlain" and r.random() < patch:
                    s.put("Patch", x, y, k * H, a)
                if p in ("TPlain", "SPlain", "TCross", "BPlain") and k == 0 and outer and r.random() < ivy and (k, i, j, q) not in s.bare:
                    s.put("Ivy", x, y, k * H + (0), a)
                if curtains and p in ("TWindow", "SWindow", "BWindow") and r.random() < .8:
                    s.put("Curtain", x, y, k * H, a)
                elif curtains and p in ("TWindowTwin", "TShop"):
                    s.put("CurtainWide", x, y, k * H, a)
            for (x, y), turn in s.corners(k).items():
                s.put("PostS" if st == "S" else "PostT", x, y, k * H)
            for c in sorted(s.cells[k]):                             # floors
                x, y = s.mid(*c)
                if k == 0:
                    s.put("FloorStone" if ground == "Stone" or c in s.arcade else "FloorWood", x, y, 0)
                elif c not in s.hole[k]:
                    s.put("FloorWood", x, y, k * H)
        for (k, i, j, q) in sorted(s.wall):                          # the foot, and the band between two storeys
            x, y, a = s.edge(i, j, q)
            if (i + STEP[q][0], j + STEP[q][1]) in s.cells[k]:
                continue
            if k == 0:
                s.put("Foot", x, y, 0, a)
            else:
                s.put("Belt", x, y, k * H, a)
                if s.style[k] != "S" and r.random() < fans and (k - 1, i, j, q) in s.wall:
                    s.put("Fans", x, y, k * H, a)
        for (x, y), turn in s.corners(0).items():
            s.put("FootCorner", x, y, 0)
        last = None                                                  # something on the bare walls of the rooms
        for (k, i, j, q), kind in sorted(s.wall.items()):
            if s.lived and (k, i, j, q) in s.plainwall and (k, i, j, q) not in s.taken and r.random() < .75:
                p = r.choice([p for p in ("Picture", "WallShelf", "Coats", "Herbs", "Wreath") if p != last])
                last = p
                x, y, a = s.edge(i, j, q)
                u, v = rot(0, .5, a)
                s.put(p, x + u, y + v, k * H, a + 180, fur=True)
        if top:                                                      # a ceiling wherever a roof begins
            for k in range(1, s.n + 1):
                up = s.cells[k] if k < s.n else set()
                for c in sorted(s.cells[k - 1] - up):
                    if c not in s.hole[k]:
                        x, y = s.mid(*c)
                        s.put("FloorWood", x, y, k * H)
        return s

    def wallside(s, p, k, i, j, q, dx=0.0, gap=.92, bare=True):
        """furniture with its back to the wall q of a cell; that wall gets no window. Call it before build()"""
        if bare and (k, i, j, q) in s.wall and s.wall[(k, i, j, q)] == "Plain":
            s.keep.add((k, i, j, q))
        s.taken.add((k, i, j, q))
        x, y, a = s.edge(i, j, q)
        u, v = rot(-dx, gap, a)
        s.put(p, x + u, y + v, k * H, a + 180, fur=True)
        return s

    def inroom(s, p, k, x, y, yaw=0.0, dz=0.0, **kw):
        """furniture somewhere in a room; x and y from the middle of the house"""
        s.put(p, x, y, k * H + dz, yaw, fur=True, **kw)
        return s

    def light(s, k, i, j, dx=0.0, dy=0.0):
        x, y = s.mid(i, j)
        s.put("Chandelier", x + dx, y + dy, (k + 1) * H - 1.0, 0, fur=True)
        return s

    def inner(s, k, i, j, q, kind):
        """a wall inside the house"""
        x, y, a = s.edge(i, j, q)
        s.put(kind, x, y, k * H, a)
        for e in (-1, 1):
            u, v = rot(e * C / 2, 0, a)
            p = (round(x + u, 2), round(y + v, 2))
            if p not in s.corners(k) and not any(t["p"] == "PostT" and abs(t["x"] - p[0]) + abs(t["y"] - p[1]) < .1 and abs(t["z"] - k * H) < .1 for t in s.items):
                s.put("PostT", *p, k * H)
        return s

    def gableroof(s, i0, j0, ni, nj, k, axis="x", ends=(True, True), dormers=(), chimney=None, into=(0, 0), swap=None, vine=.25, comb=False, vane=False):
        """a roof over ni x nj cells on top of storey k-1. axis: the way its ridge runs. ends: a gable and its rim at the low and at the high end, None = nothing
        (it runs into another roof; into = how many of its last cells lie in that roof). dormers = (side, at): side -1 front or 1 back of the ridge, at =
        cells along it. swap = {(side, n): piece}: another slope for one cell, "" = none. chimney = (along, across, height over the ridge)"""
        x0, y0 = i0 * C - s.w * C / 2, j0 * C - s.d * C / 2
        cx, cy, z = x0 + ni * C / 2, y0 + nj * C / 2, k * H
        L, W, turn = (ni, nj, 0) if axis == "x" else (nj, ni, 90)
        h = W * C / 2
        swap = swap or {}
        vines = 0
        put = lambda p, u, v, dz, yaw, **kw: (lambda q: s.put(p, cx + q[0], cy + q[1], z + dz, yaw + turn, **kw))(rot(u, v, turn))
        busy = {(sd, int(at)) for sd, at in dormers} | {(sd, int(at - .01)) for sd, at in dormers}
        if chimney:
            busy |= {(1 if chimney[1] > 0 else -1, int((chimney[0] + L * C / 2) // C))}
        for n in range(L):
            u = (n + .5) * C - L * C / 2
            inside = n < into[0] or n >= L - into[1]
            for sd in (-1, 1):
                p = swap.get((sd, n), f"SlopeIn{W * 10}" if inside else f"Slope{W * 10}")
                if p:
                    put(p, u, sd * h, 0, 0 if sd < 0 else 180)
                if p == f"Slope{W * 10}" and (sd, n) not in busy and (sd, n) not in s.novine and not vines and s.r.random() < vine:
                    vines += 1
                    put("RoofVine", u, sd * h, 0, 0 if sd < 0 else 180)
            put("Ridge", u, 0, zs(h), 0)
            if comb:
                put("Ridgecomb", u, 0, zs(h), 0)
        for e, on in ((-1, ends[0]), (1, ends[1])):
            if on is None:
                continue
            yaw = 90 * e
            if on:
                put(f"Gable{W * 10}", e * L * C / 2, 0, 0, yaw)
            put(f"Verge{W * 10}", e * L * C / 2, 0, 0, yaw)
        for side, at in dormers:
            up = 3.2 if W < 4 else 4.0
            put("Dormer", at * C - L * C / 2, side * (h - up), zs(up) + .15, 0 if side < 0 else 180)
        if chimney:
            u, v = chimney[:2]
            base, peak = zs(h - abs(v)) - 4.0, zs(h) + (chimney[2] if len(chimney) > 2 else 3.6)
            while base < peak - 10.01:
                put("Chimney", u, v, base, 0)
                base += 10 * 1.0
            put("Chimney", u, v, peak - 10, 0)
            put("ChimneyTop", u, v, peak, 0)
        if vane:
            put("Vane", 0, 0, zs(h) + 1.0, 0)
        return s

    def spire(s, i0, j0, k):
        x, y = (i0 + 1) * C - s.w * C / 2, (j0 + 1) * C - s.d * C / 2
        s.put("Spire", x, y, k * H + .1, 0)
        return s

    def turret(s, i, j, k, storeys=1, room=1, foot=True):
        """a round tower on the grid point (i, j) from storey k on; its first `room` storeys stand at the corner of a room"""
        x, y = i * C - s.w * C / 2, j * C - s.d * C / 2
        if foot:
            s.put("TurretFoot", x, y, k * H)
        for n in range(storeys):
            if n < room:
                near = [(a, b) for a, b in ((i, j), (i - 1, j), (i - 1, j - 1), (i, j - 1)) if (a, b) in s.cells[k + n]]
                q = ((i, j), (i - 1, j), (i - 1, j - 1), (i, j - 1)).index(near[0])
                s.put("TurretOut", x, y, (k + n) * H, 90 * q)
                for side in range(4):
                    if (k + n, *near[0], side) in s.wall:
                        s.set(k + n, *near[0], side, "Plain")
            else:
                s.put("TurretBody", x, y, (k + n) * H)
        s.put("TurretCap", x, y, (k + storeys) * H)
        return s

    def furnish(s, p, x, y, z=0.0, yaw=0.0):
        s.fur.append(1)
        s.put(p, x, y, z, yaw, fur=True)
        return s

    def export(s):
        return dict(name=s.name, look=LOOKS[s.look] if isinstance(s.look, str) else s.look, size=[s.w * C, s.d * C], items=s.items, doors=s.doors)


