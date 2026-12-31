-- ModuleScript: ReplicatedStorage.VFX.CasterPose
-- Poses an R15 caster from code, no animation asset needed: planted feet, bent knees, twisted waist, both hands
-- on a target. Two-bone IK, so it fits any body proportions. Works with Motor6D and AnimationConstraint rigs.
-- Client only; every client runs it for itself.
--
--   local pose = CasterPose.attach(handle, character, function(t, body)
--       return { weight = 1, drop = .5, twist = -.8, lean = .1, stance = .8, hands = Vector3 (root space), gap = .2, palms = 0..1, wrist = 0..1 (how far the hands bend back) }
--   end)
--   right, left (Vector3, root space) put one hand somewhere of its own; center() still follows hands
--   kick = { Right = Vector3, Left = Vector3 } moves a foot away from where it stands (root space, studs); off the floor it points along the shin
--   gaze = radians the head turns on top of that, + = to the left
--   pose.center() -> world position between the hands
-- body = { shoulder = Vector3 (middle of the shoulders, root space), arm = length, leg = length, feet = { Right, Left }, hip = Vector3 (right) }
local RunService = game:GetService("RunService")

local Pose = {}

local function joints(character)
	local found = {}
	for _, d in character:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and d.Part1 then
			found[d.Name] = { inst = d, c0 = d.C0, c1 = d.C1 }
		elseif d:IsA("AnimationConstraint") and d.Attachment0 and d.Attachment1 then
			found[d.Name] = { inst = d, c0 = d.Attachment0.CFrame, c1 = d.Attachment1.CFrame }
		end
	end
	return found
end

-- frame whose -Y runs along dir, with X as close to hinge as possible
local function limb(dir, hinge)
	local x = hinge - dir * hinge:Dot(dir)
	return CFrame.fromMatrix(Vector3.zero, x.Unit, -dir)
end

-- returns the two bone CFrames and the end position. side = 1 for arms (elbow folds forward), -1 for legs
local function twoBone(start, goal, pole, upper, lower, tip, side)
	local a, b = upper.c1.Position, lower.c0.Position
	local c, d = lower.c1.Position, tip.c0.Position
	local l1, l2 = (b - a).Magnitude, (d - c).Magnitude
	local reach = goal - start
	local dist = math.clamp(reach.Magnitude, math.abs(l1 - l2) + 0.02, (l1 + l2) * 0.995)
	local dir = reach.Unit
	local p = pole - dir * pole:Dot(dir)
	p = p.Magnitude > 1e-3 and p.Unit or dir:Cross(Vector3.xAxis).Unit
	local cos = math.clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
	local elbow = start + dir * (l1 * cos) + p * (l1 * math.sqrt(1 - cos * cos))
	local finish = start + dir * dist
	local hinge = p:Cross(dir) * side
	local function bone(from, to, l0, l3)
		local turn = limb((to - from).Unit, hinge) * limb((l3 - l0).Unit, Vector3.xAxis):Inverse()
		return CFrame.new(from) * turn * CFrame.new(-l0)
	end
	return bone(start, elbow, a, b), bone(elbow, finish, c, d), finish
end

