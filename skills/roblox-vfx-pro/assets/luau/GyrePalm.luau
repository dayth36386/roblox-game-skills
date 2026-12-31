-- ModuleScript: ReplicatedStorage.VFX.GyrePalm
-- A ball of spinning wind forms in one palm, the caster dashes and drives it into the target, it opens into a storm, the storm stands
-- up as a cyclone, and the ball climbs it and bursts in the sky.
-- Client only, runs on the effect's clock. GyreBuild makes its Kit folder (unit-sized meshes, axis = Y).
--
--   Gyre.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame })
-- finish is where the server leaves the caster after the dash. In the template: attachments Orb* ride the ball, Hit* sit on the target
-- facing the caster, Blast* sit in the middle of the storm, Climb* ride the ball up the cyclone, Top* mark where it bursts, G_* keep their offset from the ground under it; the part Gather rides the ball.
local Gyre = {}

Gyre.T = {
	form = 0.3,
	full = 1.9,
	draw = 2.05,
	dash = 2.3,
	hit = 2.64,
	squeeze = 3.66,
	burst = 3.8,
	rise = 5.1, -- the storm stands up
	loose = 8.2, -- the ball bursts at the top
	length = 10.6,
}
local T = Gyre.T
Gyre.STOP = 4.6 -- how far short of the target the caster ends
Gyre.STORM = 26 -- radius of the storm
Gyre.TOP = 132 -- how high the ball climbs
local BALL, GROUND = 1.35, 3.1 -- radius in the hand, and while it grinds
local TAU = math.pi * 2
local WHITE = Color3.fromHex("DDF6FF")

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end
local function out(x, power) -- fast, then slowing
	return 1 - (1 - math.clamp(x, 0, 1)) ^ (power or 3)
end

function Gyre.radius(t) -- of the ball in the hand
	local grow = BALL * ease(span(t, T.form, T.full)) ^ 0.8 * (1 + 0.05 * math.sin(t * 31))
	grow *= 1 - 0.22 * ease(span(t, T.draw, T.dash)) + 0.22 * span(t, T.dash, T.hit)
	grow += (GROUND - BALL) * out(span(t, T.hit, T.hit + 0.5))
	return grow * (1 - 0.72 * ease(span(t, T.squeeze, T.burst))) -- everything draws in before it opens
end

