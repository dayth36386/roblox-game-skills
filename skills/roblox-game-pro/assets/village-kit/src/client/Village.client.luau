--!strict
-- What lives in the village on the screen of the player: the skins of the kit, doors that open, the mill wheel, smoke, fire, day and night.
local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Shared = ReplicatedStorage:WaitForChild("Village")
local Air = require(Shared:WaitForChild("Air")) :: any
local Kit = require(Shared:WaitForChild("KitBuilder")) :: any
local player = Players.LocalPlayer

-- 1 the skins. Meshes made in Studio without an upload live on when Play is pressed, pictures do not: the few that all models share are made again here
local village = workspace:WaitForChild("Village")
local empty = Enum.ContentSourceType.None
local function dress(s: Instance)
	if not s:IsA("SurfaceAppearance") or (s :: any).ColorMapContent.SourceType ~= empty then return end
	local name = string.match(s.Name, "^Skin(.+)")
	if not name then return end
	local new = Kit.skin(name):Clone()
	new.Color = s.Color
	local on = s.Parent
	s:Destroy()
	new.Parent = on
end
task.spawn(function()
	local t, n = os.clock(), 0
	for i, s in village:GetDescendants() do
		if s:IsA("SurfaceAppearance") then
			dress(s)
			n += 1
			if n % 1500 == 0 then task.wait() end
		end
	end
	print(string.format("skins: %d parts dressed in %.2f s", n, os.clock() - t))
	-- meshes that were never uploaded get lost by chance on the way from the server to the player (about one in four): they are made again here
	t = os.clock()
	local of: { [string]: { MeshPart } } = {}
	for _, p in village:GetDescendants() do
		if p:IsA("MeshPart") then
			local l = of[p.Name] or {}
			of[p.Name] = l
			table.insert(l, p)
		end
	end
	local names: { string }, seen, left = {}, {}, 0
	for full, l in of do
		local name = string.match(full, "^[^.]+") :: string
		if not seen[name] then
			seen[name] = true
			table.insert(names, name)
		end
	end
	left = #names
	local queue: { { any } } = {}
	for k = 1, 12 do -- twelve at a time: most of the time goes by waiting for the engine
		task.spawn(function()
			while #names > 0 do
				local name = table.remove(names) :: string
				local ok, m = pcall(Kit.model, ReplicatedStorage.KitData[name])
				if ok then
					for _, src in m:GetChildren() do table.insert(queue, { src, of[name .. "." .. src.Name] or {} }) end
				else
					warn(name, m)
				end
				left -= 1
			end
		end)
	end
	local work = 0
	while left > 0 or #queue > 0 do
		local q = table.remove(queue)
		if q then
			local last = os.clock()
			for _, p in q[2] do
				p:ApplyMesh(q[1])
				if os.clock() - last > .03 then
					work += os.clock() - last
					task.wait()
					last = os.clock()
				end
			end
			work += os.clock() - last
		else
			task.wait()
		end
	end
	print(string.format("meshes: made again in %.1f s, putting them on took %.1f s", os.clock() - t, work))
	player:SetAttribute("Ready", true)
	village.DescendantAdded:Connect(function(s) task.defer(dress, s) end)
end)

-- 2 doors: they swing inwards when somebody comes near
type Door = { at: Vector3, open: number, leaves: { { m: Model, hinge: CFrame, side: number } } }
local doors: { [string]: Door } = {}
local function addLeaf(m: Instance)
	local key, hinge = m:GetAttribute("Door") :: string, m:GetAttribute("Hinge") :: CFrame
	local d = doors[key] or { at = Vector3.zero, open = 0, leaves = {} }
	doors[key] = d
	table.insert(d.leaves, { m = m :: Model, hinge = hinge, side = m:GetAttribute("Side") :: number })
	local sum = Vector3.zero
	for _, l in d.leaves do sum += l.hinge.Position end
	d.at = sum / #d.leaves
end
for _, m in CollectionService:GetTagged("Leaf") do addLeaf(m) end
CollectionService:GetInstanceAddedSignal("Leaf"):Connect(addLeaf)

