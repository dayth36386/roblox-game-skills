-- ModuleScript: ReplicatedStorage.VFX.IronHeel
-- Fists and feet, nothing else: jab, cross, roundhouse, back kick, uppercut, and a somersault that ends with the heel. Six blows with air
-- between them, so that each one can be read. The body is the effect; light, dust and sparks only answer it.
-- Client only, on the effect's clock.
--
--   IronHeel.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame (behind where the target stood) })
-- Needs CasterPose with feet (kick). In the effect template: Hit<n>* lie where blow n lands, Prey* ride the target, G_* lie on the floor
-- where it comes down, Slide* on the floor where it skids. options.debris goes to EpicDebris.
local Iron = {}

Iron.T = {
	dash = 0.62,
	hits = { 0.92, 1.20, 1.62, 2.10, 2.90, 3.80 }, -- jab, cross, roundhouse, back kick, uppercut, heel
	leap = 3.02,
	slam = 3.94,
	land = 4.34,
	stand = 5.5,
	rise = 6.3, -- the figure gets up
	length = 7.6,
}
Iron.OUT = 4.5 -- from where the caster ends to where the target comes down
Iron.HIGH = 11 -- how high the uppercut throws it
local SOFT = "rbxassetid://130055490417522"
local T = Iron.T
local HIT = T.hits
local PI, TAU, UP = math.pi, math.pi * 2, Vector3.yAxis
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
-- value at t from { time, value, how }: how the value arrives at that key: nil = soft, "hit" = accelerates into it, "stop" = fast, then calm
local function track(keys, t)
	if t <= keys[1][1] then
		return keys[1][2]
	end
	for i = 2, #keys do
		local a, b = keys[i - 1], keys[i]
		if t < b[1] then
			local x = (t - a[1]) / (b[1] - a[1])
			x = b[3] == "hit" and x ^ 2.2 or b[3] == "stop" and out(x, 2.4) or ease(x)
			return typeof(a[2]) == "number" and a[2] + (b[2] - a[2]) * x or a[2]:Lerp(b[2], x)
		end
	end
	return keys[#keys][2]
end

local V = Vector3.new
-- hands in arm lengths from the middle of the shoulders, feet in leg lengths from where they stand; -Z is ahead, +X the right side
local GR, GL = V(0.2, -0.12, -0.42), V(-0.16, -0.02, -0.62) -- guard
local SR, SL = V(0.16, 0, 0.42), V(-0.1, 0, -0.38) -- stance
-- time, right hand, left hand, right foot, left foot, drop, twist (+ = right shoulder ahead), lean, how
local KEYS = {
	{ 0.00, V(0.5, -0.88, -0.05), V(-0.5, -0.88, -0.05), V(0, 0, 0), V(0, 0, 0), 0.02, 0, 0 },
	{ 0.30, GR, GL, SR, SL, 0.16, -0.35, 0.16 },
	{ 0.58, V(0.3, -0.25, -0.2), GL, SR, SL, 0.34, -0.55, 0.3 },
	{ 0.76, V(0.42, -0.5, 0.35), V(-0.25, -0.2, -0.4), V(0.1, 0.12, 0.75), V(-0.05, 0.1, -0.55), 0.2, 0.2, 0.5 },
	{ HIT[1], GR, V(0, 0.1, -1.05), SR, SL, 0.1, -0.3, 0.22, "hit" },
	{ HIT[1] + 0.12, V(0.4, -0.2, 0.1), GL, SR, SL, 0.2, -0.35, 0.18 },
	{ HIT[2], V(-0.05, 0.05, -1.1), V(-0.34, -0.05, -0.12), V(0.16, 0, 0.6), SL, 0.12, 0.95, 0.3, "hit" },
	{ HIT[2] + 0.1, V(-0.05, 0.05, -1.1), V(-0.34, -0.05, -0.12), V(0.16, 0, 0.6), SL, 0.24, 0.9, 0.3 },
	{ 1.46, V(0.45, -0.2, -0.2), V(-0.3, -0.05, -0.4), V(0.35, 0.65, -0.1), V(0, 0, 0), 0.12, -0.3, 0.1 },
	{ HIT[3], V(0.6, -0.55, 0.3), V(-0.35, 0.05, -0.45), V(1.05, 1.0, 0), V(-0.05, 0, 0), 0, -0.35, -0.05, "hit" },
	{ HIT[3] + 0.09, V(0.6, -0.55, 0.3), V(-0.35, 0.05, -0.45), V(1.05, 1.0, 0), V(-0.05, 0, 0), 0, -0.35, -0.05 },
	{ 1.94, V(0.3, -0.25, -0.35), V(-0.3, -0.2, -0.4), V(0.05, 0.62, -0.3), V(0, 0, 0), 0.12, 0, 0.4 },
	{ HIT[4], V(0.35, -0.35, -0.4), V(-0.35, -0.3, -0.4), V(-0.05, 0.92, 1.05), V(0, 0, -0.05), 0.04, 0.15, 0.85, "hit" },
	{ HIT[4] + 0.14, V(0.35, -0.35, -0.4), V(-0.35, -0.3, -0.4), V(-0.05, 0.92, 1.05), V(0, 0, -0.05), 0.04, 0.15, 0.85 },
	{ 2.42, GR, GL, SR, SL, 0.26, -0.2, 0.25 },
	{ 2.58, V(0.4, -0.5, 0.35), V(-0.25, -0.2, -0.4), V(0.1, 0.12, 0.7), V(-0.05, 0.08, -0.5), 0.22, 0, 0.5 },
	{ 2.77, V(0.42, -0.95, 0.12), V(-0.25, -0.05, -0.5), SR, SL, 0.52, -0.7, 0.42 },
	{ HIT[5], V(0, 0.5, -0.88), V(-0.42, -0.45, 0.1), V(0.1, 0, 0.35), V(-0.05, 0, -0.15), 0, 0.75, -0.18, "hit" },
	{ HIT[5] + 0.12, V(0.05, 1, -0.2), V(-0.42, -0.5, 0.1), V(0.1, 0, 0.3), V(-0.05, 0.1, -0.1), 0, 0.75, -0.25 },
	{ 3.24, V(0.4, -0.2, -0.5), V(-0.4, -0.2, -0.5), V(0, 0.6, -0.4), V(0, 0.65, -0.4), 0.05, 0, 0.7 },
	{ 3.54, V(0.75, 0.1, -0.1), V(-0.75, 0.1, -0.1), V(0, 0.1, 0.2), V(0, 1.75, -0.5), 0, 0, 0.1 },
	{ 3.64, V(0.8, 0.15, -0.05), V(-0.8, 0.15, -0.05), V(0, 0.1, 0.25), V(0, 1.8, -0.45), 0, 0, 0.05 },
	{ HIT[6], V(0.85, 0.2, 0.25), V(-0.85, 0.2, 0.25), V(0, 0.3, 0.2), V(0, 0.45, -1.05), 0, 0, -0.1, "hit" },
	{ T.slam, V(0.85, 0.3, 0.25), V(-0.85, 0.3, 0.25), V(0, 0.4, 0.2), V(0, 0.35, -1.0), 0, 0, 0 },
	{ T.land, V(0.22, -1, -0.45), V(-0.85, 0.05, 0.4), V(0.15, 0, 0.55), V(-0.15, 0, -0.35), 0.55, 0.3, 0.6, "hit" },
	{ T.land + 0.5, V(0.22, -1, -0.45), V(-0.8, -0.05, 0.42), V(0.15, 0, 0.55), V(-0.15, 0, -0.35), 0.55, 0.3, 0.6 },
	{ T.stand, V(0.42, -0.85, -0.05), V(-0.42, -0.85, -0.05), V(0.05, 0, 0.12), V(-0.05, 0, -0.1), 0.03, 0.05, 0 },
	{ T.length, V(0.5, -0.88, -0.05), V(-0.5, -0.88, -0.05), V(0, 0, 0), V(0, 0, 0), 0.02, 0, 0 },
}
local COLUMNS = {}
for c = 2, 8 do
	COLUMNS[c] = {}
	for i, k in KEYS do
		COLUMNS[c][i] = { k[1], k[c], k[9] }
	end
end
-- the whole body turns on the spot: into the roundhouse, its back to the target for the back kick, round to the front again
local YAW = { { 1.34, 0 }, { 1.46, 0.55 }, { HIT[3], PI / 2, "hit" }, { HIT[3] + 0.09, PI / 2 + 0.15 }, { 1.94, PI }, { HIT[4] + 0.16, PI }, { 2.42, TAU } }
local ROLL = { { 1.40, 0 }, { HIT[3], -0.5, "hit" }, { HIT[3] + 0.1, -0.5 }, { 1.92, 0 } } -- leans away from the high kick
local FLIP = { { 3.1, 0 }, { 3.54, -TAU + 0.4 }, { 3.62, -TAU + 0.45 }, { HIT[6], -TAU - 0.3, "hit" }, { T.slam, -TAU - 0.35 }, { T.land - 0.08, -TAU } }

local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end
local function phone()
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).light()
end

