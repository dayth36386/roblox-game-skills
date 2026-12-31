import bpy,bmesh,math,os,sys
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.abspath('../w'));from lib import shots
W=os.getcwd();E=os.environ.get;NAME='CatOnesie'
bpy.ops.wm.open_mainfile(filepath='../tpl/x/Combined_Templates/Combined-Template.blend',use_scripts=False)
IC=bpy.data.objects['YourClothingName_InnerCage'];bi=bmesh.new();bi.from_mesh(IC.data);bi.transform(IC.matrix_world);bi.normal_update();bi.verts.ensure_lookup_table()
att={o.name:(o.matrix_world.translation.copy()) for o in bpy.data.objects if o.name.endswith('_Att')};print('M atts',{k:[round(c,3) for c in v] for k,v in att.items() if 'Body' in k or 'Waist' in k})
with bpy.data.libraries.load(W+'/low.blend') as(a,b):b.objects=[NAME,'CatTail']
J=b.objects[0];TL=b.objects[1];bj=bmesh.new();bj.from_mesh(J.data);bj.normal_update()
base=[v.co.copy() for v in bi.verts];mem=range(len(base));adj={v.index:[e.other_vert(v).index for e in v.link_edges] for v in bi.verts}
N={v.index:v.normal.copy() for v in bi.verts}
for _ in range(3):N={g:(N[g]+sum((N[k] for k in adj[g]),Vector())/len(adj[g])).normalized() for g in N}
HC=Vector((0,-.135,2.0))
for i in mem:
    p=base[i]
    if p.z>1.62:
        t=min(1,(p.z-1.62)/.15);r=(p-HC).normalized();N[i]=N[i].lerp(r,t).normalized()
tris=[]
for f in bi.faces:
    vs=[v.index for v in f.verts]
    for k in range(1,len(vs)-1):tris.append((vs[0],vs[k],vs[k+1]))
def face(i):p=base[i];return 1.62<p.z<float(E('FTOP','2.25')) and p.y<-.12 and N[i].y<-.25 and abs(p.x)<.3
def hand(i):return abs(base[i].x)>1.25 and base[i].z<.2
FREE={i for i in mem if face(i) or hand(i)}
def capof(i):return .5 if base[i].z>1.62 else .6 if base[i].z<-2.5 else .5;print('M free points',len(FREE))
def isear(p):return abs(p.x)>.2 and p.z>2.72-1.2*p.x*p.x+.04
pts=[v.co.copy() for v in bj.verts]+[(e.verts[0].co+e.verts[1].co)/2 for e in bj.edges]+[f.calc_center_median() for f in bj.faces]
EAR=[p for p in pts if isear(p)];print('M ear pts',len(EAR),'of',len(pts))
jt_noear=None
GAP=float(E('GAP','.02'))
jt0=BVHTree.FromBMesh(bj);d={i:0. for i in mem}
for i in mem:
    if i in FREE:continue
    p=base[i]-N[i]*.01;far=0
    for _ in range(16):
        h=jt0.ray_cast(p,N[i],.6-(p-base[i]).dot(N[i]))
        if h[0] is None:break
        if h[1].dot(N[i])>0 and not isear(h[0]):far=(h[0]-base[i]).dot(N[i])+GAP
        p=h[0]+N[i]*1e-4
    d[i]=min(capof(i),max(0,far))
