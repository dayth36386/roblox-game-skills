-- ModuleScript: ReplicatedStorage.VFX.FireBreath
-- The caster runs through a few hand signs, fills the lungs and breathes out one long roaring stream of fire. It widens
-- from the lips to the target, scorches a track and leaves the ground burning. No ball, no explosion. Client only,
-- on the effect's clock.
--
--   FireBreath.attach(handle, frame, options, { to = Vector3, character = Model })
-- Child it needs: Kit (Folder) with Trench (Beam) and the emitters Stream, Heart, Tongue, Soot, Spark, Lick, Ember, Smoulder.
-- In the effect template: attachments Hand* sit between the hands, Mouth* at the lips facing the target, G_* on the
-- ground under the target (hidden when the fire is aimed at the sky).
local ContentProvider = game:GetService("ContentProvider")

local Fire = {}

local DEFAULT = {
	inhale = 1.55,
	blow = 2.6,
	rush = 0.85, -- seconds the front needs to reach the target
	stop = 6.0, -- the breath runs out
	fade = 9.0, -- flames on the ground die down
	finish = 11,
	radius = 21, -- half width of the stream at the far end
	stations = 9, -- the stream is fed from points along its path, so it stays thick all the way
	track = 26, -- fires left along the path
	ring = 24, -- fires round the target
	reach = 40,
	glow = 2.2,
	light = "FF8C32",
}
-- hand signs: { time, hands (x, y, z in arm lengths from the shoulders), gap, palms, twist, lean, wrist }
local SIGNS = {
	{ 0.00, Vector3.new(0, -0.35, -0.62), 0.10, 0, 0, 0.05, 1 },
	{ 0.38, Vector3.new(0, 0.05, -0.68), 0.17, 1, 0, 0.02, 0.2 },
	{ 0.68, Vector3.new(0.30, -0.30, -0.55), 0.20, 0, -0.35, 0.08, 1 },
	{ 0.98, Vector3.new(-0.28, -0.12, -0.58), 0.14, 0.5, 0.35, 0.04, 0.5 },
	{ 1.24, Vector3.new(0, -0.08, -0.62), 0.07, 0, 0, 0.10, 1 },
}

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function ghost(p)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	return p
end

function Fire.preload()
	pcall(ContentProvider.PreloadAsync, ContentProvider, { script.Kit })
end