function Pose.attach(handle, character, sampler)
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local j = root and joints(character) or {}
	for _, name in
		{
			"Root",
			"Waist",
			"Neck",
			"RightShoulder",
			"RightElbow",
			"RightWrist",
			"LeftShoulder",
			"LeftElbow",
			"LeftWrist",
			"RightHip",
			"RightKnee",
			"RightAnkle",
			"LeftHip",
			"LeftKnee",
			"LeftAnkle",
		}
	do
		if not j[name] then
			return nil -- R6 or a custom rig: the effect still plays, only without the pose
		end
	end

	local function rest(parent, joint)
		return parent * joint.c0 * joint.c1:Inverse()
	end
	-- the standing body in root space, for proportions and where the feet stay planted
	local hips = rest(CFrame.identity, j.Root)
	local chest = rest(hips, j.Waist)
	local shoulder = (chest * j.RightShoulder.c0.Position + chest * j.LeftShoulder.c0.Position) / 2
	local function span(a, b, c)
		return (a.c1.Position - b.c0.Position).Magnitude + (b.c1.Position - c.c0.Position).Magnitude
	end
	local body = {
		shoulder = shoulder,
		arm = span(j.RightShoulder, j.RightElbow, j.RightWrist),
		leg = span(j.RightHip, j.RightKnee, j.RightAnkle),
	}
	local function ankle(side)
		local thigh = rest(hips, j[side .. "Hip"])
		local shin = rest(thigh, j[side .. "Knee"])
		return shin * j[side .. "Ankle"].c0.Position
	end
	local feet = { Right = ankle("Right"), Left = ankle("Left") }

	body.feet, body.hip = feet, hips * j.RightHip.c0.Position -- where the ankles rest, where the right leg starts

	local center = root.CFrame * (shoulder + Vector3.new(0, 0, -body.arm))
	local function solve(t)
		local s = sampler(t, body)
		local weight = s.weight
		local base = root.CFrame
		center = base * s.hands
		if weight <= 0.001 then
			return
		end
		local function put(joint, parent, world)
			local target = (parent * joint.c0):Inverse() * world * joint.c1
			joint.inst.Transform = joint.inst.Transform:Lerp(target, weight)
		end
		local hip = base * CFrame.new(0, -s.drop, s.back or 0) * hips * CFrame.Angles(0, s.twist * 0.35, 0)
		put(j.Root, base, hip)
		local trunk = hip * j.Waist.c0 * CFrame.Angles(0, s.twist * 0.65, 0) * CFrame.Angles(-s.lean, 0, 0) * j.Waist.c1:Inverse()
		put(j.Waist, hip, trunk)
		local face = trunk
			* j.Neck.c0
			* CFrame.Angles(s.lean * 0.7, 0, 0)
			* CFrame.Angles(0, -s.twist * 0.9 + (s.gaze or 0), 0)
			* j.Neck.c1:Inverse()
		put(j.Neck, trunk, face)
		for side, sign in { Right = 1, Left = -1 } do
			local sh, el, wr = j[side .. "Shoulder"], j[side .. "Elbow"], j[side .. "Wrist"]
			local goal = base
				* (
					side == "Right" and s.right
					or side == "Left" and s.left
					or s.hands
						+ Vector3.new(sign * s.gap * (s.palms or 0), -sign * s.gap * (1 - (s.palms or 0)), s.reach or 0)
				)
			local pole = base:VectorToWorldSpace(Vector3.new(sign * 0.9, -0.7, 0.8))
			local upper, lower = twoBone(trunk * sh.c0.Position, goal, pole, sh, el, wr, 1)
			put(sh, trunk, upper)
			put(el, upper, lower)
			local bend = CFrame.Angles(math.rad(70) * (s.palms or 0) * (s.wrist or 1), 0, 0)
				* CFrame.Angles(0, sign * math.rad(80) * (s.palms or 0), 0)
			put(wr, lower, lower * wr.c0 * bend * wr.c1:Inverse())

			local hp, kn, an = j[side .. "Hip"], j[side .. "Knee"], j[side .. "Ankle"]
			local kick = s.kick and s.kick[side]
			local step = kick or Vector3.new(sign * s.stance * 0.45, 0, sign * s.stance) -- left foot forward
			local thigh, shin = twoBone(
				hip * hp.c0.Position,
				base * (feet[side] + step),
				base.LookVector + base.RightVector * sign * 0.4 + base.UpVector * (kick and math.clamp(kick.Y / body.leg, 0, 1) * 0.9 or 0),
				hp,
				kn,
				an,
				-1
			)
			put(hp, hip, thigh)
			put(kn, thigh, shin)
			local flat = base.Rotation * CFrame.Angles(0, -sign * 0.25, 0)
			local sole = CFrame.new(shin * an.c0.Position) * flat * CFrame.new(-an.c1.Position)
			if kick and kick.Y > 0.02 then
				sole = sole:Lerp(shin * an.c0 * an.c1:Inverse(), math.clamp(kick.Y / body.leg * 3, 0, 1))
			end
			put(an, shin, sole)
		end
	end

	local now, connection = 0, nil
	handle:onStep(function(t)
		now = t
	end)
	-- after the Animator has written this frame's pose, before it is applied
	connection = RunService.PreSimulation:Connect(function()
		if handle:isDone() or not root.Parent then
			connection:Disconnect()
			return
		end
		solve(now)
	end)
	handle:onDone(function()
		connection:Disconnect()
	end)
	return {
		center = function()
			return center
		end,
		body = body,
	}
end

return Pose
