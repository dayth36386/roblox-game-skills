-- Example build: a charged energy beam. Run in edit mode after Builder's helpers are understood.
-- Makes ReplicatedStorage.VFX.AzureTorrent (template) and VFX.EnergyBeam.Kit (beams and path dust for EnergyBeam).
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "AzureTorrent"
local HIT, STOP, BOOM = 2.8, 5.0, 4.85
local T = {
	Flow = "rbxassetid://127513337345766",
	Coil = "rbxassetid://127274667151170",
	Orb = "rbxassetid://109653921412042",
	Trench = "rbxassetid://98759487532264",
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

for _, old in { vfx:FindFirstChild(NAME), vfx.EnergyBeam:FindFirstChild("Kit") } do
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
local Loop, One, Rand = Enum.ParticleFlipbookMode.Loop, Enum.ParticleFlipbookMode.OneShot, Enum.ParticleFlipbookMode.Random
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local BLUE = CS({ 0, "E6F8FF", 0.35, "6CC8FF", 1, "1450FF" })

-- ===== charge: 0.3 to HIT =====
local hand, handBall = att("Hand"), part("HandBall", Vector3.one * 13)
local body = part("Body", Vector3.new(3.4, 4.6, 3.4))
local feet = att("Feet", CFrame.new(0, 0.15, 0))
local grow = HIT - 0.3
emitter(hand, "Orb", { 0.3, count = 1 }, {
	Texture = T.Orb,
	FlipbookLayout = G4,
	FlipbookMode = Loop,
	FlipbookFramerate = R(20),
	Lifetime = R(grow),
	LockedToPart = true,
	LightEmission = 0.5,
	Brightness = 1.6,
	ZOffset = 0.6,
	-- three swells, a last squeeze, then it is gone the moment the beam leaves
	Size = NS({ 0, 0.1, 0.12, 0.5, 0.30, 0.95, 0.36, 0.8, 0.55, 1.35, 0.61, 1.15, 0.84, 1.8, 0.93, 1.7, 1, 0.9 }),
	Transparency = NS({ 0, 0.6, 0.08, 0, 1, 0 }),
})
emitter(hand, "OrbGlow", { 0.3, count = 1 }, {
	Texture = T.Glow,
	Lifetime = R(grow),
	LockedToPart = true,
	Color = CS({ 0, "2E7BFF", 1, "7FD0FF" }),
	ZOffset = 0.3,
	Size = NS({ 0, 1, 0.3, 3, 0.55, 4.4, 0.84, 6, 0.93, 6.5, 1, 4 }),
	Transparency = NS({ 0, 1, 0.1, 0.75, 0.9, 0.6, 1, 0.1 }),
})
emitter(handBall, "Gather", { 0.45, duration = grow - 0.65 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = BLUE,
	Rate = 46,
	Shape = Enum.ParticleEmitterShape.Sphere,
	ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
	Lifetime = R(0.36, 0.42),
	Speed = R(13, 16),
	Acceleration = Vector3.zero,
	Size = NS({ 0, 0.4, 0.4, 1.7, 1, 0.5 }),
	Transparency = NS({ 0, 1, 0.3, 0.15, 0.85, 0, 1, 1 }),
	Brightness = 2,
})
emitter(hand, "Crackle", { 0.9, duration = HIT - 1.05 }, {
	Texture = T.Arcs,
	FlipbookLayout = G2,
	FlipbookMode = Rand,
	Color = CS({ 0, "FFFFFF", 1, "58B4FF" }),
	Rate = 15,
	Lifetime = R(0.06, 0.11),
	Rotation = R(0, 360),
	LockedToPart = true,
	ZOffset = 1.2,
	Size = NS({ 0, 2.6, 1, 3.4 }),
	Transparency = NS({ 0, 0, 1, 0.5 }),
	Brightness = 1.5,
})
emitter(body, "Aura", { 0.5, duration = STOP - 0.6 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	EmissionDirection = Top,
	Color = BLUE,
	Rate = 26,
	Lifetime = R(0.35, 0.7),
	Speed = R(9, 17),
	SpreadAngle = Vector2.new(5, 5),
	Size = NS({ 0, 0.5, 0.3, 1.6, 1, 0.4 }),
	Transparency = NS({ 0, 1, 0.25, 0.45, 1, 1 }),
	Brightness = 1.4,
})
emitter(feet, "Swirl", { 0.5, count = 1 }, {
	Texture = T.Swirl,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = CS({ 0, "3F8CFF", 1, "9BDCFF" }),
	Lifetime = R(HIT - 0.5),
	RotSpeed = R(-150),
	Size = NS({ 0, 14, 0.9, 11, 1, 5 }),
	Transparency = NS({ 0, 1, 0.3, 0.55, 0.92, 0.3, 1, 1 }),
})
emitter(feet, "Lift", { 0.6, duration = HIT - 0.9 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.3,
	Color = CS({ 0, "8CA6C8", 1, "4A5468" }),
	Rate = 7,
	Lifetime = R(1, 1.4),
	Speed = R(6, 12),
	Drag = 3,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(85, 85),
	Rotation = R(0, 360),
	Size = NS({ 0, 2, 1, 6 }),
	Transparency = NS({ 0, 1, 0.2, 0.7, 1, 1 }),
})

-- ===== release: HIT =====
emitter(hand, "MuzzleFlash", { HIT, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "4FB0FF" }),
	Lifetime = R(0.5),
	LockedToPart = true,
	ZOffset = 3,
	Size = NS({ 0, 7, 0.15, 15, 1, 18 }),
	Transparency = NS({ 0, 0, 0.2, 0.15, 1, 1 }),
})
emitter(hand, "MuzzleRays", { HIT, count = 1 }, {
	Texture = T.Rays,
	Color = CS({ 0, "FFFFFF", 1, "58B4FF" }),
	Lifetime = R(0.7),
	LockedToPart = true,
	ZOffset = 3,
	Size = NS({ 0, 8, 0.15, 17, 1, 25 }),
	Transparency = NS({ 0, 0.1, 0.3, 0.5, 1, 1 }),
})
for i, s in { 9, 15 } do -- pressure rings flung along the beam
	emitter(hand, "Ring" .. i, { HIT + 0.03 * i, count = 1 }, {
		Texture = T.Shock,
		Orientation = VP,
		EmissionDirection = Front,
		Speed = R(34 / i),
		Drag = 4,
		Color = CS({ 0, "FFFFFF", 1, "4FA4FF" }),
		SpreadAngle = Vector2.zero,
		Lifetime = R(0.24 + 0.08 * i),
		Size = NS({ 0, 1.5, 0.3, s * 0.7, 1, s }),
		Transparency = NS({ 0, 0.35, 0.4, 0.65, 1, 1 }),
	})
