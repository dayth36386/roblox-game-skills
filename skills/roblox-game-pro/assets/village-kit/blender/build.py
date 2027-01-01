"""Houses and props: crisp shapes with painted point colours, split by Roblox material (no picture to store).
Blender axes: the front looks at -Y, +X is on the right when you stand in front of it, +Z is up, one unit is one stud."""
import math
import os
import sys
from contextlib import contextmanager, nullcontext

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.expanduser("~/.claude/skills/roblox-sculpt-pro/scripts")]
import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from sculpt import curve, noise, say, unit
import kitio

KITS = os.path.join(os.path.dirname(HERE), "out")
TAU = math.tau
rad = math.radians
# tag: Roblox material, colour (and the paint group)
TAGS = dict(
    paneair=("SmoothPlastic", "FFFFFF", "Air"), panelook=("SmoothPlastic", "FFFFFF", "Look"), jamb=("SmoothPlastic", "E9DCC4"),
    plaster=("SmoothPlastic", "F3E4C6"), plaster2=("SmoothPlastic", "EBD3A8"), rose=("SmoothPlastic", "EFC9A8"), mint=("SmoothPlastic", "D9E2C4"), sky=("SmoothPlastic", "CFDDE2"),
    beam=("SmoothPlastic", "B0763C"), beam2=("SmoothPlastic", "93602F"), plank=("SmoothPlastic", "A56E3C"), dark=("SmoothPlastic", "6B462A"), pale=("SmoothPlastic", "D8AE74"), grey=("SmoothPlastic", "9A8D7C"), bark=("SmoothPlastic", "7E5A3C"),
    roof=("SmoothPlastic", "DB5F36"), roof2=("SmoothPlastic", "C94F2D"), roof3=("SmoothPlastic", "E87848"), blueroof=("SmoothPlastic", "3F5F96"), blueroof2=("SmoothPlastic", "35517F"), blueroof3=("SmoothPlastic", "5376AE"), thatch=("SmoothPlastic", "D9B25C"),
    stone=("SmoothPlastic", "A3A09C"), stone2=("SmoothPlastic", "8D8C90"), stone3=("SmoothPlastic", "B8B1A4"), mortar=("SmoothPlastic", "6E6A68"), pave=("SmoothPlastic", "BDB4A4"), moss=("SmoothPlastic", "7FA243"),
    iron=("SmoothPlastic", "4A4D55"), steel=("SmoothPlastic", "B9C0C6"), gold=("SmoothPlastic", "E0A63A"),
    navy=("SmoothPlastic", "28407C"), cream=("SmoothPlastic", "F6E8CC"), orange=("SmoothPlastic", "E9803A"), red=("SmoothPlastic", "C1432F"), canvas=("SmoothPlastic", "E8D2A2"), canvas2=("SmoothPlastic", "CDAE78"), rope=("SmoothPlastic", "C8A468"), sack=("SmoothPlastic", "CDAA74"), hay=("SmoothPlastic", "E3BC55"), teal=("SmoothPlastic", "3B8C86"), plum=("SmoothPlastic", "7C4470"),
    leaf=("SmoothPlastic", "6DA63C"), leaf2=("SmoothPlastic", "8CC24C"), leaf3=("SmoothPlastic", "4C8434"), pink=("SmoothPlastic", "E888B4"), violet=("SmoothPlastic", "A888E0"), white=("SmoothPlastic", "FFF8EC"), yellow=("SmoothPlastic", "F8CC4A"),
    lit=("Neon", "F2A93C"), fire=("Neon", "FF7A1E"), ember=("Neon", "D8400E"), glow=("Neon", "FFFFFF", "Lamp"), blueglow=("Neon", "5CC8FF"),
    wall=("SmoothPlastic", "FFFAF0", "Wall"), wall2=("SmoothPlastic", "F4EEE2", "Wall"), tileA=("SmoothPlastic", "FFFFFF", "Roof"), tileB=("SmoothPlastic", "E9E2DE", "Roof"), tileC=("SmoothPlastic", "FFF6EE", "Roof"),
    pane=("SmoothPlastic", "FFFFFF", "Pane"), panein=("Neon", "FFFFFF", "Day"), marble=("SmoothPlastic", "F2ECE0"), marble2=("SmoothPlastic", "DCD4C6"), marble3=("SmoothPlastic", "FFF9EE"), purple=("SmoothPlastic", "6A4A9E"), purple2=("SmoothPlastic", "583C88"), purple3=("SmoothPlastic", "8160B4"), sage=("SmoothPlastic", "7C9A5E"),
    tan=("SmoothPlastic", "B88A5A"), hide=("SmoothPlastic", "8A6242"), wool=("SmoothPlastic", "F4EEE2"), rust=("SmoothPlastic", "8A5A3C"), brass=("SmoothPlastic", "C99A3E"), clay=("SmoothPlastic", "C8764A"), clay2=("SmoothPlastic", "A85C38"), jam=("SmoothPlastic", "B8324A"), crust=("SmoothPlastic", "B8763A"), greens=("SmoothPlastic", "8CBF4A"), fish=("SmoothPlastic", "8FB4C4"),
    paper=("SmoothPlastic", "F6E9C8"), water=("Glass", "4CA8C8"), glass=("Glass", "A8DCE8"), apple=("SmoothPlastic", "D43A28"), pear=("SmoothPlastic", "A8C43A"), grape=("SmoothPlastic", "6C4096"), carrot=("SmoothPlastic", "EC8428"), bread=("SmoothPlastic", "D89A4C"), cheese=("SmoothPlastic", "F4C84A"), soil=("SmoothPlastic", "7C5838"), coal=("SmoothPlastic", "2C2826"),
    # large painted faces: the picture carries the stones, tiles and boards
    block=("SmoothPlastic", "FFF7EA"), block2=("SmoothPlastic", "EFE4D2"), block3=("SmoothPlastic", "DDD0C4"), brick=("SmoothPlastic", "F6EBDA"), brick2=("SmoothPlastic", "E2D2C0"),
    shingle=("SmoothPlastic", "FFFFFF", "Roof"), shinglefix=("SmoothPlastic", "E8713C"), shingleblue=("SmoothPlastic", "4A78D0"), shingleteal=("SmoothPlastic", "3FA9A4"),
    boards=("SmoothPlastic", "C08850"), boards2=("SmoothPlastic", "9C6638"), boardsx=("SmoothPlastic", "C08850"), boardsx2=("SmoothPlastic", "9C6638"), floorwood=("SmoothPlastic", "C9935C"),
    slabs=("SmoothPlastic", "FFF4E2"), slabs2=("SmoothPlastic", "EADFD0"), slabsblue=("SmoothPlastic", "8FB4E6"), slabsgold=("SmoothPlastic", "F2C868"), cobble=("SmoothPlastic", "E9DCC8"),
    trim=("SmoothPlastic", "FFFBF2"), trim2=("SmoothPlastic", "EDE4D8"), trimblue=("SmoothPlastic", "5E8FDC"), trimgold=("SmoothPlastic", "EBAE3E"), goldtrim=("SmoothPlastic", "E0AD3E"), roughrock=("SmoothPlastic", "B9AFA8"), roughrock2=("SmoothPlastic", "9C949C"),
    foliage=("SmoothPlastic", "7CC04A"), foliage2=("SmoothPlastic", "9AD458"), foliage3=("SmoothPlastic", "55A048"), blossom=("SmoothPlastic", "F8B4D0"), blossom2=("SmoothPlastic", "FFD0E2"), barkp=("SmoothPlastic", "9A7050"),
    bloompink=("SmoothPlastic", "F58DBB"), bloomrose=("SmoothPlastic", "FF7FA0"), bloomwhite=("SmoothPlastic", "FFFDF6"), bloomblue=("SmoothPlastic", "8CA8F8"), bloomviolet=("SmoothPlastic", "B493EE"), bloomyellow=("SmoothPlastic", "FFD75A"),
    ashlar=("SmoothPlastic", "FFF6E8"), ashlar2=("SmoothPlastic", "F1E6D6"), wood=("SmoothPlastic", "A9683A"), wood2=("SmoothPlastic", "7F4C2C"), woodpale=("SmoothPlastic", "D9A870"), green=("SmoothPlastic", "4E9A5A"), azure=("SmoothPlastic", "5CA4DC"),
    shoplit=("SmoothPlastic", "FFDDA0"), darkstone=("SmoothPlastic", "5A5470"), fallwater=("SmoothPlastic", "9FE4F4"), irondark=("SmoothPlastic", "3A3A48"), crystal=("Neon", "7CD6FF"), crystal2=("Neon", "4FB4F8"), crystal3=("Neon", "B8F0FF"), goldglow=("Neon", "FFD978"), greenlight=("Neon", "8CF25A"), goldleaf=("SmoothPlastic", "FFC93C"), waterblue=("SmoothPlastic", "5CC4EA"), plasterblue=("SmoothPlastic", "A9CCF4"), leafgold=("SmoothPlastic", "F8C84C"), leafgold2=("SmoothPlastic", "FFDD78"),
    pnavy=("SmoothPlastic", "3A5AA6"), pgreen=("SmoothPlastic", "3F8F66"), pred=("SmoothPlastic", "CC4C50"), pmint=("SmoothPlastic", "93D9BC"), pwhite=("SmoothPlastic", "FFFDF6"), pviolet=("SmoothPlastic", "8F68CE"), pteal=("SmoothPlastic", "42A6A6"), pblue=("SmoothPlastic", "74AAE6"), prose=("SmoothPlastic", "F29AB4"),
    phoney=("SmoothPlastic", "D9A468"), phoney2=("SmoothPlastic", "AE764A"), poak=("SmoothPlastic", "93603C"), poak2=("SmoothPlastic", "74492F"), pplum=("SmoothPlastic", "5E4288"), pbutter=("SmoothPlastic", "FFE39A"), pcoral=("SmoothPlastic", "F58F78"),
    violwall=("SmoothPlastic", "B9A0EA"), mintwall=("SmoothPlastic", "CDEFD9"), butterwall=("SmoothPlastic", "FFEAB0"), rosewall=("SmoothPlastic", "FBCBD4"), skywall=("SmoothPlastic", "B4D6FA"), coralwall=("SmoothPlastic", "FBB09A"), sagewall=("SmoothPlastic", "D6EBC0"), creamwall=("SmoothPlastic", "FFF4DE"),
    greystone=("SmoothPlastic", "D3D3E0"), greystone2=("SmoothPlastic", "BDBCD0"), redbrick=("SmoothPlastic", "F09A7C"), redbrick2=("SmoothPlastic", "D97C62"), terra=("SmoothPlastic", "E8A07A"), copper=("SmoothPlastic", "F0A070"), patina=("SmoothPlastic", "7FD6BC"),
    shingleviolet=("SmoothPlastic", "9A6CDC"), shinglegreen=("SmoothPlastic", "4FC08E"), shinglegrey=("SmoothPlastic", "8E96C4"), signs=("SmoothPlastic", "FFFFFF"), deco=("SmoothPlastic", "FFFFFF"), spines=("SmoothPlastic", "FFFFFF"),
    windowp=("SmoothPlastic", "9CCBEE", "Pane"), windowr=("SmoothPlastic", "FFFFFF", "Pane"), signs2=("SmoothPlastic", "FFFFFF"), runner=("SmoothPlastic", "FFFFFF"), rug=("SmoothPlastic", "FFFFFF"), velvet=("SmoothPlastic", "C23A48"), velvetblue=("SmoothPlastic", "3A62B4"))
