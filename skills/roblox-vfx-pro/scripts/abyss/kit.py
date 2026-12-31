"""Puts everything into one file for File > Import: 5 meshes with their skins and 12 pictures. Run shapes.py (each name) and art.py first.
blender -b --factory-startup -P kit.py -- OUT_FOLDER"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from vfx_kit import Tools
OUT = os.path.abspath(os.path.expanduser(sys.argv[sys.argv.index("--") + 1])); R = Tools(OUT)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
col = bpy.data.collections.new("Abyss"); bpy.context.scene.collection.children.link(col)
for name in ("Core", "Rope", "Maw", "Thorns", "Tendril"):
    with bpy.data.libraries.load(f"{OUT}/{name}.blend") as (src, dst): dst.objects = [name]
    for o in dst.objects: col.objects.link(o); o.hide_render = False; o.data.materials.clear(); o.data.materials.append(R.skin(o.name, f"{OUT}/{o.name}.png"))
R.pack("AbyssKit", "Abyss", images=[f"{OUT}/vfx/Abyss_{n}.png" for n in ("Flow", "Sheath", "Coil", "Trench", "Corona", "Crater", "Pool", "Bolt", "Flame.flipbook", "Burst1.flipbook", "Burst2.flipbook", "Burst3.flipbook")])
