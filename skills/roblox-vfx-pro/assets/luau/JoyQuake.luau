-- ModuleScript: ReplicatedStorage.VFX.JoyQuake
-- A cartoon awakening. Three heartbeats bend the floor, the caster turns white in a drawn burst, bounces up in front of the sun,
-- throws an arm of rubber into the storm, and a fist the size of a house comes back down. Client only, on the effect's clock.
--
--   JoyQuake.attach(handle, frame, options, { to = Vector3, character = Model })
-- Child it needs: Kit (Folder): Fist, Burst, CloudA, CloudB, StormA, StormB, Scarf, SegSkin, SegEdge, SegIron, Wave (made by JoyBuild).
-- In the effect template: attachments Self* follow the caster, G_* the ground under the target, Knuckle* the front of the fist,
-- Eye* hang in front of the camera, Start* stay where the caster stood.
local ContentProvider, RunService = game:GetService("ContentProvider"), game:GetService("RunService")
local Joy = {}

Joy.T = {
	beats = { 0.35, 0.85, 1.25 },
	white = 1.3, -- the body starts to turn
	burst = 1.55,
	squat = 2.25,
	leap = 2.5,
	apex = 3.15,
	throw = 3.55, -- the arm goes up
	gone = 3.95, -- into the clouds
	storm = 3.5,
	break_ = 4.05, -- the fist comes through
	hang = 4.6,
	hush = 4.78,
	slam = 4.92,
	hit = 5.15,
	lift = 6.35,
	home = 6.95, -- the fist is small again
	pop = 6.72, -- the flattened figures jump up again
	fall = 7.35,
	land = 7.7,
	leave = 8.6,
	length = 9.8,
}
Joy.SIZE = 17 -- of the fist: its mesh is 2.4 wide and 3.8 long
Joy.HIGH = 21 -- how far up the caster bounces
Joy.CLOUDS = 74 -- height of the storm
local T = Joy.T

local SEGMENTS, CLOUDS, PUFFS, BOLTS = 44, 16, 18, 9
local TAU = math.pi * 2
local FAR = CFrame.new(0, -5000, 0)
local ART = {
	red = "rbxassetid://89596686674844",
	blue = "rbxassetid://121868631252466",
	soft = "rbxassetid://130055490417522",
}
-- where the origin of each model is, seen from the middle of its mesh (mesh units)
local MIDDLE = {
	Fist = Vector3.new(0.2104, -0.1394, 0.5633),
	Burst = Vector3.new(-0.009, 1.0603, 0.0342),
	Scarf = Vector3.new(-0.0812, 1.0585, 0.347),
	Wave = Vector3.new(0, 0.129, 0),
}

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
local function rubber(age, speed, stiff) -- 0 -> 1, shoots past and swings in
	return age <= 0 and 0 or 1 - math.exp(-(stiff or 5) * age) * math.cos((speed or 16) * age)
end
local function wobble(age, speed, stiff) -- 1 at once, swings around 0 and dies
	return age < 0 and 0 or math.exp(-(stiff or 5) * age) * math.cos((speed or 20) * age)
end

local function warm(speck)
	for _, id in ART do
		local a, b, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
		b.Position = Vector3.new(0.05, 0, 0)
		beam.Attachment0, beam.Attachment1, beam.Texture, beam.FaceCamera = a, b, id, true
		beam.Width0, beam.Width1, beam.Transparency = 0.05, 0.05, NumberSequence.new(0.97)
		a.Parent, b.Parent, beam.Parent = speck, speck, speck
	end
	local list = {}
	for _, source in script.Kit:GetChildren() do -- a skin that is not drawn yet is plain white
		local p = source:Clone()
		p.Size *= 0.03 / math.max(p.Size.X, p.Size.Y, p.Size.Z)
		p.Parent = speck
		table.insert(list, p)
	end
	return list
end
function Joy.preload()
	local list, seen = {}, {}
	for _, id in ART do
		table.insert(list, id)
	end
	for _, source in { script:FindFirstChild("Kit"), script.Parent:FindFirstChild("Joyquake") } do
		for _, d in source:GetDescendants() do
			if d:IsA("ParticleEmitter") and not seen[d.Texture] then
				seen[d.Texture] = d
				table.insert(list, d.Texture)
			elseif d:IsA("MeshPart") or d:IsA("SurfaceAppearance") then
				table.insert(list, d)
			end
		end
	end
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck = Instance.new("Part")
	speck.Name, speck.Size, speck.Transparency, speck.Anchored = "JoyWarmUp", Vector3.one * 0.05, 1, true
	speck.CanCollide, speck.CanTouch, speck.CanQuery, speck.CastShadow = false, false, false, false
	for _, source in seen do
		local e = source:Clone()
		e.Size, e.Transparency = NumberSequence.new(0.05), NumberSequence.new(0.97)
		e.Speed, e.Acceleration, e.LockedToPart, e.ZOffset = NumberRange.new(0), Vector3.zero, true, 0
		e.Rate, e.Lifetime, e.Enabled, e.Parent = 10, NumberRange.new(0.5), true, speck
	end
	local parts = warm(speck)
	speck.Parent = workspace
	local start, follow = os.clock(), nil
	follow = RunService.RenderStepped:Connect(function()
		local place = workspace.CurrentCamera.CFrame * CFrame.new(0, 0, -4)
		speck.CFrame = place
		for _, p in parts do
			p.CFrame = place
		end
		if os.clock() - start > 5 then
			follow:Disconnect()
			speck:Destroy()
		end
	end)
