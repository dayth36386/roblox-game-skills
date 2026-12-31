"""Anime treasure chest in three parts (box, lid, gold), so the lid can open: drawn lines, hard colour steps, gold inside.
The example to copy for cel style and for models made of several parts.
Blender -b --factory-startup -P chest.py -- OUT_FOLDER [draft]"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sculpt import *
S = Studio("Chest")
W, D, H = 1.5, .95, 1.05                                                                 # half width, half depth, height of the box
LOOK = {"wood": ("2A0F1E", "A8492A", "F0934A"), "iron": ("14122C", "4A4F86", "AFC3F2"), "gold": ("7A2E12", "F2A81E", "FFF3A0"), "dark": ("0A0612", "1A0E20", "2E1A34"), "silver": ("2E3358", "9FB0D8", "F4F8FF"), "ruby": ("7A0A34", "F0284E", "FFC4CC"), "jade": ("0A5A4A", "22D890", "D2FFE6")}
def planks(P):                                                                          # boards with a gap, a little wavy, each at its own depth
    s = P[:, 2] * 2.9 + .02 * np.sin(P[:, 0] * 5); f = s - np.floor(s); own = np.sin(np.floor(s) * 12.9) * .012
    return own - .05 * np.clip(1 - np.minimum(f, 1 - f) / .06, 0, 1) - .02 * np.clip(noise(P * (.35, 1, 1), 5, 2, 3) - .55, 0, 1) * 3
# ---------- the box
C = S.clay((-1.85, -1.35, -.12), (1.85, 1.25, 1.75), .0165, mirror=True)
C.add(box((0, 0, H / 2), (W, D, H / 2), .05), 0, "wood"); C.rough(planks, "wood")
C.cut(box((0, 0, H), (W - .16, D - .16, H - .22), .05), .01, "dark")
C.add([box((1.36, s * .82, H / 2), (.20, .20, H / 2 + .03), .06) for s in (-1, 1)], 0, "iron")
C.add([box((0, s * (D + .01), z), (W + .02, .045, .085), .02) for s in (-1, 1) for z in (.09, H - .09)] + [box((W + .01, 0, z), (.045, D, .085), .02) for z in (.09, H - .09)], .0, "iron")
C.add([ball((x, s * (D + .07), z), .045) for s in (-1, 1) for z in (.09, H - .09) for x in (.35, .72, 1.08)], .01, "gold")
C.cut(box((0, 0, H), (W - .18, D - .18, H - .22), .05), .01, "dark")
C.flat_bottom(0)
base = C.mesh("BaseHigh", smooth=1); S.name = "ChestBase"
S.clay_sheet(base); S.paint(base, C, LOOK, style="cel"); low1 = S.bake(base, tris=8000, name="ChestBase")

# ---------- the treasure: a part of its own and NOT mirrored. A mirrored heap with two gems looks back at you like a face
S.name = "ChestGold"; G = S.clay((-1.5, -1, .1), (1.5, 1, 1.65), .0145); rng = np.random.default_rng(8)
G.add(ball((.12, .05, .34), 1, (W - .22, D - .22, .50)), .02, "gold"); G.add(ball((-.55, .1, .42), .42, (1, .9, .95)), .12, "gold")
def top(x, y): i = int((x + 1.5) / G.step), int((y + 1) / G.step); full = np.nonzero(G.d[i[0], i[1]] < 0)[0]; return .1 + full.max() * G.step if len(full) else .3
for i in range(95):                                                                     # each coin lies on what is there already
    x, y = rng.uniform(-1.12, 1.12), rng.uniform(-.62, .62); r = rng.uniform(.10, .14)
    coin = lathe([(r * .55, -.012), (r * .78, -.012), (r * .80, -.024), (r, -.020), (r, .020), (r * .80, .024), (r * .78, .012), (r * .55, .012)])
    G.add(coin.turned("X", rng.uniform(-38, 38)).turned("Y", rng.uniform(-38, 38)).moved(V(x, y, top(x, y) + .012)), 0, "gold" if i % 9 else "silver")
def gem(c, r, turn): return plate([(r * math.cos(a), r * math.sin(a)) for a in np.arange(6) / 6 * TAU], r * .75, 2, r * .75, .02, round=.004).turned("X", turn).moved(V(*c))
for x, y, r, t, tag in ((.52, -.30, .19, 25, "ruby"), (-.30, -.42, .14, -30, "jade"), (-.86, .12, .15, 40, "ruby")): G.add(gem((x, y, top(x, y) + r * .35), r, t), 0, tag)
G.add(lathe([(.05, .0), (.16, .03), (.05, .08), (.04, .20), (.17, .30), (.21, .46), (.19, .46), (.14, .32), (0, .27)]).turned("X", 38).moved(V(.02, .12, top(.02, .12) - .06)), 0, "gold")
G.d = np.maximum(G.d, .30 - G.ax[2].reshape(1, 1, -1))
gold = G.mesh("GoldHigh", smooth=1); S.clay_sheet(gold); S.paint(gold, G, LOOK, style="cel", glow=("ruby", "jade")); low3 = S.bake(gold, tris=7000, name="ChestGold")

# ---------- the lid, sculpted closed; it turns round the back edge
L = S.clay((-1.85, -1.45, .80), (1.85, 1.25, 2.25), .0165, mirror=True)
L.add(Shape((-W, -D, H), (W, D, H + D), lambda X, Y, Z: np.maximum(np.maximum(np.sqrt(Y ** 2 + ((Z - H) * 1.12) ** 2) - D, np.abs(X) - W), H - Z)), 0, "wood")
def staves(P):
    s = np.arctan2(P[:, 2] - H, P[:, 1]) / math.pi * 7; f = s - np.floor(s)
    return np.sin(np.floor(s) * 7.7) * .012 - .05 * np.clip(1 - np.minimum(f, 1 - f) / .07, 0, 1)
L.rough(staves, "wood")
def hoop(x, w, up=.05): return Shape((x - w, -D - .1, H), (x + w, D + .1, H + D + .1), lambda X, Y, Z: np.maximum(np.maximum(np.sqrt(Y ** 2 + ((Z - H) * 1.12) ** 2) - D - up, np.abs(X - x) - w), H - Z))
L.add([hoop(1.36, .17), hoop(.0, .19, .06)], .012, "iron")
L.cut(Shape((-W, -D, H - .1), (W, D, H + D), lambda X, Y, Z: np.maximum(np.sqrt(Y ** 2 + ((Z - H) * 1.12) ** 2) - D + .16, np.abs(X) - W + .16)), .01, "dark")
L.add([ball((x, -(D + .055) * math.cos(a), H + (D + .055) / 1.12 * math.sin(a)), .045) for a in np.linspace(.18, math.pi - .18, 8) for x in (0, 1.36)], .01, "gold")
L.add(plate([(-.24, 1.46), (.24, 1.46), (.27, 1.12), (.17, .97), (-.17, .97), (-.27, 1.12)], .085, 1, .05, .05, at=-D - .10), .01, "gold")
L.cut([cone((0, -1.2, 1.27), (0, -.9, 1.27), .055, .055), box((0, -1.05, 1.18), (.026, .15, .085), .01)], .004, "dark")
lid = L.mesh("LidHigh", smooth=1); base.hide_render = True; S.name = "ChestLid"
S.clay_sheet(lid); S.paint(lid, L, LOOK, style="cel"); low2 = S.bake(lid, tris=6000, name="ChestLid")

S.name = "Chest"; S.check([low1, low2, low3]); S.sheet([low1, low2, low3])
# opened, to see that it turns well and that the gold shows
turn = Matrix.Translation((0, D, H)) @ Matrix.Rotation(math.radians(-68), 4, "X") @ Matrix.Translation((0, -D, -H))
low2.matrix_world = turn; bpy.context.view_layer.update(); S.sheet([low1, low2, low3], "_Chest_open.png")
if "open" not in sys.argv:                                                             # handed over closed; add the word open to keep it open
    low2.matrix_world = Matrix.Identity(4)
S.pack([low1, low2, low3])