-- 3 the wheel, the smoke, the fires
local wheels, fires = {}, {}
for _, m in CollectionService:GetTagged("Wheel") do table.insert(wheels, { m = m :: Model, hinge = m:GetAttribute("Hinge") :: CFrame }) end
for _, l: any in CollectionService:GetTagged("NightLight") do if l.Range == 24 then table.insert(fires, l) end end
for _, p in CollectionService:GetTagged("Smoke") do
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Rate, e.Lifetime, e.Speed, e.SpreadAngle = 2.2, NumberRange.new(5, 8), NumberRange.new(2.2, 3.2), Vector2.new(6, 6)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.1), NumberSequenceKeypoint.new(.4, 3), NumberSequenceKeypoint.new(1, 6.5) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(.12, .72), NumberSequenceKeypoint.new(.6, .86), NumberSequenceKeypoint.new(1, 1) })
	e.Color = ColorSequence.new(Color3.fromRGB(236, 232, 232), Color3.fromRGB(214, 222, 236))
	e.Acceleration, e.Rotation, e.RotSpeed, e.LightInfluence = Vector3.new(.5, .1, .25), NumberRange.new(0, 360), NumberRange.new(-14, 14), 1
	e.Parent = p
end

local turn = 0
RunService.Heartbeat:Connect(function(dt)
	turn += dt * .42
	for _, w in wheels do w.m:PivotTo(w.hinge * CFrame.Angles(0, 0, turn)) end
	for i, l in fires do l.Range = 23 + 1.6 * math.noise(os.clock() * 2.6, i) end
	local who = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not who then return end
	for _, d in doors do
		local v = who.Position - d.at
		local want = if math.abs(v.Y - 3) < 7 and Vector3.new(v.X, 0, v.Z).Magnitude < 12 then 1 else 0
		if math.abs(want - d.open) > .001 then
			d.open += (want - d.open) * math.min(1, dt * 7)
			if math.abs(want - d.open) < .004 then d.open = want end
			for _, l in d.leaves do l.m:PivotTo(l.hinge * CFrame.Angles(0, l.side * math.rad(96) * d.open, 0)) end
		end
	end
end)

-- what stands in the rooms is drawn only near a house, tiny trimmings a little farther: from far nobody sees them, and they are a third of a house
local FAR = { Near = 110, Trim = 200 }
local rooms = {}
for _, m in village:GetChildren() do
	for name, far in FAR do
		local f = m:FindFirstChild(name)
		if f then table.insert(rooms, { home = m, folder = f, mid = m:GetAttribute("Mid") :: Vector3, far = far, shown = true }) end
	end
end
local at = 0
RunService.Heartbeat:Connect(function()
	if #rooms == 0 or not player:GetAttribute("Ready") then return end
	for _ = 1, 3 do -- three folders a frame: all are looked at eight times a second
		at = at % #rooms + 1
		local r = rooms[at]
		local d = (workspace.CurrentCamera.CFrame.Position - r.mid) * Vector3.new(1, .6, 1)
		local want = player:GetAttribute("AllNear") == true or d.Magnitude < r.far + (if r.shown then 10 else 0) -- AllNear: for measuring
		if want ~= r.shown then
			r.shown = want
			r.folder.Parent = if want then r.home else nil
		end
	end
end)

-- 4 day and night: key N or the button
local hour = Instance.new("NumberValue")
hour.Value = 13.4
hour.Changed:Connect(function(v) Air.set(v) end)
Air.set(hour.Value)
Air.lamps(0)
local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn = "Village", false
local b = Instance.new("TextButton")
b.AnchorPoint, b.Position, b.Size = Vector2.new(1, 0), UDim2.new(1, -16, 0, 12), UDim2.fromOffset(148, 40)
b.BackgroundColor3, b.BackgroundTransparency, b.TextColor3 = Color3.fromHex("FFF6E2"), .08, Color3.fromHex("5A4636")
b.Font, b.TextSize, b.Text = Enum.Font.GothamMedium, 16, "กลางคืน  [N]"
Instance.new("UICorner", b).CornerRadius = UDim.new(0, 12)
b.Parent = gui
gui.Parent = player:WaitForChild("PlayerGui")
local isNight = false
local function switch()
	isNight = not isNight
	b.Text = if isNight then "กลางวัน  [N]" else "กลางคืน  [N]"
	local goal = if isNight then 20.5 else 13.4
	TweenService:Create(hour, TweenInfo.new(4, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Value = goal }):Play()
end
b.Activated:Connect(switch)
ContextActionService:BindAction("DayNight", function(_, state)
	if state == Enum.UserInputState.Begin then switch() end
	return Enum.ContextActionResult.Pass
end, false, Enum.KeyCode.N)
player:SetAttribute("Hour", 13.4)
player:GetAttributeChangedSignal("Hour"):Connect(function() hour.Value = player:GetAttribute("Hour") :: number end) -- for the tests