function Fire.attach(handle, frame, options, info)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	info = info or {}
	local character = info.character
	local target = info.to or frame * Vector3.new(0, 6, -130)
	local rng = Random.new(31)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local function ground(at, depth)
		return workspace:Raycast(at + Vector3.yAxis, Vector3.new(0, -depth, 0), params)
	end
	local floor = ground(target, 26)
	local under = CFrame.new(floor and floor.Position or target) * frame.Rotation

	-- body
	local head = character and character:FindFirstChild("Head")
	local pose
	if character then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local a, b = SIGNS[1], SIGNS[1]
			for _, s in SIGNS do
				if t >= s[1] then
					a, b = b, s
				end
			end
			local k = ease((t - b[1]) / 0.12)
			local function mix(i)
				return a[i] + (b[i] - a[i]) * k
			end
			local inhale = ease((t - o.inhale) / 0.8)
			local go = math.clamp((t - o.blow + 0.12) / 0.2, 0, 1)
			go = 1 - (1 - go) ^ 3
			local hands, gap, palms = mix(2), mix(3), mix(4)
			local open, cup = Vector3.new(0, -0.62, 0.12), Vector3.new(0, 0.30, -0.62)
			hands = hands:Lerp(open, inhale):Lerp(cup, go)
			local push = go * (1 - ease((t - o.stop) / 0.4))
			local shake = Vector3.new(math.noise(t * 15, 1), math.noise(t * 15, 5), 0) * (0.02 + 0.05 * push)
			return {
				weight = ease(t / 0.15) * (1 - ease((t - o.stop - 0.2) / 0.5)),
				drop = body.leg * (0.06 + 0.04 * inhale + 0.09 * go),
				back = 0.28 * inhale - 0.55 * go,
				twist = mix(5) * (1 - inhale),
				lean = mix(6) * (1 - inhale) - 0.34 * inhale + 0.62 * go,
				stance = body.leg * (0.22 + 0.24 * go),
				hands = body.shoulder + hands * body.arm + shake,
				gap = body.arm * (gap + (0.85 - gap) * inhale + (0.34 - 0.85) * go),
				palms = palms + (1 - palms) * inhale,
				wrist = mix(7) * (1 - inhale) + 0.35 * go,
			}
		end)
	end
	local function lips()
		if head and head.Parent then
			local s = head.Size
			return head.CFrame * Vector3.new(0, -s.Y * 0.2, -s.Z * 0.55)
		end
		return frame * Vector3.new(0, 4.4, -1.2)
	end

	-- the stream: half width and middle at s = 0 (lips) .. 1 (target)
	local from = lips()
	local function width(s)
		return 1 + o.radius * s ^ 0.8
	end
	local function middle(s)
		local p = from:Lerp(target, s)
		if floor then -- it runs along the ground instead of sinking into it
			local g = frame.Position.Y + (floor.Position.Y - frame.Position.Y) * s
			p = Vector3.new(p.X, math.max(p.Y, g + width(s) * 0.55), p.Z)
		end
		return p
	end

	-- template pieces
	local model
	for _, v in handle do
		model = typeof(v) == "Instance" and v:IsA("Model") and v or model
	end
	local hands, mouths = {}, {}
	for _, d in model and model:GetDescendants() or {} do
		if d:IsA("Attachment") then
			if d.Name:match("^Hand") then
				table.insert(hands, d)
			elseif d.Name:match("^Mouth") then
				table.insert(mouths, d)
			elseif d.Name:match("^G_") then
				d.WorldCFrame = under * d.CFrame
				for _, e in floor and {} or d:GetChildren() do
					e.Transparency = NumberSequence.new(1)
				end
			end
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "SkillFire"
	local anchor = ghost(Instance.new("Part"))
	anchor.Name, anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent =
		"Anchor", 1, Vector3.one, CFrame.identity, folder
	local function lamp(range)
		local a, l = Instance.new("Attachment"), Instance.new("PointLight")
		l.Color, l.Shadows, l.Brightness, l.Range = Color3.fromHex(o.light), false, 0, range
		a.Parent, l.Parent = anchor, a
		return a, l
	end
	local mouthSpot, mouthLamp = lamp(26)
	local midSpot, midLamp = lamp(52)
	local endSpot, endLamp = lamp(60)

	-- the stream itself: feeding points that switch on as the front passes and off as the last of the breath leaves
	local feeds = {}
	for i = 1, o.stations do
		local s = 0.06 + 0.86 * (i - 1) / (o.stations - 1)
		local w = width(s + 0.08)
		local a = Instance.new("Attachment")
		a.Parent = anchor
		local list = {}
		for _, name in { "Stream", "Heart", "Tongue", "Soot", "Spark" } do
			if not (name == "Heart" and s > 0.75 or (name == "Soot" or name == "Tongue") and s < 0.2) then
				local e = script.Kit[name]:Clone()
				local scale = e:GetAttribute("Scale")
				if scale then
					e.Size = NumberSequence.new({
						NumberSequenceKeypoint.new(0, w * scale * 0.6),
						NumberSequenceKeypoint.new(0.4, w * scale),
						NumberSequenceKeypoint.new(1, w * scale * 1.3),
					})
				end
				e.Enabled, e.Parent = false, a
				table.insert(list, e)
			end
		end
		table.insert(feeds, { at = a, s = s, w = w, list = list, on = o.blow + o.rush * s, off = o.stop + o.rush * s * 0.4 })
	end

	-- fires on the ground: each one lights up when the fire gets there and dies at its own time
	local fires = {}
	local function light(at, size, when, till)
		local hit = ground(at + Vector3.new(0, 8, 0), 24)
		if not hit then
			return
		end
		local a = Instance.new("Attachment")
		a.Position, a.Parent = hit.Position + Vector3.new(0, size * 0.72, 0), anchor
		local list = {}
		for _, name in { "Lick", "Ember", "Smoulder" } do
			if name == "Lick" or rng:NextNumber() < 0.45 then
				local e = script.Kit[name]:Clone()
				if name == "Lick" then
					e.Size = NumberSequence.new({
						NumberSequenceKeypoint.new(0, size * 0.55),
						NumberSequenceKeypoint.new(0.3, size),
						NumberSequenceKeypoint.new(1, size * 0.8),
					})
				end
				e.Enabled, e.Parent = false, a
				table.insert(list, e)
			end
		end
		table.insert(fires, { list = list, on = when, off = till, at = hit.Position, size = size })
	end
	local trench, near, far, first, last
	if floor then
		local side = frame.RightVector
		for i = 1, o.track do
			local s = 0.14 + 0.86 * (i - rng:NextNumber()) / o.track
			local w = width(s)
			light(
				middle(s) + side * rng:NextNumber(-0.7, 0.7) * w,
				rng:NextNumber(2.2, 4.6) + w * 0.14,
				o.blow + o.rush * s + rng:NextNumber(0.2, 1),
				o.fade - rng:NextNumber(0, 1.6)
			)
		end
		for i = 1, o.ring do -- the blaze spreads outward for as long as the breath lasts
			local a, r = i * 2.4, o.reach * math.sqrt(rng:NextNumber(0.04, 1))
			light(
				under * Vector3.new(math.cos(a) * r, 1, math.sin(a) * r),
				rng:NextNumber(4.5, 10) * (1.2 - 0.5 * r / o.reach),
				o.blow + o.rush + 0.1 + 1.9 * r / o.reach,
				o.fade + rng:NextNumber(-0.8, 1.2)
			)
		end
		local a = ground(middle(0.1) + Vector3.new(0, 4, 0), 30)
		if a then
			first, last = a.Position + Vector3.new(0, 0.14, 0), floor.Position + Vector3.new(0, 0.14, 0)
			local forward = (last - first).Unit
			near, far = Instance.new("Attachment"), Instance.new("Attachment")
			near.Parent, far.Parent = anchor, anchor
			near.CFrame = CFrame.fromMatrix(first, forward, forward:Cross(Vector3.yAxis).Unit)
			far.CFrame = near.CFrame
			trench = script.Kit.Trench:Clone()
			trench.Attachment0, trench.Attachment1, trench.Enabled, trench.Parent = near, far, false, anchor
		end
	end
	folder.Parent = workspace
	local real = script.Parent:FindFirstChild("FireReal") -- optional: light, shadows and cooling
	if real and floor then
		require(real).attach(handle, { fires = fires, key = endLamp, track = trench, stop = o.stop, cold = o.finish - 0.4 })
	end

	local function step(t)
		local lip = lips()
		if t < o.blow then
			from = lip
		end
		local aim = CFrame.lookAt(lip, target)
		for _, a in mouths do
			a.WorldCFrame = aim + aim.LookVector * 0.4
		end
		local hand = pose and pose.center() or frame * Vector3.new(0, 3, -1.4)
		for _, a in hands do
			a.WorldCFrame = CFrame.new(hand) * frame.Rotation
		end

		for i, f in feeds do -- the feeding points writhe, so the stream whips instead of standing like a pipe
			local whip = Vector3.new(math.noise(t * 3.4 - f.s * 4, i, 1), math.noise(t * 3.1 - f.s * 4, i, 7), 0) * f.w * 0.55
			local spot = middle(f.s)
			local ahead = middle(f.s + 0.05)
			f.at.WorldCFrame = CFrame.lookAt(spot, ahead) * CFrame.new(whip)
			local on = t >= f.on and t < f.off
			if on ~= f.lit then
				f.lit = on
				for _, e in f.list do
					e.Enabled = on
					if on and e.Name == "Stream" then
						e:Emit(3) -- no holes in the front
					end
				end
			end
		end

		local flicker = 0.85 + 0.45 * math.noise(t * 11, 2)
		mouthSpot.WorldPosition = aim * Vector3.new(0, 0.6, -3)
		local snap = 0
		for _, s in SIGNS do -- each sign lights the hands and face for a moment
			snap = math.max(snap, t >= s[1] + 0.1 and math.exp(-(t - s[1] - 0.1) * 5) or 0)
		end
		local breath = 0.10 + 0.22 * snap + ease((t - o.inhale) / (o.blow - o.inhale)) * 0.3
		mouthLamp.Brightness = (t < o.blow and breath * ease(t / 0.2) or 1 - ease((t - o.stop) / 0.4)) * o.glow * flicker
		local roar = ease((t - o.blow - o.rush * 0.4) / 0.4) * (1 - ease((t - o.stop) / 0.7))
		midSpot.WorldPosition, endSpot.WorldPosition = middle(0.45) + Vector3.new(0, 5, 0), middle(0.95) + Vector3.new(0, 8, 0)
		midLamp.Brightness = roar * o.glow * flicker
		local burning = ease((t - o.blow - o.rush) / 0.5) * (1 - ease((t - o.stop) / (o.fade - o.stop)))
		endLamp.Brightness = burning * o.glow * (0.85 + 0.45 * math.noise(t * 9, 6))

		for _, f in fires do
			local on = t >= f.on and t < f.off
			if on ~= f.lit then
				f.lit = on
				for _, e in f.list do
					e.Enabled = on
					if on and e.Name == "Lick" then
						e:Emit(1)
					end
				end
			end
		end
		if trench then
			local k = math.clamp((t - o.blow - o.rush * 0.1) / (o.rush * 0.9), 0, 1)
			trench.Enabled = k > 0.01 and t < o.finish
			far.CFrame = near.CFrame.Rotation + first:Lerp(last, math.max(k, 0.01))
			trench.Width1 = 5 + trench:GetAttribute("Wide") * k ^ 0.8
			local clear = ease((t - o.fade) / (o.finish - o.fade))
			trench.Transparency = real and require(real).soft(clear) or NumberSequence.new(clear)
		end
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
	return cleanup
end

return Fire
