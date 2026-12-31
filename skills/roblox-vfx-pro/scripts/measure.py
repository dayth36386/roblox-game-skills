"""How heavy is a skill, in numbers that do not depend on what else the computer is doing: how many times see-through sprites
cover the whole screen, draw calls and triangles. Casts every skill for real, from the player's camera.

    python3 measure.py PLACE_ID "Skill Name" ...                         Full and Light side by side
    python3 measure.py PLACE_ID --levels Full,Light,Lowest "Skill" ...
    python3 measure.py PLACE_ID --write "Skill" ...                      casts in Full, then stores what each layer covers as the
                                                                         attribute Cover, which SkillQuality uses to share out its budget
Good to aim at: Full 5 to 9 screens at the peak, Light under 4. Frame times from Studio jump about while a browser is open: do not
tune by them. Needs SkillQuality in ReplicatedStorage.VFX, the skills in the Backpack and Workspace.TrainingDummies.
"""
import json
import sys
import time

from studio import Studio

SETUP = r"""local ch=game.Players.LocalPlayer.Character if not (ch and ch:FindFirstChild("Humanoid")) or not game.ReplicatedStorage.VFX.SkillQuality:GetAttribute("Level") then return "no" end if _G.P then return "yes" end _G.P={}
local S=game:GetService("Stats") local cam=workspace.CurrentCamera
local function at(seq,x) local k=seq.Keypoints for i=2,#k do if x<=k[i].Time then return k[i-1].Value+(k[i].Value-k[i-1].Value)*(x-k[i-1].Time)/math.max(k[i].Time-k[i-1].Time,1e-4) end end return k[#k].Value end
local function mean(seq) local n=0 for i=0,9 do n+=at(seq,(i+.5)/10) end return n/10 end
local function screens(t) local all,big,kits=0,{},{} local eye,asp=cam.CFrame,cam.ViewportSize.X/cam.ViewportSize.Y local tan=math.tan(math.rad(cam.FieldOfView/2))
 for _,e in workspace:QueryDescendants("ParticleEmitter") do local live,size=0,0 local life=(e.Lifetime.Min+e.Lifetime.Max)/2 local d,n,s=e:GetAttribute("EmitDelay"),e:GetAttribute("EmitCount"),e:GetAttribute("EmitDuration")
  if d then local age=t-d if n and n>0 and age>=0 and age<life then live=n size=at(e.Size,age/life) end if s and age>0 and age<s+life then live+=e.Rate*(math.min(age,s)-math.max(age-life,0)) size=math.max(size,mean(e.Size)) end elseif e.Enabled then live=e.Rate*life size=mean(e.Size) end
  if live>0 and size>0 then local p=e.Parent local pos=p:IsA("Attachment") and p.WorldPosition or p:IsA("BasePart") and p.Position if pos then local r=eye:PointToObjectSpace(pos) local dist=math.max(-r.Z,0) local a=0 if -r.Z>-size*.4 then local h=size/(2*math.max(dist,size*.25)*tan) local x,y=math.abs(r.X)/(math.max(dist,1)*tan*asp),math.abs(r.Y)/(math.max(dist,1)*tan) local seenx=math.clamp((1+h/asp-x)/2,0,math.min(h/asp,1)) local seeny=math.clamp((1+h-y)/2,0,math.min(h,1)) a=seenx*seeny*.55 end local key=e.Name.."|"..tostring(d) _G.C=_G.C or {} kits[key]=(kits[key] or 0)+a*live all+=a*live if a*live>.15 then big[#big+1]={e.Name,a*live} end end end end for key,a in kits do if a>(_G.C[key] or 0) then _G.C[key]=a end end return all,big end
game.ReplicatedStorage:WaitForChild("Skills"):WaitForChild("SkillCast").OnClientEvent:Connect(function(k) _G.cur={n=k,t0=os.clock(),r={}} _G.P[k]=_G.cur _G.want=nil end)
local last=0 game:GetService("RunService").Heartbeat:Connect(function(dt) local x=_G.cur if x and os.clock()-last>.12 then last=os.clock() local t=last-x.t0 local n,big=screens(t) x.r[#x.r+1]={t,n,S.SceneDrawcallCount,S.SceneTriangleCount,S.HeartbeatTime*1000} if n>(x.top or 0) then x.top=n x.at=t table.sort(big,function(a,b) return a[2]>b[2] end) x.big="" local sum={} local o={} for _,b in big do if not sum[b[1]] then o[#o+1]=b[1] end sum[b[1]]=(sum[b[1]] or 0)+b[2] end table.sort(o,function(a,b) return sum[a]>sum[b] end) for i=1,math.min(5,#o) do x.big..=("%s %.1f, "):format(o[i],sum[o[i]]) end end end end)
task.spawn(function() while true do task.wait(.2) if _G.want then local h=game.Players.LocalPlayer.Character:FindFirstChild(_G.want) if h then game.ReplicatedStorage.Skills.SkillCast:FireServer(_G.want,_G.aim) end end end end) return "yes" """

