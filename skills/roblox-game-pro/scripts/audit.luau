-- The eyes of audit_place.py: looks for what players find first in a map. Only reads, changes nothing.
-- root: the workspace, or a WorldModel (tests/test_audit.luau builds a small one that never touches the place)
local Audit = {}
local GAP = .6 -- so far over what is below, a thing hangs in the air
local DEEP = .45 -- so far into one another, two things clash
local BIG = 48 -- a model wider than this is a building or a whole town: what is inside it is judged by itself
local BODY = 5 -- height of a player
local SOFT = { Grass = true, LeafyGrass = true, Fabric = true, Glass = true, ForceField = true, Neon = true, Water = true }
local AIRY = { "leaf", "leaves", "bush", "tree", "grass", "flower", "flag", "cloth", "curtain", "light", "beam", "glow", "water", "door", "smoke", "vine", "cloud", "sky", "bird" }

local function named(o: Instance, words: { string }): boolean
	local n = string.lower(o.Name .. " " .. (o.Parent and o.Parent.Name or ""))
	for _, w in words do if string.find(n, w, 1, true) then return true end end
	return false
end
-- upright box round a part: middle and half sizes along the world
local function box(p: BasePart): (Vector3, Vector3)
	local c, s = p.CFrame, p.Size / 2
	local r, u, l = c.RightVector * s.X, c.UpVector * s.Y, c.LookVector * s.Z
	return c.Position, Vector3.new(math.abs(r.X) + math.abs(u.X) + math.abs(l.X), math.abs(r.Y) + math.abs(u.Y) + math.abs(l.Y), math.abs(r.Z) + math.abs(u.Z) + math.abs(l.Z))
end
local function seen(p: BasePart): boolean return p.Transparency < .6 end

-- the thing a part belongs to: the outermost model that is not a whole building
local function owner(p: BasePart, root: Instance, wide: { [Instance]: boolean }): Instance
	local best, near = nil, nil
	local at = p.Parent
	while at and at ~= root do
		if at:IsA("Model") then
			near = near or at
			if wide[at] == nil then
				local s = at:GetExtentsSize()
				wide[at] = s.X > BIG or s.Z > BIG
			end
			if not wide[at] then best = at end
		end
		at = at.Parent
	end
	return if best then best elseif near and not wide[near] then near else p
end

-- opts: root, lo and hi (corners of what is looked at), terrain, skip (words; what has one in its full name is left out)
function Audit.begin(opts: any): any
	local root = opts.root or workspace
	local a = { root = root, terrain = if root == workspace then workspace.Terrain else opts.terrain, things = {}, list = {}, at = 1, found = {}, sum = { parts = 0, meshes = 0, shadows = 0, lights = 0, seats = 0, fine = 0, loose = 0 } }
	local wide: { [Instance]: boolean } = {}
	for _, o in root:GetDescendants() do
		if o:IsA("Light") then a.sum.lights += 1 end
		if not o:IsA("BasePart") or o:IsA("Terrain") then continue end
		local p = o.Position
		if opts.lo and (p.X < opts.lo.X or p.Z < opts.lo.Z or p.X > opts.hi.X or p.Z > opts.hi.Z or p.Y < opts.lo.Y or p.Y > opts.hi.Y) then continue end
		if opts.skip then
			local full, out = o:GetFullName(), false
			for _, w in opts.skip do if string.find(full, w, 1, true) then out = true break end end
			if out then continue end
		end
		local m = o:FindFirstAncestorOfClass("Model")
		if m and m:FindFirstChildOfClass("Humanoid") then continue end
		local own = owner(o, root, wide)
		local t = a.things[own]
		if not t then
			t = { who = own, parts = {}, lo = Vector3.one * 1e9, hi = Vector3.one * -1e9 }
			a.things[own] = t
			table.insert(a.list, t)
		end
		table.insert(t.parts, o)
		if seen(o) or o.CanCollide then
			local c, h = box(o)
			t.lo, t.hi = t.lo:Min(c - h), t.hi:Max(c + h)
		end
		a.sum.parts += 1
		if o:IsA("MeshPart") then
			a.sum.meshes += 1
			if o.CollisionFidelity == Enum.CollisionFidelity.PreciseConvexDecomposition and o.CanCollide then a.sum.fine += 1 end
		end
		if o.CastShadow and seen(o) then a.sum.shadows += 1 end
		if o:IsA("Seat") or o:IsA("VehicleSeat") then a.sum.seats += 1 end
	end
	return a
