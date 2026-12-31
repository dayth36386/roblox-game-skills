import sys,os;sys.path.insert(0,os.getcwd())
from lib import *
W=os.getcwd();D=os.path.expanduser('~/Desktop/')
P=lambda a:D+a+'_fbx/'+a+'.fbx'
import numpy as np
def flat(o,want):
    """texture spot whose neighbourhood is even and closest to the wanted colour"""
    i=next(n.image for m in o.data.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and 'normal' not in n.image.name and 'rough' not in n.image.name and 'metal' not in n.image.name)
    w,h=i.size;a=np.array(i.pixels[:],dtype=np.float32).reshape(h,w,4)[...,:3];k=w//64
    g=a[:h//k*k,:w//k*k].reshape(h//k,k,w//k,k,3);m=g.mean((1,3));s=g.std((1,3)).sum(-1);c=np.abs(m-np.array(want)).sum(-1)+4*s
    y,x=np.unravel_index(c.argmin(),c.shape);print('M flat',o.name,want,'->',m[y,x].round(2),'uneven',s[y,x].round(3));return Vector(((x+.5)*k/w,(y+.5)*k/h))
def done(o,bm,c,views,scale=1.1,ctr=(0,0,0)):
    c.stat(o.name+' closed')
    from collections import Counter
    z=[f for f in bm.faces if f.calc_area()<1e-9];print('M zero area',len(z))
    finish(o,bm);textures(o,o.name);bpy.ops.wm.save_as_mainfile(filepath=W+f'/{o.name}_c.blend');shots(W,o.name,[o],ctr,scale,views)
which=sys.argv[-1]
if 'B' in which:
    o,bm=start(P('Meshy_AI_Roblox_Bow_Accessory_20261219_texture'),name='HeartBow');pink=flat(o,(.95,.3,.65));c=Closer(bm)
    for L in c.loops():c.fill(L,pink if len(L)>8 else c.uvof[L[0]].copy())
    done(o,bm,c,[(0,-1,0),(0,1,0),(1,0,0),(-.6,-.5,.8)])
if 'S' in which:
    o,bm=start(P('Meshy_AI_Roblox_Platform_Shoe_20261219_texture'),keep=.49,name='PlatformShoe');sock=flat(o,(.93,.78,.87));blk=flat(o,(.06,.06,.07));c=Closer(bm);Ls=c.loops();print('M loops',[(len(L),round(sum(v.co.z for v in L)/len(L),2),round(max(v.co.x for v in L)-min(v.co.x for v in L),2)) for L in Ls])
    top=[L for L in Ls if sum(v.co.z for v in L)/len(L)>.28 and max(v.co.x for v in L)-min(v.co.x for v in L)>.25]
    top.sort(key=lambda L:sum(v.co.z for v in L)/len(L));print('M frill loops',[len(L) for L in top])
    if len(top)==2:c.bridge2(top[0],top[1],blk);Ls=[L for L in Ls if L not in top]
    for L in Ls:c.fill(L,blk if max(v.co.z for v in L)<.2 else sock)
    done(o,bm,c,[(0,-1,0),(0,1,0),(1,0,0),(-.6,-.5,.8)])
if 'K' in which:
    o,bm=start(P('Meshy_AI_Roblox_Pleated_Skirt_Textured_20261219_texture'),keep=.565,name='PleatedSkirt');dark=flat(o,(.1,.08,.12));pink=flat(o,(.95,.3,.65))
    bmesh.ops.remove_doubles(bm,verts=list({v for e in bm.edges if e.is_boundary for v in e.verts}),dist=1e-5);bm.normal_update()
    vis=visible(bm);bm.faces.ensure_lookup_table();hid={f for f,v in zip(bm.faces,vis) if v==0};seen=set();kill=[]
    for f in hid:
        if f in seen:continue
        st=[f];seen.add(f);g=[]
        while st:
            a=st.pop();g.append(a)
            for e in a.edges:
                for q in e.link_faces:
                    if q in hid and q not in seen:seen.add(q);st.append(q)
        ce=sum((q.calc_center_median() for q in g),Vector())/len(g)
        if any(q.calc_center_median().z<.04 for q in g) and len(g)>=4:kill+=g
    # bits of the hidden roof that show through tears: facing up, under the cone, inside it
    print('M hidden',len(hid),'removed',len(kill));bmesh.ops.delete(bm,geom=kill,context='FACES');c=Closer(bm)
    def comp():
        sn=set();out=[]
        for f in bm.faces:
            if f in sn:continue
            st=[f];sn.add(f);g=[]
            while st:
                a=st.pop();g.append(a)
                for e in a.edges:
                    for q in e.link_faces:
                        if q not in sn:sn.add(q);st.append(q)
            out.append(g)
        return sorted(out,key=len,reverse=True)
    for g in comp()[:12]:
        vs={v for f in g for v in f.verts};print('M part',len(g),[(round(min(v.co[i] for v in vs),2),round(max(v.co[i] for v in vs),2)) for i in range(3)],'loops',[len(L) for L in c.loops() if L[0] in vs])
    bm.to_mesh(o.data);bpy.ops.wm.save_as_mainfile(filepath=W+'/skirt_open.blend')
    for g in comp():
        if len(g)<8:bmesh.ops.delete(bm,geom=g,context='FACES')
    for v in [v for v in bm.verts if not v.link_edges]:bm.verts.remove(v)
    main=comp()[0];mv={v for f in main for v in f.verts};T=BVHTree.FromPolygons([v.co.copy() for v in bm.verts],[]) if 0 else None
    tb=bmesh.new();mp={v:tb.verts.new(v.co) for v in mv}
    for f in main:tb.faces.new([mp[v] for v in f.verts])
    T=BVHTree.FromBMesh(tb);Ls=c.loops();mz=lambda L:sum(v.co.z for v in L)/len(L)
    big=[L for L in Ls if L[0] in mv and len(L)>60];assert len(big)==3,[len(L) for L in big]
    big.sort(key=mz);hem=big[0];rest=big[1:];print('M hem',len(hem),round(mz(hem),2),'others',[(len(L),round(mz(L),2)) for L in rest])
    rim=min(rest,key=mz);top=max(rest,key=mz)
    if len(rim)<len(top):pass
    c.bridge2(rim,top,dark,off=.006)
    # lining: 28-sided cone just inside the cloth, from the hem to the waistband
    K=28;cy=(min(v.co.y for v in hem)+max(v.co.y for v in hem))/2
    def rad(a,z):
        r=[]
        for da in(-.09,-.045,0,.045,.09):
            for dz in(-.02,0,.02):
                d=Vector((math.cos(a+da),math.sin(a+da),0));t=.0;org=Vector((0,cy*.0+.01,z+dz));h=T.ray_cast(org,d)
                if h[0]:r.append(h[3])
        return min(r) if r else .3
    rings=[]
    for z in(-.19,-.06,.1,.29):
        R=[rad(2*math.pi*i/K,z) for i in range(K)];R=[min(R[i],(R[i-1]+R[(i+1)%K])/2*1.02) for i in range(K)]
        rings.append([bm.verts.new((math.cos(2*math.pi*i/K)*(r-.018),.01+math.sin(2*math.pi*i/K)*(r-.018),z)) for i,r in enumerate(R)])
    F,B=c.bridge(hem,rings[0],pink)
    for a,b in zip(rings,rings[1:]):
        # continue with the winding the previous strip needs: walk the open loop itself
        L=next(L for L in c.loops_with(a));c.bridge(L,b,dark)
    L=next(L for L in c.loops_with(rings[-1]));c.fan(L,dark)
    for L in c.loops():c.fill(L,dark)
    done(o,bm,c,[(0,-1,0),(0,1,0),(1,0,0),(.3,-.8,-.8),(0,-.3,-1),(-.6,-.5,.8)])
if 'Q' in which:
    o,bm=start(P('Meshy_AI_Roblox_Qipao_Corset_Top_20261219_texture'),keep=.49,name='QipaoCorset');dark=flat(o,(.08,.08,.09));c=Closer(bm);Ls=c.loops();print('M loops',len(Ls),[len(L) for L in Ls[:12]])
    hem=Ls[0];K=24;T=BVHTree.FromBMesh(bm);cy=.03
    def rad(a,z):
        r=[]
        for da in(-.06,0,.06):
            h=T.ray_cast(Vector((0,cy,z)),Vector((math.cos(a+da),math.sin(a+da),0)))
            if h[0]:r.append(h[3])
        return min(r) if r else None
    rings=[]
    for z in(-.36,-.25):
        R=[rad(2*math.pi*i/K,z) for i in range(K)];ok=[r for r in R if r];R=[r or min(ok) for r in R]
        R=[min(R[i],R[i-1]*1.1,R[(i+1)%K]*1.1) for i in range(K)]
        rings.append([bm.verts.new((math.cos(2*math.pi*i/K)*(r-.014),cy+math.sin(2*math.pi*i/K)*(r-.014),z)) for i,r in enumerate(R)])
    c.bridge(hem,rings[0],dark);c.bridge(c.loops_with(rings[0])[0],rings[1],dark);c.fan(c.loops_with(rings[1])[0],dark)
    for L in c.loops():c.fill(L)
    done(o,bm,c,[(0,-1,0),(0,1,0),(1,0,0),(.4,-.8,-.8)])
