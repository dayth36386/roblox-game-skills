"""Map models by code in stock Blender: thin and jointed shapes, one mesh per Roblox material, painted vertex colours.
No baked picture, so walls stay sharp at any size, and one model can carry its own colliders, lamps, seats, doors and prompts.

A project's models.py looks like this (run it with draw.py, never by hand):

    import sys; sys.path.insert(0, "<skill>/scripts")
    from nature import *                       # brings mapkit, building and nature
    @model(group="Props")
    def Bench(K):
        K.box((0, 0, 1.4), (2.6, .7, .12), "wood")          # centre, HALF sizes, tag; yaw= tilt= roll= in radians
        for x in (-2.1, 2.1): K.box((x, 0, .7), (.16, .6, .7), "dark")
        K.solid((0, 0, .75), (2.6, .7, .75)); K.seat((-1.2, 0, 1.6)); K.seat((1.2, 0, 1.6))
    main()

One unit is one stud. The front of a model faces -Y (it becomes -Z in Roblox). +Z is up, the ground is z = 0.
A tag is a name in T: (Roblox material, colour). map.json "palette" changes or adds tags for the theme.
Fabric is the material that is drawn from both sides: leaves, cloth, paper, rope. Everything else needs a real back.

Kit methods
  box(c, half, tag, yaw, tilt, bev, var, roll)   lathe([(radius, z)...], tag, c, sides)   tube(points, [radii], tag, sides)
  grid(fn(u,v)->point, nu, nv, tag or fn(i,j)->tag, thickness)   raw(points, faces, tag, shade)   pillow(c, half, tag, yaw, trim)
  rug(c, sx, sy, yaw, four tags)   merge(other, at, yaw, scale)
  solid(c, half, yaw, "" | "w" wedge rising to +Y | "c" cylinder)   lamp(p, range, brightness, hex)   fire(p, size, range, brightness)
  seat(p, yaw)   door_at(p, outward, half width)   act(action, text, p, range, hold)   foot(half x, half y, c)   crown()
  room: a second Kit for what is inside. It is saved as <name>_in and hidden in the game when nobody is near."""
import json, math, os, sys, time, zlib
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector
T0, TAU = time.time(), 2 * math.pi
V = lambda *a: np.array(a, np.float32)
rng = np.random.default_rng(3)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)

def say(*a):
    print(*a, f"[{time.time() - T0:.1f}s]", flush=True)

def curve(pts, n=24):
    """a smooth line through the points (Catmull-Rom): n points along it"""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for u in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(u)
        t = u - i
        a, b, c, d = p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)

def noise(P, scale=1.0, octaves=3, seed=0):
    """0..1 per point"""
    r = np.random.default_rng(seed)
    table, out, amp, total = r.random((32, 32, 32)).astype(np.float32), np.zeros(len(P), np.float32), 1.0, 0.0
    for o in range(octaves):
        q = P * scale * 2 ** o + 7.3 * o + 100
        i = np.floor(q).astype(int)
        f = q - i
        f = f * f * (3 - 2 * f)
        v = 0
        for k in range(8):
            b = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
            w = np.prod(np.where(b, f, 1 - f), axis=1)
            j = (i + b) % 32
            v = v + w * table[j[:, 0], j[:, 1], j[:, 2]]
        out += v * amp
        total += amp
        amp *= .5
    return out / total

def make(name, p, faces):
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.asarray(p, float).tolist(), [], faces)
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    return o

def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def points(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)

def normals(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("normal", a)
    return a.reshape(-1, 3)


# ---------------------------------------------------------------- the project this model belongs to
def _project():
    d = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1] if "-P" in sys.argv else sys.argv[0]))
    while not os.path.exists(os.path.join(d, "map.json")):
        if os.path.dirname(d) == d: raise SystemExit("no map.json above the models: make the project with new.py")
        d = os.path.dirname(d)
    return d
