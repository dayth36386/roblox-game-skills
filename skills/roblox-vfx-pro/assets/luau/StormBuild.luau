-- Run in edit mode. Makes the particle template ReplicatedStorage.VFX.StormlarkLance for the module StormLance. Safe to run again.
-- Uses only pictures that other skills already uploaded; no meshes.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "StormlarkLance"
local T = {
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Shock = "rbxassetid://132912114329203",
	Puff = "rbxassetid://122557459397821",
	Arcs = "rbxassetid://117266475730698",
}
local fresh = vfx.StormLance:Clone() -- require() keeps the first version it saw, so read a copy
local lib = require(fresh)
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
local t = lib.T

-- ===== helpers =====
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
local function part(name, size, shape)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Anchored, p.Transparency = name, size, true, 1
	p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = false, false, false, false
	if shape then
		p.Shape = shape
	end
	p.CFrame, p.Parent = CFrame.identity, model
	return p
end
local root = part("Root", Vector3.one)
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
local VP, VL = Enum.ParticleOrientation.VelocityPerpendicular, Enum.ParticleOrientation.VelocityParallel
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local BLUE = CS({ 0, "F6FBFF", 0.35, "B9DAF4", 1, "4F82C4" })
local DUST = CS({ 0, "DCE9F6", 0.12, "A9B7CA", 0.5, "76808F", 1, "3E434D" })
local LIT = CS({ 0, "F2FAFF", 0.3, "8CC4F2", 0.7, "3E7CBE", 1, "1E3E6C" }) -- dust close to the light
local function flat(size, life, alpha, way)
	return {
		Texture = T.Shock,
		Orientation = VP,
		EmissionDirection = way or Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Color = BLUE,
		Lifetime = R(life),
		Rotation = R(0, 360),
		Size = size,
		Transparency = alpha,
	}
end
local function puff(props)
	props.Texture = T.Puff
	props.FlipbookLayout, props.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
	props.LightEmission, props.LightInfluence = 0.04, 0.08
	props.ZOffset = props.ZOffset or 4 -- towards the camera, or the floor cuts them off in a straight line
	props.Rotation, props.Color = R(0, 360), DUST
	return props
end
local function glowing(props)
	props = puff(props)
	props.Color, props.LightEmission = LIT, 0.45
	return props
end
local function needle(props)
	props.Texture, props.Orientation, props.Rotation, props.Color = T.Fil, VL, R(-90), BLUE
	return props
end

-- ===== in the hand =====
local orb = att("Orb")
local HOLD = t.squeeze - t.form
local function arcs(size, rate) -- small crackle round a point
	return {
		Texture = T.Arcs,
		FlipbookLayout = Enum.ParticleFlipbookLayout.Grid2x2,
		FlipbookMode = Enum.ParticleFlipbookMode.Random,
		Color = CS({ 0, "F4F9FF", 1, "5A9CFF" }),
		Rate = rate,
		Lifetime = R(0.05, 0.1),
		LockedToPart = true,
		Rotation = R(0, 360),
		Size = size,
		Transparency = NS({ 0, 0.15, 0.5, 0.35, 1, 1 }),
		Brightness = 1.6,
	}
