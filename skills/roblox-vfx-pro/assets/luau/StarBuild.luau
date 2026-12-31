-- Example build: a giant ball of energy gathered from all around, thrown and burst. Run in edit mode.
-- Makes ReplicatedStorage.VFX.GenesisStar. StarBomb moves the ball; times here match its options.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "GenesisStar"
local FORM, THROW, LAND, BOOM = 0.6, 4.8, 6.1, 7.2
local T = {
	Corona = "rbxassetid://97473696509201",
	Crater = "rbxassetid://118105077930444",
	Burst1 = "rbxassetid://92950401396917",
	Burst2 = "rbxassetid://103152347261089",
	Burst3 = "rbxassetid://109616782016859",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Shock = "rbxassetid://132912114329203",
	Rays = "rbxassetid://81016748378633",
	Arcs = "rbxassetid://117266475730698",
	Swirl = "rbxassetid://124010948065981",
	Puff = "rbxassetid://122557459397821",
}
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
local function part(name, size)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Anchored, p.Transparency = name, size, true, 1
	p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = false, false, false, false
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
	e.Name, e.Enabled, e.Rate, e.LightInfluence, e.LightEmission = name, false, 0, 0, 1
	e.Speed = R(0)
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
local G2, G4 = Enum.ParticleFlipbookLayout.Grid2x2, Enum.ParticleFlipbookLayout.Grid4x4
local One, Rand = Enum.ParticleFlipbookMode.OneShot, Enum.ParticleFlipbookMode.Random
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local BLUE = CS({ 0, "E6F8FF", 0.35, "6CC8FF", 1, "1450FF" })

-- ===== gather =====
local feet = att("Feet", CFrame.new(0, 0.15, 0))
local ball = att("Ball")
local field = part("Field", Vector3.new(170, 1, 170))
local function onBall(name, from, to, scale, props) -- one sprite that keeps the size of the ball
	local p = { Lifetime = R(to - from), LockedToPart = true, Rotation = R(0, 360) }
	for k, v in props do
		p[k] = v
	end
	emitter(ball, name, { from, count = 1 }, p):SetAttribute("BallScale", scale)
