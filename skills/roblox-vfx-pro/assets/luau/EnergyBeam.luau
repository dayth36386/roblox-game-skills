-- ModuleScript: ReplicatedStorage.VFX.EnergyBeam
-- Drives a charged beam: the ball between the caster's hands, the beam racing to the target, the burnt trench
-- with rocks thrown up on both sides, and the blast at the far end. Client only, runs on the effect's own clock.
--
--   EnergyBeam.attach(handle, frame, options, { to = Vector3, character = Model })
-- Children it needs: Rock (MeshPart) and Kit (Folder): Beams named Flow*, Coil*, Core*, Trench, TrenchGlow and a PathDust emitter.
-- In the effect template: attachments Hand* ride the hands, Front* the tip of the beam, End* sit on the target, G_* keep their offset from the
-- ground under the target; the parts HandBall and Body follow the hands and the caster.
local ContentProvider = game:GetService("ContentProvider")

local Beam = {}

local DEFAULT = {
	draw = 0.35, -- hands reach the hip
	hit = 2.8, -- release
	speed = 620, -- studs per second of the beam's front
	stop = 5.0, -- beam starts to close
	close = 0.4,
	fade = 7.2, -- trench starts to cool away
	finish = 8.6,
	muzzle = 1.7, -- how far in front of the palms the beam starts, so the caster stays visible
	glow = 2.6, -- brightness of the lights
	width = 25, -- of the beam texture; the bright body is about a third of it
	rocks = 46,
	lift = 12, -- pebbles floating up round the caster during the charge
	light = "5AB4FF",
	ground = "5E6066",
}

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function groundBelow(position, depth, ignore)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	return workspace:Raycast(position + Vector3.new(0, 1, 0), Vector3.new(0, -depth, 0), params)
end

function Beam.preload()
	pcall(ContentProvider.PreloadAsync, ContentProvider, { script.Kit })
end

