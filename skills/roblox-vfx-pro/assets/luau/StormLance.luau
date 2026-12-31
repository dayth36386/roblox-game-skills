-- ModuleScript: ReplicatedStorage.VFX.StormLance
-- Lightning is called down into one hand, the caster dashes and drives it through the target, it breaks up into a flock of lightning
-- birds that climb into the cloud, and the cloud answers with one great strike.
-- Client only, runs on the effect's clock. Every bolt is worked out here (midpoint displacement with forks) and drawn with a fixed pool
-- of thin Neon rods (bloom gives them their glow), so there are no pictures or meshes to load.
--
--   Storm.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame })
-- finish is where the server leaves the caster after the dash. In the template: attachments Orb* ride the hand, Hit* sit on the target
-- facing the caster, Swirl* are carried round as the cloud, Top* sit in the middle of the cloud, G_* keep their offset from the place
-- on the ground that is struck.
local Storm = {}

Storm.T = {
	form = 0.35,
	full = 2.0,
	draw = 2.05,
	dash = 2.35,
	hit = 2.66,
	squeeze = 3.5,
	burst = 3.64, -- the birds break out
	leader = 5.72, -- a faint line feels its way down
	strike = 6.0,
	length = 10.2,
}
local T = Storm.T
Storm.STOP = 4.6 -- how far short of the target the caster ends
Storm.TOP = 116 -- height of the cloud
Storm.SKY_HITS = { 0.75, 1.2, 1.56, 1.86 } -- bolts into the hand
local AHEAD = 15 -- the great strike lands this far beyond the target, clear of the caster
local RODS = 860
local TAU = math.pi * 2
local FAR = CFrame.new(0, -5000, 0)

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

-- ===== the shape of lightning =====
local function across(rng, dir) -- random direction square to dir
	local v = rng:NextUnitVector()
	v -= dir * v:Dot(dir)
	return v.Magnitude > 0.05 and v.Unit or dir:Cross(Vector3.xAxis + Vector3.zAxis * 0.1).Unit
end
local function jagged(rng, a, b, rough, step) -- split in the middle again and again, each time pushed sideways a little less
	local points, push = { a, b }, (b - a).Magnitude * rough
	local dir = (b - a).Unit
	local pieces = (b - a).Magnitude / step
	while #points - 1 < pieces do
		local finer = {}
		for i = 1, #points - 1 do
			local p, q = points[i], points[i + 1]
			table.insert(finer, p)
			table.insert(finer, p:Lerp(q, rng:NextNumber(0.38, 0.62)) + across(rng, dir) * push * rng:NextNumber(0.2, 1))
		end
		table.insert(finer, b)
		points, push = finer, push * 0.52
	end
	return points
