-- ModuleScript: ReplicatedStorage.VFX.RimeBreaker
-- A sword of cold. The caster is suddenly among the enemies and drives the blade into the ground; frost races out over the floor and
-- everyone it reaches is a statue. Silence. One white moment: the blade has already passed, long straight cuts hang across the picture,
-- crystals tear up out of the ground all round - and then the statues come apart. Client only, on the effect's clock.
--
--   RimeBreaker.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame (where the caster ends, short of the target) })
-- Child it needs: Kit (Folder) with the MeshParts Tall, Row, Low, Husk, Chip1, Chip2 (made by RimeBuild). The sword is MoonSever.Kit.Katana.
-- In the effect template: attachments Blade* ride the blade, Run* the caster, S_* lie where the blade goes in, G_* on the ground under
-- the target, Zone* 5 studs above that, Man1..Man6 at the frozen figures.
local ContentProvider, RunService = game:GetService("ContentProvider"), game:GetService("RunService")
local Rime = {}

Rime.T = {
	hush = 1.15,
	dash = 1.32,
	strike = 1.5, -- the blade goes into the ground
	spread = 0.5, -- seconds the frost needs to its edge
	pull = 2.55, -- the blade comes out again
	glint = 2.72,
	flash = 2.95, -- one white moment
	cuts = 3.0,
	free = 3.75, -- until here the cuts hang still
	erupt = 3.12,
	second = 4.3,
	shatter = 4.45,
	stand = 5.5,
	melt = 7.1,
	length = 9.2,
}
Rime.WIDE = 46 -- how far the frost runs
Rime.NEAR = 34 -- figures this close to the target freeze
Rime.RING = 27 -- radius of the ring of crystals
Rime.MEN = 6
local T = Rime.T
local BLADE, GRIP = 3.5, 0.55
local TAU = math.pi * 2
local LEVEL = Vector3.new(1, 0, 1)
local FAR = CFrame.new(0, -5000, 0)
local SOFT = "rbxassetid://130055490417522"
Rime.FLOOR, Rime.FRONT = "rbxassetid://127572099404415", "rbxassetid://114945366483530" -- pictures Rime_Floor and Rime_Front
local DRAWN = 0.86 -- the drawing ends here, 1 = edge of the picture

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end
local function out(x, power)
	return 1 - (1 - math.clamp(x, 0, 1)) ^ (power or 3)
end
local function grow(age, time) -- shoots up, a little too far, and settles
	if age <= 0 then
		return 0
	end
	local x = age / time
	return x < 1 and 1.09 * out(x, 2.6) or 1 + 0.09 * math.exp(-(x - 1) * 3.2) * math.cos((x - 1) * 5)
end
-- when the frost arrives at this distance from the blade
function Rime.reach(distance)
	return T.strike + T.spread * (1 - math.sqrt(1 - math.clamp(distance / Rime.WIDE, 0, 1)))
end

local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end
local function phone()
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).light()
end

-- every picture is drawn once, too small to notice, so that nothing shows up late in the first cast
function Rime.preload()
	local list, seen = {}, {}
	for _, d in script.Kit:GetChildren() do
		table.insert(list, d)
	end
	for _, d in script.Parent.Rimebreaker:GetDescendants() do
		if d:IsA("ParticleEmitter") and not seen[d.Texture] then
			seen[d.Texture] = d
			table.insert(list, d.Texture)
		end
	end
	table.insert(list, Rime.FLOOR)
	table.insert(list, Rime.FRONT)
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck = Instance.new("Part")
	speck.Name, speck.Size, speck.Transparency, speck.Anchored = "RimeWarmUp", Vector3.one * 0.05, 1, true
	speck.CanCollide, speck.CanTouch, speck.CanQuery, speck.CastShadow = false, false, false, false
	for _, source in seen do
		local e = source:Clone()
		e.Size, e.Transparency = NumberSequence.new(0.05), NumberSequence.new(0.97)
		e.Speed, e.Acceleration, e.LockedToPart, e.ZOffset = NumberRange.new(0), Vector3.zero, true, 0
		e.Rate, e.Lifetime, e.Enabled, e.Parent = 10, NumberRange.new(0.5), true, speck
	end
	for _, id in { SOFT, Rime.FLOOR, Rime.FRONT } do
		local a, b, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
		b.Position = Vector3.new(0.05, 0, 0)
		beam.Attachment0, beam.Attachment1, beam.Texture, beam.FaceCamera = a, b, id, true
		beam.Width0, beam.Width1, beam.Transparency = 0.05, 0.05, NumberSequence.new(0.97)
		a.Parent, b.Parent, beam.Parent = speck, speck, speck
	end
	speck.Parent = workspace
	local start, follow = os.clock(), nil
	follow = RunService.RenderStepped:Connect(function()
		speck.CFrame = workspace.CurrentCamera.CFrame * CFrame.new(0, 0, -4)
		if os.clock() - start > 4 then
			follow:Disconnect()
			speck:Destroy()
		end
	end)
