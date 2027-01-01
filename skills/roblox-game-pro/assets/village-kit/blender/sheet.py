"""sheet.py : the one picture sheet that every piece of the kit shares. Five strips that repeat from left to right:
plaster, wood (the grain runs along the strip), hewn stone, cloth, metal. Writes out/Sheet.kit (C shade and stains over the plain colour,
N slopes, R roughness, M metal) and out/paint/Sheet.png for looking at pieces in Blender. Runs on Blender's Python."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kitio, relief as RL
from paint import blur, cloud, sm, write_png
from strips import STRIPS, SIZE
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")


def hewn(n=512):
    """the face of a cut stone: soft dents, a few chips"""
    a = cloud(n, n, 64, 5) * .5 + cloud(n, n, 24, 6) * .34 + cloud(n, n, 9, 7) * .10
    chip = sm(1.9, 2.7, cloud(n, n, 13, 8))
    h = a - chip * .8
    q = RL.Layer((n, n))
    q.coat((84, 74, 104), np.clip(-a * .16, 0, .22)).coat((255, 252, 240), np.clip(a * .14, 0, .20))
    q.coat((206, 160, 104), .20 * sm(.3, 1.8, cloud(n, n, 110, 9))).coat((120, 128, 176), .12 * sm(.3, 1.8, cloud(n, n, 90, 10)))
    q.coat((92, 78, 100), .22 * chip).coat((70, 60, 90), .30 * RL.cracks(n, 12, n / 6, .012, .9))
    return h, 2.3, .82 + .05 * cloud(n, n, 30, 3), None, q


def surface(name):
    if name == "Stone":
        return hewn()
    h, deep, rough, metal = RL.MADE[name](OUT)
    return h, deep, rough, metal, RL.LAYER[name](OUT)


C, N = np.zeros((SIZE, SIZE, 4)), np.zeros((SIZE, SIZE, 3))
R, M = np.ones((SIZE, SIZE)), np.zeros((SIZE, SIZE))
for name, (src, top, rows, studs, turn) in STRIPS.items():
    h, deep, rough, metal, q = surface(src)
    col = np.dstack([np.clip(q.c, 0, 1), np.clip(q.a, 0, 1)])
    if name == "Wood":                                                    # the grain is a drawing on the timber, not a hole in it
        col[..., 3] *= .82
    if turn:
        h, rough, col = np.rot90(h), np.rot90(rough), np.rot90(col)
        metal = None if metal is None else np.rot90(metal)
    k = SIZE // h.shape[1]
    wide = lambda a: np.concatenate([a] * k, 1)[:rows]
    C[top:top + rows], N[top:top + rows] = wide(col), wide(RL.slopes(h, deep))
    R[top:top + rows] = wide(np.clip(rough, .05, 1))
    M[top:top + rows] = 0 if metal is None else wide(metal)
three = lambda a: np.repeat(a[..., None], 3, 2)
kitio.write(OUT + "/Sheet.kit", "Sheet", [], textures=[("C_Sheet", C), ("N_Sheet", N), ("R_Sheet", three(R)), ("M_Sheet", three(M))], wear=True, over=True)
grey = C[..., :3] * C[..., 3:] + .74 * (1 - C[..., 3:])                    # Blender: a picture that multiplies the colour of the points
write_png(OUT + "/paint/Sheet.png", (np.clip(grey / .74 * .80, 0, 1) * 255 + .5).astype(np.uint8))
write_png(OUT + "/paint/SheetN.png", (N * 255 + .5).astype(np.uint8))
# bark for the trees, the same way
h, deep, rough, metal = RL.MADE["Elderbark"](OUT) if os.path.exists(OUT + "/paint/Elderbark_h.png") else (None,) * 4
if h is not None:
    q = RL.LAYER["Elderbark"](OUT)
    kitio.write(OUT + "/Elderbark.kit", "Elderbark", [], textures=[("C_Elderbark", np.dstack([np.clip(q.c, 0, 1), np.clip(q.a, 0, 1)])), ("N_Elderbark", RL.slopes(h, deep)),
                ("R_Elderbark", three(np.clip(rough, .05, 1))), ("M_Elderbark", three(np.zeros(h.shape)))], wear=True, over=True)
print("sheet done", C[..., 3].mean())