end
-- list of { p, q, width, along }: along = 0..1 from the start of the main channel, forks carry on from where they leave it
local function bolt(rng, a, b, o, list, along, depth)
	list, along, depth = list or {}, along or 0, depth or 0
	if (b - a).Magnitude < 0.05 then
		return list
	end
	local points = jagged(rng, a, b, o.rough or 0.13, o.step)
	local n = #points - 1
	for i = 1, n do
		local k = (i - 1) / n
		local here = along + (1 - along) * k
		local width = o.width * (depth == 0 and 1 - (o.taper or 0) * k or 0.9 - 0.75 * k)
		list[#list + 1] = { points[i], points[i + 1], width, here }
		if depth < (o.depth or 1) and i > 1 and rng:NextNumber() < (o.forks or 0) / n then
			local dir = (points[i + 1] - points[i]).Unit:Lerp((b - a).Unit, 0.5)
			local way = (dir + across(rng, dir) * rng:NextNumber(0.45, 1.05)).Unit
			local long = (b - a).Magnitude * (1 - k * 0.6) * rng:NextNumber(0.16, 0.42)
			local fork = table.clone(o)
			fork.width, fork.forks = width * rng:NextNumber(0.3, 0.55), (o.forks or 0) * 0.45
			local tip = points[i] + way * long
			if o.floor and tip.Y < o.floor then
				tip = Vector3.new(tip.X, o.floor + 0.1, tip.Z)
			end
			bolt(rng, points[i], tip, fork, list, here, depth + 1)
		end
	end
	return list
end
Storm.bolt = bolt

-- brightness of a stroke: it dies in a few hundredths of a second and comes back weaker down the same channel
local AGAIN = { { 0, 1 }, { 0.09, 0.7 }, { 0.2, 0.85 }, { 0.38, 0.4 }, { 0.52, 0.55 } }
local function stroke(age, strokes, fade)
	local best = 0
	for i = 1, strokes do
		local since = age - AGAIN[i][1]
		if since >= 0 then
			best = math.max(best, AGAIN[i][2] * math.exp(-since * (fade or 13)))
		end
	end
	return best
end

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Storm.attach(handle, frame, options, cast)
	RODS = few(860, 480)
	options, cast = options or {}, cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -40)
	local flat = (target - frame.Position) * Vector3.new(1, 0, 1)
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local forward = ahead.LookVector

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local floor = workspace:Raycast(target + Vector3.new(0, 1, 0), Vector3.new(0, -16, 0), params)
	local under = floor and floor.Position or target - Vector3.new(0, 3.2, 0)
	local base = under + forward * AHEAD
	local top = base + Vector3.new(0, Storm.TOP, 0)
	local ground = under.Y + 0.12

	-- the caster
	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local to = cast.finish or from + forward * math.max(flat.Magnitude - Storm.STOP, 0)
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
			local thrust = out(span(t, T.hit - 0.10, T.hit + 0.04))
			local work = span(t, T.hit, T.hit + 0.1) * (1 - span(t, T.squeeze, T.burst))
			local shake = Vector3.new(math.noise(t * 23, 1), math.noise(t * 23, 5), math.noise(t * 23, 9))
				* (0.07 * ease(span(t, T.form, T.full)) * (1 - pull) + 0.12 * work)
			local low = body.shoulder + Vector3.new(0.34, -0.86, -0.42) * arm -- held down in front, the other hand grips the wrist
			local back = body.shoulder + Vector3.new(0.62, -0.72, 0.42) * arm -- dragged along behind
			local push = body.shoulder + Vector3.new(0.10, -0.10, -0.99) * arm
			local palm = low:Lerp(back, pull):Lerp(push, thrust) + shake
			local grip = low + Vector3.new(-0.10, 0.36, 0.06) * arm + shake
			local guard = body.shoulder + Vector3.new(-0.60, -0.45, -0.60) * arm
			local trail = body.shoulder + Vector3.new(-0.75, -0.55, 0.5) * arm
			return {
				weight = ease(t / 0.3) * (1 - ease(span(t, T.burst + 0.2, T.burst + 0.9))),
				drop = body.leg * (0.22 * ease(span(t, 0, 0.6)) + 0.06 * pull),
				back = 0.10 * pull - 0.42 * thrust,
				twist = -0.45 * (1 - pull) - 0.80 * pull * (1 - thrust) + 0.62 * thrust,
				lean = 0.30 + 0.22 * span(t, T.dash, T.dash + 0.1) - 0.14 * thrust,
				stance = body.leg * (0.42 + 0.14 * pull),
				hands = palm + Vector3.new(0, -0.35, -0.25):Lerp(Vector3.new(0, 0, -0.5), thrust),
				right = palm,
				left = grip:Lerp(guard, pull):Lerp(trail, thrust),
				gap = 0.3,
				palms = thrust,
				wrist = 0.9 * thrust,
			}
		end)
	end
	local function hand(t) -- where the lightning sits
		if t >= T.burst then
			return target
		end
		return pose and pose.center() or (from:Lerp(to, span(t, T.dash, T.hit) ^ 1.35)) * Vector3.new(0.7, -0.6, -1)
	end

	-- the cloud gathers behind the caster first, then over the place that will be struck
	local early = from * Vector3.new(0, 0, 46) + Vector3.new(0, 58, 0)
	local function cloud(t)
		return t < T.dash and early or top
	end

	-- template pieces that move
	local orbs, swirls, patches, mids = {}, {}, {}, {}
	for _, model in handle do
		if typeof(model) == "Instance" and model:IsA("Model") then
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					if d.Name:match("^Orb") then
						table.insert(orbs, d)
					elseif d.Name:match("^Hit") then
						d.WorldCFrame = CFrame.lookAt(target, target - forward)
					elseif d.Name:match("^Swirl") then
						table.insert(swirls, { at = d, i = d:GetAttribute("Index"), k = d:GetAttribute("K") })
					elseif d.Name:match("^Top") then
						table.insert(patches, { at = d, off = d:GetAttribute("Offset") or Vector3.zero })
					elseif d.Name:match("^Flock") then
						table.insert(mids, d)
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + base) * d.CFrame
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

	-- ===== the pool of rods =====
	local folder = Instance.new("Folder")
	folder.Name = "StormLance"
	local parts, cframes, sizes = {}, {}, {}
	for i = 1, RODS do
		local p = Instance.new("Part")
		p.Shape, p.Material = Enum.PartType.Cylinder, Enum.Material.Neon
		p.Color, p.Transparency = Color3.fromHex("C4DAFF"), 0
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Size, p.CFrame, p.Parent = Vector3.one * 0.05, FAR, folder
		parts[i], cframes[i], sizes[i] = p, FAR, p.Size
	end
	local used, before, drawn = 0, 0, -1
	local function put(i, p, q, width)
		local long = (q - p).Magnitude
		if long < 0.01 then
			return
		end
		local size = Vector3.new(long + width * 0.6, width, width)
		if math.abs(size.X - sizes[i].X) > 0.03 + 0.04 * long or math.abs(width - sizes[i].Y) > 0.01 + 0.12 * width then
			sizes[i], parts[i].Size = size, size
		end
		cframes[i] = CFrame.lookAt((p + q) / 2, q) * CFrame.Angles(0, TAU / 4, 0)
	end
	local function rod(p, q, width)
		if used < RODS and width > 0.02 then
			used += 1
			put(used, p, q, width)
		end
	end
	local kept = {}
	local function keep(name, seed, make) -- works a bolt out again only when its seed changes
		local k = kept[name]
		if not k or k.seed ~= seed then
			k = { seed = seed, list = make(Random.new(seed)) }
			kept[name] = k
		end
		return k.list
	end
	local function draw(list, power, reach) -- reach: how far along the channel it has got, 0..1
		for _, s in list do
			if not reach or s[4] <= reach then
				rod(s[1], s[2], s[3] * power)
			end
		end
	end
	local function level(p, y)
		return Vector3.new(p.X, y, p.Z)
	end
	local foot = root and frame.Position.Y + 0.12 or ground

	-- ===== the flock =====
	local rng = Random.new(8)
	local flock = {}
	local birdCount = few(56, 30)
	for i = 1, birdCount do
		flock[i] = {
			start = T.burst + (i / birdCount) ^ 1.2 * 0.85,
			life = rng:NextNumber(1.05, 1.3),
			turn = rng:NextNumber(0, TAU),
			wide = rng:NextNumber(12, 46),
			spin = rng:NextNumber(2.2, 3.6),
			size = rng:NextNumber(0.7, 1.25) * (birdCount < 56 and 1.2 or 1),
			beat = rng:NextNumber(17, 24),
			sway = rng:NextNumber(0, 9),
		}
	end
	local function fly(b, t)
		local k = span(t, b.start, b.start + b.life)
		local r = b.wide * math.sin(math.pi * math.min(k * 0.92 + 0.04, 1)) ^ 0.8
		local a = b.turn + b.spin * k
		local lift = (Storm.TOP - 4) * k ^ 1.5
		return target:Lerp(level(base, target.Y), ease(k * 2.5))
			+ Vector3.new(
				math.cos(a) * r + 2 * math.noise(t * 2.2, b.sway),
				lift + 2 * math.sin(t * 5 + b.sway),
				-math.sin(a) * r
			)
	end
	local function birds(t)
		for _, b in flock do
			local age = t - b.start
			if age > 0 and age < b.life then
				local p = fly(b, t)
				local way = fly(b, t + 0.03) - p
				local h = way.Magnitude > 0.001 and way.Unit or Vector3.yAxis
				local right = h:Cross(math.abs(h.Y) > 0.97 and forward or Vector3.yAxis).Unit
				local up = right:Cross(h)
				local s = b.size * (1.5 + 3.3 * ease(age / 0.6)) * (1 - 0.7 * span(age, b.life - 0.25, b.life))
				local flap = math.sin(t * b.beat + b.sway)
				local late = math.sin(t * b.beat + b.sway - 0.8)
				for wing = -1, 1, 2 do
					local wrist = p + right * wing * 0.55 * s + up * flap * 0.32 * s + h * 0.16 * s
					rod(p, wrist, 0.085 * s)
					rod(wrist, wrist + right * wing * 0.75 * s + up * late * 0.5 * s - h * 0.42 * s, 0.05 * s)
				end
				rod(p + h * 0.38 * s, p - h * 0.4 * s, 0.11 * s)
				rod(p - h * 0.4 * s, fly(b, math.max(t - 0.09, b.start)), 0.035 * s) -- the streak it leaves
			end
		end
	end

	-- ===== every bolt of the skill =====
	local great, scars -- the channel of the great strike and the figure it burns into the ground
	local function light(t)
		used = 0
		local at = hand(t)
		local power = ease(span(t, T.form, T.full))

		for i, when in Storm.SKY_HITS do -- called down into the hand
			local age = t - when
			if age >= 0 and age < 0.5 then
				local list = keep("sky" .. i, 40 + i, function(r)
					local a = i * 2.3
					local high = early + Vector3.new(math.cos(a) * 20, 0, math.sin(a) * 20)
					return bolt(r, high, at, { width = 0.15 + 0.035 * i, rough = 0.12, step = 1.5, forks = 11, depth = 2 })
				end)
				draw(list, stroke(age, 3))
			end
		end

		if t > T.form and t < T.burst then
			for i = 1, 13 do -- round the hand
				local list = keep("arc" .. i, 1000 + math.floor(t * 21 + i * 0.37) * 17 + i, function(r)
					local long = r:NextNumber(0.9, 3.1) * (0.35 + 0.65 * power)
					return bolt(
						r,
						Vector3.zero,
						r:NextUnitVector() * long,
						{ width = 0.075, rough = 0.24, step = 0.4, forks = 1.6, taper = 0.6 }
					)
				end)
				for _, s in list do
					rod(at + s[1], at + s[2], s[3] * (0.4 + 0.6 * power))
				end
			end
		end
		if t > 0.6 and t < T.dash then
			for i = 1, 9 do -- feeling over the floor
				local slot = math.floor(t / 0.17 + i * 0.37)
				local list = keep("crawl" .. i, 5000 + math.floor(t * 24) * 31 + i, function(r)
					local hold = Random.new(slot * 13 + i)
					local a, far = hold:NextNumber(0, TAU), hold:NextNumber(3, 6 + 14 * power)
					local way = Vector3.new(math.cos(a), 0, math.sin(a))
					local touch = level(at + way * far * 0.45, foot)
					local l = bolt(r, at, touch, { width = 0.11, rough = 0.17, step = 1.1, forks = 1, floor = foot })
					return bolt(
						r,
						touch,
						touch + way * far * 0.7,
						{ width = 0.08, rough = 0.16, step = 1.2, forks = 3, taper = 0.8, floor = foot },
						l
					)
				end)
				draw(list, power * (0.65 + 0.35 * math.noise(t * 31, i * 3.7)))
			end
		end

		if t >= T.dash and t < T.hit + 1.6 then -- what the dash leaves in the air, and the line burnt into the floor
			local run = span(t, T.dash, T.hit) ^ 1.35
			local a, b = from * Vector3.new(0.9, -0.9, 0), to * Vector3.new(0.6, -0.2, -1)
			for i = 1, 5 do
				local low = i == 5
				local list = keep("wake" .. i, 70 + i + (low and 0 or math.floor(t * 9) * 7), function(r)
					local o = r:NextUnitVector() * 1.8
					local p, q = a + o, b + o * 0.4
					if low then
						p, q = level(a, math.max(foot, ground)), level(b, ground)
					end
					return bolt(r, p, q, {
						width = low and 0.12 or 0.11,
						rough = low and 0.025 or 0.075,
						step = 1.2,
						forks = low and 12 or 7,
						floor = ground,
					})
				end)
				for _, s in list do
					if s[4] <= run then
						local since = t - (T.dash + s[4] ^ (1 / 1.35) * (T.hit - T.dash))
						rod(s[1], s[2], s[3] * math.exp(-since * (low and 1.7 or 6.5)))
					end
				end
			end
		end

		if t >= T.hit and t < T.burst then -- through the target and out behind it
			local grow = out(span(t, T.hit, T.hit + 0.09)) * (1 - 0.85 * ease(span(t, T.squeeze - 0.1, T.burst)))
			for i = 1, 6 do
				local list = keep("lance" .. i, 9000 + math.floor(t * 20 + i * 0.21) * 23 + i, function(r)
					local wide = i == 1 and 0.02 or 0.17
					local way = (forward + across(r, forward) * r:NextNumber(0, wide)).Unit
					local tip = target + way * (i == 1 and 120 or r:NextNumber(38, 95))
					return bolt(r, target, level(tip, math.max(tip.Y, ground)), {
						width = i == 1 and 0.75 or 0.3,
						rough = 0.06,
						step = i == 1 and 5 or 4,
						forks = i == 1 and 7 or 4,
						depth = 2,
						taper = 0.7,
						floor = ground,
					})
				end)
				draw(list, grow * (0.7 + 0.3 * math.noise(t * 27, i * 5.1)), out(span(t, T.hit, T.hit + 0.07)))
			end
			for i = 1, 8 do -- down into the floor all round
				local list = keep("spill" .. i, 7000 + math.floor(t * 18 + i * 0.4) * 29 + i, function(r)
					local a, far = r:NextNumber(0, TAU), r:NextNumber(5, 17)
					local touch = level(target, ground) + Vector3.new(math.cos(a), 0, math.sin(a)) * far
					return bolt(
						r,
						target,
						touch,
						{ width = 0.17, rough = 0.2, step = 1.6, forks = 3, taper = 0.5, floor = ground }
					)
				end)
				draw(list, grow)
			end
		end

		if t >= T.burst and t < T.leader then
			birds(t)
		end

		if t >= T.leader and t < T.strike + 1.1 then
			great = great
				or bolt(
					Random.new(77),
					top - Vector3.new(0, 2, 0),
					base,
					{ width = 1.35, rough = 0.13, step = 3.4, forks = 26, depth = 2, floor = ground }
				)
			if t < T.strike then
				local down = span(t, T.leader, T.strike - 0.02)
				draw(great, 0.10 + 0.05 * math.noise(t * 60), math.floor(down * 9) / 9) -- in steps, as it does
			else
				draw(great, stroke(t - T.strike, 5, 7.5))
			end
		end
		if t >= T.strike and floor then -- it runs out over the floor and leaves its figure there, cooling
			scars = scars
				or (function()
					local r, list = Random.new(5), {}
					for i = 1, 11 do
						local a = (i + r:NextNumber(-0.3, 0.3)) / 11 * TAU
						local tip = level(base, ground) + Vector3.new(math.cos(a), 0, math.sin(a)) * r:NextNumber(24, 46)
						bolt(
							r,
							level(base, ground),
							tip,
							{ width = 0.8, rough = 0.12, step = 3.2, forks = 6, depth = 2, taper = 0.75, floor = ground },
							list
						)
					end
					for _, s in list do -- flat on the floor
						s[1], s[2] = level(s[1], ground), level(s[2], ground)
					end
					return list
				end)()
			local age = t - T.strike
			draw(scars, (0.30 + 0.9 * stroke(age, 5, 7.5)) * (1 - ease(span(t, T.strike + 1.0, T.length - 0.3))), out(age / 0.22))
			for i = 1, 5 do -- a last few jump about in the crater
				local slot = math.floor(age / 0.12 + i * 0.7)
				local hold = Random.new(slot * 41 + i)
				if hold:NextNumber() < 0.55 * (1 - span(age, 0.8, 3.2)) then
					local list = keep("last" .. i, 12000 + math.floor(t * 22) * 37 + i, function(r)
						local a, far = hold:NextNumber(0, TAU), hold:NextNumber(3, 20)
						local p = level(base, ground) + Vector3.new(math.cos(a), 0, math.sin(a)) * far
						local q = level(p + hold:NextUnitVector() * 11, ground)
						local mid = (p + q) / 2 + Vector3.new(0, hold:NextNumber(2, 6), 0)
						return bolt(
							r,
							mid,
							q,
							{ width = 0.12, rough = 0.2, step = 1.4, forks = 1, floor = ground },
							bolt(r, p, mid, { width = 0.12, rough = 0.2, step = 1.4, floor = ground })
						)
					end)
					draw(list, 1)
				end
			end
		end

		if t > 0.4 and t < T.length - 1.6 then -- lightning that runs along under the cloud
			for i = 1, 3 do
				local slot = math.floor(t / 0.34 + i / 3)
				local hold = Random.new(slot * 53 + i)
				local age = (t / 0.34 + i / 3) % 1 * 0.34
				if hold:NextNumber() < 0.62 then
					local here = cloud(t)
					local list = keep("spider" .. i, slot * 59 + i + (t < T.dash and 0 or 100000), function(r)
						local a = r:NextNumber(0, TAU)
						local p = here + Vector3.new(math.cos(a) * 46, r:NextNumber(-16, -6), math.sin(a) * 46)
						local q = here + Vector3.new(math.cos(a + 2.4) * 58, r:NextNumber(-16, -4), math.sin(a + 2.4) * 58)
						return bolt(r, p, q, { width = 0.34, rough = 0.12, step = 5, forks = 6, taper = 0.7 })
					end)
					draw(list, stroke(age, 3), out(age / 0.09, 1.5))
				end
			end
		end

		for i = used + 1, before do
			cframes[i] = FAR
		end
		local last = math.max(used, before) -- move only the rods in use now or a moment ago
		if last > 0 then
			workspace:BulkMoveTo(
				table.move(parts, 1, last, 1, {}),
				table.move(cframes, 1, last, 1, {}),
				Enum.BulkMoveMode.FireCFrameChanged
			)
		end
		before = used
		Storm.peak = math.max(Storm.peak or 0, used)
	end

	local function flash(t) -- how bright the lightning is just now, 0..1
		local best = 0
		for _, when in Storm.SKY_HITS do
			best = math.max(best, 0.7 * stroke(t - when, 3))
		end
		return math.max(best, stroke(t - T.strike, 5, 7.5))
	end

	-- light: one lamp in the hand, one where it strikes, and a soft column of lit air round the great bolt
	local function lamp(range)
		local seat = Instance.new("Part")
		seat.Anchored, seat.CanCollide, seat.CanTouch, seat.CanQuery, seat.Transparency, seat.Size =
			true, false, false, false, 1, Vector3.one
		local l = Instance.new("PointLight")
		l.Color, l.Shadows, l.Range, l.Brightness, l.Parent = Color3.fromHex("8CB8FF"), false, range, 0, seat
		seat.Parent = folder
		return seat, l
	end
	local near, nearLight = lamp(26)
	local far, farLight = lamp(60)
	far.CFrame = CFrame.new(base + Vector3.new(0, 14, 0))
	local column = Instance.new("Beam")
	local high, foot0 = Instance.new("Attachment"), Instance.new("Attachment")
	high.Parent, foot0.Parent = far, far
	high.WorldPosition, foot0.WorldPosition = top + Vector3.new(0, 30, 0), base - Vector3.new(0, 26, 0)
	column.Attachment0, column.Attachment1, column.FaceCamera, column.LightEmission, column.LightInfluence =
		high, foot0, true, 1, 0
	column.Texture, column.TextureMode, column.TextureLength =
		options.glow or "rbxassetid://118550155022438", Enum.TextureMode.Stretch, 1
	column.Color, column.Width0, column.Width1, column.Segments = ColorSequence.new(Color3.fromHex("5C9CFF")), 90, 90, 1
	column.Transparency, column.Parent = NumberSequence.new(1), far

	folder.Parent = workspace
	local gone = false
	local function step(t)
		if gone then
			return
		end
		carry(t)
		if math.abs(t - drawn) >= 1 / 50 then -- lightning flickers anyway: redrawing it 50 times a second is enough
			drawn = t
			light(t)
		end
		local at = hand(t)
		for _, a in orbs do
			a.WorldCFrame = ahead + at
		end
		for _, w in swirls do
			local a = w.i * 2.4 + t * (0.42 - 0.2 * w.k)
			local r = 8 + 74 * w.k
			w.at.WorldPosition = cloud(t)
				+ Vector3.new(math.cos(a) * r, 9 * math.noise(w.i * 5.3, t * 0.2) + 10 * w.k, -math.sin(a) * r)
		end
		for _, w in patches do
			w.at.WorldCFrame = ahead + cloud(t) + w.off
		end
		for i, a in mids do -- the light of the flock goes up with it
			local b = flock[i * birdCount // 6]
			a.WorldPosition = fly(b, math.clamp(t, b.start, b.start + b.life))
		end
		local now = flash(t)
		near.CFrame = CFrame.new(at)
		nearLight.Brightness = t < T.burst and (0.6 + 1.1 * math.noise(t * 23, 3)) * 2.4 * ease(span(t, T.form, 1)) + 3 * now or 0
		nearLight.Range = 22 + 18 * span(t, T.hit, T.hit + 0.1)
		farLight.Brightness = t >= T.burst and 5 * now + 1.2 * (1 - span(t, T.burst, T.burst + 1.2)) or 0
		local lit = t >= T.strike and stroke(t - T.strike, 5, 7.5) or 0
		column.Enabled = lit > 0.03
		if column.Enabled then
			column.Transparency = NumberSequence.new(1 - 0.55 * lit)
		end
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

return Storm
