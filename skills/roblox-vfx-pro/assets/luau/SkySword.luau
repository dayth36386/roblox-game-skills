-- ModuleScript: ReplicatedStorage.VFX.SkySword
-- The moving parts of "Skyfall Verdict": a storm opens, a ring of swords stabs down, then one giant blade falls through the hole,
-- stands in the crater and finally breaks into light. Client only, runs on the effect's clock. SkyBuild makes its Kit folder.
-- Kit parts carry Rest (size in kit units) and Center (where the part sits in the sword's own frame, guard = 0, blade down -Y).
local Sky = {}

Sky.T = {
	seal = 0.1,
	first = 1.0,
	gap = 0.12,
	count = 10,
	emerge = 1.9,
	hold = 3.2,
	fall = 3.53,
	hit = 3.75,
	crack = 6.2,
	length = 8.4,
}
local T = Sky.T
local HEIGHT, SCALE, DEPTH = 122, 6.4, 11 -- cloud height, giant sword scale, how deep it bites
local HANG, DRAW = 84, 24 -- guard height while it hangs under the hole, and how far it draws back before the drop
local BROAD = Vector3.new(SCALE * 1.28, SCALE, SCALE * 1.28) -- the giant one is broader than the ring swords, or it looks like a needle
local SMALL = 1.55
local TAU = math.pi * 2

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end

-- where and when the small swords land; the builder asks too, so sparks and dust sit under them
function Sky.sites()
	local rng, out = Random.new(4), {}
	for i = 1, T.count do
		local slot = (i * 3) % T.count -- jumps round the ring instead of walking along it
		local a = (slot + 0.5) / T.count * TAU + rng:NextNumber(-0.1, 0.1)
		local r = 27 + rng:NextNumber(-2.5, 3)
		out[i] = {
			at = T.first + (i - 1) * T.gap,
			position = Vector3.new(math.sin(a) * r, 0, math.cos(a) * r),
			angle = a,
			lean = math.rad(rng:NextNumber(7, 17)),
			yaw = rng:NextNumber(-0.7, 0.7),
			scale = SMALL * rng:NextNumber(0.88, 1.16),
		}
	end
	return out
end

local function guard(t) -- the giant sword's frame, relative to the ground point
	local rest = 7.2 * SCALE - DEPTH
	if t < T.fall then
		local y = HANG + 92 * (1 - span(t, T.emerge, T.hold)) ^ 2.6
		y += DRAW * ease(span(t, T.hold, T.fall)) -- draws back before it drops
		return CFrame.new(0, y, 0) * CFrame.Angles(0, -1.1 * (1 - ease(span(t, T.emerge, T.hold))), 0)
	end
	local top = HANG + DRAW
	local k = span(t, T.fall, T.hit) ^ 1.7
	local age = math.max(0, t - T.hit)
	local quiver = math.exp(-5 * age) * math.sin(age * 46) * (age > 0 and 1 or 0)
	local lean = CFrame.Angles(math.rad(2.5) * k + quiver * 0.012, 0, math.rad(-5) * k + quiver * 0.03)
	return CFrame.new(0, -DEPTH, 0) * lean * CFrame.new(0, DEPTH + top + (rest - top) * k, 0)
end
Sky.guard = guard

function Sky.attach(handle, frame, options, cast)
	options, cast = options or {}, cast or {}
	if not Sky.loading then
		task.spawn(Sky.preload)
	end
	local kit = script.Kit
	local folder = Instance.new("Folder")
	folder.Name = "SkySword"
	local rng = Random.new(9)

	local parts, cframes, moves = {}, {}, {}
	local function piece(name)
		local p = kit[name]:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Transparency = 1
		p.Parent = folder
		return p, p:GetAttribute("Rest"), p:GetAttribute("Center")
	end
	-- move(t) -> frame, alpha, scale (number or Vector3); nil hides the part
	local function add(name, move)
		local p, rest, center = piece(name)
		local index, shown = #parts + 1, nil
		local sheet = p:GetAttribute("Sheet") -- set by SkinFix: a picture with holes in it
		parts[index], cframes[index] = p, frame
		moves[index] = function(t)
			local cf, alpha, scale = move(t)
			if not cf or alpha >= 0.995 or (sheet and not Sky.ready) then -- still loading: better no sheet than a white square
				if shown ~= 1 then
					shown, p.Transparency = 1, 1
				end
				return
			end
			scale = typeof(scale) == "Vector3" and scale or Vector3.one * scale
			local size = rest * scale
			if (p.Size - size).Magnitude > 0.005 then
				p.Size = size
			end
			if sheet then
				alpha = math.max(alpha, 0.02) -- at exactly 0 the skin's own alpha is ignored and the sheet turns solid
			end
			if alpha ~= shown then
				shown, p.Transparency = alpha, alpha
			end
			cframes[index] = frame * cf * CFrame.new(center * scale)
		end
		return p
	end

	-- storm deck, two sheets turning against each other
	for i, sheet in { { y = HEIGHT, size = 12.5, turn = 0.16 }, { y = HEIGHT + 13, size = 16, turn = -0.09 } } do
		add("Cloud", function(t)
			local open = ease(span(t, 0.15 * i, 2.1))
			local away = ease(span(t, T.crack + 0.5, T.length - 0.1))
			local push = 1 - math.exp(-3 * math.max(0, t - T.hit)) -- the fall blows the hole wider
			local size = sheet.size * (0.55 + 0.45 * open + 0.28 * push)
			return CFrame.new(0, sheet.y, 0) * CFrame.Angles(0, sheet.turn * t + i * 2.2 - 0.5 * push, 0),
				1 - open * (1 - away),
				Vector3.new(size, sheet.size * 0.8, size)
		end)
	end

	for i = 1, 3 do -- the deck is drawn with TextureID, which only shows as much as it is lit
		local seat, l = Instance.new("Part"), Instance.new("PointLight")
		seat.Anchored, seat.CanCollide, seat.CanTouch, seat.CanQuery, seat.CastShadow = true, false, false, false, false
		seat.Transparency, seat.Size = 1, Vector3.one
		seat.CFrame = frame * CFrame.Angles(0, i * math.pi * 2 / 3, 0) * CFrame.new(0, HEIGHT - 9, -26)
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = Color3.fromHex("FFD8D2"), 60, 0, false, seat
		seat.Parent = folder
		handle:onStep(function(t)
			l.Brightness = 1.7 * ease(span(t, 0.15, 2.1)) * (1 - ease(span(t, T.crack + 0.5, T.length - 0.1)))
		end)
	end

	add("Seal", function(t)
		if t > T.hit then
			return
		end
		local grow = 1 - (1 - span(t, T.seal, T.seal + 0.7)) ^ 3
		local draw = ease(span(t, T.hold, T.fall)) -- tightens in the quiet moment
		return CFrame.new(0, 0.12, 0) * CFrame.Angles(0, 0.25 * t + 1.4 * (1 - grow) + 0.9 * draw, 0),
			1 - ease(span(t, T.seal, T.seal + 0.35)),
			0.8 + 2.5 * grow - 0.9 * draw
	end)
	add("Cracks", function(t)
		if t < T.hit then
			return
		end
		return CFrame.new(0, 0.18, 0),
			ease(span(t, T.crack + 0.3, T.length - 0.4)),
			0.8 + 4.6 * (1 - (1 - span(t, T.hit, T.hit + 0.2)) ^ 3)
	end)
	for i, ring in { { wait = 0, reach = 82, tall = 3.4, time = 1.9 }, { wait = 0.16, reach = 54, tall = 4.6, time = 2.3 } } do
		add("Dust", function(t)
			local age = t - T.hit - ring.wait
			if age < 0 or age > ring.time then
				return
			end
			local k = 1 - math.exp(-3.4 * age)
			local wide = (6 + ring.reach * k) / 10
			return CFrame.new(0, -0.6, 0) * CFrame.Angles(0, i * 1.7 + age * 0.12, 0),
				0.06 + 0.94 * ease(age / ring.time) ^ 1.2,
				Vector3.new(wide, ring.tall * (0.35 + 0.65 * k), wide)
		end)
	end
	-- air torn open by the falling blade
	for i = 1, 2 do
		add("Wind", function(t)
			if t < T.fall or t > T.hit + 0.22 then
				return
			end
			local after = span(t, T.hit, T.hit + 0.22)
			local tip = guard(t).Position.Y - 7.2 * SCALE
			return CFrame.new(0, math.max(tip, 0) - 3, 0) * CFrame.Angles(0, i * 2 + t * 9, 0),
				math.max(1 - span(t, T.fall, T.fall + 0.09), after),
				Vector3.new(5 + 2.5 * i + after * 9, 9 + 2 * i, 5 + 2.5 * i + after * 9)
		end)
	end

	-- giant sword: whole until it breaks, bottom piece first
	local function shard(name, order)
		local start = T.crack + order * 0.065
		local out = CFrame.Angles(0, rng:NextNumber(0, TAU), 0).LookVector * rng:NextNumber(3, 11)
		local spin = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-1, 1), rng:NextNumber(-1, 1)) * 2.4
		add(name, function(t)
			if t < T.emerge then
				return
			end
			local base, age = guard(t), t - start
			if age <= 0 then
				return base, 0, BROAD
			end
			local center = kit[name]:GetAttribute("Center") * BROAD
			local push = 1 - math.exp(-1.6 * age)
			local size = BROAD * (1 - 0.55 * span(age, 0.2, 1.5))
			local turn = CFrame.Angles(spin.X * push, spin.Y * push, spin.Z * push)
			local spot = base * CFrame.new(center) + out * push + Vector3.new(0, 9 * age ^ 1.6, 0)
			-- the caller offsets by Center, so take it back out here: the shard turns about its own middle
			return spot * turn * CFrame.new(-kit[name]:GetAttribute("Center") * size), span(age, 0.25, 1.35) ^ 1.4, size
		end)
	end
	for i = 1, 12 do
		shard(("Piece%02d"):format(i), 12 - i)
	end
	shard("Hilt", 13)

	-- ring of small swords
	for i, site in Sky.sites() do
		local bite = 3.2 * site.scale / SMALL
		local wave = T.hit + site.position.Magnitude / 210
		local function place(t)
			local go = t - (site.at - 0.17)
			if go < 0 then
				return
			end
			local k = math.min(go / 0.17, 1) ^ 1.4
			local age, shove = math.max(0, t - site.at), math.max(0, t - wave)
			local lean = site.lean + math.exp(-7 * age) * math.sin(age * 60) * 0.05
			lean += math.rad(13) * (1 - math.exp(-9 * shove)) + math.exp(-5 * shove) * math.sin(shove * 38) * 0.10
			local fade = span(t, T.crack + 0.1 + i * 0.05, T.crack + 0.9 + i * 0.05)
			local up = (7.2 * site.scale - bite) + 105 * (1 - k)
			return CFrame.new(site.position)
				* CFrame.Angles(0, site.angle, 0)
				* CFrame.Angles(lean, 0, 0) -- top leans away from the middle
				* CFrame.new(0, up + 5 * fade * fade, 0)
				* CFrame.Angles(0, site.yaw, 0),
				fade,
				site.scale
		end
		add("BladeWhole", place)
		add("Hilt", place)
	end

	-- light through the hole
	local seat = Instance.new("Part")
	seat.Anchored, seat.CanCollide, seat.CanTouch, seat.CanQuery, seat.Transparency = true, false, false, false, 1
	seat.Size, seat.CFrame, seat.Parent = Vector3.one, frame, folder
	local low, high = Instance.new("Attachment"), Instance.new("Attachment")
	low.Position, high.Position = Vector3.new(0, -1, 0), Vector3.new(0, HEIGHT + 4, 0)
	low.Parent, high.Parent = seat, seat
	local shafts = {}
	for i, wide in { 34, 15 } do
		local b = kit.Shaft:Clone()
		b.Attachment0, b.Attachment1, b.Parent = low, high, seat
		shafts[i] = { beam = b, wide = wide }
	end
	local function light(t)
		local rise = ease(span(t, 1.5, 3.0)) * 0.34 - 0.2 * ease(span(t, T.hold, T.fall))
		local flash = t >= T.hit and math.exp(-3.2 * (t - T.hit)) or 0
		local stay = t >= T.hit and 0.24 * (1 - ease(span(t, T.crack, T.crack + 1.3))) or 0
		local power = math.clamp((t < T.hit and rise or 0) + 0.75 * flash + stay, 0, 1)
		for _, s in shafts do
			s.beam.Enabled = power > 0.01
			s.beam.Width0, s.beam.Width1 = s.wide * (0.9 + 1.1 * flash), s.wide * (0.75 + 0.5 * flash)
			s.beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1 - power * 0.8),
				NumberSequenceKeypoint.new(0.7, 1 - power * 0.65),
				NumberSequenceKeypoint.new(1, 1 - power * 0.2),
			})
		end
	end

	if cast.character then
		require(script.Parent.CasterPose).attach(handle, cast.character, function(t, body)
			local up = ease((t - 0.1) / 0.8)
			local wind = ease((t - T.hold) / 0.3)
			local go = 1 - (1 - math.clamp((t - T.fall + 0.05) / 0.2, 0, 1)) ^ 3
			local a = math.rad(-6 - 14 * wind + 122 * go)
			local swing = Vector3.new(0, math.cos(a) * 0.9, -math.sin(a)) * body.arm
			local down = Vector3.new(0, -0.6, -0.5) * body.arm
			return {
				weight = ease(t / 0.3) * (1 - ease((t - T.hit - 1.1) / 0.6)),
				drop = body.leg * (0.04 + 0.08 * wind + 0.14 * go),
				back = 0.25 * wind - 0.6 * go,
				twist = 0,
				lean = -0.06 - 0.20 * wind + 0.66 * go,
				stance = body.leg * (0.18 + 0.32 * wind),
				hands = body.shoulder + down:Lerp(swing, up),
				gap = body.arm * (0.95 - 0.55 * go),
				wrist = 0.1 + 0.5 * go,
				palms = up,
			}
		end)
	end

	folder.Parent = workspace
	local gone = false
	local function step(t)
		if gone then
			return
		end
		for _, move in moves do
			move(t)
		end
		light(t)
		workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		gone = true
		folder:Destroy()
	end)
	if options.debris then
		require(script.Parent.EpicDebris).attach(handle, frame, options.debris)
	end
