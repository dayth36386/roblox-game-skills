"""cost_joined.py : one house forty times over, as pieces and joined by colour. Needs: PY tools/onemesh.py Bakery, push.py kit OneBakery, setup"""
ok("meshes made again", until("return tostring(game.Players.LocalPlayer:GetAttribute('Ready'))", 15))
FRAME = '''local cam=workspace.CurrentCamera cam.CameraType=Enum.CameraType.Scriptable cam.CFrame=CFrame.lookAt(Vector3.new(%g,%g,%g),Vector3.new(%g,%g,%g)) task.wait(.8)
local RS=game:GetService("RunService") local St=game:GetService("Stats") local s,n,w=0,0,0 local t=os.clock() while os.clock()-t<2.5 do local d=RS.RenderStepped:Wait() s+=d n+=1 w=math.max(w,d) end
local function q(k) local ok,v=pcall(function() return (St::any)[k] end) return ok and v or 0 end
return string.format("%%.2f ms a frame (worst %%.1f), draw calls %%d, triangles %%d, shadow calls %%d",s/n*1000,w*1000,q("SceneDrawcallCount"),q("SceneTriangleCount"),q("ShadowsDrawcallCount"))'''
LOOK = '{Wall="FFEBC6",Roof="EA6A3E",Paint="3E9A90",Cloth="E2553F"}'
V = lambda *q: (-q[0], q[2], q[1], -q[3], q[5], q[4])
# one house forty times over, far from everything else: as pieces, then joined
for who in ("Pieces", "Joined"):
    print(who + ":", client('''local v=workspace.Village local F=workspace:FindFirstChild("Row") if F then F:Destroy() end F=Instance.new("Folder") F.Name="Row"
local src if "%s"=="Pieces" then src=v.Bakery:Clone() src.Solid:Destroy() for _,l in src:GetDescendants() do if l:IsA("Light") then l:Destroy() end end src:PivotTo(CFrame.new()) else src=_G.One end
for _,p in src:GetDescendants() do for _,t in p:GetTags() do p:RemoveTag(t) end end
local n=0 for i=0,39 do local c=src:Clone() c:PivotTo(CFrame.new(i%%8*48,1500,i//8*48)) c.Parent=F n+=#c:GetDescendants() end F.Parent=workspace return n.." things"''' % who) if who == "Pieces" else client('''local Kit=require(game.ReplicatedStorage.Village.KitBuilder) local t=os.clock() local m=Kit.model(game.ReplicatedStorage.KitData.OneBakery) local look=%s
for _,p in m:GetChildren() do local h=look[p.Name] if h then p.Color=Color3.fromHex(h) end end
local F=workspace.Row F:ClearAllChildren() local n=0 for i=0,39 do local c=m:Clone() c:PivotTo(CFrame.new(i%%8*48,1500,i//8*48)) c.Parent=F n+=#c:GetDescendants() end return n.." things, made in "..math.floor((os.clock()-t)*1000).." ms"''' % LOOK))
    time.sleep(1)
    for k in range(2):
        print("  ", client(FRAME % (168, 1620, -120, 168, 1500, 96)))
    shot("row-" + who, (168, 1620, -120), (168, 1500, 96))
print("empty sky:", client('workspace.Row:Destroy() return 1'), client(FRAME % (168, 1620, -120, 168, 1500, 96)))