end

function Rime.attach(handle, frame, options, cast)
	options, cast = options or {}, cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -40)
	local flat = (target - frame.Position) * LEVEL
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local forward = ahead.LookVector
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local standing = {} -- the floor is meant, not somebody's head
	for _, h in workspace:QueryDescendants("Humanoid") do
		table.insert(standing, h.Parent)
	end
	params.FilterDescendantsInstances = standing
	local floor = workspace:Raycast(target + Vector3.new(0, 1, 0), Vector3.new(0, -16, 0), params)
	local under = floor and floor.Position or target - Vector3.new(0, 3.2, 0)
	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local to = cast.finish or from + forward * math.max(flat.Magnitude - 12, 0)
	local spot0 = Vector3.new(to.X, under.Y, to.Z) + forward * 2.1 -- where the blade goes in
	local light = phone()
	local rng = Random.new(12)

	local folder = Instance.new("Folder")
	folder.Name = "RimeBreaker"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot(at)
		local a = Instance.new("Attachment")
		a.Position, a.Parent = at or Vector3.zero, anchor
		return a
	end

	-- ===== the body and the sword =====
	-- time, hand (arm lengths from the shoulders), blade direction, its back, drop (leg lengths), twist, lean, stance, both hands
	local UP = Vector3.yAxis
	local KEYS = {
		{ 0.0, Vector3.new(0.45, -0.75, -0.35), Vector3.new(0.3, -0.35, -1), UP, 0.05, 0, 0, 0.4, 0 },
		{ 0.55, Vector3.new(0.42, -0.50, 0.10), Vector3.new(0.25, -0.18, 1), UP, 0.30, -0.75, 0.22, 0.75, 1 },
		{ T.hush, Vector3.new(0.40, -0.55, 0.16), Vector3.new(0.18, -0.24, 1), UP, 0.40, -0.92, 0.34, 0.9, 1 },
		{ T.dash + 0.02, Vector3.new(0.40, -0.45, 0.22), Vector3.new(0.12, -0.10, 1), UP, 0.36, -0.95, 0.5, 1.0, 1 },
		{ T.dash + 0.11, Vector3.new(0.10, 0.62, -0.28), Vector3.new(0.1, 0.8, 0.6), Vector3.new(0, -0.6, 0.8), 0.15, -0.1, -0.1, 0.8, 1 },
		{ T.strike, Vector3.new(0.02, -0.72, -0.72), Vector3.new(0, -1, -0.22), Vector3.new(0, 0.2, -1), 0.60, 0.05, 0.42, 0.95, 1 },
		{ T.pull - 0.05, Vector3.new(0.02, -0.74, -0.70), Vector3.new(0, -1, -0.20), Vector3.new(0, 0.2, -1), 0.63, 0.05, 0.46, 0.95, 1 },
		{ T.pull + 0.32, Vector3.new(-0.42, -0.62, -0.20), Vector3.new(-0.75, -0.10, 0.72), UP, 0.56, 0.95, 0.30, 1.05, 1 },
		{ T.flash, Vector3.new(-0.44, -0.62, -0.16), Vector3.new(-0.70, -0.08, 0.80), UP, 0.58, 1.02, 0.32, 1.05, 1 },
		{ T.flash + 0.06, Vector3.new(0.90, 0.10, -0.42), Vector3.new(0.85, 0.22, -0.5), UP, 0.50, -0.55, 0.14, 1.1, 0 },
		{ T.second - 0.1, Vector3.new(0.93, 0.02, -0.34), Vector3.new(0.92, 0.12, -0.36), UP, 0.52, -0.62, 0.18, 1.1, 0 },
		{ T.second + 0.1, Vector3.new(0.72, -0.72, -0.36), Vector3.new(0.75, -0.55, 0.2), UP, 0.46, -0.30, 0.12, 1.0, 0 },
		{ T.stand, Vector3.new(0.52, -0.84, -0.30), Vector3.new(0.32, -0.62, -0.7), UP, 0.06, -0.10, 0.02, 0.5, 0 },
		{ T.length, Vector3.new(0.50, -0.85, -0.28), Vector3.new(0.3, -0.62, -0.7), UP, 0.03, 0, 0, 0.35, 0 },
	}
	local arm, shoulder, leg = 2, Vector3.new(0, 1, 0), 2
	local function pose(t)
		local a, b = KEYS[1], KEYS[2]
		for i = 1, #KEYS - 1 do
			if t >= KEYS[i][1] then
				a, b = KEYS[i], KEYS[i + 1]
			end
		end
		local k = ease(span(t, a[1], b[1]))
		local function mix(i)
			return a[i] + (b[i] - a[i]) * k
		end
		local drop = mix(5) * leg
		local function hold(key)
			local at = shoulder + key[2] * arm - Vector3.new(0, key[5] * leg, 0)
			return CFrame.lookAt(at, at + key[3], key[4])
		end
		return hold(a):Lerp(hold(b), k), drop, mix(6), mix(7), mix(8), mix(9)
	end
	local source = script.Parent:FindFirstChild("MoonSever")
	source = source and source:FindFirstChild("Kit") and source.Kit:FindFirstChild("Katana")
	local katana = source and source:Clone()
	local steel = {}
	if katana then
		for _, d in katana:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				table.insert(steel, d)
			end
		end
		katana.Parent = folder
	end
	local hand = character and character:FindFirstChild("RightHand")
	if root then
		local made = require(script.Parent.CasterPose).attach(handle, character, function(t, b)
			arm, shoulder, leg = b.arm, b.shoulder, b.leg
			local grip, drop, twist, lean, stance, both = pose(t)
			local side = grip.Position
			local free = shoulder + Vector3.new(-0.5, -0.62 + 0.1 * math.sin(t * 2), -0.1) * arm - Vector3.new(0, drop, 0)
			return {
				weight = ease(t / 0.25) * (1 - ease(span(t, T.length - 1.4, T.length - 0.7))),
				drop = drop,
				twist = twist,
				lean = lean,
				stance = stance * leg,
				hands = side,
				right = side,
				left = free:Lerp((grip * CFrame.new(0, 0, 0.62)).Position, both), -- lower on the grip
				gap = 0.2,
				palms = 0,
			}
		end)
		if not made then
			hand = nil
		end
	end

	-- ===== ice: all pieces are moved in one go =====
	local kit = script.Kit
	local parts, places = {}, {}
	local function ice(name, scale)
		local p = kit[name]:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Size *= scale
		p.CFrame, p.Parent = FAR, folder
		table.insert(parts, p)
		table.insert(places, FAR)
		return #parts, p
	end
	-- the ring: open towards the place the caster came from. It starts at both ends and closes on the far side.
	local teeth = {}
	local function tooth(name, scale, at, face, start, lean)
		local i, p = ice(name, scale)
		local high = p.Size.Y
		teeth[#teeth + 1] = {
			i = i,
			high = high,
			start = start,
			time = 0.2 + 0.012 * high,
			-- sunk a little so that no foot floats
			rest = CFrame.new(under + at) * face * CFrame.Angles(lean or 0, 0, 0) * CFrame.new(0, high * 0.46, 0),
			wait = rng:NextNumber(0, 0.5),
		}
	end
	local OPEN = math.rad(62) -- half the gap
	local n = few(15, 11)
	for i = 1, n do
		local k = (i - 0.5) / n
		local a = OPEN + (TAU - 2 * OPEN) * k + rng:NextNumber(-0.05, 0.05)
		local r = Rime.RING * rng:NextNumber(0.92, 1.18)
		local way = ahead * Vector3.new(math.sin(a), 0, math.cos(a)) -- 0 = towards the caster's start
		local far = 1 - math.abs(k - 0.5) * 2 -- 1 on the far side
		local tall = i % 2 == 0
		tooth(
			tall and "Tall" or "Row",
			(tall and 1.15 or 1.35) * (0.75 + 0.75 * far) * rng:NextNumber(0.85, 1.15),
			way * r,
			tall and CFrame.lookAt(Vector3.zero, way) * CFrame.Angles(0, rng:NextNumber(0, TAU), 0)
				or CFrame.lookAt(Vector3.zero, way) * CFrame.Angles(0, i % 4 == 1 and math.pi or 0, 0),
			T.erupt + 0.34 * far + rng:NextNumber(0, 0.05),
			tall and 0 or -0.16
		)
	end
	for i = 1, few(16, 9) do -- small ones between, some of them already come with the frost
		local a = OPEN * 0.9 + (TAU - 1.8 * OPEN) * ((i * 0.618034) % 1)
		local r = rng:NextNumber(0.7, 1.4) * Rime.RING
		local way = ahead * Vector3.new(math.sin(a), 0, math.cos(a))
		tooth(
			"Low",
			rng:NextNumber(0.7, 1.7),
			way * r,
			CFrame.Angles(0, rng:NextNumber(0, TAU), 0),
			i % 3 == 0 and Rime.reach((under + way * r - spot0).Magnitude) or T.erupt + rng:NextNumber(0.05, 0.4)
		)
	end
	for i = 1, 5 do -- round the blade in the ground
		local a = i / 5 * TAU + 0.4
		local at = spot0 - under + ahead * Vector3.new(math.cos(a) * 1.5, 0, math.sin(a) * 1.3 - 0.4)
		tooth("Low", rng:NextNumber(0.22, 0.4), at, CFrame.Angles(0, a, 0), T.strike + 0.02 * i)
	end

	-- the figures the frost reaches
	local men = {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if #men < Rime.MEN and model and model:GetAttribute("Dummy") then
			local home, box = model:GetBoundingBox() -- the middle of the body; the pivot of a figure may be at its feet
			local away = (home.Position - under) * LEVEL
			if away.Magnitude <= Rime.NEAR and math.abs(home.Y - under.Y) < 24 then
				local m = { home = home, start = Rime.reach(((home.Position - spot0) * LEVEL).Magnitude), chips = {}, wait = #men * 0.03 }
				m.i, m.husk = ice("Husk", math.clamp(box.Y / 6.2, 0.6, 1.8))
				m.size = m.husk.Size
				m.turn = CFrame.Angles(0, rng:NextNumber(0, TAU), 0)
				m.foot, m.base = ice("Low", rng:NextNumber(0.75, 0.95))
				m.under = CFrame.new(home.X, under.Y, home.Z) * CFrame.Angles(0, rng:NextNumber(0, TAU), 0)
				table.insert(men, m)
			end
		end
	end
	for _, m in men do
		for i = 1, few(26, 12) do
			local scale = 0.3 + 0.95 * rng:NextNumber() ^ 2
			local k = ice(i % 2 == 0 and "Chip1" or "Chip2", scale)
			local way = rng:NextUnitVector()
			m.chips[i] = {
				i = k,
				at = m.home.Position + Vector3.new(way.X * 1.4, way.Y * 2.4, way.Z * 1.2),
				push = Vector3.new(way.X, 0, way.Z) * rng:NextNumber(6, 34) + forward * rng:NextNumber(2, 22) + UP * rng:NextNumber(4, 34),
				face = CFrame.Angles(rng:NextNumber(0, TAU), rng:NextNumber(0, TAU), 0),
				axis = rng:NextUnitVector(),
				spin = rng:NextNumber(3, 13),
				rest = 0.42 * scale,
				melt = rng:NextNumber(0, 1),
			}
		end
	end

	local GRAVITY = 62
	local function moveIce(t)
		for _, c in teeth do
			local up = grow(t - c.start, c.time)
			local gone = ease(span(t, T.melt + c.wait, T.melt + c.wait + 1.3))
			places[c.i] = up > 0 and gone < 1 and c.rest * CFrame.new(0, -c.high * 1.12 * (1 - up + gone), 0) or FAR
		end
		for _, m in men do
			local up = grow(t - m.start, 0.22)
			local burst = T.shatter + m.wait
			local whole = up > 0 and t < burst
			if whole then
				local size = m.size * math.max(up, 0.05)
				if (size - m.husk.Size).Magnitude > 0.02 then
					m.husk.Size = size
				end
			end
			places[m.i] = whole and m.home * m.turn or FAR
			local gone = ease(span(t, T.melt, T.melt + 1.2))
			places[m.foot] = up > 0 and gone < 1 and m.under * CFrame.new(0, m.base.Size.Y * (0.42 - 1.1 * (1 - math.min(up, 1) + gone)), 0) or FAR
			for _, c in m.chips do
				local age = t - burst
				if age < 0 then
					places[c.i] = FAR
				else
					local ground = under.Y + c.rest
					local drop = math.max(c.at.Y - ground, 0)
					local land = (c.push.Y + math.sqrt(c.push.Y ^ 2 + 2 * GRAVITY * drop)) / GRAVITY
					local side = c.push * LEVEL
					local at
					if age < land then
						at = c.at + side * age + UP * (c.push.Y * age - GRAVITY * age * age / 2)
					else -- one low hop, then it slides: ice on ice
						local after, hop = age - land, 0.28 * (GRAVITY * land - c.push.Y)
						at = c.at + side * (land + 0.55 * (1 - math.exp(-after * 2)))
						at = Vector3.new(at.X, ground + math.max(hop * after - GRAVITY * after * after / 2, 0), at.Z)
					end
					local sink = ease(span(t, T.melt - 0.4 + c.melt, T.melt + 0.5 + c.melt))
					local turn = c.spin * (math.min(age, land) + 0.45 * (1 - math.exp(-math.max(age - land, 0) * 2.6)))
					places[c.i] = sink < 1 and CFrame.new(at.X, math.max(at.Y, ground) - 2.4 * c.rest * sink, at.Z) * CFrame.fromAxisAngle(c.axis, turn) * c.face or FAR
				end
			end
		end
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
	end

	-- ===== the cuts: dead straight, right across the picture, their colours slightly apart like in a lens =====
	local function ray(a, b, color, bright)
		local beam = Instance.new("Beam")
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = SOFT, Enum.TextureMode.Stretch, 1, 0
		beam.Attachment0, beam.Attachment1, beam.Color, beam.FaceCamera, beam.Segments = a, b, ColorSequence.new(Color3.fromHex(color)), true, 8
		beam.LightEmission, beam.LightInfluence, beam.Brightness, beam.Enabled = 1, 0, bright, false
		beam.Parent = anchor
		return beam
	end
	local FADE = {}
	for i = 0, 10 do -- ends run out to nothing
		FADE[i] = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.16, i / 10),
			NumberSequenceKeypoint.new(0.84, i / 10),
			NumberSequenceKeypoint.new(1, 1),
		})
	end
	local HUES = light and { "FFFFFF", "3C7DFF" } or { "FFFFFF", "FF3D6E", "35FFD0", "3C6BFF" }
	local cuts = {}
	-- across the view: x to the right, y up, turn = slope; z = how far behind the target
	local PLAN = {
		{ 0, 7, 0.10, 4, 1.5 },
		{ -4, 9, -0.52, 9, 1.0 },
		{ 6, 6, 0.74, 2, 0.8 },
		{ 2, 14, -0.16, 14, 1.1 },
		{ -9, 5, 0.38, 6, 0.7 },
		{ 9, 10, -0.95, 10, 0.8 },
		{ -2, 4, -0.05, -2, 0.6 },
		{ 4, 18, 0.24, 18, 0.9 },
		{ -12, 12, 1.12, 8, 0.6 },
		{ 0, 7, -0.33, 0, 0.7 },
	}
	for i, p in PLAN do
		local dir = ahead * Vector3.new(math.cos(p[3]), math.sin(p[3]), 0)
		local c = {
			at = under + ahead * Vector3.new(p[1], p[2], -p[4]),
			dir = (dir + forward * (i % 2 == 0 and 0.22 or -0.18)).Unit,
			long = 150 + 12 * (i % 3),
			wide = p[5],
			start = T.cuts + (i == 1 and 0 or 0.05 + 0.035 * i),
			rays = {},
		}
		for k, hue in HUES do
			local a, b = spot(), spot()
			c.rays[k] = { a = a, b = b, beam = ray(a, b, hue, k == 1 and 2 or 1.6) }
		end
		cuts[i] = c
	end
	-- ===== the frozen floor and the bright front that runs ahead of it =====
	local function sheet(picture, height, emission, influence)
		local a, b = spot(), spot()
		local beam = ray(a, b, "FFFFFF", 1)
		beam.Texture, beam.FaceCamera, beam.Segments, beam.LightEmission, beam.LightInfluence = picture, false, 4, emission, influence
		local here = false
		return function(radius, veil, bright)
			here = here or ContentProvider:GetAssetFetchStatus(picture) == Enum.AssetFetchStatus.Success -- until then it would be a white square
			local on = here and floor ~= nil and radius > 0.5 and veil < 0.99
			beam.Enabled = on
			if on then
				local half = radius / DRAWN
				local mid = spot0 + UP * height
				a.CFrame = CFrame.fromMatrix(mid - forward * half, forward, forward:Cross(UP))
				b.CFrame = CFrame.fromMatrix(mid + forward * half, forward, forward:Cross(UP))
				beam.Width0, beam.Width1 = half * 2, half * 2
				beam.Transparency, beam.Brightness = NumberSequence.new(veil), bright
			end
		end
	end
	local frozen, front = sheet(Rime.FLOOR, 0.07, 0.05, 0.22), sheet(Rime.FRONT, 0.13, 1, 0)
	local function openFloor(t)
		local age = t - T.strike
		local radius = age > 0 and Rime.WIDE * out(age / T.spread, 2) or 0
		frozen(radius, 0.06 + 0.94 * ease(span(t, T.melt, T.length - 0.3)), 0.8 + 0.5 * math.exp(-math.max(age, 0) * 1.6))
		front(radius, ease(span(age, T.spread * 0.3, T.spread * 2.1)), 2)
	end

	local eye = workspace.CurrentCamera
	local function openCuts(t)
		for i, c in cuts do
			local age = t - c.start
			local on = age > 0 and t < T.free + 0.6
			if on or c.on then
				c.on = on
				local run = out(age / 0.07, 2)
				local gone = ease(span(t, T.free + 0.02 * i, T.free + 0.35 + 0.02 * i))
				local flare = math.exp(-age * 9)
				local a, b = c.at - c.dir * c.long / 2, c.at + c.dir * c.long / 2
				if i % 2 == 0 then
					a, b = b, a
				end
				b = a:Lerp(b, math.max(run, 0.02))
				local side = c.dir:Cross((eye.CFrame.Position - c.at).Unit)
				side = side.Magnitude > 0.05 and side.Unit or UP
				local far = (eye.CFrame.Position - c.at).Magnitude
				local width = math.max(c.wide * (0.16 + 0.9 * flare) * (1 - 0.8 * gone), far * 0.0026)
				for k, r in c.rays do
					local apart = k == 1 and 0 or (k - 3) * (0.2 + 0.5 * flare) * (0.5 + 0.5 * c.wide) * (light and 0.5 or 1)
					r.a.Position, r.b.Position = a + side * apart, b + side * apart
					r.beam.Enabled = on and gone < 0.98
					r.beam.Width0, r.beam.Width1 = width * (k == 1 and 1 or 2), width * (k == 1 and 1 or 2)
					r.beam.Transparency = FADE[math.clamp(math.floor((k == 1 and 0.05 or 0.4) * 10 + 10 * gone), 0, 10)]
				end
			end
		end
	end
	-- the second, short wink of steel: one line through every statue
	local winks = {}
	for i, m in men do
		local a, b = spot(), spot()
		local lean = (i % 2 == 0 and -1 or 1) * (0.5 + 0.2 * i)
		local dir = ahead * Vector3.new(math.cos(lean), math.sin(lean), 0)
		winks[i] = { a = a, b = b, beam = ray(a, b, "FFFFFF", 4), at = m.home.Position + UP * 0.6, dir = dir, start = T.second + m.wait * 1.5 }
	end
	local function wink(t)
		for _, w in winks do
			local age = t - w.start
			w.beam.Enabled = age > 0 and age < 0.4
			if w.beam.Enabled then
				local long = 13 * out(age / 0.06, 2)
				w.a.Position, w.b.Position = w.at - w.dir * long, w.at + w.dir * long
				w.beam.Width0, w.beam.Width1 = 0.9 * math.exp(-age * 9), 0.9 * math.exp(-age * 9)
				w.beam.Transparency = FADE[math.clamp(math.floor(10 * ease(span(age, 0.12, 0.4))), 0, 10)]
			end
		end
	end

	-- ===== light: cold that really falls on the floor and the figures =====
	local function lamp(range, color, at)
		local a, l = spot(at), Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = Color3.fromHex(color), range, 0, false, a
		return l, a
	end
	local edge, edgeAt = lamp(14, "BFDDFF")
	local key = lamp(60, "8FBCFF", under + UP * 11 - forward * 6)
	key.Shadows = not light
	local low = lamp(34, "A9D0FF", spot0 + UP * 2.4)
	local ringLamps = {}
	for i = 1, few(4, 2) do -- the ring is lit from its own feet
		local a = OPEN + (TAU - 2 * OPEN) * (i - 0.5) / few(4, 2)
		ringLamps[i] = lamp(34, "7FB2FF", under + ahead * Vector3.new(math.sin(a), 0, math.cos(a)) * (Rime.RING - 6) + UP * 4)
	end

	-- ===== template pieces =====
	local blades, runs, been = {}, {}, {}
	for _, model in handle do -- some players list the model twice; placing its attachments twice would double the offset
		if typeof(model) == "Instance" and model:IsA("Model") and not been[model] then
			been[model] = true
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					local man = tonumber(d.Name:match("^Man(%d+)"))
					if d.Name:match("^Blade") then
						table.insert(blades, { a = d, rest = d.CFrame })
					elseif d.Name:match("^Run") then
						table.insert(runs, d)
					elseif d.Name:match("^S_") then
						d.WorldCFrame = (ahead + spot0) * d.CFrame
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + under) * d.CFrame
					elseif d.Name:match("^Zone") then
						d.WorldCFrame = (ahead + under + UP * 5) * d.CFrame
					elseif man then
						if men[man] then
							d.WorldCFrame = ahead + men[man].home.Position
						else
							d:Destroy()
							continue
						end
					end
					if not floor and d.Name:match("^[GS]_") then
						for _, e in d:GetChildren() do
							e.Transparency = NumberSequence.new(1)
						end
					end
				end
			end
		end
	end

	folder.Parent = workspace
	local landed, shown = false, -1
	local function step(t)
		if root and t >= T.dash and not landed then
			landed = t >= T.strike
			root.CFrame = from:Lerp(to, span(t, T.dash, T.strike - 0.03) ^ 1.25)
		end
		local here = root and root.CFrame or from:Lerp(to, span(t, T.dash, T.strike))
		local grip = pose(t)
		local place = here * grip
		if hand and hand.Parent then
			place = place.Rotation + hand.Position
		end
		if katana then
			katana.PrimaryPart.CFrame = place
			local veil = 1 - ease(span(t, 0.05, 0.4)) * (1 - ease(span(t, T.length - 1.6, T.length - 0.9)))
			if veil ~= shown then
				shown = veil
				for _, p in steel do
					p.LocalTransparencyModifier = veil
				end
			end
		end
		for _, b in blades do
			b.a.WorldCFrame = place * CFrame.new(0, 0, -GRIP) * b.rest
		end
		for _, a in runs do
			a.WorldCFrame = ahead + Vector3.new(here.X, under.Y + 1, here.Z)
		end
		moveIce(t)
		openFloor(t)
		openCuts(t)
		wink(t)

		edgeAt.WorldPosition = place * Vector3.new(0, 0, -GRIP - BLADE * 0.6)
		local gather = ease(span(t, 0.2, T.hush)) * (1 - span(t, T.strike, T.strike + 0.2))
		local glint = t >= T.glint and math.exp(-(t - T.glint) * 6) or 0
		edge.Brightness = 1.3 * gather + 2.2 * glint
		local hit = t >= T.strike and math.exp(-(t - T.strike) * 2.6) or 0
		local flash = t >= T.flash and math.exp(-(t - T.flash) * 2.2) or 0
		local broke = t >= T.shatter and math.exp(-(t - T.shatter) * 2.4) or 0
		local rest = 1 - ease(span(t, T.melt - 0.4, T.length - 0.5))
		key.Brightness = 1.5 * hit + 1.1 * flash + 1.0 * broke + 0.42 * span(t, T.strike, T.strike + 0.4) * rest
		low.Brightness = 2.4 * hit + 0.4 * span(t, T.strike, T.strike + 0.3) * rest
		for _, l in ringLamps do
			l.Brightness = (0.34 + 0.5 * flash + 0.35 * broke) * span(t, T.erupt, T.erupt + 0.3) * rest
		end
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		folder:Destroy()
	end)
end

return Rime
