import bpy,bmesh,sys,os
sys.path.insert(0,os.path.abspath('../w'));from lib import *
D=os.path.expanduser('~/Desktop')+'/Meshy_AI_Cat_Hooded_Onesie_3D_20261221_image-to-3d-texture_fbx/'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=D+'Meshy_AI_Cat_Hooded_Onesie_3D_20261221_image-to-3d-texture.fbx')
ms=[o for o in bpy.data.objects if o.type=='MESH'];print('M objs',[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in ms],[o.type for o in bpy.data.objects])
o=ms[0];bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bm=bmesh.new();bm.from_mesh(o.data)
print('M dims',[round(x,3) for x in o.dimensions],'zmin',round(min(v.co.z for v in bm.verts),3),'zmax',round(max(v.co.z for v in bm.verts),3),'open',sum(e.is_boundary for e in bm.edges),'nonman',sum(not e.is_manifold for e in bm.edges))
seen=set();isl=[]
for v in bm.verts:
    if v in seen:continue
    st=[v];seen.add(v);n=0
    while st:
        a=st.pop();n+=1
        for e in a.link_edges:
            b=e.other_vert(a)
            if b not in seen:seen.add(b);st.append(b)
    isl.append(n)
print('M islands',sorted(isl,reverse=True)[:10])
import collections
for z in [i/20 for i in range(-20,21)]:
    xs=[v.co.x for v in bm.verts if abs(v.co.z-z)<.01]
    if xs:print('M z',z,'x',round(min(xs),3),round(max(xs),3),'n',len(xs))
for i in bpy.data.images:print('M img',i.name,tuple(i.size))
bpy.ops.wm.save_as_mainfile(filepath=os.getcwd()+'/raw.blend')
shots(os.getcwd(),'r',[o],(0,0,(min(v.co.z for v in bm.verts)+max(v.co.z for v in bm.verts))/2),max(o.dimensions)*1.1,[(0,-1,0),(1,0,0),(0,1,0),(-.6,-.6,.3)])
