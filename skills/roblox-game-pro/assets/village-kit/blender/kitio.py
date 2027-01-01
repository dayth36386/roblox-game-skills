"""Writes one model as a .kit file: a line of JSON, then plain numbers. tools/push.py sends it into the open Studio place.

part = dict(name, mat, P, N, T, UV=None, C=None, skin=None, tex=None, ...any plain extra keys)
  P, N   nv x 3 in Blender axes (Z up, front is -Y)     T  nt x 3 indexes
  UV     nv x 2, v counted from the bottom as in Blender C  nv x 3, 0..1 as shown on screen
  skin   (bone numbers nv x 4, weights nv x 4)           tex  number of a picture in `textures`
bones = [dict(name, parent (number or -1), head)]        textures = [h x w x 3 array, 0..1, top row first]
Blender (x, y, z) becomes Roblox (-x, z, y): a turn, not a mirror, so faces keep their side."""
import json

import numpy as np


def rbx(v):
    v = np.asarray(v, float)
    return np.stack([-v[..., 0], v[..., 2], v[..., 1]], -1)


def weld(P, N, T, UV=None, C=None, skin=None):
    """corner lists (one row per triangle corner) down to the rows that differ"""
    cols = [np.round(np.asarray(P) * 2048), np.round(np.asarray(N) * 60)]
    if UV is not None:
        cols.append(np.round(np.asarray(UV) * 2048))
    if C is not None:
        cols.append(np.round(np.asarray(C) * 127))
    key = np.hstack(cols).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    pick = lambda a: None if a is None else np.asarray(a)[first]
    T = back.reshape(-1)[np.asarray(T)]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    return dict(P=pick(P), N=pick(N), T=T, UV=pick(UV), C=pick(C), skin=None if skin is None else (skin[0][first], skin[1][first]))


def picture(a):
    """brightness for every point, colour for every 2 x 2: 1.5 bytes a point, and it shrinks well"""
    a = np.clip(np.asarray(a, float), 0, 1) * 255
    clear = a[..., 3] if a.shape[-1] > 3 else None          # see-through pictures carry one more plane
    h, w = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    y = .299 * r + .587 * g + .114 * b
    cb, cr = (b - y) * .564 + 128, (r - y) * .713 + 128
    half = lambda c: c.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    q = lambda c: np.clip(np.round(c), 0, 255).astype(np.uint8)
    left = lambda c: np.diff(np.hstack([np.zeros((c.shape[0], 1), np.uint8), c]).astype(np.int16), axis=1).astype(np.uint8)      # each point as the change from its left
    return left(q(y)).tobytes() + left(q(half(cb))).tobytes() + left(q(half(cr))).tobytes() + (b"" if clear is None else left(q(clear)).tobytes())


def write(path, name, parts, bones=(), textures=(), **extra):
    head, body = dict(name=name, parts=[], bones=[], textures=[], **extra), b""
    for b in bones:
        head["bones"].append(dict(name=b["name"], parent=int(b["parent"]), at=[round(float(v), 4) for v in rbx(b["head"])]))
    lo_all, hi_all = np.full(3, 1e9), np.full(3, -1e9)
    parts = [p for p in parts if len(p["T"])]                  # Roblox does not load a part without a single face
    for p in parts:
        P, N = rbx(p["P"]), rbx(p["N"])
        T = np.asarray(p["T"])
        lo, hi = P.min(0), P.max(0)
        lo_all, hi_all = np.minimum(lo_all, lo), np.maximum(hi_all, hi)
        size = np.maximum(hi - lo, 1e-4)
        row = {k: v for k, v in p.items() if k not in ("P", "N", "T", "UV", "C", "skin")}
        row.update(nv=len(P), nt=len(T), c=[round(float(v), 5) for v in (lo + hi) / 2], s=[round(float(v), 5) for v in size], uv=p.get("UV") is not None, col=p.get("C") is not None, skin=p.get("skin") is not None, at=len(body))
        body += np.round((P - lo) / size * 65535).astype("<u2").tobytes() + np.round(np.clip(N, -1, 1) * 127).astype("<i1").tobytes()
        if row["uv"]:
            uv = np.asarray(p["UV"], float).copy()
            uv[:, 1] = 1 - uv[:, 1]
            if p.get("pic"):                                 # a picture that repeats: signed, with a step of its own
                row["uvk"] = k = round(32000 / max(np.abs(uv).max(), 1), 2)
                body += np.round(uv * k).astype("<i2").tobytes()
            else:
                body += np.round(np.clip(uv, 0, 1) * 65535).astype("<u2").tobytes()
        if row["col"]:
            body += np.round(np.clip(p["C"], 0, 1) * 255).astype("<u1").tobytes()
        if row["skin"]:
            i, w = p["skin"]
            body += np.asarray(i).astype("<u1").tobytes() + np.round(np.asarray(w) * 255).astype("<u1").tobytes()
        if len(P) > 65535:
            raise SystemExit(f"{name}/{p['name']}: too many points {len(P)}")
        body += T.astype("<u2").tobytes()
        head["parts"].append(row)
    for t in textures:                                       # an array, or (name, array)
        label, t = t if isinstance(t, tuple) else (None, t)
        t = np.asarray(t)
        head["textures"].append(dict(w=t.shape[1], h=t.shape[0], at=len(body)))
        if t.shape[-1] > 3:
            head["textures"][-1]["a"] = 1
        if label:
            head["textures"][-1]["name"] = label
        if label and label.startswith("N_"):                      # slopes keep every point of every colour
            head["textures"][-1]["raw"] = 1
            q = np.round(np.clip(t, 0, 1) * 255).astype(np.int16).transpose(2, 0, 1)
            body += (np.diff(q, axis=2, prepend=0) % 256).astype(np.uint8).tobytes()
        else:
            body += picture(t)
    if not parts:
        lo_all, hi_all = np.zeros(3), np.zeros(3)
    head["lo"], head["hi"] = [round(float(v), 4) for v in lo_all], [round(float(v), 4) for v in hi_all]
    with open(path, "wb") as f:
        f.write(json.dumps(head, separators=(",", ":")).encode() + b"\n" + body)
    print(f"{name}: {sum(p['nt'] for p in head['parts'])} triangles in {len(parts)} parts, size {[round(b - a, 1) for a, b in zip(head['lo'], head['hi'])]}, {len(body) / 1e6:.2f} MB", flush=True)
    return head


def from_object(o, name=None, mat="SmoothPlastic", colour=None, skin=None, tex=None, **extra):
    """a finished Blender object as a part. colour: name of a corner or point colour attribute. skin: function(points) -> (numbers, weights)"""
    me = o.data
    me.calc_loop_triangles()
    m = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    nl = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", nl)
    nl = nl.reshape(-1, 3) @ np.linalg.inv(m[:3, :3])
    nl /= np.maximum(np.linalg.norm(nl, axis=1), 1e-9)[:, None]
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", T)
    uv = None
    if tex is not None:
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
    col = None
    if colour:
        a = me.color_attributes[colour]
        c = np.empty(len(a.data) * 4, np.float32)
        a.data.foreach_get("color_srgb", c)
        c = c.reshape(-1, 4)[:, :3]
        col = c[lv] if a.domain == "POINT" else c
    sk = None
    if skin is not None:
        i, w = skin(co)
        sk = i[lv], w[lv]
    q = weld(co[lv], nl, T.reshape(-1, 3), uv, col, sk)
    return dict(name=name or o.name, mat=mat, **q, **({} if tex is None else dict(tex=tex)), **extra)
