-- light, spawn point and the skins that players make for themselves. Run while editing: push.py run tools/setup.luau
local R, S = game:GetService("ReplicatedStorage"), game:GetService("ServerStorage")
local c = R.Village.Air:Clone() c.Parent = S
local Air = require(c) c:Destroy()
Air.set(13.4) Air.lamps(0)
local K = R:FindFirstChild("KitData") or Instance.new("Folder")
K.Name, K.Parent = "KitData", R
K:ClearAllChildren()
for _, f in S.KitData:GetChildren() do f:Clone().Parent = K end
for _, n in { "KitData", "Kit", "PaintKeep" } do S[n].Archivable = true end
local old = workspace:FindFirstChildOfClass("SpawnLocation") if old then old:Destroy() end
local p = Instance.new("SpawnLocation")
p.Anchored, p.Transparency, p.CanCollide, p.CanQuery, p.Size, p.Neutral, p.Duration = true, 1, false, false, Vector3.new(6, .2, 6), true, 0
p.CFrame = CFrame.lookAt(Vector3.new(-8, -1, -139), Vector3.new(-8, -1, 0))
p.Parent = workspace
for _, n in { "house", "cottage", "first", "Cottage" } do local o = workspace.Village:FindFirstChild(n) if o then o:Destroy() end end
local g1, g2 = pcall(function() (workspace.Terrain :: any).GrassLength = .1 end)
local d1, d2 = pcall(function() (workspace.Terrain :: any).Decoration = true end)
local ok, why = pcall(function() (workspace :: any).StreamingEnabled = false end)
return "grass " .. tostring(g1) .. tostring(g2) .. " deco " .. tostring(d1) .. tostring(d2) .. " streaming off: " .. tostring(ok) .. " " .. tostring(why) .. " parts " .. #workspace.Village:GetDescendants()