function Gyre.attach(handle, frame, options, cast)
	options, cast = options or {}, cast or {}
	if not Gyre.loading then
		task.spawn(Gyre.preload)
	end
	local kit = script.Kit
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -40)
	local flat = (target - frame.Position) * Vector3.new(1, 0, 1)
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local forward = ahead.LookVector
	local SPIN = CFrame.Angles(-math.pi / 2, 0, 0) -- turns a kit part's axis (Y) to look forward

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local floor = workspace:Raycast(target + Vector3.new(0, 1, 0), Vector3.new(0, -16, 0), params)
	local under = ahead + (floor and floor.Position or target - Vector3.new(0, 3.2, 0))
	local R = Gyre.STORM
	local middle = target + forward * R * 0.72 + Vector3.new(0, floor and R * 0.42 or 0, 0)
	local base = under.Position + forward * R * 0.72
	local top = base + Vector3.new(0, Gyre.TOP, 0)

	-- the caster
	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local to = cast.finish or from + forward * math.max(flat.Magnitude - Gyre.STOP, 0)
	local landed = false
	local function carry(t)
		if not root or t < T.dash or landed then
			return
		end
		landed = t >= T.hit
		root.CFrame = from:Lerp(to, span(t, T.dash, T.hit) ^ 1.35)
	end
	local pose
	if root then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, body)
			local arm = body.arm
			local pull = ease(span(t, T.draw, T.dash))
			local thrust = out(span(t, T.hit - 0.12, T.hit + 0.04))
			local work = span(t, T.hit, T.hit + 0.1) * (1 - span(t, T.squeeze, T.burst))
			local shake = Vector3.new(math.noise(t * 19, 1), math.noise(t * 19, 5), 0)
				* (0.04 * ease(span(t, 0.4, T.full)) + 0.12 * work)
			local cup = body.shoulder + Vector3.new(0.30, -0.42, -0.80) * arm
			local back = body.shoulder + Vector3.new(0.72, -0.42, 0.34) * arm
			local push = body.shoulder + Vector3.new(0.10, -0.10, -0.99) * arm
			local ball = cup:Lerp(back, pull):Lerp(push, thrust) + shake
			local r = Gyre.radius(t)
			local stir = t * 13
			local palm = Vector3.new(0, -(r * 0.8 + 0.2), 0):Lerp(Vector3.new(0.1, -0.1, 0), math.max(pull * 0.6, thrust))
			local over = cup + Vector3.new(math.cos(stir) * 0.35, r * 0.85 + 0.35, math.sin(stir) * 0.35) -- the other hand winds it up
			local guard = body.shoulder + Vector3.new(-0.55, -0.25, -0.75) * arm
			local trail = body.shoulder + Vector3.new(-0.75, -0.55, 0.5) * arm
			return {
				weight = ease(t / 0.28) * (1 - ease(span(t, T.rise + 0.2, T.rise + 0.9))),
				drop = body.leg * (0.10 + 0.10 * pull + 0.08 * thrust),
				back = 0.10 * pull - 0.42 * thrust,
				twist = -0.35 * (1 - pull) - 0.95 * pull * (1 - thrust) + 0.62 * thrust,
				lean = 0.14 + 0.28 * span(t, T.dash, T.dash + 0.1) + 0.06 * thrust,
				stance = body.leg * (0.32 + 0.20 * pull),
				hands = ball,
				right = ball + palm,
				left = over:Lerp(guard, pull):Lerp(trail, thrust),
				gap = 0.3,
				palms = math.max(0.25 * pull, thrust),
				wrist = 0.9,
			}
		end)
	end
	local function ball(t) -- middle of the ball, world space
		if t >= T.burst then
			return target
		end
		local hold = pose and pose.center() or (from:Lerp(to, span(t, T.dash, T.hit) ^ 1.35)) * Vector3.new(0.6, 0, -1.6)
		return hold + forward * (Gyre.radius(t) + 0.55) * out(span(t, T.hit - 0.12, T.hit + 0.04))
	end

	-- template pieces that move
	local orbs, climbers, swirls, gather = {}, {}, {}, nil
	for _, model in handle do
		if typeof(model) == "Instance" and model:IsA("Model") then
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					if d.Name:match("^Orb") then
						table.insert(orbs, d)
					elseif d.Name:match("^Hit") then
						d.WorldCFrame = CFrame.lookAt(target, target - forward)
					elseif d.Name:match("^Climb") then
						table.insert(climbers, d)
					elseif d.Name:match("^Swirl") then
						table.insert(
							swirls,
							{ at = d, i = d:GetAttribute("Index"), k = d:GetAttribute("K"), wide = d:GetAttribute("Wide") or 1 }
						)
					elseif d.Name:match("^Top") then
						d.WorldCFrame = ahead + top
					elseif d.Name:match("^Blast") then
						d.WorldCFrame = ahead + middle
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + base) * d.CFrame
						if not floor then -- nothing to raise dust from
							for _, e in d:GetChildren() do
								e.Transparency = NumberSequence.new(1)
							end
						end
					end
				elseif d.Name == "Gather" then
					gather = d
				end
			end
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "GyrePalm"
	local parts, cframes, moves = {}, {}, {}
	local FAR = CFrame.new(0, -5000, 0)
	-- move(t) -> world frame, transparency, scale (number or Vector3); nil hides it
	local function add(name, move)
		local core = name == "Core"
		local p = core and Instance.new("Part") or kit[name]:Clone()
		if core then
			p.Shape, p.Material, p.Color, p.Size = Enum.PartType.Ball, Enum.Material.Neon, WHITE, Vector3.one
		end
		local rest = core and Vector3.one * 2 or p:GetAttribute("Rest")
		local center = core and Vector3.zero or p:GetAttribute("Center")
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Transparency = 1
		p.Parent = folder
		local i, shown = #parts + 1, 1
		parts[i], cframes[i] = p, FAR
		moves[i] = function(t)
			local cf, alpha, scale = move(t)
			if not cf or alpha >= 0.99 or not (core or Gyre.ready) then -- a skin that is still loading shows as a white sheet
				if shown ~= 1 then
					shown, p.Transparency, cframes[i] = 1, 1, FAR
				end
				return
			end
			scale = typeof(scale) == "Vector3" and scale or Vector3.one * scale
			local size = (rest * scale):Max(Vector3.one * 0.05)
			if (p.Size - size).Magnitude > 0.003 then
				p.Size = size
			end
			alpha = core and alpha or math.max(alpha, 0.02) -- at exactly 0 the skin's own alpha is ignored
			if alpha ~= shown then
				shown, p.Transparency = alpha, alpha
			end
			cframes[i] = cf * CFrame.new(center * scale)
		end
	end
	local function tumble(t, x, z, rate, phase) -- spins about its own axis while that axis slowly wanders
		return CFrame.Angles(x + 0.35 * math.sin(t * 2.1 + phase), phase, z + 0.35 * math.cos(t * 1.7 + phase))
			* CFrame.Angles(0, t * rate, 0)
	end

	-- ===== the ball: a white heart and shells that turn on different axes =====
	local function shell(name, size, x, z, rate, phase, alpha)
		add(name, function(t)
			local r = Gyre.radius(t)
			if t < T.form or t >= T.burst or r < 0.03 then
				return
			end
			return CFrame.new(ball(t)) * tumble(t, x, z, rate, phase), alpha, r * size
		end)
	end
	shell("Core", 0.22, 0, 0, 0, 0, 0)
	shell("Gale", 0.76, 0.5, 0.3, 17, 0.4, 0.25)
	shell("Thread", 0.92, 1.4, 0.2, 21, 1.9, 0.02)
	shell("Thread", 1.02, -0.4, 1.0, 15, 4.1, 0.02)
	shell("Band", 1.08, 0.5, 0.2, 23, 0.7, 0.02)
	shell("Band", 1.14, 1.8, -0.5, 19, 3.0, 0.05)
	shell("Vane", 1.95, 0.30, 0.15, 18, 2.2, 0.4)

	-- wind drawn along the ground while it forms
	for i, ring in { { size = 24, y = 0.3, rate = 3.2 }, { size = 13, y = 1.0, rate = 5 }, { size = 6, y = 0.6, rate = 8 } } do
		add("Vane", function(t)
			if t > T.dash + 0.25 then
				return
			end
			local up = ease(span(t, 0.05 + 0.25 * (i - 1), 1.5))
			local gone = span(t, T.draw, T.dash + 0.25)
			return frame * CFrame.new(0, ring.y, 0) * CFrame.Angles(0, t * ring.rate + i, 0),
				1 - 0.28 * up * (1 - gone),
				Vector3.new(1, 0.8, 1) * ring.size * (1.35 - 0.35 * up - 0.25 * gone)
		end)
	end

	-- stones: some float in towards the ball, the others are carried round by the cyclone and thrown off at the end
	local rock = script.Parent:FindFirstChild("EpicDebris") and script.Parent.EpicDebris:FindFirstChild("Rock")
	local rng = Random.new(5)
	local function stone(size, move)
		if not rock then
			return
		end
		local p = rock:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Material, p.Color, p.Size, p.CFrame, p.Parent =
			Enum.Material.Basalt, Color3.fromHex("5E6066"), rock.Size * size, FAR, folder
		local i = #parts + 1
		parts[i], cframes[i] = p, FAR
		moves[i] = function(t)
			cframes[i] = move(t) or FAR
		end
	end
	for i = 1, 16 do
		local a, r, high = i * 2.4, rng:NextNumber(6, 17), rng:NextNumber(0.8, 6)
		local size, spin, from_ = rng:NextNumber(0.15, 0.75), rng:NextNumber(-3, 3), rng:NextNumber(0.4, 1.2)
		stone(size, function(t)
			if t < from_ or t > T.dash + 0.8 then
				return
			end
			local up, fall = ease(span(t, from_, from_ + 0.9)), math.max(0, t - T.dash)
			local turn = a + 0.5 * (t - from_) ^ 1.8
			local far = r * (1 - 0.35 * ease(span(t, from_, T.draw))) + 34 * fall
			local y = math.max(high * up + 6 * fall - 40 * fall * fall, -size * 2)
			return frame * CFrame.new(math.cos(turn) * far, y, -math.sin(turn) * far) * CFrame.Angles(t * spin, t * spin * 0.7, a)
		end)
	end
	for _ = 1, 34 do
		local a, wide, size = rng:NextNumber(0, TAU), rng:NextNumber(0.9, 1.35), 0.5 + 3.2 * rng:NextNumber() ^ 2.2
		local start, speed, spin = T.rise - 0.5 + rng:NextNumber(0, 1.2), rng:NextNumber(0.75, 1.25), rng:NextNumber(-2.5, 2.5)
		local high = rng:NextNumber(18, 118)
		local function orbit(t)
			local age = t - start
			local y = high * out(age / 2.6, 2) + 3 * math.sin(t * 1.3 + a)
			local r = (15 + 0.24 * y) * wide * (0.5 + 0.5 * ease(age / 0.8))
			local turn = a + age * 2.5 * speed
			return Vector3.new(math.cos(turn) * r, y, -math.sin(turn) * r)
		end
		local let = T.loose + 0.05 + high / 420
		local spot = orbit(let)
		local throw = (orbit(let + 0.02) - spot) / 0.02 * 0.7 + spot * Vector3.new(0.7, 0, 0.7)
		stone(size, function(t)
			if t < start then
				return
			end
			local after = math.max(0, t - let)
			local p = after == 0 and orbit(t) or spot + throw * after + Vector3.new(0, 14 * after - 48 * after * after, 0)
			if p.Y < -size * 3 then
				return
			end
			return CFrame.new(base + p) * CFrame.Angles(t * spin, t * spin * 0.6, a)
		end)
	end

	-- the dash leaves a tunnel of torn air behind it
	for i = 1, 2 do
		add("Drill", function(t)
			if t < T.dash or t > T.hit + 0.45 then
				return
			end
			local now, gone = ball(math.min(t, T.hit)), span(t, T.hit - 0.05, T.hit + 0.45)
			local tail = from.Position + forward * 1.5
			local long = math.max((now - tail).Magnitude, 0.5)
			local wide = (1.5 + 1.2 * i) * (1 + 0.6 * gone)
			return CFrame.lookAt(now, tail) * SPIN * CFrame.Angles(0, -t * 16 + i * 2, 0),
				0.76 + 0.24 * gone,
				Vector3.new(wide, long, wide)
		end)
	end

	-- ===== it grinds =====
	for i, w in
		{ { size = 7.5, back = 0.4, rate = 18 }, { size = 13, back = 2.2, rate = 11 }, { size = 20, back = 4.5, rate = 7 } }
	do
		add("Vane", function(t)
			if t < T.hit or t >= T.burst then
				return
			end
			local grow = out(span(t, T.hit, T.hit + 0.35)) * (1 - 0.8 * ease(span(t, T.squeeze, T.burst)))
			return (ahead + ball(t) - forward * w.back) * SPIN * CFrame.Angles(0, t * w.rate + i, 0),
				0.46 + 0.16 * i,
				w.size * grow
		end)
	end
	for i = 1, 2 do -- the bore coming out of the far side
		add("Drill", function(t)
			if t < T.hit or t >= T.burst then
				return
			end
			local grow = out(span(t, T.hit, T.hit + 0.4)) * (1 - 0.9 * ease(span(t, T.squeeze, T.burst)))
			local wide = (2.6 + 2.4 * i) * grow
			return (ahead + ball(t)) * SPIN * CFrame.Angles(0, t * (30 - 9 * i), 0),
				0.1 * i,
				Vector3.new(wide, (56 - 14 * i) * grow, wide)
		end)
	end
	if floor then
		add("Carve", function(t)
			if t < T.hit then
				return
			end
			local bite, open = out(span(t, T.hit, T.squeeze)), out(span(t, T.burst, T.burst + 0.35))
			local spot = under.Position + forward * R * 0.72 * open + Vector3.new(0, 0.16, 0)
			return (ahead + spot) * CFrame.Angles(0, 2.2 * bite + 1.5 * open, 0),
				ease(span(t, T.loose + 0.8, T.length - 0.1)),
				11 * bite + (R * 1.8 - 11) * open
		end)
	end

	-- ===== it opens, stands up as a cyclone, and the ball climbs it =====
	local function heart(t) -- middle of the ball from the burst on
		local climb = span(t, T.rise + 0.1, T.loose)
		return middle:Lerp(top, climb * climb * (3 - 2 * climb))
	end
	local function swell(t)
		local age = t - T.burst
		local grow = out(age / 0.3, 4) * (1 + 0.10 * math.exp(-7 * age) * math.sin(age * 22))
		local small = ease(span(t, T.rise, T.rise + 1.1)) -- winds itself back up for the climb
		local held = R * (grow + 0.10 * span(t, T.burst + 0.2, T.rise)) * (1 - 0.62 * small)
		held *= 1 - 0.55 * ease(span(t, T.loose - 0.22, T.loose)) -- the quiet moment before the sky goes
		return held + 62 * out(span(t, T.loose, T.loose + 0.8), 3)
	end
	local function storm(name, size, x, z, rate, phase, alpha, late)
		add(name, function(t)
			if t < T.burst or t > T.loose + 1.3 then
				return
			end
			local gone = ease(span(t, T.loose + 0.3 * late, T.loose + 0.4 + 0.3 * late))
			return CFrame.new(heart(t)) * tumble(t + phase, x, z, rate, phase), alpha + (1 - alpha) * gone, swell(t) * size
		end)
	end
	add("Core", function(t)
		if t < T.burst or t > T.loose + 0.3 then
			return
		end
		local k = 1 - ease(span(t, T.loose, T.loose + 0.3))
		return CFrame.new(heart(t)),
			0.15 + 0.85 * (1 - k),
			math.min(swell(t), R) * (0.20 + 0.14 * span(t, T.rise, T.rise + 1) + 0.012 * math.sin(t * 40))
	end)
	storm("Gale", 0.70, 0.4, 0.2, 6, 0.4, 0.22, 0)
	storm("Gale", 0.97, 1.3, 0.5, 4.5, 2.4, 0.6, 0.05)
	storm("Thread", 1.00, 0.2, 0.9, 7, 1.0, 0.35, 0.2)
	storm("Thread", 1.06, 1.5, 0.1, 5.5, 3.6, 0.5, 0.35)
	storm("Band", 1.12, 0.4, 0.3, 8, 0.7, 0.45, 0.25)
	storm("Band", 1.20, 1.9, -0.4, 6, 4.0, 0.6, 0.4)
	storm("Vane", 1.75, 0.22, 0.10, 5, 2.2, 0.68, 0.3)
	storm("Vane", 1.40, 1.25, 0.5, 7, 5.0, 0.8, 0.15)
	for i = 1, 3 do -- and drives on past the target
		add("Drill", function(t)
			if t < T.burst or t > T.burst + 1.7 then
				return
			end
			local age = t - T.burst
			local long = 130 * out(age / 0.6, 3)
			local wide = R * (0.20 + 0.24 * i) * (0.6 + 0.4 * out(age / 0.3)) * (1 + 0.25 * age)
			return (ahead + target - forward) * SPIN * CFrame.Angles(0, t * (15 - 3 * i), 0),
				0.35 + 0.10 * i + ease(span(age, 0.4, 1.5)),
				Vector3.new(wide, long, wide)
		end)
	end

	local function spine(y, t) -- the line it stands on; the foot stays put, the middle whips about
		local k = y / Gyre.TOP
		return Vector3.new(math.sin(t * 1.7 - k * 4.2), 0, math.cos(t * 1.3 - k * 3.6))
			* 9
			* math.sin(math.pi * math.clamp(k, 0, 1)) ^ 0.8
	end

	-- what the eye reads as wind is the dust in it: these run round and leave their puffs hanging in the air behind them, first over the
	-- storm, then up the cyclone
	local function swirl(w, t)
		local k, stand = w.k, ease(span(t, T.rise - 0.4, T.rise + 0.9))
		if k > 1 then -- the cloud it hangs from
			local a = w.i * 2.4 + t * (1.5 - 0.35 * k)
			local r = 18 + 26 * k
			return top + Vector3.new(math.cos(a) * r, 5 * k + 5 * math.noise(t * 0.5, w.i * 5.3), -math.sin(a) * r)
		end
		local turn = w.i * 2.4 + t * (6 - 2.6 * k)
		local lat = (k * 1.5 - 0.55) * 1.05
		local ballR, ballY =
			R * w.wide * math.cos(lat) * out(span(t, T.burst, T.burst + 0.3), 3), middle.Y - base.Y + R * math.sin(lat)
		local y = ballY + (3 + k * (Gyre.TOP - 6) - ballY) * stand
		local r = ballR + ((9 + 33 * k ^ 1.6) * w.wide * (1 + 0.14 * math.noise(t * 1.3, w.i * 3.1)) - ballR) * stand
		return base
			+ spine(y, t) * stand
			+ Vector3.new(math.cos(turn) * r, y + 3 * math.noise(t * 1.1, w.i * 7.7), -math.sin(turn) * r)
	end

	-- the cyclone: short pieces of funnel stacked along a bending line, narrow at the foot and wide under the sky
	local STEP, PIECES = 21, 7
	for layer, w in { { wide = 0.62, rate = 10, alpha = 0.1 }, { wide = 1.42, rate = 5.5, alpha = 0.32 } } do
		for i = 1, PIECES do
			add("Drill", function(t)
				local low = (i - 1) * STEP
				local wait = T.rise - 0.4 + 0.09 * i + 0.08 * layer
				if t < wait or t > T.loose + 1.8 then
					return
				end
				local up = ease(span(t, wait, wait + 0.55))
				local let = T.loose + 0.06 * (PIECES - i) + 0.08 * layer -- comes apart from the top down
				local gone = ease(span(t, let, let + 0.9))
				local k = (low + STEP * 0.5) / Gyre.TOP
				local wide = (9 + 36 * k ^ 1.7) * w.wide * (0.3 + 0.7 * up) * (1 + 0.06 * math.sin(t * 6 - i * 0.9) + 1.1 * gone)
				local foot, head = base + spine(low, t), base + spine(low + STEP, t) + Vector3.new(0, STEP, 0)
				return CFrame.lookAt(foot + Vector3.new(0, low - 3, 0), head + Vector3.new(0, low, 0), Vector3.xAxis)
					* SPIN
					* CFrame.Angles(0, t * w.rate * (1.25 - 0.5 * k) + i * 1.7 + layer, 0),
					w.alpha + (1 - w.alpha) * math.max(gone, 1 - up),
					Vector3.new(wide, STEP * 2.1, wide)
			end)
		end
	end
	local lamp = Instance.new("PointLight")
	lamp.Color, lamp.Shadows, lamp.Brightness = Color3.fromHex("5AB4FF"), false, 0
	local seat = Instance.new("Part")
	seat.Anchored, seat.CanCollide, seat.CanTouch, seat.CanQuery, seat.Transparency, seat.Size =
		true, false, false, false, 1, Vector3.one
	seat.Parent, lamp.Parent = folder, seat

	folder.Parent = workspace
	local gone = false
	local function step(t)
		if gone then
			return
		end
		carry(t)
		local at = ball(t)
		for _, a in orbs do
			a.WorldCFrame = ahead + at
		end
		for _, a in climbers do
			a.WorldCFrame = CFrame.new(t >= T.burst and heart(t) or target)
		end
		if t >= T.burst - 0.1 and t < T.length then
			for _, w in swirls do
				w.at.WorldPosition = swirl(w, t)
			end
		end
		if gather then
			gather.CFrame = CFrame.new(at)
		end
		for _, move in moves do
			move(t)
		end
		local flicker = 0.85 + 0.3 * math.noise(t * 17, 3)
		local open = t >= T.burst
		seat.CFrame = CFrame.new(open and heart(t) or at)
		lamp.Range = open and 60 or 16 + 10 * span(t, T.hit, T.hit + 0.2)
		lamp.Brightness = flicker
			* (open and 2.6 * (1 - ease(span(t, T.loose, T.loose + 1.2))) or 1.5 * ease(span(t, T.form, T.full)))
		workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		gone = true
		folder:Destroy()
	end)
	if options.debris then
		local debris = table.clone(options.debris)
		debris.slabs = floor and debris.slabs or 0
		require(script.Parent.EpicDebris).attach(handle, ahead + base, debris)
	end
