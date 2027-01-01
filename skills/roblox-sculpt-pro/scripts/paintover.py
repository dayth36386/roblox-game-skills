"""paintover.py: our own sculpt, painted by Codex and thrown back onto the clay. The form stays ours; the picture gives wood its grain and fur its hairs.

    from paintover import *                                   # after: from sculpt import *
    high = C.mesh()
    faces = portrait(S, high, C, LOOK, ("front", "left", "back", "top"))      # OUT/paint/NAME_front.png ...: the clay in plain colours, seen from straight ahead
    if waiting(S, faces): raise SystemExit                                     # outside: python3 draw.py over OUT/paint/NAME.json WHAT.txt CONCEPT.png
    S.paint(high, C, LOOK, extra=lambda M, c: thrown(S, M, c, high, C, faces))

What no picture sees takes the colours of its surroundings with the same tag. Delete OUT/paint/NAME_front_done.png to have that side painted anew."""
import hashlib
import json
import os
import sys

from sculpt import *

SIDES = {"front": (0, -1, 0), "back": (0, 1, 0), "left": (1, 0, 0), "right": (-1, 0, 0), "top": (0, -.0001, 1), "below": (0, -.0001, -1),
         "three": (.72, -1, .45), "threeback": (.72, 1, .45), "three2": (-.72, -1, .45), "threeback2": (-.72, 1, .45), "roofl": (1, 0, .9), "roofr": (-1, 0, .9), "high": (0, -1, .9)}
BACK = (.812, .812, .824)                                                                         # CFCFD2


def _axes(way):
    q = Vector(unit(way)).to_track_quat("Z", "Y").to_matrix()
    m = np.array(q)
    return m[:, 0], m[:, 1], m[:, 2]                                                              # right, up, towards the eye


def plain(o, clay, palette):
    """the middle colour of every tag on the points of the clay"""
    P, n = points(o), len(o.data.vertices)
    col, w = np.zeros((n, 3)), np.zeros(n)
    for t in clay.names:
        if t in palette:
            k = clay.share(P, t)
            col += k[:, None] * np.array(lin(palette[t][1])[:3])
            w += k
    return col / np.maximum(w, 1e-6)[:, None]


def portrait(S, high, clay, palette, sides=("front", "left", "back", "top"), size=1536, fill=.92, clays=None):
    """pictures of the clay for Codex, and how each was taken. high may be a list of pieces (then clays is the list of their clays)"""
    objs, clays = (high, clays) if isinstance(high, (list, tuple)) else ([high], [clay])
    os.makedirs(S.file("paint"), exist_ok=True)
    for o, c in zip(objs, clays):
        old = o.data.color_attributes.get("plain")
        if old:
            o.data.color_attributes.remove(old)
        a = o.data.color_attributes.new("plain", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.hstack([plain(o, c, palette), np.ones((len(o.data.vertices), 1))]).astype(np.float32).ravel())
        o.data.color_attributes.active_color = a
    P = np.vstack([points(o) for o in objs])
    out, sc = {}, S.sc
    for o in sc.objects:
        o.hide_render = o not in objs
    cam = bpy.data.objects.get("Portrait") or bpy.data.objects.new("Portrait", bpy.data.cameras.new("Portrait"))
    if not cam.users_collection:
        sc.collection.objects.link(cam)
    cam.data.type, cam.data.clip_end = "ORTHO", 1e4
    sc.camera, cam.hide_render = cam, False
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.cavity_type = "STUDIO", "VERTEX", True, "BOTH"
    sh.cavity_ridge_factor = sh.curvature_ridge_factor = .8
    sh.cavity_valley_factor = sh.curvature_valley_factor = 1.2
    sh.show_specular_highlight = sh.show_shadows = sh.show_object_outline = False
    sh.background_type, sh.background_color = "VIEWPORT", tuple(v ** 2.2 for v in BACK)
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage, sc.render.film_transparent = 100, False
    sc.render.image_settings.file_format = "PNG"
    for s in sides:
        r, u, w = _axes(SIDES.get(s, s))
        flat = np.stack([P @ r, P @ u, P @ w], 1)
        mid = (flat.max(0) + flat.min(0)) / 2
        wide = float(max(np.ptp(flat[:, 0]), np.ptp(flat[:, 1])) / fill)
        centre = r * mid[0] + u * mid[1] + w * mid[2]
        cam.data.ortho_scale = wide
        cam.location = Vector(centre + w * (np.ptp(flat[:, 2]) + 5))
        cam.rotation_euler = Vector(w).to_track_quat("Z", "Y").to_euler()
        path = S.file(f"paint/{S.name}_{s}.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        out[s] = dict(path=path, done=path[:-4] + "_done.png", right=r.tolist(), up=u.tolist(), way=w.tolist(), centre=centre.tolist(), wide=wide, size=size)
    json.dump(out, open(S.file(f"paint/{S.name}.json"), "w"), indent=1)
    say("portraits:", ", ".join(out))
    return out


def waiting(S, faces):
    """True (and it says what to run) while Codex still has to paint. Blender need not stay open for that"""
    todo = [s for s in faces if not os.path.exists(faces[s]["done"])]
    if todo:
        say("to be painted:", ", ".join(todo))
        print(f"    python3 {os.path.join(os.path.dirname(os.path.abspath(__file__)), 'draw.py')} over {S.file('paint/' + S.name + '.json')} WHAT.txt [CONCEPT.png ...]")
    return bool(todo)


# ---------------------------------------------------------------- pictures as arrays (top row last, as Blender keeps them)
def load(path, size=None):
    img = bpy.data.images.load(path)
    if size and tuple(img.size) != (size, size):
        img.scale(size, size)
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], 4)[..., :3].copy()
    bpy.data.images.remove(img)
    return a


