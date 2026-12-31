import bpy,bmesh,math,os,sys
from mathutils import Vector
sys.path.insert(0,os.getcwd());from lab import label
sys.path.insert(0,os.path.abspath('../w'));from lib import Closer
W=os.getcwd();E=os.environ.get
bpy.ops.wm.open_mainfile(filepath='warp.blend');H=bpy.data.objects['Mesh_0']
with bpy.data.libraries.load(W+'/mid.blend') as(a,b):b.meshes=[a.meshes[0]]
src=[v.co.copy() for v in b.meshes[0].vertices];assert len(src)==len(H.data.vertices)
RN=['head','torso','arm','leg','shoe']
BUD={'head':1450,'torso':250,'arm':440,'leg':360,'shoe':720}
def reg(l):return 'torso' if l=='tail' else 'arm' if l.startswith('arm') else 'leg' if l.startswith('leg') else 'shoe' if l.startswith('shoe') else l
at=H.data.attributes.new('src','FLOAT_VECTOR','POINT')
for i,p in enumerate(src):at.data[i].vector=p
img=next(n.image for mt in H.data.materials for n in mt.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name=='Image_0')
def piece(name,keep_tail,tris,tex):
    o=H.copy();o.data=H.data.copy();o.name=name+'_HIGH';bpy.context.scene.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(o.data);uv=bm.loops.layers.uv.active;SL=bm.verts.layers.float_vector['src']
    dead=[f for f in bm.faces if (label(sum((v[SL] for v in f.verts),Vector())/len(f.verts))=='tail')!=keep_tail]
    bmesh.ops.delete(bm,geom=dead,context='FACES')
    # keep the biggest connected piece only
    seen=set();best=[]
    for f in bm.faces:
        if f in seen:continue
        st=[f];seen.add(f);g=[]
        while st:
            q=st.pop();g.append(q)
            for e in q.edges:
                for r in e.link_faces:
                    if r not in seen:seen.add(r);st.append(r)
        if len(g)>len(best):best=g
    B=set(best);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in B],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    be=[e for e in bm.edges if e.is_boundary];print('M',name,'open edges',len(be))
    if be:
        bm.loops.layers.float_vector.new('n0');C=Closer(bm);Ls=C.loops();print('M',name,'holes',[len(x) for x in Ls])
        for x in Ls:C.fill(x)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    bm.to_mesh(o.data);o.data.update()
    b2=bmesh.new();b2.from_mesh(o.data);print('M',name,'high faces',len(b2.faces),'open',sum(e.is_boundary for e in b2.edges))
    L=o.copy();L.data=o.data.copy();L.name=name;bpy.context.scene.collection.objects.link(L)
    for x in bpy.data.objects:x.select_set(x is L)
    bpy.context.view_layer.objects.active=L
    me=L.data
    if True:
        m=L.modifiers.new('d','DECIMATE');m.ratio=tris/len(L.data.polygons);m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
    else:
        b=bmesh.new();b.from_mesh(me);ly=b.faces.layers.int.new('reg');SL=b.verts.layers.float_vector['src']
        for f in b.faces:f[ly]=RN.index(reg(label(sum((v[SL] for v in f.verts),Vector())/len(f.verts))))
        b.to_mesh(me);me.update()
        bpy.context.tool_settings.mesh_select_mode=(True,False,False)
        for i,n in enumerate(RN):
            for it in range(14):
                bpy.ops.object.mode_set(mode='EDIT');b=bmesh.from_edit_mesh(me);ly=b.faces.layers.int['reg']
                cnt=sum(f[ly]==i for f in b.faces)
                if cnt<=BUD[n]*1.03:bpy.ops.object.mode_set(mode='OBJECT');break
                for v in b.verts:v.select=all(f[ly]==i for f in v.link_faces)
                b.select_flush_mode();sel=sum(all(v.select for v in f.verts) for f in b.faces);bmesh.update_edit_mesh(me)
                r=max(.02,1-.6*(cnt-BUD[n])/max(1,sel));bpy.ops.mesh.decimate(ratio=r);bpy.ops.object.mode_set(mode='OBJECT')
        b=bmesh.new();b.from_mesh(me);ly=b.faces.layers.int['reg'];from collections import Counter
        bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]);print('M region tris',Counter(RN[f[ly]] for f in b.faces),len(b.faces));b.to_mesh(me);me.update()
        me.attributes.remove(me.attributes['reg'])
    while me.uv_layers:me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.003,scale_to_bounds=False);bpy.ops.uv.pack_islands(rotate=True,scale=True,margin=.003,shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    mt=bpy.data.materials.new('bake');mt.use_nodes=True;nt=mt.node_tree;nt.nodes.clear();oo=nt.nodes.new('ShaderNodeOutputMaterial');em=nt.nodes.new('ShaderNodeEmission');t=nt.nodes.new('ShaderNodeTexImage');t.image=img
    nt.links.new(t.outputs[0],em.inputs[0]);nt.links.new(em.outputs[0],oo.inputs[0]);o.data.materials.clear();o.data.materials.append(mt)
    lm=bpy.data.materials.new(name);lm.use_nodes=True;me.materials.clear();me.materials.append(lm)
    for p in me.polygons:p.material_index=0;p.use_smooth=True
    B=bpy.data.images.new(name+'_ALB',tex,tex,alpha=False);B.generated_color=(.93,.93,.94,1);ti=lm.node_tree.nodes.new('ShaderNodeTexImage');ti.image=B;lm.node_tree.nodes.active=ti
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=False
    for x in bpy.data.objects:x.select_set(x in(o,L))
    bpy.context.view_layer.objects.active=L
    sc.render.bake.use_selected_to_active=True;sc.render.bake.cage_extrusion=.05;sc.render.bake.max_ray_distance=.12;sc.render.bake.margin=6;sc.render.bake.use_clear=False
    bpy.ops.object.bake(type='EMIT')
    B.filepath_raw=W+'/'+name+'_ALB.png';B.file_format='PNG';B.save();B.pack()
    p=next(q for q in lm.node_tree.nodes if q.type=='BSDF_PRINCIPLED');lm.node_tree.links.new(ti.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.9
    md=L.modifiers.new('n','DATA_TRANSFER');md.object=o;md.use_loop_data=True;md.data_types_loops={'CUSTOM_NORMAL'};md.loop_mapping='POLYINTERP_NEAREST';bpy.ops.object.modifier_apply(modifier='n')
    b3=bmesh.new();b3.from_mesh(me);print('M',name,'low tris',len(b3.faces),'open',sum(e.is_boundary for e in b3.edges),'nonman',sum(not e.is_manifold for e in b3.edges),'dims',[round(x,3) for x in L.dimensions])
    bpy.data.objects.remove(o);return L
G=piece('CatOnesie',False,3900,1024);import sys;sys.exit() if os.environ.get('DBG') else None;T=piece('CatTail',True,1400,512)
bpy.data.objects.remove(H);bpy.ops.wm.save_as_mainfile(filepath=W+'/low.blend')