function Beam.attach(handle, frame, options, info)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	info = info or {}
	local character = info.character
	local target = info.to or frame * Vector3.new(0, 5, -150)
	local rng = Random.new(11)
	local ignore = character and { character } or {}

	local model
	for _, v in handle do
		if typeof(v) == "Instance" and v:IsA("Model") then
			model = v
		end
	end

	-- body: hands gather at the right hip, coil a little deeper, then thrust
	local pose
	if character then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local drawn = ease(t / o.draw)
			local coil = ease((t - o.hit + 0.5) / 0.35)
			local thrust = math.clamp((t - o.hit + 0.1) / 0.14, 0, 1)
			thrust = 1 - (1 - thrust) ^ 3
			local shake = t < o.hit and 0.035 * ease(t / o.hit) or t < o.stop and 0.05 or 0
			local tremble = Vector3.new(math.noise(t * 14, 1), math.noise(t * 14, 5), math.noise(t * 14, 9)) * shake
			local hip = body.shoulder + Vector3.new(0.62, -0.72 - 0.08 * coil, 0.12 + 0.18 * coil) * body.arm
			local aim = frame:PointToObjectSpace(target)
			local pitch = math.atan2(aim.Y - body.shoulder.Y - 3, Vector3.new(aim.X, 0, aim.Z).Magnitude)
			local front = body.shoulder + Vector3.new(0, -0.12 + math.sin(pitch) * 0.9, -0.97 * math.cos(pitch)) * body.arm
			return {
				weight = drawn * (1 - ease((t - o.stop - 0.5) / 0.5)),
				drop = body.leg * (0.13 + 0.06 * coil - 0.02 * thrust),
				back = 0.12 * coil - 0.32 * thrust,
				twist = -0.75 * (1 - thrust) - 0.12 * coil * (1 - thrust) + 0.06 * thrust,
				lean = 0.16 + 0.10 * thrust,
				stance = body.leg * 0.42,
				hands = hip:Lerp(front, thrust) + tremble,
				gap = 0.22 + 0.10 * (1 - thrust),
				palms = thrust,
			}
		end)
	end
	local function hands(t)
		if pose then
			return pose.center()
		end
		local k = ease((t - o.hit + 0.1) / 0.14)
		return frame * Vector3.new(1.3, 2.3, 0.2):Lerp(Vector3.new(0, 3.3, -2), k)
	end

	local floor = groundBelow(target, 26, ignore)
	local under = floor and CFrame.new(floor.Position) * frame.Rotation or CFrame.new(target) * frame.Rotation
	local length = (target - frame.Position).Magnitude
	local travel = length / o.speed

	-- things in the template that move
	local ride, tips, ball, body = {}, {}, nil, nil
	if model then
		for _, d in model:GetDescendants() do
			if d:IsA("Attachment") then
				if d.Name:match("^Hand") then
					table.insert(ride, d)
				elseif d.Name:match("^Front") then
					table.insert(tips, d)
				elseif d.Name:match("^End") then
					d.WorldCFrame = CFrame.lookAt(target, frame.Position + Vector3.new(0, target.Y - frame.Position.Y, 0))
				elseif d.Name:match("^G_") then
					d.WorldCFrame = under * d.CFrame
					if not floor then -- burst in mid-air: no ground rings or stem, smoke goes every way
						local n = tonumber(d.Name:match("^G_Surge(%d+)"))
						if n then
							local up = 1 - 2 * (n - 0.5) / 12
							local flat, turn = math.sqrt(1 - up * up), n * 2.4
							local way = Vector3.new(math.cos(turn) * flat, up, math.sin(turn) * flat)
							d.WorldCFrame = CFrame.lookAt(target + way * 6, target + way * 20)
						elseif d.Name == "G_Core" then
							d.WorldPosition = target
						else
							for _, e in d:GetChildren() do
								e.Transparency = NumberSequence.new(1)
							end
						end
					end
				end
			elseif d:IsA("BasePart") then
				ball = d.Name == "HandBall" and d or ball
				body = d.Name == "Body" and d or body
			end
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "SkillBeam"
	local anchor = Instance.new("Part")
	anchor.Name, anchor.Anchored, anchor.Transparency, anchor.Size = "Anchor", true, 1, Vector3.one
	anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = false, false, false, false
	anchor.CFrame, anchor.Parent = CFrame.identity, folder
	local function point(cf)
		local a = Instance.new("Attachment")
		a.CFrame, a.Parent = cf or CFrame.identity, anchor
		return a
	end
	local near, far, dirtNear, dirtFar = point(), point(), point(), point()
	local layers, dirt = {}, {}
	for _, b in script.Kit:GetChildren() do
		if b:IsA("Beam") then
			local c = b:Clone()
			local ground = b.Name:match("^Trench")
			c.Attachment0, c.Attachment1, c.Enabled = ground and dirtNear or near, ground and dirtFar or far, false
			c.Parent = anchor
			table.insert(ground and dirt or layers, {
				beam = c,
				w0 = b.Width0,
				w1 = b.Width1,
				name = b.Name,
				seed = #layers * 7.3,
				alpha = b.Transparency.Keypoints[1].Value,
			})
		end
	end
	local lamp = Instance.new("PointLight")
	lamp.Color, lamp.Shadows, lamp.Brightness, lamp.Range, lamp.Parent = Color3.fromHex(o.light), false, 0, 30, near
	local lampFar = lamp:Clone()
	lampFar.Range, lampFar.Parent = 60, far

	-- along the path: only where the beam runs low enough to tear the ground
	local start = frame.Position + Vector3.new(0, 3, 0)
	local parts, frames, moves = {}, {}, {}
	local FAR = CFrame.new(0, -5000, 0)
	local function rock(size, move)
		local p = script.Rock:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, size > 1.4
		p.Material, p.Color, p.Size, p.CFrame, p.Parent =
			Enum.Material.Basalt, Color3.fromHex(o.ground), script.Rock.Size * size, FAR, folder
		table.insert(parts, p)
		table.insert(frames, FAR)
		table.insert(moves, move)
		return p
	end
	local first, last -- stretch of ground that burns
	for i = 0, 12 do
		local s = i / 12
		local p = start:Lerp(target, s)
		local g = groundBelow(p, 13, ignore)
		if g and s * length > 5 then
			first, last = first or g.Position, g.Position
		end
	end
	if first and last and (last - first).Magnitude < 4 then
		first, last = nil, nil
	end
	local puffs = {}
	if first then
		local run = last - first
		local forward = run.Unit
		local side = forward:Cross(Vector3.yAxis).Unit
		local lead = (first - start).Magnitude
		for i = 1, o.rocks do
			local s = (i - rng:NextNumber(0, 1)) / o.rocks
			local sign = i % 2 * 2 - 1
			local size = 0.35 + 2.3 * rng:NextNumber() ^ 2.4
			local out = rng:NextNumber(3.4, 5.6) + size * 1.1
			local at = first + run * s + side * sign * out
			local when = o.hit + (lead + run.Magnitude * s) / o.speed + rng:NextNumber(0.02, 0.14)
			local yaw, lean, roll = rng:NextNumber(-0.7, 0.7), rng:NextNumber(0.5, 1.1), rng:NextNumber(-0.5, 0.5)
			local hop = rng:NextNumber(0.4, 2.2)
			local face = CFrame.lookAt(Vector3.zero, side * sign) * CFrame.Angles(0, yaw, 0)
			rock(size, function(t)
				local age = t - when
				if age < 0 then
					return FAR
				end
				local k = math.min(age / 0.42, 1)
				local up = size * (0.75 * (1 - (1 - k) ^ 3) - 0.6) + hop * 4 * k * (1 - k) * (0.4 + size * 0.3)
				local down = ease((t - o.fade - s * 0.4) / 1.1) * size * 1.6
				return CFrame.new(at + Vector3.new(0, up - down, 0)) * face * CFrame.Angles(-lean * k, 0, roll * k)
			end)
		end
		for i = 0, 17 do
			local s = (i + 0.5) / 18
			local sign = i % 2 * 2 - 1
			local a = point(
				CFrame.lookAt(
					first + run * s + side * sign * 4 + Vector3.new(0, 1.5, 0),
					first + run * s + side * sign * 40 + Vector3.new(0, 13, 0) + forward * 14
				)
			)
			local e = script.Kit.PathDust:Clone()
			e.Parent = a
			table.insert(puffs, { e = e, at = o.hit + (lead + run.Magnitude * s) / o.speed + 0.03 })
		end
		dirtNear.CFrame = CFrame.fromMatrix(first + Vector3.new(0, 0.14, 0), forward, side)
		dirtFar.CFrame = CFrame.fromMatrix(last + Vector3.new(0, 0.14, 0), forward, side)
	end

	for i = 1, o.lift do -- pebbles that float while the power builds and drop at the release
		local a, r = i * 2.4, rng:NextNumber(4, 11)
		local size, from = rng:NextNumber(0.12, 0.5), rng:NextNumber(0.5, 1.7)
		local rise, spin = rng:NextNumber(1.2, 3.4), rng:NextNumber(-3, 3)
		rock(size, function(t)
			if t < from or t > o.hit + 0.9 then
				return FAR
			end
			local y = rise * ease((t - from) / 1.4) + 0.15 * math.sin(t * 5 + a)
			local fall = math.max(0, t - o.hit)
			local push = fall * 26
			y = math.max(size * 0.2, y - 45 * fall * fall)
			return frame
				* CFrame.new(math.cos(a) * (r + push), y, math.sin(a) * (r + push))
				* CFrame.Angles(t * spin, t * spin, a)
		end)
	end
	folder.Parent = workspace

	local function step(t)
		local hand = hands(t)
		local aim = CFrame.lookAt(hand, target)
		local size = ease(t / 0.9) -- the ball hangs off the palms so it does not swallow the body
		local hold = t < o.hit and frame:VectorToWorldSpace(Vector3.new(0.5, -0.15, -0.1)) * size or aim.LookVector * o.muzzle
		aim += hold
		for _, a in ride do
			a.WorldCFrame = aim
		end
		if ball then
			ball.CFrame = aim
		end
		if body and character and character.PrimaryPart then
			body.CFrame = character.PrimaryPart.CFrame
		end

		-- beam
		local age = t - o.hit
		local on = age >= 0 and t < o.stop + o.close
		local front = math.clamp(age / travel, 0, 1)
		local swell = age < 0.09 and 1.4 * ease(age / 0.09) or 1 + 0.4 * (1 - ease((age - 0.09) / 0.22))
		swell *= 1 + 0.28 * ease((t - o.hit - 0.6) / (o.stop - o.hit - 0.8)) -- keeps building until it closes
		local shut = 1 - ease((t - o.stop) / o.close)
		near.CFrame = aim
		far.CFrame = CFrame.lookAt(aim.Position:Lerp(target, math.max(front, 0.01)), target + aim.LookVector)
		for _, a in tips do
			a.WorldCFrame = far.CFrame
		end
		for _, l in layers do
			local b = l.beam
			b.Enabled = on
			if on then
				local flutter = 1 + 0.10 * math.noise(t * 11, l.seed) + 0.05 * math.sin(t * 61 + l.seed)
				local w = o.width * swell * shut * flutter
				b.Width0, b.Width1 = l.w0 * w, l.w1 * w
			end
		end
		local charge = t < o.hit and ease((t - o.draw) / (o.hit - o.draw)) or 0
		local jitter = 0.85 + 0.3 * math.noise(t * 17, 3)
		lamp.Brightness = (charge * 0.5 + (on and shut or 0)) * o.glow * jitter
		lamp.Range = on and 48 or 14 + 20 * charge
		lampFar.Brightness = on and 1.3 * o.glow * shut * jitter or 0

		-- ground
		if first then
			local burn =
				math.clamp((age - (first - start).Magnitude / o.speed) / math.max((last - first).Magnitude / o.speed, 0.01), 0, 1)
			local gone = ease((t - o.fade) / (o.finish - o.fade))
			for _, l in dirt do
				local b = l.beam
				b.Enabled = burn > 0 and gone < 1
				local cool = l.name == "TrenchGlow" and ease((t - o.stop) / 1.8) or gone
				b.Transparency = NumberSequence.new(l.alpha + (1 - l.alpha) * cool)
			end
			dirtFar.CFrame = dirtFar.CFrame.Rotation + first:Lerp(last, math.max(burn, 0.01)) + Vector3.new(0, 0.14, 0)
			for _, p in puffs do
				if not p.done and t >= p.at then
					p.done = true
					p.e:Emit(2)
				end
			end
		end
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
	if o.debris then
		local debris = table.clone(o.debris)
		debris.slabs = floor and debris.slabs or 0
		require(script.Parent.EpicDebris).attach(handle, under, debris)
	end
	return cleanup
end

return Beam