end
emitter(hand, "Muzzle", { HIT, count = 1 }, {
	Texture = T.Orb,
	FlipbookLayout = G4,
	FlipbookMode = Loop,
	FlipbookFramerate = R(28),
	LightEmission = 0.8,
	Brightness = 1.2,
	Lifetime = R(STOP - HIT + 0.3),
	LockedToPart = true,
	ZOffset = 2,
	Size = NS({ 0, 1.2, 0.04, 3.2, 0.12, 2.4, 0.85, 2.9, 1, 0 }),
	Transparency = NS({ 0, 0, 0.88, 0, 1, 0.4 }),
})
emitter(hand, "MuzzleGlow", { HIT, duration = STOP - HIT }, {
	Texture = T.Glow,
	Color = CS({ 0, "BFE8FF", 1, "2E7BFF" }),
	Rate = 22,
	Lifetime = R(0.12, 0.2),
	LockedToPart = true,
	ZOffset = 2.5,
	Size = NS({ 0, 5, 1, 8 }),
	Transparency = NS({ 0, 0.55, 1, 1 }),
})
emitter(hand, "MuzzleSpray", { HIT, duration = STOP - HIT }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	EmissionDirection = Front,
	Color = BLUE,
	Rate = 60,
	Brightness = 2.2,
	Lifetime = R(0.18, 0.4),
	Speed = R(40, 95),
	Drag = 3,
	SpreadAngle = Vector2.new(38, 38),
	Size = NS({ 0, 1.2, 0.3, 2.8, 1, 0.6 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
})
emitter(feet, "Shove", { HIT, count = 16 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.25,
	Color = CS({ 0, "BFD8F4", 0.3, "7C8CA6", 1, "3E4452" }),
	Lifetime = R(1.1, 1.8),
	Speed = R(22, 46),
	Drag = 3.2,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(88, 88),
	Rotation = R(0, 360),
	Size = NS({ 0, 3, 0.3, 8, 1, 14 }),
	Transparency = NS({ 0, 1, 0.08, 0.45, 0.6, 0.7, 1, 1 }),
})
emitter(feet, "ShoveRing", { HIT, count = 1 }, {
	Texture = T.Shock,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = CS({ 0, "FFFFFF", 1, "4FA4FF" }),
	Lifetime = R(0.6),
	Size = NS({ 0, 4, 0.4, 34, 1, 46 }),
	Transparency = NS({ 0, 0.2, 0.4, 0.55, 1, 1 }),
})

-- the tip while it travels: hides the flat end of the Beam
local FLY = 0.3
local front = att("Front")
emitter(front, "TipBall", { HIT, count = 1 }, {
	Texture = T.Orb,
	FlipbookLayout = G4,
	FlipbookMode = Loop,
	FlipbookFramerate = R(30),
	LightEmission = 0.8,
	Brightness = 1.3,
	Lifetime = R(FLY),
	LockedToPart = true,
	ZOffset = 5,
	Size = NS({ 0, 3, 0.2, 9, 1, 10 }),
	Transparency = NS({ 0, 0, 0.8, 0, 1, 1 }),
})
emitter(front, "TipHalo", { HIT, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "DFF4FF", 1, "4AA6FF" }),
	Lifetime = R(FLY),
	LockedToPart = true,
	ZOffset = 6,
	Size = NS({ 0, 8, 0.2, 22, 1, 28 }),
	Transparency = NS({ 0, 0.2, 0.8, 0.2, 1, 1 }),
})

