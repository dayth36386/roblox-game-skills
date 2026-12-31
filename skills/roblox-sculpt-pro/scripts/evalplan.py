"""GAME_DIR=~/path/to/game PLACE=placeid evalplan.py OUT.json : works out the town from the files on disk (nothing in the place changes, works while somebody plays)"""
import os,sys,json
R=os.path.expanduser(os.environ["GAME_DIR"]); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from studio import Studio
def lua(s):
    n=1
    while "]"+"="*n+"]" in s or s.endswith("]"+"="*(n-1)): n+=1
    return "["+"="*n+"[\n"+s+"]"+"="*n+"]"
names=["World","Sizes","Ring","Land","Streets","Places"]
make="".join('do local m=Instance.new("ModuleScript") m.Name="%s" m.Source=%s m.Parent=f end\n'%(n,lua(open(R+"/src/shared/"+n+".luau").read())) for n in names)
code='local f=Instance.new("Folder") f.Name="PlanTry" f.Parent=game.ServerStorage\n'+make+'''local ok,e=pcall(function() local P=require(f.Places) local Z=require(f.Sizes) local o,all={},{} for _,t in P.list() do if t.x*t.x+t.z*t.z<1060*1060 then table.insert(all,t) end end
for i,t in all do local s=Z[t.k] table.insert(o,string.format("%s|%.1f|%.1f|%.1f|%.1f|%.2f|%s|%d|%.1f|%.1f|%.1f|%.1f|%.1f",t.k,t.x,t.y or 0,t.z,t.a or 0,t.s or 1,t.id or "",t.inside and 1 or 0,s and s.lo.X or 0,s and s.lo.Z or 0,s and s.hi.X or 0,s and s.hi.Z or 0,s and s.hi.Y or 0)) end return table.concat(o,"\\n") end)
f:Destroy() local s=tostring(e) _G.PLAN=s return tostring(ok).." "..#s..(ok and "" or s)'''
out=[]
with Studio(os.environ.get("PLACE")) as s:
    r=s.run(code,"Edit",120).strip(); print(r[:600])
    if "true" not in r[:12]: raise SystemExit(1)
    n=int(r.split()[1]); t=""
    for i in range(0,n,60000): t+=json.loads(s.run('return game:GetService("HttpService"):JSONEncode({_G.PLAN:sub(%d,%d)})'%(i+1,i+60000),"Edit",60).strip())[0]
    s.run("_G.PLAN=nil","Edit",20)
for l in t.splitlines():
    q=l.split("|"); out.append([q[0]]+[float(v) for v in q[1:6]]+[q[6],int(q[7])]+[float(v) for v in q[8:]])
json.dump(out,open(sys.argv[1],"w")); print(len(out))