end
emitter(orb, "Crackle", { t.form, duration = HOLD }, arcs(NS({ 0, 3.0, 1, 4.6 }), 16))
emitter(orb, "Heart", { t.form, duration = HOLD }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "9CC8FF" }),
	Rate = 30,
	Lifetime = R(0.09),
	LockedToPart = true,
	Size = NS({ 0, 1.1, 1, 1.5 }),
	Transparency = NS({ 0, 0.2, 1, 0.7 }),
	Brightness = 2,
	ZOffset = 0.6,
})
emitter(orb, "Halo", { t.form + 0.1, duration = HOLD }, {
	Texture = T.Glow,
	Color = CS({ 0, "6FB0FF", 1, "2F6BFF" }),
	Rate = 24,
	Lifetime = R(0.16),
	LockedToPart = true,
	Size = NS({ 0, 6, 1, 8.5 }),
	Transparency = NS({ 0, 1, 0.5, 0.8, 1, 1 }),
	ZOffset = -1.5,
})
emitter(
	orb,
	"Spits",
	{ 0.6, duration = t.hit - 0.6 },
	needle({ -- hot specks that jump out and fall
		Rate = 34,
		Lifetime = R(0.25, 0.6),
		Speed = R(8, 26),
		Drag = 1.5,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -46, 0),
		Size = NS({ 0, 0.8, 1, 0.15 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.4,
	})
)
local feet = att("Feet", CFrame.new(0, 0.4, 0))
emitter(
	feet,
	"Stir",
	{ 0.6, duration = t.draw - 0.6 },
	puff({ -- floor dust pushed away by the charge
		EmissionDirection = Front,
		Rate = 16,
		Lifetime = R(0.9, 1.5),
		Speed = R(10, 24),
		Drag = 2,
		SpreadAngle = Vector2.new(4, 180),
		Size = NS({ 0, 2.5, 1, 10 }),
		Transparency = NS({ 0, 1, 0.15, 0.7, 0.5, 0.82, 1, 1 }),
	})
)
for i, when in lib.SKY_HITS do
	emitter(orb, "Struck" .. i, { when, count = 1 }, {
		Texture = T.Glow,
		Color = CS({ 0, "FFFFFF", 1, "6AA8FF" }),
		Lifetime = R(0.16),
		LockedToPart = true,
		Size = NS({ 0, 5 + i, 1, 11 + 2 * i }),
		Transparency = NS({ 0, 0.35, 0.4, 0.7, 1, 1 }),
		Brightness = 1.6,
		ZOffset = 1,
	})
	emitter(
		feet,
		"Puffed" .. i,
		{ when, count = 5 },
		puff({
			EmissionDirection = Front,
			Lifetime = R(0.7, 1.2),
			Speed = R(12, 26),
			Drag = 3,
			SpreadAngle = Vector2.new(8, 180),
			Size = NS({ 0, 2, 0.3, 6, 1, 11 }),
			Transparency = NS({ 0, 1, 0.08, 0.6, 0.5, 0.76, 1, 1 }),
		})
	)
end
-- ===== the dash =====
emitter(
	feet,
	"KickDust",
	{ t.dash, count = 18 },
	puff({
		EmissionDirection = Front,
		Lifetime = R(0.8, 1.4),
		Speed = R(12, 32),
		Drag = 3,
		SpreadAngle = Vector2.new(8, 180),
		Size = NS({ 0, 3, 0.3, 7, 1, 12 }),
		Transparency = NS({ 0, 1, 0.08, 0.45, 0.5, 0.68, 1, 1 }),
	})
)
emitter(
	orb,
	"Wake",
	{ t.dash, duration = t.hit - t.dash },
	puff({
		Rate = 90,
		Lifetime = R(0.7, 1.3),
		Speed = R(2, 9),
		Drag = 2,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 2, 0.3, 5, 1, 10 }),
		Transparency = NS({ 0, 1, 0.08, 0.55, 0.5, 0.76, 1, 1 }),
	})
)
-- ===== through the target =====
local GRIND = t.squeeze - t.hit
local hit = att("Hit") -- looks back at the caster
emitter(hit, "Flash", { t.hit, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "4C94FF" }),
	Lifetime = R(0.2),
	LockedToPart = true,
	Size = NS({ 0, 10, 0.3, 20, 1, 26 }),
	Transparency = NS({ 0, 0.1, 0.4, 0.6, 1, 1 }),
	Brightness = 2,
	ZOffset = 3,
})
emitter(hit, "Glow", { t.hit, duration = GRIND }, {
	Texture = T.Glow,
	Color = CS({ 0, "78B4FF", 1, "2F6BFF" }),
	Rate = 26,
	Lifetime = R(0.12, 0.2),
	LockedToPart = true,
	Size = NS({ 0, 12, 1, 18 }),
	Transparency = NS({ 0, 1, 0.5, 0.74, 1, 1 }),
	ZOffset = -2,
})
emitter(hit, "Crackle", { t.hit, duration = GRIND }, arcs(NS({ 0, 9, 1, 13 }), 18))
emitter(
	hit,
	"Sparks",
	{ t.hit, count = 26, duration = GRIND },
	needle({ -- blown back past the caster
		EmissionDirection = Front,
		Rate = 90,
		Lifetime = R(0.3, 0.7),
		Speed = R(30, 110),
		Drag = 2.2,
		SpreadAngle = Vector2.new(75, 75),
		Acceleration = Vector3.new(0, -60, 0),
		Size = NS({ 0, 1.9, 1, 0.3 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.4,
	})
)
emitter(
	hit,
	"Smoke",
	{ t.hit + 0.04, duration = GRIND },
	puff({
		EmissionDirection = Enum.NormalId.Back,
		Rate = 26,
		Lifetime = R(0.9, 1.6),
		Speed = R(20, 60),
		Drag = 2.2,
		SpreadAngle = Vector2.new(35, 35),
		Size = NS({ 0, 3, 1, 15 }),
		Transparency = NS({ 0, 1, 0.1, 0.62, 0.5, 0.78, 1, 1 }),
	})
)
-- ===== the flock breaks out =====
emitter(hit, "BreakFlash", { t.burst, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "4C94FF" }),
	Lifetime = R(0.28),
	LockedToPart = true,
	Size = NS({ 0, 16, 0.3, 36, 1, 46 }),
	Transparency = NS({ 0, 0.5, 0.35, 0.72, 1, 1 }),
	Brightness = 1,
	ZOffset = 6,
})
emitter(
	hit,
	"BreakVapour",
	{ t.burst + 0.02, count = 22 },
	glowing({
		Lifetime = R(0.7, 1.3),
		Speed = R(20, 62),
		Drag = 3,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 4, 0.25, 11, 1, 20 }),
		Transparency = NS({ 0, 1, 0.06, 0.5, 0.45, 0.74, 1, 1 }),
	})
)
emitter(hit, "Feathers", { t.burst, count = 40, duration = 0.8 }, { -- sparks that drift down after the birds
	Texture = T.Glow,
	Color = BLUE,
	Rate = 50,
	Lifetime = R(1.0, 2.0),
	Speed = R(14, 52),
	Drag = 1.6,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 6, 0),
	Size = NS({ 0, 0.9, 1, 0.1 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
	Brightness = 2,
})
for i = 1, 4 do -- the flock lights the air it flies through
	emitter(att("Flock" .. i), "Light", { t.burst + 0.1, duration = 1.7 }, {
		Texture = T.Glow,
		Color = CS({ 0, "7FB2FF", 1, "2F62E0" }),
		Rate = 14,
		Lifetime = R(0.25),
		Size = NS({ 0, 26, 1, 40 }),
		Transparency = NS({ 0, 1, 0.5, 0.86, 1, 1 }),
		ZOffset = -6,
	})
end
-- ===== the cloud =====
for i = 1, 24 do -- StormLance carries these slowly round
	local seat = att("Swirl" .. i)
	seat:SetAttribute("Index", i)
	seat:SetAttribute("K", ((i - 0.5) / 24) ^ 0.7)
	local cloud = puff({
		Rate = 1.8,
		Lifetime = R(2.4, 3.6),
		Speed = R(1, 5),
		SpreadAngle = Vector2.new(180, 40),
		RotSpeed = R(-12, 12),
		Size = NS({ 0, 36, 0.4, 56, 1, 74 }),
		Transparency = NS({ 0, 1, 0.1, 0.3, 0.65, 0.36, 1, 1 }),
	})
	cloud.Color = CS({ 0, "5A6880", 0.4, "434E62", 1, "262C38" })
	emitter(seat, "Cloud", { 0.02, count = 2, duration = t.strike + 1.2 }, cloud)
end
local sky = att("Top")
for i = 1, 5 do -- lightning inside it, seen only as patches of light
	local a = i / 5 * math.pi * 2
	local seat = att("Top" .. i, CFrame.new())
	seat:SetAttribute("Offset", Vector3.new(math.cos(a) * 34, 0, math.sin(a) * 34))
	emitter(seat, "Sheet", { 0.4 + 0.13 * i, duration = t.strike + 1.6 }, {
		Texture = T.Glow,
		Color = CS({ 0, "CFE2FF", 1, "4E7FE0" }),
		Rate = 3.2,
		Lifetime = R(0.12, 0.3),
		Speed = R(60, 200),
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 44, 0.5, 70, 1, 60 }),
		Transparency = NS({ 0, 1, 0.15, 0.4, 0.4, 0.75, 0.55, 0.5, 1, 1 }),
		ZOffset = 42,
	})