end

local function say(a: any, kind: string, who: Instance, at: Vector3, text: string)
	a.found[kind] = a.found[kind] or {}
	table.insert(a.found[kind], string.format("%s  at %.0f %.0f %.0f  %s", who:GetFullName(), at.X, at.Y, at.Z, text))
end

function Audit.look(a: any, t: any)
	local root: WorldRoot = a.root
	local parts: { BasePart } = t.parts
	local mid, size = (t.lo + t.hi) / 2, t.hi - t.lo
	if size.X < 0 then return end
	local other = OverlapParams.new()
	other.FilterDescendantsInstances = { t.who }
	other.FilterType = Enum.RaycastFilterType.Exclude
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { t.who }
	ray.IgnoreWater = true
	local small = size.X < BIG and size.Z < BIG
	local shown = false
	for _, p in parts do if seen(p) then shown = true break end end

	-- hangs in the air: nothing of anybody else near any of its parts, no ground right below it
	if shown and small and size.Magnitude > .8 and not named(t.who, AIRY) then
		local held = false
		for i, p in parts do
			if i > 60 then held = true break end
			if #root:GetPartBoundsInBox(p.CFrame, p.Size + Vector3.one * GAP, other) > 0 then held = true break end
			local c, h = box(p)
			for _, q in { Vector3.zero, Vector3.new(h.X, 0, h.Z) * .8, Vector3.new(-h.X, 0, -h.Z) * .8 } do
				if root:Raycast(c + q, Vector3.new(0, -h.Y - GAP, 0), ray) then held = true break end
			end
			if held then break end
		end
		-- ground may also stand higher than its middle: then it is sunk, not floating
		if not held and a.terrain then
			local g = RaycastParams.new()
			g.FilterType = Enum.RaycastFilterType.Include
			g.FilterDescendantsInstances = { a.terrain }
			g.IgnoreWater = false
			local r = root:Raycast(Vector3.new(mid.X, t.hi.Y + 60, mid.Z), Vector3.new(0, -(size.Y + 60 + GAP), 0), g)
			if r then held = true end
		end
		if not held then
			local r = root:Raycast(Vector3.new(mid.X, t.lo.Y + .05, mid.Z), Vector3.new(0, -400, 0), ray)
			say(a, "floating", t.who, mid, if r then string.format("%.1f over %s", t.lo.Y - r.Position.Y, r.Instance.Name) else "nothing below it")
		end
	end

	-- sunk into the ground
	if a.terrain and shown and small and size.Y > 1.5 then
		local g = RaycastParams.new()
		g.FilterType = Enum.RaycastFilterType.Include
		g.FilterDescendantsInstances = { a.terrain }
		g.IgnoreWater = true
		local r = root:Raycast(Vector3.new(mid.X, t.hi.Y + 12, mid.Z), Vector3.new(0, -(size.Y + 12), 0), g)
		if r then
			local part = (r.Position.Y - t.lo.Y) / size.Y
			if part > .45 then say(a, "sunk", t.who, mid, string.format("%.0f%% of it is under the ground", math.min(part, 1) * 100)) end
		end
	end

	for _, p in parts do
		local c, h = box(p)
		-- a wall one sees but walks through
		if seen(p) and not p.CanCollide and h.Y * 2 >= BODY + 1 and math.max(h.X, h.Z) * 2 >= 3 and not SOFT[p.Material.Name] and not named(p, AIRY) and p.CFrame.UpVector.Y > .9 then
			local stop = false
			for _, q in root:GetPartBoundsInBox(p.CFrame * CFrame.new(0, -p.Size.Y / 2 + 3, 0), Vector3.new(math.max(p.Size.X * .8, 1), 2, math.max(p.Size.Z * .8, 1))) do
				if q ~= p and q.CanCollide then stop = true break end
			end
			if not stop then say(a, "one walks through", p, c, string.format("%.0f wide, %.0f high", math.max(h.X, h.Z) * 2, h.Y * 2)) end
		end
		-- stands in something else
		if small and p.CanCollide and size.X < 24 and size.Z < 24 and math.min(p.Size.X, p.Size.Y, p.Size.Z) > DEEP * 2 + .05 then
			for _, q in root:GetPartBoundsInBox(p.CFrame, p.Size - Vector3.one * DEEP * 2, other) do
				if q.CanCollide and not q:IsA("Terrain") then
					local who = q:FindFirstAncestorOfClass("Model") or q
					local id = who:GetFullName()
					t.hit = t.hit or {}
					if not t.hit[id] and not (a.pairs and a.pairs[id .. "|" .. t.who:GetFullName()]) then
						t.hit[id] = true
						a.pairs = a.pairs or {}
						a.pairs[t.who:GetFullName() .. "|" .. id] = true
						say(a, "stands in something", t.who, c, "in " .. id)
					end
				end
			end
		end
		-- a seat that looks at a wall, or under a ceiling too low to stand up
		if p:IsA("Seat") or p:IsA("VehicleSeat") then
			local me = RaycastParams.new()
			me.FilterDescendantsInstances = { p }
			local front = root:Raycast(p.Position + Vector3.new(0, 2.2, 0), p.CFrame.LookVector * 2.2, me)
			if front then say(a, "seat", p, c, string.format("looks at %s, %.1f before the face", front.Instance.Name, front.Distance)) end
			local up = root:Raycast(p.Position + Vector3.new(0, .6, 0), Vector3.new(0, BODY - 1, 0), me)
			if up then say(a, "seat", p, c, string.format("%s is only %.1f over it", up.Instance.Name, up.Distance)) end
		end
		-- will fall when the game starts
		if not p.Anchored and not p:IsGrounded() and seen(p) then
			a.sum.loose += 1
			if not t.loose then
				t.loose = true
				say(a, "not anchored", t.who, c, "falls when the game starts, unless that is meant")
			end
		end
	end
