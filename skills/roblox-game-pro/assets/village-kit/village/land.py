"""land.py : the ground of the village as a formula, in the axes of Blender (x right, y to the back, z up). Python places things with it, Studio gets its numbers.
height(x, y) -> z    water(x, y) -> level or None    cover(x, y) -> name of the paint"""
import math

FLAT = -1.2                                                    # the ground floor of a house on the plain is z = 0
WATER = -4.4
SQUARE = 34.0


def curve(P, step=3.0):
    """a smooth line through the points, about every `step` studs"""
    out = []
    Q = [tuple(2 * a - b for a, b in zip(P[0], P[1]))] + list(P) + [tuple(2 * a - b for a, b in zip(P[-1], P[-2]))]
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        n = max(2, int(math.dist(b, c) / step))
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(2)))
    return out + [tuple(P[-1])]


STREAM = curve([(-560, -150), (-430, -60), (-310, -72), (-230, -96), (-130, -119), (-62, -110), (8, -112), (66, -124), (124, -108), (184, -74), (250, -60), (330, -84), (430, -40), (560, -90)], 5)
# (points, half width)
WAYS = {
    "main": (curve([(0, -26), (5, -46), (13, -68), (8, -86), (8, -112), (8, -137)]), 6.5),
    "farm": (curve([(8, -136), (0, -146), (-13, -151), (-25, -152)]), 4.6),
    "tower": (curve([(8, -136), (20, -147), (48, -151), (78, -146), (100, -153), (111, -170)]), 4.6),
    "mill": (curve([(8, -57), (-14, -52), (-38, -53), (-53, -65)]), 4.6),
    "sea": (curve([(-19, 21), (-33, 40), (-49, 52)]), 4.6),
    "north": (curve([(20, 20), (33, 41), (46, 60), (57, 76)]), 4.6),
    "honey": (curve([(42, 53), (64, 55), (88, 48), (100, 34), (105, 23)]), 4.6),
    "hall": (curve([(0, 26), (0, 50)]), 8.0),
    "inn": (curve([(-26, 0), (-44, 2)]), 9.0),
    "bakery": (curve([(26, 12), (45, 24)]), 6.0),
    "star": (curve([(18, -22), (36, -31)]), 5.0),
}
HILL = (104, -188, 12.0)                                        # middle and height over the plain
GRID = {}
PAVED = ("hall", "inn", "bakery", "star")                     # short ways from the square to a door
for name, (pts, w) in WAYS.items():
    for p in pts:
        GRID.setdefault((int(p[0] // 20), int(p[1] // 20)), []).append((p, w, name))


def ease(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def stream(x, y):
    """distance to the middle of the stream"""
    return min(math.hypot(x - a, y - b) for a, b in STREAM)


def way(x, y, only=None):
    """how far outside of the nearest street (negative = on it)"""
    best = 99.0
    i, j = int(x // 20), int(y // 20)
    for a in (i - 1, i, i + 1):
        for b in (j - 1, j, j + 1):
            for (px, py), w, n in GRID.get((a, b), ()):
                if only and n not in only:
                    continue
                best = min(best, math.hypot(x - px, y - py) - w)
    return best


def height(x, y, d=None):
    d = stream(x, y) if d is None else d
    r = math.hypot(x / 1.12, y + 45)
    far = ease(150, 235, r) * ease(38, 74, math.hypot(x - 77, y - 90))      # the garden of the rose house is level
    z = FLAT + far * (11 + 7 * math.sin(x / 31 + .6) * math.cos(y / 37) + 5 * math.sin((x + y) / 23)) + ease(215, 290, r) * 15
    z += ease(285, 430, r) * (46 + 26 * math.sin(x / 63 + 1) * math.cos(y / 71) + 14 * math.sin((x - 2 * y) / 47))     # green mountains round the valley
    z += HILL[2] * (1 - ease(23, 57, math.hypot(x - HILL[0], y - HILL[1])))
    if x * x + y * y < 28.2 ** 2:                              # the paving of the square lies in the ground
        z -= .5
    k = 1 - ease(7.5, 17 + 7 * far + 34 * ease(285, 400, r), d)
    return z * (1 - k) + -8.8 * k


def water(x, y, d=None):
    d = stream(x, y) if d is None else d
    return WATER if d < 19 else None


def cover(x, y, d=None):
    d = stream(x, y) if d is None else d
    z = height(x, y, d)
    if d < 17 and z < -2.2:
        return "bed" if z < -5 else "shore"
    w = way(x, y)
    wob = 1.2 * math.sin(x / 5.3 + 2 * math.sin(y / 7.1)) * math.cos(y / 4.7)
    if math.hypot(x, y) < SQUARE + wob or (math.hypot(x, y) < 60 and way(x, y, PAVED) + wob * .5 < 0):
        return "stone"
    if w + wob * .8 < 0 and d > 15:
        return "path"
    if w + wob < 2.2 and d > 15:
        return "worn"
    v = math.sin(x / 19 + 1.3) * math.cos(y / 23 - .4) + .5 * math.sin((x - y) / 11)
    return "meadow" if v > .35 else "grass"


PAINT = {"grass": ("Grass", "7CC24A"), "meadow": ("Grass", "92CE55"), "worn": ("Grass", "A9BC62"), "path": ("Ground", "D9BC86"), "stone": ("Pavement", "D8CCB8"),
         "shore": ("Ground", "D6C294"), "bed": ("Sand", "7CC9C2"), "under": ("Ground", "B79A6C")}


def under(cells, x, y, inset):
    """floor of the house that stands over this spot, or None. inset: this far away from its walls"""
    def inside(x, y):
        for a, b, turn, z in cells:
            if abs(x - a) + abs(y - b) < 15:
                c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                if abs((x - a) * c + (y - b) * s) <= 5.01 and abs((y - b) * c - (x - a) * s) <= 5.01:
                    return z
    z = inside(x, y)
    if z is not None and all(inside(x + inset * math.cos(k * math.pi / 4), y + inset * math.sin(k * math.pi / 4)) is not None for k in range(8)):
        return z
