-- Script: ServerScriptService. Decides whether a cast happens and where, then tells every client.
-- Visual only. Put damage here, never on the client.
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")

local skills = RS:WaitForChild("Skills")
local config = require(skills:WaitForChild("SkillConfig"))
local remote = skills:WaitForChild("SkillCast") -- RemoteEvent

local lastCast = {} -- [player][skill] = os.clock()
local busy = {} -- [player] = { character, free = os.clock() when the next skill may start, next = { skill, aim } }
local AHEAD = 2.5 -- a skill pressed this many seconds before the running one is over starts by itself as soon as it can

local function finite(v)
	return typeof(v) == "Vector3" and v.Magnitude < 1e6 -- also false for NaN
end

local function groundFrame(position, normal, look)
	local forward = look - normal * look:Dot(normal)
	if forward.Magnitude < 0.001 then
		forward = normal:Cross(math.abs(normal.Y) < 0.95 and Vector3.yAxis or Vector3.xAxis)
	end
	local origin = position + normal * 0.12
	return CFrame.lookAt(origin, origin + forward.Unit, normal)
end

-- Aim help: a click close to a figure, or a line that passes close by one, means that figure.
local function victim(character, origin, aim, range)
	local LEVEL = Vector3.new(1, 0, 1)
	local line = (aim - origin) * LEVEL
	local steep = math.abs(aim.Y - origin.Y) > math.max(line.Magnitude, 1) * 0.35 -- aimed at the sky on purpose
	local best, score
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		local body = model and model ~= character and h.Health > 0 and model:FindFirstChild("HumanoidRootPart")
		if body then
			local to = (body.Position - origin) * LEVEL
			local off = ((body.Position - aim) * LEVEL).Magnitude
			local along = line.Magnitude > 1 and to:Dot(line.Unit) or 0
			local beside = line.Magnitude > 1 and (to - line.Unit * along).Magnitude or math.huge
			local s = off <= 16 and math.abs(body.Position.Y - aim.Y) < 16 and off
				or (not steep and along > 0 and along <= range and along <= line.Magnitude + 10 and beside <= 8 and 100 + along)
			if s and (not score or s < score) then
				best, score = body.Position, s
			end
		end
	end
	return best
end

