-- Run in edit mode. Makes ReplicatedStorage.VFX.Ironheel (template) and the tool. Safe to run again. Needs the module IronHeel.
-- Every picture is one of the shared ones that are already on Roblox: nothing to upload.
local vfx = game:GetService("ReplicatedStorage").VFX
local NAME = "Ironheel"
local T = {
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Puff = "rbxassetid://122557459397821", -- 4x4, one shot
	Shock = "rbxassetid://132912114329203",
	Crater = "rbxassetid://118105077930444",
}
local fresh = vfx.IronHeel:Clone() -- require() keeps the first version it saw, so read a copy
fresh.Parent = vfx
local t = require(fresh).T
fresh:Destroy()
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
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
local function R(a, b)
	return NumberRange.new(a, b or a)
end
local old = vfx:FindFirstChild(NAME)
if old then
	old:Destroy() -- only ever this script's own output
end
local model = Instance.new("Model")
model.Name = NAME
model:SetAttribute("Length", t.length)
local root = Instance.new("Part")
root.Name, root.Size, root.Anchored, root.Transparency = "Root", Vector3.one, true, 1
root.CanCollide, root.CanTouch, root.CanQuery, root.CastShadow = false, false, false, false
root.CFrame, root.Parent = CFrame.identity, model
model.PrimaryPart = root
local function att(name, cf)
	local a = Instance.new("Attachment")
	a.Name, a.CFrame, a.Parent = name, cf or CFrame.identity, root
	return a
end
local function emitter(parent, name, when, props)
	local e = Instance.new("ParticleEmitter")
	e.Name, e.Enabled, e.Rate, e.LightInfluence, e.LightEmission, e.Speed = name, false, 0, 0, 1, R(0)
	for key, value in props do
		e[key] = value
	end
	e:SetAttribute("EmitDelay", when[1])
	e:SetAttribute("EmitCount", when.count)
	e:SetAttribute("EmitDuration", when.duration)
	e.Parent = parent
	return e
end
local ALL = Vector2.new(180, 180)
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local HOT = CS({ 0, "FFFFFF", 0.25, "FFD9A0", 0.6, "FF8A34", 1, "8A2408" })
local DUST = CS({ 0, "B9AFA4", 0.4, "857C74", 1, "4A4643" })
local function puff(props)
	props.Texture = T.Puff
	props.FlipbookLayout, props.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
	props.LightEmission, props.LightInfluence = props.LightEmission or 0.04, 0.55
	props.Rotation, props.RotSpeed, props.Color = R(0, 360), R(-20, 20), props.Color or DUST
	return props
end
local function spark(props) -- iron on a grindstone: thin, fast, falling, cooling
	props.Texture, props.Orientation, props.Rotation, props.Color = T.Fil, Enum.ParticleOrientation.VelocityParallel, R(-90), HOT
	props.Transparency, props.Brightness = NS({ 0, 0, 0.7, 0.15, 1, 1 }), 2
	return props
end

-- ===== the start =====
emitter(att("Start_Dust", CFrame.new(0, 0.5, 0)), "Dust", { t.dash, count = 8 }, puff({
	EmissionDirection = Enum.NormalId.Back,
	Lifetime = R(0.5, 1),
	Speed = R(6, 22),
	Drag = 3.4,
	SpreadAngle = Vector2.new(50, 14),
	Size = NS({ 0, 0.9, 0.3, 2.6, 1, 4.6 }),
	Transparency = NS({ 0, 1, 0.08, 0.5, 0.5, 0.76, 1, 1 }),
}))

