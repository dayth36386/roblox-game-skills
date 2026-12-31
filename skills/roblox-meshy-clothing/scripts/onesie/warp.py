import bpy,bmesh,math,os,sys
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.abspath('../w'));sys.path.insert(0,os.getcwd())
from lib import shots
from lab import label,CX
W=os.getcwd();E=os.environ.get
bpy.ops.wm.open_mainfile(filepath='mid.blend');o=bpy.data.objects['Mesh_0'];me=o.data
with bpy.data.libraries.load('../tpl/x/Combined_Templates/Combined-Template.blend') as(a,b):b.objects=['YourClothingName_InnerCage']
IC=b.objects[0];bi=bmesh.new();bi.from_mesh(IC.data);bi.transform(IC.matrix_world);bi.normal_update();BT=BVHTree.FromBMesh(bi)
def pw(z,K):
    for (a,A),(b,B) in zip(K,K[1:]):
        if z<=b or (b,B)==K[-1]:
            if z<a and (a,A)!=K[0]:continue
            return A+(z-a)*(B-A)/(b-a)
TK=[(-.46,-.30),(-.10,.30),(.22,1.38),(.36,1.64)];HK=[(.36,1.64),(.80,2.56),(1.0,2.88)]
ST=float(E('ST','1.7'));SR=float(E('SR','1.9'))
def rot(u,v):
    u=u.normalized();v=v.normalized();c=u.cross(v)
    if c.length<1e-6:return Matrix.Identity(3)
    return Matrix.Rotation(math.acos(max(-1,min(1,u.dot(v)))),3,c.normalized())
def seg(p,S,Ee,T0,T1,kr,k0=None,k1=None):
    u=(Ee-S);L=u.length;u/=L;q=p-S;t=q.dot(u)/L;r=q-u*(q.dot(u));D=T1-T0;dn=D.normalized()
    if t<0 and k0:base=T0+dn*(t*L*k0)
    elif t>1 and k1:base=T1+dn*((t-1)*L*k1)
    else:base=T0+D*t
    return base+rot(u,D)@(r*kr)
def torso(p):x=p.x-CX;return Vector((x*ST,(p.y+.09)*1.45-.08,pw(p.z,TK)))
def head(p):x=p.x-CX;return Vector((x*1.55,(p.y+.055)*1.6-.135,pw(p.z,HK)))
def arm(p,s):return seg(p,Vector((CX+s*.26,-.05,.20)),Vector((CX+s*.535,-.05,-.17)),Vector((s*.47,-.012,1.379)),Vector((s*1.35,-.193,.121)),SR,1.8,None)
H0,A0=Vector((.312,-.063,-.123)),Vector((.651,.074,-2.75))
def legaxis(z,s):f=(z-H0.z)/(A0.z-H0.z);q=H0.lerp(A0,f);return Vector((s*q.x,q.y,q.z))
def leg(p,s):return seg(p,Vector((CX+s*.19,-.07,-.44)),Vector((CX+s*.19,-.07,-.71)),legaxis(-.30,s),legaxis(-2.58,s),SR,1.7,2.0)
def shoe(p,s):
    c=Vector((CX+s*.205,-.115,-.83));t=Vector((s*.672,-.17,-2.80));d=p-c;return t+Vector((d.x*1.6,d.y*2.6,d.z*2.0))
TA=Vector((CX+.05,.17,-.45))
def tail(p):return torso(TA)+(p-TA)*2.0
F={'torso':torso,'head':head,'armL':lambda p:arm(p,-1),'armR':lambda p:arm(p,1),'legL':lambda p:leg(p,-1),'legR':lambda p:leg(p,1),'shoeL':lambda p:shoe(p,-1),'shoeR':lambda p:shoe(p,1),'tail':tail}
bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
lab=[label(v.co) for v in bm.verts];NL=list(F)
w=[{l:1.} for l in lab];nb=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for it in range(int(E('IT','14'))):
    N=[]
    for i in range(len(w)):
        if lab[i]=='tail':N.append(w[i]);continue
        d={}
        for k,x in w[i].items():d[k]=d.get(k,0)+.4*x
        for j in nb[i]:
            for k,x in w[j].items():
                if k!='tail':d[k]=d.get(k,0)+.6*x/len(nb[i])
        s=sum(d.values());N.append({k:x/s for k,x in d.items() if x/s>.01})
    w=N