end

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Joy.attach(handle, frame, _options, cast)
	CLOUDS, PUFFS, BOLTS = few(16, 9), few(18, 12), few(9, 6)
	cast = cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -44)
	local flat = (target - frame.Position) * Vector3.new(1, 0, 1)
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local length = flat.Magnitude
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore = character and { character } or {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		table.insert(ignore, h.Parent)
	end
	params.FilterDescendantsInstances = ignore
	local floor = workspace:Raycast(target + Vector3.new(0, 1, 0), Vector3.new(0, -16, 0), params)
	local under = floor and floor.Position or target - Vector3.new(0, 3.2, 0)
	local base = ahead + frame.Position -- the caster's spot, -Z to the target
	local mark = ahead + under -- the target's spot, same way round
	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local rng = Random.new(12)

	local folder = Instance.new("Folder")
	folder.Name = "JoyQuake"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot()
		local a = Instance.new("Attachment")
		a.Parent = anchor
		return a
	end
	local kit = script.Kit
	local parts, places = {}, {} -- everything that moves, sent off in one go
	local storm, violet = Instance.new("Model"), Instance.new("Highlight") -- the night colour of the clouds: a TextureID cannot be tinted
	violet.FillColor, violet.FillTransparency, violet.OutlineTransparency = Color3.fromHex("1C1E9C"), 0.62, 1
	violet.DepthMode, violet.Adornee, violet.Parent = Enum.HighlightDepthMode.Occluded, storm, storm
	storm.Name, storm.Parent = "Storm", folder
	local function add(name)
		local p = kit[name]:Clone()
		p.CFrame, p.Parent = FAR, name:sub(1, 5) == "Storm" and storm or folder
		table.insert(parts, p)
		table.insert(places, FAR)
		return { i = #parts, part = p, base = kit[name].Size, was = Vector3.zero }
	end
	local function put(piece, cf, scale, name) -- scale: number or Vector3; name: the model whose origin should sit at cf
		if not cf then
			places[piece.i] = FAR
			return
		end
		scale = typeof(scale) == "Vector3" and scale or Vector3.one * scale
		if (scale - piece.was).Magnitude > 0.004 * scale.Magnitude then
			piece.was = scale
			piece.part.Size = piece.base * scale
		end
		places[piece.i] = name and cf * CFrame.new(MIDDLE[name] * scale) or cf
	end

	local early = Instance.new("Part") -- cast right after joining: skins get their time while the heart beats
	early.Size, early.Transparency, early.Anchored, early.CastShadow = Vector3.one * 0.05, 1, true, false
	early.CanCollide, early.CanTouch, early.CanQuery, early.Parent = false, false, false, folder
	local earlyParts = warm(early)

	-- ===== the body =====
	local function lift(t) -- how high the caster is
		if t < T.leap or t >= T.land then
			return 0
		elseif t < T.apex then
			return Joy.HIGH * out((t - T.leap) / (T.apex - T.leap), 2.4)
		elseif t < T.fall then
			return Joy.HIGH + 0.7 * math.sin((t - T.apex) * 3.4)
		end
		local hang = Joy.HIGH + 0.7 * math.sin((T.fall - T.apex) * 3.4)
		return hang * (1 - span(t, T.fall, T.land) ^ 2)
	end
	local function hop(t) -- after the landing: twice more, lower and lower
		local a = t - T.land - 0.12
		if a < 0 then
			return 0
		elseif a < 0.36 then
			return 2.6 * (1 - ((a - 0.18) / 0.18) ^ 2)
		elseif a < 0.56 then
			return 0.7 * (1 - ((a - 0.46) / 0.1) ^ 2)
		end
		return 0
	end
	local shoulderAt, armLength = Vector3.new(-1, 1, 0), 2
	local hidden = {}
	if character then
		for _, name in { "LeftUpperArm", "LeftLowerArm", "LeftHand" } do
			local p = character:FindFirstChild(name)
			if p then
				table.insert(hidden, p)
			end
		end
	end
	if root then
		require(script.Parent.CasterPose).attach(handle, character, function(t, b)
			local arm = b.arm
			armLength = arm
			shoulderAt = b.shoulder
			local c = b.shoulder
			local beat = 0
			for _, at in T.beats do
				beat = math.max(beat, t >= at and math.exp(-(t - at) * 9) or 0)
			end
			local laugh = (ease(span(t, T.burst, T.burst + 0.1)) * (1 - ease(span(t, T.squat - 0.1, T.squat)))
				+ ease(span(t, T.apex - 0.1, T.apex)) * (1 - ease(span(t, T.throw - 0.1, T.throw)))
				+ ease(span(t, T.hit + 0.3, T.hit + 0.5)) * (1 - ease(span(t, T.lift, T.lift + 0.1))))
			local shake = laugh * math.sin(t * 27)
			-- from, to, weight one after another
			local crouch = 1 - ease(span(t, T.burst - 0.02, T.burst + 0.08))
			local squat = ease(span(t, T.squat, T.squat + 0.16)) * (1 - span(t, T.leap - 0.02, T.leap + 0.05))
				+ ease(span(t, T.land - 0.02, T.land + 0.05)) * (1 - ease(span(t, T.land + 0.1, T.land + 0.22)))
				+ 0.6 * ease(span(t, T.land + 0.46, T.land + 0.5)) * (1 - ease(span(t, T.land + 0.55, T.land + 0.7)))
			local air = ease(span(t, T.leap, T.leap + 0.15)) * (1 - ease(span(t, T.land - 0.12, T.land)))
			local throw = ease(span(t, T.throw - 0.02, T.throw + 0.08)) * (1 - ease(span(t, T.home, T.home + 0.15)))
			local swing = out(span(t, T.slam - 0.02, T.hit), 2) * (1 - ease(span(t, T.lift - 0.2, T.lift + 0.1)))
			local wind = ease(span(t, T.throw - 0.25, T.throw - 0.05)) * (1 - span(t, T.throw - 0.02, T.throw + 0.05))
			local heart = c + Vector3.new(0.12, -0.42, -0.34) * arm
			local knee = c + Vector3.new(-0.42, -0.86, -0.42) * arm
			local wideR, wideL = c + Vector3.new(0.98, 0.30 + 0.05 * shake, -0.18) * arm, c + Vector3.new(-0.98, 0.30 + 0.05 * shake, -0.18) * arm
			local lowR, lowL = c + Vector3.new(0.55, -0.7, 0.45) * arm, c + Vector3.new(-0.55, -0.7, 0.45) * arm
			local right = wideR:Lerp(heart, crouch):Lerp(lowR, squat)
			local left = wideL:Lerp(knee, crouch):Lerp(lowL, squat)
			right = right:Lerp(c + Vector3.new(0.6, -0.35, -0.5) * arm, throw)
			left = left:Lerp(c + Vector3.new(-0.5, -0.5, 0.7) * arm, wind)
			left = left:Lerp(c + Vector3.new(-0.35, 0.95, -0.3) * arm, throw):Lerp(c + Vector3.new(-0.3, -0.1, -0.98) * arm, swing * throw)
			return {
				weight = ease(t / 0.2) * (1 - ease(span(t, T.leave - 0.5, T.leave))),
				drop = b.leg * (0.34 * crouch + 0.05 * beat + 0.5 * squat + 0.03 * laugh * (1 + math.sin(t * 27))),
				back = 0.1 * crouch,
				twist = 0.5 * throw * (1 - swing) - 0.7 * swing + 0.35 * wind,
				lean = 0.62 * crouch + 0.10 * beat + 0.35 * squat + 0.35 * swing - 0.10 * throw * (1 - swing) - laugh * (0.42 + 0.05 * math.sin(t * 27)),
				stance = b.leg * (0.35 + 0.25 * laugh + 0.35 * air),
				hands = right,
				right = right,
				left = left,
				gap = 0.2,
				palms = 0,
			}
		end)
	end
	local paint = Instance.new("Highlight")
	paint.FillColor, paint.OutlineColor = Color3.new(1, 1, 1), Color3.new(1, 1, 1)
	paint.FillTransparency, paint.OutlineTransparency, paint.DepthMode = 1, 1, Enum.HighlightDepthMode.Occluded
	paint.Adornee, paint.Enabled, paint.Parent = character, false, folder
	local NIGHT = Color3.fromHex("1A1650")
	local function tint(t)
		local on = t > T.white and t < T.leave
		paint.Enabled = on and character ~= nil
		if not on then
			return
		end
		local white = ease(span(t, T.white, T.burst - 0.03))
		local dark = ease(span(t, T.leap + 0.18, T.leap + 0.34)) * (1 - ease(span(t, T.throw - 0.2, T.throw)))
		local calm = ease(span(t, T.burst + 0.1, T.burst + 0.3))
		local off = ease(span(t, T.leave - 0.7, T.leave))
		paint.FillColor = Color3.new(1, 1, 1):Lerp(NIGHT, dark)
		paint.OutlineColor = Color3.new(1, 1, 1):Lerp(Color3.fromHex("4A3F9F"), calm):Lerp(Color3.fromHex("FFF3B8"), dark)
		local fill = 1 - white * (1 - 0.86 * calm)
		fill = fill + (0.04 - fill) * dark
		paint.FillTransparency = fill + (1 - fill) * off
		paint.OutlineTransparency = 1 - white * 0.9 * (1 - off)
	end

	-- ===== scarf of cloud =====
	local scarf = add("Scarf")
	local function wrap(t, here)
		local grow = rubber(t - T.burst - 0.06, 15, 6) * (1 - ease(span(t, T.leave - 0.5, T.leave)))
		if grow <= 0.02 then
			return put(scarf)
		end
		local beat = math.floor(t * 12) / 12 -- drawn on twos: it changes twelve times a second, not every frame
		local rise = (lift(t + 0.03) - lift(t - 0.03)) / 0.06
		local neck = here * CFrame.new(shoulderAt + Vector3.new(0, 0.12, 0.34))
			* CFrame.Angles(math.clamp(-rise * 0.006, -0.5, 0.5) + 0.08 * math.sin(beat * 7), 0.05 * math.sin(beat * 9 + 1), 0.05 * math.sin(beat * 6))
		local s = 0.92 * armLength * grow
		put(scarf, neck, Vector3.new(s, s * (1 + 0.07 * math.sin(beat * 11) + math.clamp(-rise * 0.008, -0.35, 0.35)), s), "Scarf")
	end

	-- ===== the drawn burst =====
	local crowns = { add("Burst"), add("Burst"), add("Burst"), add("Burst") }
	local function crown(t)
		local a = t - T.burst
		local twos = math.floor(t * 12)
		for i, c in crowns do
			local late = a - (i - 1) * 0.045
			local which = ({ { 7.4, 3.2, 0 }, { 5.0, 4.6, 2.1 }, { 9.6, 2.1, 4.0 }, { 3.2, 6.0, 1.2 } })[i]
			if late > 0 and a < 0.95 then
				local open = out(late / 0.13, 3) * (1 + 0.16 * wobble(late, 24, 5))
				local shut = ease(span(a, 0.5 + 0.06 * i, 0.72 + 0.06 * i))
				local flick = 1 + 0.06 * math.sin(twos * 2.4 + i)
				put(
					c,
					base * CFrame.new(0, -0.3 - 9 * shut, 1.2 + 1.35 * which[1]) * CFrame.Angles(0, which[3] + twos * 0.9, 0),
					Vector3.new(which[1] * open * (1 + 0.5 * shut), math.max(which[2] * open * flick * (1 - shut), 0.05), which[1] * open * (1 + 0.5 * shut)),
					"Burst"
				)
			else
				put(c)
			end
		end
	end
	local splash = {}
	for i = 1, 5 do
		splash[i] = { piece = add("Burst"), turn = i * 1.3, size = ({ 20, 30, 15, 25, 18 })[i], tall = ({ 12, 7.5, 15.5, 9.5, 13.5 })[i] }
	end
	local function crash(t)
		local a = t - T.hit
		local twos = math.floor(t * 12)
		for i, c in splash do
			local late = a - (i - 1) * 0.03
			if late > 0 and a < 1.5 then
				local open = out(late / 0.16, 3) * (1 + 0.14 * wobble(late, 20, 4))
				local shut = ease(span(a, 0.55 + 0.09 * i, 0.95 + 0.09 * i))
				put(
					c.piece,
					mark * CFrame.new(0, -0.5 - 12 * shut, 0) * CFrame.Angles(0, c.turn + twos * 0.7, 0),
					Vector3.new(c.size * open * (1 + 0.35 * shut), math.max(c.tall * open * (1 + 0.05 * math.sin(twos * 2 + i)) * (1 - shut), 0.05), c.size * open * (1 + 0.35 * shut)),
					"Burst"
				)
			else
				put(c.piece)
			end
		end
	end

	-- ===== the floor is rubber =====
	local waves = {}
	local function ripple(at, where, reach, tall, time)
		table.insert(waves, { at = at, where = where, reach = reach, tall = tall, time = time, piece = add("Wave") })
	end
	for i, at in T.beats do
		ripple(at, base, 13 + 4 * i, 0.8 + 0.35 * i, 0.55)
	end
	ripple(T.burst, base, 46, 1.1, 0.8)
	ripple(T.leap, base, 24, 2.2, 0.55)
	for i = 0, 3 do
		ripple(T.hit + 0.02 + i * 0.15, mark, 92 - 14 * i, 6.4 - 1.1 * i, 1.15)
	end
	ripple(T.land, base, 18, 1.7, 0.5)
	ripple(T.land + 0.48, base, 11, 0.8, 0.4)
	local function floorWaves(t)
		for i, w in waves do
			local k = (t - w.at) / w.time
			if k > 0 and k < 1 and (floor or w.where == base) then
				local r = 2 + w.reach * out(k, 1.7)
				local h = w.tall * math.sin(math.pi * math.min(k * 1.6 + 0.12, 1)) ^ 0.7 * (1 - k) ^ 0.5
				put(w.piece, w.where * CFrame.new(0, -0.06, 0) * CFrame.Angles(0, i * 1.1, 0), Vector3.new(r, math.max(h / 0.2586, 0.1), r), "Wave")
			else
				put(w.piece)
			end
		end
	end

	-- ===== clouds: first a bright sky behind the leap, then the storm the fist comes out of =====
	local eyeSpot = base * Vector3.new(9, 2.4, -21) -- the camera of the leap (SkillConfig)
	local apex = base * Vector3.new(0, Joy.HIGH + 3, 0)
	local toSun = (apex - eyeSpot).Unit
	local sunAt = eyeSpot + toSun * 150
	local clouds = {}
	for i = 1, CLOUDS do
		local a = i * 2.39996
		local inner = i <= 4
		local r = inner and 14 or 34 + 38 * ((i * 0.618034) % 1)
		local side = i % 2 == 0 and 1 or -1
		clouds[i] = {
			day = add(i % 2 == 0 and "CloudA" or "CloudB"),
			storm = add(i % 2 == 0 and "StormA" or "StormB"),
			-- around the sun, low and wide
			sky = Vector3.new(side * (46 + 13 * ((i * 0.618034) % 1) * 7), -34 + 9 * (i % 8) + rng:NextNumber(-4, 4), rng:NextNumber(-45, -10)),
			big = rng:NextNumber(11, 21) * (CLOUDS < 16 and 1.25 or 1),
			a = a,
			r = r,
			y = inner and rng:NextNumber(0, 4) or rng:NextNumber(-2, 14),
			size = (inner and rng:NextNumber(12, 15) or rng:NextNumber(19, 29)) * (CLOUDS < 16 and 1.25 or 1),
			face = rng:NextNumber(0, TAU),
			inner = inner,
			wait = rng:NextNumber(0, 0.18),
		}
	end
	local sunFrame = CFrame.lookAt(sunAt, eyeSpot)
	local function heaven(t)
		local twos = math.floor(t * 12) / 12
		for i, c in clouds do
			local day = rubber(t - T.leap + 0.15 - c.wait, 9, 6) * (1 - ease(span(t, T.throw, T.throw + 0.25)))
			if t > T.leap - 0.2 and day > 0.02 and t < T.throw + 0.25 then
				put(c.day, sunFrame * CFrame.new(c.sky + Vector3.new(math.sign(c.sky.X) * 9 * (t - T.leap), 0, 0)) * CFrame.Angles(0, math.pi + 0.5 * math.sin(c.face), 0), c.big * day)
			else
				put(c.day)
			end
			local come = rubber(t - T.storm - c.wait, 8, 6)
			local gone = ease(span(t, T.lift + 0.1 + c.wait, T.lift + 0.8 + c.wait))
			if t > T.storm and gone < 1 then
				local burstOut = rubber(t - T.break_, 11, 5) -- pushed aside by the fist
				local shock = out(span(t, T.hit, T.hit + 0.5)) -- and by the blow
				local a = c.a + 0.55 * (t - T.storm)
				local r = c.r * (1.9 - 0.9 * math.min(come, 1.2)) + (c.inner and 17 or 5) * burstOut + 16 * shock
				local wob = 1 + 0.03 * math.sin(twos * 9 + i)
				put(
					c.storm,
					mark * CFrame.new(math.cos(a) * r, Joy.CLOUDS + c.y - 3 * (c.inner and burstOut or 0) + 12 * gone, math.sin(a) * r) * CFrame.Angles(0, c.face + 0.4 * (t - T.storm), 0),
					c.size * math.clamp(come, 0, 1.3) * wob * (1 - gone)
				)
			else
				put(c.storm)
			end
		end
	end

	-- ===== beams: sun, lightning =====
	local function ray(picture, wide)
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = spot(), spot()
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = picture, Enum.TextureMode.Stretch, 1, 0
		beam.FaceCamera, beam.Segments, beam.LightEmission, beam.LightInfluence, beam.Brightness = true, 12, 0, 0, 1
		beam.Width0, beam.Width1, beam.Enabled, beam.Parent = wide, wide, false, anchor
		return beam
	end
	local ENDS = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.07, 0),
		NumberSequenceKeypoint.new(0.86, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
	local ready = {} -- a picture that has not arrived yet would be a white plank
	local function hold(beam, a, b, wide)
		if not ready[beam.Texture] and ContentProvider:GetAssetFetchStatus(beam.Texture) == Enum.AssetFetchStatus.Success then
			ready[beam.Texture] = os.clock()
		end
		beam.Enabled = a ~= nil and ready[beam.Texture] ~= nil and os.clock() - ready[beam.Texture] > 0.25
		if beam.Enabled then
			beam.Attachment0.WorldPosition, beam.Attachment1.WorldPosition = a, b
			beam.Width0, beam.Width1, beam.Transparency = wide, wide, ENDS
		end
	end
	-- a painted sky: one plain colour that covers the stars. The haze of the map gives it its gradient.
	local dome = kit.Dome:Clone()
	dome.Size, dome.CFrame, dome.Parent = Vector3.one * 1500, FAR, folder
	local SKIES = {
		{ T.burst + 0.02, "FFFFFF", 0 },
		{ T.burst + 0.05, "A0A6B0", 1 },
		{ T.burst + 0.4, "215FA8", 1 },
		{ T.leap + 0.3, "1D58A4", 1 },
		{ T.throw, "1D58A4", 1 },
		{ T.break_, "1A1445", 1 },
		{ T.slam, "140F38", 1 },
		{ T.hit - 0.01, "140F38", 1 },
		{ T.hit + 0.02, "8C96A8", 1 },
		{ T.hit + 0.3, "215FA8", 1 },
		{ T.lift, "1D58A4", 1 },
		{ T.land, "1D58A4", 1 },
		{ T.length - 0.3, "0A1230", 0 },
	}
	local curtain = {} -- light that stands along the horizon
	for i = 1, 14 do
		curtain[i] = ray("", 1)
		curtain[i].FaceCamera, curtain[i].Segments, curtain[i].Brightness = false, 10, 1
	end
	local function horizon(k, color, far)
		local eyeAt = workspace.CurrentCamera.CFrame.Position
		local step = TAU / #curtain
		for i, beam in curtain do
			beam.Enabled = k > 0.02
			if beam.Enabled then
				local a = i * step
				local out3 = Vector3.new(math.cos(a), 0, math.sin(a))
				local foot = Vector3.new(eyeAt.X, under.Y - 40, eyeAt.Z) + out3 * far
				local wide = 2 * far * math.tan(step / 2) * 1.0003
				beam.Attachment0.WorldCFrame = CFrame.fromMatrix(foot, Vector3.yAxis, Vector3.new(-math.sin(a), 0, math.cos(a)))
				beam.Attachment1.WorldCFrame = beam.Attachment0.WorldCFrame + Vector3.new(0, 420, 0)
				beam.Width0, beam.Width1, beam.Color = wide, wide, ColorSequence.new(color)
				beam.Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1 - k),
					NumberSequenceKeypoint.new(0.12, 1 - k),
					NumberSequenceKeypoint.new(0.45, 1 - 0.42 * k),
					NumberSequenceKeypoint.new(1, 1),
				})
			end
		end
	end
	local function paintSky(t)
		local a, b = SKIES[1], SKIES[1]
		for i, key in SKIES do
			if t >= key[1] then
				a, b = key, SKIES[i + 1] or key
			end
		end
		local k = a == b and 0 or ease(span(t, a[1], b[1]))
		local shown = a[3] + (b[3] - a[3]) * k
		dome.CFrame = shown > 0.01 and CFrame.new(workspace.CurrentCamera.CFrame.Position) or FAR
		dome.Transparency = 1 - shown
		dome.Color = Color3.fromHex(a[2]):Lerp(Color3.fromHex(b[2]), k)
		local storm = ease(span(t, T.throw, T.break_)) * (1 - span(t, T.hit, T.hit + 0.1))
		horizon(0.72 * shown, Color3.fromHex("9CDCFF"):Lerp(Color3.fromHex("4B3BC4"), storm), 640)
	end
	local reds, blues = {}, {}
	for i = 1, 7 do
		reds[i] = ray(ART.red, 3)
		reds[i].TextureLength, reds[i].ZOffset = 0.5, 0.5
	end
	for i = 1, BOLTS do
		blues[i] = ray(ART.blue, 8)
		blues[i].TextureLength, blues[i].LightEmission, blues[i].Brightness = 0.5, 0.6, 1.6
	end
	local function flashes(t, here, knuckle, big)
		local frameNo = math.floor(t * 15) -- a new drawing fifteen times a second
		local dice = Random.new(frameNo * 31 + 7)
		local heat = 0
		for i, at in T.beats do
			heat = math.max(heat, t >= at and (0.35 + 0.2 * i) * math.exp(-(t - at) * 5) or 0)
		end
		heat = math.max(heat, 1.0 * ease(span(t, T.white - 0.05, T.burst)) * (1 - ease(span(t, T.burst + 0.45, T.burst + 0.8))))
		for i, beam in reds do
			local a = dice:NextNumber(0, TAU)
			local tilt = dice:NextNumber(0.1, 1.1)
			local reach = (t < T.burst and dice:NextNumber(4, 7.5) or dice:NextNumber(11, 24)) * (0.5 + 0.5 * heat)
			local start = here.Position + Vector3.new(0, dice:NextNumber(-1.5, 1.2), 0)
			local dir = ahead * Vector3.new(math.cos(a) * math.cos(tilt), math.sin(tilt), math.sin(a) * math.cos(tilt))
			local on = heat > 0.12 and dice:NextNumber() < heat + 0.15
			hold(beam, on and start + dir * 0.8 or nil, start + dir * reach, reach * 0.42)
			beam:SetTextureOffset(dice:NextInteger(0, 1) * 0.5)
		end
		local storm = ease(span(t, T.break_ - 0.35, T.break_)) * (1 - span(t, T.hush - 0.05, T.hush)) * 0.75
		local blow = t >= T.hit and 1.1 * math.exp(-(t - T.hit) * 2.1) or 0
		for i, beam in blues do
			local a = dice:NextNumber(0, TAU)
			local on = dice:NextNumber() < math.max(storm, blow > 0.12 and blow or 0)
			if blow > 0 then -- crawls out over the floor from under the fist
				local r0, r1 = dice:NextNumber(12, 20), dice:NextNumber(34, 74)
				local p0 = mark * Vector3.new(math.cos(a) * r0, dice:NextNumber(1, 16), math.sin(a) * r0)
				local p1 = mark * Vector3.new(math.cos(a + 0.3) * r1, dice:NextNumber(0, 1) ^ 2 * 34 + 1, math.sin(a + 0.3) * r1)
				hold(beam, on and p0 or nil, p1, (p1 - p0).Magnitude * 0.36)
			else -- from cloud to cloud and down along the fist
				local r0 = dice:NextNumber(26, 60)
				local p0 = mark * Vector3.new(math.cos(a) * r0, Joy.CLOUDS - 4, math.sin(a) * r0)
				local p1 = i % 3 == 0 and mark * Vector3.new(math.cos(a) * (r0 + 6), 0, math.sin(a) * (r0 + 6))
					or mark * Vector3.new(math.cos(a + 1.2) * r0, Joy.CLOUDS - dice:NextNumber(4, 16), math.sin(a + 1) * r0)
				hold(beam, on and big > 4 and p0 or nil, p1, (p1 - p0).Magnitude * 0.34)
			end
			beam:SetTextureOffset(dice:NextInteger(0, 1) * 0.5)
		end
	end

	-- speed lines, drawn new fifteen times a second: needles in front of the camera, open in the middle
	local needles = {}
	for i = 1, 34 do
		local beam = ray("", 0.1)
		beam.Segments, beam.FaceCamera, beam.ZOffset = 1, true, 0
		needles[i] = beam
	end
	local function speedLines(t)
		local veil = 1
		for _, at in { { T.burst, 0.3 }, { T.slam, T.hit - T.slam }, { T.hit, 0.34 } } do
			if t >= at[1] and t < at[1] + at[2] then
				veil = 0.1 + 0.5 * (t - at[1]) / at[2]
			end
		end
		if veil == 1 and not needles.on then
			return
		end
		needles.on = veil < 1
		local dice = Random.new(math.floor(t * 15) * 17 + 3)
		local cam = workspace.CurrentCamera
		local tall = math.tan(math.rad(cam.FieldOfView / 2)) * 3
		local wide = tall * cam.ViewportSize.X / math.max(cam.ViewportSize.Y, 1)
		for i, beam in ipairs(needles) do
			beam.Enabled = needles.on
			if needles.on then
				local a = (i + dice:NextNumber(-0.45, 0.45)) / #needles * TAU
				local dir = Vector3.new(math.cos(a) * wide, math.sin(a) * tall, 0)
				local inner = dice:NextNumber(0.62, 1.0)
				beam.Attachment0.WorldPosition = cam.CFrame * (dir * inner + Vector3.new(0, 0, -3))
				beam.Attachment1.WorldPosition = cam.CFrame * (dir * 1.6 + Vector3.new(0, 0, -3))
				beam.Width0, beam.Width1 = 0, dice:NextNumber(0.04, 0.24)
				beam.Transparency = NumberSequence.new(veil)
			end
		end
	end

	-- ===== the arm and the fist =====
	local fist = add("Fist")
	local arm = {}
	for i = 1, SEGMENTS do
		arm[i] = add(i < SEGMENTS * 0.36 and "SegSkin" or i < SEGMENTS * 0.36 + 1 and "SegEdge" or "SegIron")
	end
	local SMALL = 0.5
	local BIG = Joy.SIZE
	local DOWN = ahead * Vector3.new(0.05, -1, -0.16).Unit
	local OVER = mark.Position
	-- where the origin of the fist is, its size, the way it points, how much it is squashed (1 = not)
	local function hand(t, here)
		local shoulder = here * (shoulderAt + Vector3.new(-0.42 * armLength, 0.02, 0))
		local top = OVER + Vector3.new(0, Joy.CLOUDS + 30, 0)
		local rest = -DOWN * 1.28 -- from the knuckles back to the origin, for size 1
		if t < T.gone then
			local go = span(t, T.throw, T.gone) ^ 1.6
			local start = shoulder + Vector3.new(0, armLength * 0.9, 0)
			local over = start:Lerp(start + Vector3.new(0, Joy.CLOUDS, 0), 0.6)
			local p = start:Lerp(over, go):Lerp(over:Lerp(top, go), go)
			return p, SMALL + 1.6 * go, (top - start).Unit:Lerp(Vector3.yAxis, 0.6).Unit, 1 + 0.5 * math.sin(math.pi * go)
		elseif t < T.lift then
			local grow = SMALL + 1.6 + (BIG - SMALL - 1.6) * out(span(t, T.gone, T.break_ + 0.15), 2)
			local high = Joy.CLOUDS + 22
			if t < T.slam then
				local come = rubber(t - T.break_, 7.5, 6)
				local back = ease(span(t, T.hang, T.slam)) -- winds up
				high = high - 63 * come + 11 * back
				return OVER + Vector3.new(0, high, 0) + rest * BIG, grow, DOWN, 1 + 0.06 * back
			end
			local drop = span(t, T.slam, T.hit) ^ 2.2
			local a = t - T.hit
			local squash = a < 0 and 1 + 0.30 * drop or 1 - 0.34 * wobble(a, 23, 4.6)
			high = (Joy.CLOUDS + 22 - 63 + 11) * (1 - drop)
			return OVER + Vector3.new(0, high, 0) + rest * BIG * squash, grow, DOWN, squash
		end
		-- lets go like a balloon: up, shrinking, snapping back
		local k = span(t, T.lift, T.home)
		local go = ease(k)
		local start = OVER + rest * BIG
		local finish = shoulder + ahead * Vector3.new(-0.2, 0.2, -0.9) * armLength
		local over = OVER:Lerp(finish, 0.35) + Vector3.new(0, 46, 0)
		local p = start:Lerp(over, go):Lerp(over:Lerp(finish, go), go) + ahead.RightVector * (math.sin(k * 26) * 3.4 * math.sin(math.pi * k))
		return p, BIG + (SMALL - BIG) * out(k, 1.6), DOWN:Lerp(ahead.LookVector, go).Unit, 1 + 0.16 * math.sin(k * 34) * (1 - k)
	end
	local function armAndFist(t, here)
		local on = t >= T.throw and t < T.home + 0.04
		if on ~= arm.on then
			arm.on = on
			for _, p in hidden do
				p.LocalTransparencyModifier = on and 1 or 0
			end
		end
		if not on then
			if arm.shown then
				arm.shown = false
				put(fist)
				for _, s in ipairs(arm) do
					put(s)
				end
			end
			return under, 0
		end
		arm.shown = true
		local p, size, way, squash = hand(t, here)
		local backOfHand = (ahead * Vector3.new(0, 0.05, -1)).Unit
		if math.abs(way:Dot(backOfHand)) > 0.9 then
			backOfHand = Vector3.yAxis
		end
		local cf = CFrame.lookAt(p, p + way, backOfHand)
		local fat = 1 / math.sqrt(math.max(squash, 0.3))
		put(fist, cf, Vector3.new(size * fat, size * fat, size * squash), "Fist")
		-- a curve from the shoulder into the wrist
		local a = here * (shoulderAt + Vector3.new(-0.40 * armLength, 0, 0))
		local d = p - way * (2.28 * size * squash)
		local gap = (d - a).Magnitude
		local pull = math.min(gap * 0.55, 60)
		local b = a + (here.UpVector * 0.8 + here.LookVector * 0.2) * pull
		local c = d - way * pull * 0.9
		local r0, r1 = 0.24 * armLength, 0.70 * size * fat
		local function at(k)
			local q = 1 - k
			return a * (q * q * q) + b * (3 * q * q * k) + c * (3 * q * k * k) + d * (k * k * k)
		end
		local last = a
		local side = ahead.RightVector
		for i, s in ipairs(arm) do
			local k = i / SEGMENTS
			local now = at(k)
			local dir = now - last
			local long = dir.Magnitude
			local mid = (k - 0.5 / SEGMENTS)
			local r = r0 + (r1 - r0) * mid ^ 1.35
			r *= 1 + 0.10 * math.sin(mid * 15 - t * 24) * math.sin(math.pi * mid) -- the pull runs along it
			if long < 0.01 then
				put(s)
			else
				local look = dir / long
				local up = side:Cross(look)
				up = up.Magnitude > 0.05 and up.Unit or Vector3.yAxis
				put(s, CFrame.lookAt((last + now) / 2, now, up), Vector3.new(2 * r, 2 * r, long * 1.0 + r * 0.28))
			end
			last = now
		end
		return p + way * 1.28 * size * squash, size
	end

	-- ===== puffs of drawn smoke that fly off =====
	local puffs = {}
	local function throwPuff(at, where, n, i, reach, size)
		local a = i / n * TAU + rng:NextNumber(-0.2, 0.2)
		table.insert(puffs, {
			piece = add(i % 2 == 0 and "CloudA" or "CloudB"),
			at = at + rng:NextNumber(0, 0.06),
			from = where * Vector3.new(math.cos(a) * reach * 0.28, 1, math.sin(a) * reach * 0.28),
			push = where:VectorToWorldSpace(Vector3.new(math.cos(a), 0, math.sin(a))) * reach * rng:NextNumber(0.75, 1.2),
			up = rng:NextNumber(0.10, 0.42) * reach,
			size = size * rng:NextNumber(0.7, 1.25),
			life = rng:NextNumber(0.9, 1.35),
			face = CFrame.Angles(0, rng:NextNumber(0, TAU), 0),
		})
	end
	for i = 1, PUFFS do
		throwPuff(T.hit + 0.03, mark, PUFFS, i, 56, PUFFS < 18 and 9.6 or 9)
	end
	for i = 1, 8 do
		throwPuff(T.burst + 0.05, base * CFrame.new(0, 0, 5), 8, i, 13, 1.5)
	end
	for i = 1, 6 do
		throwPuff(T.land, base, 6, i, 7, 0.9)
	end
	local function smoke(t)
		for i, p in puffs do
			local age = t - p.at
			if age > 0 and age < p.life then
				local k = age / p.life
				local far = out(k, 3)
				local grow = out(age / 0.14, 2) * (1 + 0.18 * wobble(age, 18, 5)) * (1 - ease(span(k, 0.45, 1)))
				put(p.piece, CFrame.new(p.from + p.push * far + Vector3.new(0, p.up * math.sin(math.pi * math.min(k * 1.15, 1)) * 0.7, 0)) * p.face * CFrame.Angles(0, 0, 0.12 * math.sin(math.floor(t * 12) + i)), math.max(p.size * grow, 0.02))
			else
				put(p.piece)
			end
		end
	end

	-- ===== practice figures: flat as pancakes, then they pop back =====
	local figures = {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not model:GetAttribute("Sliced") then
			local home = model:GetPivot()
			if ((home.Position - under) * Vector3.new(1, 0, 1)).Magnitude <= 20 then
				local f = { model = model, home = home, bits = {}, real = {}, wait = #figures * 0.09 }
				model:SetAttribute("Sliced", true)
				for _, d in model:GetDescendants() do
					if d:IsA("BasePart") and d.Transparency < 1 then
						local p = d:Clone()
						p:ClearAllChildren()
						p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
						p.LocalTransparencyModifier, p.CFrame, p.Parent = 0, FAR, folder
						if p:IsA("Part") and p.Shape == Enum.PartType.Ball then -- a ball stays round whatever its size says
							local round = Instance.new("SpecialMesh")
							round.MeshType, round.Parent = Enum.MeshType.Sphere, p
							p.Shape = Enum.PartType.Block
						end
						local rest = home:ToObjectSpace(d.CFrame)
						table.insert(parts, p)
						table.insert(places, FAR)
						table.insert(f.bits, {
							i = #parts,
							part = p,
							rest = rest,
							size = d.Size,
							up = Vector3.new(math.abs(rest.RightVector.Y), math.abs(rest.UpVector.Y), math.abs(rest.LookVector.Y)),
						})
						table.insert(f.real, d)
					end
				end
				table.insert(figures, f)
			end
		end
	end
	local function flatten(t)
		for _, f in figures do
			local back = T.pop + f.wait
			local on = t >= T.hush and t < back + 1.1
			if on ~= f.on then
				f.on = on
				for _, d in f.real do
					d.LocalTransparencyModifier = on and 1 or 0
				end
			end
			if on then
				local y, x, hopUp, shiver = 1, 1, 0, 0
				if t < T.hit - 0.02 then
					shiver = 0.10 * math.sin(t * 95)
				elseif t < back then
					local a = t - T.lift - 0.3
					y = 0.035 + (a > 0 and 0.02 * math.sin(a * 30) or 0)
					x = 1.75
				else
					local a = t - back
					y = math.max(0.035 + 0.965 * rubber(a, 19, 5), 0.03)
					x = 1 + 0.75 * math.exp(-a * 7) * math.cos(a * 19)
					hopUp = a < 0.42 and 5.2 * (1 - ((a - 0.21) / 0.21) ^ 2) or 0
				end
				local stand = f.home * CFrame.new(shiver, hopUp, 0)
				for _, b in f.bits do
					local s = Vector3.new(1, 1, 1) * x + b.up * (y - x)
					local size = b.size * s
					if (size - b.part.Size).Magnitude > 0.01 then
						b.part.Size = size
					end
					local at = b.rest.Position * Vector3.new(x, y, x)
					places[b.i] = stand * (b.rest.Rotation + at)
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
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = Color3.fromHex(color), range, 0, false, a
		return a, l
	end
	local selfSpot, selfLight = lamp(34, "FFFFFF")
	local farSpot, farLight = lamp(60, "8FC8FF")
	farSpot.WorldPosition = under + Vector3.new(0, 12, 0)

	-- ===== template pieces =====
	local selves, knuckles, eyes = {}, {}, {}
	for _, model in handle do
		if typeof(model) == "Instance" and model:IsA("Model") then
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					if d.Name:match("^Self") then
						table.insert(selves, d)
					elseif d.Name:match("^Knuckle") then
						table.insert(knuckles, d)
					elseif d.Name:match("^Eye") then
						table.insert(eyes, d)
					elseif d.Name == "Sun" then
						d.WorldPosition = sunAt
					elseif d.Name:match("^Start") then
						d.WorldCFrame = base * d.CFrame
					elseif d.Name:match("^G_") then
						d.WorldCFrame = mark * d.CFrame
					end
				end
			end
		end
	end
	folder.Parent = workspace

	local eye = workspace.CurrentCamera
	local function step(t)
		local here = from
		local up = lift(t) + hop(t)
		if root then
			local spin = t > T.leap and t < T.apex and 0.18 * math.sin(math.pi * span(t, T.leap, T.apex)) or 0
			here = from * CFrame.new(0, up, 0) * CFrame.Angles(spin, 0, 0)
			if t >= T.leap - 0.05 and t < T.leave - 0.1 then
				root.CFrame = here
			end
		else
			here = from * CFrame.new(0, up, 0)
		end
		if early then
			local place = eye.CFrame * CFrame.new(0, 0, -4)
			early.CFrame = place
			for _, p in earlyParts do
				p.CFrame = place
			end
			if t > T.burst - 0.1 then
				early:Destroy()
				early = nil
			end
		end
		tint(t)
		wrap(t, here)
		crown(t)
		crash(t)
		floorWaves(t)
		heaven(t)
		paintSky(t)
		local knuckle, size = armAndFist(t, here)
		flashes(t, here, knuckle, size)
		speedLines(t)
		smoke(t)
		flatten(t)
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)

		for _, a in selves do
			a.WorldPosition = here.Position
		end
		for _, a in knuckles do
			a.WorldPosition = knuckle
		end
		for _, a in eyes do
			a.WorldCFrame = eye.CFrame * CFrame.new(0, 0, -5)
		end
		selfSpot.WorldPosition = here.Position + Vector3.new(0, 2, 0) + ahead.LookVector * 3
		local pulse = 0
		for _, at in T.beats do
			pulse = math.max(pulse, t >= at and 0.7 * math.exp(-(t - at) * 7) or 0)
		end
		pulse = math.max(pulse, t >= T.burst and 0.8 * math.exp(-(t - T.burst) * 2) or 0)
		selfLight.Color = t < T.burst and Color3.fromHex("FF5064") or Color3.new(1, 1, 1)
		selfLight.Brightness = pulse
		farLight.Brightness = (t >= T.hit and 1.3 * math.exp(-(t - T.hit) * 1.8) or 0) + 0.8 * ease(span(t, T.break_, T.hang)) * (1 - span(t, T.slam, T.hit))
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		for _, p in hidden do
			p.LocalTransparencyModifier = 0
		end
		for _, f in figures do
			for _, d in f.real do
				d.LocalTransparencyModifier = 0
			end
			f.model:SetAttribute("Sliced", nil)
		end
		folder:Destroy()
	end)
end

return Joy