-- ===== the far end: pressure while the beam pushes, then the blast =====
local tip = att("End")
local ARRIVE = HIT + 0.24
emitter(tip, "TipGlow", { ARRIVE, duration = BOOM - ARRIVE }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "3C96FF" }),
	Rate = 24,
	Lifetime = R(0.12, 0.22),
	ZOffset = 6,
	Size = NS({ 0, 26, 1, 40 }),
	Transparency = NS({ 0, 0.45, 1, 1 }),
})
emitter(tip, "TipCore", { ARRIVE, count = 1 }, {
	Texture = T.Orb,
	FlipbookLayout = G4,
	FlipbookMode = Loop,
	FlipbookFramerate = R(30),
	LightEmission = 0.8,
	Brightness = 1.2,
	Lifetime = R(BOOM - ARRIVE + 0.12),
	ZOffset = 4,
	Size = NS({ 0, 4, 0.1, 12, 0.6, 18, 0.9, 25, 1, 34 }),
	Transparency = NS({ 0, 0.2, 0.05, 0, 1, 0 }),
})
emitter(tip, "TipSpray", { ARRIVE, duration = BOOM - ARRIVE }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	EmissionDirection = Front,
	Color = BLUE,
	Rate = 80,
	Brightness = 2.4,
	Lifetime = R(0.35, 0.8),
	Speed = R(50, 120),
	Drag = 1.6,
	SpreadAngle = Vector2.new(85, 85),
	Acceleration = Vector3.new(0, -50, 0),
	Size = NS({ 0, 3, 0.4, 5, 1, 1 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
})
emitter(tip, "TipArcs", { ARRIVE + 0.1, duration = BOOM - ARRIVE }, {
	Texture = T.Arcs,
	FlipbookLayout = G2,
	FlipbookMode = Rand,
	Color = CS({ 0, "FFFFFF", 1, "58B4FF" }),
	Rate = 14,
	Brightness = 1.6,
	Lifetime = R(0.07, 0.13),
	Rotation = R(0, 360),
	ZOffset = 7,
	Size = NS({ 0, 18, 1, 26 }),
	Transparency = NS({ 0, 0, 1, 0.6 }),
})
local core = att("G_Core", CFrame.new(0, 14, 0))
emitter(core, "Flash", { BOOM, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "56B2FF" }),
	Lifetime = R(0.7),
	ZOffset = 12,
	Size = NS({ 0, 50, 0.12, 100, 1, 120 }),
	Transparency = NS({ 0, 0.2, 0.15, 0.35, 0.5, 0.8, 1, 1 }),
})
emitter(core, "Rays", { BOOM, count = 1 }, {
	Texture = T.Rays,
	Color = CS({ 0, "FFFFFF", 1, "4FA8FF" }),
	Lifetime = R(0.9),
	ZOffset = 12,
	Size = NS({ 0, 50, 0.2, 105, 1, 150 }),
	Transparency = NS({ 0, 0.3, 0.3, 0.5, 1, 1 }),
})
emitter(core, "Sparks", { BOOM + 0.03, count = 70 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = BLUE,
	Brightness = 2.4,
	EmissionDirection = Top,
	Lifetime = R(0.7, 1.6),
	Speed = R(70, 170),
	Drag = 1.4,
	SpreadAngle = Vector2.new(85, 85),
	Acceleration = Vector3.new(0, -55, 0),
	Size = NS({ 0, 5, 0.4, 6, 1, 1 }),
	Transparency = NS({ 0, 0, 0.7, 0.25, 1, 1 }),
})
local floor = att("G_Floor", CFrame.new(0, 0.2, 0))
for i, v in { { ARRIVE, 70, 0.8 }, { BOOM, 190, 1.1 }, { BOOM + 0.16, 130, 1.3 } } do
	emitter(floor, "Wave" .. i, { v[1], count = 1 }, {
		Texture = T.Shock,
		Orientation = VP,
		EmissionDirection = Top,
		Speed = R(0.05),
		LockedToPart = true,
		Color = CS({ 0, "FFFFFF", 0.4, "8FD0FF", 1, "2A6CE0" }),
		Rotation = R(0, 360),
		Lifetime = R(v[3]),
		Size = NS({ 0, 8, 0.4, v[2] * 0.72, 1, v[2] }),
		Transparency = NS({ 0, 0.15, 0.4, 0.4, 1, 1 }),
	})