# tag: the picture painted on it (blender/paint.py), how many studs one picture covers, turned a quarter or not
PAINT = {}
for _names, _pic, _size in (
        ("plaster plaster2 rose mint sky wall wall2 paper", "Plaster", 18), ("beam beam2 plank dark pale grey", "Grain", 6), ("bark barkp", "Bark", 9),
        ("stone stone2 stone3 pave marble2", "Plaster", 9), ("marble marble3 trim trim2 trimblue", "Marble", 20), ("iron steel irondark", "Steel", 5), ("gold brass rust trimgold", "Metal", 5),
        ("navy cream orange red canvas canvas2 rope sack teal plum tan hide wool velvet velvetblue", "Cloth", 5), ("block block2 block3", "Block", 22), ("brick brick2", "Brick", 13),
        ("shingle shinglefix shingleblue shingleteal", "Tile", 13), ("boards boards2 floorwood", "Plank", 9), ("boardsx boardsx2", "Plank", 9), ("slabs slabs2 slabsblue slabsgold", "Slabs", 26), ("cobble", "Cobble", 15),
        ("bloompink bloomrose bloomwhite bloomblue bloomviolet bloomyellow", "Leaf", 5), ("ashlar ashlar2", "Block", 15), ("wood wood2 woodpale", "Grain", 6), ("green azure", "Cloth", 5), ("darkstone", "Block", 22),
        ("roughrock roughrock2", "Rock", 26), ("foliage foliage2 foliage3 blossom blossom2", "Leaf", 9), ("leafgold leafgold2", "Leaf", 9), ("plasterblue", "Plaster", 18), ("windowp", "Glass", 1), ("windowr", "Windows", 1), ("signs2", "Signs2", 1), ("runner", "Runner", 1), ("rug", "Rug", 1), ("signs", "Signs", 1), ("deco", "Deco", 1), ("spines", "Spines", 1),
        ("phoney phoney2 poak poak2", "Grain", 6), ("pnavy pgreen pred pmint pwhite pviolet pteal pblue prose pplum pbutter pcoral", "Lacquer", 7), ("violwall mintwall butterwall rosewall skywall coralwall sagewall creamwall", "Plaster", 18),
        ("greystone greystone2", "Block", 24), ("redbrick redbrick2 terra", "Brick", 13), ("copper patina", "Metal", 6), ("shingleviolet shinglegreen shinglegrey", "Tile", 13)):
    for _n in _names.split():
        PAINT[_n] = (_pic, _size, _n.startswith("boardsx"))
HARD = set("ruby saph emer amet topaz diam crystal crystal2 crystal3 coal darkstone roughrock roughrock2 stone stone2 stone3 rock rock2 slate greystone greystone2 ashlar ashlar2 block block2 block3 ore mirror iron irondark steel steel2".split())   # lumps of these keep their edges
BRIGHT = .88        # the middle grey of a picture shows this much of the colour under it


OWNPIC = ("Runner", "Rug", "Signs", "Signs2", "Deco", "Spines", "Windows", "Lifebark", "Elderbark", "Liftcol", "Liftband", "Stairside", "Notices", "Lifewin", "Lifewin2", "Forgeplate", "Forgeband", "Icecarve", "Iceshaft", "Icevault", "Icebanner", "Meltpool", "Meltflow", "Lavabed", "Icedoor", "Icerose", "Icerunner", "Fortbanner", "Forgebanner", "Fortrose", "Fortrunner")      # pictures with their own colours
# default colours of the paint groups: the game may colour every house differently
BARE = {"st1", "st2", "st3", "st4", "st5", "windowp", "windowr", "paneair", "panelook"}
WALLS = ("plaster", "plaster2", "wall", "wall2", "sky", "mint", "rose", "marble", "marble2", "ashlar", "ashlar2", "block", "block2", "block3", "brick", "brick2", "boards", "slabs", "slabs2", "shoplit", "cobble", "shingle", "shinglefix", "shingleblue", "shingleteal", "shingleviolet", "shinglegreen", "shinglegrey", "violwall", "mintwall", "butterwall", "rosewall", "skywall", "coralwall", "sagewall", "creamwall", "greystone", "greystone2", "redbrick", "redbrick2", "terra")
GROUPS = dict(Air="BFE0EE", Look="6F93AE", Room="FFFFFF", Wall="FFF3E2", Roof="EC7440", Pane="86A9B8", Day="FFF6DC", Lamp="FFC85A")
WHO = {} if os.environ.get("WHO") else None      # who made how many triangles
HUE = False         # rooms keep the hue of light colours exactly
BLIND = {"SkyShip", "Ship"}      # their panes stay as they are
LITE = False        # True while the light version for the distance is made: the same shape with far fewer faces


def lite(on):
    global LITE
    LITE = on


def roomview(P, F, M):
    """what one sees behind the glass of a window: one of the eight painted rooms (4 x 2 tall ones), always the same for the same window, near and far.
    A window that is wider than the picture shows its middle, a little squeezed"""
    x0, x1, z0, z1 = P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max()
    w, h = max(x1 - x0, 1e-3), max(z1 - z0, 1e-3)
    t = M[:3, 3]
    who = sum(int(round(v)) * k for v, k in zip((t[0], t[1], t[2], (x0 + x1), (z0 + z1)), (7, 13, 5, 11, 3)))
    who = (who * 2654435761 >> 7) % 8
    a = w / h
    du, dv = min(1.0, a / .5 * 1.15), min(1.0, .5 / a * 1.3)
    c, r = who % 4, who // 4
    u = lambda x: (c + .5 + ((x - x0) / w - .5) * du * .97) / 4
    v = lambda z: (1 - r + (1 - dv) * .30 + .008 + (z - z0) / h * dv * .984) / 2
    return [[(u(P[i][0]), v(P[i][2])) for i in f] for f in F]


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def _box_faces():
    """the faces of a box with all its edges cut: 6 sides, 12 edges, 8 corners"""
    F, at = [], lambda s, a: ((s[0] > 0) * 4 + (s[1] > 0) * 2 + (s[2] > 0)) * 3 + a
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for q in (-1, 1):
            ring = []
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]
                s[a], s[b], s[c] = q, x, y
                ring.append(at(s, a))
            F.append(tuple(ring if q > 0 else ring[::-1]))
        for x in (-1, 1):                                                                    # the edge that runs along a
            for y in (-1, 1):
                s, t = [0, 0, 0], [0, 0, 0]
                s[a], s[b], s[c] = -1, x, y
                t[a], t[b], t[c] = 1, x, y
                f = (at(s, b), at(t, b), at(t, c), at(s, c))
                F.append(f if x * y < 0 else f[::-1])
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                f = tuple(at((x, y, z), a) for a in range(3))
                F.append(f if x * y * z > 0 else f[::-1])
    return F


BOX = _box_faces()


# the first models had Roblox's own materials and earthy colours. They are painted now like everything else: brighter, and with a picture
NEWCOLOUR = dict(beam="CB9258", beam2="AC7844", plank="C68E56", dark="8C6040", pale="E8C48C", grey="C4B8A8", bark="A27A56", stone="DCD4C8", stone2="C6BEB8", stone3="ECE3D6", mortar="AEA49C", pave="E2D8C6", moss="8CC04E", iron="5C6070",
                 oak1="7CC24A", oak2="A4DC5A", oak3="58A646", birch1="C6DC52", birch2="E8F07C", birch3="9CC248", pine1="4CA868", pine2="76C882", pine3="38845C", trunk="A87A54", trunk2="8E6446", rock="C2BAB4", rock2="A8A0A2", rock3="D6CDC2",
                 mossy="98CC4C", mossy2="78B040", wheat="F6CC5A", wheat2="FFE28C", stalk="E0B858", statue="EFE8DC", statue2="DAD2C6", canvas="F6E2B4", canvas2="E0C48C", sack="DFC08C", hay="F2CC62", red="E0503E", orange="F2923E", teal="45A8A0", plum="A06098", navy="3C5CB0", sage="8CB46A", cab="96CE6C", cab2="B8E08E",
                 dusk="8A84AC", dusk2="726C94", dusk3="A49EC4")
_SOFT = ("oak", "birch", "pine", "moss", "blossom", "lupin", "herb", "wheat", "cab", "leaf")


def modern():
    for t, v in list(TAGS.items()):
        if t in NEWCOLOUR:
            TAGS[t] = v = (v[0], NEWCOLOUR[t]) + tuple(v[2:])
        if v[0] in ("Fabric", "Wood", "Slate", "Plaster", "Concrete", "LeafyGrass", "Grass", "Ground"):
            TAGS[t] = ("SmoothPlastic",) + tuple(v[1:])
            if t not in PAINT:
                soft = t.startswith(_SOFT)
                q = ("Leaf", 7, False) if soft or v[0] in ("LeafyGrass", "Grass") else ("Bark", 9, False) if t.startswith(("trunk", "white_bark")) else ("Rock", 16, False) if t.startswith(("rock", "crag")) else ("Marble", 14, False) if t.startswith("statue") else ("Block", 15, False) if t.startswith("dusk") else ("Grain", 6, False) if v[0] == "Wood" else ("Cloth", 5, False) if v[0] == "Fabric" else ("Plaster", 12, False) if v[0] in ("Plaster", "Ground") else None
                if q:
                    PAINT[t] = q


CARDPICS = ("Leaves", "Flowers", "Life", "Crowns", "Grasses", "Wilds", "Hangs", "Litter")      # see-through pages of plants (tools/atlas.py, lifeart.py, crownatlas.py)

