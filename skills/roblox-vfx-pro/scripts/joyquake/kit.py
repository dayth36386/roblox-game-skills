"""Puts everything into one file for File > Import: 9 meshes and 6 pictures (Lines is no longer used by the skill). Run fist.py, shapes.py and art.py first.
blender -b --factory-startup -P kit.py -- OUT_FOLDER"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math, bpy
from vfx_kit import Tools
OUT = os.path.abspath(os.path.expanduser(sys.argv[sys.argv.index("--") + 1])); R = Tools(OUT)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
col = bpy.data.collections.new("Joy"); bpy.context.scene.collection.children.link(col)
for blend, names in (("Fist", ["Fist"]), ("Shapes", ["Burst", "CloudA", "CloudB", "Scarf"])):
    with bpy.data.libraries.load(f"{OUT}/{blend}.blend") as (src, dst): dst.objects = names
    for o in dst.objects:
        col.objects.link(o); o.hide_render = False; o.data.materials.clear(); o.data.materials.append(R.skin(o.name, f"{OUT}/{o.name}.png"))
def own(name, o):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); o.data.materials.clear(); o.data.materials.append(R.skin(name, f"{OUT}/flat/{name}.png"))
def seg(u, v): a = u * math.tau; return (-.5 * math.sin(a), .5 - v, .5 * math.cos(a))      # v = 1 towards the fist (-Y)
for name in ("SegSkin", "SegEdge", "SegIron"): own(name, R.vfx_surface(name, seg, 28, 3))
def wave(u, v):
    a = u * math.tau; lobe = 1 + .13 * math.sin(a * 9) + .05 * math.sin(a * 14 + 1); h = math.sin(math.pi * v) ** 1.25
    q = .62 + .38 * v + .07 * h * lobe; return (q * math.cos(a), q * math.sin(a), .22 * h * lobe)
own("Wave", R.vfx_surface("Wave", wave, 104, 10))
R.look("Joy")
R.pack("JoyKit", "Joy", images=[f"{OUT}/vfx/{n}.png" for n in ("Sun", "Star", "Ring", "Lines", "BoltRed", "BoltBlue")])
