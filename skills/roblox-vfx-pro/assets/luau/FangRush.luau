-- ModuleScript: ReplicatedStorage.VFX.FangRush
-- Close combat, all brush strokes. A look; then the caster is there and ten blows land in little more than a second. The last one throws
-- the target away through a tunnel of light, the caster is above it before it falls, turns twice in the air and drives it back into the
-- ground where it stood. Client only, on the effect's clock.
--
--   FangRush.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame (in front of the target) })
-- In the effect template: Hand* ride the hand that strikes, Body* the caster, Prey* the target, Hit<n>* lie where blow n lands,
-- Go* where it is thrown away, Air* at the top, G_* on the ground, Lens* hang in front of the camera.
-- The figure nearest to the target is the one that is thrown; the others are left to DummyHit.
local ContentProvider, RunService = game:GetService("ContentProvider"), game:GetService("RunService")
local Fang = {}

Fang.T = {
	dash = 1.0,
	hits = { 1.45, 1.63, 1.79, 1.94, 2.08, 2.21, 2.34, 2.46, 2.58, 2.70 },
	go = 2.95, -- the blow that throws it away
	mid = 3.52, -- caught up with it in the tunnel
	whip = 3.92, -- the picture is wiped; behind it the caster is suddenly above
	spin = 4.02,
	kick = 4.72,
	ground = 4.86,
	calm = 5.5, -- the world comes back
	rise = 7.45, -- the figure stands up again
	length = 8.7,
}
Fang.REACH = 3.4 -- from the caster to the target while striking
Fang.FAR, Fang.HIGH = 38, 19 -- where the flight ends: this far on and this high
Fang.WEAVE = "rbxassetid://139836815705867"
local T = Fang.T
local TAU, UP = math.pi * 2, Vector3.yAxis
local LEVEL = Vector3.new(1, 0, 1)
local FAR = CFrame.new(0, -5000, 0)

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
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end
local function phone()
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).light()
end

-- every picture is drawn once, too small to notice, so that nothing shows up late in the first cast
function Fang.preload()
	local list, seen = { Fang.WEAVE }, {}
	for _, d in script.Parent.Fangrush:GetDescendants() do
		if d:IsA("ParticleEmitter") and not seen[d.Texture] then
			seen[d.Texture] = d
			table.insert(list, d.Texture)
		end
	end
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck = Instance.new("Part")
	speck.Name, speck.Size, speck.Transparency, speck.Anchored = "FangWarmUp", Vector3.one * 0.05, 1, true
	speck.CanCollide, speck.CanTouch, speck.CanQuery, speck.CastShadow = false, false, false, false
	for _, source in seen do
		local e = source:Clone()
		e.Size, e.Transparency = NumberSequence.new(0.05), NumberSequence.new(0.97)
		e.Speed, e.Acceleration, e.LockedToPart, e.ZOffset = NumberRange.new(0), Vector3.zero, true, 0
		e.Rate, e.Lifetime, e.Enabled, e.Parent = 10, NumberRange.new(0.5), true, speck
	end
	local a, b, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
	b.Position = Vector3.new(0.05, 0, 0)
	beam.Attachment0, beam.Attachment1, beam.Texture, beam.FaceCamera = a, b, Fang.WEAVE, true
	beam.Width0, beam.Width1, beam.Transparency = 0.05, 0.05, NumberSequence.new(0.97)
	a.Parent, b.Parent, beam.Parent = speck, speck, speck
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

