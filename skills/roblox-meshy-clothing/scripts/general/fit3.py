import sys,os;sys.path.insert(0,os.getcwd())
from lib import *
from collections import defaultdict
from mathutils.interpolate import poly_3d_calc
tpl,kind=sys.argv[-2:];W=os.getcwd()
cfg={'Skirt':('PleatedSkirt',1.85,(0,-.085,-.20),1),'ShoeL':('PlatformShoe',.92,(.665,-.125,0),1),'ShoeR':('PlatformShoe',.92,(.665,-.125,0),-1),'Corset':('QipaoCorset',1.75,(0,-.11,1.035),1)}[kind]
src,S,off,mir=cfg;shoe=kind.startswith('Shoe');top=kind=='Corset'
name={'Skirt':'PleatedSkirt','ShoeL':'PlatformShoeL','ShoeR':'PlatformShoeR','Corset':'QipaoCorset'}[kind]
bpy.ops.wm.open_mainfile(filepath=tpl,use_scripts=False)
IC=bpy.data.objects['YourClothingName_InnerCage'];bi=bmesh.new();bi.from_mesh(IC.data);bi.transform(IC.matrix_world);bi.normal_update();bi.verts.ensure_lookup_table();bi.faces.ensure_lookup_table()
with bpy.data.libraries.load(W+f'/{src}_c.blend') as(a,b):b.objects=[src]
o=b.objects[0];o.name='SRC';me=o.data
nrm=[Vector(c.vector) for c in me.corner_normals]
at=me.attributes.new('n0','FLOAT_VECTOR','CORNER')
for i,n in enumerate(nrm):at.data[i].vector=(n.x*mir,n.y,n.z)
bj=bmesh.new();bj.from_mesh(me)
if shoe:off=(off[0],off[1],-3.045+.427*S)
for v in bj.verts:v.co=Vector((v.co.x*S*1+off[0],v.co.y*S+off[1],v.co.z*S+off[2]))
SS=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
if shoe:
    # draw the sock opening in around the leg
    for v in bj.verts:
        w=SS(-2.80,-2.42,v.co.z);k=1-.30*w;v.co.x=.625+(v.co.x-.625)*k if w else v.co.x;v.co.y=.085+(v.co.y-.085)*k if w else v.co.y
    bj.normal_update();k=0
    for v in bj.verts:
        if -3.004<v.co.z<-2.90 and any(f.normal.z<-.3 for f in v.link_faces):v.co.z=-3.004;k+=1
    print('M arch points lowered',k)
if mir<0:
    for v in bj.verts:v.co.x*=-1
    bmesh.ops.reverse_faces(bj,faces=bj.faces)
bj.normal_update()
BT=BVHTree.FromBMesh(bi)
def sd(p):
    h=BT.find_nearest(p);d=p-h[0];s=d.dot(h[1]);return (d.length if s>=0 else -d.length),h[1]
M=.022
def facing(v):return v.normal.dot(sd(v.co)[1])
bad0=[v for v in bj.verts if -.2<sd(v.co)[0]<M*.5 and facing(v)>.1 and (v.co.z>-2.9 or not shoe)];print('M',kind,'cloth points under the skin before',len(bad0))
act={v for v in bj.verts if facing(v)>.05 or kind=='Skirt'}
if top:act={v for v in act if not all(abs(f.normal.x)>.9 for f in v.link_faces) or sd(v.co)[0]>-.04}
for it in range(14):
    D={}
    for v in bj.verts:
        s,n=sd(v.co);D[v]=n*(M-s) if v in act and -.2<s<M and not(shoe and v.co.z<-2.9) else Vector()
    for _ in range(3):
        N={}
        for v in bj.verts:
            nb=[D[e.other_vert(v)] for e in v.link_edges];av=sum(nb,Vector())/len(nb);d=D[v];N[v]=av if d.length<1e-6 and av.length>.003 and v in act else d.lerp(av,.35)
        D=N
    for v in bj.verts:v.co+=D[v]
