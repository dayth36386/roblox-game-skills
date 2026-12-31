-- Run in edit mode. Builds a wooden practice figure, the same figure cut into pieces, and stands three of them in the map.
--   ReplicatedStorage.VFX.SliceDummy.Pieces   what the module SliceDummy throws around
--   Workspace.TrainingDummies                 the ones that stand there (a Humanoid inside, so skills aim at them; nothing can hurt them)
-- Everything is made of parts and in-game CSG: nothing to upload. Safe to run again; figures that were moved keep their place.
local vfx = game:GetService("ReplicatedStorage").VFX
local module = vfx.SliceDummy
local WOOD, DARK, CUT = Color3.fromHex("B98F62"), Color3.fromHex("3B2F2A"), Color3.fromHex("BFD6FF")
local BALL, TUBE, BOX = Enum.PartType.Ball, Enum.PartType.Cylinder, Enum.PartType.Block
local UP = CFrame.Angles(0, 0, math.pi / 2) -- a cylinder lies along X

-- name, shape, size (cylinders: length, width, width), place, colour. Feet at y = 0, looking along -Z, 5.6 studs tall.
local FIGURE = {
	{ "Head", BALL, Vector3.one * 1.15, CFrame.new(0, 5.02, 0), WOOD },
	{ "Neck", TUBE, Vector3.new(0.4, 0.4, 0.4), CFrame.new(0, 4.36, 0) * UP, DARK },
	{ "Chest", BOX, Vector3.new(1.75, 1.15, 0.85), CFrame.new(0, 3.68, 0), WOOD },
	{
		"Mark",
		TUBE,
		Vector3.new(0.06, 0.8, 0.8),
		CFrame.new(0, 3.72, -0.43) * CFrame.Angles(0, math.pi / 2, 0),
		Color3.fromHex("B23A3A"),
	},
	{
		"Eye",
		TUBE,
		Vector3.new(0.08, 0.34, 0.34),
		CFrame.new(0, 3.72, -0.44) * CFrame.Angles(0, math.pi / 2, 0),
		Color3.fromHex("EFE6D6"),
	},
	{ "Waist", BALL, Vector3.one * 0.8, CFrame.new(0, 2.98, 0), DARK },
	{ "Hips", BOX, Vector3.new(1.35, 0.62, 0.78), CFrame.new(0, 2.55, 0), WOOD },
}
for side = -1, 1, 2 do
	local s = side == 1 and "R" or "L"
	local function limb(name, a, b, width, color)
		local d = b - a
		table.insert(FIGURE, {
			s .. name,
			TUBE,
			Vector3.new(d.Magnitude, width, width),
			CFrame.lookAt((a + b) / 2, b) * CFrame.Angles(0, math.pi / 2, 0),
			color or WOOD,
		})
	end
	local function ball(name, at, width)
		table.insert(FIGURE, { s .. name, BALL, Vector3.one * width, CFrame.new(at), DARK })
	end
	local shoulder, elbow, hand =
		Vector3.new(1.08 * side, 4.0, 0), Vector3.new(1.42 * side, 3.1, 0.05), Vector3.new(1.55 * side, 2.2, -0.2)
	ball("Shoulder", shoulder, 0.56)
	limb("Arm", shoulder, elbow, 0.44)
	ball("Elbow", elbow, 0.44)
	limb("Fore", elbow, hand, 0.38)
	table.insert(FIGURE, { s .. "Hand", BALL, Vector3.one * 0.46, CFrame.new(hand), WOOD })
	local hip, knee, foot =
		Vector3.new(0.42 * side, 2.3, 0), Vector3.new(0.48 * side, 1.25, -0.05), Vector3.new(0.5 * side, 0.26, 0)
	ball("Hip", hip, 0.6)
	limb("Thigh", hip, knee, 0.54)
	ball("Knee", knee, 0.5)
	limb("Shin", knee, foot, 0.44)
	table.insert(FIGURE, { s .. "Foot", BOX, Vector3.new(0.5, 0.3, 0.95), CFrame.new(0.5 * side, 0.15, -0.16), WOOD })
end

local function shape(row)
	local p = Instance.new("Part")
	p.Name, p.Shape, p.Size, p.CFrame, p.Color = row[1], row[2], row[3], row[4], row[5]
	p.Material = row[5] == WOOD and Enum.Material.Wood or Enum.Material.SmoothPlastic
	p.TopSurface, p.BottomSurface, p.Anchored = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth, true
	return p
end