-- ===== the blows: each a little heavier than the one before =====
for i = 1, 6 do
	local at, power = t.hits[i], ({ 0.6, 0.85, 1.1, 1.35, 1.35, 1.7 })[i]
	-- where the target is thrown: on, on, to the left, on, up, down
	local way = ({ CFrame.identity, CFrame.identity, CFrame.Angles(0, 0.9, 0), CFrame.identity, CFrame.Angles(1.35, 0, 0), CFrame.Angles(-1.4, 0, 0) })[i]
	local s = att("Hit" .. i, way)
	emitter(s, "Glare", { at, count = 1 }, {
		Texture = T.Glow,
		Color = CS({ 0, "FFFFFF", 0.4, "FFD6A0", 1, "FF7A2C" }),
		Lifetime = R(0.12),
		Size = NS({ 0, 1 * power, 0.3, 2.3 * power, 1, 3 * power }),
		Transparency = NS({ 0, 0.05, 0.35, 0.4, 1, 1 }),
		Brightness = 1.4,
		ZOffset = -0.6,
	})
	for k = 1, 2 do -- a short crossed glint
		emitter(s, "Glint" .. k, { at, count = 1 }, {
			Texture = T.Fil,
			Color = HOT,
			Lifetime = R(0.13),
			Rotation = R(k * 90 + i * 23),
			Size = NS({ 0, 1, 0.35, (k == 1 and 5 or 2.6) * power, 1, 1 }),
			Transparency = NS({ 0, 0, 0.5, 0.2, 1, 1 }),
			Brightness = 2,
			ZOffset = 0.3,
		})
	end
	emitter(s, "Ring", { at, count = 1 }, { -- the air is pushed out across the blow
		Texture = T.Shock,
		Color = CS({ 0, "FFFFFF", 1, "D8C4B0" }),
		Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
		EmissionDirection = Front,
		SpreadAngle = Vector2.zero,
		Speed = R(3),
		Lifetime = R(0.24 + 0.05 * i),
		Size = NS({ 0, 0.8, 0.3, 5.2 * power, 1, 8 * power }),
		Transparency = NS({ 0, 0.35, 0.5, 0.65, 1, 1 }),
	})
	emitter(s, "Sparks", { at, count = math.floor(9 * power + 3) }, spark({
		EmissionDirection = Front,
		Lifetime = R(0.18, 0.55),
		Speed = R(14, 46 * power),
		Drag = 2.2,
		SpreadAngle = Vector2.new(58, 58),
		Acceleration = Vector3.new(0, -55, 0),
		Size = NS({ 0, 0.9 * power, 0.6, 0.6 * power, 1, 0.1 }),
	}))
	emitter(s, "Breath", { at, count = i > 2 and 5 or 3 }, puff({ -- dust beaten out of the target
		EmissionDirection = Front,
		Lifetime = R(0.35, 0.8),
		Speed = R(6, 26 * power),
		Drag = 4,
		SpreadAngle = Vector2.new(46, 46),
		Size = NS({ 0, 0.7, 0.3, 2 * power, 1, 3.6 * power }),
		Transparency = NS({ 0, 1, 0.08, 0.42, 0.5, 0.72, 1, 1 }),
	}))
end
-- the back kick: its heels plough over the floor
emitter(att("PreyFloor1"), "Skid", { t.hits[4] + 0.04, duration = 0.5 }, puff({
	EmissionDirection = Top,
	Rate = 26,
	Lifetime = R(0.35, 0.85),
	Speed = R(2, 9),
	Drag = 2,
	SpreadAngle = Vector2.new(70, 70),
	Size = NS({ 0, 0.8, 0.3, 2.6, 1, 5 }),
	Transparency = NS({ 0, 1, 0.1, 0.45, 0.5, 0.74, 1, 1 }),
}))
emitter(att("PreyFloor2"), "SkidSparks", { t.hits[4] + 0.04, duration = 0.42 }, spark({
	EmissionDirection = Enum.NormalId.Back,
	Rate = 70,
	Lifetime = R(0.15, 0.45),
	Speed = R(10, 34),
	SpreadAngle = Vector2.new(40, 30),
	Acceleration = Vector3.new(0, -60, 0),
	Size = NS({ 0, 0.8, 1, 0.1 }),
}))

