-- ModuleScript: ReplicatedStorage.VFX.StillDomain
-- A domain skill. A bead of light falls from the caster's hands, a glass dome swells out of the splash and swallows
-- everyone near. Inside: a mirror sea under a painted sky, great engraved rings and rain that stops in mid air when the
-- caster claps. At the end the sky itself cracks and falls away in pieces. Client only, on the effect's clock.
--
--   StillDomain.attach(handle, frame, options, { character = Model })   frame = ground under the caster, facing forward
-- Kit (Folder): Shards (MeshParts with attributes Offset and Full, cut from one dome panel of radius 100), Ring (MeshPart),
--   Bead (MeshPart), Rock (MeshPart), RainFar, Rings, Motes (emitters), Glitter, Column (Beams), Edges (StringValue, JSON list of {u1, v1, u2, v2}), Skins (Folder of SurfaceAppearances: ColorMap = face,
--   EmissiveMask = white, because a textured Neon part is still lit by the map and goes dark at night).
-- The mirror is a trick: the ground is hidden for viewers inside, and the lower half of the dome is painted as a reflection.
-- On Terrain, which cannot be hidden, the sea turns opaque and reflective instead.
local ContentProvider = game:GetService("ContentProvider")
local HttpService = game:GetService("HttpService")

local Lighting = game:GetService("Lighting")
local Domain = {}

local DEFAULT = {
	radius = 200,
	beads = 380, -- glass drops near the caster
	rocks = 20,
	drop = 1.45, -- the bead leaves the hands
	splash = 2.0,
	open = 3.35, -- the dome has its full size
	rise = 5.0, -- the rings stand
	freeze = 5.6, -- clap: time stops
	thaw = 10.0,
	crack = 10.5,
	boom = 11.6,
	finish = 14.2,
	light = "FFC9A0",
	glow = 2.0,
}
local TURN = {
	Front = CFrame.identity,
	Right = CFrame.Angles(0, -math.pi / 2, 0),
	Back = CFrame.Angles(0, math.pi, 0),
	Left = CFrame.Angles(0, math.pi / 2, 0),
	Up = CFrame.Angles(math.pi / 2, 0, 0),
	Down = CFrame.Angles(-math.pi / 2, 0, 0),
}
local hiding -- only one domain at a time may hide the map

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function ghost(p)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	return p
end

-- mirror image in a level surface; true for any part that is symmetric left to right
local function mirrored(c, level)
	local down = Vector3.new(1, -1, 1)
	return CFrame.fromMatrix(Vector3.new(c.X, 2 * level - c.Y, c.Z), -c.XVector * down, c.YVector * down, c.ZVector * down)
end

local function inCharacter(part)
	local m = part:FindFirstAncestorWhichIsA("Model")
	while m do
		if m:FindFirstChildWhichIsA("Humanoid") then
			return true
		end
		m = m:FindFirstAncestorWhichIsA("Model")
	end
	return false
end

function Domain.preload()
	pcall(ContentProvider.PreloadAsync, ContentProvider, { script.Kit })
