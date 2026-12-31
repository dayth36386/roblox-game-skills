-- Run in edit mode after FlareBuild and FireBuild. Adds real smoke, light on the floor and cooling to the fire skills. Safe to run again.
-- No new pictures: it uses the puff, flame and glow sheets the fire breath already uploaded.
local vfx = game:GetService("ReplicatedStorage").VFX
local PUFF, GLOW = "rbxassetid://122557459397821", "rbxassetid://118550155022438"
local function NS(p)
	local k = {}
	for i = 1, #p, 2 do
		k[#k + 1] = NumberSequenceKeypoint.new(p[i], p[i + 1])
	end
	return NumberSequence.new(k)
end
local function CS(p)
	local k = {}
	for i = 1, #p, 2 do
		k[#k + 1] = ColorSequenceKeypoint.new(p[i], Color3.fromHex(p[i + 1]))
	end
	return ColorSequence.new(k)
end
local function grow(size, scale)
	local k = {}
	for i, v in size do
		k[i] = i % 2 == 0 and v * scale or v
	end
	return NS(k)
end

-- burst = fire is at its biggest, stop = it is cut off, last = every sprite must be gone; r = 1 for the big one
local SKILLS = {
	Counterflare = { from = 3.3, burst = 4.7, stop = 6.5, fade = 9.2, last = 11.4, r = 1 },
	InfernoBreath = { from = 3.5, burst = 3.7, stop = 6.0, fade = 8.8, last = 11.0, r = 0.8 },
}
local COOLING = CS({ 0, "FFFFFF", 0.4, "FFE6C4", 0.68, "F09A58", 0.86, "A8502C", 1, "4A2418" }) -- a flame reddens before it goes out
local MOLTEN = CS({ 0, "FFFFFF", 0.5, "FFEACA", 0.64, "FFB066", 0.8, "DC5420", 0.92, "6E200E", 1, "180A08" })

local report = {}
for name, s in SKILLS do
	local model = vfx[name]
	local root = model.PrimaryPart
	for _, d in model:GetDescendants() do
		if d.Name:match("^G_Real") then
			d:Destroy() -- only ever this script's own output
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			if d.Name == "Surge" or d.Name == "Pyre" or d.Name == "Wash" then
				d.Color = COOLING
				if d.Name == "Surge" then
					d.Acceleration = Vector3.new(0, 52, 0) -- lifts off before a big sprite is cut by the floor
				end
			elseif d.Name == "Scorch" then
				d.Color = MOLTEN
			elseif d.Name == "Pall" then
				d.LightInfluence, d.LightEmission = 0.5, 0
				d.Color = CS({ 0, "B0643A", 0.25, "7A5E50", 1, "565458" })
			end
		end
	end
	local function att(id, cf)
		local a = Instance.new("Attachment")
		a.Name, a.CFrame, a.Parent = "G_Real" .. id, cf, root
		return a
	end
	local function emitter(parent, id, delay, count, duration, props)
		local e = Instance.new("ParticleEmitter")
		e.Name, e.Enabled, e.Rate = id, false, 0
		for k, v in props do
			e[k] = v
		end
		e:SetAttribute("EmitDelay", delay)
		e:SetAttribute("EmitCount", count)
		e:SetAttribute("EmitDuration", duration)
		e.Parent = parent
	end
	local function smoke(props)
		local base = {
			Texture = PUFF,
			FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
			FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
			LightEmission = 0,
			LightInfluence = 0.55, -- the lamps of the fire really light it, from the side they are on
			Rotation = NumberRange.new(0, 360),
			RotSpeed = NumberRange.new(-14, 14),
		}
		for k, v in props do
			base[k] = v
		end
		return base
	end

	for i = 1, 8 do -- smoke follows every sheet of fire that is thrown out: same path, a moment later, and it stays
		local a = (i - 0.5) / 8 * math.pi * 2
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		emitter(
			att("Follow" .. i, CFrame.lookAt(out * 9 * s.r + Vector3.new(0, 7, 0), out * 40 + Vector3.new(0, 19, 0))),
			"Follow",
			s.burst + 0.28,
			1,
			s.stop - s.burst + 0.3,
			smoke({
				EmissionDirection = Enum.NormalId.Front,
				Rate = 2,
				Lifetime = NumberRange.new(2.2, 3.4),
				Speed = NumberRange.new(40 * s.r, 88 * s.r),
				Drag = 1.7,
				Acceleration = Vector3.new(1.5, 9, 0),
				SpreadAngle = Vector2.new(16, 12),
				ZOffset = -2,
				Color = CS({ 0, "D87A40", 0.14, "9A6248", 0.4, "6E625E", 1, "5A5A60" }),
				Size = grow({ 0, 11, 0.3, 26, 1, 44 }, s.r),
				Transparency = NS({ 0, 1, 0.1, 0.35, 0.45, 0.5, 0.75, 0.74, 1, 1 }),
			})
		)
	end
	-- what is left burning feeds one column
	emitter(
		att("Column", CFrame.new(0, 5, 0)),
		"Column",
		s.stop - 0.5,
		2,
		s.last - 3.3 - s.stop + 0.5,
		smoke({
			EmissionDirection = Enum.NormalId.Top,
			Rate = 7,
			Lifetime = NumberRange.new(2.5, 3.3),
			Speed = NumberRange.new(13, 24),
			Drag = 0.25,
			Acceleration = Vector3.new(2.4, 1, 0),
			SpreadAngle = Vector2.new(13, 13),
			Color = CS({ 0, "C8703C", 0.16, "8A6250", 0.45, "68605E", 1, "565860" }),
			Size = grow({ 0, 10, 0.3, 20, 1, 42 }, s.r),
			Transparency = NS({ 0, 1, 0.12, 0.42, 0.5, 0.58, 1, 1 }),
		})
	)
	-- a floor is a dull mirror: it glows under the fire, and further out than any PointLight reaches (60 studs)
	local function pool(id, from, till, size, clear, colour)
		emitter(att(id, CFrame.new(0, 0.3, 0)), id, from, 1, till - from, {
			Texture = GLOW,
			Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
			EmissionDirection = Enum.NormalId.Top,
			Speed = NumberRange.new(0.02),
			LockedToPart = true,
			LightEmission = 1,
			LightInfluence = 0,
			Color = ColorSequence.new(Color3.fromHex(colour)),
			Rate = 7,
			Lifetime = NumberRange.new(0.35, 0.6),
			Rotation = NumberRange.new(0, 360),
			Size = NS({ 0, size * s.r, 1, size * s.r * 1.08 }),
			Transparency = NS({ 0, 1, 0.5, clear, 1, 1 }),
		})
	end
	pool("Pool", s.from, s.stop + 0.1, 190, 0.88, "FF7E30")
	pool("PoolLow", s.stop, s.fade, 105, 0.9, "FF4E1A")
	table.insert(report, name)
end
return "smoke, floor light and cooling added to " .. table.concat(report, ", ")
