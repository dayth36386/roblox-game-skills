-- ModuleScript: ReplicatedStorage.VFX.AbyssBeam
-- A beam of darkness. A ball of black spiked fluid grows at the hip while the caster's shadow comes alive, everything goes quiet,
-- then a clawed maw on a rope of black strands tears over the ground, is pushed a second time, swallows the light at the far end,
-- closes to a point and bursts into thorns. Client only, on the effect's clock.
--
--   AbyssBeam.attach(handle, frame, options, { to = Vector3, character = Model })
-- Child it needs: Kit (Folder), made by AbyssBuild: Core, Rope, Maw, Thorns, Tendril, Ball, Dome, Rock, beams Flow, Sheath, Halo, Coil, Trench, Bolt, emitter Fire.
-- In the effect template: attachments Hand* ride the hands, Tip* the front of the beam, End* the middle of the swallowing ball,
-- Start* stay where the caster stands, G_* on the ground under the target, Eclipse in the sky; the parts Gather and Devour pull streaks in.
local ContentProvider, RunService = game:GetService("ContentProvider"), game:GetService("RunService")
local Abyss = {}

Abyss.T = {
	draw = 0.35, -- hands at the hip
	gulps = { 0.55, 1.35, 2.15 }, -- the ball grows in three swallows
	wake = 1.0, -- the shadow puts out its arms
	hush = 3.1, -- everything is pulled into the ball
	fire = 3.4,
	bite = 3.95, -- the maw reaches the target
	surge = 4.9, -- second push
	stop = 6.15,
	shut = 0.4,
	devour = 6.1, -- the ball at the far end swells
	full = 6.75,
	fold = 7.0,
	boom = 7.3,
	rest = 7.4, -- the caster lets go
	sink = 9.5, -- thorns go back into the ground
	back = 10.0, -- the figures stand again
	length = 11.6,
}
Abyss.BALL = 21 -- radius of the swallowing ball
local T = Abyss.T
local WIDE = 4.8 -- radius of the beam: the rope is about 0.9 thick in its own units
local LENGTH = 4 -- of one rope mesh
local ROCKS, SPIKES, ARMS, BOLTS, RAYS, FIRES = 34, 18, 10, 11, 9, 9
local TAU = math.pi * 2
local FAR = CFrame.new(0, -5000, 0)
local MIDDLE = {} -- where the origin of each model is, seen from the middle of its mesh; AbyssBuild writes it on the parts
local BLACK, VIOLET, ROSE = Color3.fromHex("050208"), Color3.fromHex("8A3BFF"), Color3.fromHex("FF3FA8")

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
local function wobble(age, speed, stiff)
	return age < 0 and 0 or math.exp(-(stiff or 5) * age) * math.cos((speed or 20) * age)
end

local function pictures()
	local list = {}
	for _, source in { script:FindFirstChild("Kit"), script.Parent:FindFirstChild("AbyssTorrent") } do
		for _, d in source:GetDescendants() do
			if (d:IsA("ParticleEmitter") or d:IsA("Beam")) and d.Texture ~= "" then
				list[d.Texture] = d
			end
		end
	end
	return list
end
local function warm(speck) -- a picture or skin only comes down for real once it is drawn: draw all of them, tiny and almost clear
	for id in pictures() do
		local a, b, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
		b.Position = Vector3.new(0.05, 0, 0)
		beam.Attachment0, beam.Attachment1, beam.Texture, beam.FaceCamera = a, b, id, true
		beam.Width0, beam.Width1, beam.Transparency = 0.05, 0.05, NumberSequence.new(0.97)
		a.Parent, b.Parent, beam.Parent = speck, speck, speck
	end
	local list = {}
	for _, source in script.Kit:GetChildren() do
		if source:IsA("MeshPart") then
			local p = source:Clone()
			p.Size *= 0.03 / math.max(p.Size.X, p.Size.Y, p.Size.Z)
			p.Parent = speck
			table.insert(list, p)
		end
	end
	return list
end
local function newSpeck()
	local speck = Instance.new("Part")
	speck.Name, speck.Size, speck.Transparency, speck.Anchored = "AbyssWarmUp", Vector3.one * 0.05, 1, true
	speck.CanCollide, speck.CanTouch, speck.CanQuery, speck.CastShadow = false, false, false, false
	return speck, warm(speck)
end
local function follow(speck, list)
	local place = workspace.CurrentCamera.CFrame * CFrame.new(0, 0, -4)
	speck.CFrame = place
	for _, p in list do
		p.CFrame = place
	end
end
function Abyss.preload()
	local list = {}
	for id in pictures() do
		table.insert(list, id)
	end
	for _, d in script:WaitForChild("Kit"):GetDescendants() do
		if d:IsA("MeshPart") then
			table.insert(list, d)
		end
	end
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck, parts = newSpeck()
	speck.Parent = workspace
	local start, link = os.clock(), nil
	link = RunService.RenderStepped:Connect(function()
		follow(speck, parts)
		if os.clock() - start > 5 then
			link:Disconnect()
			speck:Destroy()
		end
	end)