-- Most skills need room: with the target closer than MinRange the caster first jumps back, as far as walls and floor allow.
local function stepBack(root, floor, target, need, params)
	local away = (root.Position - target) * Vector3.new(1, 0, 1)
	local step = need - away.Magnitude
	if step <= 1 then
		return Vector3.zero
	end
	away = away.Magnitude > 0.5 and away.Unit or -(root.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit
	local wall = workspace:Raycast(root.Position, away * (step + 4), params)
	if wall then
		step = wall.Distance - 4
	end
	for _, part in { 1, 0.7, 0.4 } do
		local spot = root.Position + away * step * part
		local below = step > 1 and workspace:Raycast(spot, Vector3.new(0, -12, 0), params)
		if below and math.abs(below.Position.Y - floor.Y) < 1.5 then
			return away * step * part + Vector3.new(0, below.Position.Y - floor.Y, 0)
		end
	end
	return Vector3.zero
end

-- Beam skills start at the caster and stop at the first thing in the way. Returns the caster's ground frame and the end point.
local function aimBeam(root, floor, target, skill, params, floorParams)
	local chest = root.Position + Vector3.new(0, 0.5, 0)
	local flat = (target - chest) * Vector3.new(1, 0, 1)
	if flat.Magnitude < 1 then
		flat = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	end
	local rise = math.clamp(target.Y - chest.Y, -flat.Magnitude * 0.35, flat.Magnitude * 0.7)
	local reach = math.clamp(flat.Magnitude, skill.MinRange or 40, skill.MaxRange)
	if flat.Magnitude > skill.MaxRange then
		rise *= reach / flat.Magnitude
	end
	local to = chest + flat.Unit * reach + Vector3.new(0, rise, 0)
	local hit = workspace:Raycast(chest, to - chest, params)
	local below = workspace:Raycast((hit and hit.Position or to) + Vector3.new(0, 6, 0), Vector3.new(0, -14, 0), floorParams)
	to = hit and hit.Position or to
	if below then -- aimed at the floor: end just above it, or the beam would dig in halfway
		to = Vector3.new(to.X, math.max(to.Y, below.Position.Y + (skill.Height or 6)), to.Z)
	end
	return CFrame.lookAt(floor, floor + flat.Unit), to
end

-- Where a skill with Dash = { at, stop } leaves the caster: `stop` studs short of the target, standing on the floor there if there is one.
local function landing(root, frame, to, stop, params)
	local flat = (to - root.Position) * Vector3.new(1, 0, 1)
	local far = math.max(flat.Magnitude - stop, 0)
	if stop < 0 then -- through the target and beyond: people do not stop it, walls do
		local filter, wall = table.clone(params.FilterDescendantsInstances), nil
		local through = RaycastParams.new()
		through.FilterType = Enum.RaycastFilterType.Exclude
		for _ = 1, 12 do
			through.FilterDescendantsInstances = filter
			wall = workspace:Raycast(root.Position, frame.LookVector * (far + 2), through)
			local model = wall and wall.Instance:FindFirstAncestorOfClass("Model")
			if not (model and model:FindFirstChildOfClass("Humanoid")) then
				break
			end
			table.insert(filter, model)
		end
		if wall then
			far = math.max((wall.Position - root.Position).Magnitude - 4, 0)
		end
	end
	local function ground(reach)
		local spot = root.Position + frame.LookVector * reach
		return spot, workspace:Raycast(Vector3.new(spot.X, to.Y + 2, spot.Z), Vector3.new(0, -12, 0), params)
	end
	local spot, below = ground(far)
	if stop < 0 and not below then -- never past an edge
		spot, below = ground(math.max(flat.Magnitude - 4.6, 0))
	end
	local y = below and below.Position.Y + root.Position.Y - frame.Position.Y or to.Y
	return frame.Rotation + Vector3.new(spot.X, y, spot.Z)
end

local function holdCaster(root, humanoid, frame, seconds)
	root.CFrame = frame.Rotation + root.Position
	root.AssemblyLinearVelocity = Vector3.zero
	root.Anchored = true
	local released = false
	local function release()
		if not released then
			released = true
			root.Anchored = false
		end
	end
	task.delay(seconds, release)
	humanoid.Died:Once(release)
end

local cast
local function queue(player, state, skillName, aim)
	local waiting = state.next ~= nil
	state.next = { skillName, aim }
	if not waiting then
		task.delay(math.max(state.free - os.clock(), 0) + 0.08, function()
			local press = state.next
			state.next = nil
			if press and busy[player] == state and player.Character == state.character then
				cast(player, press[1], press[2])
			end
		end)
	end
end

cast = function(player, skillName, aim)
	local skill = type(skillName) == "string" and config[skillName]
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (skill and humanoid and root) or humanoid.Health <= 0 then
		return
	end
	local tool = character:FindFirstChild(skillName)
	if not (tool and tool:IsA("Tool")) then
		return
	end

	local times = lastCast[player] or {}
	lastCast[player] = times
	local now = os.clock()
	local state = busy[player]
	local left = state and state.character == character and state.free - now or 0
	if times[skillName] and now + math.max(left, 0) - times[skillName] < skill.Cooldown then
		return
	end
	if left > 0 then -- the running skill has not shown its last big moment yet
		if left <= AHEAD then
			queue(player, state, skillName, aim)
		end
		return
	end
	local function begin()
		times[skillName] = now
		busy[player] = { character = character, free = now + (skill.Busy or skill.Hold or 0) }
	end

	local origin = root.Position
	local target = finite(aim) and aim or origin + root.CFrame.LookVector * 16

	local ignore = {}
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(ignore, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local everyone = table.clone(ignore) -- the floor is never somebody's head
	for _, h in workspace:QueryDescendants("Humanoid") do
		table.insert(everyone, h.Parent)
	end
	local floorParams = RaycastParams.new()
	floorParams.FilterType = Enum.RaycastFilterType.Exclude
	floorParams.FilterDescendantsInstances = everyone

	if root.Anchored then
		return
	end
	local aimed = victim(character, origin, target, skill.MaxRange)
	if aimed then
		target = aimed
	end
	local function makeRoom()
		local under = aimed and skill.MinRange and workspace:Raycast(root.Position, Vector3.new(0, -12, 0), floorParams)
		if under then
			root.CFrame += stepBack(root, under.Position, target, skill.MinRange, floorParams)
			origin = root.Position
		end
	end

	if skill.Kind == "Beam" then
		if not workspace:Raycast(origin, Vector3.new(0, -12, 0), floorParams) then
			return
		end
		makeRoom()
		local floor = workspace:Raycast(origin, Vector3.new(0, -12, 0), floorParams)
		begin()
		local frame, to = aimBeam(root, floor.Position, target, skill, params, floorParams)
		holdCaster(root, humanoid, frame, skill.Hold or 0)
		local finish = skill.Dash and landing(root, frame, to, skill.Dash.stop, params)
		if finish then -- every client glides the caster there itself; this makes it true for the game
			task.delay(skill.Dash.at, function()
				if root.Anchored and humanoid.Health > 0 then
					root.CFrame = finish
				end
			end)
		end
		remote:FireAllClients(skillName, frame, player, to, finish)
		return
	end

	local here = root.CFrame
	makeRoom()
	local flat = Vector3.new(target.X - origin.X, 0, target.Z - origin.Z)
	if flat.Magnitude > skill.MaxRange then
		flat = flat.Unit * skill.MaxRange
	end
	if skill.MinRange and not aimed and flat.Magnitude < skill.MinRange then
		local look = flat.Magnitude > 1 and flat or root.CFrame.LookVector * Vector3.new(1, 0, 1)
		flat = look.Unit * skill.MinRange
	end
	-- Start just above the clicked point. A fixed height above the caster lands on the roof indoors.
	local height = math.clamp(target.Y, origin.Y - skill.MaxRange, origin.Y + skill.MaxRange)
	local start = Vector3.new(origin.X + flat.X, height + 3, origin.Z + flat.Z)

	local hit = workspace:Raycast(start, Vector3.new(0, -80, 0), floorParams)
	if not hit then
		root.CFrame = here
		return
	end

	local look = root.CFrame.LookVector
	if skill.Hold then -- the caster turns to the target and stands still while it lands
		if flat.Magnitude > 1 then
			look = flat.Unit
		end
		holdCaster(root, humanoid, CFrame.lookAt(Vector3.zero, look * Vector3.new(1, 0, 1)), skill.Hold)
	end
	begin()
	remote:FireAllClients(skillName, groundFrame(hit.Position, hit.Normal, look), player)
end
remote.OnServerEvent:Connect(cast)

Players.PlayerRemoving:Connect(function(player)
	lastCast[player], busy[player] = nil, nil
end)