bj.normal_update();print('M under the skin after',len([v for v in act if -.2<sd(v.co)[0]<0 and v.normal.dot(sd(v.co)[1])>.1 and (v.co.z>-2.9 or not shoe)]))
z0=[f for f in bj.faces if f.calc_area()<1e-7]
for f in z0:
    e=max(f.edges,key=lambda e:e.calc_length());v=next(v for v in f.verts if v not in e.verts);d=(e.verts[1].co-e.verts[0].co).normalized();p=d.cross(Vector((.3,.5,.8))).normalized();v.co+=p*.003
bj.normal_update();print('M zero area fixed',len(z0),'left',sum(f.calc_area()<1e-7 for f in bj.faces))
if top and os.environ.get('SLIM'):
    K=float(os.environ['SLIM']);tf=[f for f in bi.faces if all(.0<v.co.z<2.05 and abs(v.co.x)<.64 for v in f.verts)]
    b0=[v.co.copy() for v in bi.verts];TB=BVHTree.FromPolygons(b0,[[v.index for v in f.verts] for f in tf]);S0=[];S1=[]
    for v in bj.verts:
        h=TB.find_nearest(v.co);e=v.co-h[0];s=e.length
        if e.dot(h[1])<=0 or s<=M:continue
        k=K+(1-K)*SS(1.36,1.50,v.co.z);t=M+k*(s-M);S0.append(s);S1.append(t);v.co=h[0]+e*(t/s)
    S0.sort();S1.sort();q=lambda L:[round(L[int(len(L)*p)],3) for p in(.5,.8,.95,.999)];print('M thickness before',q(S0),'after',q(S1));bj.normal_update()
# ---- outer cage
base=[v.co.copy() for v in bi.verts];mem=range(len(base));adj={v.index:[e.other_vert(v).index for e in v.link_edges] for v in bi.verts}
N={v.index:v.normal.copy() for v in bi.verts}
for _ in range(3):N={g:(N[g]+sum((N[k] for k in adj[g]),Vector())/len(adj[g])).normalized() for g in N}
tris=[]
for f in bi.faces:
    vs=[v.index for v in f.verts]
    for k in range(1,len(vs)-1):tris.append((vs[0],vs[k],vs[k+1]))
def use(t):
    P=[base[i] for i in t]
    if shoe:return all(p.z<-1.6 and p.x*mir>0 for p in P)
    if top:return all(.0<p.z<2.05 and abs(p.x)<.64 for p in P)
    return all(p.z<.95 and abs(p.x)<.68 and p.z>-1.9 for p in P)
TL=[t for t in tris if use(t)];T=BVHTree.FromPolygons(base,TL)
sides=[(T,TL)]
if kind=='Skirt':
    sides=[]
    for q in(-1,1):
        tl=[t for t in TL if all(base[i].x*q>-.02 for i in t)];sides.append((BVHTree.FromPolygons(base,tl),tl))
pts=[v.co.copy() for v in bj.verts]+[(e.verts[0].co+e.verts[1].co)/2 for e in bj.edges]+[f.calc_center_median() for f in bj.faces]
GAP=float(os.environ.get('GAP','.02'))
# tight cage: each cage point goes just past the outermost cloth straight above it
jt0=BVHTree.FromBMesh(bj);ok={i for t in TL for i in t}
def crotch(i):return kind=='Skirt' and base[i].z<-.12 and N[i].x*base[i].x<-.2*abs(base[i].x)
LIM={i:(.06 if crotch(i) else .5) for i in mem}
d={i:0. for i in mem}
for i in ok:
    p=base[i]-N[i]*.01;far=0
    for _ in range(16):
        h=jt0.ray_cast(p,N[i],.52-(p-base[i]).dot(N[i]))
        if h[0] is None:break
        if h[1].dot(N[i])>0:far=(h[0]-base[i]).dot(N[i])+GAP
        p=h[0]+N[i]*1e-4
    d[i]=min(LIM[i],max(0,far))
