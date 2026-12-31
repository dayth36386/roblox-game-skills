import bpy,bmesh,math,os,sys,colorsys
from mathutils import Vector
sys.path.insert(0,os.path.abspath('../w'));from lib import *
CX=-.065
def label(p):
    x=p.x-CX;z=p.z;a=abs(x)
    if (x>.38 and z<-.22 and p.y>-.06) or (p.y>.15 and -.64<z<-.33 and x>-.1):return 'tail'
    if z>.36:return 'head'
    if z<-.71:return 'shoeR' if x>0 else 'shoeL'
    if z<-.44:return 'legR' if x>0 else 'legL'
    sh=Vector((.26,0,.20));d=Vector((.27,0,-.39)).normalized();q=Vector((a,0,z))
    if (q-sh).dot(d)>-.02 and a>.2 and z<.34 and (a>.335+max(0,-z)*.3 or z>-.0):return 'armR' if x>0 else 'armL'
    return 'torso'
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath='mid.blend');o=bpy.data.objects['Mesh_0'];me=o.data
    L=['torso','head','armL','armR','legL','legR','shoeL','shoeR','tail'];me.materials.clear()
    for i,n in enumerate(L):
        m=bpy.data.materials.new(n);m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*colorsys.hsv_to_rgb(i/9,.8,.8),1);me.materials.append(m)
    for f in me.polygons:f.material_index=L.index(label(f.center))
    l=bpy.data.lights.new('s','SUN');l.energy=3;lo=bpy.data.objects.new('s',l);lo.rotation_euler=(1.1,0,-.6);bpy.context.scene.collection.objects.link(lo)
    shots(os.getcwd(),'l',[o],(0,0,0),2.1,[(0,-1,0),(1,0,0),(0,1,0)])
