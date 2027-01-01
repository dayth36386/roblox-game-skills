--!strict
-- Puts houses together from the pieces in ServerStorage.Kit. The lists come from village/world.py: where each piece stands, already in studs of the map.
-- The meshes of the pieces do not collide: the walls one bumps into are plain unseen boxes, joined where they lie in one line.
local CollectionService = game:GetService("CollectionService")
local ServerStorage = game:GetService("ServerStorage")

export type Row = { any } -- piece, x, y, z, turn, [extra]
export type House = { name: string, look: { [string]: string }?, rows: { Row }, boxes: { { number } }, ramps: { { number } } }
local Placer = {}

local function tag(p: Instance, t: string) CollectionService:AddTag(p, t) end

function Placer.piece(kit: Instance, row: Row, look: { [string]: string }?, into: Instance)
	local src = kit:FindFirstChild(row[1]) :: Model?
	if not src then
		warn("no piece called " .. tostring(row[1]))
		return
	end
	local extra = row[6] or {}
	local at = CFrame.new(row[2], row[3], row[4]) * CFrame.Angles(0, math.rad(row[5]), 0)
	local swing = extra.door ~= nil
	local holder: Instance = if extra.near then into:FindFirstChild(extra.near) :: Instance else into
	if swing then -- a leaf of a door turns round its origin: its parts stay together
		local m = Instance.new("Model")
		m.Name = row[1]
		m:SetAttribute("Hinge", at)
		m:SetAttribute("Side", if row[1] == "LeafL" then 1 else -1)
		m:SetAttribute("Door", into.Name .. extra.door)
		m.Parent = into
		tag(m, "Leaf")
		holder = m
	end
	if extra.wheel then -- turns round its axle
		local m = Instance.new("Model")
		m.Name = row[1]
		m:SetAttribute("Hinge", at)
		m.Parent = into
		tag(m, "Wheel")
		holder = m
	end
	for _, c in src:GetChildren() do
		if c:IsA("MeshPart") then
			local p = c:Clone()
			p.CFrame = at * c.CFrame
			local hex = if look then look[c.Name] else nil
			if extra.dye and extra.dye[c.Name] then hex = extra.dye[c.Name] end
			if hex then p.Color = Color3.fromHex(hex) end
			if c.Name == "Pane" then tag(p, "Pane") elseif c.Name == "Glow" then tag(p, "Glow") end
			p.Name = row[1] .. "." .. c.Name
			if extra.near then p.CastShadow = false end
			p.Parent = holder
		end
	end
	if swing or extra.wheel then (holder :: Model).WorldPivot = at end
end

function Placer.box(b: { number }, into: Instance, name: string)
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.Transparency, p.CanTouch, p.CastShadow = name, true, 1, false, false
	p.Size = Vector3.new(b[4], b[5], b[6])
	p.CFrame = CFrame.new(b[1], b[2], b[3]) * CFrame.Angles(0, math.rad(b[7] or 0), 0) * CFrame.Angles(math.rad(b[8] or 0), 0, 0)
	p.Parent = into
end

local function mark(q: { any }, name: string, into: Instance): Part
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow, p.Transparency, p.Size = name, true, false, false, false, false, 1, Vector3.new(.8, .2, .8)
	p.Position = Vector3.new(q[1], q[2], q[3])
	p.Parent = into
	return p
end

function Placer.lamp(l: { any }, into: Instance)
	local g = Instance.new("PointLight")
	g.Range, g.Brightness, g.Color, g.Shadows = l[4], 0, Color3.fromHex(l[6] or "FFC476"), false
	g:SetAttribute("Full", l[5])
	g:SetAttribute("Room", l[7] == 1) -- a lamp in a room burns by day too, only weaker
	g.Parent = mark(l, "Lamp", into)
	tag(g, "NightLight")
end

function Placer.house(h: House, parent: Instance): Model
	local kit = ServerStorage:FindFirstChild("Kit") :: Instance
	local old = parent:FindFirstChild(h.name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = h.name
	local folders = {}
	for _, n in { "Near", "Trim" } do
		local f = Instance.new("Folder")
		f.Name, f.Parent = n, m
		table.insert(folders, f)
	end
	for _, row in h.rows do Placer.piece(kit, row, h.look, m) end
	local solid = Instance.new("Folder")
	solid.Name = "Solid"
	for _, b in h.boxes do Placer.box(b, solid, "Wall") end
	for _, b in h.ramps do Placer.box(b, solid, "Ramp") end
	solid.Parent = m
	for _, l in (h :: any).lamps or {} do Placer.lamp(l, m) end
	for _, q in (h :: any).smoke or {} do tag(mark(q, "Smoke", m), "Smoke") end
	m:SetAttribute("Mid", m:GetBoundingBox().Position)
	for _, f in folders do if #f:GetChildren() == 0 then f:Destroy() end end
	m.Parent = parent
	return m
end

return Placer