hit={i for i in d if d[i]>0};med=lambda L:sorted(L)[len(L)//2]
for _ in range(2):d={i:(min(d[i],1.35*med([d[k] for k in adj[i]])+.03) if i in hit and len(adj[i])>2 else d[i]) for i in d}
for _ in range(4):
    av={i:sum(d[k] for k in adj[i])/len(adj[i]) for i in d};d={i:(min(LIM[i],max(d[i],.85*av[i])) if i in hit else (.3*av[i] if i in ok else 0)) for i in d}
cap={i:min(LIM[i],d[i]+.10) if i in ok else 0 for i in d}
for it in range(25):
    Q=[base[i]+N[i]*d[i] for i in mem];need={}
    trees=[(BVHTree.FromPolygons(Q,tl),tl) for _,tl in sides]
    for p in pts:
        T1,tl=trees[0] if shoe or top or p.x<0 else trees[1];h=T1.find_nearest(p);e=(p-h[0]).dot(h[1])
        if e>-.004 and (p-h[0]).length<.15:
            for i in tl[h[2]]:need[i]=max(need.get(i,0),max(e,0)+float(os.environ.get('GAP2','.008')))
    if not need:break
    for i,e in need.items():d[i]=min(cap[i],d[i]+e*.7)
if top:
    # leave the neck cage on the neck itself: covering it makes Roblox hide the avatar's neck
    A,B=map(float,os.environ.get('NECK','1.60,1.72').split(','));R0,R1=map(float,os.environ.get('NR','.24,.34').split(','));d={i:d[i]*(1-SS(A,B,base[i].z)*(1-SS(R0,R1,math.hypot(base[i].x,base[i].y+.02)))) for i in d};
    print('M neck points kept',sum(base[i].z>A and abs(base[i].x)<.36 for i in mem))
P=[base[i]+N[i]*d[i] for i in mem]
if kind=='Skirt':
    # like Roblox's own skirt example: each leg cage becomes half of the skirt, meeting at the middle
    leg=set();kdv={tuple(round(q,3) for q in base[i]):i for i in mem}
    for nm in('LeftUpperLeg_OuterCage','RightUpperLeg_OuterCage','LeftLowerLeg_OuterCage','RightLowerLeg_OuterCage'):
        x=bpy.data.objects[nm]
        for v in x.data.vertices:
            i=min(mem,key=lambda k:(base[k]-x.matrix_world@v.co).length_squared)
            if (base[i]-x.matrix_world@v.co).length<.02:leg.add(i)
    print('M leg cage points',len(leg))
    CY=-.085;pol=[(math.atan2(p.y-CY,p.x),p.z,math.hypot(p.x,p.y-CY)) for p in pts];HEM=min(p.z for p in pts);TOP=max(p.z for p in pts)
    def Rk(a,z):
        z=max(HEM+.06,min(TOP-.03,z));return max((r for t,h,r in pol if abs(h-z)<.085 and abs((t-a+math.pi)%(2*math.pi)-math.pi)<.16),default=0)+.045
    bod=[(math.atan2(base[i].y-CY,base[i].x),base[i].z,math.hypot(base[i].x,base[i].y-CY)) for i in mem if abs(base[i].x)<.66 and -.75<base[i].z<.8]
    def Rb(a,z):return max((r for t,h,r in bod if abs(h-z)<.12 and abs((t-a+math.pi)%(2*math.pi)-math.pi)<.25),default=.4)
    ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
    P=[p.copy() for p in base]
    for i in mem:
        p=base[i]
        if i in leg and p.z<.1:
            w=ss(-1.42,-.96,p.z)
            if w<=0:continue
            sg=1 if p.x>0 else -1;cx=.26-.155*p.z;cyy=-.075+.02*min(0,p.z+.6)*-3
            L=math.radians(112);ang=lambda q:math.atan2(q.y-cyy,q.x*sg-cx);ph=ang(p)
            ring=[k for k in leg if base[k].x*sg>0 and abs(base[k].z-p.z)<.06]
            for s0 in(-L,L):
                if min(ring,key=lambda k:abs(ang(base[k])-s0))==i and abs(ph-s0)<.5:ph=s0*.9999
            if abs(ph)<=L:
                th=ph*90/112;a=th if sg>0 else math.pi-th;R=Rk(a,p.z);q=Vector((max(.003,math.cos(th)*R)*sg,CY+math.sin(th)*R,p.z))
            else:
                f=Rk(-math.pi/2,p.z);b=Rk(math.pi/2,p.z);t=((ph-L) if ph>0 else (ph+2*math.pi-L))/(2*math.pi-2*L);q=Vector((.003*sg,CY+b+(-f-b)*t,p.z))
            u=ss(-.27,-.08,p.z)
            if u>0:
                a=math.atan2(p.y-CY,p.x);r0=math.hypot(p.x,p.y-CY);R=(Rk(a,p.z)+.03*u)*min(1,r0/Rb(a,p.z)/.78);q=q.lerp(Vector((math.cos(a)*R,CY+math.sin(a)*R,p.z)),u)
            P[i]=p.lerp(q,w)
        elif abs(p.x)<.62 and p.z<TOP+.12 and i not in leg:
            a=math.atan2(p.y-CY,p.x);r0=math.hypot(p.x,p.y-CY);k=max(1,(Rk(a,p.z)+.03)*min(1,r0/Rb(a,p.z)/.78)/max(r0,1e-3));w=1-ss(TOP+.0,TOP+.12,p.z);k=1+(k-1)*w
            P[i]=Vector((p.x*k,CY+(p.y-CY)*k,p.z))
    d={i:(P[i]-base[i]).length for i in mem}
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
            k+=1 if h[1].dot(r)>0 else -1;q=h[0]+r*1e-5
        c+=k>0
    return c>=2
nv=len(bj.verts);outv=sum(not inside(p) for p in pts[:nv]);jt=BVHTree.FromBMesh(bj);mv=[i for i in mem if d[i]>1e-3];ds=[jt.find_nearest(P[i])[3] for i in mv]
print('M cage: outside %d of %d = %.1f%%'%(outv,nv,100*outv/nv),'push max',round(max(d.values()),2),'cage-cloth avg',round(sum(ds)/len(ds),3),'max',round(max(ds),3),'turned',sum(f.normal.dot(nf[f.index])<0 for f in bo.faces))
# ---- objects
col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(col);Z=Matrix.Rotation(math.pi,4,'Z')
def out(b,nm,mats,cloth):
    m=bpy.data.meshes.new(nm);b.transform(Z);b.to_mesh(m);x=bpy.data.objects.new(nm,m);col.objects.link(x)
    for q in mats:m.materials.append(q)
    if cloth:
        ns=[(Z.to_3x3()@Vector(q.vector)).normalized() for q in m.attributes['n0'].data];m.attributes.remove(m.attributes['n0'])
        if 'custom_normal' in m.attributes:m.attributes.remove(m.attributes['custom_normal'])
        m.normals_split_custom_set(ns)
    b2=bmesh.new();b2.from_mesh(m);print('M OBJ',nm,'tris',sum(len(f.verts)-2 for f in b2.faces),'open',sum(e.is_boundary for e in b2.edges),'dims',[round(q,3) for q in x.dimensions],'centre',[round((min(v.co[i] for v in m.vertices)+max(v.co[i] for v in m.vertices))/2,4) for i in range(3)]);return x
J=out(bj,name,list(me.materials),True);I=out(bi,name+'_InnerCage',[],False);O=out(bo,name+'_OuterCage',[],False)
for x in list(bpy.data.objects):
    if x not in(J,I,O):bpy.data.objects.remove(x)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=W+f'/{name}.blend')
def mat(c,a=1):
    m=bpy.data.materials.new('x');m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Alpha'].default_value=a;return m
I.data.materials.append(mat((.9,.6,.35)));O.data.materials.append(mat((.2,.5,1),.35))
ctr=(0,0,1) if top else (0,0,-.2) if not shoe else (-.66*mir,.1,-2.5);sc=2.6 if not shoe else 1.5
O.hide_render=True;shots(W,kind+'w',[J],ctr,sc,[(0,1,0),(0,-1,0),(-mir,0,0),(-.7*mir,.8,.5)]);O.hide_render=False;shots(W,kind+'c',[J],ctr,sc,[(0,1,0),(0,-1,0),(-mir,0,0),(-.7*mir,.8,.5)])