end

-- A SurfaceAppearance is only put together once a part wearing it is drawn: show every skin once, almost invisible and far off in
-- front of the camera, right after joining. Until then the first cast would show white sheets.
function Gyre.preload(seconds)
	if Gyre.loading then
		return
	end
	Gyre.loading = true
	game:GetService("ContentProvider"):PreloadAsync({ script.Kit })
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local warm = Instance.new("Folder")
	warm.Name = "GyrePalmWarm"
	local parts = {}
	for _, source in script.Kit:GetChildren() do
		local p = source:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Size *= 3
		p.Transparency = 0.985
		p.Parent = warm
		table.insert(parts, p)
	end
	warm.Parent = workspace
	local finish = os.clock() + (seconds or 12)
	task.spawn(function() -- only when every picture is really here: until then the sheets would be plain squares
		local Warm, start = require(script.Parent.SkillWarm), os.clock()
		repeat
			task.wait(0.2)
		until Warm.has(script.Kit) or os.clock() - start > 30
		task.wait(0.3)
		Gyre.ready = true
	end)
	local link
	link = game:GetService("RunService").Heartbeat:Connect(function()
		if os.clock() > finish then
			link:Disconnect()
			warm:Destroy()
			return
		end
		for i, p in parts do
			p.CFrame = camera.CFrame * CFrame.new((i - 3.5) * 9, 24, -90) * CFrame.Angles(math.rad(80), TAU * 0.1, 0)
		end
	end)
end

return Gyre
