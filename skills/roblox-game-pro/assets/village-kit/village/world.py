"""world.py LAYOUT.json [only names] : turns a layout (village/plan.py, Blender axes) into lists for src/shared/Placer.luau and sends them to the open place.
What one bumps into is worked out here: the boxes of all pieces of a house, joined where they lie in one line."""
import json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
INFO = {}
# what the player's machine takes out of far houses: what stands in the rooms (from 118 studs on) and tiny trimmings outside (from 210 studs on)
HOUSES = {"Hall", "Inn", "Bakery", "Starshop", "Poppy", "Mill", "Sea", "Rosehip", "Honey", "Farm", "Tower"}
NEAR = {"FloorWood", "FloorStone", "StairLow", "StairHigh", "Landing", "Rail", "Newel", "Curtain", "CurtainWide", "Coats", "Herbs", "Picture", "WallShelf"}
TRIM = {"Fans", "Wreath", "Patch"}


def info(p):
    if p not in INFO:
        INFO[p] = json.load(open(f"{ROOT}/out/kit/{p}.json"))
    return INFO[p]


def turn(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x * c - y * s, x * s + y * c


def join(B, eps=.02):
    """axis-parallel boxes [x0,x1,y0,y1,z0,z1] -> fewer: drops what lies inside another, joins two that share a whole side"""
    B = [list(b) for b in B]
    again = True
    while again:
        again = False
        B.sort()
        out = []
        for b in B:
            for o in out:
                if all(b[2 * k] >= o[2 * k] - eps and b[2 * k + 1] <= o[2 * k + 1] + eps for k in range(3)):
                    break
                diff = [k for k in range(3) if abs(b[2 * k] - o[2 * k]) > eps or abs(b[2 * k + 1] - o[2 * k + 1]) > eps]
                if len(diff) == 1:
                    k = diff[0]
                    if b[2 * k] <= o[2 * k + 1] + eps and o[2 * k] <= b[2 * k + 1] + eps:
                        o[2 * k], o[2 * k + 1] = min(o[2 * k], b[2 * k]), max(o[2 * k + 1], b[2 * k + 1])
                        again = True
                        break
            else:
                out.append(b)
        B = out
    return B


def world(h):
    X, Y, Z, A = h.get("x", 0), h.get("y", 0), h.get("z", 0), h.get("yaw", 0)
    place = lambda x, y, z: (lambda q: (round(-(q[0] + X), 3), round(z + Z, 3), round(q[1] + Y, 3)))(turn(x, y, A))
    rows, boxes, odd, ramps, lamps, smoke = [], [], [], [], [], []
    for t in h["items"]:
        extra = {k: t[k] for k in ("door", "dye", "wheel") if k in t}
        if h["name"] in HOUSES and (t.get("fur") or t["p"] in NEAR):
            extra["near"] = "Near"
        elif h["name"] in HOUSES and t["p"] in TRIM:
            extra["near"] = "Trim"
        rows.append([t["p"], *place(t["x"], t["y"], t["z"]), round(t["yaw"] + A, 2) % 360] + ([extra] if extra else []))
        if "door" in t:
            continue
        i = info(t["p"])
        for x, y, z, hx, hy, hz, yaw in i["solid"]:
            u, v = turn(x, y, t["yaw"])
            a = (yaw + t["yaw"]) % 360
            if min(a % 90, 90 - a % 90) < .01:
                if round(a / 90) % 2:
                    hx, hy = hy, hx
                boxes.append([t["x"] + u - hx, t["x"] + u + hx, t["y"] + v - hy, t["y"] + v + hy, t["z"] + z - hz, t["z"] + z + hz])
            else:
                odd.append([*place(t["x"] + u, t["y"] + v, t["z"] + z), 2 * hx, 2 * hz, 2 * hy, a + A])
        for x, y, z, hx, hy, hz, yaw, pitch in i["ramps"]:
            u, v = turn(x, y, t["yaw"])
            ramps.append([*place(t["x"] + u, t["y"] + v, t["z"] + z), 2 * hx, 2 * hz, 2 * hy, (yaw + t["yaw"] + A) % 360, -pitch])
        for l in i["lamps"]:
            u, v = turn(l[0], l[1], t["yaw"])
            lamps.append([*place(t["x"] + u, t["y"] + v, t["z"] + l[2]), *(list(l[3:]) + ["FFDDB2" if t.get("fur") else "FFC476"])[:3], 1 if t.get("fur") else 0])
        for n, q in i["spots"].items():
            if n == "smoke":
                u, v = turn(q[0], q[1], t["yaw"])
                smoke.append([*place(t["x"] + u, t["y"] + v, t["z"] + q[2])])
    out = []
    n0 = len(boxes)
    for x0, x1, y0, y1, z0, z1 in join(boxes):
        out.append([*place((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), round(x1 - x0, 3), round(z1 - z0, 3), round(y1 - y0, 3), A])
    return dict(name=h["name"], look=h.get("look"), rows=rows, boxes=out + odd, ramps=ramps, lamps=lamps, smoke=smoke), n0


if __name__ == "__main__":
    from push import open_place, lua
    data = json.load(open(sys.argv[1]))
    only = sys.argv[2:]
    s = open_place()
    try:
        have = set(json.loads(s.run('local o={} for _,m in game.ServerStorage.Kit:GetChildren() do table.insert(o,m.Name) end return game:GetService("HttpService"):JSONEncode(o)')))
        batch, size = [], 0
        def flush():
            global batch, size
            if batch:
                print(s.run('local H=game:GetService("HttpService"):JSONDecode(' + lua(json.dumps(batch, separators=(",", ":"))) + ''')
local W=workspace:FindFirstChild("Village") or Instance.new("Folder") W.Name="Village" W.Parent=workspace
local c=game.ReplicatedStorage.Village.Placer:Clone() c.Parent=game.ServerStorage local P=require(c) c:Destroy() local t=os.clock()
local o={} for _,h in H do local m=P.house(h,W) table.insert(o,h.name.." "..#m:GetDescendants()) task.wait() end return table.concat(o,", ")..string.format("  %.1f s",os.clock()-t)'''), flush=True)
            batch, size = [], 0
        for h in data:
            if only and h["name"] not in only:
                continue
            w, n = world(h)
            lost = {r[0] for r in w["rows"]} - have
            if lost:
                print(h["name"], "MISSING PIECES", lost)
            text = len(json.dumps(w))
            if size + text > 150000:
                flush()
            batch.append(w)
            size += text
        flush()
    finally:
        s.p.terminate()
