"""a fox's head, about 1 wide across the cheeks, 1.55 high with its ears, nose to -Y. fox(C, at, k, tags...) puts it into any clay. Run alone to look at it."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sculpt import *

def fox(C, at, k, fur="fur", pale=None, eye="eye", nose="nose", inner=None, ruff=True, tuft=.05, seed=5, calm=False, tilt=0, kind=0.0, ears=1.0, snout=1.0):
    """kind 0 = fierce brow, 1 = friendly: the inner end of the brow goes up and the eye opens"""
    at = np.asarray(at, float); pale, inner = pale or fur, inner or pale or fur
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))                     # tilt: nose down
    R = lambda p: np.array((p[0], p[1] * ct - p[2] * st, p[1] * st + p[2] * ct)) if tilt else np.asarray(p, float)
    w = lambda *p: at + R(p) * k; d = lambda *p: R(p)
    B = lambda c, r, s=(1, 1, 1): ball(w(*c), r * k, s)
    def L(pts, r, kk=.03, n=12): return rope(np.array([w(*p) for p in curve(pts, n)]), [q * k for q in r], kk * k)
    # ---- masses
    C.add(B((0, .02, 0), .40, (1.0, .98, .84)), .10 * k, fur)
    C.add(B((.20, -.06, -.13), .235, (1.05, .95, .88)), .12 * k, pale)
    C.add(L([(0, -.22, .02), (0, -.46, -.075), (0, -.69, -.125)], [.165 * snout, .098 * snout, .062 * snout]), .07 * k, fur)           # bridge of the nose
    C.add(L([(.065, -.26, -.14), (.060, -.48, -.165), (.032, -.67, -.175)], [.150 * snout, .100 * snout, .062 * snout]), .035 * k, pale)   # upper lip
    C.add(L([(0, -.20, -.27), (0, -.42, -.272), (0, -.58, -.258)], [.12 * snout, .070 * snout, .042 * snout]), .03 * k, pale)           # lower jaw
    C.cut(L([(.0, -.76, -.228), (.065, -.64, -.232), (.125, -.44, -.226), (.215, -.27, -.165)], [.008, .013, .014, .007]), .010 * k, nose)
    C.add(B((0, -.735, -.118), .056, (1.25, .85, .85)), .010 * k, nose)
    C.cut([B((.032, -.782, -.125), .015, (1.3, 1, .8))], .006 * k, nose)
    # ---- brow, eye
    if calm:                                                                                   # asleep: a full lid, and the slit where the lashes meet
        C.add(B((.205, -.245, .030), .120, (1.25, .95, .72)), .09 * k, fur)
        C.add(B((.30, -.04, -.13), .215, (1.05, .95, .80)), .12 * k, pale)                       # broad cheeks
        lash = np.array([C.skin(w(x, .02, z), d(0, -1, 0), last=False)[0] for x, z in curve([(.085, 0, -.055), (.150, 0, -.072), (.225, 0, -.050), (.300, 0, .012), (.355, 0, .075)], 16)[:, [0, 2]]])
        C.cut(rope(lash, [.006 * k, .014 * k, .019 * k, .016 * k, .005 * k], 0), .005 * k, nose)
    else:
        C.cut(B((.190, -.335, .035), .092, (1.25, .9, .72)), .035 * k, nose)
        C.add(B((.172, -.262, .028), .096 * (1 + .06 * kind), (1.1, 1, .85 + .1 * kind)), 0, eye)
    if not calm:
        C.add(L([(.050, -.385 + .02 * kind, .035 + .055 * kind), (.130, -.372 + .02 * kind, .082 + .045 * kind), (.235, -.315, .112 + .008 * kind), (.35, -.19, .125 - .035 * kind)], [.022, .034 - .010 * kind, .034 - .010 * kind, .012]), .035 * k, fur)   # upper lid and brow
        C.add(L([(.09, -.385, -.018), (.175, -.350, -.046), (.285, -.265, -.014)], [.012, .020, .012]), .022 * k, pale)
    C.add(L([(.05, -.36, .08), (.085, -.22, .24), (.10, -.05, .36)], [.03, .05, .03]), .05 * k, fur)           # two soft ridges over the forehead
    # ---- ears
    a, o = unit(d(.30, .10, 1)), unit(d(.30, -1, .10))
    root = w(.235, .03, .20)
    C.add(leaf(root, a, o, .68 * k * ears, .215 * k, .105 * k, .02, wide=.30, tip=.80), .05 * k, fur)
    C.cut(leaf(root + a * .13 * k + o * .085 * k, a, o, .46 * k * ears, .135 * k, .085 * k, .02, wide=.30, tip=.85), .02 * k, inner)
    C.add([leaf(root + a * (.07 + .03 * i) * k + o * .035 * k + np.cross(o, a) * (i - 1) * .055 * k, unit(a + np.cross(o, a) * (i - 1) * .22), o, (.30, .36, .26)[i] * k, .05 * k, .035 * k, .06) for i in range(3)], .008 * k, pale)
    # ---- the ruff: locks laid over cheek, neck and crown, from behind to the front
    if ruff:
        back = lambda P: ((P - at) / k) @ np.array([R(e) for e in np.eye(3)]).T                  # places in the head's own measure
        def here(P, N):
            q = back(P); d = np.linalg.norm(q * (1, .9, 1.1), axis=1)
            return (q[:, 1] > -.12 - .25 * np.clip(.1 - q[:, 2], 0, .3)) & (q[:, 0] > .02) & (d < .56) & (q[:, 2] < .30) & ((np.hypot(q[:, 0] - .25, q[:, 2] - .30) > .26) | (q[:, 1] > .22)) & ((q[:, 2] < .16) | (q[:, 1] > .22))
        P, N = skin_points(C, .100 * k, here, seed)
        def flow(P):
            q = back(P); f = np.stack([.55 * np.sign(q[:, 0] + 1e-6) * np.clip(np.abs(q[:, 0]) * 2.6, .2, 1), np.full(len(q), .80), -.45 - .9 * np.clip(-q[:, 2], -.2, .5)], 1)
            return np.array([R(v) for v in f])
        light = lambda p: (back(p[None])[0][2] < -.10)
        for tag, side in ((fur, False), (pale, True)):
            j = np.array([light(p) == side for p in P], bool)
            if j.any():
                coat(C, P[j], N[j], flow, locks(.38 * k, .074 * k, tuft * k, lift=.30, curl=.10, wide=.38, tip=.9), tag, .008 * k, seed, lambda P: -back(P)[:, 1], .09)
        for i in range(4):                                                                     # between the ears
            C.add(leaf(w(.03 + .05 * i, -.16 + .03 * i, .29 - .010 * i * i), d(.12 * i, .8, .30), d(0, -.3, 1), .36 * k, .055 * k, tuft * .8 * k, .05), .010 * k, fur)
    return at

if __name__ == "__main__":
    S = Studio("FoxHead")
    C = S.clay((-.85, -1.1, -.8), (.85, .95, 1.15), .0095, mirror=True)
    fox(C, (0, 0, 0), 1.0)
    high = C.mesh(smooth=1); S.clay_sheet(high)