end

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Abyss.attach(handle, frame, _options, cast)
	ROCKS, SPIKES, ARMS, BOLTS, RAYS, FIRES = few(34, 17), few(18, 8), few(10, 6), few(11, 7), few(9, 5), few(9, 5)
	cast = cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 5, -100)
	local flat = (target - frame.Position) * Vector3.new(1, 0, 1)
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore = character and { character } or {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		table.insert(ignore, h.Parent)
	end
	params.FilterDescendantsInstances = ignore
	local function groundBelow(p, depth)
		return workspace:Raycast(p + Vector3.new(0, 1, 0), Vector3.new(0, -depth, 0), params)
	end
	local floor = groundBelow(target, 20)
	local under = floor and floor.Position or target - Vector3.new(0, 5, 0)
	local base = ahead + frame.Position
	local mark = ahead + under
	local heart = under + Vector3.new(0, floor and Abyss.BALL * 0.72 or 5, 0) -- middle of the swallowing ball
	local rng = Random.new(31)
	local kit = script.Kit
	for _, p in kit:GetChildren() do
		MIDDLE[p.Name] = p:GetAttribute("Middle")
	end

	local folder = Instance.new("Folder")
	folder.Name = "AbyssBeam"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot()
		local a = Instance.new("Attachment")
		a.Parent = anchor
		return a
	end
	local parts, places = {}, {}
	local function add(name)
		local p = kit[name]:Clone()
		p.CFrame, p.Parent = FAR, folder
		table.insert(parts, p)
		table.insert(places, FAR)
		return { i = #parts, part = p, name = name, base = kit[name].Size, was = Vector3.zero }
	end
	local function put(piece, cf, scale) -- scale: number or Vector3 in the model's own units; its origin sits at cf
		if not cf then
			places[piece.i] = FAR
			return
		end
		scale = typeof(scale) == "Vector3" and scale or Vector3.one * scale
		if (scale - piece.was).Magnitude > 0.004 * scale.Magnitude then
			piece.was = scale
			piece.part.Size = piece.base * scale
		end
		places[piece.i] = cf * CFrame.new(MIDDLE[piece.name] * scale)
	end
	local early, earlyParts = newSpeck()
	early.Parent = folder

	-- ===== the body: hands to the hip, coil, thrust, lean into the second push =====
	local pose
	if root then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local drawn = ease(t / T.draw)
			local coil = ease(span(t, T.hush - 0.35, T.hush + 0.1))
			local thrust = out(span(t, T.fire - 0.07, T.fire + 0.07), 3)
			local push = out(span(t, T.surge - 0.05, T.surge + 0.1), 3) * (1 - ease(span(t, T.stop, T.stop + 0.3)))
			local dip = ease(span(t, T.surge - 0.3, T.surge - 0.08)) * (1 - span(t, T.surge - 0.05, T.surge + 0.05)) -- arms give way before they push
			local load = 0
			for _, at in T.gulps do
				load = math.max(load, t >= at and math.exp(-(t - at) * 4) or 0)
			end
			local shake = t < T.hush and 0.03 + 0.05 * span(t, 1, T.hush) or t < T.fire and 0 or t < T.stop and 0.05 + 0.05 * push or 0
			local tremble = Vector3.new(math.noise(t * 15, 1), math.noise(t * 15, 5), math.noise(t * 15, 9)) * shake
			local hip = body.shoulder + Vector3.new(0.66, -0.72 - 0.10 * coil - 0.05 * load, 0.10 + 0.22 * coil) * body.arm
			local aim = frame:PointToObjectSpace(target)
			local pitch = math.atan2(aim.Y - body.shoulder.Y - 3, Vector3.new(aim.X, 0, aim.Z).Magnitude)
			local front = body.shoulder + Vector3.new(0, -0.12 + math.sin(pitch) * 0.9 - 0.1 * dip, (-0.97 + 0.28 * dip) * math.cos(pitch)) * body.arm
			return {
				weight = drawn * (1 - ease(span(t, T.rest, T.rest + 0.6))),
				drop = body.leg * (0.15 + 0.08 * coil + 0.03 * load - 0.02 * thrust + 0.09 * push + 0.05 * dip),
				back = 0.14 * coil * (1 - thrust) - 0.32 * thrust + 0.16 * dip - 0.12 * push,
				twist = -0.78 * (1 - thrust) - 0.14 * coil * (1 - thrust) + 0.06 * thrust,
				lean = 0.20 + 0.08 * coil + 0.08 * thrust + 0.16 * push - 0.18 * dip,
				stance = body.leg * (0.44 + 0.08 * push),
				hands = hip:Lerp(front, thrust) + tremble,
				gap = 0.22 + 0.14 * (1 - thrust) * span(t, 0.5, 2.4) * (1 - coil),
				palms = thrust,
			}
		end)
	end
	local function hands(t)
		if pose then
			return pose.center()
		end
		return frame * Vector3.new(1.3, 2.3, 0.2):Lerp(Vector3.new(0, 3.3, -2), ease(span(t, T.fire - 0.1, T.fire + 0.05)))
	end

	-- the body itself darkens: only its outline stays lit
	local paint = Instance.new("Highlight")
	paint.FillColor, paint.OutlineColor, paint.DepthMode = BLACK, VIOLET, Enum.HighlightDepthMode.Occluded
	paint.FillTransparency, paint.OutlineTransparency, paint.Adornee, paint.Enabled, paint.Parent = 1, 1, character, false, folder
	local function tint(t)
		local on = character ~= nil and t > 0.3 and t < T.rest + 1
		paint.Enabled = on
		if on then
			local dark = 0.30 * ease(span(t, 0.4, 2.6)) + 0.55 * ease(span(t, T.hush, T.hush + 0.15))
			dark = math.max(dark * (1 - ease(span(t, T.fire + 0.1, T.fire + 0.8))), 0)
			local off = 1 - ease(span(t, T.rest, T.rest + 1))
			paint.FillTransparency = 1 - dark * off
			paint.OutlineTransparency = 1 - (0.35 + 0.6 * ease(span(t, T.hush, T.hush + 0.1))) * off * ease(span(t, 0.3, 1.5))
		end
	end

	-- ===== the ball between the hands =====
	local core = add("Core")
	local function ballSize(t)
		local s = 0
		for i, at in T.gulps do
			local a = t - at
			s += a > 0 and ({ 0.38, 0.36, 0.42 })[i] * (1 - math.exp(-7 * a) * math.cos(15 * a)) or 0
		end
		local fold = ease(span(t, T.hush, T.fire - 0.06))
		return s * (1 - 0.72 * fold) * (1 - span(t, T.fire, T.fire + 0.05))
	end
	local function ballAt(t, hand, aim)
		if t < T.fire then -- hangs off the palms so that it does not swallow the body
			return hand + frame:VectorToWorldSpace(Vector3.new(0.55, -0.2, -0.15)) * math.min(1, 0.4 + ballSize(t))
		end
		return hand + aim * 1.7
	end
	local function growl(t, at)
		local s = ballSize(t)
		if t > T.fire - 0.01 and t < T.stop + 0.3 then -- stays as the mouth of the beam
			s = 1.15 * (1 + 0.25 * ease(span(t, T.surge, T.surge + 0.1))) * (1 - ease(span(t, T.stop, T.stop + 0.3)))
		end
		if s < 0.02 then
			return put(core)
		end
		local jab = function(k)
			return 1 + 0.13 * math.noise(t * 9, k) + 0.05 * math.sin(t * 47 + k * 2)
		end
		put(core, CFrame.new(at) * CFrame.Angles(t * 1.7, t * 2.3, t * 1.1), Vector3.new(jab(1), jab(4), jab(8)) * s)
	end

	-- ===== the beam: rope pieces that turn like a screw, a maw in front =====
	local muzzle = base * Vector3.new(0, 3.2, -3)
	local way = (target - muzzle).Unit
	local reach = (target - muzzle).Magnitude
	local ropes = {}
	do
		local from = 0
		for _, part in { { 3.2, 0.34 }, { 4.6, 0.56 }, { 6.5, 0.80 } } do -- swells up from the hands
			table.insert(ropes, { a = from, b = from + part[1], thick = part[2], piece = add("Rope") })
			from += part[1]
		end
		local n = math.max(1, math.round((reach - from) / 15.5))
		for i = 1, n do
			table.insert(ropes, { a = from + (reach - from) * (i - 1) / n, b = from + (reach - from) * i / n, thick = 1, piece = add("Rope") })
		end
	end
	local maw = add("Maw")
	local function tipAt(t) -- how far the front is
		local k = span(t, T.fire, T.bite)
		return reach * (0.55 * k + 0.45 * k * k)
	end
	local function swell(t)
		local s = 0.55 + 0.45 * out(span(t, T.fire, T.fire + 0.25), 2)
		s += 0.62 * ease(span(t, T.surge, T.surge + 0.14)) + 0.22 * wobble(t - T.surge - 0.12, 26, 6)
		return s * (1 - 0.88 * ease(span(t, T.stop, T.stop + T.shut)))
	end
	local function rope(t, from)
		local on = t >= T.fire and t < T.stop + T.shut
		local aim = (target - from).Unit
		local stand = CFrame.lookAt(from, target)
		if not on then
			for _, r in ropes do
				put(r.piece)
			end
		else
			local tip = tipAt(t)
			local tail = reach * ease(span(t, T.stop, T.stop + T.shut)) ^ 1.6 -- lets go of the hands and is drawn into the ball
			local s = WIDE * swell(t)
			local spin = -t * 11
			for i, r in ropes do
				local a, b = math.max(r.a, tail), math.min(r.b, tip)
				if b - a < 0.3 then
					put(r.piece)
				else
					local bulge = 1 + 0.12 * math.sin(t * 34 - (a + b) * 0.09) -- knots of pressure run along it
					local w = s * r.thick * bulge
					put(r.piece, stand * CFrame.new(0, 0, -(a + b) / 2) * CFrame.Angles(0, 0, spin), Vector3.new(w, w, (b - a) / LENGTH * 1.01))
				end
			end
		end
		-- the maw flies, bites, and hangs on until the ball has eaten it
		local gape = 1
		if t >= T.fire + 0.02 and t < T.devour + 0.35 then
			local bitten = t - T.bite
			local size = 4.4 * (0.35 + 0.65 * out(span(t, T.fire, T.fire + 0.2), 2)) * (1 + 0.35 * ease(span(t, T.surge, T.surge + 0.12)))
			if bitten > 0 then
				gape = 1 - 0.32 * math.exp(-bitten * 5) + 0.07 * math.sin(t * 40) * math.exp(-bitten)
			else
				gape = 1 + 0.16 * math.sin(t * 38)
			end
			size *= 1 - ease(span(t, T.devour + 0.05, T.devour + 0.35))
			local shake = bitten > 0 and Vector3.new(math.noise(t * 13, 2), math.noise(t * 13, 7), 0) * 0.9 or Vector3.zero
			put(maw, stand * CFrame.new(shake) * CFrame.new(0, 0, -math.min(tipAt(t) + 1.2 * size, reach + 0.6 * size)) * CFrame.Angles(0, 0, -t * 5), Vector3.new(size * gape, size * gape, size * (2 - gape)))
		else
			put(maw)
		end
		return aim, stand * Vector3.new(0, 0, -math.min(tipAt(t), reach))
	end

	-- ===== flat layers round the rope =====
	local near, far = spot(), spot()
	local layers = {}
	for _, name in { "Halo", "Sheath", "Flow", "FlowB", "Coil" } do
		local b = kit[name]:Clone()
		b.Attachment0, b.Attachment1, b.Enabled, b.Parent = near, far, false, anchor
		table.insert(layers, { beam = b, w0 = b.Width0, w1 = b.Width1, seed = #layers * 7.3 })
	end
	local ready = {} -- a picture that has not arrived yet would be a white plank
	local function arrived(id)
		if id == "" then
			return true
		end
		if not ready[id] and ContentProvider:GetAssetFetchStatus(id) == Enum.AssetFetchStatus.Success then
			ready[id] = os.clock()
		end
		return ready[id] ~= nil and os.clock() - ready[id] > 0.25
	end
	local function ribbons(t, from, tip)
		local on = t >= T.fire and t < T.stop + T.shut
		local s = swell(t)
		local tail = ease(span(t, T.stop, T.stop + T.shut)) ^ 1.6
		near.CFrame = CFrame.lookAt(from:Lerp(target, tail), target)
		far.CFrame = CFrame.lookAt(tip, tip + way)
		for _, l in layers do
			local b = l.beam
			b.Enabled = on and arrived(b.Texture) and (tip - near.Position).Magnitude > 2
			if b.Enabled then
				local w = WIDE * s * (1 + 0.12 * math.noise(t * 12, l.seed) + 0.05 * math.sin(t * 57 + l.seed))
				b.Width0, b.Width1 = l.w0 * w, l.w1 * w
			end
		end
	end

	-- ===== lines that leave the hands =====
	local function ray(picture, wide)
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = spot(), spot()
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = picture, Enum.TextureMode.Stretch, 1, 0
		beam.FaceCamera, beam.Segments, beam.LightEmission, beam.LightInfluence, beam.Brightness = true, 12, 0, 0, 1
		beam.Width0, beam.Width1, beam.Enabled, beam.Parent = wide, wide, false, anchor
		return beam
	end
	local rays = {}
	for i = 1, RAYS do
		local b = ray("", 1)
		b.Texture, b.LightEmission, b.Brightness, b.Segments, b.ZOffset = kit.Shaft.Texture, 1, 2.2, 10, -0.6
		rays[i] = { beam = b, dir = rng:NextUnitVector(), turn = rng:NextUnitVector(), speed = rng:NextNumber(0.4, 1.1), wide = rng:NextNumber(0.5, 1.5), seed = i * 3.1 }
	end
	local function shafts(t, at, far2) -- light squeezed out past the ball, first at the hands, later at the far end
		local close = t < T.fire
		local power = close and ease(span(t, T.gulps[2], T.hush)) * (1 - ease(span(t, T.hush + 0.02, T.hush + 0.16))) or ease(span(t, T.devour + 0.2, T.full)) * (1 - ease(span(t, T.fold, T.fold + 0.18)))
		local from, size, inner = at, 7.5, 0.5
		if not close then
			from, size, inner = far2, 78, Abyss.BALL * 0.7
		end
		for _, r in rays do
			local flick = math.clamp(0.75 + 0.9 * math.noise(t * 6, r.seed), 0, 1)
			local on = power * flick > 0.04 and (close or t > T.stop) and arrived(r.beam.Texture)
			r.beam.Enabled = on
			if on then
				local dir = CFrame.fromAxisAngle(r.turn, t * r.speed) * r.dir
				if not close then
					dir = Vector3.new(dir.X, math.abs(dir.Y) * 0.9 + 0.08, dir.Z).Unit
				end
				local long = size * (0.6 + 0.4 * flick)
				r.beam.Attachment0.WorldPosition, r.beam.Attachment1.WorldPosition = from + dir * inner, from + dir * long
				r.beam.Width0, r.beam.Width1 = 0.06 * size, r.wide * size * 0.26
				r.beam.Color = ColorSequence.new(Color3.fromHex("F6D9FF"), VIOLET)
				r.beam.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1 - 0.85 * power * flick), NumberSequenceKeypoint.new(0.35, 1 - 0.5 * power * flick), NumberSequenceKeypoint.new(1, 1) })
			end
		end
	end

	-- ===== black lightning =====
	local ENDS = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.07, 0),
		NumberSequenceKeypoint.new(0.86, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
	local bolts = {}
	for i = 1, BOLTS do
		bolts[i] = ray(kit.Bolt.Texture, 4)
		bolts[i].TextureLength, bolts[i].Brightness, bolts[i].Transparency, bolts[i].ZOffset = 0.5, 1.7, ENDS, 0.5
	end
	local function strike(beam, a, b, wide)
		beam.Enabled = a ~= nil and arrived(beam.Texture)
		if beam.Enabled then
			beam.Attachment0.WorldPosition, beam.Attachment1.WorldPosition = a, b
			beam.Width0, beam.Width1 = wide, wide
		end
	end
	local function lightning(t, from, tip)
		local dice = Random.new(math.floor(t * 14) * 31 + 5) -- a new drawing fourteen times a second
		local red = t > T.surge and t < T.stop + 0.4
		for i, beam in bolts do
			local a, b, wide
			local turn = dice:NextNumber(0, TAU)
			local luck = dice:NextNumber()
			if t < T.hush then -- from the ball to the ground and round the arms
				local heat = 0.12 + 0.5 * ease(span(t, 1, 2.8))
				for _, at in T.gulps do
					heat = math.max(heat, t >= at and 0.9 * math.exp(-(t - at) * 5) or 0)
				end
				if t > T.gulps[1] and i <= 7 and luck < heat then
					local r = dice:NextNumber(2.5, 7)
					a, b = from, base * Vector3.new(math.cos(turn) * r + 1, dice:NextNumber(0, 1) ^ 2 * 5, math.sin(turn) * r)
				end
			elseif t >= T.fire and t < T.stop + 0.1 then -- winds round the beam and jumps to the ground
				local k = dice:NextNumber(0.02, 0.85)
				local l = dice:NextNumber(12, 26)
				local long = (tip - from).Magnitude
				if luck < (red and 0.85 or 0.55) and long > 20 then
					local s = WIDE * swell(t) * 1.25
					local p = CFrame.lookAt(from + way * k * long, target)
					a = p * Vector3.new(math.cos(turn) * s, math.sin(turn) * s, 0)
					b = p * Vector3.new(math.cos(turn + 1.6) * s * (i % 3 == 0 and 3.4 or 1.2), math.sin(turn + 1.6) * s * (i % 3 == 0 and 2.2 or 1.2), -l)
				end
			elseif t >= T.stop and t < T.fold + 0.1 then -- crawls over the big ball
				local size = Abyss.BALL * ease(span(t, T.devour, T.full))
				if luck < 0.7 and size > 5 then
					local up = dice:NextNumber(0.1, 1.2)
					local p0 = Vector3.new(math.cos(turn) * math.cos(up), math.sin(up), math.sin(turn) * math.cos(up))
					a, b = heart + p0 * size, heart + (p0 + Vector3.new(dice:NextNumber(-1, 1), dice:NextNumber(-0.6, 0.8), dice:NextNumber(-1, 1))).Unit * size * dice:NextNumber(1.2, 2.3)
				end
			elseif t >= T.boom and t < T.boom + 1.7 then
				if luck < 1.2 * math.exp(-(t - T.boom) * 1.6) then
					local r0, r1 = dice:NextNumber(6, 16), dice:NextNumber(40, 86)
					a = mark * Vector3.new(math.cos(turn) * r0, dice:NextNumber(4, 34), math.sin(turn) * r0)
					b = mark * Vector3.new(math.cos(turn + 0.3) * r1, dice:NextNumber(0, 1) ^ 2 * 50 + 1, math.sin(turn + 0.3) * r1)
				end
			end
			wide = a and (b - a).Magnitude * (t < T.hush and 0.42 or 0.36) or 0
			strike(beam, a, b, wide)
			if a then
				beam:SetTextureOffset(dice:NextInteger(0, 1) * 0.5)
				beam.Color = ColorSequence.new(red and i % 2 == 0 and Color3.fromHex("FF5A9C") or Color3.new(1, 1, 1))
			end
		end
	end

	-- ===== what the shadow puts out: arms round the caster, later round the target =====
	local arms = {}
	for i = 1, ARMS do
		local a = i / ARMS * TAU + rng:NextNumber(-0.2, 0.2)
		arms[i] = {
			piece = add("Tendril"),
			a = a,
			-- the side towards the camera stays open
			r = (math.cos(a) > 0.1 and math.sin(a) < 0.45) and rng:NextNumber(9.5, 12) or rng:NextNumber(4.6, 7.4),
			tall = (math.cos(a) > 0.1 and math.sin(a) < 0.45) and rng:NextNumber(0.6, 1.0) or rng:NextNumber(1.7, 2.9),
			wait = rng:NextNumber(0, 0.7),
			seed = i * 5.7,
			big = rng:NextNumber(8.5, 13),
		}
	end
	local function creep(t)
		for _, m in arms do
			local first = t < T.fire
			local up, where, size
			if first then
				up = out(span(t, T.wake + m.wait, T.wake + m.wait + 0.8), 2.4) * (1 - ease(span(t, T.hush + 0.02, T.hush + 0.24)))
				where, size = base * Vector3.new(math.cos(m.a) * m.r, -0.1, math.sin(m.a) * m.r), m.tall
			elseif floor then -- and once more, as tall as houses, bending over the ball
				up = out(span(t, T.devour + m.wait * 0.35, T.full), 2) * (1 - ease(span(t, T.fold + 0.05, T.boom - 0.05)))
				where, size = mark * Vector3.new(math.cos(m.a) * Abyss.BALL * 1.45, -0.3, math.sin(m.a) * Abyss.BALL * 1.45), m.big
			else
				up = 0
			end
			if up < 0.02 then
				put(m.piece)
			else
				local toward = first and base.Position or under
				local face = CFrame.lookAt(where, Vector3.new(toward.X, where.Y, toward.Z))
				local lean = 0.16 + 0.12 * math.sin(t * 2.6 + m.seed) + 0.22 * (first and ease(span(t, T.hush - 0.4, T.hush)) or ease(span(t, T.full, T.fold)))
				put(m.piece, face * CFrame.Angles(-lean, 0.3 * math.sin(t * 1.9 + m.seed), 0.16 * math.sin(t * 3.1 + m.seed * 2)), Vector3.new(size * (0.55 + 0.45 * up), size * up * (1 + 0.06 * math.sin(t * 7 + m.seed)), size * (0.55 + 0.45 * up)))
			end
		end
	end

	-- ===== the ground: thorns that burst up behind the maw, a burnt trench =====
	local first, last
	for i = 0, 14 do
		local s = i / 14
		local g = groundBelow(muzzle:Lerp(target, s), 14)
		if g and s * reach > 6 then
			first, last = first or g.Position, g.Position
		end
	end
	if first and (last - first).Magnitude < 6 then
		first, last = nil, nil
	end
	local spikes, dirt = {}, nil
	if first then
		local run = last - first
		local side = run.Unit:Cross(Vector3.yAxis).Unit
		for i = 1, SPIKES do
			local s = (i - rng:NextNumber(0.1, 0.9)) / SPIKES
			local sign = i % 2 * 2 - 1
			local size = rng:NextNumber(1.8, 4.3)
			if sign == 1 then -- the side the camera looks from stays low, or the thorns hide the beam
				size *= 0.5
			end
			local where = first + run * s + side * sign * (8.5 + size * 0.9 + rng:NextNumber(0, 3))
			local dist = ((first + run * s) - muzzle).Magnitude / reach -- when does the maw pass? turn tipAt round
			local k = (-0.55 + math.sqrt(0.3025 + 1.8 * math.min(dist, 1))) / 0.9
			table.insert(spikes, {
				piece = add("Thorns"),
				at = T.fire + k * (T.bite - T.fire) + rng:NextNumber(0.01, 0.07),
				cf = CFrame.lookAt(where, where + side * sign) * CFrame.Angles(-rng:NextNumber(0.25, 0.6), 0, rng:NextNumber(-0.2, 0.2)) * CFrame.Angles(0, rng:NextNumber(0, TAU), 0),
				size = size,
				away = s,
			})
		end
		dirt = kit.Trench:Clone()
		dirt.Attachment0, dirt.Attachment1, dirt.Enabled, dirt.Parent = spot(), spot(), false, anchor
		dirt.Attachment0.CFrame = CFrame.fromMatrix(first + Vector3.new(0, 0.14, 0), run.Unit, side)
	end
	local crowns = {}
	for i, c in { { 15, 21, 0 }, { 23, 14, 2.1 }, { 31, 8.5, 4 } } do -- three nested crowns at the end; in the air they point three ways
		local seat = floor and mark * CFrame.new(0, -0.4, 0) or ahead * CFrame.Angles(0, 0, (i - 1) * TAU / 3) + heart
		crowns[i] = { piece = add("Thorns"), wide = floor and c[1] or 12, tall = floor and c[2] or 13, turn = c[3], seat = seat }
	end
	local function ground(t, tip)
		for _, s in spikes do
			local a = t - s.at
			local down = ease(span(t, T.sink - 0.5 + s.away * 0.4, T.sink + 0.6 + s.away * 0.4))
			if a > 0 and down < 1 then
				local up = 1 - math.exp(-13 * a) * math.cos(20 * a)
				put(s.piece, s.cf + Vector3.new(0, -s.size * 2.4 * down, 0), Vector3.new(s.size * (0.6 + 0.4 * up), s.size * math.max(up, 0.05), s.size * (0.6 + 0.4 * up)))
			else
				put(s.piece)
			end
		end
		for i, c in crowns do
			local a = t - T.boom - 0.02 * i
			local down = ease(span(t, T.sink + 0.1 * i, T.sink + 0.9 + 0.1 * i))
			if a > 0 and down < 1 then
				local up = 1 - math.exp(-9 * a) * math.cos(13 * a)
				put(c.piece, c.seat * CFrame.new(0, -c.tall * 2.5 * down, 0) * CFrame.Angles(0, c.turn, 0), Vector3.new(c.wide * (0.45 + 0.55 * up), c.tall * math.max(up, 0.03), c.wide * (0.45 + 0.55 * up)))
			else
				put(c.piece)
			end
		end
		if dirt then
			local lead = (first - muzzle).Magnitude
			local burn = span((tip - muzzle).Magnitude, lead, lead + (last - first).Magnitude)
			local gone = ease(span(t, T.sink, T.sink + 1.2))
			dirt.Enabled = t > T.fire and burn > 0.02 and gone < 1 and arrived(dirt.Texture)
			dirt.Attachment1.CFrame = dirt.Attachment0.CFrame.Rotation + first:Lerp(last, math.max(burn, 0.03)) + Vector3.new(0, 0.14, 0)
			dirt.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.06, gone), NumberSequenceKeypoint.new(1, gone) })
		end
	end

	-- ===== the ball that eats the light =====
	local giant, solid = add("Core"), add("Ball")
	local function devour(t)
		local grow = ease(span(t, T.devour, T.full))
		local a = t - T.full
		local r = Abyss.BALL * (grow + 0.07 * wobble(a, 14, 4) * (a > 0 and 1 or 0)) * (1 - 0.95 * ease(span(t, T.fold, T.boom - 0.08)))
		if t < T.devour or t > T.boom + 0.05 or r < 0.3 then
			put(giant)
			put(solid)
			return 0
		end
		local jab = 1 + 0.05 * math.sin(t * 31)
		put(giant, CFrame.new(heart) * CFrame.Angles(0.3, t * 1.3, 0.2), Vector3.new(r * jab, r * (2 - jab), r * jab) * 0.92)
		put(solid, CFrame.new(heart), r * 0.72)
		return r
	end

	-- ===== rocks: hang round the caster, drop, are pulled into the ball, thrown out by the burst =====
	local rocks = {}
	for i = 1, ROCKS do
		local a = i * 2.39996
		rocks[i] = {
			piece = add("Rock"),
			a = a,
			r = rng:NextNumber(4, 12),
			rise = rng:NextNumber(1, 5),
			from = rng:NextNumber(0.6, 2),
			size = rng:NextNumber(0.10, 0.42),
			big = rng:NextNumber(0.6, 2.6),
			wide = rng:NextNumber(34, 66),
			spin = rng:NextUnitVector() * rng:NextNumber(1, 4),
			fly = Vector3.new(math.cos(a), rng:NextNumber(0.5, 1.7), math.sin(a)) * rng:NextNumber(42, 95),
			late = rng:NextNumber(0, 0.3),
		}
	end
	local function debris(t)
		for i, r in rocks do
			local turn = CFrame.Angles(r.spin.X * t, r.spin.Y * t, r.spin.Z * t)
			if t < T.fire + 0.8 then
				local rise = ease(span(t, r.from, r.from + 1.2))
				local fall = math.max(0, t - T.fire)
				if i > 16 or rise <= 0 then
					put(r.piece)
				else
					local still = 1 - ease(span(t, T.hush, T.hush + 0.1))
					local y = math.max(r.rise * rise + 0.15 * math.sin(t * 5 + r.a) * still - 45 * fall * fall, 0.1)
					local rr = r.r + 34 * fall
					put(r.piece, base * CFrame.new(math.cos(r.a) * rr, y, math.sin(r.a) * rr) * turn, r.size)
				end
			elseif floor and t >= T.devour + r.late and t < T.boom - 0.05 then
				local k = span(t, T.devour + r.late, T.boom - 0.1)
				local up = out(k * 3, 2)
				local pull = k ^ 2.6
				local rr = r.wide * (1 - pull)
				local a = r.a + 3.4 * k * k
				local here = mark * Vector3.new(math.cos(a) * rr, 0, math.sin(a) * rr)
				put(r.piece, CFrame.new(here.X, under.Y + (5 + r.rise * 5) * up * (1 - pull) + (heart.Y - under.Y) * pull, here.Z) * turn, r.big * math.min(1, k * 8) * (1 - 0.7 * pull))
			elseif t >= T.boom and t < T.boom + 2.6 then
				local a = t - T.boom
				local p = heart + r.fly * (1 - math.exp(-1.2 * a)) / 1.2 * 1.25 - Vector3.new(0, 34 * a * a, 0)
				put(r.piece, p.Y > under.Y - (floor and 3 or 60) and CFrame.new(p) * CFrame.Angles(r.spin.X * a * 3, r.spin.Y * a * 3, 0) or nil, r.big)
			else
				put(r.piece)
			end
		end
	end

	-- ===== black fire along the beam =====
	local fires = {}
	for i = 1, FIRES do
		local e = kit.Fire:Clone()
		e.Enabled, e.Parent = false, spot()
		fires[i] = e
	end
	local function burn(t, from, tip)
		local on = t > T.fire + 0.1 and t < T.stop
		local long = (tip - from).Magnitude
		for i, e in fires do
			local at = (i - 0.3) / FIRES * reach
			e.Enabled = on and at < long
			if e.Enabled then
				e.Parent.CFrame = CFrame.lookAt(from + way * at, target)
			end
		end
	end

	-- ===== the sky =====
	local dome = kit.Dome:Clone()
	dome.Size, dome.CFrame, dome.Parent = Vector3.one * 1900, FAR, folder
	local SKIES = {
		{ 0.35, "05020A", 0 },
		{ 1.2, "05020A", 1 },
		{ T.hush, "06020C", 1 },
		{ T.hush + 0.15, "010002", 1 },
		{ T.fire - 0.01, "010002", 1 },
		{ T.fire + 0.02, "8E4FD0", 1 }, -- one bright breath: everything in front of it is black
		{ T.fire + 0.16, "0B0418", 1 },
		{ T.surge, "0B0418", 1 },
		{ T.surge + 0.05, "4A0F40", 1 },
		{ T.surge + 0.35, "14041C", 1 },
		{ T.full, "0C0316", 1 },
		{ T.fold + 0.1, "010002", 1 },
		{ T.boom - 0.01, "010002", 1 },
		{ T.boom + 0.02, "B98AF0", 1 },
		{ T.boom + 0.10, "8A48D8", 1 },
		{ T.boom + 0.42, "150628", 1 },
		{ T.sink, "0A0414", 1 },
		{ T.length - 0.4, "05020A", 0 },
	}
	local HORIZON = { -- how strong the light along the horizon is
		{ 0.4, 0 }, { 1.6, 0.42 }, { T.hush, 0.62 }, { T.hush + 0.15, 0.10 }, { T.fire, 0.10 }, { T.fire + 0.1, 0.85 }, { T.surge, 0.72 }, { T.surge + 0.1, 0.95 },
		{ T.full, 0.85 }, { T.fold + 0.15, 0.12 }, { T.boom, 0.12 }, { T.boom + 0.08, 1 }, { T.boom + 1.2, 0.8 }, { T.sink, 0.6 }, { T.length - 0.5, 0 },
	}
	local curtain = {}
	for i = 1, 14 do
		curtain[i] = ray("", 1)
		curtain[i].FaceCamera, curtain[i].Segments = false, 10
	end
	local function track(keys, t)
		local a, b = keys[1], keys[1]
		for i, key in keys do
			if t >= key[1] then
				a, b = key, keys[i + 1] or key
			end
		end
		return a, b, a == b and 0 or span(t, a[1], b[1])
	end
	local function paintSky(t)
		local eyeAt = workspace.CurrentCamera.CFrame.Position
		local a, b, k = track(SKIES, t)
		local shown = a[3] + (b[3] - a[3]) * k
		dome.CFrame = shown > 0.01 and CFrame.new(eyeAt) or FAR
		dome.Transparency = 1 - shown
		dome.Color = Color3.fromHex(a[2]):Lerp(Color3.fromHex(b[2]), k)
		a, b, k = track(HORIZON, t)
		k = a[2] + (b[2] - a[2]) * k
		local color = Color3.fromHex("6A1FD0"):Lerp(Color3.fromHex("C01E7A"), 0.65 * ease(span(t, T.surge, T.surge + 0.1)) * (1 - ease(span(t, T.stop, T.full))))
		local step = TAU / #curtain
		for i, beam in curtain do
			beam.Enabled = k > 0.02
			if beam.Enabled then
				local turn = i * step
				local side = Vector3.new(math.cos(turn), 0, math.sin(turn))
				local foot = Vector3.new(eyeAt.X, under.Y - 40, eyeAt.Z) + side * 780
				local wide = 2 * 780 * math.tan(step / 2) * 1.0003
				beam.Attachment0.WorldCFrame = CFrame.fromMatrix(foot, Vector3.yAxis, Vector3.new(-math.sin(turn), 0, math.cos(turn)))
				beam.Attachment1.WorldCFrame = beam.Attachment0.WorldCFrame + Vector3.new(0, 430, 0)
				beam.Width0, beam.Width1, beam.Color = wide, wide, ColorSequence.new(color)
				beam.Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1 - k),
					NumberSequenceKeypoint.new(0.14, 1 - k),
					NumberSequenceKeypoint.new(0.42, 1 - 0.36 * k),
					NumberSequenceKeypoint.new(1, 1),
				})
			end
		end
	end
	local eclipse = add("Ball") -- a black sun with a burning edge, behind the caster and behind the beam
	local sunAt = base * Vector3.new(-430, 190, -30)

	-- ===== practice figures: go black, are lifted, are eaten, and come back at the end =====
	local figures = {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not model:GetAttribute("Sliced") then
			local home = model:GetPivot()
			if ((home.Position - under) * Vector3.new(1, 0, 1)).Magnitude <= 24 and math.abs(home.Position.Y - under.Y) < 16 then
				local f = { model = model, home = home, bits = {}, real = {}, wait = #figures * 0.12, a = rng:NextNumber(0, TAU) }
				model:SetAttribute("Sliced", true)
				local copies = Instance.new("Model")
				copies.Parent = folder
				for _, d in model:GetDescendants() do
					if d:IsA("BasePart") and d.Transparency < 1 then
						local p = d:Clone()
						p:ClearAllChildren()
						p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
						p.LocalTransparencyModifier, p.CFrame, p.Parent = 0, FAR, copies
						table.insert(parts, p)
						table.insert(places, FAR)
						table.insert(f.bits, { i = #parts, part = p, rest = home:ToObjectSpace(d.CFrame), size = d.Size, spin = rng:NextUnitVector() * 5, late = rng:NextNumber(0, 0.25) })
						table.insert(f.real, d)
					end
				end
				local shade = Instance.new("Highlight")
				shade.FillColor, shade.OutlineColor, shade.FillTransparency, shade.OutlineTransparency = BLACK, VIOLET, 1, 1
				shade.DepthMode, shade.Adornee, shade.Parent = Enum.HighlightDepthMode.Occluded, copies, folder
				f.shade = shade
				table.insert(figures, f)
			end
		end
	end
	local function victims(t)
		for _, f in figures do
			local back = T.back + f.wait
			local on = t >= T.bite - 0.1 and t < back + 0.9
			if on ~= f.on then
				f.on = on
				f.shade.Enabled = on
				for _, d in f.real do
					d.LocalTransparencyModifier = on and 1 or 0
				end
			end
			if on then
				local dark = t < back and 0.97 * ease(span(t, T.bite - 0.05, T.bite + 0.3)) or 1 - ease(span(t, back + 0.2, back + 0.9))
				f.shade.FillTransparency, f.shade.OutlineTransparency = 1 - dark, 1 - 0.8 * dark
				local caught = ease(span(t, T.bite, T.bite + 1.3))
				local shiver = 0.22 * math.sin(t * 71 + f.a) * caught
				local stand = f.home * CFrame.new(shiver, 3.2 * caught + 0.4 * math.sin(t * 5 + f.a) * caught, 0) * CFrame.Angles(0.5 * caught, 0, 0.35 * math.sin(f.a) * caught)
				for _, b in f.bits do
					local cf, s = nil, 1
					if t < back then
						local k = span(t, T.devour + b.late, T.full + b.late * 0.5)
						if k < 1 then -- comes apart and winds into the ball
							cf = stand * b.rest
							if k > 0 then
								local rel = cf.Position - heart
								local turned = CFrame.Angles(0, 2.6 * k, 0) * rel
								cf = CFrame.new(heart + turned * (1 - k ^ 1.6) + Vector3.new(0, 9 * math.sin(math.pi * k), 0)) * cf.Rotation * CFrame.Angles(b.spin.X * k, b.spin.Y * k, b.spin.Z * k)
								s = 1 - 0.75 * k * k
							end
						end
					else
						s = out(span(t, back, back + 0.3), 2)
						cf = f.home * CFrame.new(b.rest.Position * Vector3.new(1, s, 1)) * b.rest.Rotation
					end
					local size = b.size * math.max(s, 0.02)
					if (size - b.part.Size).Magnitude > 0.01 then
						b.part.Size = size
					end
					places[b.i] = cf or FAR
				end
			else
				for _, b in f.bits do
					places[b.i] = FAR
				end
			end
		end
	end

	-- ===== light =====
	local function lamp(range, color)
		local a, l = spot(), Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = color, range, 0, false, a
		return a, l
	end
	local handSpot, handLight = lamp(26, VIOLET)
	local backSpot, backLight = lamp(22, Color3.fromHex("C9A6FF")) -- keeps the caster readable from behind
	local farSpot, farLight = lamp(60, VIOLET)
	local midSpot, midLight = lamp(60, VIOLET)

	-- ===== template pieces =====
	local ride, tips, gather = {}, {}, nil
	for _, model in handle do
		if typeof(model) == "Instance" and model:IsA("Model") then
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					if d.Name:match("^Hand") then
						table.insert(ride, d)
					elseif d.Name:match("^Tip") then
						table.insert(tips, d)
					elseif d.Name:match("^End") then
						d.WorldPosition = heart
					elseif d.Name:match("^Start") then
						d.WorldCFrame = base * d.CFrame
					elseif d.Name == "Eclipse" then
						d.WorldPosition = sunAt
					elseif d.Name:match("^G_") then
						d.WorldCFrame = mark * d.CFrame
						if not floor and not (d.Name == "G_Core" or d.Name == "G_After") then -- burst in the air: nothing on the ground, no stem
							for _, e in d:GetChildren() do
								e.Transparency = NumberSequence.new(1)
							end
						end
					end
				elseif d.Name == "Gather" then
					gather = d
				elseif d.Name == "Devour" then
					d.CFrame = CFrame.new(heart)
				end
			end
		end
	end
	folder.Parent = workspace

	local function step(t)
		if early then
			follow(early, earlyParts)
			if t > T.fire - 0.5 then
				early:Destroy()
				early = nil
			end
		end
		local hand = hands(t)
		local aim = (target - hand).Unit
		local at = ballAt(t, hand, aim)
		local from = hand + aim * 1.5
		tint(t)
		growl(t, at)
		local _, tip = rope(t, from)
		ribbons(t, from, tip)
		shafts(t, at, heart)
		lightning(t, t < T.fire and at or from, tip)
		creep(t)
		ground(t, tip)
		local r = devour(t)
		debris(t)
		burn(t, from, tip)
		paintSky(t)
		local risen = ease(span(t, 0.7, 2.4)) * (1 - ease(span(t, T.sink, T.sink + 0.9)))
		put(eclipse, risen > 0.02 and CFrame.new(sunAt) or nil, 96 * risen)
		victims(t)
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)

		local seat = CFrame.lookAt(at, at + (t < T.fire and frame.LookVector or aim))
		for _, a in ride do
			a.WorldCFrame = seat
		end
		if gather then
			gather.CFrame = seat
		end
		for _, a in tips do
			a.WorldCFrame = CFrame.lookAt(tip, tip + way)
		end
		local on = t >= T.fire and t < T.stop and 1 or 0
		local flick = 0.8 + 0.4 * math.noise(t * 16, 3)
		local red = ease(span(t, T.surge, T.surge + 0.1)) * (1 - ease(span(t, T.stop, T.full)))
		local color = VIOLET:Lerp(ROSE, 0.6 * red)
		handLight.Color, farLight.Color, midLight.Color = color, color, color
		handSpot.WorldPosition = at + frame:VectorToWorldSpace(Vector3.new(0.5, 0.6, -1.4))
		handLight.Brightness = (t < T.hush and 1.7 * ballSize(t) or t < T.fire and 0.25 or 2.2 * on) * flick
		handLight.Range = on == 1 and 40 or 20
		backSpot.WorldPosition = base * Vector3.new(6, 6, 6)
		backLight.Brightness = 1.5 * ease(span(t, T.fire, T.fire + 0.1)) * (1 - ease(span(t, T.stop, T.full)))
		midSpot.WorldPosition = from:Lerp(tip, 0.5) + Vector3.new(0, 3, 0)
		midLight.Brightness = 2.0 * on * flick
		farSpot.WorldPosition = (t < T.devour and tip or heart) + Vector3.new(0, 6, 0)
		farLight.Brightness = math.max(2.4 * on, r > 1 and 1.6 or 0) * flick + (t >= T.boom and 4 * math.exp(-(t - T.boom) * 1.1) or 0)
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		for _, f in figures do
			for _, d in f.real do
				d.LocalTransparencyModifier = 0
			end
			f.model:SetAttribute("Sliced", nil)
		end
		folder:Destroy()
	end)
end

return Abyss