function Fang.attach(handle, frame, options, cast)
	options, cast = options or {}, cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -40)
	local flat = (target - frame.Position) * LEVEL
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local forward, right = ahead.LookVector, ahead.RightVector
	local light = phone()

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local standing = {} -- the floor is meant, not somebody's head
	for _, h in workspace:QueryDescendants("Humanoid") do
		table.insert(standing, h.Parent)
	end
	params.FilterDescendantsInstances = standing
	local floor = workspace:Raycast(target + UP, Vector3.new(0, -16, 0), params)
	local under = floor and floor.Position or target - Vector3.new(0, 3.2, 0)
	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local to = cast.finish or from + forward * math.max(flat.Magnitude - Fang.REACH, 0)

	local folder = Instance.new("Folder")
	folder.Name = "FangRush"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot(at)
		local a = Instance.new("Attachment")
		a.Position, a.Parent = at or Vector3.zero, anchor
		return a
	end

	-- ===== the one who is thrown =====
	local prey, best
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not model:GetAttribute("Sliced") then
			local box = model:GetBoundingBox()
			local off = ((box.Position - under) * LEVEL).Magnitude
			if off < 9 and math.abs(box.Y - under.Y) < 12 and (not best or off < best) then
				best, prey = off, { model = model, home = box, bits = {}, real = {} }
			end
		end
	end
	local home = prey and prey.home or ahead + under + UP * 2.9
	local parts, places = {}, {}
	if prey then
		prey.model:SetAttribute("Sliced", true) -- taken: DummyHit leaves it alone
		for _, d in prey.model:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				local p = d:Clone()
				p:ClearAllChildren()
				p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, true
				p.LocalTransparencyModifier, p.CFrame, p.Parent = 0, FAR, folder
				table.insert(parts, p)
				table.insert(places, FAR)
				table.insert(prey.real, d)
				local side, what = d.Name:match("^([LR])(%u%l+)$")
				local limb = side and (("Arm Elbow Fore Hand"):find(what, 1, true) and "Shoulder" or ("Thigh Knee Shin Foot"):find(what, 1, true) and "Hip")
				local joint = limb and prey.model:FindFirstChild(side .. limb)
				table.insert(prey.bits, {
					i = #parts,
					rest = home:ToObjectSpace(d.CFrame),
					joint = joint and home:PointToObjectSpace(joint.Position), -- the limb swings round this
					arm = limb == "Shoulder",
					sign = side == "L" and -1 or 1,
				})
			end
		end
	end

	-- the path of the target: struck, thrown, hanging, driven down
	local start = Vector3.new(home.X, home.Y, home.Z)
	local LIFT, PUSH = 9, 3.2 -- the first blow already lifts both off the floor: nothing cuts the strokes off there
	local thrownFrom = start + forward * PUSH + UP * LIFT
	local top = start + forward * Fang.FAR + UP * Fang.HIGH
	local lying = Vector3.new(start.X, under.Y + 0.75, start.Z)
	local swingAxis = UP:Cross(forward) -- a positive turn throws the head away from the caster
	local function jolt(t) -- how fresh the last blow is, and which one it was
		local fresh, which = 0, 0
		for i, at in T.hits do
			if t >= at then
				fresh, which = math.exp(-(t - at) * 13), i
			end
		end
		return fresh, which
	end
	local function preyAt(t) -- position, turn round swingAxis, how far the limbs trail behind
		if t < T.hits[1] then
			return start, 0, 0
		elseif t < T.go then
			local fresh, which = jolt(t)
			local k = out(span(t, T.hits[1], T.hits[4]), 2.2)
			local shove = PUSH * (which - fresh) / #T.hits
			local side = which % 2 == 0 and 1 or -1
			return start + forward * (shove + 0.5 * fresh) + UP * (LIFT * k + 0.25 * fresh) + right * side * 0.22 * fresh, 0.22 + 0.4 * fresh * (which % 3 == 0 and -0.5 or 1), 0.5 + 0.9 * fresh
		elseif t < T.kick then
			local x = span(t, T.go, T.whip + 0.35)
			local k = out(x, 1.9)
			local at = thrownFrom:Lerp(top, k) + UP * 3 * math.sin(math.pi * k)
			return at - UP * 1.2 * span(t, T.whip + 0.35, T.kick) ^ 2, 1.25 + 0.35 * math.sin(t * 5) + 1.2 * ease(span(t, T.whip, T.kick)), 1.5
		elseif t < T.ground then
			local k = span(t, T.kick, T.ground) ^ 1.25
			return (top - UP * 1.2):Lerp(lying, k), 2.8 - 1.23 * k, -1.2
		end
		local age = t - T.ground
		local hop = 2.0 * math.max(1 - ((age - 0.26) / 0.26) ^ 2, 0) + (age > 0.52 and 0.5 * math.max(1 - ((age - 0.67) / 0.15) ^ 2, 0) or 0)
		return lying + UP * hop, math.pi / 2 + 0.25 * math.sin(math.min(age, 0.52) / 0.52 * math.pi), 0.9 * math.exp(-age * 2.5) - 0.25
	end
	local shown
	local function movePrey(t)
		if not prey then
			return
		end
		local on = t >= T.hits[1] - 0.05 and t < T.rise + 1.1
		if on ~= shown then
			shown = on
			for _, d in prey.real do
				d.LocalTransparencyModifier = on and 1 or 0
			end
		end
		if on then
			local at, turn, trail = preyAt(t)
			local up = ease(span(t, T.rise, T.rise + 0.8))
			local body = CFrame.new(at) * CFrame.fromAxisAngle(swingAxis, turn) * home.Rotation
			body = body:Lerp(home, up) + UP * 1.6 * math.sin(math.pi * up)
			trail *= 1 - up
			local axis = home:VectorToObjectSpace(swingAxis)
			for _, b in prey.bits do
				local rest = b.rest
				if b.joint then
					local a = -trail * (b.arm and 1.15 or 0.6) + 0.22 * b.sign * trail
					rest = CFrame.new(b.joint) * CFrame.fromAxisAngle(axis, a) * CFrame.new(-b.joint) * rest
				end
				places[b.i] = body * rest
			end
		else
			for _, b in prey.bits do
				places[b.i] = FAR
			end
		end
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
	end

	-- ===== the caster =====
	local stand = to.Position.Y - under.Y -- height of the root above the floor
	local path = (top - thrownFrom).Unit
	local function rootAt(t)
		if t < T.dash then
			return from
		elseif t < T.hits[1] then
			return from:Lerp(to, span(t, T.dash, T.hits[1] - 0.06) ^ 1.6)
		elseif t < T.go + 0.12 then
			local at = preyAt(t)
			local k = ease(span(t, T.hits[1], T.hits[2]))
			return ahead * CFrame.Angles(-0.16 * k, 0, 0) + (to.Position + forward * ((at - start) * LEVEL).Magnitude * 0.96 + UP * (at.Y - start.Y - 0.5 * k))
		elseif t < T.whip then -- after it, closing in
			local at = preyAt(t)
			local gap = 11 - 7.4 * ease(span(t, T.go + 0.12, T.mid)) + 2.5 * ease(span(t, T.mid + 0.1, T.whip))
			return CFrame.lookAt(Vector3.zero, path) * CFrame.Angles(-0.45, 0, 0) + (at - path * gap + UP * 0.3)
		elseif t < T.kick then
			local at = preyAt(t)
			local turn = -2 * TAU * ease(span(t, T.spin, T.kick - 0.12))
			local over = at - forward * (2.0 - 1.2 * span(t, T.whip, T.kick)) + UP * (7.4 - 3.6 * ease(span(t, T.kick - 0.16, T.kick)))
			return ahead * CFrame.Angles(turn - 0.9 * ease(span(t, T.kick - 0.2, T.kick)), 0, 0) + over
		elseif t < T.ground then
			local at = preyAt(t)
			return ahead * CFrame.Angles(-1.0, 0, 0) + (at - forward * 0.8 + UP * 3.6)
		end
		-- off the target in a small arc and down in front of it
		local k = span(t, T.ground + 0.06, T.ground + 0.5)
		local a = ahead * CFrame.Angles(-1.0 * (1 - ease(k)), 0, 0) + (lying - forward * 0.8 + UP * 3.6)
		return a:Lerp(to, k) + UP * 3.4 * math.sin(math.pi * k)
	end
	local strike = "Right"
	if root then
		require(script.Parent.CasterPose).attach(handle, character, function(t, b)
			local arm, c = b.arm, b.shoulder
			local function at(x, y, z)
				return c + Vector3.new(x, y, z) * arm
			end
			local ready = ease(span(t, 0.35, T.dash - 0.05))
			local run = ease(span(t, T.dash - 0.02, T.dash + 0.08)) * (1 - span(t, T.hits[1] - 0.05, T.hits[1]))
			local fight = ease(span(t, T.hits[1] - 0.06, T.hits[1])) * (1 - ease(span(t, T.go + 0.12, T.go + 0.3)))
			local fly = ease(span(t, T.go + 0.12, T.go + 0.3)) * (1 - ease(span(t, T.whip - 0.05, T.whip)))
			local curl = ease(span(t, T.whip, T.whip + 0.08)) * (1 - ease(span(t, T.kick - 0.2, T.kick - 0.06)))
			local down = ease(span(t, T.kick - 0.2, T.kick - 0.02)) * (1 - ease(span(t, T.ground + 0.1, T.ground + 0.4)))
			local land = ease(span(t, T.ground + 0.3, T.ground + 0.5)) * (1 - ease(span(t, T.calm + 0.35, T.calm + 1.0)))
			-- blows: one hand out, the other already drawn back
			local fresh, which = 0, 1
			local nextIn = 1
			for i, when in T.hits do
				if t >= when - 0.05 then
					fresh, which = math.exp(-math.max(t - when, 0) * 9), i
				end
			end
			local wind = ease(span(t, T.hits[#T.hits] + 0.08, T.go - 0.06))
			local last = ease(span(t, T.go - 0.05, T.go))
			local lead = which % 2 == 1
			strike = (t >= T.hits[#T.hits] + 0.08 or lead or t < T.hits[1]) and "Right" or "Left"
			local reach = 0.35 + 0.63 * fresh
			local high = ({ 0.05, -0.2, 0.22, -0.32, 0.1, -0.1, 0.25, -0.25, 0, 0.15 })[which] or 0
			local R, Lh
			if lead then
				R, Lh = at(0.02, high, -reach), at(-0.35, -0.25, 0.35 - 0.3 * (1 - fresh))
			else
				R, Lh = at(0.35, -0.25, 0.35 - 0.3 * (1 - fresh)), at(-0.02, high, -reach)
			end
			R = R:Lerp(at(0.55, -0.15, 0.62), wind):Lerp(at(-0.05, 0.02, -1.0), last)
			Lh = Lh:Lerp(at(-0.25, -0.1, -0.55), wind):Lerp(at(-0.5, -0.45, 0.5), last)
			local twist = (lead and 0.5 or -0.5) * fresh
			twist = twist + (-0.95 - twist) * wind
			twist = twist + (0.75 - twist) * last
			local restR, restL = at(0.5, -0.85, -0.1), at(-0.5, -0.85, -0.1)
			local function blend(rest, coil, fist, back, tuck, thrust, low)
				return rest:Lerp(coil, ready):Lerp(back, run):Lerp(fist, fight):Lerp(back, fly):Lerp(tuck, curl):Lerp(thrust, down):Lerp(low, land)
			end
			local right = blend(restR, at(0.42, -0.62, 0.42), R, at(0.45, -0.35, 0.75), at(0.25, -0.55, -0.45), at(0.05, -0.35, -0.95), at(0.35, -0.95, -0.35))
			right = right:Lerp(at(-0.05, 0, -1), ease(span(t, T.mid - 0.12, T.mid)) * (1 - ease(span(t, T.mid + 0.12, T.mid + 0.3))))
			local left = blend(restL, at(-0.25, -0.35, -0.55), Lh, at(-0.45, -0.4, 0.75), at(-0.25, -0.55, -0.45), at(-0.75, 0.25, 0.35), at(-0.8, -0.2, 0.45))
			return {
				weight = ease(t / 0.35) * (1 - ease(span(t, T.length - 1.2, T.length - 0.5))),
				drop = b.leg * (0.26 * ready * (1 - run) + 0.12 * run + 0.22 * fight + 0.12 * fly + 0.5 * curl + 0.05 * down + 0.45 * land),
				twist = twist * fight - 0.7 * ready * (1 - span(t, T.dash, T.dash + 0.1)) + 0.45 * down,
				lean = 0.3 * ready * (1 - run) + 0.75 * run + (0.3 + 0.12 * fresh) * fight + 0.5 * fly + 0.95 * curl + 0.3 * down + 0.5 * land,
				stance = b.leg * (0.3 + 0.35 * ready + 0.25 * run + 0.3 * fight - 0.3 * curl + 0.25 * down + 0.15 * land),
				hands = right,
				right = right,
				left = left,
				gap = 0.2,
				palms = 0,
			}
		end)
	end

	-- ===== the tunnel: strips of woven light round the path =====
	local walls = {}
	local WIDE = 15
	local n = few(8, 6)
	for i = 1, n do
		local turn = (i - 0.5) / n * TAU
		local out_ = CFrame.fromAxisAngle(path, turn):VectorToWorldSpace(right)
		local a, b, beam = spot(), spot(), Instance.new("Beam")
		local far = WIDE * (i % 2 == 0 and 1 or 1.12)
		a.CFrame = CFrame.fromMatrix(thrownFrom - path * 26 + out_ * far, path, path:Cross(out_))
		b.CFrame = CFrame.fromMatrix(top + path * 34 + out_ * far, path, path:Cross(out_))
		beam.Attachment0, beam.Attachment1, beam.Texture = a, b, Fang.WEAVE
		beam.TextureMode, beam.TextureLength, beam.TextureSpeed = Enum.TextureMode.Wrap, 34, 0
		beam.Width0, beam.Width1, beam.Segments, beam.FaceCamera = far * 1.45, far * 1.45, 4, false
		beam.LightEmission, beam.LightInfluence, beam.Brightness, beam.Enabled = 1, 0, i % 2 == 0 and 0.7 or 0.4, false
		beam.Parent = anchor
		walls[i] = { beam = beam, shift = i * 0.37, speed = 2.6 + 0.5 * (i % 3) }
	end
	local wasOn
	local function tunnel(t)
		local on = t > T.go + 0.08 and t < T.whip + 0.12
		if on or wasOn then
			local veil = 1 - ease(span(t, T.go + 0.1, T.go + 0.28)) * (1 - ease(span(t, T.whip - 0.02, T.whip + 0.1)))
			for _, w in walls do
				w.beam.Enabled = on
				w.beam.Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1),
					NumberSequenceKeypoint.new(0.16, 0.1 + 0.9 * veil),
					NumberSequenceKeypoint.new(0.84, 0.1 + 0.9 * veil),
					NumberSequenceKeypoint.new(1, 1),
				})
				w.beam:SetTextureOffset((w.shift - (t - T.go) * w.speed) % 1)
			end
		end
		wasOn = on
	end

	-- ===== shells of air round the slam =====
	local shells = {}
	for i, o in { { 0, 15, 0.7 }, { 0.09, 24, 0.95 }, { 0.2, 33, 1.25 } } do
		if light and i == 2 then
			continue
		end
		-- the fine globe of StarBomb if it is there: a big Part ball shows its corners
		local globe = script.Parent:FindFirstChild("StarBomb")
		globe = globe and globe:FindFirstChild("Globe", true)
		local p = globe and globe:Clone() or Instance.new("Part")
		p:ClearAllChildren()
		if globe then
			p.TextureID = ""
		else
			p.Shape = Enum.PartType.Ball
		end
		p.Material, p.Color = Enum.Material.ForceField, Color3.fromHex("BFE8FF")
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Transparency, p.Size, p.CFrame, p.Parent = 1, Vector3.one, FAR, folder
		table.insert(shells, { part = p, start = T.ground + 0.02 + o[1], size = o[2], time = o[3] })
	end
	local function openShells(t)
		for _, s in shells do
			local age = t - s.start
			local on = age > 0 and age < s.time
			if on then
				local d = s.size * out(age / s.time, 4)
				s.part.Size, s.part.CFrame = Vector3.one * math.max(d, 0.1), CFrame.new(under)
				s.part.Transparency = 0.1 + 0.9 * ease(age / s.time)
			elseif s.on then
				s.part.CFrame, s.part.Transparency = FAR, 1
			end
			s.on = on
		end
	end

	-- ===== light =====
	local function lamp(range, color)
		local a, l = spot(), Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = Color3.fromHex(color), range, 0, false, a
		return l, a
	end
	local pink, pinkAt = lamp(13, "FF7FD8")
	local blue, blueAt = lamp(26, "7FD8FF")
	local base, baseAt = lamp(48, "9FDFFF")
	base.Shadows = not light
	baseAt.WorldPosition = under + UP * 5

	-- ===== template pieces =====
	local hands, bodies, preys, lens, been = {}, {}, {}, {}, {}
	for _, model in handle do -- some players list the model twice; placing its attachments twice would double the offset
		if typeof(model) == "Instance" and model:IsA("Model") and not been[model] then
			been[model] = true
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					local hit = tonumber(d.Name:match("^Hit(%d+)"))
					local entry = { a = d, rest = d.CFrame }
					if d.Name:match("^Hand") then
						table.insert(hands, entry)
					elseif d.Name:match("^Body") then
						table.insert(bodies, entry)
					elseif d.Name:match("^Prey") then
						table.insert(preys, entry)
					elseif d.Name:match("^Lens") then
						table.insert(lens, entry)
					elseif d.Name:match("^Start") then
						d.WorldCFrame = (ahead + from.Position) * d.CFrame
					elseif hit then
						d.WorldCFrame = (ahead + preyAt(T.hits[hit]) - forward * 0.7) * d.CFrame
					elseif d.Name:match("^Go") then
						d.WorldCFrame = (ahead + thrownFrom) * d.CFrame
					elseif d.Name:match("^Mid") then
						d.WorldCFrame = (ahead + preyAt(T.mid)) * d.CFrame
					elseif d.Name:match("^Air") then
						d.WorldCFrame = (ahead + preyAt(T.kick - 0.01)) * d.CFrame
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + under) * d.CFrame
						if not floor then
							for _, e in d:GetChildren() do
								e.Transparency = NumberSequence.new(1)
							end
						end
					end
				end
			end
		end
	end

	folder.Parent = workspace
	local eye = workspace.CurrentCamera
	local settled = false
	local function step(t)
		local here = rootAt(t)
		if root and not settled and t >= T.dash then
			settled = t > T.ground + 0.6
			root.CFrame = settled and to or here
		end
		movePrey(t)
		tunnel(t)
		openShells(t)
		local fist = character and character:FindFirstChild(strike .. "Hand")
		local grip = ahead + (fist and fist.Position or (here * CFrame.new(0, 1, -1.6)).Position)
		for _, e in hands do
			e.a.WorldCFrame = grip * e.rest
		end
		for _, e in bodies do
			e.a.WorldCFrame = (ahead + here.Position) * e.rest
		end
		local at = preyAt(t)
		for _, e in preys do
			e.a.WorldCFrame = (ahead + at) * e.rest
		end
		for _, e in lens do
			e.a.WorldCFrame = eye.CFrame * e.rest
		end
		local fresh = jolt(t)
		local fighting = t < T.go + 0.15 and 1 or 0
		pinkAt.WorldPosition = grip.Position
		pink.Brightness = (0.5 * ease(span(t, 0.5, T.dash)) + 0.6 * fresh) * fighting
		blueAt.WorldPosition = at - forward * 1.5 + right * 2
		local go = t >= T.go and math.exp(-(t - T.go) * 4) or 0
		local tunnelLight = ease(span(t, T.go, T.go + 0.2)) * (1 - span(t, T.whip, T.whip + 0.3))
		blue.Brightness = 0.55 * fresh * fighting + 1.6 * go + 0.8 * tunnelLight + 0.7 * ease(span(t, T.spin, T.spin + 0.1)) * (1 - span(t, T.kick, T.ground))
		local slam = t >= T.ground and math.exp(-(t - T.ground) * 3) or 0
		base.Brightness = 2.2 * slam
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		if prey then
			for _, d in prey.real do
				d.LocalTransparencyModifier = 0
			end
			prey.model:SetAttribute("Sliced", nil)
		end
		folder:Destroy()
	end)
end

return Fang
