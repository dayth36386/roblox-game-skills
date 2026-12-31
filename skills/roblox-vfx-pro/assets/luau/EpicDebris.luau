-- ModuleScript: ReplicatedStorage.VFX.EpicDebris
-- Real rocks for a big blast: they orbit into the core, burst out on ballistic paths with fire trails,
-- and the ground heaves up in slabs. Client only. Runs on the effect's own clock, so slow motion and
-- hitstop apply to the rocks too. Needs a MeshPart named Rock as a child of this module.
local Debris = {}

-- hit = blast time, core = height of the centre above the ground, reach = overall radius in studs
local DEFAULT = {
	hit = 3.4,
	core = 26,
	reach = 50,
	orbit = 26,
	blast = 18,
	slabs = 22,
	sink = 6.2,
	crushed = 3.28,
	scale = 1,
	rim = 1,
	ground = "5C5650",
	trail = { "FFE0A0", "FF7A20", "3A1A10" },
	thin = 1, -- width of the trails; about .4 with a soft picture looks like burning gas instead of a ribbon
	-- picture = "rbxassetid://...", hot = "FF7A34" (rocks leave the fire glowing in this colour and cool down)
}
local FAR = CFrame.new(0, -5000, 0)

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Debris.attach(handle, frame, options)
	local o = table.clone(DEFAULT)
	for k, v in options or {} do
		o[k] = v
	end
	o.orbit, o.blast, o.slabs = few(o.orbit, 12), few(o.blast, 9), few(o.slabs, 12)
	local rng = Random.new(17)
	local folder = Instance.new("Folder")
	folder.Name = "SkillDebris"

	local function rock(size, color)
		local p = script.Rock:Clone()
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, size > 1.5
		p.Material, p.Color = Enum.Material.Basalt, Color3.fromHex(color)
		p.Size = script.Rock.Size * size
		p.CFrame = FAR
		p.Parent = folder
		return p
	end
	local function turn()
		return CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), rng:NextNumber(0, 6))
	end

	local parts, cframes, moves = {}, {}, {}
	local function add(part, move)
		table.insert(parts, part)
		table.insert(cframes, FAR)
		table.insert(moves, move)
	end

	for i = 1, o.orbit do
		local size = (i <= 5 and rng:NextNumber(2.6, 4.2) or rng:NextNumber(0.5, 1.7)) * o.scale
		local part, base = rock(size, "4E463F"), script.Rock.Size * size
		local a, r = i * 2.4, o.reach * rng:NextNumber(0.35, 1.05)
		local lift, spin, tilt = rng:NextNumber(0.25, 1.3), rng:NextNumber(-3, 3), turn()
		local wide = rng:NextNumber(4.5, 6.5)
		add(part, function(t)
			if t < lift or t >= o.crushed then
				return FAR
			end
			local k = (t - lift) / (o.crushed - lift)
			local radius = r * (1 - k ^ 2.4)
			local angle = a + wide * k ^ 1.7
			local y = -1.5 + (o.core + 1.5) * ease(k ^ 0.8) + math.sin(t * 2 + a) * 1.2 * (1 - k)
			if k > 0.8 then
				part.Size = base * math.max(0.05, 1 - (k - 0.8) / 0.2) -- stretched thin by the pull, then gone
			end
			return CFrame.new(math.cos(angle) * radius, y, math.sin(angle) * radius)
				* CFrame.Angles(t * spin, t * spin * 0.7, 0)
				* tilt
		end)
	end

	for i = 1, o.blast do
		local size = rng:NextNumber(0.5, 1.9) * o.scale
		local part = rock(size, "33291F")
		local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
		top.Position, bottom.Position = Vector3.new(0, size * 0.7 * o.thin, 0), Vector3.new(0, -size * 0.7 * o.thin, 0)
		top.Parent, bottom.Parent = part, part
		local trail = Instance.new("Trail")
		trail.Attachment0, trail.Attachment1, trail.Enabled = top, bottom, false
		trail.FaceCamera, trail.LightEmission, trail.LightInfluence, trail.Lifetime, trail.Brightness = true, 0.8, 0, 0.45, 2
		trail.WidthScale = NumberSequence.new(1, 0)
		trail.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromHex(o.trail[1])),
			ColorSequenceKeypoint.new(0.3, Color3.fromHex(o.trail[2])),
			ColorSequenceKeypoint.new(1, Color3.fromHex(o.trail[3])),
		})
		trail.Texture, trail.TextureMode = o.picture or "", Enum.TextureMode.Stretch
		trail.Parent = part
		local cold, hot = part.Color, o.hot and Color3.fromHex(o.hot)
		local a = i / o.blast * math.pi * 2 + rng:NextNumber(-0.2, 0.2)
		local out, up = rng:NextNumber(0.5, 1.5) * o.reach, rng:NextNumber(35, 85) * o.scale ^ 0.6
		local g, spin, tilt = 70, rng:NextNumber(4, 10), turn()
		local y0, r0, wait = o.core * rng:NextNumber(0.1, 0.6), o.reach * rng:NextNumber(0.08, 0.26), rng:NextNumber(0.06, 0.3)
		local land = (up + math.sqrt(up * up + 2 * g * y0)) / g
		local speed = out / land
		add(part, function(t)
			local age = t - o.hit - wait
			if age < 0 then
				return FAR
			end
			trail.Enabled = age > 0.03 and age < land
			local seen = math.clamp(((part.Position - workspace.CurrentCamera.CFrame.Position).Magnitude - 14) / 26, 0, 1)
			part.LocalTransparencyModifier = seen > 0 and 0 or 1 -- a rock that flies through the camera would fill the screen
			trail.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1 - 0.9 * seen),
				NumberSequenceKeypoint.new(0.5, 1 - 0.55 * seen),
				NumberSequenceKeypoint.new(1, 1),
			})
			if hot then
				part.Color = hot:Lerp(cold, math.min(age / 2.6, 1) ^ 0.6)
			end
			local fly = math.min(age, land)
			local y = y0 + up * fly - g * fly * fly / 2
			local rest = math.max(0, t - math.max(o.sink, o.hit + land + 0.6))
			return CFrame.new(math.cos(a) * (r0 + speed * fly), y - rest * 4, math.sin(a) * (r0 + speed * fly))
				* CFrame.Angles(fly * spin, 0, fly * spin * 0.6)
				* tilt
		end)
	end

	for _ = 1, o.slabs do
		local size = (0.7 + 3.4 * rng:NextNumber() ^ 2.6) * o.rim -- mostly small, a few big
		local part = rock(size, o.ground)
		part.Size *= Vector3.new(1, 1.7, 0.75)
		local a = rng:NextNumber(0, math.pi * 2) -- no neat ring
		local r = o.reach * rng:NextNumber(0.24, 0.56)
		local lean, roll, late = rng:NextNumber(0.45, 0.95), rng:NextNumber(-0.4, 0.4), rng:NextNumber(0, 0.22)
		local height = part.Size.Y
		add(part, function(t)
			local age = t - o.hit - late
			if age < 0 then
				return FAR
			end
			local x = math.min(age / 0.45, 1) - 1
			local rise = 1 + 2.4 * x ^ 3 + 1.4 * x ^ 2 -- overshoots, then settles
			local down = ease((t - o.sink) / 1.1)
			local y = height * (-0.62 + 0.72 * rise - 0.95 * down)
			return CFrame.new(math.cos(a) * r, y, math.sin(a) * r)
				* CFrame.Angles(0, -a + math.pi / 2, 0)
				* CFrame.Angles(lean, 0, roll)
		end)
	end

	folder.Parent = workspace
	local gone = false
	local function cleanup()
		if not gone then
			gone = true
			folder:Destroy()
		end
	end
	local function step(t)
		if gone then
			return
		end
		for i, move in moves do
			local c = move(t)
			cframes[i] = c == FAR and FAR or frame * c
		end
		workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
	end
	step(0)
	local cleared = false
	handle:onStep(function(t) -- after a lag spike particles run late, so nothing from the charge may outlive the hit
		if o.clear and not cleared and t >= o.hit + 0.03 then
			cleared = true
			for _, model in handle do
				for _, e in typeof(model) == "Instance" and model:GetDescendants() or {} do
					if e:IsA("ParticleEmitter") and table.find(o.clear, (e.Name:gsub("%d+$", ""))) then
						e:Clear()
					end
				end
			end
		end
	end)
	handle:onStep(step)
	handle:onDone(cleanup)
	return cleanup
end

return Debris