def small(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3))


def sample(a, x, y):
    """bilinear; a: h x w x c; x, y in points"""
    h, w = a.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    f, g = (x - i)[..., None], (y - j)[..., None]
    return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g


def blurred(a, r):
    for ax in (0, 1):
        for _ in range(2):
            c = np.cumsum(np.concatenate([np.repeat(np.take(a, [0], ax), r + 1, ax), a, np.repeat(np.take(a, [-1], ax), r, ax)], ax), ax, dtype=np.float64)
            n = a.shape[ax]
            a = ((np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, np.arange(0, n), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def ground(a, tol=.055):
    """True where the picture is background: grey like its rim and joined to the rim"""
    k = 2
    s = small(a, k)
    rim = np.median(np.concatenate([s[:4].reshape(-1, 3), s[-4:].reshape(-1, 3), s[:, :4].reshape(-1, 3), s[:, -4:].reshape(-1, 3)]), 0)
    like = np.abs(s - rim).max(-1) < tol
    got = np.zeros_like(like)
    got[0], got[-1], got[:, 0], got[:, -1] = like[0], like[-1], like[:, 0], like[:, -1]
    while True:                                                                                    # fills along rows and columns until nothing is added
        was = got.sum()
        for g, l in ((got, like), (got[::-1], like[::-1]), (got.T, like.T), (got.T[::-1], like.T[::-1])):
            for i in range(1, len(g)):
                g[i] |= g[i - 1] & l[i]
        if got.sum() == was:
            break
    out = np.ones(a.shape[:2], bool)
    big = got.repeat(k, 0).repeat(k, 1)
    out[:big.shape[0], :big.shape[1]] = big
    return out


def poured(a, hole):
    """colours run from the figure into the background, so that no grey creeps in at the rim"""
    w = (~hole).astype(np.float32)[..., None]
    levels = [(a * w, w)]
    while min(levels[-1][0].shape[:2]) > 4:
        c, q = levels[-1]
        levels.append((small(c, 2), small(q, 2)))
    out = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)
    for c, q in reversed(levels[:-1]):
        h, v = q.shape[:2]
        up = out.repeat(2, 0).repeat(2, 1)
        up = np.pad(up, ((0, max(0, h - up.shape[0])), (0, max(0, v - up.shape[1])), (0, 0)), "edge")[:h, :v]
        k = np.clip(q * 1.0, 0, 1)
        out = np.where(q > 1e-3, c / np.maximum(q, 1e-6), up) * k + up * (1 - k)
    return out


def drift(a, b, tile=96, reach=20, k=2):
    """how far every place of painting b has slipped from render a, in points: dx, dy (same size as the picture).
    Tiles of both are laid over each other; where there is nothing to compare, the neighbours decide"""
    def edges(p):
        g = small(p, k)
        g = g - blurred(g, 6)
        n = np.sqrt(blurred((g ** 2).sum(-1, keepdims=True), 10)) + .02
        return g / n
    A, B = edges(a), edges(b)
    h, w = A.shape[:2]
    t, r = tile // k, reach // k
    ys, xs = np.arange(0, h - t + 1, t // 2), np.arange(0, w - t + 1, t // 2)
    win = np.outer(np.hanning(t), np.hanning(t))[..., None]
    D, Q = np.zeros((len(ys), len(xs), 2)), np.zeros((len(ys), len(xs)))
    n = t + 2 * r
    Bp = np.pad(B, ((r, r), (r, r), (0, 0)), "edge")
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            p = A[y:y + t, x:x + t] * win
            e = float((p ** 2).sum())
            if e < t * t * .01:
                continue
            q = Bp[y:y + n, x:x + n]
            F = np.fft.rfft2(q, axes=(0, 1)) * np.conj(np.fft.rfft2(p, (n, n), axes=(0, 1)))
            c = np.fft.irfft2(F.sum(-1), (n, n))[:2 * r + 1, :2 * r + 1]
            yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
            c = c * (1 - .25 * np.hypot(yy, xx) / r / 1.42)                                          # staying put is the better guess
            m = np.unravel_index(np.argmax(c), c.shape)
            D[i, j], Q[i, j] = (m[1] - r, m[0] - r), max(c[m] / e, 0) * (1 if 0 < m[0] < 2 * r and 0 < m[1] < 2 * r else .1)
    Q = np.clip(Q - .12, 0, .6)
    for _ in range(3):                                                                              # single tiles that disagree with their neighbours lose their say
        mean = blurred(np.dstack([D * Q[..., None], Q]).astype(np.float32), 1)
        M = mean[..., :2] / np.maximum(mean[..., 2:], 1e-5)
        Q = Q * np.exp(-(np.linalg.norm(D - M, axis=-1) / (r * .30)) ** 2)
    mean = blurred(np.dstack([D * Q[..., None], Q + 1e-4]).astype(np.float32), 1)
    F = mean[..., :2] / mean[..., 2:]
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    flow = sample(F, np.clip((X / k - t / 2) / (t // 2), 0, len(xs) - 1.01), np.clip((Y / k - t / 2) / (t // 2), 0, len(ys) - 1.01)) * k
    return flow[..., 0], flow[..., 1], float(np.linalg.norm(D[Q > .05], axis=-1).mean() * k if (Q > .05).any() else 0)


def fitted(f, warp=True):
    """the painting laid exactly over its portrait, its background filled with the colours of the rim. Saved beside it as _fit.png"""
    a, b = load(f["path"], f["size"]), load(f["done"], f["size"])
    there, mark = f["done"][:-9] + "_fit.png", hashlib.sha1(b"1" if warp else b"0")
    for q in (a, b):
        mark.update(q.tobytes())
    note, mark = there[:-4] + ".txt", mark.hexdigest()
    if os.path.exists(there) and os.path.exists(note) and open(note).read() == mark:                  # same portrait, same painting: fitted before
        img = bpy.data.images.load(there)
        c = np.empty(f["size"] ** 2 * 4, np.float32)
        img.pixels.foreach_get(c)
        say(f"{os.path.basename(f['done'])}: fitted before")
        return img, c.reshape(f["size"], f["size"], 4)[..., :3], None
    Ga, Gb = ground(a), ground(b)
    box = lambda g: [v for q in ((~g).any(0), (~g).any(1)) for v in (np.argmax(q), len(q) - np.argmax(q[::-1]))]
    p, q = box(Ga), box(Gb)
    Y, X = np.mgrid[0:f["size"], 0:f["size"]].astype(np.float32)
    sx, sy = (q[1] - q[0]) / max(p[1] - p[0], 1), (q[3] - q[2]) / max(p[3] - p[2], 1)
    if not (.9 < sx < 1.1 and .9 < sy < 1.1):
        say(f"WARNING {os.path.basename(f['done'])}: the painting has another outline ({sx:.2f} x {sy:.2f})")
        sx = sy = 1
        p = q
    x, y = q[0] + (X - p[0]) * sx, q[2] + (Y - p[2]) * sy
    c = sample(b, x, y)
    slip = 0
    if warp:
        for reach, tile in ((28, 160), (14, 88)):
            dx, dy, slip = drift(a, c, tile, reach)
            x, y = sample(np.dstack([x, y]), X + dx, Y + dy).transpose(2, 0, 1)
            c = sample(b, x, y)
    Gc = sample(Gb[..., None].astype(np.float32), x, y)[..., 0] > .4
    say(f"{os.path.basename(f['done'])}: outline {(Ga == Gb).mean() * 100:.1f} % alike before, {(Ga == Gc).mean() * 100:.1f} % after; last slip {slip:.1f} points")
    Gc |= blurred(Gc.astype(np.float32), 1) > .01                                                     # the soft rim of the painting is half background
    c = poured(c, Gc)
    img = bpy.data.images.new(os.path.basename(f["done"])[:-4], f["size"], f["size"])
    img.pixels.foreach_set(np.dstack([c, np.ones(c.shape[:2])]).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = there, "PNG"
    img.save()
    open(note, "w").write(mark)
    return img, c, Gc


FITTED = {}


def thrown(S, M, colour, high, clay, faces, only=None, power=9.0, keep=(), warp=True, shade=.35, palette=None, others=(), best=None):
    """the paintings on the model. colour: what S.paint had made, kept for the tags in keep. power: how sharply one side hands over to the next.
    best: {"eye": "front"}: small things that only one side shows well are taken from that side alone; two paintings of one eye laid over each other are a blur.
    others: the other pieces [(high, clay), ...] of a model in several parts, when they can stand in front of this one"""
    P, N = points(high), normals(high)
    if clay.mirror:
        P[:, 0], N[:, 0] = np.abs(P[:, 0]), np.where(P[:, 0] < 0, -N[:, 0], N[:, 0])
    use = [s for s in (only or faces) if os.path.exists(faces[s]["done"])]
    rest = np.vstack([points(o) for o, c in others if o is not high] or [np.zeros((0, 3))])
    coarse = max([clay.step] + [c.step for o, c in others])
    i = np.clip(((P - clay.lo) / clay.step + .5).astype(int), 0, np.array(clay.d.shape) - 1)
    tag = clay.tag[i[:, 0], i[:, 1], i[:, 2]].astype(np.int64)
    even = np.array([1, 1, 1]) / 3                                                                    # colours are compared with light and dark counting less than hue
    flatten = lambda c: np.hstack([c - (c @ even)[..., None], (c @ even)[..., None] * .5])
    shades = {}
    for t, name in enumerate(clay.names):
        if palette and name in palette:
            c = np.array([lin(h)[:3] for h in palette[name]]) ** (1 / 2.2)
            shades[t] = flatten(np.vstack([c[0] + (c[1] - c[0]) * f for f in np.linspace(.2, 1, 5)] + [c[1] + (c[2] - c[1]) * f for f in np.linspace(.25, .75, 3)]))
    W, Cs, nodes, flips, refused = [], [], [], [], []
    for s, flip in [(s, 1) for s in use] + ([(s, -1) for s in use] if clay.mirror else []):              # -1: the same place on the other half, for what is hidden on this one
        f = faces[s]
        r, u, w, mid = (np.array(f[k]) * (flip, 1, 1) for k in ("right", "up", "way", "centre"))
        if (f["done"], warp) not in FITTED:                                                            # the same painting serves every piece of the model
            FITTED[f["done"], warp] = fitted(f, warp)
        img, pic, hole = FITTED[f["done"], warp]
        x, y, d = ((P - mid) @ r) / f["wide"] + .5, ((P - mid) @ u) / f["wide"] + .5, P @ w
        cell = max(coarse * 1.6 / f["wide"], 1 / 900)                                              # what stands nearest to the eye, on a grid
        n = int(1 / cell)
        i, j = np.clip((x * n).astype(int), 0, n - 1), np.clip((y * n).astype(int), 0, n - 1)
        z = np.full((n, n), -1e9, np.float32)
        np.maximum.at(z, (j, i), d.astype(np.float32))

        def spread(z, m):
            for axis in (0, 1):                                                                        # a square is rows first, then columns: 26 steps instead of 169
                out = z.copy()
                for k in range(-m, m + 1): np.maximum(out, np.roll(z, k, axis), out=out)
                z = out
            return z
        if clay.mirror:                                                                                # the other half may stand in the way too
            P2 = P * (-1, 1, 1)
            np.maximum.at(z, (np.clip((((P2 - mid) @ u / f["wide"] + .5) * n).astype(int), 0, n - 1), np.clip((((P2 - mid) @ r / f["wide"] + .5) * n).astype(int), 0, n - 1)), (P2 @ w).astype(np.float32))
        face = N @ w
        seen = d > z[j, i] - coarse * (2.5 + 3 * np.clip(1 - face, 0, 1))
        if len(rest):                                                                                  # another piece: nothing of it may be painted on this one, however near it hangs
            R, zr = rest * (flip, 1, 1), np.full((n, n), -1e9, np.float32)
            i2, j2 = ((((R - mid) @ r) / f["wide"] + .5) * n).astype(int), ((((R - mid) @ u) / f["wide"] + .5) * n).astype(int)
            ok = (i2 >= 0) & (i2 < n) & (j2 >= 0) & (j2 < n)
            np.maximum.at(zr, (j2[ok], i2[ok]), (R[ok] @ w).astype(np.float32))
            seen &= d > spread(zr, 1)[j, i] - coarse * .9
            z = np.maximum(z, zr)
        close = d > spread(z, 2)[j, i] - clay.step * 12                                                # right behind an edge the painting may belong to what is in front
        k = np.clip((face - .12) / .88, 0, 1) ** power * seen * np.where(close, 1, .03)
        W.append(k + 1e-9)
        q = sample(np.clip(pic, 0, 1) ** 2.2, x * f["size"] - .5, y * f["size"] - .5)
        if shades:                                                                                     # beside another material the painting may have slipped over the border:
            order, top = np.argsort(d), np.full((n, n), -1, np.int64)                                  # a colour that belongs to the neighbour is not taken
            top[j[order], i[order]] = tag[order]
            mine, other = (np.full(len(P), 9.0) for _ in range(2))
            look = flatten(np.clip(q, 0, 1) ** (1 / 2.2))
            real = {}                                                                                  # the painter's own colours of every material, seen where nothing else is near: fur, wood and
            for t, c in shades.items():                                                                # gold may all be orange, and a highlight on fur is not gold
                inner = np.nonzero((tag == t) & (k > .2) & (spread(((top >= 0) & (top != t)).astype(np.float32), 2)[j, i] == 0))[0]
                if len(inner) > 200:
                    o_ = inner[np.argsort(look[inner, 3])]
                    own = [np.median(look[part], 0) for part in np.array_split(o_, 8)[1:-1]]
                    c = np.vstack([c] + [v for v in own if np.linalg.norm(c - v, axis=1).min() < .17])       # only near the palette: a mouth that slipped onto a shoulder must not become a colour of fur
                real[t] = c
            lead = {t for t in real if s in np.atleast_1d((best or {}).get(clay.names[t], ()))}         # an eye, a closed lid: this side may draw it a little beside where it was sculpted
            free = np.any([spread((top == t).astype(np.float32), 6)[j, i] > 0 for t in lead], 0) if lead else np.zeros(len(P), bool)
            for t, c in real.items():
                far = np.min([np.linalg.norm(look - v, axis=1) for v in c], 0)
                mine = np.where(tag == t, far, mine)
                beside = (spread((top == t).astype(np.float32), 6)[j, i] > 0) & (tag != t)                # within 6 cells: a border inside the outline is redrawn more freely than the outline
                other = np.where(beside & (t not in lead), np.minimum(other, far), other)
            wrong = (other < mine * .85) & (mine > .09) & (mine < 9)
            away = np.min([np.where((tag == t) | (free & (t in lead)), 9.0, np.min([np.linalg.norm(look - v, axis=1) for v in c], 0)) for t, c in real.items()], 0)
            wrong |= (away < mine * .6) & (mine > .13) & (mine < 9)                                   # stone blue in the middle of brown fur: it slipped from further away
            refused.append((wrong & (k > .05)).sum() / max((k > .05).sum(), 1))
            W[-1] *= np.where(wrong, .005, 1)
        for t, sides in (best or {}).items():
            on = np.clip(clay.share(P, t) * 4, 0, 1)
            if s in np.atleast_1d(sides):                                                              # the chosen side counts here even where it looks along the skin (the inner end of a closed eye)
                W[-1] = np.maximum(W[-1], on * np.clip((face - .06) / .4, 0, 1) * seen * .9)
            else:
                W[-1] *= 1 - .98 * on
        Cs.append(q)
        nodes.append(M.picture(img, r, u, mid, f["wide"]))
        flips.append(flip)
    W = np.array(W)
    a, b = np.empty(len(high.data.edges) * 2, np.int32), None
    high.data.edges.foreach_get("vertices", a)
    a, b = a[::2], a[1::2]
    num = np.maximum(np.bincount(a, minlength=len(P)) + np.bincount(b, minlength=len(P)), 1)
    smooth = lambda v: (np.bincount(a, v[b], len(P)) + np.bincount(b, v[a], len(P))) / num
    for m in range(len(W)):
        for _ in range(4):
            W[m] = smooth(W[m])
    second = np.array(flips) < 0
    if second.any():                                                                                   # the other half only helps out: two paintings of one place blur each other
        W[second] *= 1 - np.clip((W[~second].sum(0) - .03) / .12, 0, 1)
    total = W.sum(0)
    W = (W / np.maximum(W.max(0), 1e-9)) ** 3                                                          # one painting leads everywhere, the others only help over a narrow seam
    W *= total / np.maximum(W.sum(0), 1e-9)
    cover = np.clip((total - .035) / .10, 0, 1)                                                    # what is only guessed at behind an edge (.03) counts for nothing
    share = W / np.maximum(total, 1e-9)
    # ---- where no painting reaches: the colours of the same tag near by
    col = (share[..., None] * np.array(Cs)).sum(0)
    fill, left, size = np.zeros_like(col), np.ones(len(P), bool), float(np.linalg.norm(np.ptp(P, 0)))
    good = cover > .6
    for g in (size / 60, size / 30, size / 12, size / 4, size * 2):
        q = np.floor((P - P.min(0)) / g).astype(np.int64)
        key = ((q[:, 0] * 4096 + q[:, 1]) * 4096 + q[:, 2]) * 256 + tag
        names, back = np.unique(key, return_inverse=True)
        n = np.bincount(back[good], minlength=len(names))
        mean = np.stack([np.bincount(back[good], col[good, c], len(names)) for c in range(3)], 1) / np.maximum(n, 1)[:, None]
        ok = left & (n[back] >= 12)
        fill[ok] = mean[back[ok]]
        left &= ~ok
    if left.any():
        fill[left] = plain(high, clay, palette)[left] if palette else .2
    for _ in range(12):
        fill = np.stack([smooth(fill[:, c]) for c in range(3)], 1)
    old = high.data.color_attributes.get("fill")
    if old:
        high.data.color_attributes.remove(old)
    high.data.color_attributes.new("fill", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.hstack([fill, np.ones((len(P), 1))]).astype(np.float32).ravel())
    say(f"painted over: {good.mean() * 100:.0f} % of the skin seen by {len(use)} pictures, {left.mean() * 100:.1f} % without any colour near by" + (f"; refused beside another material: {np.mean(refused[:len(use)]) * 100:.1f} %" if refused else ""))
    c = M.node("ShaderNodeAttribute", attribute_name="fill").outputs["Color"]
    dirt = M.val("SUBTRACT", M.mul(M.mask("ridge"), .22), M.mul(M.mask("groove"), .45))                # the form drawn into the plain places
    dirt = M.plus(dirt, M.mul(M.val("SUBTRACT", M.noise(40 / size), .5), .5), 1.0)
    q = M.node("ShaderNodeVectorMath", operation="SCALE")
    M.W.new(c, q.inputs[0])
    M.W.new(dirt, q.inputs["Scale"])
    c = q.outputs[0]
    mask(high, "cover", cover)
    pic, got = None, 0
    for m in range(len(nodes)):
        if W[m].max() < .01:
            continue
        mask(high, f"p_{m}", share[m])
        q = M.node("ShaderNodeVectorMath", operation="SCALE")
        M.W.new(nodes[m], q.inputs[0])
        M.W.new(M.mask(f"p_{m}"), q.inputs["Scale"])
        if pic is None:
            pic = q.outputs[0]
        else:
            add = M.node("ShaderNodeVectorMath", operation="ADD")
            M.W.new(pic, add.inputs[0])
            M.W.new(q.outputs[0], add.inputs[1])
            pic = add.outputs[0]
    c = M.over(c, pic, M.mask("cover"))
    if shade:
        c = M.over(c, "0A0810", M.mul(M.no(M.ao(size * .03)), shade))
    for t in keep:
        c = M.over(c, colour, M.mask("t_" + t))
    return c
