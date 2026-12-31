-- ModuleScript: ReplicatedStorage.VFX.StarBomb
-- Drives a giant thrown ball of energy: the caster raises both arms, lights stream in from the whole place and feed
-- the ball overhead, it is hurled at the target, grinds into the ground and bursts. Client only, on the effect's clock.
--
--   StarBomb.attach(handle, frame, options, { to = Vector3, character = Model })
-- Child it needs: Globe (MeshPart sphere with the plasma skin). Rocks come from EpicDebris.
-- In the effect template: attachments Ball* ride the ball, G_* keep their offset from the ground under the target.
-- Emitters with the attribute BallScale are resized to follow the ball: Size = radius * BallScale (a sprite of Size 1 is 2 studs wide).
local ContentProvider = game:GetService("ContentProvider")

local Star = {}

local DEFAULT = {
	form = 0.6, -- ball appears
	throw = 4.8,
	land = 6.1,
	boom = 7.2,
	radius = 15,
	above = 6.4, -- gap between the ground and the bottom of the ball while it is held up
	wisps = 90,
	near = 30,
	far = 125, -- how far away the streams of light start
	lift = 26, -- rocks floating round the caster
	glow = 1.0,
	light = "6CBEFF",
	core = "58B4FF",
	ground = "5E6066",
}
local FAR = CFrame.new(0, -5000, 0)

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function ghost(p)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	return p
end

function Star.preload()
	pcall(ContentProvider.PreloadAsync, ContentProvider, { script.Globe })
end

