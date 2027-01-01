"""make.py -- [NAME...] : models the pieces, writes out/kit/NAME.kit and keeps them in out/kit.blend for looking at whole houses.
LOOK=path makes a contact sheet, VIEWS=front,back,under,side,inside,top"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
import walls, roofs
try:
    import props, rooms, details
except ImportError as e:
    print("without", e)
from walls import PIECES
VIEW = dict(front=(-.6, -1, .35), back=(.6, 1, .35), under=(-.5, -.8, -.7), side=(1, -.35, .2), straight=(0, -1, .02), top=(-.4, -.8, 1.1), inside=(.3, 1, .1))
names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LIB = OUT + "/kit.blend"
if names and os.path.exists(LIB):
    bpy.ops.wm.open_mainfile(filepath=LIB)
    core_st = {c: bpy.data.materials.get("Kit" + c) for c in CLASSES}
    import core
    core._ST.update({c: m for c, m in core_st.items() if m})
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
names = names or list(PIECES)
obs, total = [], 0
for n in names:
    old = bpy.data.objects.get(n)
    if old:
        me = old.data
        bpy.data.objects.remove(old)
        bpy.data.meshes.remove(me)
    fn, k = PIECES[n]
    s = Piece(n, sum(map(ord, n)))
    fn(s)
    o = s.done(**k)
    o.name = n
    o.use_fake_user = True
    obs.append(o)
    total += s.info["tris"]
print("PIECES", len(names), "TRIANGLES", total)
if os.environ.get("NOSAVE") is None:
    bpy.ops.wm.save_as_mainfile(filepath=LIB, compress=False)
if os.environ.get("LOOK"):
    look(obs, os.environ["LOOK"], [VIEW[v] for v in os.environ.get("VIEWS", "front").split(",")], res=(int(os.environ.get("RES", 380)),) * 2, cols=int(os.environ.get("COLS", 6)))
