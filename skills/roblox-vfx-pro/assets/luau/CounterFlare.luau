-- ModuleScript: ReplicatedStorage.VFX.CounterFlare
-- One hand behind breathes a wide soft flame that braces the body, the hand in front squeezes a hard white-gold flame and
-- lets go: a roaring column of fire straight through the target, held against its own recoil. Client only, on the effect's clock.
--
--   CounterFlare.attach(handle, frame, options, { to = Vector3, character = Model })
-- Child it needs: Kit (Folder) with the beams Core, Sheath, Trench and the emitters Hard, Heart, Lash, Tongue, Soot, Spark, Soft, Wisp, Haze,
-- Lick, Ember, Smoulder (made by FlareBuild).
-- In the effect template: attachments Palm* sit at the front hand facing the target, Back* at the rear hand facing away from
-- it, G_* on the ground under the target; the part Pull follows the front hand.
local ContentProvider = game:GetService("ContentProvider")
local RunService = game:GetService("RunService")

local Flare = {}

Flare.T = {
	light = 0.3, -- both hands catch fire
	brace = 0.8, -- the soft flame opens behind
	gather = 1.6, -- the hard flame is squeezed in front
	quiet = 2.85, -- everything holds its breath
	fire = 3.05,
	rush = 0.32, -- seconds the front needs to reach the end
	swell = 4.7, -- full power
	stop = 6.5,
	fade = 9.4, -- the ground stops burning
	length = 11.2,
}
local T = Flare.T

local DEFAULT = {
	radius = 11.5, -- half width of the column; grows by `swell` at full power
	swell = 1.6,
	beyond = 62, -- how far the column goes on behind the target
	stations = 13,
	soft = 5, -- stations of the soft flame
	softReach = 28,
	track = 30, -- fires left along the path
	ring = 20,
	reach = 40,
	glow = 2.4,
	light = "FF9A3C",
}

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end

local function ghost(p)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	return p
end

-- A picture that was downloaded but never drawn still shows up seconds late the first time. So draw each one once, as an
-- almost invisible speck in front of the camera, when the player joins.
function Flare.preload()
	local seen, list = {}, {}
	for _, source in { script.Kit, script.Parent:FindFirstChild("Counterflare") } do
		for _, d in source:GetDescendants() do
			if d:IsA("ParticleEmitter") and not seen[d.Texture] then
				seen[d.Texture] = d
				table.insert(list, d.Texture)
			end
		end
	end
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck = ghost(Instance.new("Part"))
	speck.Name, speck.Size, speck.Transparency = "FlareWarmUp", Vector3.one * 0.05, 1
	for _, source in seen do
		local e = source:Clone()
		e.Size, e.Transparency = NumberSequence.new(0.05), NumberSequence.new(0.97)
		e.Speed, e.Acceleration, e.LockedToPart, e.ZOffset = NumberRange.new(0), Vector3.zero, true, 0
		e.Rate, e.Lifetime, e.Enabled, e.Parent = 10, NumberRange.new(0.5), true, speck
	end
	speck.Parent = workspace
	local start, follow = os.clock(), nil
	follow = RunService.RenderStepped:Connect(function()
		local camera = workspace.CurrentCamera
		speck.CFrame = camera.CFrame * CFrame.new(0, 0, -4)
		if os.clock() - start > 4 then
			follow:Disconnect()
			speck:Destroy()
		end
	end)
end