end
emitter(sky, "Open", { t.strike, count = 2 }, {
	Texture = T.Glow,
	Color = CS({ 0, "F2F8FF", 1, "4C8CFF" }),
	Lifetime = R(0.45, 0.7),
	LockedToPart = true,
	Size = NS({ 0, 90, 0.3, 150, 1, 170 }),
	Transparency = NS({ 0, 0.35, 0.3, 0.7, 0.45, 0.55, 1, 1 }),
	ZOffset = 26,
})
-- ===== the great strike =====
local STRIKE = t.strike
local low = att("G_Low", CFrame.new(0, 5, 0))
emitter(low, "Flash", { STRIKE, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "5C9CFF" }),
	Lifetime = R(0.35),
	LockedToPart = true,
	Size = NS({ 0, 34, 0.3, 78, 1, 96 }),
	Transparency = NS({ 0, 0.1, 0.35, 0.55, 1, 1 }),
	Brightness = 2,
	ZOffset = 12,
})
emitter(
	low,
	"Vapour",
	{ STRIKE + 0.02, count = 18 },
	glowing({
		Lifetime = R(1.0, 1.9),
		Speed = R(40, 130),
		Drag = 3,
		SpreadAngle = Vector2.new(100, 100),
		Size = NS({ 0, 9, 0.25, 24, 1, 44 }),
		Transparency = NS({ 0, 1, 0.05, 0.35, 0.45, 0.64, 1, 1 }),
		ZOffset = 8,
	})
)
emitter(
	low,
	"Sparks",
	{ STRIKE + 0.01, count = 80 },
	needle({
		Lifetime = R(0.7, 1.7),
		Speed = R(60, 210),
		Drag = 1.4,
		SpreadAngle = Vector2.new(80, 80),
		Acceleration = Vector3.new(0, -90, 0),
		Size = NS({ 0, 4, 0.6, 2.6, 1, 0.4 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.4,
	})
)
local ground = att("G_Ring", CFrame.new(0, 0.35, 0))
emitter(ground, "Front", { STRIKE, count = 1 }, flat(NS({ 0, 14, 0.4, 170, 1, 240 }), 0.8, NS({ 0, 0.45, 0.4, 0.76, 1, 1 })))
for i = 1, 14 do -- dust rolls out along the floor
	local a = (i - 0.5) / 14 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("G_Surge" .. i, CFrame.lookAt(dir * 30 + Vector3.new(0, 7, 0), dir * 80 + Vector3.new(0, 15, 0)))
	emitter(
		seat,
		"Dust",
		{ STRIKE + 0.06, count = 3 },
		puff({
			EmissionDirection = Front,
			Lifetime = R(1.8, 3.4),
			Speed = R(40, 120),
			Drag = 2.3,
			SpreadAngle = Vector2.new(12, 10),
			Size = NS({ 0, 7, 0.2, 18, 1, 40 }),
			Transparency = NS({ 0, 1, 0.05, 0.45, 0.5, 0.7, 1, 1 }),
		})
	)
end
emitter(
	att("G_Smoke", CFrame.new(0, 3, 0)),
	"Rise",
	{ STRIKE + 0.35, duration = 2.0 },
	puff({ -- the ground smokes afterwards
		Rate = 13,
		Lifetime = R(1.4, 2.4),
		Speed = R(10, 26),
		Drag = 0.6,
		SpreadAngle = Vector2.new(28, 28),
		Size = NS({ 0, 7, 1, 30 }),
		Transparency = NS({ 0, 1, 0.15, 0.6, 0.5, 0.76, 1, 1 }),
	})
)
emitter(att("G_Motes", CFrame.new(0, 4, 0)), "Motes", { STRIKE + 0.2, count = 40, duration = 1.8 }, {
	Texture = T.Glow,
	Color = BLUE,
	Rate = 22,
	Lifetime = R(1.1, 2.0),
	Speed = R(10, 60),
	Drag = 1.3,
	SpreadAngle = Vector2.new(85, 85),
	Acceleration = Vector3.new(0, 4, 0),
	Size = NS({ 0, 1.5, 1, 0.2 }),
	Transparency = NS({ 0, 0, 0.7, 0.25, 1, 1 }),
	Brightness = 2,
})

model.Parent = vfx
fresh:Destroy()
local problems = player.check(model)
local count, burst = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		burst += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %s"):format(
	NAME,
	player.duration(model),
	count,
	burst,
	#problems == 0 and "check ok" or table.concat(problems, "\n")
)
