"""The few Pillow calls the painters use, on numpy alone: Blender's own Python has no Pillow.
fromarray, new, open, convert, point, resize, paste, save, and ImageDraw line and text (text is skipped)."""
import struct
import zlib

import numpy as np

_BANDS = {"L": 1, "RGB": 3, "RGBA": 4, "F": 1}


def write_png(path, a):
    a = np.ascontiguousarray(a)
    if a.ndim == 2:
        a = a[..., None]
    h, w, bands = a.shape
    raw = np.zeros((h, w * bands + 1), np.uint8)
    raw[:, 1:] = a.reshape(h, -1)

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    head = struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[bands], 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))


def read_png(path):
    """8-bit, non-interlaced PNG, the kind this skill writes."""
    data = open(path, "rb").read()
    pos, body = 8, b""
    while pos < len(data):
        size, tag = struct.unpack(">I4s", data[pos:pos + 8])
        if tag == b"IHDR":
            w, h, depth, kind, _, _, lace = struct.unpack(">IIBBBBB", data[pos + 8:pos + 21])
        elif tag == b"IDAT":
            body += data[pos + 8:pos + 8 + size]
        pos += size + 12
    if depth != 8 or lace or kind not in (0, 2, 6):
        raise ValueError(path + ": only plain 8-bit PNG")
    n = {0: 1, 2: 3, 6: 4}[kind]
    rows = np.frombuffer(zlib.decompress(body), np.uint8).reshape(h, w * n + 1)
    out = np.zeros((h, w * n), np.uint8)
    for y in range(h):
        f, line = rows[y, 0], rows[y, 1:].astype(np.int32)
        up = out[y - 1].astype(np.int32) if y else np.zeros(w * n, np.int32)
        if f == 1:
            line = np.cumsum(line.reshape(w, n), axis=0).reshape(-1)
        elif f == 2:
            line = line + up
        elif f > 2:
            for i in range(w * n):
                a = line[i - n] if i >= n else 0
                if f == 3:
                    line[i] = (line[i] + (a + up[i]) // 2) & 255
                else:
                    c = up[i - n] if i >= n else 0
                    p = a + up[i] - c
                    da, db, dc = abs(p - a), abs(p - up[i]), abs(p - c)
                    line[i] = (line[i] + (a if da <= db and da <= dc else up[i] if db <= dc else c)) & 255
        out[y] = line & 255
    return out.reshape(h, w, n)


def _cubic(x):
    x = np.abs(x)
    return np.where(x < 1, 1.5 * x ** 3 - 2.5 * x ** 2 + 1, np.where(x < 2, -.5 * x ** 3 + 2.5 * x ** 2 - 4 * x + 2, 0))


def _lanczos(x):
    return np.where(np.abs(x) < 3, np.sinc(x) * np.sinc(x / 3), 0)


def _weights(old, new, kernel, reach):
    scale = old / new
    wide = max(scale, 1)
    mid = (np.arange(new) + .5) * scale
    first = np.floor(mid - reach * wide).astype(int)
    idx = first[:, None] + np.arange(int(np.ceil(2 * reach * wide)) + 2)
    w = kernel((idx + .5 - mid[:, None]) / wide) * ((idx >= 0) & (idx < old))
    return np.clip(idx, 0, old - 1), w / w.sum(1, keepdims=True)


class _Image:
    def __init__(self, a, mode):
        self.a, self.mode = a, mode

    @property
    def size(self):
        return self.a.shape[1], self.a.shape[0]

    def __array__(self, dtype=None, copy=None):
        a = self.a[..., 0] if self.a.shape[2] == 1 else self.a
        return a.astype(dtype) if dtype else a.copy()

    def resize(self, size, how=None):
        kernel, reach = (_cubic, 2) if how == Image.BICUBIC else (_lanczos, 3)
        out = self.a.astype(np.float32)
        ix, wx = _weights(out.shape[1], size[0], kernel, reach)
        iy, wy = _weights(out.shape[0], size[1], kernel, reach)
        out = np.stack([np.einsum("hnk,nk->hn", out[..., b][:, ix], wx) for b in range(out.shape[2])], -1)
        out = np.stack([np.einsum("nkw,nk->nw", out[..., b][iy], wy) for b in range(out.shape[2])], -1)
        if self.mode != "F":
            return _Image(np.clip(out + .5, 0, 255).astype(np.uint8), self.mode)
        return _Image(out.astype(np.float32), "F")

    def convert(self, mode):
        a = self.a
        if mode == "L" and a.shape[2] >= 3:
            a = (a[..., :3] @ np.array([.299, .587, .114]) + .5).astype(np.uint8)[..., None]
        elif mode in ("RGB", "RGBA"):
            rgb = np.repeat(a, 3, 2) if a.shape[2] == 1 else a[..., :3]
            alpha = a[..., 3:] if a.shape[2] == 4 else np.full(a.shape[:2] + (1,), 255, np.uint8)
            a = rgb if mode == "RGB" else np.dstack([rgb, alpha])
        return _Image(a.copy(), mode)

    def point(self, fn):
        table = np.array([fn(k) for k in range(256)]).clip(0, 255).astype(np.uint8)
        return _Image(table[self.a], self.mode)

    def paste(self, other, at, mask=None):
        x, y = at
        w, h = other.size
        spot = self.a[y:y + h, x:x + w]
        bands = spot.shape[2]
        k = mask.a[..., 3:4] / 255 if mask is not None and mask.a.shape[2] == 4 else 1.0
        spot[:] = np.clip(spot * (1 - k) + other.a[..., :bands] * k + .5, 0, 255).astype(np.uint8)

    def save(self, path):
        write_png(path, self.a)


class Image:
    LANCZOS, BICUBIC = "lanczos", "bicubic"

    @staticmethod
    def fromarray(a, mode=None):
        a = np.asarray(a)
        a = a[..., None] if a.ndim == 2 else a
        return _Image(a, mode or ("F" if a.dtype.kind == "f" else {1: "L", 3: "RGB", 4: "RGBA"}[a.shape[2]]))

    @staticmethod
    def new(mode, size, color=0):
        a = np.zeros((size[1], size[0], _BANDS[mode]), np.float32 if mode == "F" else np.uint8)
        a[:] = color
        return _Image(a, mode)

    @staticmethod
    def open(path):
        return Image.fromarray(read_png(path))


class _Draw:
    def __init__(self, image):
        self.a = image.a

    def line(self, points, fill=255, width=1):
        (x0, y0), (x1, y1) = points
        h, w = self.a.shape[:2]
        pad = width / 2 + 1
        ax, bx = int(max(0, min(x0, x1) - pad)), int(min(w, max(x0, x1) + pad + 1))
        ay, by = int(max(0, min(y0, y1) - pad)), int(min(h, max(y0, y1) + pad + 1))
        if ax >= bx or ay >= by:
            return
        y, x = np.mgrid[ay:by, ax:bx]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        self.a[ay:by, ax:bx][np.hypot(x - x0 - t * dx, y - y0 - t * dy) <= max(width / 2, .6)] = fill

    def text(self, *_, **__):
        pass


class ImageDraw:
    Draw = _Draw