function Flare.attach(handle, frame, options, info)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	info = info or {}
	local character = info.character
	local target = info.to or frame * Vector3.new(0, 4, -120)
	local rng = Random.new(77)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local function ground(at, depth)
		return workspace:Raycast(at + Vector3.yAxis, Vector3.new(0, -depth, 0), params)
	end
	local floor = ground(target, 26)
	local under = CFrame.new(floor and floor.Position or target) * frame.Rotation

	-- ===== the body: side on, one arm to the target, the other straight behind =====
	if character then
		require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local reach = body.arm
			local open = ease(span(t, T.brace - 0.35, T.brace + 0.25))
			local aim = ease(span(t, T.gather - 0.3, T.gather + 0.3))
			local go = span(t, T.fire - 0.04, T.fire + 0.12)
			local push = go * (1 - ease(span(t, T.stop - 0.1, T.stop + 0.6)))
			local power = push * (1 + 0.5 * ease(span(t, T.swell - 0.2, T.swell + 0.2)))
			local shake = Vector3.new(math.noise(t * 17, 1), math.noise(t * 17, 5), math.noise(t * 17, 9)) * 0.07 * power
			local calm = Vector3.new(0.62, -0.42, -0.5) -- both fists in front of the waist, catching fire
			local front = Vector3.new(-calm.X, calm.Y, calm.Z):Lerp(Vector3.new(-0.42, -0.5, -0.45), open)
			front = front:Lerp(Vector3.new(-0.1, 0.02, -1.32), aim) - Vector3.new(0, 0, 0.06) * go
			local rear = calm:Lerp(Vector3.new(0.3, -0.18, 1.3), open)
			local hands = body.shoulder + front * reach + shake
			return {
				weight = ease(t / 0.2) * (1 - ease(span(t, T.stop + 0.4, T.stop + 1.0))),
				drop = body.leg * (0.08 + 0.10 * open + 0.08 * push),
				back = 0.10 * open + 0.42 * push,
				twist = -0.95 * open,
				lean = 0.10 * open + 0.16 * push,
				stance = body.leg * (0.2 + 0.36 * open + 0.1 * push),
				hands = hands,
				left = hands,
				right = body.shoulder + rear * reach - shake * 0.6,
				gap = 0,
				palms = math.max(open, aim),
				wrist = 0.95,
			}
		end)
	end
	local left = character and character:FindFirstChild("LeftHand")
	local right = character and character:FindFirstChild("RightHand")
	local look = CFrame.lookAt(Vector3.zero, target - frame * Vector3.new(0, 3.6, 0))
	local function palm()
		local at = left and left.Parent and left.Position or frame * Vector3.new(0, 3.6, -2.4)
		return at + look.LookVector * 0.75
	end
	local function heel()
		local at = right and right.Parent and right.Position or frame * Vector3.new(0, 3.4, 2.4)
		return at - look.LookVector * 0.9
	end

	-- ===== the column: half width and middle at s = 0 (palm) .. 1 (far end) =====
	local from = palm()
	local dir = look.LookVector
	local length = (target - from).Magnitude + (floor and o.beyond or 0)
	local at0 = (target - from).Magnitude / length -- where the target is
	local function width(s)
		return 1.2 + o.radius * (0.6 * ease(s / 0.13) + 0.4 * ease(s / 0.6)) * (1 + 0.25 * s)
	end
	local function middle(s)
		local p = from + dir * length * s
		if floor then -- it rides over the ground instead of sinking into it
			local g = frame.Position.Y + (floor.Position.Y - frame.Position.Y) * math.min(s / at0, 1)
			p = Vector3.new(p.X, math.max(p.Y, g + width(s) * 0.7), p.Z)
		end
		return p
	end

	-- ===== template pieces =====
	local model
	for _, v in handle do
		model = typeof(v) == "Instance" and v:IsA("Model") and v or model
	end
	local palms, heels = {}, {}
	local pull = model and model:FindFirstChild("Pull")
	for _, d in model and model:GetDescendants() or {} do
		if d:IsA("Attachment") then
			if d.Name:match("^Palm") then
				table.insert(palms, d)
			elseif d.Name:match("^Back") then
				table.insert(heels, d)
			elseif d.Name:match("^G_") then
				d.WorldCFrame = under * d.CFrame
				for _, e in floor and {} or d:GetChildren() do
					e.Transparency = NumberSequence.new(1)
				end
			end
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "SkillFlare"
	local anchor = ghost(Instance.new("Part"))
	anchor.Name, anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent =
		"Anchor", 1, Vector3.one, CFrame.identity, folder
	local function spot()
		local a = Instance.new("Attachment")
		a.Parent = anchor
		return a
	end
	local function lamp(range, color)
		local a, l = spot(), Instance.new("PointLight")
		l.Color, l.Shadows, l.Brightness, l.Range = Color3.fromHex(color or o.light), false, 0, range
		l.Parent = a
		return a, l
	end
	local palmSpot, palmLamp = lamp(30, "FFC878")
	local heelSpot, heelLamp = lamp(34, "FF6A2C")
	local midSpot, midLamp = lamp(58)
	local endSpot, endLamp = lamp(60)

	local function sized(e, w)
		local scale = e:GetAttribute("Scale")
		if scale then
			e.Size = NumberSequence.new({
				NumberSequenceKeypoint.new(0, w * scale * 0.6),
				NumberSequenceKeypoint.new(0.4, w * scale),
				NumberSequenceKeypoint.new(1, w * scale * 1.35),
			})
		end
	end
	-- feeding points: they switch on as the front passes and off as the last of the fire leaves, and grow at full power
	local feeds = {}
	local function feed(s, w, names, on, off, place)
		local a, list = spot(), {}
		for _, name in names do
			local e = script.Kit[name]:Clone()
			sized(e, w)
			e.Enabled, e.Parent = false, a
			table.insert(list, e)
		end
		table.insert(feeds, { at = a, s = s, w = w, list = list, on = on, off = off, place = place })
	end
	for i = 1, o.stations do
		local s = 0.035 + 0.9 * (i - 1) / (o.stations - 1)
		local names = { "Hard", "Heart", "Lash" }
		if i > 1 then
			table.insert(names, "Tongue")
		end
		if i % 2 == 0 then
			table.insert(names, "Spark")
			table.insert(names, "Soot")
		end
		local phase = i
		feed(s, width(s + 0.03), names, T.fire + T.rush * s, T.stop + T.rush * s, function(t, f)
			local whip = Vector3.new(math.noise(t * 5 - f.s * 9, phase, 1), math.noise(t * 4.6 - f.s * 9, phase, 7), 0)
			return CFrame.lookAt(middle(f.s), middle(f.s + 0.05)) * CFrame.new(whip * f.w * 0.42)
		end)
	end
	for i = 1, o.soft do -- the soft flame: slow, wide, drifting up at its end
		local s = (i - 1) / (o.soft - 1) * 0.8
		local w = 1.1 + 4.2 * s ^ 0.9
		local phase = i + 40
		feed(
			s,
			w,
			i > 1 and { "Soft", "Wisp", "Haze" } or { "Soft", "Wisp" },
			T.brace + 0.5 * s,
			T.stop + 0.25 + 0.3 * s,
			function(t, f)
				local open = 0.45 + 0.35 * ease(span(t, T.brace, T.gather + 0.4)) + 0.35 * ease(span(t, T.fire, T.fire + 0.2))
				local sway = Vector3.new(math.noise(t * 1.7 - f.s * 3, phase, 1), math.noise(t * 1.5 - f.s * 3, phase, 7), 0)
				local back = heel() - dir * o.softReach * open * f.s + Vector3.new(0, 7 * f.s ^ 2, 0)
				return CFrame.lookAt(back, back - dir) * CFrame.new(sway * f.w * 0.8)
			end
		)
	end

	-- the white-hot middle and the glow round it
	local first, last = spot(), spot()
	local beams = {}
	for _, name in { "Core", "Sheath" } do
		local b = script.Kit[name]:Clone()
		b.Attachment0, b.Attachment1, b.Enabled, b.Parent = first, last, false, anchor
		beams[name] = b
	end

	-- ===== what burns afterwards =====
	local fires = {}
	local function light(at, size, when, till)
		local hit = ground(at + Vector3.new(0, 8, 0), 34)
		if not hit then
			return
		end
		local a = spot()
		a.Position = hit.Position + Vector3.new(0, size * 0.72, 0)
		local list = {}
		for _, name in { "Lick", "Ember", "Smoulder" } do
			if name == "Lick" or rng:NextNumber() < 0.4 then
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
	local trench, near, far, head, tail
	if floor then
		local side = frame.RightVector
		for i = 1, o.track do
			local s = 0.08 + 0.9 * (i - rng:NextNumber()) / o.track
			light(
				middle(s) + side * rng:NextNumber(-0.8, 0.8) * width(s),
				rng:NextNumber(2.4, 5.6),
				T.fire + T.rush * s + rng:NextNumber(0.3, 1.2),
				T.fade - rng:NextNumber(0, 1.8)
			)
		end
		for i = 1, o.ring do
			local a, r = i * 2.4, o.reach * math.sqrt(rng:NextNumber(0.05, 1))
			light(
				under * Vector3.new(math.cos(a) * r, 1, math.sin(a) * r),
				rng:NextNumber(4.5, 9.5) * (1.2 - 0.5 * r / o.reach),
				T.swell + 0.1 + 0.5 * r / o.reach,
				T.fade + rng:NextNumber(-0.8, 0.8)
			)
		end
		local a, b = ground(middle(0.05) + Vector3.new(0, 4, 0), 30), ground(middle(0.97) + Vector3.new(0, 4, 0), 40)
		if a then
			head = a.Position + Vector3.new(0, 0.14, 0)
			tail = (b and math.abs(b.Position.Y - floor.Position.Y) < 1 and b.Position or floor.Position)
				+ Vector3.new(0, 0.14, 0)
			local forward = (tail - head).Unit
			near, far = spot(), spot()
			near.CFrame = CFrame.fromMatrix(head, forward, forward:Cross(Vector3.yAxis).Unit)
			far.CFrame = near.CFrame
			trench = script.Kit.Trench:Clone()
			trench.Attachment0, trench.Attachment1, trench.Enabled, trench.Parent = near, far, false, anchor
		end
	end
	folder.Parent = workspace
	local real = script.Parent:FindFirstChild("FireReal") -- optional: light, shadows and cooling
	if real and floor then
		require(real).attach(handle, { fires = fires, key = endLamp, track = trench, stop = T.stop, cold = T.length - 0.6 })
	end

	local function switch(item, on, burstName, count)
		if on ~= item.lit then
			item.lit = on
			for _, e in item.list do
				e.Enabled = on
				if on and e.Name == burstName then
					e:Emit(count)
				end
			end
		end
	end
	local grown = 1
	local function step(t)
		local hand, back = palm(), heel()
		if t < T.fire then
			from = hand
		end
		local aim = CFrame.lookAt(hand, hand + dir)
		for _, a in palms do
			a.WorldCFrame = aim
		end
		for _, a in heels do
			a.WorldCFrame = CFrame.lookAt(back, back - dir)
		end
		if pull then
			pull.CFrame = aim * CFrame.new(0, 0, -0.6)
		end

		local size = 1
			+ (o.swell - 1) * ease(span(t, T.swell - 0.08, T.swell + 0.14)) * (1 - 0.6 * ease(span(t, T.stop - 0.7, T.stop)))
		if math.abs(size - grown) > 0.04 then
			grown = size
			for _, f in feeds do
				for _, e in f.list do
					sized(e, f.w * (f.on < T.fire and 1 + (size - 1) * 0.4 or size))
				end
			end
		end
		for _, f in feeds do
			f.at.WorldCFrame = f.place(t, f)
			local hush = t > T.quiet and t < T.fire and f.on < T.quiet -- the soft flame draws in before the shot
			switch(f, t >= f.on and t < f.off and not hush, "Hard", 3)
		end

		-- the straight middle: races out, breathes, thins away
		local out, gone = span(t, T.fire, T.fire + T.rush), ease(span(t, T.stop, T.stop + 0.35))
		local on = out > 0 and gone < 1
		first.WorldPosition = middle(0.004)
		last.WorldPosition = middle(math.max(out, 0.02))
		local breath = (1 + 0.16 * math.noise(t * 14, 3)) * grown * (1 - gone)
		for _, b in beams do
			b.Enabled = on
			b.Width0 = b:GetAttribute("Near") * breath
			b.Width1 = b:GetAttribute("Far") * breath
		end

		local flicker = 0.88 + 0.4 * math.noise(t * 12, 2)
		local lit = ease(span(t, T.light, T.light + 0.3))
		local hush = 1 - 0.8 * ease(span(t, T.quiet, T.quiet + 0.1)) * (1 - span(t, T.fire, T.fire + 0.03))
		local shot = span(t, T.fire, T.fire + 0.06) * (1 - ease(span(t, T.stop, T.stop + 0.6)))
		palmSpot.WorldPosition, heelSpot.WorldPosition =
			hand + dir * 1.5 + Vector3.new(0, 0.6, 0), back - dir * 3 + Vector3.new(0, 1, 0)
		palmLamp.Brightness = (0.35 * lit * (1 - shot) + 0.5 * ease(span(t, T.gather, T.quiet)) * (1 - shot) + shot)
			* (1 - ease(span(t, T.stop, T.stop + 1)))
			* o.glow
			* flicker
			* hush
		heelLamp.Brightness = (0.2 * lit + 0.45 * ease(span(t, T.brace, T.brace + 0.5)))
			* (1 - ease(span(t, T.stop, T.stop + 1)))
			* o.glow
			* flicker
			* hush
		midSpot.WorldPosition, endSpot.WorldPosition =
			middle(at0 * 0.5) + Vector3.new(0, 4, 0), middle(at0) + Vector3.new(0, 8, 0)
		midLamp.Brightness = shot * o.glow * flicker * grown
		local burning = ease(span(t, T.fire + T.rush * at0, T.fire + T.rush)) * (1 - ease(span(t, T.stop, T.fade)))
		endLamp.Brightness = burning * o.glow * (0.85 + 0.45 * math.noise(t * 9, 6)) * grown

		for _, f in fires do
			switch(f, t >= f.on and t < f.off, "Lick", 1)
		end
		if trench then
			local k = span(t, T.fire + 0.04, T.fire + T.rush)
			trench.Enabled = k > 0.01 and t < T.length
			far.CFrame = near.CFrame.Rotation + head:Lerp(tail, math.max(k, 0.01))
			trench.Width1 = trench.Width0 + (trench:GetAttribute("Wide") - trench.Width0) * k
			local clear = ease(span(t, T.fade - 0.6, T.length - 0.3))
			trench.Transparency = real and require(real).soft(clear) or NumberSequence.new(clear)
		end
	end
	step(0)
	handle:onStep(step)
	local done = false
	handle:onDone(function()
		if not done then
			done = true
			folder:Destroy()
		end
	end)
	if o.debris then
		local debris = table.clone(o.debris)
		debris.slabs = floor and debris.slabs or 0
		require(script.Parent.EpicDebris).attach(handle, under, debris)
	end
end

return Flare