WRITE = r"""local C = game:GetService("HttpService"):JSONDecode([==[%s]==])
 local V=game.ReplicatedStorage.VFX local k=game.ReplicatedStorage.Skills.SkillConfig:Clone() k.Parent=game.ReplicatedStorage.Skills local cfg=require(k) k:Destroy() local o={}
for skill,t in C do local row=cfg[skill] if not row then error("no row "..skill) end local n,all=0,0 local function put(root) local g={} for _,e in root:GetDescendants() do if e:IsA("ParticleEmitter") then all+=1 local d,n,s=e:GetAttribute("EmitDelay"),e:GetAttribute("EmitCount"),e:GetAttribute("EmitDuration") local life=(e.Lifetime.Min+e.Lifetime.Max)/2 local live=(n or 0)+((s or not d) and e.Rate*math.min(life,s or life) or 0) local key=e.Name.."|"..tostring(d) g[key]=g[key] or {n=0} g[key].n+=live table.insert(g[key],e) end end for key,l in g do local v=t[key] for _,e in ipairs(l) do e:SetAttribute("Cover",v and l.n>0 and v/l.n or nil) if v then n+=1 end end end end
put(V[row.Effect]) local m=row.Extra and V:FindFirstChild(row.Extra) if m and m:FindFirstChild("Kit") then put(m.Kit) end o[#o+1]=skill.." "..n.."/"..all end return table.concat(o,", ")"""


def main(place, levels, names, write):
    seen = {}
    with Studio(place) as s:
        if "Edit" not in s.text(s.call("get_studio_state")).split("\n")[0]:
            raise SystemExit("someone is playing: ask before stopping it")
        s.call("start_stop_play", {"is_start": True})
        client, server = (lambda c: s.run(c, "Client").strip()), (lambda c: s.run(c, "Server"))
        try:
            for _ in range(50):
                try:
                    if client(SETUP) == "yes":
                        break
                except Exception:
                    pass
                time.sleep(.3)
            time.sleep(1.5)
            for n in names:
                for level in levels:
                    client(f'game.ReplicatedStorage.VFX.SkillQuality:SetAttribute("Choice","{level}") _G.P["{n}"]=nil return 1')
                    server(f'local p=game.Players:GetPlayers()[1] local c=p.Character c.Humanoid:UnequipTools() c:PivotTo(CFrame.new(0,c:GetPivot().Y,0)) c.Humanoid:EquipTool(p.Backpack["{n}"]) return 1')
                    client(f'_G.cur=nil _G.C={{}} _G.aim=workspace.TrainingDummies:GetChildren()[1]:GetPivot().Position+Vector3.new(0,1,0) _G.want="{n}" return 1')
                    start = time.time()
                    while client(f'return tostring(_G.P["{n}"]~=nil)') != "true" and time.time() - start < 14:
                        time.sleep(.1)
                    if time.time() - start >= 14:
                        print(f"{n}: NEVER STARTED")
                        continue
                    long = float(client(f'local c=require(game.ReplicatedStorage.Skills.SkillConfig)["{n}"] return game.ReplicatedStorage.VFX[c.Effect]:GetAttribute("Length") or 11'))
                    time.sleep(max(min(long, 12) - .6, 0))
                    x = json.loads(client(f'local x=_G.P["{n}"] local C=_G.C _G.C={{}} return game:GetService("HttpService"):JSONEncode({{c=C,r=x.r,big=x.big or "",at=x.at or 0}})'))
                    r = x["r"]
                    print(f"{n:16s} {level:7s} screens {max(a[1] for a in r):5.1f} at {x['at']:4.1f} s, mean {sum(a[1] for a in r) / len(r):4.1f} | draws {max(a[2] for a in r):4.0f} | triangles {max(a[3] for a in r) / 1000:4.0f}k | {x['big']}", flush=True)
                    if level == "Full":
                        seen[n] = {k: round(v, 4) for k, v in x["c"].items() if v > .0015}
        finally:
            s.call("start_stop_play", {"is_start": False})
        if write and seen:
            time.sleep(2)
            print("Cover written:", s.run(WRITE % json.dumps(seen), "Edit"), "- save the place to keep it")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    write, levels = "--write" in a, ["Full", "Light"]
    if write:
        a.remove("--write")
        levels = ["Full"]
    if "--levels" in a:
        k = a.index("--levels")
        levels = a[k + 1].split(",")
        del a[k:k + 2]
    main(int(a[0]), levels, a[1:], write)