-- ===== the heel drives it into the floor =====
local B = t.slam
emitter(att("G_Crater", CFrame.new(0, 0.14, 0)), "Crater", { B, count = 1 }, {
	Texture = T.Crater,
	Color = CS({ 0, "FF7A40", 0.08, "FF6426", 0.35, "B03A0C", 0.7, "3A140A", 1, "180C0A" }),
	Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
	EmissionDirection = Top,
	SpreadAngle = Vector2.zero,
	Speed = R(0.05),
	LockedToPart = true,
	Rotation = R(35),
	Lifetime = R(3.4),
	Size = NS({ 0, 8, 0.03, 19, 1, 20 }),
	Transparency = NS({ 0, 0, 0.7, 0.15, 1, 1 }),
	Brightness = 1.3,
	LightEmission = 0.3,
})
for i, o in { { 26, 0.34 }, { 40, 0.6 } } do
	emitter(att("G_Ring" .. i, CFrame.new(0, 0.5, 0)), "Ring", { B + (i - 1) * 0.05, count = 1 }, {
		Texture = T.Shock,
		Color = CS({ 0, "FFFFFF", 1, "D8C4B0" }),
		Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
		EmissionDirection = Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Lifetime = R(o[2]),
		Size = NS({ 0, 3, 0.35, o[1] * 0.75, 1, o[1] }),
		Transparency = NS({ 0, 0.2, 0.5, 0.55, 1, 1 }),
	})
end
emitter(att("G_Glare", CFrame.new(0, 1.2, 0)), "Glare", { B, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 0.4, "FFD6A0", 1, "FF7A2C" }),
	Lifetime = R(0.22),
	Size = NS({ 0, 5, 0.3, 13, 1, 17 }),
	Transparency = NS({ 0, 0.05, 0.3, 0.5, 1, 1 }),
	Brightness = 1.6,
	ZOffset = 2,
})
emitter(att("G_Sparks", CFrame.new(0, 0.6, 0)), "Sparks", { B, count = 46 }, spark({
	EmissionDirection = Top,
	Lifetime = R(0.4, 1.2),
	Speed = R(20, 80),
	Drag = 1.5,
	SpreadAngle = Vector2.new(76, 76),
	Acceleration = Vector3.new(0, -62, 0),
	Size = NS({ 0, 1.5, 0.6, 0.9, 1, 0.1 }),
}))
for i = 1, 12 do -- dust runs out low over the floor and settles
	local a = (i - 0.5) / 12 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	emitter(att("G_Roll" .. i, CFrame.lookAt(dir * 2 + Vector3.new(0, 0.8, 0), dir * 30 + Vector3.new(0, 3.4, 0))), "Roll", { B + 0.02, count = 3 }, puff({
		EmissionDirection = Front,
		Lifetime = R(0.6, 1.15), -- gone before the camera walks in: near the lens this dust is the heaviest thing here
		Speed = R(16, 58),
		Drag = 3,
		SpreadAngle = Vector2.new(14, 5),
		Size = NS({ 0, 1.4, 0.2, 4.4, 1, 7 }),
		Transparency = NS({ 0, 1, 0.06, 0.4, 0.45, 0.7, 1, 1 }),
		ZOffset = 1,
	}))
end
emitter(att("G_Column", CFrame.new(0, 1, 0)), "Column", { B + 0.03, count = 9 }, puff({
	EmissionDirection = Top,
	Lifetime = R(0.9, 1.6),
	Speed = R(8, 34),
	Drag = 2.6,
	SpreadAngle = Vector2.new(24, 24),
	Size = NS({ 0, 2, 0.3, 5.5, 1, 10 }),
	Transparency = NS({ 0, 1, 0.08, 0.42, 0.5, 0.72, 1, 1 }),
	ZOffset = -1,
}))
emitter(att("G_Embers", CFrame.new(0, 0.6, 0)), "Embers", { B + 0.3, duration = 1.9 }, {
	Texture = T.Glow,
	Color = HOT,
	EmissionDirection = Top,
	Rate = 16,
	Lifetime = R(0.7, 1.6),
	Speed = R(1.5, 6),
	SpreadAngle = Vector2.new(60, 60),
	Acceleration = Vector3.new(0, 1.5, 0),
	Size = NS({ 0, 0.05, 0.2, 0.2, 1, 0.03 }),
	Transparency = NS({ 0, 0, 0.6, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx

local pack = game:GetService("StarterPack")
if not pack:FindFirstChild(NAME) then
	local tool = pack:FindFirstChild("Moonsever"):Clone()
	tool.Name, tool.Parent = NAME, pack
end
local problems = player.check(model)
local count, shots = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		shots += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %s"):format(NAME, player.duration(model), count, shots, #problems == 0 and "check ok" or table.concat(problems, "\n"))