ROOT = _project(); MAP = json.load(open(os.path.join(ROOT, "map.json"), encoding="utf-8")); OUT = os.path.join(ROOT, "out"); os.makedirs(OUT, exist_ok=True)
MATERIALS = set("Plastic SmoothPlastic Neon Wood WoodPlanks Marble Basalt Slate CrackedLava Concrete Limestone Granite Pavement Brick Pebble Cobblestone Rock Sandstone CorrodedMetal DiamondPlate Foil Metal Grass LeafyGrass Sand Fabric Snow Mud Ground Asphalt Salt Ice Glacier Glass ForceField Cardboard Carpet CeramicTiles ClayRoofTiles RoofShingles Leather Plaster Rubber".split())
# tag: (Roblox material, colour). A theme overrides these in map.json; the names stay, so every recipe keeps working
T = {
    "plaster": ("Plaster", "E6DCCB"), "plasterin": ("Plaster", "EFE6D6"), "white": ("Plaster", "F4F0E8"), "roof": ("Plaster", "D8CDB8"), "paper": ("Fabric", "F5EBD2"), "accent": ("Plaster", "B4523A"), "accent2": ("Plaster", "3E7FA6"), "trim": ("Plaster", "DDA548"),
    "wood": ("Wood", "A07048"), "wood2": ("Wood", "C99C68"), "dark": ("Wood", "6C4C36"), "plank": ("WoodPlanks", "BC936A"), "paint": ("Wood", "4C87A0"),
    "stone": ("Limestone", "C6C0B2"), "stone2": ("Limestone", "ADA698"), "stone3": ("Limestone", "D9D3C4"), "rock": ("Slate", "8F8E8A"), "brick": ("Brick", "A8664C"), "cobble": ("Cobblestone", "9A958C"), "slate": ("Slate", "6B7078"), "sand": ("Sandstone", "D8B07A"),
    "tile": ("ClayRoofTiles", "B4573A"), "tile2": ("Concrete", "8E4430"), "shingle": ("RoofShingles", "6E5646"), "thatch": ("Fabric", "C2A05C"),
    "clay": ("Concrete", "B9683C"), "clay2": ("Concrete", "8F4A2C"), "claypale": ("Concrete", "D9B48A"), "soil": ("Ground", "7A5438"), "coal": ("Concrete", "2A2220"), "snow": ("Snow", "F2F6FA"),
    "red": ("Fabric", "A83232"), "cream": ("Fabric", "EFE0C0"), "gold": ("Fabric", "D79A35"), "blue": ("Fabric", "2F5F8E"), "teal": ("Fabric", "2C7C7C"), "purple": ("Fabric", "6E3F70"), "rope": ("Fabric", "C3A36C"), "straw": ("Fabric", "B98F52"), "hay": ("Fabric", "D2AE58"),
    "brass": ("Metal", "B4884C"), "iron": ("Metal", "4A4444"), "copper": ("Metal", "B06A3C"), "steel": ("Metal", "9AA2AA"), "glass": ("Glass", "9FD0D8"), "tea": ("Glass", "B0782A"),
    "glow": ("Neon", "A8642E"), "glowr": ("Neon", "8A3216"), "glowb": ("Neon", "3C7C90"),                # Neon blooms: keep these much darker than the light you want
    "leaf": ("Fabric", "5F9440"), "leaf2": ("Fabric", "8DBB54"), "leaf3": ("Fabric", "3E7440"), "dry": ("Fabric", "B7A254"), "bark": ("Wood", "8C6A4A"), "bark2": ("Wood", "B8926A"), "pink": ("Fabric", "D8508A"), "pinkl": ("Fabric", "F09ABA"), "petal": ("Fabric", "F6ECDC"), "yellow": ("Fabric", "F0C040"),
    "orange": ("Concrete", "E08A34"), "lemon": ("Concrete", "E8CC4A"), "tomato": ("Concrete", "C4392C"), "melon": ("Concrete", "5E8A3E")}
for _k, _v in MAP.get("palette", {}).items():
    if _v[0] not in MATERIALS: raise SystemExit(f"map.json palette {_k}: Roblox has no material {_v[0]}")
    T[_k] = (_v[0], _v[1].lstrip("#"))
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
SHADOW = rgb(MAP.get("shadow", "705454"))       # colour of the painted shade in corners: warm for sun, blue for snow, green for forest