end

-- goes on for some seconds; true when all has been looked at
function Audit.step(a: any, seconds: number): boolean
	local t0 = os.clock()
	while a.at <= #a.list do
		Audit.look(a, a.list[a.at])
		a.at += 1
		if os.clock() - t0 > seconds then return false end
	end
	return true
end

-- can one walk from here to every seat and every prompt? Studio's own way-finding decides
function Audit.reach(from: Vector3, lo: Vector3?, hi: Vector3?, seconds: number, start: number): (number, { string })
	local Path = game:GetService("PathfindingService")
	local goals, out = {}, {}
	for _, o in workspace:GetDescendants() do
		local p: BasePart? = if o:IsA("Seat") then o elseif o:IsA("ProximityPrompt") and o.Parent and o.Parent:IsA("BasePart") then o.Parent :: BasePart else nil
		if p and not p:FindFirstAncestorOfClass("Tool") then
			local q = p.Position
			if not lo or q.X > lo.X and q.X < (hi :: Vector3).X and q.Z > lo.Z and q.Z < (hi :: Vector3).Z then table.insert(goals, p) end
		end
	end
	local t0 = os.clock()
	for i = start, #goals do
		local p, free = goals[i], false
		for _, d in { Vector3.zero, p.CFrame.LookVector * 3, -p.CFrame.LookVector * 3, p.CFrame.RightVector * 3, -p.CFrame.RightVector * 3 } do
			local way = Path:CreatePath({ AgentRadius = 1.2, AgentHeight = BODY, AgentCanJump = true })
			local good = pcall(function() way:ComputeAsync(from, p.Position + d) end)
			if good and way.Status == Enum.PathStatus.Success then free = true break end
		end
		if not free then table.insert(out, string.format("%s  at %.0f %.0f %.0f  no way there", p:GetFullName(), p.Position.X, p.Position.Y, p.Position.Z)) end
		if os.clock() - t0 > seconds then return i + 1, out end
	end
	return 0, out
end

function Audit.report(a: any): string return game:GetService("HttpService"):JSONEncode({ found = a.found, sum = a.sum, things = #a.list }) end
return Audit