end
emitter(floor, "Scorch", { BOOM, count = 1 }, {
	Texture = T.Glow,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = CS({ 0, "BFE8FF", 1, "1A50C8" }),
	Lifetime = R(3),
	Size = NS({ 0, 50, 0.1, 110, 1, 90 }),
	Transparency = NS({ 0, 0.2, 0.3, 0.5, 1, 1 }),
})
-- simulated cloud: three sheets, each new one covers the last frame of the one before
local N, pace, at = 92, { 0.085, 0.20, 0.52 }, BOOM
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
emitter(core, "Embers", { BOOM + 0.7, duration = 1.6 }, {
	Texture = T.Glow,
	Color = CS({ 0, "DFF5FF", 1, "2A78FF" }),
	Rate = 26,
	Lifetime = R(1.4, 2.3),
	Speed = R(6, 26),
	Drag = 0.8,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -7, 0),
	Size = NS({ 0, 0.9, 1, 0.2 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx

-- ===== kit: beams driven by EnergyBeam =====
local kit = Instance.new("Folder")
kit.Name = "Kit"
local function beam(name, tex, w0, w1, alpha, z, props)
	local b = Instance.new("Beam")
	b.Name, b.Texture, b.Width0, b.Width1, b.Transparency, b.ZOffset = name, tex, w0, w1, NumberSequence.new(alpha), z
	b.FaceCamera, b.LightEmission, b.LightInfluence, b.Segments, b.Enabled = true, 0.85, 0, 60, false
	b.TextureMode = Enum.TextureMode.Static
	for key, v in props do
		b[key] = v
	end
	if b.FaceCamera then -- fade in over the first studs, or the ribbon starts with a straight cut at the hands
		b.Transparency = NS({ 0, 1, 0.04, alpha, 1, alpha }) -- read per segment: keep Segments high or the whole beam dims
	end
	b.Parent = kit
end
beam("FlowHalo", T.Flow, 0.6, 2.1, 0.8, -0.5, { TextureLength = 95, TextureSpeed = 2.2, Brightness = 0.7 })
beam("FlowA", T.Flow, 0.34, 1.0, 0, 0, { TextureLength = 46, TextureSpeed = 5.5, Brightness = 0.9, LightEmission = 0.3 })
beam("FlowB", T.Flow, 0.36, 1.35, 0.5, 0.2, { TextureLength = 63, TextureSpeed = 3.6, Brightness = 0.8 })
beam("CoreA", T.Flow, 0.14, 0.36, 0.4, 0.4, { TextureLength = 120, TextureSpeed = 3, Brightness = 1.1 })
beam("CoilA", T.Coil, 0.25, 0.95, 0, 1.5, { TextureLength = 34, TextureSpeed = 5, Brightness = 2.2 })
beam(
	"Trench",
	T.Trench,
	13,
	15,
	0,
	0,
	{ FaceCamera = false, TextureLength = 24, TextureSpeed = 0, LightEmission = 0, Brightness = 1.6 }
)
beam(
	"TrenchGlow",
	T.Flow,
	9,
	12,
	0.6,
	0.05,
	{ FaceCamera = false, TextureLength = 60, TextureSpeed = 1.2, LightEmission = 1, Brightness = 0.7 }
)
emitter(kit, "PathDust", { 0 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.25,
	EmissionDirection = Front,
	Color = CS({ 0, "D6ECFF", 0.15, "93B6DC", 0.4, "66748C", 1, "3A404C" }),
	Lifetime = R(1.2, 2.1),
	Speed = R(14, 34),
	Drag = 2.6,
	SpreadAngle = Vector2.new(16, 12),
	Rotation = R(0, 360),
	Size = NS({ 0, 2.5, 0.2, 7, 1, 15 }),
	Transparency = NS({ 0, 1, 0.06, 0.35, 0.5, 0.62, 1, 1 }),
}):SetAttribute("EmitDelay", nil)
kit.Parent = vfx.EnergyBeam
if not vfx.EnergyBeam:FindFirstChild("Rock") then
	vfx.EpicDebris.Rock:Clone().Parent = vfx.EnergyBeam
end
print(require(vfx.Emit).duration(model), table.concat(require(vfx.Emit).check(model), "\n"))
