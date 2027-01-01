"""cost.py : how heavy the village is, and one house  (run with tools/playtest.py)"""
ok("meshes made again", until("return tostring(game.Players.LocalPlayer:GetAttribute('Ready'))", 15))
client('game.Players.LocalPlayer:SetAttribute("AllNear",true) task.wait(.6) return 1')
print(client('''local n,m,li,sh,sol,kinds=0,0,0,0,0,{} for _,p in workspace.Village:GetDescendants() do if p:IsA("BasePart") then n+=1 if p:IsA("MeshPart") then m+=1 kinds[p.Name]=true if p.CastShadow then sh+=1 end elseif p.CanCollide then sol+=1 end elseif p:IsA("Light") then li+=1 end end
local k=0 for _ in kinds do k+=1 end return string.format("parts %d, meshes %d of %d kinds, collision boxes %d, lights %d, shadows %d",n,m,k,sol,li,sh)'''))
FRAME = '''local cam=workspace.CurrentCamera cam.CameraType=Enum.CameraType.Scriptable cam.CFrame=CFrame.lookAt(Vector3.new(%g,%g,%g),Vector3.new(%g,%g,%g)) task.wait(.8)
local RS=game:GetService("RunService") local St=game:GetService("Stats") local s,n,w=0,0,0 local t=os.clock() while os.clock()-t<2.5 do local d=RS.RenderStepped:Wait() s+=d n+=1 w=math.max(w,d) end
local function q(k) local ok,v=pcall(function() return (St::any)[k] end) return ok and v or 0 end
return string.format("%%.2f ms a frame (worst %%.1f), draw calls %%d, triangles %%d, shadow calls %%d",s/n*1000,w*1000,q("SceneDrawcallCount"),q("SceneTriangleCount"),q("ShadowsDrawcallCount"))'''
LOOK = '{Wall="FFEBC6",Roof="EA6A3E",Paint="3E9A90",Cloth="E2553F"}'
V = lambda *q: (-q[0], q[2], q[1], -q[3], q[5], q[4])
for near in ("true", "nil"):
  print("everything drawn" if near == "true" else "rooms only near")
  client('local p=game.Players.LocalPlayer p:SetAttribute("AllNear",%s) task.wait(.6) return 1' % near)
  for name, v in (("over the village", V(70, -275, 120, 0, -30, 0)), ("in the street", V(4, -66, 6, -2, 30, 14)), ("in the inn", V(-60, -3, 5, -86, 6, 6))):
    print("  ", name + ":", client(FRAME % v))