hit={i for i in d if d[i]>0};med=lambda L:sorted(L)[len(L)//2]
for _ in range(2):d={i:(min(d[i],1.35*med([d[k] for k in adj[i]])+.03) if i in hit and len(adj[i])>2 else d[i]) for i in d}
for _ in range(4):
    av={i:sum(d[k] for k in adj[i])/len(adj[i]) for i in d};d={i:(0 if i in FREE else max(d[i],.85*av[i]) if i in hit else .3*av[i]) for i in d}
cap={i:(0 if i in FREE else capof(i) if (base[i].z>1.9 or base[i].z<-2.5) else min(capof(i),d[i]+.10)) for i in d}
def cover(d):
    for it in range(25):
        Q=[base[i]+N[i]*d[i] for i in mem];need={};T1=BVHTree.FromPolygons(Q,tris)
        for p in pts:
            h=T1.find_nearest(p);e=(p-h[0]).dot(h[1])
            if isear(p):continue
            if e>-.004 and (p-h[0]).length<(.7 if p.z>2.15 or p.z<-2.55 else .15):
                for i in tris[h[2]]:need[i]=max(need.get(i,0),max(e,0)+.008)
        if not need:break
        for i,e in need.items():d[i]=min(cap[i],d[i]+e*.7)
    return d
d=cover(d)
for _ in range(int(E('SM','6'))):
    d={i:(0 if i in FREE else max(.6*d[i],.5*d[i]+.5*sum(d[k] for k in adj[i])/len(adj[i]))) for i in d}
for _ in range(int(E('ROUNDS','0'))):
    for _ in range(3):d={i:(0 if i in FREE else max(.6*d[i],.5*d[i]+.5*sum(d[k] for k in adj[i])/len(adj[i]))) for i in d}
    d=cover(d)
P=[base[i]+N[i]*d[i] for i in mem]
bo=bi.copy();bo.verts.ensure_lookup_table()
for v in bo.verts:v.co=P[v.index]
nf=[f.normal.copy() for f in bi.faces];bo.normal_update();OT=BVHTree.FromPolygons(P,tris)
def inside(p):
    c=0
    for r in(Vector((.93,.31,.21)),Vector((-.27,.91,.33)),Vector((.19,-.35,.92))):
        r=r.normalized();q=p.copy();k=0
        for _ in range(60):
            h=OT.ray_cast(q,r)
            if h[0] is None:break
            k+=1;q=h[0]+r*1e-5
        c+=k%2
    return c>=2
print('M ears z>2.6 out',sum(not inside(p) for p in pts if p.z>2.6),sum(1 for p in pts if p.z>2.6),'front(y<-.4) out',sum(not inside(p) for p in pts if p.z>2.0 and p.y<-.4),'other head out',sum(not inside(p) for p in pts if 1.7<p.z<2.6 and p.y>=-.4));print('M ears/feet outside',sum(not inside(p) for p in pts if p.z>2.45),sum(1 for p in pts if p.z>2.45),sum(not inside(p) for p in pts if p.z<-2.6),sum(1 for p in pts if p.z<-2.6))
nv=len(bj.verts);outv=sum(not inside(p) for p in pts[:nv])
tf=[f for f in bo.faces if f.normal.dot(nf[f.index])<0];import collections;print('M turned at',collections.Counter((round(f.calc_center_median().z*2)/2,'F' if f.calc_center_median().y<-.1 else 'B' if f.calc_center_median().y>.1 else 'M','R' if f.calc_center_median().x>.2 else 'L' if f.calc_center_median().x<-.2 else 'C') for f in tf).most_common(12),[ (sum(1 for v in f.verts if v.index in FREE)) for f in tf][:40])
IT=BVHTree.FromPolygons(base,tris)
def inside_in(p):
    c=0
    for r in(Vector((.93,.31,.21)),Vector((-.27,.91,.33)),Vector((.19,-.35,.92))):
        r=r.normalized();q=p.copy();k=0
        for _ in range(60):
            h=IT.ray_cast(q,r)
            if h[0] is None:break
            k+=1;q=h[0]+r*1e-5
        c+=k%2
    return c>=2
II=[p for p in pts[:nv] if inside_in(p)];print('M garment inside INNER cage',len(II),collections.Counter((round(p.z*4)/4,'R' if p.x>.2 else 'L' if p.x<-.2 else 'C') for p in II).most_common(10))
print('M non-ear outside',sum(not inside(p) and not isear(p) for p in pts[:nv]))
print('M cage: garment points outside %d of %d = %.1f%%'%(outv,nv,100*outv/nv),'push max',round(max(d.values()),2),'turned',sum(f.normal.dot(nf[f.index])<0 for f in bo.faces))
col=bpy.data.collections.new(NAME);bpy.context.scene.collection.children.link(col);Z=Matrix.Rotation(math.pi,4,'Z')
def out(b,nm,mats,src=None):
    m=bpy.data.meshes.new(nm);b.transform(Z);b.to_mesh(m);x=bpy.data.objects.new(nm,m);col.objects.link(x)
    for q in mats:m.materials.append(q)
    if src:
        ns=[(Z.to_3x3()@Vector(c.vector)).normalized() for c in src.data.corner_normals];m.normals_split_custom_set(ns)
    print('M OBJ',nm,'tris',sum(len(f.vertices)-2 for f in m.polygons),'dims',[round(q,3) for q in x.dimensions]);return x
bt=bmesh.new();bt.from_mesh(TL.data);T=out(bt,'CatTail',list(TL.data.materials),TL);G=out(bj,NAME,list(J.data.materials),J);I=out(bi,NAME+'_InnerCage',[]);O=out(bo,NAME+'_OuterCage',[])
for x in list(bpy.data.objects):
    if x not in(G,I,O,T):bpy.data.objects.remove(x)
print('M waistback(rot)',Z@att['WaistBack_Att'])
bf=Z@att['BodyFront_Att'] if 'BodyFront_Att' in att else None;print('M bodyfront(rot)',bf)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=W+'/'+NAME+'.blend')
def mat(c,a=1):
    m=bpy.data.materials.new('x');m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Alpha'].default_value=a;return m
I.data.materials.append(mat((.9,.5,.35)));O.data.materials.append(mat((.2,.5,1),.4))
w=O.modifiers.new('w','WIREFRAME');w.thickness=.01;w.use_replace=True
G.hide_render=True;shots(W,'cg',[O,I],(0,0,-.2),6.2,[(0,1,0),(-1,0,0),(0,-1,0)]);shots(W,'cgh',[O,I],(0,0,2.0),1.8,[(0,1,0),(.7,1,.2)])