end

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Domain.attach(handle, frame, options, info)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	local character = info and info.character
	local kit = script.Kit
	local rng = Random.new(7)
	local here = frame * CFrame.new(0, 0.12, 0) -- middle of the dome, on the water
	local center = here.Position

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local under = workspace:Raycast(center + Vector3.yAxis, Vector3.new(0, -4, 0), params)
	local solid = under and under.Instance:IsA("Terrain")

	-- ===== caster: cup the bead, let it go, spread the arms, clap =====
	local pose
	if character then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local free = ease((t - o.drop + 0.08) / 0.22)
			local wide = ease((t - o.splash) / 0.7)
			local clap = math.clamp((t - o.freeze + 0.16) / 0.16, 0, 1) ^ 2
			local lift = ease((t - 0.1) / 1.1)
			local hands = Vector3.new(0, -0.42 + 0.34 * lift, -0.60)
			hands = hands:Lerp(Vector3.new(0, -0.05, -0.55), free):Lerp(Vector3.new(0, -0.18 + 0.12 * lift, -0.22), wide)
			hands = hands:Lerp(Vector3.new(0, 0.02, -0.66), clap)
			local breathe = Vector3.new(0, math.sin(t * 2.2) * 0.02, 0)
			return {
				weight = ease(t / 0.35) * (1 - ease((t - o.freeze - 0.35) / 0.5)),
				drop = body.leg * (0.03 + 0.05 * wide + 0.03 * clap),
				back = 0.05 + 0.16 * wide * (1 - clap),
				twist = 0,
				lean = 0.10 * (1 - free) - 0.10 * wide + 0.16 * clap,
				stance = body.leg * (0.16 + 0.16 * wide),
				hands = body.shoulder + (hands + breathe) * body.arm,
				gap = body.arm * (0.30 + 0.25 * free + (1.75 - 0.55) * wide) * (1 - clap) + body.arm * 0.06 * clap,
				palms = 1,
				wrist = 0.35 * (1 - clap),
			}
		end)
	end

	-- ===== template attachments =====
	local model
	for _, v in handle do
		model = typeof(v) == "Instance" and v:IsA("Model") and v or model
	end
	local beads = {}
	for _, d in model and model:GetDescendants() or {} do
		if d:IsA("Attachment") and d.Name:match("^Bead") then
			table.insert(beads, d)
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "SkillDomain"
	local anchor = ghost(Instance.new("Part"))
	anchor.Name, anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent =
		"Anchor", 1, Vector3.one, CFrame.identity, folder

	-- ===== the dome =====
	local shell = ghost(Instance.new("Part")) -- what people outside see
	shell.Name, shell.Shape, shell.Material, shell.Color, shell.Reflectance =
		"Shell", Enum.PartType.Ball, Enum.Material.Glass, Color3.fromHex("060C14"), 0.25
	shell.Parent = folder
	local shards, parts, frames = {}, {}, {}
	local strike = Vector3.new(0, 0.35, -1).Unit -- where the first crack appears, dome space
	for face, turn in TURN do
		for _, source in kit.Shards:GetChildren() do
			local p = ghost(source:Clone())
			local rest = turn * source:GetAttribute("Offset")
			p.TextureID, p.Material, p.Parent = kit.Skins[face].Value, Enum.Material.Neon, folder
			local dir = rest.Position.Unit
			table.insert(parts, p)
			table.insert(frames, here)
			table.insert(shards, {
				part = p,
				rest = rest,
				full = source:GetAttribute("Full"),
				wait = 0.55 * math.acos(math.clamp(dir:Dot(strike), -1, 1)) / math.pi + rng:NextNumber(0, 0.1),
				push = dir * rng:NextNumber(4, 16)
					+ Vector3.new(rng:NextNumber(-7, 7), rng:NextNumber(0, 10), rng:NextNumber(-7, 7)),
				axis = rng:NextUnitVector(),
				spin = rng:NextNumber(0.3, 1.5),
			})
		end
	end
	local function layout(r)
		local k = r / 100
		for i, s in shards do
			s.part.Size = s.full * k
			frames[i] = here * (s.rest.Rotation + s.rest.Position * k)
		end
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		shell.Size, shell.CFrame = Vector3.one * r * 2.06, here
	end

	-- ===== the sea =====
	local sea = ghost(Instance.new("Part"))
	sea.Name, sea.Shape, sea.Material = "Sea", Enum.PartType.Cylinder, Enum.Material.SmoothPlastic
	sea.Color, sea.Transparency = Color3.fromHex(solid and "0C1822" or "101E2E"), solid and 0 or 0.72
	sea.Reflectance = solid and 0.6 or 0
	sea.CFrame, sea.Parent = here * CFrame.Angles(0, 0, math.pi / 2), folder

	-- ===== rings: three around the sea, three more standing on the horizon like a dial with one hand =====
	local rings = {}
	local function ring(size, turn)
		local p = ghost(kit.Ring:Clone())
		p.Size, p.Parent = kit.Ring:GetAttribute("Full") * size, folder
		local r = { part = p, turn = turn }
		table.insert(rings, r)
		return r
	end
	local rim = ring(1, function()
		return CFrame.identity
	end)
	for i, v in { { 0.88, 40, 4, 0.10 }, { 0.76, 56, 34, -0.13 }, { 0.66, 50, -32, 0.17 } } do
		ring(v[1] * o.radius, function(t, clock, line)
			local up = ease((t - o.open + 0.25 - i * 0.22) / (o.rise - o.open))
			local yaw = math.rad(v[3]) * (1 - line)
			local tilt = math.rad(v[2]) * up + (math.rad(46) - math.rad(v[2])) * line
			return CFrame.new(0, -7 * (1 - up), 0)
				* CFrame.Angles(0, yaw, 0)
				* CFrame.Angles(tilt, 0, 0)
				* CFrame.Angles(0, clock * v[4], 0)
		end)
	end
	local dial = CFrame.new(0, 0, -o.radius * 0.74)
	for i, v in { { 0.54, 0.10 }, { 0.42, -0.14 }, { 0.30, 0.2 } } do
		ring(v[1] * o.radius, function(t, clock)
			local up = ease((t - o.open - i * 0.2) / (o.rise - o.open))
			return dial * CFrame.new(0, -60 * (1 - up), 0) * CFrame.Angles(math.pi / 2, 0, 0) * CFrame.Angles(0, clock * v[2], 0)
		end)
	end
	local arms = {}
	for i = 1, 2 do -- the hand and its reflection
		local p = ghost(Instance.new("Part"))
		p.Name, p.Material, p.Color, p.Parent = "Hand", Enum.Material.Neon, Color3.fromHex("FFE9CC"), folder
		p.Size = Vector3.new(1.3, o.radius * 0.40, 1.3)
		arms[i] = p
	end

	-- ===== rain, ripples, drifting light =====
	local weather = {}
	local function sheet(name, height, wide)
		local p = ghost(Instance.new("Part"))
		p.Name, p.Transparency, p.Size, p.CFrame, p.Parent =
			name, 1, Vector3.new(wide, 1, wide), here * CFrame.new(0, height, 0), folder
		local e = kit[name]:Clone()
		e.Enabled, e.Parent = false, p
		weather[name] = e
	end
	sheet("RainFar", 58, 210)
	sheet("Rings", 0.12, 120)
	sheet("Motes", 9, 120)

	-- drops near the caster are real glass: long while they fall, round once time stops
	local drops, beadFrames, beadParts = {}, {}, {}
	local plenty = o.beads
	o.beads = few(plenty, 130)
	local tall = 46
	for i = 1, o.beads do
		local p = ghost(kit.Bead:Clone())
		local a, r = i * 2.39996, 3 + 60 * math.sqrt(i / o.beads)
		p.Parent = folder
		beadParts[i], beadFrames[i] = p, CFrame.new(0, -4000, 0)
		drops[i] = {
			x = math.cos(a) * r + rng:NextNumber(-1.5, 1.5),
			z = math.sin(a) * r + rng:NextNumber(-1.5, 1.5),
			y = rng:NextNumber(0, tall),
			size = (0.30 + 0.95 * rng:NextNumber() ^ 2.4) * (plenty / o.beads) ^ 0.3,
			pace = rng:NextNumber(0.85, 1.15),
			shift = rng:NextNumber(0, 6),
		}
	end

	-- islands torn out of the sea bed, each with its image in the water. Their light is baked, so they only turn about the vertical.
	local rocks = {}
	local full = kit.Rock:GetAttribute("Full")
	for i = 1, few(o.rocks, 12) do
		local a, r = i * 2.39996 + 0.5, o.radius * rng:NextNumber(0.46, 0.86)
		local size = rng:NextNumber(4, 7) + 17 * rng:NextNumber() ^ 1.6 * r / o.radius
		local tall3 = rng:NextNumber(0.8, 1.4)
		local y = size * tall3 + 6 + rng:NextNumber(4, 64) * (0.3 + r / o.radius)
		if math.sin(a) > -0.90 then -- keep the dial and the sun clear
			local v = {
				at = Vector3.new(math.cos(a) * r, y, math.sin(a) * r),
				yaw = rng:NextNumber(0, 6),
				wait = rng:NextNumber(0, 1.1),
			}
			v.spin, v.size, v.low = rng:NextNumber(-0.10, 0.10), size, size * tall3
			for _, key in { "part", "image" } do
				local p = ghost(kit.Rock:Clone())
				p.Size, p.Parent = full * Vector3.new(size, size * tall3, size * rng:NextNumber(0.8, 1.1)), folder
				v[key] = p
			end
			v.image.Size = v.part.Size
			table.insert(rocks, v)
		end
	end

	-- light: columns on the horizon, rays out of the sun, the sun's road on the water
	local columns = {}
	local function spot(at, look)
		local a = Instance.new("Attachment")
		a.CFrame, a.Parent = here * (look and CFrame.fromMatrix(at, look, look:Cross(Vector3.yAxis)) or CFrame.new(at)), anchor
		return a
	end
	local function column(from, to, w0, w1, color, clear, at)
		local b = kit.Column:Clone()
		b.Attachment0, b.Attachment1, b.Width0, b.Width1 = spot(from), spot(to), w0, w1
		b.Color, b.Enabled, b.Parent = ColorSequence.new(Color3.fromHex(color)), false, anchor
		table.insert(columns, { beam = b, clear = clear, at = at, w0 = w0, w1 = w1, seed = #columns * 3.7 })
	end
	for i = 1, 16 do
		local a = (i - 0.5) / 16 * math.pi * 2
		local r, h = o.radius * 0.88, o.radius * (0.5 + 0.35 * math.noise(i * 1.7, 4))
		local base = Vector3.new(math.sin(a) * r, 0, -math.cos(a) * r)
		column(
			base - Vector3.new(0, h, 0),
			base + Vector3.new(0, h, 0),
			9,
			9,
			i % 2 == 0 and "8CF7D2" or "FFC39A",
			0.12,
			o.open - 0.2 + i * 0.05
		)
	end
	local sunAt = Vector3.new(0, o.radius * 0.095, -o.radius * 0.82)
	for i = 1, 9 do
		local a = math.rad(-80 + (i - 1) * 20)
		local out = Vector3.new(math.sin(a), math.cos(a) * 0.8 + 0.05, 0.75).Unit
		column(sunAt, sunAt + out * o.radius * 0.95, 3, 46 + 14 * math.noise(i, 2), "FFD3A2", 0.80, o.open + 0.5 + 0.06 * i)
	end
	table.sort(rocks, function(a, b)
		return a.size > b.size
	end)
	for i = 1, math.min(9, #rocks) do -- light pours off the largest islands into the sea
		local v = rocks[i]
		column(
			v.at - Vector3.new(0, v.low * 0.6, 0),
			Vector3.new(v.at.X, 0, v.at.Z),
			v.size * 0.9,
			v.size * 0.35,
			"9DFFE0",
			0.25,
			o.rise + v.wait
		)
	end
	local road = kit.Glitter:Clone()
	road.Attachment0 = spot(Vector3.new(0, 0.1, -o.radius * 0.9), Vector3.zAxis)
	road.Attachment1 = spot(Vector3.new(0, 0.1, 26), Vector3.zAxis)
	road.Enabled, road.Parent = false, anchor

	-- ===== cracks along the lines the dome was cut on =====
	local cracks = {}
	local function buildCracks()
		local points = {}
		local function point(face, turn, u, v)
			local key = string.format("%s%.3f,%.3f", face, u, v)
			if not points[key] then
				local a = Instance.new("Attachment")
				local dir = (turn * Vector3.new(u * 2 - 1, v * 2 - 1, -1)).Unit
				a.Position, a.Parent = here * (dir * o.radius * 0.95), anchor
				points[key] = { a, dir }
			end
			return points[key]
		end
		for face, turn in TURN do
			for _, e in HttpService:JSONDecode(kit.Edges.Value) do
				local a, b = point(face, turn, e[1], e[2]), point(face, turn, e[3], e[4])
				local beam = Instance.new("Beam")
				beam.Attachment0, beam.Attachment1, beam.FaceCamera, beam.Segments = a[1], b[1], true, 1
				beam.LightEmission, beam.LightInfluence, beam.Brightness, beam.Enabled = 1, 0, 2.2, false
				beam.Color = ColorSequence.new(Color3.fromHex("FFF4E4"), Color3.fromHex("BFFFE9"))
				beam.Transparency = NumberSequence.new(0.05)
				beam.Parent = anchor
				local angle = math.acos(math.clamp((a[2] + b[2]).Unit:Dot(strike), -1, 1)) / math.pi
				table.insert(cracks, { beam = beam, at = o.crack + angle * 0.95, wide = rng:NextNumber(0.5, 1.6) })
			end
		end
	end

	-- ===== the caster's reflection =====
	-- A true mirror image without negative scale: every limb takes the mirrored place of the opposite limb. The copy keeps its
	-- Humanoid and joints, because layered clothing hangs in its rest shape (bare or broken legs) once the rig is taken apart.
	local floor = under and not solid and under.Position.Y or center.Y -- soles touch soles here, not at the raised water line
	local twin
	if character and not solid then
		local keep = character.Archivable
		character.Archivable = true
		local copy = character:Clone()
		character.Archivable = keep
		if copy then
			twin = { model = copy, mirror = {}, ride = {} }
			for _, d in copy:GetDescendants() do
				if
					d:IsA("LuaSourceContainer")
					or d:IsA("Animator")
					or d:IsA("Sound")
					or d:IsA("BillboardGui")
					or d:IsA("Tool")
				then
					d:Destroy()
				elseif d:IsA("BasePart") then
					ghost(d)
				end
			end
			local human = copy:FindFirstChildOfClass("Humanoid")
			if human then
				human.EvaluateStateMachine = false
				human.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
				human.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
			end
			for _, p in character:GetChildren() do
				if p:IsA("BasePart") then
					local other = p.Name:gsub("Left", "\0"):gsub("Right", "Left"):gsub("%z", "Right")
					local mate = copy:FindFirstChild(other)
					if mate and mate:IsA("BasePart") then
						table.insert(twin.mirror, { p, mate })
					end
				end
			end
			for _, a in copy:GetChildren() do
				local handle2 = a:IsA("Accessory") and a:FindFirstChild("Handle")
				if handle2 then -- worn things ride on the copy's own body part
					local host
					for _, d in handle2:GetDescendants() do
						if d:IsA("RigidConstraint") and d.Attachment0 and d.Attachment1 then
							host = d.Attachment0.Parent == handle2 and d.Attachment1.Parent or d.Attachment0.Parent
						elseif d:IsA("JointInstance") and d.Part0 and d.Part1 then
							host = d.Part0 == handle2 and d.Part1 or d.Part0
						end
					end
					if host and host:IsA("BasePart") then
						table.insert(twin.ride, { host, handle2, host.CFrame:ToObjectSpace(handle2.CFrame) })
					end
				end
			end
			copy.Name = "Reflection"
		end
	end

	local lampSpot, lamp = Instance.new("Attachment"), Instance.new("PointLight")
	lamp.Color, lamp.Shadows, lamp.Brightness, lamp.Range = Color3.fromHex(o.light), false, 0, 34
	lampSpot.Parent, lamp.Parent = anchor, lampSpot
	layout(1)
	folder.Parent = workspace

	-- ===== the map disappears for whoever is inside =====
	-- The sky, the rings and the rocks wear a TextureID, which shows only as much as it is lit: inside, the light is even and full.
	local hidden, light
	local function show()
		if light then
			Lighting.Ambient, Lighting.OutdoorAmbient = light[1], light[2]
			light = nil
		end
		for thing, was in hidden or {} do
			thing.LocalTransparencyModifier = was
		end
		hidden = nil
		if hiding == folder then
			hiding = nil
		end
	end
	local function hide()
		if hidden or (hiding and hiding.Parent) then
			return
		end
		hiding, hidden = folder, {}
		light = { Lighting.Ambient, Lighting.OutdoorAmbient }
		Lighting.Ambient, Lighting.OutdoorAmbient = Color3.fromHex(o.inside or "E4E4E4"), Color3.fromHex(o.inside or "E4E4E4")
		local overlap = OverlapParams.new()
		overlap.FilterType = Enum.RaycastFilterType.Exclude
		overlap.FilterDescendantsInstances = { folder, model }
		overlap.MaxParts = 4000
		for _, p in workspace:GetPartBoundsInRadius(center, o.radius, overlap) do
			if not p:IsA("Terrain") and not inCharacter(p) then
				hidden[p] = p.LocalTransparencyModifier
				p.LocalTransparencyModifier = 1
				for _, d in p:GetChildren() do
					if d:IsA("Decal") then
						hidden[d] = d.LocalTransparencyModifier
						d.LocalTransparencyModifier = 1
					end
				end
			end
		end
	end

	local built, settled, gone = false, false, false
	local fallen, before = 0, 0
	local veiled = false
	local function step(t)
		if gone then
			return
		end
		local camera = workspace.CurrentCamera
		local eye = camera and camera.CFrame.Position or center

		-- bead
		local hand = pose and pose.center() or frame * Vector3.new(0, 3, -1.4)
		local fall = math.clamp((t - o.drop) / (o.splash - o.drop), 0, 1) ^ 2
		local bead = Vector3.new(hand.X, hand.Y + (center.Y + 0.2 - hand.Y) * fall, hand.Z)
		for _, a in beads do
			a.WorldPosition = bead
		end

		-- dome
		local k = math.clamp((t - o.splash) / (o.open - o.splash), 0, 1)
		local r = 0.5 + (o.radius - 0.5) * k ^ 2.3
		local alive = t >= o.splash and t < o.boom
		local broken = t >= o.boom
		if alive and not (settled and k >= 1) then
			layout(r)
			settled = k >= 1
		end
		if t < o.splash then
			workspace:BulkMoveTo(parts, table.create(#parts, CFrame.new(0, -4000, 0)), Enum.BulkMoveMode.FireCFrameChanged)
		end
		shell.Transparency = alive and 0 or 1
		local inside = alive and (eye - center).Magnitude < r * 0.985
		if veiled ~= (alive and not inside) then -- from outside only the black shell shows, or sky panels poke through it
			veiled = alive and not inside
			for _, s in shards do
				s.part.Transparency = veiled and 1 or 0
			end
		end
		if inside then
			hide()
		elseif hidden then
			show()
		end
		if broken then
			local fade = 0
			for i, s in shards do
				local age = math.max(t - o.boom - s.wait, 0)
				local at = s.rest.Position * (o.radius / 100) + s.push * age - Vector3.new(0, 21 * age * age, 0)
				frames[i] = here * (CFrame.new(at) * CFrame.fromAxisAngle(s.axis, s.spin * age) * s.rest.Rotation)
				fade = ease((age - 0.9) / 0.9)
				s.part.Transparency = fade
			end
			workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		end

		-- sea
		local melt = ease((t - o.boom) / 0.7)
		sea.Size = Vector3.new(0.08, r * 1.98, r * 1.98)
		local sink = hidden and not solid and floor - center.Y - 0.05 or 0 -- once the ground is gone the water drops to the soles
		sea.CFrame = here * CFrame.new(0, sink, 0) * CFrame.Angles(0, 0, math.pi / 2)
		sea.Transparency = t < o.splash and 1 or sea:GetAttribute("Base") + (1 - sea:GetAttribute("Base")) * melt

		-- time: runs, stops at the clap, runs again
		local flow = 1 - ease((t - o.freeze) / 0.30)
		local rush = ease((t - o.thaw) / 0.9) * 1.7 -- backwards
		local clock = math.min(t, o.freeze) + 0.12 + math.max(t - o.thaw, 0) * 2.4
		local line = ease((t - o.thaw) / 0.55)
		for _, v in rings do
			local p = v.part
			if v == rim then -- rides on the edge of the growing dome, then sinks
				local sink = ease((t - o.open) / 0.6)
				p.Size = kit.Ring:GetAttribute("Full") * r * 1.03
				p.CFrame = here * CFrame.new(0, -9 * sink, 0) * CFrame.Angles(0, t * 1.4, 0)
				p.Transparency = (t < o.splash or sink >= 1) and 1 or 0
			else
				p.CFrame = here * v.turn(t, clock, line)
				p.Transparency = t < o.open - 0.3 and 1 or melt
			end
		end
		local beat = clock / 0.45 -- the hand moves in ticks, with a small spring
		local whole, part = math.floor(beat), beat % 1
		local swing = whole + math.min(part * 5, 1) + 0.18 * math.sin(math.min(part * 5, 1) * math.pi)
		local up = ease((t - o.open - 0.5) / (o.rise - o.open))
		for i, p in arms do
			local angle = math.rad(-42 + swing * 6)
			local mirror = i == 1 and 1 or -1
			p.CFrame = here
				* dial
				* CFrame.new(0, -60 * (1 - up) * mirror, 0.5)
				* CFrame.Angles(i == 1 and 0 or math.pi, 0, 0)
				* CFrame.Angles(0, 0, -angle * (i == 1 and 1 or -1))
				* CFrame.new(0, p.Size.Y / 2, 0)
			p.Transparency = up <= 0 and 1 or melt
		end

		-- weather
		for name, e in weather do
			local on = t >= o.open - 0.35 and t < (name == "Motes" and o.boom or o.freeze + 0.3)
			if e.Enabled ~= on then
				e.Enabled = on
			end
			if name ~= "Motes" then
				e.TimeScale = t < o.thaw and flow or 1
			end
		end
		weather.RainFar.Squash = NumberSequence.new(3 * math.max(flow, rush / 1.7))
		weather.RainFar.Acceleration = Vector3.new(0, t < o.thaw and 0 or 190, 0) -- the rain goes home

		fallen += (flow - rush) * 46 * math.max(t - before, 0)
		before = t
		local wet = ease((t - o.open + 0.3) / 0.5) * (1 - ease((t - o.boom) / 0.5))
		local since = t - o.freeze - 0.2
		local wobble = since > 0 and t < o.thaw and math.exp(-since * 3.2) * math.cos(since * 24) * 0.42 or 0
		local long = 1 + 11 * math.max(flow, rush / 1.7) ^ 1.5
		for i, b in drops do
			local y = (b.y - fallen * b.pace) % tall
			local near = math.min(y / 2, (tall - y) / 5, 1) -- shrinks at both ends of the fall, so nothing pops
			local w = b.size * wet * math.max(near, 0.02)
			local dx, dy, dz = here.X + b.x - eye.X, here.Y + y - eye.Y, here.Z + b.z - eye.Z
			w *= math.clamp((math.sqrt(dx * dx + dy * dy + dz * dz) - 3) / 9, 0.05, 1) -- none may fill the screen
			local sway = since > 0 and math.sin(t * 0.8 + b.shift) * 0.03 or 0
			beadFrames[i] = wet > 0 and here * CFrame.new(b.x, y + sway, b.z) or CFrame.new(0, -4000, 0)
			local thin = 1 / math.sqrt(long)
			local size = Vector3.new(w * (thin - wobble * 0.5), w * (long * 0.55 + 0.45 + wobble), w * (thin - wobble * 0.5))
			if wet > 0 and (b.last == nil or (b.last - size).Magnitude > 0.004) then
				b.last = size
				beadParts[i].Size = size
			end
		end
		workspace:BulkMoveTo(beadParts, beadFrames, Enum.BulkMoveMode.FireCFrameChanged)

		for _, v in rocks do
			local up = ease((t - o.open - v.wait) / 1.6)
			local drop = math.max(t - o.boom - v.wait * 0.3, 0)
			local at = v.at
				+ Vector3.new(0, -(v.at.Y + 45) * (1 - up) + math.sin(clock * 0.8 + v.wait * 9) * 1.2 - 34 * drop * drop, 0)
			local c = here * CFrame.new(at) * CFrame.Angles(0, v.yaw + clock * v.spin, 0)
			local clear = (up <= 0 or t < o.open) and 1 or ease(drop / 0.9)
			v.part.CFrame, v.part.Transparency = c, clear
			v.image.CFrame = mirrored(c, floor)
			v.image.Transparency = (solid or not inside or c.Y < floor + v.low or t > o.boom) and 1 or clear
		end
		for _, v in columns do
			local on = ease((t - v.at) / 0.7) * (1 - ease((t - o.boom) / 0.4))
			v.beam.Enabled = on > 0.01
			local pulse = 0.8 + 0.4 * math.noise(clock * 0.7, v.seed)
			local flash = 1 + 1.2 * math.exp(-math.max(t - o.freeze, 0) * 3) * (t >= o.freeze and 1 or 0)
			v.beam.Width0, v.beam.Width1 = v.w0 * on * flash, v.w1 * on * flash
			local clear = math.clamp(1 - (1 - v.clear) * on * pulse * flash, 0, 1)
			v.beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, clear),
				NumberSequenceKeypoint.new(0.6, 1 - (1 - clear) * 0.5),
				NumberSequenceKeypoint.new(1, 1),
			})
		end
		local shine = ease((t - o.open) / 1.2) * (1 - melt)
		road.Enabled, road.TextureSpeed = shine > 0.01, 0.10 * flow - 0.2 * rush
		road.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1 - shine),
			NumberSequenceKeypoint.new(0.6, 1 - 0.75 * shine),
			NumberSequenceKeypoint.new(1, 1),
		})

		-- cracks
		if t >= o.crack - 0.4 and not built then
			built = true
			buildCracks()
		end
		for _, c in cracks do
			local age = (t - c.at) / 0.16
			c.beam.Enabled = age > 0 and not broken
			if age > 0 then
				local w = c.wide * math.min(age, 1) * (1 + 0.6 * ease((t - o.boom + 0.2) / 0.2))
				c.beam.Width0, c.beam.Width1 = w, w * 0.5
			end
		end

		if twin then
			local on = inside and t > o.splash + 0.4 and (eye - center).Magnitude < 90
			if on and twin.model.Parent ~= folder then
				twin.model.Parent = folder
			elseif not on and twin.model.Parent then
				twin.model.Parent = nil
			end
			if on then
				for _, v in twin.mirror do
					v[2].CFrame = mirrored(v[1].CFrame, floor)
				end
				for _, v in twin.ride do
					v[2].CFrame = v[1].CFrame * v[3]
				end
			end
		end

		lampSpot.WorldPosition = t < o.splash and bead or here * Vector3.new(3, 6, -9)
		lamp.Brightness = o.glow * (t < o.splash and ease((t - 0.3) / 0.8) * 0.8 or (inside and 1 or 0))
		lamp.Range = t < o.splash and 12 or 40
	end
	sea:SetAttribute("Base", sea.Transparency)
	step(0)
	handle:onStep(step)
	local function cleanup()
		if not gone then
			gone = true
			show()
			if twin then
				twin.model:Destroy()
			end
			folder:Destroy()
		end
	end
	handle:onDone(cleanup)
	return cleanup
end

return Domain
