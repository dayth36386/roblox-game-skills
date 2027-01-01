"""ground.py : writes the land of village/land.py into the open empty place (Terrain), with its water and its colours."""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + "/tools", ROOT + "/village"]
import land
from push import open_place, lua
HALF, NAMES = 496, list(land.PAINT)
CODE = '''
local Q=game:GetService("HttpService"):JSONDecode(%s)
local T=workspace.Terrain local slot={} for i,v in Q.paint do slot[i]=19+i T:SetMaterialSlot(19+i,(Enum.Material::any)[v[1]],"",Color3.fromHex(v[2])) end
local nx,nz=Q.nx,#Q.h//Q.nx
local lo,hi=1e9,-1e9 for _,h in Q.h do local v=h/20 if v<lo then lo=v end if v>hi then hi=v end end hi=math.max(hi,Q.water)
local y0=math.floor((lo-20)/4)*4 local ny=(math.ceil((hi+8)/4)*4-y0)/4
local M,O,W={},{},{}
for i=1,nx do local a,b,c={},{},{} for y=1,ny do a[y]=table.create(nz,slot[1]) b[y]=table.create(nz,0) c[y]=table.create(nz,0) end M[i],O[i],W[i]=a,b,c end
for j=1,nz do for i=1,nx do local n=(j-1)*nx+i local h=Q.h[n]/20 local top=slot[string.byte(Q.c,n)-64] local wet=string.byte(Q.w,n)==49
 for y=1,ny do local b=y0+(y-1)*4 local o=(h-b-2)/4 M[i][y][j]=top if o>0 and o<6 then O[i][y][j]=math.min(o,1) end
  if wet and o<1 then local q=(Q.water-b)/4 if q>0 then W[i][y][j]=math.min(q,1) end end end end end
T:WriteVoxelChannels(Region3.new(Vector3.new(Q.x0,y0,Q.z0),Vector3.new(Q.x0+nx*4,y0+ny*4,Q.z0+nz*4)),4,{SolidMaterialIndex=M,SolidOccupancy=O,LiquidOccupancy=W})
T.WaterColor=Color3.fromHex("38ABC4") T.WaterTransparency=.62 T.WaterReflectance=.12 T.WaterWaveSize=.07 T.WaterWaveSpeed=8
return nx.."x"..nz.."x"..ny'''
UNDER = json.load(open(ROOT + "/out/under.json"))              # no grass grows in a house, and its floor lies clear of the ground
t = time.time()
s = open_place()
try:
    s.run("workspace.Terrain:Clear() return 1")
    for z0 in range(-536, 456, 124):                           # y of the plan is z here, x is mirrored
        H, C, W = [], "", ""
        for j in range(31):
            for i in range(HALF // 2):
                x, y = -(-HALF + 2 + 4 * i), z0 + 2 + 4 * j
                d = land.stream(x, y)
                h, c = land.height(x, y, d), land.cover(x, y, d)
                if land.under(UNDER, x, y, .3) is not None:
                    c = "under"
                    f = land.under(UNDER, x, y, 2.6)
                    h = h if f is None else min(h, f - 2.4)
                H.append(round(h * 20))
                C += chr(65 + NAMES.index(c))
                W += "1" if land.water(x, y, d) is not None else "0"
        q = dict(paint=[land.PAINT[n] for n in NAMES], nx=HALF // 2, h=H, c=C, w=W, water=land.WATER, x0=-HALF, z0=z0)
        print(s.run(CODE % lua(json.dumps(q, separators=(",", ":")))), end="  ", flush=True)
finally:
    s.p.terminate()
print(f"land written in {time.time() - t:.0f} s")