function Iron.attach(handle, frame, options, cast)
	options, cast = options or {}, cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * V(0, 3.2, -40)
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
	local floor = workspace:Raycast(target + UP, V(0, -16, 0), params)
	local under = floor and floor.Position or target - V(0, 3.2, 0)
	local from = root and frame.Rotation + root.Position or frame + V(0, 3, 0)
	local finish = cast.finish or ahead + from.Position + forward * (flat.Magnitude + 9)

	local folder = Instance.new("Folder")
	folder.Name = "IronHeel"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot(at)
		local a = Instance.new("Attachment")
		a.Position, a.Parent = at or Vector3.zero, anchor
		return a
	end

	-- ===== the target =====
	local prey, best
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not model:GetAttribute("Sliced") then
			local box = model:GetBoundingBox()
			local off = ((box.Position - under) * LEVEL).Magnitude
			if off < 14 and math.abs(box.Y - under.Y) < 12 and (not best or off < best) then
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
				local top = d.Name == "Head" or d.Name == "Neck" -- the head snaps round the neck
				table.insert(prey.bits, {
					i = #parts,
					rest = home:ToObjectSpace(d.CFrame),
					joint = joint and home:PointToObjectSpace(joint.Position) or top and V(0, 1.45, 0) or nil,
					kind = top and "head" or limb == "Shoulder" and "arm" or "leg",
				})
			end
		end
	end
	local start = home.Position
	local along = math.max((finish.Position - start):Dot(forward) + Iron.OUT, 4) -- how far the whole fight moves on
	local function on(x, y, z)
		return start + forward * x + UP * (y or 0) + right * (z or 0)
	end
	local skid = math.max(along - 1.6, 2.6)
	local lying = on(along) * LEVEL + UP * (under.Y + 0.75)
	local PLACE = {
		{ HIT[1], on(0) },
		{ HIT[1] + 0.14, on(0.45), "stop" },
		{ HIT[2], on(0.5) },
		{ HIT[2] + 0.2, on(1.35), "stop" },
		{ HIT[3], on(1.4) },
		{ HIT[3] + 0.26, on(2.1, 0.35, -0.9), "stop" },
		{ HIT[4], on(2.2, 0, -0.5) },
		{ HIT[4] + 0.62, on(skid), "stop" },
		{ HIT[5], on(skid + 0.1) },
		{ 3.5, on(along - 0.5, Iron.HIGH), "stop" },
		{ HIT[6], on(along - 0.2, Iron.HIGH - 0.3) },
		{ T.slam, lying, "hit" },
	}
	-- turn = thrown back round the side axis, fold = doubled up, tip = sideways, spin = round itself, limb = how far arms and legs trail
	local TURN = { { HIT[1], 0 }, { HIT[1] + 0.06, 0.2, "stop" }, { HIT[2], 0.06 }, { HIT[2] + 0.07, -0.3, "stop" }, { HIT[3], -0.12 }, { HIT[4], 0 }, { HIT[4] + 0.08, -0.42, "stop" }, { HIT[5] - 0.02, -0.3 }, { HIT[5] + 0.1, 0.45, "stop" }, { 3.5, 1.5 }, { HIT[6], 1.75 }, { T.slam, PI / 2 } }
	local TIP = { { HIT[3], 0 }, { HIT[3] + 0.08, 0.6, "stop" }, { HIT[4], 0.12 }, { HIT[4] + 0.1, 0 } }
	local SPIN = { { HIT[3], 0 }, { HIT[3] + 0.3, 1.0, "stop" }, { HIT[4] + 0.3, 0.2 }, { HIT[5], 0 } }
	local HEAD = { { HIT[1], 0 }, { HIT[1] + 0.05, 0.75, "stop" }, { HIT[2], 0.1 }, { HIT[2] + 0.07, -0.5, "stop" }, { HIT[4], 0 }, { HIT[4] + 0.08, -0.6, "stop" }, { HIT[5], -0.2 }, { HIT[5] + 0.06, 0.9, "stop" }, { HIT[6], 0.5 }, { T.slam, 0 } }
	local ARMS = { { HIT[1], 0 }, { HIT[1] + 0.1, -0.35, "stop" }, { HIT[2], 0 }, { HIT[2] + 0.1, -0.9, "stop" }, { HIT[3], -0.2 }, { HIT[3] + 0.12, -0.7, "stop" }, { HIT[4], -0.2 }, { HIT[4] + 0.1, -1.35, "stop" }, { HIT[5], -0.5 }, { HIT[5] + 0.16, -1.1, "stop" }, { HIT[6], -1.5 }, { T.slam, 0.6 }, { T.slam + 0.3, -0.2 } }
	local LEGS = { { HIT[2], 0 }, { HIT[2] + 0.1, -0.2, "stop" }, { HIT[3], 0 }, { HIT[4], 0 }, { HIT[4] + 0.1, -0.5, "stop" }, { HIT[5], -0.25 }, { HIT[5] + 0.2, -0.7, "stop" }, { HIT[6], -0.9 }, { T.slam, 0.5 }, { T.slam + 0.3, 0 } }
	local backwards = UP:Cross(forward) -- a positive turn throws the head away from the caster
	local function preyAt(t)
		local at = track(PLACE, t)
		local age = t - T.slam
		if age > 0 then
			at += UP * (1.7 * math.max(1 - ((age - 0.22) / 0.22) ^ 2, 0) + (age > 0.44 and 0.35 * math.max(1 - ((age - 0.55) / 0.11) ^ 2, 0) or 0))
		end
		return at
	end
	local shown
	local function movePrey(t)
		if not prey then
			return
		end
		local yes = t >= HIT[1] - 0.05 and t < T.rise + 1.1
		if yes ~= shown then
			shown = yes
			for _, d in prey.real do
				d.LocalTransparencyModifier = yes and 1 or 0
			end
		end
		if yes then
			local up = ease(span(t, T.rise, T.rise + 0.9))
			local body = CFrame.new(preyAt(t))
				* CFrame.fromAxisAngle(backwards, track(TURN, t))
				* CFrame.fromAxisAngle(forward, -track(TIP, t))
				* CFrame.Angles(0, track(SPIN, t), 0)
				* home.Rotation
			body = body:Lerp(home, up) + UP * 2.4 * math.sin(PI * up)
			local axis = home:VectorToObjectSpace(backwards)
			local bend = { head = track(HEAD, t) * (1 - up), arm = track(ARMS, t) * (1 - up), leg = track(LEGS, t) * (1 - up) }
			for _, b in prey.bits do
				local rest = b.rest
				if b.joint then
					rest = CFrame.new(b.joint) * CFrame.fromAxisAngle(axis, bend[b.kind]) * CFrame.new(-b.joint) * rest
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
	local arm, leg = 1.9, 1.9
	local pose
	if root then
		pose = require(script.Parent.CasterPose).attach(handle, character, function(t, b)
			local c = b.shoulder
			local bob = 0.035 * math.sin(t * 13) * span(t, 0.2, 0.35) * (1 - span(t, 0.5, T.dash))
			local yaw = track(YAW, t)
			return {
				weight = ease(t / 0.2) * (1 - ease(span(t, T.length - 1.2, T.length - 0.5))),
				drop = b.leg * (track(COLUMNS[6], t) + bob),
				twist = track(COLUMNS[7], t),
				lean = track(COLUMNS[8], t),
				stance = 0,
				hands = c + track(COLUMNS[2], t) * b.arm,
				right = c + track(COLUMNS[2], t) * b.arm,
				left = c + track(COLUMNS[3], t) * b.arm,
				kick = { Right = track(COLUMNS[4], t) * b.leg, Left = track(COLUMNS[5], t) * b.leg },
				-- the eyes stay on the target while the body turns under them
				gaze = math.clamp(-(yaw > PI + 0.01 and yaw - TAU or yaw), -1.2, 1.2) * (1 - span(t, 2.4, 2.45)),
				gap = 0.2,
				palms = 0,
			}
		end)
		if pose then
			arm, leg = pose.body.arm, pose.body.leg
		end
	end
	-- Every blow has to touch. Where fist or foot is at that moment follows from the pose, and the body is placed so that it meets the target
	local LEVELS = { 1.5, 0.9, 2.0, 0.4, 1.7, 0.5 } -- wished height against the middle of the target
	local LIMB = { "Left", "Right", "foot", "foot", "Right", "foot" }
	local body = pose and pose.body or { shoulder = V(0, 0.9, 0), arm = arm, leg = leg, feet = { Right = V(0.5, -2.2, 0), Left = V(-0.5, -2.2, 0) }, hip = V(0.5, -0.6, 0) }
	local reach, hop = {}, {}
	for i, when in HIT do
		local tip
		if LIMB[i] == "foot" then
			local hip = body.hip * V(i == 6 and -1 or 1, 1, 1) -- the heel is the left one: the camera is on that side
			local far = body.feet[i == 6 and "Left" or "Right"] + track(COLUMNS[i == 6 and 5 or 4], when) * leg - hip
			tip = hip + far.Unit * (math.min(far.Magnitude, leg) + 0.3)
		else
			tip = body.shoulder + track(COLUMNS[LIMB[i] == "Left" and 3 or 2], when) * arm
		end
		reach[i] = ahead * CFrame.Angles(0, track(YAW, when), 0) * CFrame.Angles(track(FLIP, when), 0, -track(ROLL, when)) * tip
		hop[i] = math.clamp(start.Y + LEVELS[i] - finish.Position.Y - reach[i].Y, 0, i == 5 and 1.6 or 2.7)
	end
	local ground0 = finish.Position.Y - start.Y
	local function meet(i, x, short) -- root position from which blow i touches a target that is x along its way
		return on(x - 0.55 - reach[i]:Dot(forward) - (short or 0), ground0)
	end
	local above = track(PLACE, HIT[6]) + UP * 0.75 - forward * 0.3 - reach[6]
	local WAY = {
		{ T.dash, from.Position },
		{ HIT[1] - 0.08, meet(1, 0, 0.5), "hit" },
		{ HIT[1], meet(1, 0) },
		{ HIT[1] + 0.05, meet(1, 0.1) },
		{ HIT[2], meet(2, 0.5), "hit" },
		{ HIT[2] + 0.1, meet(2, 0.7) },
		{ HIT[3], meet(3, 1.4), "hit" },
		{ HIT[3] + 0.12, meet(3, 1.6) },
		{ HIT[4], meet(4, 2.2), "hit" },
		{ HIT[4] + 0.3, meet(4, 2.3) },
		{ 2.77, meet(5, skid, 0.4), "hit" },
		{ HIT[5], meet(5, skid + 0.1), "hit" },
		{ T.leap + 0.08, meet(5, skid + 0.2) },
		{ 3.54, above + UP * 1.5, "stop" },
		{ 3.64, above + UP * 1.4 },
		{ HIT[6], above, "hit" },
		{ T.slam, on(along - 2.6, 5.2), "hit" },
		{ T.land, finish.Position, "hit" },
	}
	local HOP = { { 1.36, 0 }, { HIT[3], hop[3], "stop" }, { HIT[3] + 0.1, hop[3] }, { 1.9, 0 }, { 1.94, 0 }, { HIT[4], hop[4], "stop" }, { HIT[4] + 0.12, hop[4] }, { 2.42, 0 }, { HIT[5] - 0.1, 0 }, { HIT[5], hop[5], "stop" }, { HIT[5] + 0.14, hop[5] + 0.8, "stop" } }
	local function rootAt(t)
		if t < T.dash then
			return from
		elseif t >= T.land then
			return finish
		end
		return ahead * CFrame.Angles(0, track(YAW, t), 0) * CFrame.Angles(track(FLIP, t), 0, -track(ROLL, t)) + track(WAY, t) + UP * track(HOP, t) * (1 - span(t, T.leap, 3.4))
	end

	-- ===== what a limb leaves in the air: only while it strikes =====
	local swings = {}
	for _, o in
		{
			{ "LeftHand", 0.8, HIT[1] + 0.04, 0.5 },
			{ "RightHand", HIT[1] + 0.14, HIT[2] + 0.04, 0.6 },
			{ "RightFoot", 1.44, 1.84, 0.95 },
			{ "RightFoot", 1.97, HIT[4] + 0.05, 0.8 },
			{ "RightHand", 2.76, HIT[5] + 0.16, 0.8 },
			{ "LeftFoot", 3.26, T.slam + 0.02, 1.25 },
		}
	do
		local part = character and character:FindFirstChild(o[1])
		if part then
			for k, look in { { "FFFFFF", 1, 0.15, 0.35 }, { "FF9A4A", 2.3, 0.24, 0.62 } } do -- a white core in a warm veil
				if light and k == 2 then
					continue
				end
				local a, b, trail = spot(), spot(), Instance.new("Trail")
				trail.Attachment0, trail.Attachment1, trail.FaceCamera, trail.Texture = a, b, true, SOFT
				trail.TextureMode, trail.Color = Enum.TextureMode.Stretch, ColorSequence.new(Color3.fromHex(look[1]), Color3.fromHex(k == 1 and "FFC890" or "8A2A10"))
				trail.LightEmission, trail.LightInfluence, trail.Brightness, trail.Lifetime = 1, 0, k == 1 and 1.6 or 1, look[3] + (o[4] > 0.9 and 0.07 or 0)
				trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.14, look[4]), NumberSequenceKeypoint.new(1, 1) })
				trail.WidthScale = NumberSequence.new(1, 0.25)
				trail.MinLength, trail.Enabled, trail.Parent = 0.02, false, anchor
				table.insert(swings, { part = part, a = a, b = b, trail = trail, from = o[2], to = o[3], wide = o[4] * look[2] / 2 })
			end
		end
	end

	-- ===== light =====
	local lamp, flash = spot(), Instance.new("PointLight")
	flash.Color, flash.Range, flash.Brightness, flash.Shadows, flash.Parent = Color3.fromHex("FFC890"), 22, 0, not light, lamp
	local keyAt, key = spot(), Instance.new("PointLight") -- so that hands and feet can be seen in the dark
	key.Color, key.Range, key.Brightness, key.Shadows, key.Parent = Color3.fromHex("FFF1E0"), 17, 0, false, keyAt
	local others, pack = {}, {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not (prey and prey.model == model) then
			local bits = {}
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") then
					table.insert(bits, d)
				end
			end
			table.insert(others, { at = model:GetBoundingBox().Position, bits = bits })
		end
	end
	for _, d in character and character:GetDescendants() or {} do
		if d:IsA("Accessory") and d.AccessoryType == Enum.AccessoryType.Back and d:FindFirstChild("Handle") then
			table.insert(pack, d.Handle)
		end
	end
	local function clear(t)
		local eye = workspace.CurrentCamera.CFrame.Position
		for _, o in others do
			local far = o.at - eye
			local way = preyAt(math.max(t, HIT[1])) - eye
			local along2 = math.clamp(far:Dot(way) / math.max(way:Dot(way), 1), 0, 1)
			local hide = t < T.length - 0.9 and along2 < 0.75 and (far - way * along2).Magnitude < 6.5
			if hide ~= o.hidden then
				o.hidden = hide
				for _, d in o.bits do
					d.LocalTransparencyModifier = hide and 1 or 0
				end
			end
		end
		for _, d in pack do
			d.LocalTransparencyModifier = span(t, 0.1, 0.4) * (1 - span(t, T.length - 1.2, T.length - 0.6))
		end
	end
	local glowAt, glow = spot(V(lying.X, under.Y + 2.4, lying.Z)), Instance.new("PointLight")
	glow.Color, glow.Range, glow.Brightness, glow.Shadows, glow.Parent = Color3.fromHex("FF8A3C"), 34, 0, false, glowAt

	local touch = {}
	for i, when in HIT do
		touch[i] = track(WAY, when) + UP * (i < 6 and track(HOP, when) or 0) + reach[i] + forward * (i == 6 and 0 or 0.25)
	end
	local ground = V(lying.X, under.Y, lying.Z)
	local preys, been = {}, {}
	for _, model in handle do -- some players list the model twice; placing its attachments twice would double the offset
		if typeof(model) == "Instance" and model:IsA("Model") and not been[model] then
			been[model] = true
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					local hit = tonumber(d.Name:match("^Hit(%d+)"))
					if hit then
						d.WorldCFrame = (ahead + touch[hit]) * d.CFrame
					elseif d.Name:match("^Prey") then
						table.insert(preys, { a = d, rest = d.CFrame })
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + ground) * d.CFrame
					elseif d.Name:match("^Start") then
						d.WorldCFrame = (ahead + V(from.X, frame.Y, from.Z)) * d.CFrame
					end
					if not floor and d.Name:match("^G_") then
						for _, e in d:GetChildren() do
							e.Transparency = NumberSequence.new(1)
						end
					end
				end
			end
		end
	end
	if options.debris and floor then
		local rocks = script.Parent:FindFirstChild("EpicDebris")
		if rocks and rocks:FindFirstChild("Rock") then
			require(rocks).attach(handle, ahead + ground, options.debris)
		end
	end

	folder.Parent = workspace
	local settled = false
	local function step(t)
		if root and not settled and t >= T.dash then
			settled = t > T.land + 0.05
			root.CFrame = rootAt(t)
		end
		movePrey(t)
		for _, s in swings do
			local yes = t >= s.from and t <= s.to
			local at = s.part.Position
			s.a.Position, s.b.Position = at + UP * s.wide, at - UP * s.wide
			s.trail.Enabled = yes
		end
		for _, e in preys do
			local at = preyAt(t)
			e.a.WorldCFrame = (ahead + (e.a.Name:match("Floor") and V(at.X, under.Y + 0.4, at.Z) or at)) * e.rest
		end
		local bright = 0
		for i, when in HIT do
			if t >= when then
				bright = (0.35 + 0.05 * i) * math.exp(-(t - when) * 11)
				lamp.Position = touch[i] - right * 1.5
			end
		end
		flash.Brightness = bright
		clear(t)
		local mid = root and root.Position or from.Position
		keyAt.Position = mid - right * 5 + forward * 2.5 + UP * 3
		key.Brightness = (0.3 + 0.75 * span(t, 3.05, 3.4) * (1 - span(t, 3.74, 3.8))) * span(t, 0.2, 0.6) * (1 - span(t, T.length - 1.6, T.length - 0.6))
		local age = t - T.slam
		glow.Brightness = age > 0 and (1.4 * math.exp(-age * 3) + 0.8 * math.exp(-age * 0.9)) * (1 - span(t, T.length - 1, T.length)) or 0
	end
	step(0)
	handle:onStep(step)
	if game:GetService("RunService"):IsStudio() then -- for pictures: workspace.VFXStill = 1.2 holds the skill at that moment until it is cleared
		handle:onStep(function(t)
			local still = workspace:GetAttribute("VFXStill")
			if still and t >= still then
				handle:setTimeScale(0)
			end
		end)
	end
	handle:onDone(function()
		if prey then
			for _, d in prey.real do
				d.LocalTransparencyModifier = 0
			end
			prey.model:SetAttribute("Sliced", nil)
		end
		for _, o in others do
			if o.hidden then
				for _, d in o.bits do
					d.LocalTransparencyModifier = 0
				end
			end
		end
		for _, d in pack do
			d.LocalTransparencyModifier = 0
		end
		folder:Destroy()
	end)
end

return Iron