end
onBall(
	"Corona",
	FORM,
	BOOM,
	1.74,
	{ -- rim painted at .56 of the sprite, so 1 / .56 puts it on the skin; the ball hides the inside
		Texture = T.Corona,
		RotSpeed = R(16),
		Color = CS({ 0, "FFFFFF", 1, "D8F2FF" }),
		Transparency = NS({ 0, 1, 0.05, 0.1, 1, 0 }),
		Brightness = 1.8,
	}
)
onBall("CoronaBack", FORM, BOOM, 2.05, {
	Texture = T.Corona,
	RotSpeed = R(-24),
	ZOffset = -6,
	Transparency = NS({ 0, 1, 0.05, 0.3, 1, 0.1 }),
	Brightness = 1.4,
})
onBall("Halo", FORM, BOOM, 3.1, {
	Texture = T.Glow,
	ZOffset = -8,
	Color = CS({ 0, "2E7BFF", 1, "8FD4FF" }),
	Transparency = NS({ 0, 1, 0.05, 0.45, 0.85, 0.35, 1, 0.1 }),
})
onBall("Heart", FORM, BOOM, 1.3, { -- hot middle over the skin, so the ball reads as light and not as a painted planet
	Texture = T.Glow,
	ZOffset = 17,
	Color = CS({ 0, "BFE8FF", 1, "FFFFFF" }),
	Transparency = NS({ 0, 1, 0.05, 0.4, 0.8, 0.5, 1, 0 }),
})
emitter(ball, "Crackle", { 2, duration = BOOM - 2.1 }, {
	Texture = T.Arcs,
	FlipbookLayout = G2,
	FlipbookMode = Rand,
	Color = CS({ 0, "FFFFFF", 1, "58B4FF" }),
	Rate = 9,
	Lifetime = R(0.08, 0.14),
	Rotation = R(0, 360),
	LockedToPart = true,
	ZOffset = 16,
	Size = NS({ 0, 15, 1, 20 }),
	Transparency = NS({ 0, 0.2, 1, 0.7 }),
	Brightness = 1.4,
})
emitter(field, "Motes", { 0.3, duration = THROW - 0.9 }, { -- the land gives up its light
	Texture = T.Glow,
	Color = CS({ 0, "DFF5FF", 1, "4AA6FF" }),
	Rate = 75,
	EmissionDirection = Top,
	Lifetime = R(1.6, 2.8),
	Speed = R(3, 11),
	Acceleration = Vector3.new(0, 5, 0),
	SpreadAngle = Vector2.new(14, 14),
	Size = NS({ 0, 0.2, 0.3, 1.1, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.2, 0.1, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
for i, v in { { 0.6, 60, -60, 0.6 }, { 1.4, 30, -130, 0.35 } } do
	emitter(feet, "Swirl" .. i, { v[1], count = 1 }, {
		Texture = T.Swirl,
		Orientation = VP,
		EmissionDirection = Top,
		Speed = R(0.05),
		LockedToPart = true,
		Color = CS({ 0, "2A6CE0", 1, "9BDCFF" }),
		Lifetime = R(THROW - v[1]),
		RotSpeed = R(v[3]),
		Size = NS({ 0, v[2], 0.88, v[2] * 0.85, 1, v[2] * 0.4 }),
		Transparency = NS({ 0, 1, 0.3, 0.3 + v[4], 0.9, v[4], 1, 1 }),
	})
end
emitter(feet, "Lift", { 0.8, duration = THROW - 1.4 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.3,
	Color = CS({ 0, "8CA6C8", 1, "4A5468" }),
	Rate = 9,
	Lifetime = R(1.2, 1.8),
	Speed = R(16, 34),
	Drag = 3,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(86, 86),
	Rotation = R(0, 360),
	Size = NS({ 0, 3, 1, 10 }),
	Transparency = NS({ 0, 1, 0.2, 0.72, 1, 1 }),
})

-- ===== throw =====
emitter(feet, "Shove", { THROW, count = 16 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.25,
	Color = CS({ 0, "BFD8F4", 0.3, "7C8CA6", 1, "3E4452" }),
	Lifetime = R(1.1, 1.9),
	Speed = R(26, 56),
	Drag = 3,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(88, 88),
	Rotation = R(0, 360),
	Size = NS({ 0, 3, 0.3, 9, 1, 17 }),
	Transparency = NS({ 0, 1, 0.08, 0.45, 0.6, 0.7, 1, 1 }),
})
emitter(feet, "ShoveRing", { THROW, count = 1 }, {
	Texture = T.Shock,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = CS({ 0, "FFFFFF", 1, "4FA4FF" }),
	Lifetime = R(0.7),
	Size = NS({ 0, 6, 0.4, 56, 1, 76 }),
	Transparency = NS({ 0, 0.2, 0.4, 0.55, 1, 1 }),
})
emitter(ball, "Tail", { THROW, duration = LAND - THROW }, { -- light torn off and left hanging behind the ball
	Texture = T.Glow,
	Color = CS({ 0, "9BDCFF", 1, "1A50E0" }),
	Rate = 34,
	Lifetime = R(0.45, 0.8),
	Speed = R(0, 6),
	SpreadAngle = Vector2.new(180, 180),
	ZOffset = -10,
	Size = NS({ 0, 17, 1, 4 }),
	Transparency = NS({ 0, 0.8, 1, 1 }),
})
emitter(ball, "Shed", { THROW, duration = BOOM - THROW - 0.15 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = BLUE,
	Rate = 70,
	Brightness = 2.2,
	Lifetime = R(0.4, 0.9),
	Speed = R(30, 75),
	Drag = 1.6,
	SpreadAngle = Vector2.new(180, 180),
	Size = NS({ 0, 0.5, 0.3, 4.5, 1, 0.8 }),
	Transparency = NS({ 0, 0.2, 0.7, 0.35, 1, 1 }),
})

-- ===== landing and grind =====
local floor = att("G_Floor", CFrame.new(0, 0.25, 0))
local low = att("G_Low", CFrame.new(0, 2, 0))
emitter(floor, "Crater", { LAND, count = 1 }, {
	Texture = T.Crater,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.02),
	LockedToPart = true,
	LightEmission = 0.3,
	Brightness = 2.2,
	Lifetime = R(5.4),
	Size = NS({ 0, 34, 0.06, 66, 0.19, 88, 0.23, 150, 1, 156 }),
	Transparency = NS({ 0, 0.2, 0.02, 0, 0.62, 0, 1, 1 }),
})
emitter(low, "Grind", { LAND, duration = BOOM - LAND - 0.12 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	EmissionDirection = Top,
	Color = BLUE,
	Rate = 110,
	Brightness = 2.4,
	Lifetime = R(0.4, 0.9),
	Speed = R(70, 150),
	Drag = 1.8,
	SpreadAngle = Vector2.new(80, 80),
	Acceleration = Vector3.new(0, -50, 0),
	Size = NS({ 0, 3, 0.4, 6, 1, 1 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
})
emitter(low, "Kick", { LAND, count = 22 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.25,
	EmissionDirection = Top,
	Color = CS({ 0, "CDE8FF", 0.2, "8FB4DC", 0.5, "66748C", 1, "3C424E" }),
	Lifetime = R(1.1, 1.9),
	Speed = R(50, 105),
	Drag = 2.8,
	SpreadAngle = Vector2.new(84, 84),
	Rotation = R(0, 360),
	Size = NS({ 0, 6, 0.3, 17, 1, 28 }),
	Transparency = NS({ 0, 1, 0.08, 0.4, 0.5, 0.65, 1, 1 }),
})
for i, v in
	{ { LAND, 110, 0.9 }, { LAND + 0.35, 90, 0.8 }, { LAND + 0.7, 100, 0.7 }, { BOOM, 270, 1.2 }, { BOOM + 0.18, 190, 1.5 } }
do
	emitter(floor, "Wave" .. i, { v[1], count = 1 }, {
		Texture = T.Shock,
		Orientation = VP,
		EmissionDirection = Top,
		Speed = R(0.05),
		LockedToPart = true,
		Color = CS({ 0, "FFFFFF", 0.4, "8FD0FF", 1, "2A6CE0" }),
		Rotation = R(0, 360),
		Lifetime = R(v[3]),
		Size = NS({ 0, 12, 0.4, v[2] * 0.72, 1, v[2] }),
		Transparency = NS({ 0, 0.15, 0.4, 0.4, 1, 1 }),
	})
end

-- ===== burst =====
local core = att("G_Core", CFrame.new(0, 18, 0))
emitter(core, "Flash", { BOOM, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "56B2FF" }),
	Lifetime = R(0.9),
	ZOffset = 14,
	Size = NS({ 0, 60, 0.12, 150, 1, 190 }),
	Transparency = NS({ 0, 0.1, 0.15, 0.3, 0.5, 0.8, 1, 1 }),
})
emitter(core, "Rays", { BOOM, count = 1 }, {
	Texture = T.Rays,
	Color = CS({ 0, "FFFFFF", 1, "4FA8FF" }),
	Lifetime = R(1.1),
	ZOffset = 14,
	Size = NS({ 0, 60, 0.2, 160, 1, 230 }),
	Transparency = NS({ 0, 0.25, 0.3, 0.5, 1, 1 }),
})
emitter(core, "Sparks", { BOOM + 0.03, count = 90 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = BLUE,
	Brightness = 2.4,
	EmissionDirection = Top,
	Lifetime = R(0.9, 1.9),
	Speed = R(90, 220),
	Drag = 1.3,
	SpreadAngle = Vector2.new(85, 85),
	Acceleration = Vector3.new(0, -55, 0),
	Size = NS({ 0, 6, 0.4, 8, 1, 1.4 }),
	Transparency = NS({ 0, 0, 0.7, 0.25, 1, 1 }),
})
-- simulated cloud: three sheets, each new one covers the last frame of the one before
local N, pace, at = 128, { 0.10, 0.24, 0.60 }, BOOM
local up = N * 1.78 * 0.5
local life, k, from = 4 * pace[1], 9, 0.35
local growSize = {}
for i = 0, 16 do
	local u = i / 16
	growSize[#growSize + 1] = u
	growSize[#growSize + 1] = N * (from + (1 - from) * (1 - math.exp(-k * u * life)))
end
local tints = { { "B8E2FF", 1.8 }, { "DDF0FF", 1.7 }, { "D2DAEA", 1.9 } }
for i = 1, 3 do
	local d = pace[i]
	local first = i == 1
	local seat = first and att("G_Ignite", CFrame.new(0, up * from - 3, 0))
		or model.Root:FindFirstChild("G_Cloud")
		or att("G_Cloud", CFrame.new(0, up - 3, 0))
	local f = first and 0.08 or 0.92 * pace[i - 1] / (4 * d)
	local e = emitter(seat, "Burst" .. i, { at, count = 1 }, {
		Texture = T["Burst" .. i],
		FlipbookLayout = G2,
		FlipbookMode = One,
		LightEmission = 0.1,
		ZOffset = 8 + i * 0.2,
		Color = CS({ 0, tints[i][1], 1, tints[i][1] }),
		Brightness = tints[i][2],
		Lifetime = R(4 * d),
		Size = first and NS(growSize) or NS({ 0, N, 1, N * (i == 3 and 1.05 or 1) }),
		Transparency = i == 3 and NS({ 0, 1, f, 0, 0.5, 0.12, 1, 1 }) or NS({ 0, 1, f, 0, 1, 0 }),
	})
	if first then
		e.EmissionDirection, e.SpreadAngle, e.Speed, e.Drag = Top, Vector2.zero, R(k * up * (1 - from)), k / math.log(2)
	end
	at += 3 * d
end
for i = 1, 12 do -- dust wall pushed out by the blast
	local a = (i - 1) / 12 * math.pi * 2
	local seat = att(
		"G_Surge" .. i,
		CFrame.lookAt(Vector3.new(math.cos(a) * 9, 5, math.sin(a) * 9), Vector3.new(math.cos(a) * 60, 12, math.sin(a) * 60))
	)
	emitter(seat, "Dust", { BOOM + 0.05, count = 2 }, {
		Texture = T.Puff,
		FlipbookLayout = G4,
		FlipbookMode = One,
		LightEmission = 0.05,
		LightInfluence = 0.25,
		EmissionDirection = Front,
		Color = CS({ 0, "CDE8FF", 0.15, "8FB4DC", 0.4, "66748C", 1, "3C424E" }),
		Lifetime = R(2, 3),
		Speed = R(45, 95),
		Drag = 2.4,
		SpreadAngle = Vector2.new(12, 8),
		Rotation = R(0, 360),
		Size = NS({ 0, 6, 0.2, 17, 1, 34 }),
		Transparency = NS({ 0, 1, 0.06, 0.4, 0.5, 0.62, 1, 1 }),
		ZOffset = 9,
	})
end
emitter(att("G_Air"), "Puffs", { BOOM + 0.04, count = 34 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.1,
	LightInfluence = 0.2,
	Color = CS({ 0, "E4F5FF", 0.15, "8CC4F8", 0.4, "54709C", 1, "343A48" }),
	Lifetime = R(1.8, 3),
	Speed = R(20, 105),
	Drag = 2.6,
	SpreadAngle = Vector2.new(180, 180),
	Rotation = R(0, 360),
	ZOffset = 9,
	Size = NS({ 0, 8, 0.2, 20, 1, 34 }),
	Transparency = NS({ 0, 1, 0.05, 0.3, 0.5, 0.55, 1, 1 }),
})
emitter(core, "Embers", { BOOM + 0.8, duration = 2 }, { -- the borrowed light drifts back down
	Texture = T.Glow,
	Color = CS({ 0, "DFF5FF", 1, "2A78FF" }),
	Rate = 42,
	Lifetime = R(1.6, 2.4),
	Speed = R(10, 48),
	Drag = 0.9,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -7, 0),
	Size = NS({ 0, 1.2, 1, 0.2 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx
print(require(vfx.Emit).duration(model), table.concat(require(vfx.Emit).check(model), "\n"))