function Star.attach(handle, frame, options, info)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	info = info or {}
	local character = info.character
	local target = info.to or frame * Vector3.new(0, 6, -130)
	local rng = Random.new(23)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local floor = workspace:Raycast(target + Vector3.yAxis, Vector3.new(0, -26, 0), params)
	local under = CFrame.new(floor and floor.Position or target) * frame.Rotation

	-- radius and place of the ball at any moment; everything else follows these two
	local function radius(t)
		if t < o.form then
			return 0.05
		end
		local k = math.clamp((t - o.form) / (o.throw - 0.7 - o.form), 0, 1)
		local r = o.radius * (0.05 + 0.95 * k ^ 1.7) * (1 + 0.05 * math.sin(k * 25) * (1 - k)) -- grows in surges
		r *= 1 - 0.10 * ease((t - o.throw + 0.5) / 0.35) * (1 - ease((t - o.throw) / 0.12)) -- squeezed before the throw
		if t > o.land then
			r *= 1 + 0.10 * ease((t - o.land) / 0.7) - 0.45 * ease((t - o.boom + 0.2) / 0.2)
		end
		return r
	end
	local function held(t)
		local back = ease((t - o.throw + 0.6) / 0.5)
		return frame * Vector3.new(0, o.above + radius(t) * 1.06 + 0.4 * math.sin(t * 2.2) + back * 1.5, 5 * back)
	end
	local function center(t)
		if t < o.throw then
			return held(t)
		end
		local seat = floor and under.Position + Vector3.new(0, o.radius * 0.62, 0) or target
		if t < o.land then
			local k = (t - o.throw) / (o.land - o.throw)
			k = 0.25 * k + 0.75 * k ^ 2.2 -- heavy: slow off the hands, then falling fast
			return held(o.throw):Lerp(seat, k) + Vector3.new(0, 9 * math.sin(math.pi * k), 0)
		end
		local push = ease((t - o.land) / (o.boom - o.land))
		local shake = 0.25 + 0.7 * push
		local jitter = Vector3.new(math.noise(t * 19, 1), math.noise(t * 19, 4), math.noise(t * 19, 8)) * shake
		return seat - Vector3.new(0, floor and o.radius * 0.34 * push or 0, 0) + jitter
	end

	-- body: both palms under the ball, a deep lean back, then the whole trunk throws
	if character then
		require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local up = ease(t / 0.75)
			local wind = ease((t - o.throw + 0.6) / 0.5)
			local go = math.clamp((t - o.throw + 0.08) / 0.24, 0, 1)
			go = 1 - (1 - go) ^ 3
			local strain = t < o.throw and 0.05 * ease(t / o.throw) or 0
			local tremble = Vector3.new(math.noise(t * 13, 1), math.noise(t * 13, 5), math.noise(t * 13, 9)) * strain
			local a = math.rad(-4 - 16 * wind + 112 * go) -- 0 = straight up, 90 = forward
			local swing = Vector3.new(0, math.cos(a) * 0.85, -math.sin(a)) * body.arm
			local down = Vector3.new(0, -0.6, -0.5) * body.arm
			return {
				weight = ease(t / 0.3) * (1 - ease((t - o.throw - 0.7) / 0.5)),
				drop = body.leg * (0.05 + 0.10 * wind + 0.05 * go),
				back = 0.25 * wind - 0.6 * go,
				twist = 0,
				lean = -0.06 - 0.22 * wind + 0.62 * go,
				stance = body.leg * (0.18 + 0.30 * wind),
				hands = body.shoulder + down:Lerp(swing, up) + tremble,
				gap = body.arm * (1.3 - 0.75 * go), -- wide V: straight up, short arms vanish behind big hair
				wrist = 0.15 + 0.85 * go,
				palms = up,
			}
		end)
	end

	-- template pieces
	local ride, model = {}, nil
	for _, v in handle do -- the handle lists the model more than once; placing its attachments twice would double the offset
		model = typeof(v) == "Instance" and v:IsA("Model") and v or model
	end
	if model then
		for _, d in model:GetDescendants() do
			if d:IsA("Attachment") and d.Name:match("^Ball") then
				table.insert(ride, d)
			elseif d:IsA("Attachment") and d.Name:match("^G_") then
				d.WorldCFrame = under * d.CFrame
				if d.Name == "G_Air" then -- smoke for a burst with no ground under it
					for _, e in floor and d:GetChildren() or {} do
						e.Transparency = NumberSequence.new(1)
					end
				elseif not floor then -- burst in mid-air: no ground rings, stem or dust wall
					if d.Name == "G_Core" then
						d.WorldPosition = target
					else
						for _, e in d:GetChildren() do
							e.Transparency = NumberSequence.new(1)
						end
					end
				end
			elseif d:IsA("ParticleEmitter") and d:GetAttribute("BallScale") then
				local from, life, keys = d:GetAttribute("EmitDelay"), d.Lifetime.Max, {}
				for i = 0, 18 do
					keys[i + 1] = NumberSequenceKeypoint.new(i / 18, radius(from + life * i / 18) * d:GetAttribute("BallScale"))
				end
				d.Size = NumberSequence.new(keys)
			end
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "SkillStar"
	local anchor = ghost(Instance.new("Part"))
	anchor.Name, anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = "Anchor", 1, Vector3.one, FAR, folder
	local lamp = Instance.new("PointLight")
	lamp.Color, lamp.Shadows, lamp.Brightness, lamp.Range, lamp.Parent = Color3.fromHex(o.light), false, 0, 20, anchor

	local core = ghost(Instance.new("Part"))
	core.Shape, core.Material, core.Color, core.Name = Enum.PartType.Ball, Enum.Material.Neon, Color3.fromHex(o.core), "Core"
	core.Parent = folder
	local function globe(name)
		local g = ghost(script.Globe:Clone())
		g.Name, g.Material, g.Transparency, g.Parent = name, Enum.Material.Neon, 0.02, folder
		return g
	end
	local outer, inner, shell = globe("Outer"), globe("Inner"), globe("Shell")
	shell.Transparency, shell.CFrame = 1, FAR

	local parts, frames, moves = {}, {}, {}
	local function add(p, move)
		p.CFrame, p.Parent = FAR, folder
		table.insert(parts, p)
		table.insert(frames, FAR)
		table.insert(moves, move)
	end

	-- streams of light: rise from the ground all around (a few from the sky), then swoop into the ball
	local white, blue = Color3.fromHex("E8FAFF"), Color3.fromHex(o.light)
	for i = 1, o.wisps do
		local a = i * 2.39996
		local out = rng:NextNumber(o.near, o.far)
		local sky = i % 4 == 0
		local from = frame * Vector3.new(math.cos(a) * out, sky and rng:NextNumber(60, 120) or 0.5, math.sin(a) * out)
		local bend = frame:VectorToWorldSpace(Vector3.new(-math.sin(a), 0, math.cos(a))) * rng:NextNumber(20, 60)
			+ Vector3.new(0, sky and 0 or rng:NextNumber(18, 46), 0)
		local life = rng:NextNumber(1.2, 1.9)
		local start = o.form - 0.2 + (o.throw - 0.7 - o.form - life + 0.2) * (i / o.wisps) ^ 0.8
		local p = ghost(Instance.new("Part"))
		p.Shape, p.Material, p.Color = Enum.PartType.Ball, Enum.Material.Neon, white
		p.Size = Vector3.one * rng:NextNumber(0.6, 1.3)
		local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
		top.Position, bottom.Position = Vector3.new(0, p.Size.Y * 0.6, 0), Vector3.new(0, -p.Size.Y * 0.6, 0)
		top.Parent, bottom.Parent = p, p
		local trail = Instance.new("Trail")
		trail.Attachment0, trail.Attachment1, trail.FaceCamera, trail.Enabled = top, bottom, true, false
		trail.LightEmission, trail.LightInfluence, trail.Brightness, trail.Lifetime = 1, 0, 2.4, 0.7
		trail.Color, trail.WidthScale = ColorSequence.new(white, blue), NumberSequence.new(1, 0)
		trail.Transparency = NumberSequence.new(0.1, 1)
		trail.Parent = p
		add(p, function(t)
			local k = (t - start) / life
			if k < 0 or k > 1 then
				trail.Enabled = false
				return FAR
			end
			trail.Enabled = k > 0.03
			local u = k ^ 1.8
			local c = center(t)
			local spot = from * (1 - u) ^ 2 + (from + bend) * 2 * u * (1 - u) + c * u * u
			return CFrame.new(spot)
		end)
	end

	for i = 1, o.lift do -- rocks torn loose by the pull; they drop when the ball leaves
		local a, r = i * 2.4, rng:NextNumber(9, 34)
		local size = 0.2 + 1.5 * rng:NextNumber() ^ 2.2
		local from, rise = rng:NextNumber(0.9, 3), rng:NextNumber(2, 11)
		local spin = rng:NextNumber(-1.4, 1.4)
		local p = ghost(script.Parent.EpicDebris.Rock:Clone())
		p.Material, p.Color, p.Size, p.CastShadow = Enum.Material.Basalt, Color3.fromHex(o.ground), p.Size * size, size > 1.2
		add(p, function(t)
			if t < from or t > o.throw + 1.6 then
				return FAR
			end
			local fall = math.max(0, t - o.throw)
			local y = rise * ease((t - from) / 2.2) + 0.3 * math.sin(t * 2 + a) - size
			y = math.max(size * 0.15 - 3 * math.max(0, fall - 0.9), y - 48 * fall * fall)
			local turn = math.min(t, o.throw + 0.4) * spin
			return frame
				* CFrame.new(math.cos(a + t * 0.12) * r, y, math.sin(a + t * 0.12) * r)
				* CFrame.Angles(turn, turn * 0.7, a)
		end)
	end
	folder.Parent = workspace

	local function step(t)
		local r, c = radius(t), center(t)
		for _, a in ride do
			a.WorldCFrame = CFrame.new(c) * frame.Rotation
		end
		local alive = t >= o.form and t < o.boom + 0.04
		local spin = t * 0.7 + math.max(0, t - o.throw) * 1.6
		local at = alive and CFrame.new(c) * frame.Rotation or FAR
		core.CFrame, core.Size = at, Vector3.one * r * 1.8
		inner.CFrame, inner.Size = at * CFrame.Angles(1.1, -spin * 1.3, 0.4), Vector3.one * r * 1.9
		outer.CFrame, outer.Size = at * CFrame.Angles(0.3 - math.max(0, t - o.throw) * 1.2, spin, 0), Vector3.one * r * 2
		local heat = ease((t - o.land) / (o.boom - o.land))
		core.Color = Color3.fromHex(o.core):Lerp(white, heat * 0.7)

		local burst = (t - o.boom) / 0.6 -- the skin tears open and flies outward
		if burst >= 0 and burst < 1 then
			local k = 1 - (1 - burst) ^ 3
			shell.CFrame = CFrame.new(c) * CFrame.Angles(0.4, spin, 0)
			shell.Size = Vector3.one * o.radius * (1.2 + 5 * k)
			shell.Transparency = 0.1 + 0.9 * burst ^ 0.7
		else
			shell.CFrame = FAR
		end

		anchor.CFrame = CFrame.new(c + Vector3.new(0, t < o.throw and -r * 0.6 or 0, 0))
		local after = 1 - ease((t - o.boom) / 1.6)
		lamp.Brightness = (alive and (0.3 + 0.7 * r / o.radius) * (1 + heat) or t > o.boom and 2 * after or 0)
			* o.glow
			* (0.9 + 0.2 * math.noise(t * 9, 2))
		lamp.Range = t < o.boom and 18 + 42 * r / o.radius or 60

		for i, move in moves do
			frames[i] = move(t)
		end
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
	step(0)
	handle:onStep(step)
	local gone = false
	local function cleanup()
		if not gone then
			gone = true
			folder:Destroy()
		end
	end
	handle:onDone(cleanup)
	for _, spec in o.debris or {} do -- one set of rocks for the landing, a bigger one for the burst
		local debris = table.clone(spec)
		debris.slabs = floor and debris.slabs or 0
		if floor or debris.air then
			require(script.Parent.EpicDebris).attach(handle, under, debris)
		end
	end
	return cleanup
end

return Star
