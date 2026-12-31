"""War axe with glowing runes: clean edges, metal, leather. The example to copy for weapons, tools and props.
Blender -b --factory-startup -P axe.py -- OUT_FOLDER [draft]"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sculpt import *
S = Studio("Axe")
C = S.clay((-1.45, -.40, -2.75), (2.10, .40, 2.45), .0105)
Z0 = 1.25                                                                               # middle of the head

# 1. outline first: the blade must be readable as a black shape
def arc(a, b, c, n=12): return [tuple(p) for p in curve([(*a, 0), (*b, 0), (*c, 0)], n)[:, :2]]
blade = arc((.20, 1.62), (.72, 1.78), (1.22, 2.30)) + arc((1.22, 2.30), (1.88, 1.22), (1.02, -.12), 26)[1:] + arc((1.02, -.12), (.72, .62), (.20, .90))[1:]
C.add(plate(blade, .15, axis=1, bevel=.62, edge=.004, round=.004), 0, "steel")
spike = arc((-.15, 1.58), (-.62, 1.52), (-1.32, 1.00), 14) + arc((-1.32, 1.00), (-.62, 1.10), (-.15, .92), 14)[1:]
C.add(plate(spike, .13, axis=1, bevel=.20, edge=.004, round=.004), 0, "steel")
C.cut(plate(arc((.42, 1.50), (.80, 1.48), (.98, 1.66), 8) + arc((.98, 1.66), (.94, 1.25), (.98, .80), 8)[1:] + arc((.98, .80), (.76, 1.04), (.42, 1.04), 8)[1:], .4), .012, "groove")  # window
# 2. the block that holds it, and the shaft
C.add(box((0, 0, Z0), (.27, .21, .46), .05), .01, "gold")
C.add([box((0, 0, Z0 + s * .47), (.31, .25, .055), .025) for s in (-1, 1)], 0, "gold")
C.add(plate([(.24, .86), (.60, 1.02), (.70, 1.27), (.60, 1.52), (.24, 1.68)], .185, 1, .06, .15), .01, "gold")
C.add(lathe([(.105, -2.30), (.115, -1.6), (.100, -.4), (.115, .6), (.12, 1.9), (.06, 2.02)]), 0, "wood")
C.add(lathe([(.12, 1.72), (.19, 1.76), (.19, 1.82), (.10, 1.90), (.12, 1.98), (.0, 2.36)]), .01, "gold")
a = np.linspace(0, 13 * TAU, 260); z = np.linspace(-1.72, -.42, 260)
C.add(rope(np.stack([np.cos(a) * .105, np.sin(a) * .105, z], 1), [.052], .01), .012, "leather")
for z, r in ((-1.80, .165), (-.34, .165), (.55, .17)):
    C.add(lathe([(r - .03, z - .07), (r, z - .045), (r, z + .045), (r - .03, z + .07)]), .0, "gold")
C.add(lathe([(.10, -2.05), (.20, -2.12), (.24, -2.24), (.16, -2.34), (.08, -2.38), (.0, -2.62)]), .01, "gold")
# 3. details that catch the light: a line along the blade, a fuller, rivets, gems
C.add([ball((0, s * .20, Z0), .115, (1, .62, 1.45)) for s in (-1, 1)], 0, "gem")
C.add([plate([(x * f, Z0 + z * f) for f in (1,) for x, z in ((0, .30), (.19, 0), (0, -.30), (-.19, 0))], .028, 1, .03, .01, at=s * .215).minus(plate([(x, Z0 + z) for x, z in ((0, .205), (.128, 0), (0, -.205), (-.128, 0))], .5, 1)) for s in (-1, 1)], .008, "gold")
C.cut([box((x, s * .222, Z0), (.010, .02, .30), .004) for s in (-1, 1) for x in (-.225, .225)], .004, "seam")
C.add([ball((x, s * .205, Z0 + z), .034, (1, .6, 1)) for s in (-1, 1) for x in (-.18, .18) for z in (-.34, .34)], .005, "gold")
def lines(P):
    d = outline(np.array(blade), P[:, 0], P[:, 2]); groove = np.clip(1 - np.abs(d + .30) / .020, 0, 1) * (P[:, 0] > .78)
    chips = np.clip(noise(P * (1, .2, 1), 9, 2, 5) - .66, 0, 1) * np.clip(1 + d / .10, 0, 1) * (P[:, 0] > .5)
    return -.030 * groove - .22 * chips - .006 * noise(P * (1, 1, .35), 16, 2, 2)
C.rough(lines, "steel")
for marks, at in ((((0, -1, 0, 1), (0, 1, .7, .4), (0, .2, .7, -.4)), (1.20, 1.66)), (((-.5, -1, 0, 1), (.5, -1, 0, 1), (-.3, -.1, .3, -.1)), (1.27, 1.22)), (((0, -1, 0, 1), (-.6, .4, .6, -.3)), (1.16, .76))):
    for a, b, c, d in marks:                                                              # each stroke is a thin cut-out on both faces
        p, q = np.array(at) + np.array((a, b)) * .15, np.array(at) + np.array((c, d)) * .155; w = unit((-(q - p)[1], (q - p)[0])) * .026
        C.cut([plate([p - w, q - w, q + w, p + w], .10, 1, at=side * .19) for side in (-1, 1)], .004, "rune")

high = C.mesh(smooth=1)
S.clay_sheet(high)
def grainy(M, c):
    P = points(high); d = outline(np.array(blade), P[:, 0], P[:, 2]); mask(high, "sharp", C.share(P, "steel") * np.clip(1 + d / .085, 0, 1) * (P[:, 0] > .7))
    streak = M.noise(3, (1.2, 1, 9)); c = M.over(c, "E9F3FA", M.mul(M.step(M.mask("sharp"), .35, .12), .85))
    c = M.over(c, "1C0F08", M.mul(M.mask("t_wood"), M.step(M.noise(5, (8, 8, .7)), .56, .06), .6))
    return M.over(c, "0B1420", M.mul(M.mask("t_steel"), M.step(streak, .60, .10), M.no(M.mask("sharp")), .28))
S.paint(high, C, {"steel": ("0E1420", "4C6078", "D2E2EE"), "gold": ("3E1C06", "B4731A", "FFE28C"), "wood": ("1C0E08", "5A3420", "9C6A42"), "leather": ("1A0A0A", "5E2420", "A8564A"),
                  "gem": ("0A3FA8", "28B4FF", "DDFBFF"), "rune": ("128CF0", "4FD0FF", "E8FDFF"), "seam": ("140A04", "3A2008", "6A4012"), "groove": ("0A0E16", "1E2836", "44566A")}, glow=("gem", "rune"), key=(-.45, .55, .75), extra=grainy)
low = S.bake(high, tris=6000, size=1024, mirror="Y")
S.check(low); S.sheet(low); S.pack([low])
