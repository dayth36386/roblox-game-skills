"""Bust of a horned dragon: flesh, horn, teeth, scales. The example to copy for creatures, heads and masks.
Blender -b --factory-startup -P dragon.py -- OUT_FOLDER [draft]"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sculpt import *
S = Studio("Dragon")
C = S.clay((-2.3, -2.9, -2.75), (2.3, 3.6, 3.1), .021, mirror=True)
rng = np.random.default_rng(4)

# 1. big masses: neck, skull, muzzle, jaw
C.add(rope(curve([(0, .55, .05), (0, 1.35, -.25), (0, 1.75, -1.2), (0, 1.55, -2.9)], 14), [.74, .80, .98, 1.22], .2), .2, "skin")
C.add(ball((0, .45, .30), .86, (1.0, 1.15, .86)), .30, "skin")
C.add(cone((0, -.1, .16), (0, -1.75, -.02), .60, .37), .35, "skin")
C.add(ball((.0, -1.92, .04), .36, (1.12, .85, .84)), .20, "skin")
C.add(ball((.62, .42, -.12), .46, (.70, 1.15, 1.0)), .25, "skin")                        # jaw muscle
C.add(rope(curve([(.50, .50, -.45), (.44, -.40, -1.00), (.29, -1.20, -1.42), (.06, -1.62, -1.50)], 12), [.27, .22, .19, .18], .1), .16, "skin")
C.add(cone((0, .35, -.80), (0, -1.40, -1.54), .36, .17, (2, 1.7)), .16, "skin")
C.add(horn((0, -1.62, -1.62), (0, -.5, -1), (0, .9, 0), .42, .13), .08, "horn")
# 2. the mouth is hollowed out between the jaws
C.cut(rope(curve([(0, .40, -.42), (0, -.6, -.72), (0, -1.9, -.90)], 10), [.26, .34, .36], .1), .08, "mouth")
C.add(rope(curve([(0, .25, -.66), (0, -.50, -.98), (0, -1.05, -1.12), (0, -1.55, -.86), (0, -1.78, -.92)], 14), [.22, .21, .16, .10, .03], .08, (2, 1.7)), .06, "tongue")
# 3. what gives it a character: brow, eye, nostril, lip
C.add(rope(curve([(.13, -1.35, .33), (.30, -.72, .56), (.60, -.18, .80), (.86, .45, .84)], 14), [.08, .17, .24, .12], .1), .08, "skin")
C.cut(ball((.61, -.36, .48), .23, (.9, 1.25, .8)), .06, "lid")
C.add(ball((.51, -.34, .46), .235), .0, "eye")
for i in range(4):                                                                       # the snarl
    y = -.72 - .27 * i; C.add(rope(curve([(.12, y - .10, .47 - .085 * i), (.34, y, .33 - .08 * i), (.47 - .04 * i, y + .12, .06 - .05 * i)], 8), [.03, .065, .03], .04), .05, "skin")
C.add(rope(curve([(.42, -.74, .40), (.70, -.42, .30), (.78, -.02, .42)], 10), [.03, .075, .03], .05), .05, "skin")
C.add(ball((.24, -1.98, .20), .16, (1, 1.2, .8)), .10, "skin"); C.cut(horn((.30, -2.20, .22), (-.35, .8, -.1), (0, 0, .6), .42, .10), .04, "mouth")
C.add(rope(curve([(.16, -2.10, -.22), (.36, -1.70, -.26), (.44, -.9, -.32), (.62, -.05, -.36)], 14), [.07, .09, .09, .05], .06), .06, "skin")
# 4. horns, teeth, spikes
def rings(root, way, bend, length, thick, n):
    s = horn(root, way, bend, length, thick, n); return s
C.add(rings((.46, .78, .82), (.42, .75, .60), (.05, 1.15, .10), 2.9, .33, 30), .09, "horn")
C.add(rings((.76, .72, .42), (.75, .75, .10), (-.1, .8, .5), 1.35, .19, 18), .07, "horn")
for y, z, l, t in ((.62, -.05, .95, .15), (.60, -.38, .75, .13), (.42, -.66, .52, .10)):
    C.add(horn((.78, y, z), (.70, .75, -.25), (0, .5, .35), l, t), .06, "horn")
spine = curve([(.34, .92), (.95, .78), (1.62, .30), (2.12, -.42), (2.42, -1.30), (2.58, -2.2)], 9)
for i, (y, z) in enumerate(spine):                                                       # a crest of blades, cut from an outline
    a = math.atan2(spine[min(i + 1, 8)][1] - spine[max(i - 1, 0)][1], spine[min(i + 1, 8)][0] - spine[max(i - 1, 0)][0]); l = (.55, .78, .92, .95, .90, .78, .64, .50, .36)[i]
    u, w = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a))); at = np.array((y, z)) - w * .10; l *= 1.35
    C.add(plate([at - u * .24, at + u * .24, at + u * .40 + w * l * .55, at + u * .62 + w * l, at + u * .10 + w * l * .62], .085, 0, .12, .012), .05, "horn")
C.add(horn((0, -1.62, .30), (0, -.15, 1), (0, .9, 0), .42, .12), .06, "horn")
lip = curve([(.13, -2.10, -.24), (.33, -1.75, -.28), (.40, -1.0, -.34), (.50, -.30, -.38)], 9)
for i, p in enumerate(lip):
    C.add(horn(p, (.05, -.05, -1), (-.1, .25, 0), (.34, .72, .36, .28, .42, .27, .23, .18, .14)[i], (.075, .125, .085, .07, .085, .065, .06, .05, .045)[i], 9), .02, "tooth")
low = curve([(.12, -1.60, -1.33), (.28, -1.22, -1.26), (.38, -.70, -1.04), (.45, -.22, -.80)], 8)
for i, p in enumerate(low):
    C.add(horn(p, (.10, -.12, 1), (-.1, .2, 0), (.30, .60, .32, .26, .32, .22, .18, .14)[i], (.065, .11, .075, .065, .075, .06, .05, .045)[i], 9), .02, "tooth")
# 5. throat plates, then scales over the skin that is left
throat = lambda q: Shape((-.5, -.3, -2.9), (.5, 1.6, -.75), lambda X, Y, Z: np.maximum(np.abs(X) - .42 - .10 * np.clip(-Z - 1, 0, 2), Y - 1.15))
C.colour(throat(0), "belly")
def bands(P):
    s = P[:, 2] * 4.6 + P[:, 1] * 1.4 + 1.2 * P[:, 0] ** 2; f = s - np.floor(s)
    return .050 * (np.clip(f / .80, 0, 1) ** .7 - np.clip((f - .84) / .10, 0, 1)) - .01
C.rough(bands, "belly")
def scales(P):
    front = np.clip((-P[:, 1] - .2) / 1.4, 0, 1)                                         # finer towards the nose
    out = 0
    for big, w in ((4.6, 1 - front), (7.5, front)):
        d, edge, who = cells(P, big, 3, (1, .75, 1)); tilt = (who % 7) / 7
        out = out + w * (.062 + .025 * tilt) * np.clip(edge * 2.6, 0, 1) ** .6 * (4.6 / big)
    return out - .02
C.rough(scales, "skin")
C.rough(lambda P: .034 * np.abs(np.sin((P[:, 1] * .8 + P[:, 2] * .55 + P[:, 0] * .35 + .10 * noise(P, 2)) * 15)) ** .5 * (np.abs(P[:, 0]) > .3) - .012 * noise(P, 9), "horn")
C.flat_bottom(-2.5)

high = C.mesh(smooth=1)
S.clay_sheet(high)
def details(M, c):
    P = points(high); e = np.array((.51, -.34, .46)); q = P.copy(); q[:, 0] = np.abs(q[:, 0]); q = q - e; look = unit((.80, -.60, .06)); q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6)
    side = unit(np.cross(look, (0, 0, 1))); up = np.cross(side, look); a, b, f = q @ side, q @ up, q @ look; eye = C.share(P, "eye")
    mask(high, "slit", eye * (f > 0) * np.clip((1 - np.hypot(a / .13, b / .62)) * 6, 0, 1)); mask(high, "rim", eye * np.clip((np.hypot(a, b) - .62) * 5, 0, 1))
    mask(high, "tip", np.clip((np.linalg.norm(q * 0 + P - (0, .8, .7), axis=1) - 1.5) / 1.6, 0, 1)); mask(high, "nose", np.clip((-P[:, 1] - .4) / 1.8, 0, 1) * np.clip((P[:, 2] + .3) * 3, 0, 1))
    c = M.over(c, "0A2C33", M.mul(M.mask("t_skin"), M.mask("nose"), .45)); c = M.over(c, "3A1D12", M.mul(M.mask("t_horn"), M.mask("tip"), .75))
    c = M.over(c, "C23A06", M.mask("rim")); return M.over(c, "120402", M.mask("slit"))
S.paint(high, C, {"skin": ("04161C", "125660", "74D2B4"), "belly": ("4A2A18", "C08A4A", "F6DDA0"), "horn": ("2A1A14", "8C6A48", "EBD7A8"), "tooth": ("6A4E38", "E2D2AE", "FFFBEA"),
                  "mouth": ("14040A", "4A0F1C", "8E2A34"), "tongue": ("4A0C1A", "B03A48", "F08A84"), "lid": ("04090C", "0A2228", "1E5058"), "eye": ("E05A08", "FFB01E", "FFF2A0")}, glow=("eye",), extra=details)
low = S.bake(high, tris=14000, size=1024)
S.check(low); S.sheet(low); S.pack([low])
