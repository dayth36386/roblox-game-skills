"""GAME_DIR=~/path/to/game audit_town.py plan.json [rooms|holes|steps|doors|seats]: hunts for what a walk through one door never shows.
rooms: another building (or the shell itself) stands inside a room; holes: a level of the town without floor; seats: who sits looks away from the table; sills: a step in a doorway."""
import json, sys, math, os
import numpy as np
O = os.path.join(os.path.expanduser(os.environ["GAME_DIR"]), "out/"); K = {}; M = {}
def head(n):
    if n not in K:
        try: K[n] = json.loads(open(O + n + ".kit", "rb").readline())
        except Exception: K[n] = {}
    return K[n]
def tris(n):
    """all triangles of a kit in studs, (t,3,3)"""
    if n not in M:
        out = [np.zeros((0, 3, 3))]
        h = head(n)
        if h:
            f = open(O + n + ".kit", "rb"); f.readline(); b = f.read()
            for p in h["parts"]:
                nv, nt, at = p["nv"], p["nt"], p["at"]
                P = np.frombuffer(b, "<u2", nv * 3, at).reshape(-1, 3) / 65535 * np.array(p["s"]) + np.array(p["c"]) - np.array(p["s"]) / 2
                skip = nv * 9 + (nv * 4 if p["uv"] else 0) + (nv * 3 if p["col"] else 0) + (nv * 8 if p["skin"] else 0)
                T = np.frombuffer(b, "<u2", nt * 3, at + skip).reshape(-1, 3)
                if len(T) and T.max() < nv: out.append(P[T])
                else: print("?", n, p["name"])
        M[n] = np.concatenate(out)
    return M[n]
def world(P, q):
    a = math.radians(q[4]); c, t = math.cos(a), math.sin(a); s = q[5]
    return np.stack([q[1] + s * (P[..., 0] * c + P[..., 2] * t), q[2] + s * P[..., 1], q[3] + s * (-P[..., 0] * t + P[..., 2] * c)], -1)
def local(P, q):
    a = math.radians(q[4]); c, t = math.cos(a), math.sin(a); s = q[5]
    x, y, z = P[..., 0] - q[1], P[..., 1] - q[2], P[..., 2] - q[3]
    return np.stack([(x * c - z * t) / s, y / s, (x * t + z * c) / s], -1)
def spread(T, step):
    """points on the triangles, about one every step"""
    if not len(T): return np.zeros((0, 3))
    e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1); n = np.clip(np.ceil(e / step).astype(int), 1, 60); out = []
    for k in np.unique(n):
        Q = T[n == k]; g = [(i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)]
        w = np.array([(1 - u - v, u, v) for u, v in g]); out.append(np.einsum("gk,tkd->tgd", w, Q).reshape(-1, 3))
    return np.concatenate(out)