-- ===== the cut figure =====
-- three clean cuts: across the chest from the shoulder down, through the neck and head, over the thighs
local PLANES = {
	CFrame.new(0, 3.55, 0) * CFrame.Angles(0.12, 0, 0.72),
	CFrame.new(0, 4.92, 0) * CFrame.Angles(-0.2, 0, -0.5),
	CFrame.new(0, 1.75, 0) * CFrame.Angles(0.1, 0, -0.34),
}
local old = module:FindFirstChild("Pieces")
if old then
	old:Destroy()
end
local bench = Instance.new("Folder")
bench.Name, bench.Parent = "DummyBench", workspace
local pieces = Instance.new("Folder")
pieces.Name = "Pieces"
local function halfSpace(plane, side)
	local block = Instance.new("Part")
	block.Size, block.CFrame, block.Color, block.Anchored = Vector3.one * 24, plane * CFrame.new(0, 12 * side, 0), CUT, true
	block.Material, block.Parent = Enum.Material.SmoothPlastic, bench
	return block
end
local function touched(p, plane) -- does the cut pass through this part
	local at = plane:PointToObjectSpace(p.Position)
	local n = p.CFrame:VectorToObjectSpace(plane.UpVector)
	local reach = p:IsA("Part") and p.Shape == BALL and p.Size.X / 2
		or (math.abs(n.X) * p.Size.X + math.abs(n.Y) * p.Size.Y + math.abs(n.Z) * p.Size.Z) / 2
	return math.abs(at.Y) < reach - 0.05
end
local count = 0
for _, row in FIGURE do
	local first = shape(row)
	first.Parent = bench
	local list = { { part = first, zone = "" } }
	for _, plane in PLANES do
		local nextList = {}
		for _, item in list do
			local above = plane:PointToObjectSpace(item.part.Position).Y > 0
			if touched(item.part, plane) then
				for side = -1, 1, 2 do
					local block = halfSpace(plane, side)
					local ok, made = pcall(item.part.IntersectAsync, item.part, { block }, Enum.CollisionFidelity.Box)
					block:Destroy()
					if ok and made then
						made.UsePartColor, made.Parent = false, bench
						table.insert(nextList, { part = made, zone = item.zone .. (side == 1 and "1" or "0") })
					end
				end
				item.part:Destroy()
			else
				item.zone ..= above and "1" or "0"
				table.insert(nextList, item)
			end
		end
		list = nextList
	end
	for _, item in list do
		local p = item.part
		p.Name, p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = row[1], true, false, false, false, false
		p:SetAttribute("Zone", item.zone) -- pieces with the same zone fly together: they belong to one slab
		p.Parent = pieces
		count += 1
	end
end
pieces.Parent = module
bench:Destroy()

-- ===== the ones that stand in the map =====
local places = {} -- they look at the place where players appear
for i, at in { Vector3.new(0, 0, -44), Vector3.new(-10, 0, -50), Vector3.new(10, 0, -51) } do
	places[i] = CFrame.lookAt(at, Vector3.new(0, 0, 0))
end
local group = workspace:FindFirstChild("TrainingDummies")
if group then
	for i, d in group:GetChildren() do
		places[i] = d:GetPivot()
	end
	group:Destroy()
end
group = Instance.new("Folder")
group.Name = "TrainingDummies"
for i, place in places do
	local dummy = Instance.new("Model")
	dummy.Name = "Dummy" .. i
	local root = Instance.new("Part")
	root.Name, root.Size, root.Transparency, root.Anchored = "HumanoidRootPart", Vector3.new(2, 5.5, 1.2), 1, true
	root.CFrame, root.PivotOffset, root.Parent = CFrame.new(0, 2.75, 0), CFrame.new(0, -2.75, 0), dummy
	dummy.PrimaryPart = root
	for _, row in FIGURE do
		local p = shape(row)
		p.CanCollide, p.CanTouch, p.CastShadow, p.Parent = false, false, true, dummy
	end
	local h = Instance.new("Humanoid")
	h.RequiresNeck, h.BreakJointsOnDeath, h.EvaluateStateMachine = false, false, false
	h.DisplayDistanceType, h.HealthDisplayType = Enum.HumanoidDisplayDistanceType.None, Enum.HumanoidHealthDisplayType.AlwaysOff
	h.Parent = dummy
	dummy:SetAttribute("Dummy", true)
	dummy:PivotTo(place)
	dummy.Parent = group
end
group.Parent = workspace
return ("Dummy: %d parts, %d pieces, %d figures"):format(#FIGURE, count, #places)