class Build:
    def __init__(s, name, seed=1):
        s.paint = {}
        modern()
        name = name + "Far" if LITE else name
        s.name, s.V, s.kv, s.F, s.t, s.k, s.layers, s.n, s.M = name, [], [], [], [], [], [], 0, [np.eye(4)]
        s.solid, s.lamps, s.spots, s.layer, s.r = [], [], {}, "", np.random.default_rng(seed)
        s.soft_at, s.No, s.uv = None, [], []
        s.cold = (.60, .53, .72)                                                             # what the deepest corner keeps of its colour

    @contextmanager
    def soft(s, c, up=.35):
        """leaves made in here are lit like one round cushion with its middle at c, so a crown reads as a crown and not as confetti"""
        old, s.soft_at = s.soft_at, (np.asarray(c, float), up)
        try:
            yield s
        finally:
            s.soft_at = old

    def round(s, c, tag=""):
        """a ball of few triangles is lit like a real ball: every point looks away from its middle. Stones and gems keep their facets"""
        return nullcontext(s) if tag in HARD or s.soft_at else s.soft(c, 0)

    # ------------------------------------------------ where things go
    @contextmanager
    def at(s, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0, k=1.0, mirror=False):
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rad(yaw), 4, "Z") @ Matrix.Rotation(rad(pitch), 4, "X") @ Matrix.Rotation(rad(roll), 4, "Y") @ Matrix.Diagonal((-k if mirror else k, k, k, 1))
        s.M.append(s.M[-1] @ np.array(m))
        try:
            yield s
        finally:
            s.M.pop()

    def side(s, i, L, W, z=0.0):
        """the frame of one wall of an L x W house: 0 front, 1 right, 2 back, 3 left. x runs along the wall, -y is outside"""
        return s.at(*((0, -W / 2), (L / 2, 0), (0, W / 2), (-L / 2, 0))[i], z, (0, 90, 180, -90)[i])

    def world(s, p):
        return s.M[-1][:3, :3] @ np.asarray(p, float) + s.M[-1][:3, 3]

    def turn(s):
        m = s.M[-1]
        return math.degrees(math.atan2(m[1, 0], m[0, 0]))

    def lay(s, P, F, tag, grain=None):
        """where every corner of every face lies on its picture. Walls: across and up. Flat faces: x and y. grain: the way the wood runs"""
        out, many = [None] * len(F), isinstance(tag, (list, tuple))
        P = np.asarray(P, float)
        by = {}
        for j, f in enumerate(F):
            by.setdefault(len(f), []).append(j)
        for n, js in by.items():
            Q = P[np.array([F[j] for j in js])]                                              # faces x corners x 3
            N = np.zeros((len(js), 3))
            for i in range(n):                                                               # Newell: also right for bent faces
                c, d = Q[:, i], Q[:, (i + 1) % n]
                N += np.stack([(c[:, 1] - d[:, 1]) * (c[:, 2] + d[:, 2]), (c[:, 2] - d[:, 2]) * (c[:, 0] + d[:, 0]), (c[:, 0] - d[:, 0]) * (c[:, 1] + d[:, 1])], 1)
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
            U = np.stack([-N[:, 1], N[:, 0], 0 * N[:, 0]], 1)
            flat = np.abs(N[:, 2]) > .72
            U[flat] = (1, 0, 0)
            U = U - N * (U * N).sum(1)[:, None]
            U /= np.maximum(np.linalg.norm(U, axis=1), 1e-9)[:, None]
            V = np.cross(N, U)
            V[flat & (V[:, 1] < 0)] *= -1
            if grain is not None:
                g = np.asarray(grain, float) - N * (N @ np.asarray(grain, float))[:, None]
                ok = np.linalg.norm(g, axis=1) > .3
                V[ok] = g[ok] / np.linalg.norm(g[ok], axis=1)[:, None]
                U[ok] = np.cross(V[ok], N[ok])
            uv = np.stack([(Q * U[:, None]).sum(2), (Q * V[:, None]).sum(2)], 2)
            for i, j in enumerate(js):
                q = PAINT.get(tag[j] if many else tag)
                if q:
                    out[j] = (uv[i][:, ::-1] if q[2] else uv[i]) / q[1]
        return out

    def around(s, n, m, turn, along, tag, caps=None):
        """places on the picture for n rings of m points: `turn` studs once round, `along` studs up to every ring"""
        many = isinstance(tag, (list, tuple))
        q = next((PAINT[x] for x in (tag if many else [tag]) if x in PAINT), None)
        if not q:
            return None
        whole = turn / q[1] if turn < q[1] * .6 else max(1, round(turn / q[1]))
        out = []
        for i in range(n - 1):
            a, b = along[i] / q[1], along[i + 1] / q[1]
            for j in range(m):
                c, d = whole * j / m, whole * (j + 1) / m
                out.append([(c, a), (d, a), (d, b), (c, b)])
        for c in caps or ():
            c = np.asarray(c, float)
            o = c.mean(0)
            x = unit(c[0] - o)
            y = unit(np.cross(np.cross(c[0] - o, c[len(c) // 3] - o), x))
            out.append(np.stack([(c - o) @ x, (c - o) @ y], 1) / q[1])
        return out

    def raw(s, P, F, tag, k=1.0, kv=None, uv=None, grain=None):
        """uv: one list of (across, up) per face, in pictures"""
        P = np.asarray(P, float).reshape(-1, 3)
        # the back of a thin sheet gets points of its own, a hair behind the front: with shared points both sides turn black
        seen = {}
        for j, f in enumerate(F):
            key = frozenset(f)
            if key in seen and len(key) == len(f):
                n = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
                n = n / max(np.linalg.norm(n), 1e-9)
                F = list(F)
                F[j] = tuple(range(len(P), len(P) + len(f)))
                if kv is not None:
                    kv = np.concatenate([np.broadcast_to(np.asarray(kv, float), (len(P),)), np.broadcast_to(np.asarray(kv, float), (len(P),))[list(f)]])
                P = np.vstack([P, P[list(f)] + n * .03])
            else:
                seen[key] = j
        M = s.M[-1]
        flip = np.linalg.det(M[:3, :3]) < 0
        Q = P @ M[:3, :3].T + M[:3, 3]
        s.V.append(Q)
        if s.soft_at:
            d = Q - (M[:3, :3] @ s.soft_at[0] + M[:3, 3])
            d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] + [0, 0, s.soft_at[1]]
            s.No.append(d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None])
        else:
            s.No.append(np.zeros((len(P), 3)))
        s.kv.append(np.ones(len(P)) if kv is None else np.broadcast_to(np.asarray(kv, float), (len(P),)))
        if WHO is not None:
            fr, names = sys._getframe(1), []
            while fr and fr.f_code.co_name not in ("townhouse", "<module>", "main") and len(names) < 4:
                if fr.f_code.co_name not in ("raw", "box", "beam", "sweep", "tube", "lathe", "prism", "<listcomp>"):
                    names.append(fr.f_code.co_name)
                fr = fr.f_back
            key = "<".join(names) or "own"
            WHO[key] = WHO.get(key, 0) + sum(len(f) - 2 for f in F)
        many = isinstance(tag, (list, tuple))
        if tag == "windowr":
            uv = roomview(P, F, M)
        if uv is None:
            uv = s.lay(P * abs(np.linalg.det(M[:3, :3])) ** (1 / 3), F, tag, grain)
        for j, f in enumerate(F):
            s.F.append(tuple(i + s.n for i in (f[::-1] if flip else f)))
            q = uv[j] if uv[j] is not None else np.zeros((len(f), 2))
            s.uv.append(np.asarray(q, float)[::-1] if flip else np.asarray(q, float))
            s.t.append(tag[j] if many else tag)
            s.k.append(k[j] if isinstance(k, (list, np.ndarray)) else k)
            s.layers.append(s.layer)
        s.n += len(P)

    def block(s, c, h, yaw=0.0, kind=""):
        """something to bump into or stand on"""
        if LITE:
            return
        s.solid.append([*map(float, s.world(c)), *map(float, h), float(yaw + s.turn()), kind])

    def lamp(s, p, far=18, power=1.0, colour="FFC27A"):
        if LITE:
            return
        s.lamps.append([*map(float, s.world(p)), far, power, colour])

    def spot(s, name, p, yaw=0.0):
        s.spots[name] = [*map(float, s.world(p)), float(yaw + s.turn())]

    # ------------------------------------------------ shapes
    def box(s, c, h, tag, yaw=0.0, pitch=0.0, roll=0.0, bev=None, var=.07, taper=1.0, wob=0.0):
        h = np.asarray(h, float)
        b = min(.13, h.min() * .45) if bev is None else min(bev, h.min() * .9)
        k = 1 + s.r.uniform(-var, var)
        if LITE:
            q = np.sort(h)
            if q[2] < .45 or q[1] < .20:
                return
            b = 0
        g = np.eye(3)[int(h.argmax())] if PAINT.get(tag, ('',))[0] in ('Grain', 'Plank', 'Cloth', 'Wood') else None
        with s.at(*c, yaw, pitch, roll):
            if h.min() < .055 or b <= 0:
                P = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h
                if taper != 1:                                                                  # (also without rounded edges: what sits on the slope would else sink into it)
                    P[:, :2] *= (1 + (taper - 1) * (P[:, 2:3] / h[2] + 1) / 2)
                s.raw(P, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], tag, k, grain=g)
                return
            P = []
            for x in (-1, 1):
                for y in (-1, 1):
                    for z in (-1, 1):
                        p = np.array((x, y, z)) * h
                        for a in range(3):
                            q = p - np.array((x, y, z)) * b
                            q[a] = p[a]
                            P.append(q)
            P = np.array(P)
            if taper != 1:
                P[:, :2] *= (1 + (taper - 1) * (P[:, 2:3] / h[2] + 1) / 2)
            if wob:
                P += np.repeat(s.r.uniform(-wob, wob, (8, 3)), 3, 0)
            s.raw(P, BOX, tag, [k if len(f) == 4 and i % 6 < 2 and i < 18 else k * 1.13 for i, f in enumerate(BOX)], grain=g)

    def beam(s, a, b, w, d, tag="beam", up=(0, -1, 0), bev=None, var=.09, more=0.0):
        """a timber from a to b: w wide, d deep towards `up`"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = unit(b - a)
        y = np.asarray(up, float) - z * (np.dot(up, z))
        y = unit(y)
        x = np.cross(y, z)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, (a + b) / 2
        s.M.append(s.M[-1] @ m)
        s.box((0, 0, 0), (w / 2, d / 2, np.linalg.norm(b - a) / 2 + more), tag, bev=bev, var=var, wob=.02)
        s.M.pop()

    def sweep(s, pts, w, h, tag, up=(0, 0, 1), k=1.0, var=.06, cap=True):
        """a board or timber that bends: w across, h along `up`, edges cut"""
        P = np.asarray(pts, float)
        if LITE:
            if max(w, h) < .5:
                return
            P = P[np.unique(np.linspace(0, len(P) - 1, min(len(P), 5)).round().astype(int))]
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        U = np.asarray(up, float) - T * (T @ np.asarray(up, float))[:, None]
        U /= np.linalg.norm(U, axis=1)[:, None]
        X = np.cross(U, T)
        b = min(w, h) * .2
        ring = [(-w / 2 + b, -h / 2), (w / 2 - b, -h / 2), (w / 2, -h / 2 + b), (w / 2, h / 2 - b), (w / 2 - b, h / 2), (-w / 2 + b, h / 2), (-w / 2, h / 2 - b), (-w / 2, -h / 2 + b)]
        if LITE:
            ring = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        V = np.array([p + x * q[0] + u * q[1] for p, x, u in zip(P, X, U) for q in ring])
        n, m = len(P), len(ring)
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
        k *= 1 + s.r.uniform(-var, var)
        K = [k * (1.12 if j % 2 else 1) for i in range(n - 1) for j in range(m)]
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        ends = [V[:m][::-1], V[-m:]] if cap else []
        if cap:
            F += [tuple(range(m))[::-1], tuple((n - 1) * m + j for j in range(m))]
            K += [k, k]
        s.raw(V, F, tag, K, uv=s.around(n, m, 2 * (w + h), al, tag, ends))

    def tube(s, pts, r, tag, n=8, cap=True, k=1.0):
        P = np.asarray(pts, float)
        r = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
        if LITE:
            if r.max() < .16:
                return
            i = np.unique(np.linspace(0, len(P) - 1, min(len(P), 4)).round().astype(int))
            P, r, n = P[i], r[i], min(n, 5)
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0))
        V = []
        for p, t, q in zip(P, T, r):
            u = unit(u - t * (u @ t))
            v = np.cross(t, u)
            V += [p + (u * math.cos(a) + v * math.sin(a)) * q for a in np.arange(n) / n * TAU]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        ends = [V[:n][::-1], V[-n:]] if cap else []
        if cap:
            F += [tuple(range(n))[::-1], tuple((len(P) - 1) * n + j for j in range(n))]
        s.raw(V, F, tag, k, uv=s.around(len(P), n, TAU * float(r.max()), al, tag, ends))

    def ringtube(s, R, r, tag, n=14, m=6, squash=1.0):
        """a hoop in the local xz plane"""
        if LITE:
            if r < .12:
                return
            n, m = min(n, 8), 3
        V = [((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a) * squash) for a in np.arange(n) / n * TAU for b in np.arange(m) / m * TAU]
        F = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
        s.raw(V, F, tag)

    def lathe(s, prof, tag, n=12, k=1.0, cap=True):
        """(radius, height) turned round the local z axis, from the bottom up"""
        if LITE:
            q = np.asarray(prof, float)
            if max(np.ptp(q[:, 1]), q[:, 0].max()) < .5:
                return
            n = min(n, 6 if q[:, 0].max() < 3 else 10)
            if len(prof) > 4:
                i = sorted({0, len(prof) - 1, int(q[:, 0].argmax()), len(prof) // 2})
                prof = [prof[j] for j in i]
                tag = tag[0] if isinstance(tag, (list, tuple)) else tag
        V = [(max(r, .002) * math.cos(a), max(r, .002) * math.sin(a), z) for r, z in prof for a in np.arange(n) / n * TAU]
        m = len(prof)
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
        tags = [tag[min(i, len(tag) - 1)] for i in range(m - 1) for _ in range(n)] if isinstance(tag, (list, tuple)) else [tag] * len(F)
        q = np.asarray(prof, float)
        al = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]) + q[0, 1]
        W = np.asarray(V, float)
        ends = []
        if cap:
            if prof[0][0] > .02:
                F.append(tuple(range(n))[::-1])
                tags.append(tags[0])
                ends.append(W[:n][::-1])
            if prof[-1][0] > .02:
                F.append(tuple((m - 1) * n + j for j in range(n)))
                tags.append(tags[-1])
                ends.append(W[-n:])
        s.raw(V, F, tags, k, uv=s.around(m, n, TAU * float(q[:, 0].max()), al, tags, ends))

    def prism(s, poly, y0, y1, tag, bev=0.0, k=1.0, back=False):
        """an outline in the local xz plane (any order), from the front y0 to the back y1, front edge cut"""
        p = np.asarray(poly, float)
        if LITE:
            if np.ptp(p, axis=0).max() < .8:
                return
            bev = 0.0
            if len(p) > 10:
                p = p[::2]
        a = np.roll(p, -1, 0)
        if ((p[:, 0] * a[:, 1] - a[:, 0] * p[:, 1]).sum()) < 0:
            p = p[::-1]
        n = len(p)
        inner = p
        if bev:
            e = np.roll(p, -1, 0) - p
            nn = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
            m = nn + np.roll(nn, 1, 0)
            m /= np.maximum((m ** 2).sum(1) / 2, .25)[:, None]
            inner = p + m * bev
        V = [(x, y0, z) for x, z in inner] + [(x, y0 + bev, z) for x, z in p] + [(x, y1, z) for x, z in p]
        F = [tuple(range(n))]
        K = [k]
        for j in range(n):
            q = (j + 1) % n
            if bev:
                F.append((j, n + j, n + q, q))
                K.append(k * 1.13)
            F.append((n + j, 2 * n + j, 2 * n + q, n + q))
            K.append(k)
        if back:
            F.append(tuple(2 * n + j for j in range(n))[::-1])
            K.append(k)
        s.raw(V, F, tag, K)

    def grid(s, fn, nu, nv, tag, k=1.0, both=0.0):
        """a sheet: fn(u, v) with both 0..1. both: thickness when it is seen from behind too. A list of tags stripes it along u"""
        if LITE:
            nv = max(1, nv // 3)
            nu = nu if isinstance(tag, (list, tuple)) else max(1, nu // 3)
        V = np.array([fn(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)], float)
        q = lambda i, j: i * (nv + 1) + j
        F = [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(nu) for j in range(nv)]
        tags = [tag[i % len(tag)] for i in range(nu) for j in range(nv)] if isinstance(tag, (list, tuple)) else tag
        s.raw(V, F, tags, k)
        if both:
            N = np.zeros_like(V)
            for f in F:
                c = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
                N[list(f)] += c
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
            s.raw(V - N * both, [f[::-1] for f in F], tags, k * .9)

    def blob(s, c, r, tag, k=1.0, squash=1.0):
        """a small round lump: 20 triangles"""
        if LITE:
            return s.bit(c, r * 1.08, tag, k) if r >= .3 else None
        g = (1 + 5 ** .5) / 2
        V = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]) / math.hypot(1, g)
        F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        V = V * (1 + s.r.uniform(-.14, .14, (12, 1)) * (1 if tag in HARD else .35)) * r * [1, 1, squash]
        with s.round(c, tag):
            s.raw(V + np.asarray(c, float), F, tag, k * (1 + s.r.uniform(-.08, .08)))

    def bit(s, c, r, tag, k=1.0):
        """a smaller lump still: 8 triangles"""
        if LITE and r < .24:
            return
        V = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float) * (1 + s.r.uniform(-.2, .2, (6, 1))) * r
        with s.round(c, tag):
            s.raw(V + np.asarray(c, float), [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], tag, k * (1 + s.r.uniform(-.12, .12)))

    # ------------------------------------------------ parts of a house (in the frame of a wall)
    def panel(s, x0, x1, z0, z1, tag="plaster", cell=2.4, y=0.0, wave=.05):
        if x1 - x0 < .02 or z1 - z0 < .02:
            return
        if LITE:
            cell, wave = 9.0, 0
        nu, nv = max(1, round((x1 - x0) / cell)), max(1, round((z1 - z0) / cell))
        q = s.r.uniform(-wave, wave, (nu + 1, nv + 1))
        V = [(x0 + (x1 - x0) * i / nu, y + q[i, j] * (0 < i < nu), z0 + (z1 - z0) * j / nv) for i in range(nu + 1) for j in range(nv + 1)]
        s.raw(V, [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)], tag)

    def holed(s, x0, x1, z0, z1, tag, x, d0, w, h, y=0.0, cell=2.4):
        """a panel with an arched doorway in it: x is its middle, d0 its foot, w how wide, h up to the crown"""
        R = w / 2
        zs = d0 + h - R
        s.panel(x0, x - R, z0, z1, tag, cell, y, 0)
        s.panel(x + R, x1, z0, z1, tag, cell, y, 0)
        if d0 > z0 + .02:
            s.panel(x - R, x + R, z0, d0, tag, cell, y, 0)
        if z1 > zs:
            n = 6 if LITE else 12
            q = np.linspace(-R, R, n + 1)
            low = [min(max(zs + math.sqrt(max(R * R - a * a, 0)), z0), z1) for a in q]
            s.raw([(x + a, y, b) for a, b in zip(q, low)] + [(x + a, y, z1) for a in q], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], tag)

    def timbers(s, lines, w=.95, out=.24, tag="beam"):
        """(x0, z0, x1, z1[, width]) on the wall"""
        for q in lines:
            t = q[4] if len(q) > 4 else w
            s.beam((q[0], -out / 2 + .06, q[1]), (q[2], -out / 2 + .06, q[3]), t, out + .22, tag)

    def stones(s, x0, x1, z0, z1, holes=(), course=1.35, out=.26, y=0.0, wide=(1.5, 3.2), back=True, tags=("stone", "stone", "stone2", "stone3")):
        """fieldstone: every stone is a cushion that stands out of the mortar. holes: functions (x, z) -> True where there is none"""
        if back:
            s.panel(x0, x1, z0, z1, tags[0] if LITE else "mortar", 3.0, y + .0, 0)
        if LITE:                                                                             # big flat stones, painted only
            n = max(1, round((z1 - z0) / (course * 1.9)))
            for i in range(n):
                a, b, x = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, x0
                while x < x1 - .1:
                    e = min(x + s.r.uniform(wide[0] * 1.8, wide[1] * 1.8), x1)
                    if not any(h(X, Z) for h in holes for X in np.linspace(x + .1, e - .1, 5) for Z in (a + .1, (a + b) / 2, b - .1)):
                        s.raw([(x, y - out * .8, a), (e, y - out * .8, a), (e, y - out * .8, b), (x, y - out * .8, b)], [(0, 1, 2, 3)], tags[s.r.integers(len(tags))], .94 + s.r.uniform(-.13, .13))
                    x = e
            return
        z, n = z0, max(1, round((z1 - z0) / course))
        for i in range(n):
            zt = z1 if i == n - 1 else z0 + (z1 - z0) * (i + 1) / n + s.r.uniform(-.14, .14)
            x = x0
            while x < x1 - .05:
                xt = x + s.r.uniform(*wide)
                if x1 - xt < wide[0] * .8:
                    xt = x1
                a, b, c, d = x + .06, xt - .06, z + .06, zt - .06
                if holes:                                                                    # beside a window the stone is cut to fit
                    xs = np.linspace(a, b, 13)
                    free = [not any(h(X, Z) for h in holes for Z in (c + .1, (c + d) / 2, d - .1)) for X in xs]
                    best, run = (0, -1), 0
                    for j, f in enumerate(free + [False]):
                        if f:
                            run += 1
                        else:
                            best, run = max(best, (run, j)), 0
                    a, b = (xs[best[1] - best[0]], xs[best[1] - 1]) if best[0] > 1 else (0, 0)
                if b - a > .45:
                    o, q = out * s.r.uniform(.7, 1.35), min(.27, (d - c) * .28, (b - a) * .28)
                    P = [(a, y, c), (b, y, c), (b, y, d), (a, y, d)] + [(X + s.r.uniform(-.07, .07), y - o, Z + s.r.uniform(-.07, .07)) for X, Z in ((a + q, c + q), (b - q, c + q), (b - q, d - q), (a + q, d - q))]
                    k = 1 + s.r.uniform(-.13, .13)
                    s.raw(P, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tags[s.r.integers(len(tags))], [k, k * .92, k * 1.05, k * 1.16, k * 1.05])
                x = xt
            z = zt

    def pier(s, x, y, w, d, z0, z1, course=1.5, tags=("stone", "stone2", "stone3"), taper=0.0):
        """a pillar of big cut stones"""
        if LITE:
            course *= 3.2
        n = max(1, round((z1 - z0) / course))
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            q = 1 - taper * i / n + (.05 if i % 2 else 0) + (.10 if i == 0 else 0)
            t = tags[s.r.integers(len(tags))]
            if min(w, d) > 3.0 and not LITE:
                e = s.r.uniform(-.25, .25)
                u = tags[s.r.integers(len(tags))]
                if i % 2:
                    s.box((x - w / 4 + e / 2, y, (a + b) / 2), ((w / 2 + e) / 2 * q - .02, d / 2 * q, (b - a) / 2 - .02), t, bev=.16, wob=.04)
                    s.box((x + w / 4 + e / 2, y, (a + b) / 2), ((w / 2 - e) / 2 * q - .02, d / 2 * q, (b - a) / 2 - .02), u, bev=.16, wob=.04)
                else:
                    s.box((x, y - d / 4 + e / 2, (a + b) / 2), (w / 2 * q, (d / 2 + e) / 2 * q - .02, (b - a) / 2 - .02), t, bev=.16, wob=.04)
                    s.box((x, y + d / 4 + e / 2, (a + b) / 2), (w / 2 * q, (d / 2 - e) / 2 * q - .02, (b - a) / 2 - .02), u, bev=.16, wob=.04)
            else:
                s.box((x, y, (a + b) / 2), (w / 2 * q, d / 2 * q, (b - a) / 2 - .02), t, bev=.16, wob=.05)

    def flowers(s, w, n=None, colours=("pink", "violet", "white")):
        n = n or max(4, round(w * 2.2))
        if LITE:
            n = max(2, n // 3)
            for i in range(n):
                s.bit((-w / 2 + w * (i + .5) / n, 0, .1), .62, ("leaf", "leaf2", "leaf3")[i % 3])
                s.bit((-w / 2 + w * (i + .5) / n + .2, -.3, .42), .34, colours[i % len(colours)])
            return
        for i in range(n):
            x = -w / 2 + w * (i + .5) / n
            s.blob((x, s.r.uniform(-.2, .2), s.r.uniform(.0, .22)), s.r.uniform(.34, .48), ("leaf", "leaf2", "leaf3")[i % 3])
        for i in range(n + 3):
            s.bit((s.r.uniform(-w / 2, w / 2), s.r.uniform(-.55, -.1), s.r.uniform(.12, .58)), s.r.uniform(.19, .27), colours[i % len(colours)])

    def window(s, x, z, w=3.0, h=3.6, shutters=True, flowers=True, pane="pane", bars=(1, 1), y=0.0, shade="plank"):
        with s.at(x, y, z):
            if LITE:
                s.box((0, -.06, 0), (w / 2 + .26, .10, h / 2 + .26), "beam2")
                s.box((0, -.14, 0), (w / 2, .10, h / 2), pane, var=.03)
                s.box((0, -.18, 0), (.10, .10, h / 2), "beam2") if False else None
                if shutters:
                    for q in (-1, 1):
                        s.box((q * (w / 2 + 1.05), -.24, 0), (.74, .22, h / 2 + .12), shade)
                if flowers:
                    s.box((0, -.72, -h / 2 - .52), (w / 2 + .42, .46, .36), "plank")
                    with s.at(0, -.72, -h / 2 - .10):
                        s.flowers(w + .7)
                return
            s.box((0, -.02, 0), (w / 2, .05, h / 2), pane, var=.03)
            for q in (-1, 1):
                s.box((q * (w / 2 + .12), -.16, 0), (.24, .30, h / 2 + .30), "beam2")
                s.box((0, -.16, q * (h / 2 + .12)), (w / 2 + .42, .34, .24), "beam2")
            for i in range(bars[0]):
                s.box((-w / 2 + w * (i + 1) / (bars[0] + 1), -.10, 0), (.085, .12, h / 2), "beam2", bev=0)
            for i in range(bars[1]):
                s.box((0, -.10, -h / 2 + h * (i + 1) / (bars[1] + 1)), (w / 2, .11, .085), "beam2", bev=0)
            if shutters:
                for q in (-1, 1):
                    with s.at(q * (w / 2 + .40), -.22, 0, yaw=q * 9):
                        for i in range(3):
                            s.box((q * (.27 + i * .50), 0, 0), (.235, .085, h / 2 + .12), shade, bev=.05, var=.12)
                        for e in (-1, 1):
                            s.box((q * .77, -.13, e * h * .30), (.72, .06, .16), "dark", bev=.03)
            if flowers:
                s.box((0, -.72, -h / 2 - .52), (w / 2 + .42, .46, .36), "plank")
                for q in (-1, 1):
                    s.beam((q * w * .32, -.10, -h / 2 - 1.35), (q * w * .32, -.95, -h / 2 - .86), .18, .22, "beam2", up=(1, 0, 0))
                with s.at(0, -.72, -h / 2 - .10):
                    s.flowers(w + .7)
            else:
                s.box((0, -.36, -h / 2 - .34), (w / 2 + .55, .46, .17), "beam")

    def archdoor(s, x, z0, w=4.6, h=8.2, leaves=1, stone=True, y=0.0, planks=None, ring="iron", deep=0.0, tag="plank", name="Door"):
        """h is the height at the crown of the arch. deep > 0: a real way in through a wall that thick, the leaf is a layer that turns on its hinge"""
        R = w / 2
        zs = h - R
        top = lambda q: zs + math.sqrt(max(R * R - q * q, 0))
        arch = [(R * math.cos(a), zs + R * math.sin(a)) for a in np.linspace(0, math.pi, 7 if LITE else 13)]
        with s.at(x, y, z0):
            if LITE:
                s.prism([(-R, 0), (R, 0)] + arch, -.14, .3, tag, 0, .92)
                s.box((0, -.16, h / 2 - .1), (.21, .25, h / 2 - .1), "dark") if leaves == 2 else None
                f = "stone3" if stone else "beam"
                o = R + (1.0 if stone else .5)
                for q in (-1, 1):
                    s.box((q * (R + o) / 2, -.20, zs / 2), ((o - R) / 2, .30, zs / 2), f)
                for a, b in zip(np.linspace(0, math.pi, 6)[:-1], np.linspace(0, math.pi, 6)[1:]):
                    s.raw([(R * math.cos(a), -.45, zs + R * math.sin(a)), (o * math.cos(a), -.45, zs + o * math.sin(a)), (o * math.cos(b), -.45, zs + o * math.sin(b)), (R * math.cos(b), -.45, zs + R * math.sin(b))], [(0, 1, 2, 3)], f)
                return
            if deep:
                P = [(R, 0)] + arch + [(-R, 0)]
                m = len(P)
                s.raw([(a, -.05, b) for a, b in P] + [(a, deep, b) for a, b in P], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], "stone2" if stone else "beam2", .95)
                s.box((0, deep / 2 - .1, .03), (R, deep / 2 + .15, .06), "stone3", bev=.03)
            else:
                s.prism([(-R, 0), (R, 0)] + arch, .10, .5, "dark")
            n = planks or max(4, round(w / .95))
            old = s.layer
            for i in range(n):
                a, b = -R + w * i / n + .035, -R + w * (i + 1) / n - .035
                m = (a + b) / 2
                if deep:
                    s.layer = name if leaves == 1 else name + ("L" if m < 0 else "R")
                s.prism([(a, .05), (b, .05), (b, top(b) - .05), (m, top(m) - .05), (a, top(a) - .05)], -.12, .15, tag, .05, 1 + s.r.uniform(-.12, .12), back=bool(deep))
            for q in ((-1, 1) if leaves == 2 else (-1,)):
                if deep:
                    s.layer = name if leaves == 1 else name + ("L" if q < 0 else "R")
                for e in (.22, .68):
                    L = R * .78 if leaves == 2 else w * .72
                    for f in ((-.20, .20) if deep else (-.20,)):
                        s.box((q * (R - .15 - L / 2), f, zs * e + .6), (L / 2, .07, .17), "iron", bev=.03)
                    s.bit((q * (R - .15 - L), -.22, zs * e + .6), .26, "iron")
                    for i in range(3):
                        s.bit((q * (R - .55 - i * L * .36), -.28, zs * e + .6), .09, "steel")
                for f in ((-.30, .32) if deep else (-.30,)):
                    with s.at(.42 * q if leaves == 2 else R * .62, f, zs * .56):
                        s.ringtube(.33, .065, ring, 10, 5)
                        s.bit((0, .02, .33), .15, ring)
                if deep:
                    s.spot("hinge" + (s.layer[len(name):]) if name == "Door" else name + "hinge", (q * R, 0, 0))
            s.layer = old
            if deep:
                s.spot("way" if name == "Door" else name + "way", (0, -3.2, 0))
            if leaves == 2 and not deep:
                s.box((0, -.16, h / 2 - .1), (.07, .10, h / 2 - .1), "dark", bev=.03)
            if stone:
                n = max(7, round(math.pi * (R + .5) / 1.15) | 1)
                for i in range(n):
                    a, b = math.pi * i / n + .02, math.pi * (i + 1) / n - .02
                    o = R + (1.45 if i == n // 2 else 1.12 + s.r.uniform(-.06, .1))
                    s.prism([(R * math.cos(a), zs + R * math.sin(a)), (o * math.cos(a), zs + o * math.sin(a)), (o * math.cos(b), zs + o * math.sin(b)), (R * math.cos(b), zs + R * math.sin(b))], -.62 - (.12 if i == n // 2 else 0), .2, ("stone", "stone2", "stone3")[s.r.integers(3)], .12, 1 + s.r.uniform(-.1, .12))
                m = max(2, round(zs / 1.5))
                for q in (-1, 1):
                    for i in range(m):
                        o = 1.12 + (.32 if i % 2 else 0)
                        s.box((q * (R + o / 2), -.20, zs * (i + .5) / m), (o / 2, .42, zs / m / 2 - .025), ("stone", "stone2", "stone3")[s.r.integers(3)], bev=.12, wob=.03)
            else:
                m = 10
                s.sweep([(-R - .22, -.12, 0), (-R - .22, -.12, zs * .5)] + [((R + .22) * math.cos(a), -.12, zs + (R + .22) * math.sin(a)) for a in np.linspace(math.pi, 0, m)] + [(R + .22, -.12, zs * .5), (R + .22, -.12, 0)], .5, .5, "beam", up=(0, -1, 0))

    @contextmanager
    def inside(s, i, L, W, z=0.0, T=.9):
        """the frame of a wall seen from inside the room: -y looks into the room, x runs to the right of who looks at it"""
        with s.at(*((0, -W / 2 + T), (L / 2 - T, 0), (0, W / 2 - T), (-L / 2 + T, 0))[i], z, (180, 270, 0, 90)[i]):
            yield s

    def hollow(s, L, W, z0, z1, doors=(), T=1.0, floor=None, top=None, ceiling=True):
        """walls you bump into with gaps where the doors are: doors = (side, x, foot, width, height)"""
        for i in range(4):
            w = L if i % 2 == 0 else W
            with s.side(i, L, W):
                cuts = sorted((d[1] - d[3] / 2, d[1] + d[3] / 2, d[2] + d[4]) for d in doors if d[0] == i)
                x = -w / 2
                for a, b, h in cuts + [(w / 2, w / 2, 0)]:
                    if a - x > .05:
                        s.block(((x + a) / 2, T / 2, (z0 + z1) / 2), ((a - x) / 2, T / 2, (z1 - z0) / 2))
                    if h and z1 - h > .05:
                        s.block(((a + b) / 2, T / 2, (h + z1) / 2), ((b - a) / 2, T / 2, (z1 - h) / 2))
                    x = b
        if floor is not None:
            s.block((0, 0, floor / 2 - .5), (L / 2, W / 2, floor / 2 + .5), kind="floor")
        if ceiling:
            s.block((0, 0, z1 + .4), (L / 2, W / 2, .4))
        if top:
            s.block((0, 0, (z1 + top) / 2 + .4), (L / 2 * .9, W / 4, (top - z1) / 2 - .4))

    def lantern(s, x, y, z, bracket=True, k=1.0):
        """hangs on a wall in front of (x, y, z)"""
        if LITE:
            with s.at(x, y - (1.15 * k if bracket else 0), z, k=k):
                s.lathe([(.34, -.5), (.44, .42)], "glow", 4)
                s.lathe([(.64, .42), (.06, .95)], "iron", 4)
            return
        with s.at(x, y, z, k=k):
            if bracket:
                s.box((0, -.06, .95), (.20, .07, .50), "iron", bev=.03)
                s.tube(curve([(0, -.05, .80), (0, -.55, 1.30), (0, -1.05, 1.34), (0, -1.15, 1.02)], 9), [.085, .075, .06], "iron", 6)
                s.tube(curve([(0, -.08, .55), (0, -.45, .82), (0, -.60, 1.22)], 6), [.06, .05], "iron", 5)
            with s.at(0, -1.15 if bracket else 0, 0):
                s.lathe([(.05, .98), (.10, .90)], "iron", 6)
                s.lathe([(.62, .42), (.60, .50), (.30, .74), (.10, .82), (.05, .92)], "iron", 6)
                s.lathe([(.30, -.44), (.40, .40)], "glow", 6)
                for a in np.arange(6) / 6 * TAU:
                    s.beam((.34 * math.cos(a), .34 * math.sin(a), -.46), (.46 * math.cos(a), .46 * math.sin(a), .44), .075, .075, "iron", bev=0)
                s.lathe([(.14, -.72), (.24, -.64), (.42, -.52), (.42, -.42)], "iron", 6)
                s.lamp((0, -.2, 0), 16, .9)

    # ------------------------------------------------ roofs
    def gable(s, L, W, z0, z1, over=(1.7, 2.1), sag=1.1, flare=.24, tile=(2.25, 1.85), tags=("roof", "roof", "roof2", "roof3"), skip=None, sides=(-1, 1), caps=True, verge=(True, True), inside=True, thick=.36, plates=True):
        """a tiled roof over an L x W house, ridge along x, wall tops at z0, ridge at z1. Its ends curl up a little and its eaves flare"""
        lx, wy = L / 2 + over[0], W / 2 + over[1]
        if LITE:
            tile = (tile[0] * 2.4, tile[1] * 2.3)
        g = lambda v: (1 - flare) * (1 - v) + flare * (1 - v) ** 2
        gw = g(W / 2 / wy)
        ze = (z0 + .25 - z1 * gw) / (1 - gw)
        zr = lambda x: z1 + sag * (x / lx) ** 2

        def S(x, v, q):
            z = ze + (zr(x) - ze) * g(v) + .30 * sag * (x / lx) ** 2 * v
            return np.array([x, q * wy * v, z])

        def N(x, v, q):
            a, b = S(x, v + .01, q) - S(x, v - .01, q), S(x + .05, v, q) - S(x - .05, v, q)
            n = unit(np.cross(a, b))
            return n if n[2] > 0 else -n
        rows = max(2, round(math.hypot(wy, z1 - ze) / tile[1]))
        cols = max(2, round(2 * lx / tile[0]))
        w = 2 * lx / cols
        for q in sides:
            for j in range(rows):
                off = .5 if j % 2 else 0
                for i in range(cols + (1 if off else 0)):
                    x0, x1 = -lx + (i - off) * w, -lx + (i + 1 - off) * w
                    x0, x1 = max(x0, -lx), min(x1, lx)
                    if x1 - x0 < .3:
                        continue
                    va, vb = max(j / rows - .10 / rows, .002), (j + 1) / rows + .06 / rows + s.r.uniform(-.05, .05) / rows
                    m, vm = (x0 + x1) / 2, (va + vb) / 2
                    if skip and (all(skip(s.world(S(e, f, q))) for e in (x0, x1) for f in (va, min(vb, 1))) if LITE else skip(s.world(S(m, vm, q)))):
                        continue
                    hw = (x1 - x0) / 2 * s.r.uniform(.95, .985)
                    n = N(m, min(vm, .98), q)
                    tw = s.r.uniform(-.05, .05)
                    lift = s.r.uniform(-.03, .05)
                    top, low = [], []
                    for a, t in ((-1, 0), (-1, .96), (1, .96), (1, 0)) if LITE else ((-1, 0), (-1, .80), (-.62, .955), (0, 1.0), (.62, .955), (1, .80), (1, 0)):
                        p = S(m + a * hw, min(va + (vb - va) * (t + tw * a * t), 1.03), q) + n * (.05 + (thick + lift) * t + .10 * (1 - a * a) * (.35 + .65 * t))
                        top.append(p)
                        low.append(p - n * (thick * .92 * (.15 + .85 * t)))
                    P = np.array(top + low)
                    F = [(0, 1, 2, 3), (1, 5, 6, 2)] if LITE else [(0, 1, 2, 3, 4, 5, 6)] + [(i_, i_ + 7, i_ + 8, i_ + 1) for i_ in range(6)]
                    if q > 0:
                        F = [f[::-1] for f in F]
                    k = 1 + s.r.uniform(-.11, .11)
                    kv = np.concatenate([[.88, 1.10, 1.10, .88], [.8] * 4] if LITE else [[.88, 1.02, 1.10, 1.12, 1.10, 1.02, .88], [.8] * 7])
                    s.raw(P, F, tags[s.r.integers(len(tags))], [k] + [k * .97] * (len(F) - 1), kv)
        if caps:
            n = max(1 if LITE else 2, round(2 * lx / (8 if LITE else 2.5)))
            for i in range(n):
                a, b = -lx - .25 + (2 * lx + .5) * i / n, -lx - .25 + (2 * lx + .5) * (i + 1) / n + .28
                A, B = np.array([a, 0, zr(min(max(a, -lx), lx))]), np.array([b, 0, zr(min(b, lx))])
                if skip and skip(s.world((A + B) / 2 - [0, 0, .6])):
                    continue
                V, m = [], 4 if LITE else 8
                bows = ((A, .95), (B, .95)) if LITE else ((A, .86), (A + (B - A) * .12, .95), (B - (B - A) * .06, 1.02), (B, .95))
                for p, r in bows:
                    V += [p + np.array([0, math.cos(t) * r, math.sin(t) * r * .95 - .42]) for t in np.linspace(-.35, math.pi + .35, m)]
                F = [(i_ * m + j, i_ * m + j + 1, (i_ + 1) * m + j + 1, (i_ + 1) * m + j) for i_ in range(len(bows) - 1) for j in range(m - 1)]
                F += [tuple(range(m))[::-1], tuple((len(bows) - 1) * m + j for j in range(m))]
                s.raw(V, F, tags[s.r.integers(len(tags))], 1 + s.r.uniform(-.06, .12))
        if inside:
            for q in sides:
                for d, turn in ((-.10, False), (-.42, True)):
                    nx, ny = max(3, round(2 * lx / 4)), 6
                    if LITE:
                        nx, ny = (8, 4) if skip else (2, 3)
                    fn = lambda u, v: S(-lx + .2 + (2 * lx - .4) * u, .01 + .975 * v, q) + [0, 0, d]
                    V = np.array([fn(i / nx, j / ny) for i in range(nx + 1) for j in range(ny + 1)])
                    o = ny + 1
                    F = [(i * o + j, (i + 1) * o + j, (i + 1) * o + j + 1, i * o + j + 1) for i in range(nx) for j in range(ny)]
                    keep = [f for f in F if not (skip and skip(s.world(V[list(f)].mean(0) + [0, 0, .1])))]
                    up = (q < 0) != turn
                    s.raw(V, [f[::-1] if up else f for f in keep], tags[0] if LITE and not turn else "dark", .62 if LITE and not turn else .8)
        for e, on in ((-1, verge[0]), (1, verge[1])):
            if on:
                for q in sides:
                    s.sweep([S(e * (lx - .12), v, q) + [0, 0, -.52] for v in np.linspace(0, 1.0, 9)], .42, .95, "beam", up=(0, 0, 1))
        if plates:
            for q in sides:
                p = S(0, 1.0, q)
                pts = [S(x, .985, q) + [0, -q * .10, -.42] for x in np.linspace(-lx + .3, lx - .3, 9)]
                if not (skip and skip(s.world(pts[4]))):
                    s.sweep(pts, .34, .70, "beam2", up=(0, 0, 1))
        s.S, s.zr = S, zr
        return S

    def gablewall(s, x, W, z0, S, tag="plaster", out=1, timber=True, below=.55, inset=0.0):
        """the triangle under a roof at x = one end of the house; out = +1 when it looks to +x"""
        n = 6 if LITE else 12
        ys = np.linspace(-W / 2, W / 2, n + 1)
        wy = S(0, 1, 1)[1]
        top = [max(S(x, abs(y) / wy, 1)[2] - below, z0 + .02) for y in ys]
        V, F = [], []
        for i, (y, t) in enumerate(zip(ys, top)):
            V += [(x, y, z0), (x, y, z0 + (t - z0) * .5), (x, y, t)]
        for i in range(n):
            for j in range(2):
                f = (i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1)
                F.append(f if out > 0 else f[::-1])
        s.raw(V, F, tag)
        if timber:
            o = x + out * .12
            z = lambda y: S(x, abs(y) / wy, 1)[2] - below - .2
            up = (out, 0, 0)
            s.beam((o, -W / 2, z0 + .1), (o, W / 2, z0 + .1), 1.05, .52, "beam", up)
            H = z(0) - z0
            s.beam((o, 0, z0 + .4), (o, 0, z(0)), .95, .46, "beam", up)
            yc = W * .235
            s.beam((o, -yc, z0 + H * .46), (o, yc, z0 + H * .46), .85, .46, "beam", up)
            for q in (-1, 1):
                s.beam((o, q * W * .33, z0 + .4), (o, q * W * .05, z0 + H * .80), .75, .42, "beam2", up)
            for q in (-1, 1):
                s.sweep([(o, q * y, z(y) + .02) for y in np.linspace(W / 2 - .1, .1, 7)], .46, .80, "beam", up=(0, 0, 1))
        return top

    # ------------------------------------------------ finish: soft shade, colour, one part per material
    def room_tag(s, t, col):
        """a colour of what stands behind a window (lookin.py)"""
        TAGS.setdefault(t, ("SmoothPlastic", col, "Room"))

    def done(s, far=3.6, rays=20, ground=True, smooth=40, strength=.78, limit=19500, out=None, tint=None):
        if not LITE and s.name not in BLIND and not s.name.endswith("In") and "windowr" in s.t:
            import lookin
            lookin.open_up(s, KITS)
        if LITE:
            rays, s.solid = min(rays, 10), []
            s.t = ["goldtrim" if g == "trimgold" else g for g in s.t]                      # from afar gold is only a colour
        P, kv = np.vstack(s.V), np.concatenate(s.kv)
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(P.tolist(), [], s.F)
        UV = np.vstack(s.uv)
        dress(me, s.t, UV)
        o = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(o)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=rad(smooth))
        me.calc_loop_triangles()
        vn = np.zeros(len(P) * 3, np.float32)
        me.vertices.foreach_get("normal", vn)
        N = vn.reshape(-1, 3)
        No = np.vstack(s.No)
        own = np.linalg.norm(No, axis=1) > .5
        N = np.where(own[:, None], No, N)
        tree = BVHTree.FromPolygons(P.tolist(), s.F)
        D = np.random.default_rng(1).normal(size=(rays, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        A, low = np.zeros(len(P)), P[:, 2].min()
        key, first, back = np.unique(np.round(np.hstack([P * 64, N * 6])).astype(int), axis=0, return_index=True, return_inverse=True)
        a = np.zeros(len(first))
        leafy = np.zeros(len(P), bool)
        for f, g in zip(s.F, s.t):
            if PAINT.get(g, ("",))[0] in CARDPICS:
                leafy[list(f)] = True
        for i, j in enumerate(first):
            if leafy[j]:
                a[i] = rays
                continue
            p, n = P[j], N[j]
            d = D + n * 1.05
            d /= np.linalg.norm(d, axis=1)[:, None]
            q = Vector((p + n * .05).tolist())
            t = 0
            for w in d:
                h = tree.ray_cast(q, Vector(w.tolist()), far)[3]
                if ground and w[2] < -.05:
                    g = max(p[2] - low + .02, 0) / -w[2]
                    h = g if g < far and (h is None or g < h) else h
                t += 1 if h is None else (h / far) ** .7
            a[i] = t
        A = np.clip(a[back.reshape(-1)] / rays * 1.14, 0, 1) ** 1.15
        A = 1 - (1 - A) * strength
        cold = np.array(s.cold)
        shade = cold + (1 - cold) * A[:, None]
        if LITE:                                                                           # big faces: look at the light a little inside each corner, the corners themselves sit under beams
            shade = np.ones((len(P), 3))
        blot = 1 + .15 * (noise(P, .22, 3, 2) - .5) + .08 * (noise(P, 1.3, 2, 5) - .5)
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", lv)
        cn = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3)
        cn = np.where(own[lv][:, None], No[lv], cn)
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("loops", T)
        T = T.reshape(-1, 3)
        tp = np.empty(len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get("polygon_index", tp)
        lp = np.empty(len(me.loops), np.int32)
        ls = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("loop_start", ls)
        lt = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("loop_total", lt)
        lp = np.repeat(np.arange(len(ls)), lt)
        tags = dict(TAGS, **(tint or {}))
        names = sorted(set(s.t))
        num = {t: i for i, t in enumerate(names)}
        ft = np.array([num[t] for t in s.t])
        base = np.array([np.minimum(rgb(tags[t][1]) / (BRIGHT if t in PAINT else 1), 1) for t in names])
        if HUE:                                                                            # a light colour gets less bright rather than another hue
            base = np.array([(lambda c: c / max(1, c.max()))(rgb(tags[t][1]) / (BRIGHT if t in PAINT else 1)) for t in names])
        neon = np.array([tags[t][0] == "Neon" or t in BARE for t in names])
        fk = np.array(s.k, float)
        C = base[ft[lp]] * (fk[lp] * kv[lv] * blot[lv])[:, None] * shade[lv]
        flatwall = np.array([n in WALLS for n in names])[ft[lp]]
        who = np.arange(len(lv)) if LITE else np.nonzero(flatwall)[0]
        if len(who):
            mid = np.add.reduceat(P[lv], ls, axis=0) / lt[:, None]
            fn = np.empty(len(ls) * 3, np.float32)
            me.polygons.foreach_get("normal", fn)
            fn = fn.reshape(-1, 3)[lp]
            Q = P[lv] + (mid[lp] - P[lv]) * .42 + fn * (.5 if LITE else .06)   # flat windows lie up to .3 in front of a light wall
            d8 = D[:8]
            f = np.zeros(len(who))
            for e, i in enumerate(who):
                d = d8 + fn[i] * 1.05
                d /= np.linalg.norm(d, axis=1)[:, None]
                q, t_ = Vector(Q[i].tolist()), 0
                for w in d:
                    h = tree.ray_cast(q, Vector(w.tolist()), far)[3]
                    if ground and w[2] < -.05:
                        g = max(Q[i][2] - low + .02, 0) / -w[2]
                        h = g if g < far and (h is None or g < h) else h
                    t_ += 1 if h is None else (h / far) ** .7
                f[e] = t_ / 8
            f = np.clip(f * 1.14, 0, 1) ** 1.15
            if not LITE:                                                                   # one value per corner of the wall, or the panes of the panel would show
                su, nu = np.bincount(lv[who], f, len(P)), np.bincount(lv[who], None, len(P))
                f = (su / np.maximum(nu, 1))[lv[who]]
                C[who] /= shade[lv[who]]
            C[who] *= cold + (1 - cold) * (1 - (1 - f) * strength)[:, None]
        C = np.where((neon[ft[lp]] | leafy[lv])[:, None], base[ft[lp]], C)
        lived = np.array([len(tags[t]) > 2 and tags[t][2] == "Room" for t in names])[ft[lp]]  # behind a window: its light is painted by lookin.py
        C = np.where(lived[:, None], base[ft[lp]] * (fk[lp] * kv[lv])[:, None], C)
        C = np.clip(C, 0, 1)
        own_ = dict(GROUPS, **s.paint)
        seen = np.array([rgb(own_.get(tags[t][2], "FFFFFF")) if len(tags[t]) > 2 else (1, 1, 1) for t in names])
        at = me.color_attributes.new("C", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color_srgb", np.hstack([C * seen[ft[lp]], np.ones((len(C), 1))]).astype(np.float32).ravel())
        group = {}
        CARDS = CARDPICS
        big = CARDPICS + ("Bark", "Block", "Brick", "Plaster", "Tile", "Slabs", "Plank", "Glass", "Leaf", "Rock", "Cobble") + OWNPIC
        for i, (t, l) in enumerate(zip(s.t, s.layers)):
            g = tags[t][2] if len(tags[t]) > 2 else ""
            m, c = tags[t][0], PAINT.get(t, ("",))[0]
            if LITE:
                m, c = "SmoothPlastic" if m == "Glass" and not g else m, c if c in big else ""
            if c in CARDS:
                c = c + "@" + tags[t][1]
            group.setdefault((l or g, m, c), []).append(i)
        parts = []
        for (l, mat, pic), polys in sorted(group.items()):
            pic, _, hue = pic.partition("@")
            cards = pic in CARDS
            pick = np.isin(tp, np.array(polys))
            tri = T[pick]
            for j in range(0, len(tri), limit):
                c = tri[j:j + limit].ravel()
                uv = None
                if pic:                                                                    # whole pictures may be taken away: the numbers stay small
                    uv = UV[c]
                    uv = uv - np.floor(uv.reshape(-1, 3, 2).min(1)).repeat(3, 0)
                q = kitio.weld(P[lv[c]], cn[c], np.arange(len(c)).reshape(-1, 3), uv, None if cards or pic == "Pane" else C[c])
                extra = dict(trans=.80 if l == "Clear" else .35) if mat == "Glass" else {}
                if cards:
                    extra = dict(double=True)
                    if hue != "FFFFFF":
                        extra["tint"] = hue
                if pic:
                    extra["pic"] = pic
                if l in GROUPS:
                    extra["tint"] = own_[l]
                if mat in ("Neon", "Glass") or pic == "Pane":
                    extra["shadow"] = False
                parts.append(dict(name=(l + "_" if l else "") + (pic or mat) + (str(j // limit + 1) if j else ""), mat=mat, **q, **extra))
        flat = lambda p: [round(-p[0], 3), round(p[2], 3), round(p[1], 3)]
        more = {}
        if s.solid:
            more["solid"] = [flat(q[:3]) + [round(q[3], 3), round(q[5], 3), round(q[4], 3), round(q[6], 2), q[7]] for q in s.solid]          # half sizes x, up, z; the turn keeps its sign: Blender z-up turn = Roblox y turn
        if s.lamps:
            more["lamps"] = [flat(q[:3]) + q[3:] for q in s.lamps]
        if s.spots:
            more["spots"] = {k: flat(v[:3]) + [round(v[3], 2)] for k, v in s.spots.items()}
        os.makedirs(KITS, exist_ok=True)
        kitio.write(f"{os.environ.get('KITSTO', KITS)}/{s.name}.kit", s.name, parts, (), [], **more)   # KITSTO=folder: build beside the real ones to compare
        return o


PICS = os.path.join(KITS, "paint")
_MATS = {}


def dress(me, tags, UV):
    """materials for looking at a piece in Blender: picture times point colour"""
    me.uv_layers.new(name="UV").data.foreach_set("uv", UV.astype(np.float32).ravel())
    kinds, at = [], {}
    idx = np.zeros(len(tags), np.int32)
    for i, t in enumerate(tags):
        k = PAINT.get(t, ("",))[0] or ("Neon" if TAGS[t][0] == "Neon" else "Clear" if TAGS[t][-1] == "Clear" else "")
        if k not in at:
            at[k] = len(kinds)
            kinds.append(k)
        idx[i] = at[k]
    for k in kinds:
        m = _MATS.get(k)
        if not m:
            m = _MATS[k] = bpy.data.materials.new("P" + k)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out, sh = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission" if k in ("Neon", "View") else "ShaderNodeBsdfDiffuse")
            col = nt.nodes.new("ShaderNodeVertexColor")
            col.layer_name = "C"
            src = col.outputs[0]
            f = os.path.join(PICS, k + ".png")
            if k and k != "Neon" and os.path.exists(f):
                im, uv = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeUVMap")
                im.image = bpy.data.images.load(f)
                uv.uv_map = "UV"
                nt.links.new(uv.outputs[0], im.inputs[0])
                pic = im.outputs[0]
                if k in CARDPICS:
                    im.interpolation = "Linear"
                    clear, both = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
                    cut = nt.nodes.new("ShaderNodeMath")
                    cut.operation = "GREATER_THAN"
                    cut.inputs[1].default_value = .5
                    nt.links.new(im.outputs[1], cut.inputs[0])
                    nt.links.new(cut.outputs[0], both.inputs[0])
                    nt.links.new(clear.outputs[0], both.inputs[1])
                    m["both"] = 1
                elif k not in OWNPIC:
                    r = nt.nodes.new("ShaderNodeValToRGB")
                    im.image.colorspace_settings.name = "Non-Color"
                    e = r.color_ramp.elements
                    lin = lambda c: [x ** 2.2 for x in c] + [1]
                    e[0].color, e[1].color = lin((.36, .31, .44)), lin((1, 1, 1))
                    e.new(.7).color = lin((BRIGHT, BRIGHT, BRIGHT))
                    nt.links.new(pic, r.inputs[0])
                    pic = r.outputs[0]
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
                mix.inputs[0].default_value = 1
                nt.links.new(pic, mix.inputs[6])
                nt.links.new(src, mix.inputs[7])
                src = mix.outputs[2]
            nt.links.new(src, sh.inputs[0])
            nt.links.new(sh.outputs[0], out.inputs[0])
            if k == "Clear":
                clear, both = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
                both.inputs[0].default_value = .16
                nt.links.new(clear.outputs[0], both.inputs[1])
                m["both"] = 1
                m.surface_render_method = "BLENDED"
            if m.get("both"):
                nt.links.new(sh.outputs[0], both.inputs[2])
                nt.links.new(both.outputs[0], out.inputs[0])
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)


def daylight(shadow=True):
    """late morning: a warm sun, a blue sky filling the shade"""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    if not bpy.data.objects.get("Sun"):
        l = bpy.data.lights.new("Sun", "SUN")
        l.energy, l.color, l.angle = 3.1, (1, .93, .80), .01
        o = bpy.data.objects.new("Sun", l)
        o.rotation_euler = Euler((rad(48), rad(10), rad(-32)))
        sc.collection.objects.link(o)
        w = sc.world or bpy.data.worlds.new("W")
        sc.world = w
        w.use_nodes = True
        b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        b.inputs[0].default_value, b.inputs[1].default_value = (.42, .60, .95, 1), .85
    try:
        sc.eevee.taa_render_samples = 16
        sc.eevee.use_shadows = shadow
    except Exception:
        pass


def photo(objects, path, views=((-.75, -1, .35), (0, -1, .08), (.7, 1, .35)), res=(620, 520), cols=None):
    """quick look at finished pieces: their point colours under a plain studio light"""
    sc = bpy.context.scene
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if not cam.users_collection:
        sc.collection.objects.link(cam)
    sc.camera = cam
    daylight()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    tiles = []
    for o in objects if isinstance(objects, list) else [objects]:
        for x in sc.objects:
            x.hide_render = x is not o and x is not cam and x.type != "LIGHT"
        P = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3)
        for way in views:
            w = unit(way)
            q = Vector(w).to_track_quat("Z", "Y")
            m = np.array(q.to_matrix())
            mid = (P.max(0) + P.min(0)) / 2
            f = (P - mid) @ m
            sx = (f.max(0) + f.min(0)) / 2
            half = max(np.ptp(f[:, 0]) / 2 * res[1] / res[0], np.ptp(f[:, 1]) / 2)
            mid = mid + m @ np.array([sx[0], sx[1], 0])
            cam.rotation_euler, cam.data.lens, cam.data.clip_end = q.to_euler(), 60, 5000
            cam.location = mid + w * (half * 1.10 / (18 / 60 * res[1] / max(res)) + f[:, 2].max() * .75)
            tmp = path + ".tmp.png"
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            i = bpy.data.images.load(tmp)
            tiles.append(np.array(i.pixels[:], np.float32).reshape(res[1], res[0], 4)[::-1, :, :3])
            bpy.data.images.remove(i)
            os.remove(tmp)
    cols = cols or len(views)
    rows = math.ceil(len(tiles) / cols)
    a = np.ones((rows * res[1], cols * res[0], 4), np.float32)
    for i, t in enumerate(tiles):
        a[i // cols * res[1]:(i // cols + 1) * res[1], i % cols * res[0]:(i % cols + 1) * res[0], :3] = t
    img = bpy.data.images.new("b", a.shape[1], a.shape[0])
    img.pixels.foreach_set(a[::-1].ravel())
    img.filepath_raw, img.file_format = path, "JPEG"
    img.save()
    say("look at", path)


def photoin(o, path, res=(700, 480), eye=5.2, inset=1.6, lens=15):
    """a room: the plan seen from above with the ceiling cut off, and two looks from inside"""
    sc = bpy.context.scene
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if not cam.users_collection:
        sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_shadows, sh.show_cavity, sh.show_specular_highlight = "STUDIO", "VERTEX", False, False, False
    sh.show_backface_culling = True
    sh.background_type, sh.background_color = "VIEWPORT", (.36, .46, .55)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"
    for x in sc.objects:
        x.hide_render = x is not o and x is not cam
    P = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    a, b = P.min(0), P.max(0)
    mid, tiles = (a + b) / 2, []
    shots = [((mid[0], mid[1] - .1, b[2] + 60), (mid[0], mid[1], 0), 0, 0)]
    shots += [((a[0] + inset, a[1] + inset, a[2] + eye + 1), (b[0] - 3, b[1] - 2, a[2] + 3.4), lens, .1), ((b[0] - inset, b[1] - inset - 1, a[2] + eye + 1), (a[0] + 3, a[1] + 2, a[2] + 3.4), lens, .1)]
    for eye_, at, ln, near in shots:
        w = np.array(eye_, float) - np.array(at, float)
        cam.rotation_euler = Vector(w.tolist()).to_track_quat("Z", "Y").to_euler()
        cam.location = eye_
        if ln:
            cam.data.type, cam.data.lens, cam.data.clip_start = "PERSP", ln, near
        else:
            cam.data.type, cam.data.ortho_scale = "ORTHO", max(b[0] - a[0], (b[1] - a[1]) * res[0] / res[1]) * 1.04
            cam.data.clip_start = 60 + max(b[2] - a[2] - 8.3, 1.2)
        cam.data.clip_end = 5000
        tmp = path + ".tmp.png"
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(tmp)
        tiles.append(np.array(i.pixels[:], np.float32).reshape(res[1], res[0], 4)[::-1, :, :3])
        bpy.data.images.remove(i)
        os.remove(tmp)
    cam.data.type, cam.data.clip_start = "PERSP", .1
    sh.show_backface_culling = False
    img = bpy.data.images.new("b", res[0] * 3, res[1])
    img.pixels.foreach_set(np.dstack([np.hstack(tiles), np.ones((res[1], res[0] * 3))])[::-1].astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "JPEG"
    img.save()
    say("look at", path)
