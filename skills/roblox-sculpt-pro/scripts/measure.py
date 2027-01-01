"""measure.py: numbers out of a concept sheet, and our clay laid over it. Runs on the python inside Blender, without opening Blender:

    PY=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
    $PY measure.py widths SHEET.png COL,ROW,COLS,ROWS HEIGHT [rows=24]     left edge, right edge and every gap between, per height, in studs (x = 0 is the middle)
    $PY measure.py cut    SHEET.png COL,ROW,COLS,ROWS OUT.png              one view of the sheet, cut out tight, with a grid in tenths to read places from
    $PY measure.py against PORTRAIT.png SHEET.png COL,ROW,COLS,ROWS OUT.png  our clay (a picture from portrait()) over the concept: red = missing, blue = too much; prints how much agrees

COL,ROW,COLS,ROWS: which view of the sheet, counted from the upper left, e.g. 1,0,2,2 = upper right of four."""
import sys

import numpy as np
import OpenImageIO as oi


def read(path):
    a = oi.ImageBuf(path).get_pixels(oi.FLOAT)
    return a[..., :3]


def write(path, a):
    a = np.ascontiguousarray(np.clip(a, 0, 1).astype(np.float32))
    b = oi.ImageBuf(oi.ImageSpec(a.shape[1], a.shape[0], 3, oi.UINT8))
    b.set_pixels(oi.ROI(), a)
    b.write(path)


def cell(a, where):
    c, r, C, R = (int(v) for v in where.split(","))
    h, w = a.shape[:2]
    return a[r * h // R:(r + 1) * h // R, c * w // C:(c + 1) * w // C]


def figure(a, tol=.06):
    """True where the thing is, not the plain ground"""
    rim = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), 0)
    like = np.abs(a - rim).max(-1) < tol
    got = np.zeros_like(like)
    got[0], got[-1], got[:, 0], got[:, -1] = like[0], like[-1], like[:, 0], like[:, -1]
    while True:
        was = got.sum()
        for g, l in ((got, like), (got[::-1], like[::-1]), (got.T, like.T), (got.T[::-1], like.T[::-1])):
            for i in range(1, len(g)):
                g[i] |= g[i - 1] & l[i]
        if got.sum() == was:
            return ~got


def box(m):
    """rows and columns the biggest thing in the picture fills; a neighbour that leans in over the rim is left out"""
    def run(line):
        d = np.diff(np.concatenate([[0], (line > 1).astype(int), [0]]))
        return max(zip(np.nonzero(d > 0)[0], np.nonzero(d < 0)[0]), key=lambda q: line[q[0]:q[1]].sum())
    x0, x1 = run(m.sum(0))
    y0, y1 = run(m[:, x0:x1].sum(1))
    m[:, :x0] = m[:, x1:] = m[:y0] = m[y1:] = False
    return y0, y1, x0, x1


def scaled(a, h, w):
    y, x = (np.arange(h) + .5) * a.shape[0] / h - .5, (np.arange(w) + .5) * a.shape[1] / w - .5
    y, x = np.clip(y, 0, a.shape[0] - 1.001), np.clip(x, 0, a.shape[1] - 1.001)
    i, j = y.astype(int), x.astype(int)
    f, g = (y - i)[:, None], (x - j)[None]
    f, g = (f[..., None], g[..., None]) if a.ndim == 3 else (f, g)
    return (a[i][:, j] * (1 - g) + a[i][:, j + 1] * g) * (1 - f) + (a[i + 1][:, j] * (1 - g) + a[i + 1][:, j + 1] * g) * f


if __name__ == "__main__":
    what, v = sys.argv[1], sys.argv[2:]
    opt = dict(a.split("=") for a in v if "=" in a)
    v = [a for a in v if "=" not in a]
    if what == "widths":
        m = figure(cell(read(v[0]), v[1]))
        y0, y1, x0, x1 = box(m)
        k, mid = float(v[2]) / (y1 - y0), (x0 + x1) / 2
        print(f"{(x1 - x0) * k:.2f} wide, {(y1 - y0) * k:.2f} high; height: left..right of every solid stretch")
        for i in range(int(opt.get("rows", 24))):
            y = y0 + int((i + .5) / int(opt.get("rows", 24)) * (y1 - y0))
            d = np.diff(np.concatenate([[0], m[y].astype(int), [0]]))
            print(f"{(y1 - y) * k:6.2f}: " + "  ".join(f"{(a - mid) * k:+.2f}..{(b - mid) * k:+.2f}" for a, b in zip(np.nonzero(d > 0)[0], np.nonzero(d < 0)[0]) if b - a > 1))
    elif what == "cut":
        a = cell(read(v[0]), v[1]).copy()
        y0, y1, x0, x1 = box(figure(a))
        a = a[y0:y1, x0:x1]
        k = max(1, 1000 / max(a.shape[:2]))
        a = scaled(a, int(a.shape[0] * k), int(a.shape[1] * k))
        step = a.shape[0] / 10
        for i in range(1, 10):
            a[int(i * step)] = a[int(i * step)] * .5 + np.array((1, 0, 0)) * .5
        i = 0
        while (a.shape[1] / 2 + i * step) < a.shape[1]:
            for s in (-1, 1):
                x = int(a.shape[1] / 2 + s * i * step)
                if 0 <= x < a.shape[1]:
                    a[:, x] = a[:, x] * .5 + np.array((0, 0, 1) if i else (0, .6, 0)) * .5
            i += 1
        write(v[2], a)
    else:
        p, q = read(v[0]), cell(read(v[1]), v[2])
        mp, mq = figure(p, .03), figure(q)
        (a, b, c, d), (e, f, g, h) = box(mp), box(mq)
        H = 900
        W = int(H * (h - g) / (f - e))
        Wp = int(H * (d - c) / (b - a))
        A, B = np.zeros((H, max(W, Wp) + 20), bool), np.zeros((H, max(W, Wp) + 20), bool)
        o, o2 = (A.shape[1] - Wp) // 2, (A.shape[1] - W) // 2
        A[:, o:o + Wp] = scaled(mp[a:b, c:d].astype(float), H, Wp) > .5
        B[:, o2:o2 + W] = scaled(mq[e:f, g:h].astype(float), H, W) > .5
        pic = np.ones((*A.shape, 3))
        pic[:, o2:o2 + W] = scaled(q[e:f, g:h], H, W)
        pic = pic * .75
        pic[B & ~A] = pic[B & ~A] * .4 + np.array((1, 0, 0)) * .6
        pic[A & ~B] = pic[A & ~B] * .4 + np.array((0, .2, 1)) * .6
        mine = np.ones((*A.shape, 3))
        mine[:, o:o + Wp] = scaled(p[a:b, c:d], H, Wp)
        both = np.ones((*A.shape, 3))
        both[:, o2:o2 + W] = scaled(q[e:f, g:h], H, W)
        write(v[3], np.hstack([both, mine, pic]))
        print(f"{(A & B).sum() / (A | B).sum() * 100:.0f} % alike; ours {Wp / H:.2f} wide per height, the concept {W / H:.2f}")
