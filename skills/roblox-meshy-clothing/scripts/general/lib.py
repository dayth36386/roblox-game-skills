import bpy,bmesh,math
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
def start(src,keep=1,tex=1024,out='.',name='X'):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=src)
    o=[x for x in bpy.data.objects if x.type=='MESH'][0];o.name=name;o.data.name=name
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    if keep<1:
        m=o.modifiers.new('d','DECIMATE');m.ratio=keep;m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
    at=o.data.attributes.new('n0','FLOAT_VECTOR','CORNER')
    for i,c in enumerate(o.data.corner_normals):at.data[i].vector=c.vector
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=bm.faces);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-6);bmesh.ops.triangulate(bm,faces=bm.faces);bm.normal_update()
    return o,bm
class Closer:
    def __init__(s,bm):
        s.bm=bm;s.uv=bm.loops.layers.uv.active;s.nl=bm.loops.layers.float_vector['n0'];s.uvof={};s.clean()
    def clean(s):
        bm=s.bm;bad=[e for e in bm.edges if len(e.link_faces)>2 or (len(e.link_faces)==2 and not e.is_contiguous)]
        if bad:bmesh.ops.split_edges(bm,edges=bad)
        sp=0
        for v in list(bm.verts):
            if not v.link_faces:bm.verts.remove(v);continue
            while True:
                fs=set(v.link_faces);st=[next(iter(fs))];grp=set(st)
                while st:
                    f=st.pop()
                    for e in f.edges:
                        if v in e.verts:
                            for g in e.link_faces:
                                if g not in grp:grp.add(g);st.append(g)
                if grp==fs:break
                nv=bm.verts.new(v.co)
                for f in grp:
                    vs=[nv if x is v else x for x in f.verts];us=[(k[s.uv].uv.copy(),k[s.nl].copy()) for k in f.loops]
                    bm.faces.remove(f);g=bm.faces.new(vs);g.smooth=True
                    for k,(u,q) in zip(g.loops,us):k[s.uv].uv=u;k[s.nl]=q
                sp+=1
        for e in [e for e in bm.edges if not e.link_faces]:bm.edges.remove(e)
        for v in [v for v in bm.verts if not v.link_edges]:bm.verts.remove(v)
        bm.normal_update();return len(bad),sp
    def loops(s):
        nx={}
        for e in s.bm.edges:
            if e.is_boundary:
                l=e.link_loops[0];assert l.link_loop_next.vert not in nx;nx[l.link_loop_next.vert]=l.vert
        out=[]
        while nx:
            a=next(iter(nx));c=[a];b=nx.pop(a)
            while b is not a:c.append(b);b=nx.pop(b)
            out.append(c)
        for c in out:
            for v in c:
                if v not in s.uvof:s.uvof[v]=next(l[s.uv].uv.copy() for e in v.link_edges if e.is_boundary for l in e.link_faces[0].loops if l.vert is v)
        return sorted(out,key=len,reverse=True)
    def loops_with(s,ring):
        r=set(ring)
        for v in ring:s.uvof.setdefault(v,Vector((0,0)))
        return [L for L in s.loops() if L[0] in r]
    def mk(s,vs,uv=None):
        f=s.bm.faces.new(vs);f.smooth=True;f.normal_update()
        for l in f.loops:l[s.uv].uv=uv if uv is not None else s.uvof[l.vert];l[s.nl]=f.normal
        return f
    def fan(s,c,uv=None,off=.002):
        P=[v.co for v in c];n=len(c);q=s.bm.verts.new(sum(P,Vector())/n);nr=sum((P[i].cross(P[(i+1)%n]) for i in range(n)),Vector())
        if nr.length:q.co+=nr.normalized()*off
        s.uvof[q]=sum((s.uvof[v] for v in c),Vector((0,0)))/n;return [s.mk((c[i],c[(i+1)%n],q),uv) for i in range(n)]
    def fill(s,c,uv=None):
        n=len(c);P=[v.co for v in c];inf=1e9;bm=s.bm
        ok=lambda i,j:(j-i in(1,n-1)) or bm.edges.get((c[i],c[j])) is None
        D=[[0]*n for _ in c];K=[[0]*n for _ in c]
        for g in range(2,n):
            for i in range(n-g):
                j=i+g;best=inf;bk=-1
                if ok(i,j):
                    for k in range(i+1,j):
                        if D[i][k]>=inf or D[k][j]>=inf:continue
                        q=D[i][k]+D[k][j]+(P[k]-P[i]).cross(P[j]-P[i]).length
                        if q<best:best=q;bk=k
                D[i][j]=best;K[i][j]=bk
        if D[0][n-1]>=inf or (n==3 and bm.faces.get(c) is not None):return s.fan(c,uv)
        st=[(0,n-1)];F=[]
        while st:
            i,j=st.pop()
            if j-i<2:continue
            k=K[i][j];F.append(s.mk((c[i],c[k],c[j]),uv));st+=[(i,k),(k,j)]
        return F
    def bridge(s,A,B,uv=None):
        """A in fill order, B any order of ring; shortest rungs"""
        turn=lambda R:sum(((R[i].co-sum((v.co for v in R),Vector())/len(R)).cross(R[(i+1)%len(R)].co-sum((v.co for v in R),Vector())/len(R)) for i in range(len(R))),Vector()).normalized()
        if turn(A).dot(turn(B))<0:B=B[::-1]
        nA,nB=len(A),len(B);k=min(range(nB),key=lambda i:(B[i].co-A[0].co).length);B=B[k:]+B[:k]
        I=1e9;D=[[I]*(nB+1) for _ in range(nA+1)];P=[[0]*(nB+1) for _ in range(nA+1)];D[0][0]=0
        for i in range(nA+1):
            for j in range(nB+1):
                if i==j==0:continue
                d=(A[i%nA].co-B[j%nB].co).length;x=D[i-1][j] if i else I;y=D[i][j-1] if j else I
                D[i][j]=min(x,y)+d;P[i][j]=0 if x<=y else 1
        i,j=nA,nB;F=[]
        while i or j:
            if P[i][j]==0:t=(A[i-1],A[i%nA],B[j%nB]);i-=1
            else:t=(B[j%nB],B[j-1],A[i%nA]);j-=1
            F.append(s.mk(t,uv))
        return F,B
    def bridge2(s,A,B,uv=None,off=.004):
        """both in fill order, via a copy of B so no edge is shared twice"""
        N=[]
        for v in B:
            n=sum((f.normal for f in v.link_faces),Vector());n=n.normalized() if n.length else n
            q=s.bm.verts.new(v.co-n*off);s.uvof[q]=s.uvof[v];N.append(q)
        F=[];k=len(B)
        for i in range(k):
            a,b,c,d=B[i],B[(i+1)%k],N[(i+1)%k],N[i];F+=[s.mk((a,b,c),uv),s.mk((a,c,d),uv)]
        G,_=s.bridge(A,N[::-1],uv);return F+G
    def stat(s,tag):
        b=s.bm;print('M',tag,'tris',len(b.faces),'open',sum(e.is_boundary for e in b.edges),'nonman',sum(not e.is_manifold for e in b.edges),'flipped',sum(e.is_manifold and not e.is_contiguous for e in b.edges))