# ---------------------------------------------------------------- the kit
class Kit:
    def __init__(s):
        s.v = []; s.f = []; s.t = []; s.names = ["base"]; s.c = []; s.mul = []; s.k = 1.; s.sph = []                    # shape
        s.col = []; s.lights = []; s.seats = []; s.fires = []; s.doors = []; s.acts = []; s.feet = []; s.tall = False; s._room = None   # what the game needs
    @property
    def room(s):
        if s._room is None: s._room = Kit()
        return s._room
    def raw(s, V_, F, tag, mul=None):
        n = len(s.v); s.v += [tuple(map(float, p)) for p in V_]; s.f += [tuple(i + n for i in f) for f in F]
        tags = tag if isinstance(tag, list) else [tag] * len(V_)
        for t in tags:
            if t not in s.names: s.names.append(t)
            s.t.append(s.names.index(t))
        s.c += [[s.t[i + n] for i in f] for f in F]; m = mul if mul is not None else s.k
        s.mul += list(m) if isinstance(m, (list, np.ndarray)) else [m] * len(F)
    def sheet(s,V_,F,tags):
        n=len(s.f); s.raw(V_,F,tags[0])
        for k,t in enumerate(tags):
            if t not in s.names: s.names.append(t)
            s.c[n+k]=[s.names.index(t)]*len(F[k])
    def grid(s,fn,nu,nv,tag,both=0.):
        """fn(u,v)->point; tag: name or function(iu,iv)->name per cell; both: thickness, adds the back"""
        def one(off,flip):
            P=np.array([[fn(i/nu,j/nv) for j in range(nv+1)] for i in range(nu+1)],float)
            if off:
                N=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9); P=P-N*off
            ix=lambda i,j:i*(nv+1)+j; F=[((ix(i,j),ix(i+1,j),ix(i+1,j+1),ix(i,j+1))[::-1] if flip else (ix(i,j),ix(i+1,j),ix(i+1,j+1),ix(i,j+1))) for i in range(nu) for j in range(nv)]
            if callable(tag): s.sheet(P.reshape(-1,3),F,[tag(i,j) for i in range(nu) for j in range(nv)])
            else: s.raw(P.reshape(-1,3),F,tag)
        one(0,False)
        if both: one(both,True)
    def tube(s,pts,r,tag,sides=10,cap=True):
        pts=np.asarray(pts,float); r=np.interp(np.linspace(0,1,len(pts)),np.linspace(0,1,np.size(r)),np.atleast_1d(r)); T=np.gradient(pts,axis=0); A=np.array([0,0,1.]) if abs(unit(T[0])[2])<.9 else np.array([1.,0,0]); V_=[]
        for p,t,q in zip(pts,T,r):
            t=unit(t); x=unit(np.cross(A,t)); y=np.cross(t,x); A=y if abs(t@y)<.9 else A
            V_+=[p+q*(x*math.cos(a)+y*math.sin(a)) for a in np.arange(sides)/sides*TAU]
        n=len(pts); F=[(i*sides+k,i*sides+(k+1)%sides,(i+1)*sides+(k+1)%sides,(i+1)*sides+k) for i in range(n-1) for k in range(sides)]
        if cap: F+=[tuple(range(sides))[::-1],tuple((n-1)*sides+k for k in range(sides))]
        s.raw(V_,F,tag)
    def box(s,c,h,tag,yaw=0.,tilt=0.,bev=.0,var=.05,roll=0.,segs=1):
        c,h=np.array(c,float),np.array(h,float); b=min(bev or min(min(h)*.22,.12),min(h)*.6); R=np.array(Matrix.Rotation(yaw,3,"Z")@Matrix.Rotation(tilt,3,"X")@Matrix.Rotation(roll,3,"Y"))
        m=bmesh.new(); bmesh.ops.create_cube(m,size=2); bmesh.ops.scale(m,vec=h,verts=m.verts)
        if min(h)>.075 or bev: bmesh.ops.bevel(m,geom=m.edges[:],offset=b,segments=segs,affect="EDGES",profile=.5)
        m.verts.index_update(); k=s.k*(1+rng.uniform(-var,var))
        m.normal_update(); mu=[k if max(abs(x) for x in f.normal)>.98 else k*1.10 for f in m.faces]; s.raw([R@np.array(v.co)+c for v in m.verts],[[v.index for v in f.verts] for f in m.faces],tag,mu); m.free()
    def lathe(s,prof,tag,c=(0,0,0),sides=0,fine=0,cap=True,flip=False):
        if fine: p=np.array([(a,b,0) for a,b in prof]); prof=[(q[0],q[1]) for q in curve(p,fine)]
        big=max(a for a,_ in prof); lim=8 if big<.16 else 10 if big<.4 else 14 if big<.9 else 20 if big<2 else 40; sides=min(sides or lim,lim)
        V_=[(c[0]+max(r,.004)*math.cos(a),c[1]+max(r,.004)*math.sin(a),c[2]+z) for r,z in prof for a in np.arange(sides)/sides*TAU]; n=len(prof)
        F=[(i*sides+k,i*sides+(k+1)%sides,(i+1)*sides+(k+1)%sides,(i+1)*sides+k) for i in range(n-1) for k in range(sides)]
        if cap: F+=[tuple(range(sides))[::-1]]*int(prof[0][0]>.02)+[tuple((n-1)*sides+k for k in range(sides))]*int(prof[-1][0]>.02)
        s.raw(V_,[f[::-1] for f in F] if flip else F,tag)
    def pillow(s,c,h,tag,yaw=0.,trim=None,tilt=0.,n=8):
        R=np.array(Matrix.Rotation(yaw,3,"Z")@Matrix.Rotation(tilt,3,"X")); c=np.array(c,float); ed=lambda x,y:1-.07*(1-min(x*x,y*y)); q=np.sin(np.linspace(-1,1,n+1)*math.pi/2)*.5+np.linspace(-1,1,n+1)*.5
        for sg in(1,-1):
            def fn(u,v): x,y=q[int(round(u*n))],q[int(round(v*n))]; k=max((1-x*x)*(1-y*y),0)**.36; return R@np.array([x*h[0]*ed(x,y),y*sg*h[1]*ed(x,y),sg*h[2]*k*(1+.05*math.sin(x*5+y*3))])+c
            s.grid(fn,n,n,tag)
        if trim: s.tube([R@np.array([x*h[0]*ed(x,y)*1.01,y*h[1]*ed(x,y)*1.01,0])+c for x,y in [(-1,-1),(-.5,-1),(0,-1),(.5,-1),(1,-1),(1,-.5),(1,0),(1,.5),(1,1),(.5,1),(0,1),(-.5,1),(-1,1),(-1,.5),(-1,0),(-1,-.5),(-1,-1)]],[min(h)*.13],trim,5,False)
    def rug(s,c,sx,sy,yaw,cols,fringe="cream",z=.12,nx=28,ny=18):
        R=np.array(Matrix.Rotation(yaw,3,"Z")); c=np.array(c,float); a,b,d,e=cols
        def tag(i,j):
            m=min(i,nx-1-i,j,ny-1-j)
            if m==0: return a
            if m==1: return b if (i+j)%2 else d
            if m==2: return a
            x,y=abs(i-(nx-1)/2),abs(j-(ny-1)/2); q=(x%9)+y
            return d if q<2 else b if q<4 else e if q<5 else a if int(x+y)%7 else d
        s.grid(lambda u,v:R@np.array([(u-.5)*sx,(v-.5)*sy,z+.035*math.sin(u*9+v*5)])+c,nx,ny,tag)
        s.raw([R@np.array(p)+c for p in ((-sx/2,-sy/2,0),(sx/2,-sy/2,0),(sx/2,sy/2,0),(-sx/2,sy/2,0),(-sx/2,-sy/2,z),(sx/2,-sy/2,z),(sx/2,sy/2,z),(-sx/2,sy/2,z))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],a)
        for sg in (-1,1):
            for k in range(int(sy*2.2)): y=(k+.5)/int(sy*2.2)-.5; x=sg*sx/2; s.raw([R@np.array(p)+c for p in ((x,y*sy-.09,z*.8),(x,y*sy+.09,z*.8),(x+sg*.55,y*sy+.05,.03),(x+sg*.55,y*sy-.05,.03))],[(0,1,2,3) if sg<0 else (3,2,1,0)],fringe)
    # ---- what the game needs, in the model's own space
    def solid(s, c, h, yaw=0., kind=""): s.col.append([float(q) for q in (*c, *h, yaw)] + [kind])
    def lamp(s, p, reach=16, b=1., c="FFC27A"): s.lights.append([float(q) for q in p] + [reach, b, c])
    def fire(s, p, size=1.9, reach=22, b=.8): s.fires.append([float(q) for q in p] + [size, reach, b])
    def seat(s, p, yaw=0.): s.seats.append([float(q) for q in p] + [yaw])
    def door_at(s, p, n, hw): s.doors.append([float(p[0]), float(p[1]), float(p[2]), float(n[0]), float(n[1]), float(hw)])
    def act(s, action, text, p, reach=9, hold=0, thing=""): s.acts.append([float(q) for q in p] + [action, text, reach, hold, thing])
    def foot(s, hx, hy, c=(0, 0)): s.feet.append([float(q) for q in (c[0], c[1], hx, hy)])      # what really stands on the ground: a trunk, two poles. Without it the whole box counts
    def crown(s): s.tall = True                                                                   # the rest hangs over other small things but must not touch houses
    def merge(s,o,at=(0,0,0),yaw=0.,k=1.):
        """put another kit into this one"""
        R=np.array(Matrix.Rotation(yaw,3,"Z")); at=np.array(at,float); n,nf=len(s.v),len(s.f); s.v+=[tuple(R@(np.array(p)*k)+at) for p in o.v]; s.f+=[tuple(i+n for i in f) for f in o.f]
        for t in o.names:
            if t not in s.names: s.names.append(t)
        ix=[s.names.index(t) for t in o.names]; s.t+=[ix[t] for t in o.t]; s.c+=[[ix[t] for t in c] for c in o.c]; s.mul+=list(o.mul); s.sph+=[(a+n,b+n,tuple(R@(np.array(c)*k)+at)) for a,b,c in o.sph]
        for q in o.col: s.col.append([*map(float,R@(np.array(q[:3])*k)+at),q[3]*k,q[4]*k,q[5]*k,q[6]+yaw,q[7]])
        for q in o.lights: s.lights.append([*map(float,R@(np.array(q[:3])*k)+at),*q[3:]])
        for q in o.seats: s.seats.append([*map(float,R@(np.array(q[:3])*k)+at),q[3]+yaw])
        for q in o.fires: s.fires.append([*map(float,R@(np.array(q[:3])*k)+at),q[3]*k,*q[4:]])
        for q in o.acts: s.acts.append([*map(float,R@(np.array(q[:3])*k)+at),*q[3:]])
        for q in o.doors: n_=R@np.array([q[3],q[4],0.]); s.doors.append([*map(float,R@(np.array(q[:3])*k)+at),float(n_[0]),float(n_[1]),q[5]*k])
    def done(s,name,smooth=38,far=3.,ao=1.,rays=22,ground=True,limit=19000,info=None):
        if not s.f: raise SystemExit(name+": nothing drawn")
        for t in {s.names[i] for c in s.c for i in c}-set(T): raise SystemExit(f"{name}: unknown tag {t}. Add it to the palette in map.json")
        from mathutils.bvhtree import BVHTree
        o=make(name,np.array(s.v),s.f); me=o.data; active(o); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth)); P=points(o); N=normals(o)
        t=BVHTree.FromPolygons([tuple(p) for p in P.tolist()],[tuple(f) for f in s.f]); D=np.random.default_rng(1).normal(size=(rays,3)); D/=np.linalg.norm(D,axis=1)[:,None]; A=np.zeros(len(P)); zlow=P[:,2].min()
        for i,(p,n) in enumerate(zip(P,N)):
            d=D+n*1.05; d/=np.linalg.norm(d,axis=1)[:,None]; q=Vector((p+n*.04).tolist())
            for w in d:
                h=t.ray_cast(q,Vector(w.tolist()),far)[3]
                if ground and w[2]<-.05: g=(p[2]-zlow+.02)/-w[2]; h=g if g<far and(h is None or g<h) else h
                A[i]+=1 if h is None else (h/far)**.7
        A=np.clip(A/rays*1.12,0,1)**1.15; A=1-(1-A)*ao; sh=SHADOW; shade=sh+(1-sh)*A[:,None]; big=1+.13*(noise(P,.22,3,2)-.5)+.07*(noise(P,1.3,2,5)-.5)
        co=np.zeros(len(me.corner_normals)*3,np.float32); me.corner_normals.foreach_get("vector",co); CN=co.reshape(-1,3).copy()
        lv=np.array([l.vertex_index for l in me.loops])
        for a,b,c in s.sph: k=(lv>=a)&(lv<b); q=P[lv[k]]-np.array(c); CN[k]=q/np.maximum(np.linalg.norm(q,axis=1),1e-6)[:,None]
        base={n:rgb(T[n][1]) for n in s.names if n in T}; G={}
        seen=set(); R3=np.round(P,3)
        for f,c,m in zip(me.polygons,s.c,s.mul):
            mt=T[s.names[c[0]]][0]; L=list(f.loop_indices)
            if mt=="Fabric":                       # cloth is drawn on both sides by Roblox, so a second copy facing back would flicker
                q=frozenset(tuple(R3[i]) for i in f.vertices)
                if q in seen: continue
                seen.add(q)
            col=[np.clip(base[s.names[g]]*shade[lv[l]]*(big[lv[l]]*m if mt!="Neon" else 1/np.maximum(shade[lv[l]],.01)),0,1) for l,g in zip(L,c)]
            for i in range(1,len(L)-1): G.setdefault(mt,[]).append([(lv[L[j]],CN[L[j]],col[j]) for j in(0,i,i+1)])
        head=dict(name=name,parts=[],col=[[-q[0],q[2],q[1],q[3],q[5],q[4],q[6],q[7]] for q in s.col],lights=[[-q[0],q[2],q[1],*q[3:]] for q in s.lights],seats=[[-q[0],q[2],q[1],q[3]] for q in s.seats],fires=[[-q[0],q[2],q[1],*q[3:]] for q in s.fires],acts=[[-q[0],q[2],q[1],*q[3:]] for q in s.acts],
            doors=[[-q[0],q[2],q[1],-q[3],q[4],q[5]] for q in s.doors],foot=[[-q[0],q[1],q[2],q[3]] for q in s.feet],tall=s.tall,**(info or {})); body=b""; tot=0
        for mt,tr in sorted(G.items()):
            for a in range(0,len(tr),limit):
                q=tr[a:a+limit]; vi=np.array([[c[0] for c in x] for x in q]); n3=np.round(np.array([[c[1] for c in x] for x in q])*50).astype(int); c3=np.round(np.array([[c[2] for c in x] for x in q])*63).astype(int)
                uv,iv=np.unique(vi,return_inverse=True); un,in_=np.unique(n3.reshape(-1,3),axis=0,return_inverse=True); uc,ic=np.unique(c3.reshape(-1,3),axis=0,return_inverse=True); p=P[uv]*[-1,1,1]; p=p[:,[0,2,1]]; nn=un/50.*[-1,1,1]; nn=nn[:,[0,2,1]]; nn/=np.maximum(np.linalg.norm(nn,axis=1),1e-6)[:,None]
                lo,hi=p.min(0),p.max(0); fl=lambda z:z.reshape(-1,3).astype("<i4")      # Blender (x,y,z) -> Roblox (-x,z,y) keeps the winding
                head["parts"].append(dict(mat=mt,nv=len(p),nn=len(nn),nc=len(uc),nt=len(q),c=[round(float(x),4) for x in(lo+hi)/2],s=[round(float(x),4) for x in hi-lo],at=len(body)))
                body+=p.astype("<f4").tobytes()+nn.astype("<f4").tobytes()+(uc/63.).astype("<f4").tobytes()+fl(iv).tobytes()+fl(in_).tobytes()+fl(ic).tobytes(); tot+=len(q)
        P2=P*[-1,1,1]; head["lo"]=[float(x) for x in P2.min(0)[[0,2,1]]]; head["hi"]=[float(x) for x in P2.max(0)[[0,2,1]]]; head["tris"]=tot
        with open(f"{OUT}/{name}.k2","wb") as f: f.write(json.dumps(head).encode()+b"\n"+body)
        say("MODEL",name,tot,"tris",{q["mat"]:q["nt"] for q in head["parts"]},"size",[round(b-a,1) for a,b in zip(head["lo"],head["hi"])]); bpy.data.objects.remove(o); return head


# ---------------------------------------------------------------- one function per model
MODELS = {}
def model(group="Props", smooth=38, far=3., ao=1., rays=18, shadow=True, room_ao=1.):
    """group: folder in the game (Houses, Nature, Props, Ground, Landmarks). far: how deep corners darken, in studs (big things 6 to 9). ao: strength of that shade (leaves .45)"""
    def keep(f): MODELS[f.__name__] = (f, dict(smooth=smooth, far=far, ao=ao, rays=rays), dict(group=group, shadow=shadow), room_ao); return f
    return keep
def seed(n):
    """the same model always comes out the same, whatever else is drawn"""
    r = np.random.default_rng(n)
    for m in list(sys.modules.values()):
        if getattr(m, "TAU", None) == TAU and hasattr(m, "rng"): m.rng = r
def main():
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in want or MODELS:
        if n not in MODELS: raise SystemExit(f"no model called {n}")
        f, look, info, ra = MODELS[n]; seed(zlib.crc32(n.encode())); K = Kit(); f(K); K.done(n, info=info, **look)
        if K._room and K._room.f: K._room.done(n + "_in", info=dict(group="Rooms", shadow=False), **{**look, "ao": ra, "ground": False})