end

-- PreloadAsync is not enough for SurfaceAppearance: its textures are only prepared once a part wearing them is drawn, so the first
-- cast would show white sheets. Draw every skin once, almost invisible and far off in front of the camera, right after joining.
function Sky.preload(seconds)
	if Sky.loading then
		return
	end
	Sky.loading = true
	game:GetService("ContentProvider"):PreloadAsync({ script.Kit })
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local warm = Instance.new("Folder")
	warm.Name = "SkySwordWarm"
	local parts = {}
	for _, source in script.Kit:GetChildren() do
		if source:IsA("MeshPart") then
			local p = source:Clone()
			p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
			p.Transparency = 0.985
			p.Parent = warm
			table.insert(parts, p)
		end
	end
	warm.Parent = workspace
	local finish = os.clock() + (seconds or 12)
	task.spawn(function() -- only when every picture is really here: until then the sheets would be plain squares
		local Warm, start = require(script.Parent.SkillWarm), os.clock()
		repeat
			task.wait(0.2)
		until Warm.has(script.Kit) or os.clock() - start > 30
		task.wait(0.3)
		Sky.ready = true
	end)
	local link
	link = game:GetService("RunService").Heartbeat:Connect(function()
		if os.clock() > finish then
			link:Disconnect()
			warm:Destroy()
			return
		end
		for i, p in parts do
			p.CFrame = camera.CFrame * CFrame.new((i % 5 - 2) * 9, (i // 5 - 2) * 6, -90) * CFrame.Angles(math.rad(80), 0, 0)
		end
	end)
end

return Sky
