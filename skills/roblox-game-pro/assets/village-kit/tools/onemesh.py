"""onemesh.py HOUSE : joins all pieces of one house of the village into one mesh per colour (parts of at most 20,000 triangles) -> out/kit/One<HOUSE>.kit
Only to compare: many shared pieces against one mesh of its own."""
import json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/blender")
import numpy as np
import kitio


def load(name):
    raw = open(f"{ROOT}/out/kit/{name}.kit", "rb").read()
    cut = raw.index(b"\n") + 1
    out = []
    for p in json.loads(raw[:cut])["parts"]:
        o, n = cut + p["at"], p["nv"]
        P = np.frombuffer(raw, "<u2", n * 3, o).reshape(-1, 3) / 65535 * np.array(p["s"]) + np.array(p["c"]) - np.array(p["s"]) / 2
        o += n * 6
        N = np.frombuffer(raw, "<i1", n * 3, o).reshape(-1, 3) / 127
        o += n * 3
        UV = C = None
        if p["uv"]:
            UV = np.frombuffer(raw, "<i2", n * 2, o).reshape(-1, 2) / p["uvk"]
            UV = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
            o += n * 4
        if p["col"]:
            C = np.frombuffer(raw, "<u1", n * 3, o).reshape(-1, 3) / 255
            o += n * 3
        T = np.frombuffer(raw, "<u2", p["nt"] * 3, o).reshape(-1, 3).astype(int)
        back = lambda v: np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)
        out.append((p, back(P), back(N), UV, C, T))
    return out


who = sys.argv[1]
house = next(h for h in json.load(open(ROOT + "/out/village.json")) if h["name"] == who)
kinds, bags, pieces = {}, {}, 0
for t in house["items"]:
    if t["p"] not in kinds:
        kinds[t["p"]] = load(t["p"])
    c, s = math.cos(math.radians(t["yaw"])), math.sin(math.radians(t["yaw"]))
    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    for p, P, N, UV, C, T in kinds[t["p"]]:
        pieces += 1
        L = bags.setdefault(p["name"], [])
        if not L or L[-1]["n"] + len(T) > 20000 or L[-1]["v"] + len(P) > 60000:
            L.append(dict(p=p, n=0, v=0, P=[], N=[], UV=[], C=[], T=[]))
        b = L[-1]
        b["T"].append(T + b["v"])
        b["P"].append(P @ R + [t["x"], t["y"], t["z"]])
        b["N"].append(N @ R)
        b["UV"].append(UV)
        b["C"].append(C)
        b["n"] += len(T)
        b["v"] += len(P)
parts = []
for L in bags.values():
    for b in L:
        extra = {k: v for k, v in b["p"].items() if k in ("name", "mat", "pic", "trans", "tint", "shadow", "wear", "plain", "double")}
        j = lambda k: None if b[k][0] is None else np.concatenate(b[k])
        parts.append(dict(**extra, P=j("P"), N=j("N"), UV=j("UV"), C=j("C"), T=j("T")))
kitio.write(f"{ROOT}/out/kit/One{who}.kit", "One" + who, parts)
json.dump(dict(solid=[], ramps=[], lamps=[], spots={}), open(f"{ROOT}/out/kit/One{who}.json", "w"))
own = sum(p[0]["nt"] for k in kinds.values() for p in k)
print(f"{who}: {len(house['items'])} pieces = {pieces} mesh parts of {len(kinds)} kinds; triangles drawn {sum(b['n'] for L in bags.values() for b in L)}, stored once {own}; joined: {len(parts)} meshes")
print("bytes: kinds", sum(os.path.getsize(f"{ROOT}/out/kit/{k}.kit") for k in kinds), "joined", os.path.getsize(f"{ROOT}/out/kit/One{who}.kit"))