def visible(bm,nd=260):
    T=BVHTree.FromBMesh(bm);dirs=[]
    for i in range(nd):
        z=1-2*(i+.5)/nd;a=i*2.39996;r=math.sqrt(1-z*z);dirs.append(Vector((r*math.cos(a),r*math.sin(a),z)))
    bm.faces.ensure_lookup_table();out=[]
    for f in bm.faces:
        n=f.normal;k=0
        for c in [f.calc_center_median()]+[f.calc_center_median().lerp(v.co,.7) for v in f.verts]:
            for d in dirs:
                if d.dot(n)>.08 and T.ray_cast(c+n*2e-4,d)[0] is None:k+=1
                if k>2:break
            if k>2:break
        out.append(k)
    return out
def finish(o,bm,uvclamp=True):
    uv=bm.loops.layers.uv.active
    for f in bm.faces:
        for l in f.loops:l[uv].uv=[min(1,max(0,c)) for c in l[uv].uv]
    bm.to_mesh(o.data);me=o.data;ns=[Vector(d.vector).normalized() for d in me.attributes['n0'].data];me.attributes.remove(me.attributes['n0'])
    if 'custom_normal' in me.attributes:me.attributes.remove(me.attributes['custom_normal'])
    me.normals_split_custom_set(ns)
def textures(o,name,size=1024):
    for m in o.data.materials:
        m.name=name
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image:
                i=n.image;k=i.name.split('.')[0].split('texture_0')[-1].strip('_');i.name=name+'_'+{'':'ALB','normal':'NOR','roughness':'RGH','metallic':'MTL'}[k]+'.png'
                if max(i.size)>size:i.scale(size,size)
                i.pack()
def shots(W,tag,objs,c,scale,views,cull=True):
    s=bpy.context.scene;s.world=bpy.data.worlds.new('w');s.world.use_nodes=True;b=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');b.inputs[0].default_value=(.85,.9,1,1);b.inputs[1].default_value=float(__import__('os').environ.get('WB','1.2'))
    for o in objs:
        for m in o.data.materials:m.use_backface_culling=cull
    cam=bpy.data.objects.new('cc',bpy.data.cameras.new('cc'));s.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=scale
    s.render.engine='BLENDER_EEVEE';s.render.resolution_x=s.render.resolution_y=500;s.view_settings.view_transform='Standard'
    for i,v in enumerate(views):
        v=Vector(v).normalized();cam.location=Vector(c)+v*9;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();s.render.filepath=f'{W}/{tag}{i}.png';bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