def up(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(n, axis=1); return T[(n[:, 1] > .9 * l) & (l > 1e-6)]
def footprint(n, k=1.0, lift=2.2):
    """cells of the room one can stand in: its floor, one stud away from the edge"""
    F = up(tris(n)); lo = np.array(head(n)["lo"]); F = F[F[:, :, 1].max(1) < max(lo[1], 0) + lift]
    P = spread(F, .7); g = np.zeros((260, 260), bool); i = np.floor(P[:, 0] / k).astype(int) + 130; j = np.floor(P[:, 2] / k).astype(int) + 130
    g[np.clip(i, 0, 259), np.clip(j, 0, 259)] = True
    for _ in range(2): g = g & np.roll(g, 1, 0) & np.roll(g, -1, 0) & np.roll(g, 1, 1) & np.roll(g, -1, 1)
    return g
def rooms(PL):
    print("== strangers inside rooms")
    for r in [q for q in PL if q[7]]:
        h = head(r[0])
        if not h: print("no kit", r[0]); continue
        g = footprint(r[0]); top = min(h["hi"][1] - 1, 16); R = max(abs(v) for v in h["lo"][::2] + h["hi"][::2]) * r[5]
        for q in PL:
            if q is r or q[7]: continue
            L = max(abs(v) for v in q[8:12]) * q[5] * 1.45
            if math.hypot(q[1] - r[1], q[3] - r[3]) > R * 1.45 + L or abs(q[2] - r[2]) > 230: continue
            T = local(world(tris(q[0]), q), r); T = T[(T[:, :, 1].max(1) > 1.5) & (T[:, :, 1].min(1) < top)]
            T = T[(np.abs(T[:, :, 0]).min(1) < 130) & (np.abs(T[:, :, 2]).min(1) < 130)]
            P = spread(T, .8); P = P[(P[:, 1] > 1.6) & (P[:, 1] < top) & (np.abs(P[:, 0]) < 129) & (np.abs(P[:, 2]) < 129)]
            if not len(P): continue
            H = P[g[np.floor(P[:, 0]).astype(int) + 130, np.floor(P[:, 2]).astype(int) + 130]]
            cells = {(int(x), int(z)) for x, _, z in H}
            if len(cells) > 2: print(f"{r[0]:16s} at {r[1]:.0f},{r[3]:.0f} <- {q[0]:14s} {q[6]} {len(cells)} studs2, x {H[:,0].min():.0f}..{H[:,0].max():.0f} y {H[:,1].min():.0f}..{H[:,1].max():.0f} z {H[:,2].min():.0f}..{H[:,2].max():.0f}" + ("  (own shell)" if abs(q[1] - r[1]) + abs(q[3] - r[3]) < .2 else ""))
def raster(T, N, step, half, top):
    """the highest point of every cell under the triangles"""
    for t in T:
        lo = np.maximum(np.floor((t[:, [0, 2]].min(0) + half) / step).astype(int), 0); hi = np.minimum(np.ceil((t[:, [0, 2]].max(0) + half) / step).astype(int), N)
        if (hi <= lo).any(): continue
        x = (np.arange(lo[0], hi[0]) + .5) * step - half; z = (np.arange(lo[1], hi[1]) + .5) * step - half; X, Z = np.meshgrid(x, z, indexing="ij")
        A, B, C = t; d = (B[2] - C[2]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[2] - C[2])
        if abs(d) < 1e-9: continue
        u = ((B[2] - C[2]) * (X - C[0]) + (C[0] - B[0]) * (Z - C[2])) / d; v = ((C[2] - A[2]) * (X - C[0]) + (A[0] - C[0]) * (Z - C[2])) / d; m = (u > -.02) & (v > -.02) & (u + v < 1.02)
        W = top[lo[0]:hi[0], lo[1]:hi[1]]; Y = u * A[1] + v * B[1] + (1 - u - v) * C[1]; W[m] = np.maximum(W[m], Y[m])
def holes(PL, step=1.0):
    """paved levels only: the court, and the streets"""
    print("== levels without floor")
    N = int(1640 / step); top = np.full((N, N), -99.0)
    for q in PL:
        if q[7] or not head(q[0]) or q[0].startswith(("Tree", "Lamp", "Sky", "Isle", "Ring", "Banner", "CastleT")): continue
        T = world(up(tris(q[0])), q); T = T[(T[:, :, 1].max(1) < 116) & (T[:, :, 1].min(1) > 40)]; raster(T, N, step, 820, top)
    x = (np.arange(N) + .5) * step - 820; X, Z = np.meshgrid(x, x, indexing="ij"); th = np.degrees(np.arctan2(X, Z)) % 360; k = np.round(th / 18); a = np.hypot(X, Z) * np.cos(np.radians(th - 18 * k)); k = k % 20
    for lev, A, B in ((108, 0, 249), (72, 252, 284), (72, 381, 425), (48, 430, 456), (48, 521, 595), (48, 713, 767)):
        bad = (a > A) & (a < B) & (top < lev - 1.2)
        for s in range(20):
            m = bad & (k == s)
            if m.sum() > 12: print("level", lev, "side", s, int(m.sum()), "studs2; a", int(a[m].min()), int(a[m].max()), "x", int(X[m].min()), int(X[m].max()), "z", int(Z[m].min()), int(Z[m].max()))
def boxes(PL):
    out = []
    for i, q in enumerate(PL):
        for b in head(q[0]).get("solid") or []:
            c = world(np.array(b[:3], float), q); s = q[5]; out.append((*c, b[3] * s, b[4] * s, b[5] * s, q[4] + b[6], b[7], i))
    return out
def steps(PL):
    """every stair and landing needs room for a head"""
    print("== stairs where the head hits something")
    BX = boxes(PL); C = np.array([b[:7] for b in BX]); hard = np.array([b[7] not in ("guard",) for b in BX]); own = np.array([b[8] for b in BX]); hit = {}
    ca, sa = np.cos(np.radians(C[:, 6])), np.sin(np.radians(C[:, 6]))
    for n, b in enumerate(BX):
        if b[7] != "floor" or max(b[3], b[5]) > 7 or min(b[3], b[5]) < .5: continue
        y = b[1] + b[4]; near = np.where(hard & (np.abs(C[:, 0] - b[0]) < C[:, 3] + C[:, 5] + 1) & (np.abs(C[:, 2] - b[2]) < C[:, 3] + C[:, 5] + 1) & (C[:, 1] - C[:, 4] < y + 5) & (C[:, 1] + C[:, 4] > y + 2.6))[0]
        for j in near:
            if j == n: continue
            dx, dz = b[0] - C[j, 0], b[2] - C[j, 2]; u, w = dx * ca[j] - dz * sa[j], dx * sa[j] + dz * ca[j]
            if abs(u) < C[j, 3] + .3 and abs(w) < C[j, 5] + .3: hit.setdefault((PL[b[8]][0], PL[own[j]][0]), []).append((round(b[0]), round(y), round(b[2])))
    for k, v in sorted(hit.items(), key=lambda q: -len(q[1])): print(k[0], "<-", k[1], len(v), "steps, e.g.", v[:2])
def doors(PL):
    """eleven studs before every door stay free, as wide as the door"""
    print("== things before a door")
    BX = boxes(PL); C = np.array([b[:7] for b in BX]); ca, sa = np.cos(np.radians(C[:, 6])), np.sin(np.radians(C[:, 6])); seen = {}
    for i, q in enumerate(PL):
        sp = head(q[0]).get("spots") or {}
        if q[7] or "hingeL" not in sp: continue
        L, R = (world(np.array(sp[h][:3], float), q) for h in ("hingeL", "hingeR")); m = (L + R) / 2; d = R - L; w = float(np.hypot(d[0], d[2])); d = d / max(w, .1); a = math.radians(q[4])
        f = np.array([-d[2], 0, d[0]]); base = world(np.zeros(3), q)
        if (m - base) @ f < 0: f = -f
        w = max(w, 4)
        for t in np.arange(1.5, 12, .7):
            for u in np.linspace(-w / 2 + .5, w / 2 - .5, 7):
                p = m + f * t + d * u; dx, dz = p[0] - C[:, 0], p[2] - C[:, 2]; e, g = dx * ca - dz * sa, dx * sa + dz * ca; y = q[2]
                for j in np.where((np.abs(e) < C[:, 3]) & (np.abs(g) < C[:, 5]) & (C[:, 1] + C[:, 4] > max(L[1], y) + 1.6) & (C[:, 1] - C[:, 4] < y + 6))[0]:
                    if BX[j][7] in ("floor", "ramp") or BX[j][7].startswith("slope"): continue
                    seen.setdefault((q[0], q[6], PL[BX[j][8]][0]), [99, 0]); r = seen[(q[0], q[6], PL[BX[j][8]][0])]; r[0] = min(r[0], round(float(t), 1)); r[1] += 1
    for k, v in seen.items(): print(k[0], k[1], "<-", k[2], v[0], "studs before the door, blocks", round(v[1] / 1.05), "%")
def seats(PL):
    print("== who sits looks away from the table")
    for n in sorted({q[0] for q in PL if q[7]} | {q[0] for q in PL if not q[7]}):
        h = head(n); S = h.get("solid") or []; sp = h.get("spots") or {}
        items = sp.items() if isinstance(sp, dict) else []
        for name, v in items:
            if not name.startswith(("sit", "eat", "drink", "dine", "read", "write", "play")): continue
            x, y, z, a = v; f = np.array([-math.sin(math.radians(a)), -math.cos(math.radians(a))]); hit = {}
            for way in (1, -1):
                for d in np.arange(1.7, 4.3, .3):
                    px, pz = x + f[0] * d * way, z + f[1] * d * way
                    for b in S:
                        if b[7]: continue
                        c, t = math.cos(math.radians(b[6])), math.sin(math.radians(b[6])); dx, dz = px - b[0], pz - b[2]; u, w = dx * c - dz * t, dx * t + dz * c
                        X0 = x - b[0], z - b[2]; own = abs(X0[0] * c - X0[1] * t) < b[3] and abs(X0[0] * t + X0[1] * c) < b[5]
                        if not own and abs(u) < b[3] and abs(w) < b[5] and .7 < b[1] + b[4] - y < 2.8: hit.setdefault(way, round(float(d), 1))
            if -1 in hit and 1 not in hit: print(n, name, "table", hit[-1], "studs behind")
if __name__ == "__main__":
    PL = json.load(open(sys.argv[1]))
    for f in sys.argv[2:] or ["rooms", "holes", "steps", "doors", "seats"]: globals()[f](PL)