P=[sum((F[k](v.co)*x for k,x in w[i].items()),Vector())/sum(w[i].values()) for i,v in enumerate(bm.verts)]
for v,p in zip(bm.verts,P):v.co=p
bm.normal_update()
M=float(E('M','.035'))
RD=[Vector(r).normalized() for r in((.93,.31,.21),(-.27,.91,.33),(.19,-.35,.92))]
def inside(p):
    c=0
    for r in RD:
        q=p.copy();k=0
        for _ in range(40):
            h=BT.ray_cast(q,r)
            if h[0] is None:break
            k+=1;q=h[0]+r*1e-5
        c+=k%2
    return c>=2
def sd(p):
    h=BT.find_nearest(p);d=p-h[0];s=d.dot(h[1])
    if s<0 and not inside(p):s=-s
    n=h[1] if s>=0 or d.length<1e-6 else -d.normalized()
    if s>=0 and d.length>1e-6:n=d.normalized()
    return (d.length if s>=0 else -d.length),n
bad=lambda:sum(1 for v in bm.verts if -.25<sd(v.co)[0]<.005)
print('M under skin before',bad());P0=[v.co.copy() for v in bm.verts]
ins=[(v.index,sd(v.co)[0]) for v in bm.verts if lab[v.index]=='shoeL' and sd(v.co)[0]<0]
print('M shoeL inside',len(ins),sum(lab[v.index]=='shoeL' for v in bm.verts))
for i,d in sorted(ins,key=lambda t:t[1])[:8]:
    p=bm.verts[i].co;h=BT.find_nearest(p);print('M  in',[round(c,3) for c in p],round(d,3),'near',[round(c,3) for c in h[0]],[round(c,2) for c in h[1]])
for it in range(10):
    D={}
    for v in bm.verts:
        s,n=sd(v.co);D[v]=n*(M-s) if -.25<s<M and lab[v.index]!='tail' else Vector()
    for _ in range(4):
        D={v:(D[v] if D[v].length>1e-6 else Vector()).lerp(sum((D[e.other_vert(v)] for e in v.link_edges),Vector())/len(v.link_edges),.4) for v in bm.verts}
    for v in bm.verts:v.co+=D[v]
bm.normal_update();print('M under skin after',bad())
mv=sorted(((v.co-P0[v.index]).length,v.index) for v in bm.verts)[::-1]
print('M push top',[(round(d,3),lab[i],[round(c,2) for c in P0[i]]) for d,i in mv[:12]])
print('M low',[(lab[v.index],[round(c,2) for c in v.co]) for v in bm.verts if v.co.z<-3.04][:10],sum(v.co.z<-3.04 for v in bm.verts))
bm.to_mesh(me);me.update()
lo=[min(v.co[i] for v in me.vertices) for i in range(3)];hi=[max(v.co[i] for v in me.vertices) for i in range(3)];print('M box',[round(x,2) for x in lo],[round(x,2) for x in hi])
bpy.ops.wm.save_as_mainfile(filepath=W+'/warp.blend')
IC2=bpy.data.objects.new('ic',IC.data.copy());bpy.context.scene.collection.objects.link(IC2);IC2.matrix_world=IC.matrix_world
m=bpy.data.materials.new('g');m.use_nodes=True;IC2.data.materials.clear();IC2.data.materials.append(m)
IC2.location.x+=3.6
shots(W,'w',[o],(1.8,0,-.25),6.6,[(0,-1,0),(1,0,0),(0,1,0)])
