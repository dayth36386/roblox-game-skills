-- Example build: hand signs, a deep breath, then one long roaring stream of fire. Run in edit mode.
-- Makes ReplicatedStorage.VFX.InfernoBreath and VFX.FireBreath.Kit. Times match FireBreath's options.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "InfernoBreath"
local INHALE, BLOW, STOP = 1.55, 2.6, 6.0
local ARRIVE = BLOW + 0.85
local T = {
	Flame = "rbxassetid://134308642719533",
	Lick = "rbxassetid://133957795872361",
	Trench = "rbxassetid://102827946944438",
	Molten = "rbxassetid://121250875656153",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Rays = "rbxassetid://81016748378633",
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
local G4 = Enum.ParticleFlipbookLayout.Grid4x4
local One = Enum.ParticleFlipbookMode.OneShot
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local HOT = CS({ 0, "FFF6D8", 0.35, "FFB347", 1, "FF4A10" })

-- ===== hand signs and breath =====
local hand, mouth = att("Hand"), att("Mouth")
local feet = att("Feet", CFrame.new(0, 0.15, 0))
for i, when in { 0.10, 0.48, 0.78, 1.08, 1.34 } do -- every sign lands with a snap of heat
	local last = i == 5
	emitter(hand, "Snap" .. i, { when, count = 1 }, {
		Texture = T.Flame,
		FlipbookLayout = G4,
		FlipbookMode = One,
		LightEmission = 0.7,
		Lifetime = R(last and 0.5 or 0.28),
		LockedToPart = true,
		Rotation = R(0, 360),
		ZOffset = 0.8,
		Size = NS({ 0, 0.5, 1, last and 2.6 or 1.7 }),
		Transparency = NS({ 0, 0.1, 1, 0.6 }),
	})
	emitter(hand, "SnapSpark" .. i, { when, count = last and 16 or 7 }, {
		Texture = T.Fil,
		Orientation = VL,
		Rotation = R(-90),
		Color = HOT,
		Brightness = 2,
		Lifetime = R(0.15, 0.3),
		Speed = R(6, last and 20 or 13),
		Drag = 3,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 0.5, 1, 0.15 }),
		Transparency = NS({ 0, 0, 1, 1 }),
	})
end
emitter(feet, "Heat", { 1.3, count = 1 }, {
	Texture = T.Swirl,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = CS({ 0, "FF6A20", 1, "FFC070" }),
	Lifetime = R(BLOW - 1.3),
	RotSpeed = R(-190),
	Size = NS({ 0, 18, 0.9, 11, 1, 6 }),
	Transparency = NS({ 0, 1, 0.3, 0.6, 0.9, 0.35, 1, 1 }),
})
local draw = att("Mouth_Draw")
local gather = part("Gather", Vector3.one * 13)
gather.CFrame = CFrame.new(0, 4, -1)
emitter(gather, "Inhale", { INHALE, duration = BLOW - INHALE - 0.3 }, { -- embers and heat pulled to the lips
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = HOT,
	Rate = 90,
	Brightness = 2,
	Shape = Enum.ParticleEmitterShape.Sphere,
	ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
	Lifetime = R(0.36, 0.42),
	Speed = R(13, 16),
	Size = NS({ 0, 0.3, 0.4, 1.3, 1, 0.3 }),
	Transparency = NS({ 0, 1, 0.3, 0.2, 0.85, 0, 1, 1 }),
})
emitter(draw, "Throat", { INHALE + 0.2, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FF5A14", 1, "FFD890" }),
	Lifetime = R(BLOW - INHALE - 0.2),
	LockedToPart = true,
	ZOffset = 0.6,
	Size = NS({ 0, 0.1, 0.8, 1.3, 0.92, 1.0, 1, 2.4 }),
	Transparency = NS({ 0, 1, 0.4, 0.35, 1, 0 }),
})

-- ===== the breath: BLOW to STOP =====
emitter(mouth, "Jet", { BLOW, duration = STOP - BLOW }, {
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.35,
	Brightness = 1.5,
	EmissionDirection = Front,
	Rate = 90,
	Lifetime = R(0.5, 0.8),
	Speed = R(58, 78),
	Drag = 0.5,
	SpreadAngle = Vector2.new(6, 6),
	Acceleration = Vector3.new(0, 5, 0),
	Rotation = R(0, 360),
	RotSpeed = R(-90, 90),
	Size = NS({ 0, 1.7, 0.15, 3.6, 0.5, 6, 1, 9 }),
	Transparency = NS({ 0, 0, 0.8, 0.1, 1, 1 }),
})
emitter(mouth, "JetCore", { BLOW, duration = STOP - BLOW }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFF4D0", 0.4, "FFB040", 1, "FF5A10" }),
	EmissionDirection = Front,
	Rate = 110,
	Lifetime = R(0.28, 0.4),
	Speed = R(75, 95),
	SpreadAngle = Vector2.new(2, 2),
	ZOffset = 1,
	Size = NS({ 0, 2, 1, 5 }),
	Transparency = NS({ 0, 0.25, 1, 1 }),
})
emitter(mouth, "JetSparks", { BLOW, duration = STOP - BLOW }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = HOT,
	Brightness = 2.4,
	EmissionDirection = Front,
	Rate = 70,
	Lifetime = R(0.4, 0.9),
	Speed = R(60, 120),
	Drag = 1.6,
	SpreadAngle = Vector2.new(15, 15),
	Acceleration = Vector3.new(0, -18, 0),
	Size = NS({ 0, 0.5, 0.3, 1.8, 1, 0.3 }),
	Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
})
emitter(mouth, "Puffed", { BLOW, count = 1 }, {
	Texture = T.Rays,
	Color = CS({ 0, "FFF0D0", 1, "FF8030" }),
	Lifetime = R(0.3),
	LockedToPart = true,
	ZOffset = 1.5,
	Size = NS({ 0, 2, 0.3, 7, 1, 10 }),
	Transparency = NS({ 0, 0.1, 1, 1 }),
})
emitter(feet, "Shove", { BLOW, count = 12 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.05,
	LightInfluence = 0.3,
	Color = CS({ 0, "E8B890", 0.3, "8A7468", 1, "443C38" }),
	Lifetime = R(1, 1.7),
	Speed = R(22, 44),
	Drag = 3.2,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(88, 88),
	Rotation = R(0, 360),
	Size = NS({ 0, 2.5, 0.3, 7, 1, 12 }),
	Transparency = NS({ 0, 1, 0.08, 0.5, 0.6, 0.72, 1, 1 }),
})

-- a last curl of smoke when the breath is spent
emitter(mouth, "Spent", { STOP + 0.15, duration = 0.7 }, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0,
	LightInfluence = 0.4,
	Color = CS({ 0, "B89A88", 1, "504844" }),
	EmissionDirection = Front,
	Rate = 14,
	Lifetime = R(0.9, 1.5),
	Speed = R(3, 7),
	Drag = 2,
	SpreadAngle = Vector2.new(12, 12),
	Acceleration = Vector3.new(0, 4, 0),
	Rotation = R(0, 360),
	Size = NS({ 0, 0.3, 1, 2.2 }),
	Transparency = NS({ 0, 0.4, 1, 1 }),
})

-- ===== where the stream lands: a blaze that is fed as long as the breath lasts =====
local floor = att("G_Floor", CFrame.new(0, 0.25, 0))
emitter(floor, "Scorch", { ARRIVE, count = 1 }, {
	Texture = T.Molten,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.02),
	LockedToPart = true,
	LightEmission = 0.1,
	Brightness = 1.5,
	Lifetime = R(6.8),
	Size = NS({ 0, 14, 0.1, 30, 0.4, 52, 1, 54 }),
	Transparency = NS({ 0, 1, 0.08, 0.1, 0.6, 0, 1, 1 }),
})
for i = 1, 8 do -- fire driven outward along the ground, then curling up
	local a = (i - 0.5) / 8 * math.pi * 2
	local out = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("G_Wash" .. i, CFrame.lookAt(out * 6 + Vector3.new(0, 5, 0), out * 40 + Vector3.new(0, 11, 0)))
	emitter(seat, "Wash", { ARRIVE, duration = STOP - ARRIVE + 0.6 }, {
		Texture = T.Flame,
		FlipbookLayout = G4,
		FlipbookMode = One,
		LightEmission = 0.25,
		Brightness = 1.4,
		EmissionDirection = Front,
		Rate = 3.4,
		Lifetime = R(0.7, 1.2),
		Speed = R(26, 58),
		Drag = 1.7,
		SpreadAngle = Vector2.new(16, 9),
		Acceleration = Vector3.new(0, 20, 0),
		Rotation = R(0, 360),
		RotSpeed = R(-50, 50),
		Size = NS({ 0, 5, 0.4, 12, 1, 15 }),
		Transparency = NS({ 0, 0.3, 0.1, 0, 0.75, 0.15, 1, 1 }),
	})
end
for i = 1, 5 do
	local a = i / 5 * math.pi * 2
	emitter(
		att("G_Pyre" .. i, CFrame.new(math.cos(a) * 13, 5, math.sin(a) * 13)),
		"Pyre",
		{ ARRIVE + 0.2, duration = STOP - ARRIVE + 0.2 },
		{
			Texture = T.Flame,
			FlipbookLayout = G4,
			FlipbookMode = One,
			LightEmission = 0.2,
			Brightness = 1.35,
			Rate = 3,
			Lifetime = R(1, 1.6),
			Speed = R(16, 34),
			Drag = 0.6,
			EmissionDirection = Top,
			SpreadAngle = Vector2.new(20, 20),
			Rotation = R(0, 360),
			RotSpeed = R(-40, 40),
			ZOffset = 2,
			Size = NS({ 0, 8, 0.4, 14, 1, 11 }),
			Transparency = NS({ 0, 0.4, 0.15, 0, 0.7, 0.15, 1, 1 }),
		}
	)
end
local pall = att("G_Pall", CFrame.new(0, 24, 0))
emitter(pall, "Pall", { ARRIVE + 0.6, duration = STOP - ARRIVE + 1.2 }, { -- dark smoke rolling off the top, lit from below
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0,
	LightInfluence = 0.2,
	Color = CS({ 0, "8A4A24", 0.3, "3A2A22", 1, "1C1A1A" }),
	Rate = 5,
	Lifetime = R(2, 3.2),
	Speed = R(12, 24),
	Drag = 0.5,
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(38, 38),
	Rotation = R(0, 360),
	ZOffset = -6,
	Size = NS({ 0, 9, 1, 28 }),
	Transparency = NS({ 0, 1, 0.2, 0.5, 0.6, 0.7, 1, 1 }),
})
emitter(pall, "Embers", { ARRIVE + 0.3, duration = STOP - ARRIVE + 2.4 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFE0A0", 0.5, "FF8A30", 1, "C02808" }),
	Rate = 40,
	Lifetime = R(1.4, 2.4),
	Speed = R(10, 42),
	Drag = 0.9,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 7, 0),
	Size = NS({ 0, 0.8, 1, 0.15 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx

-- ===== kit for FireBreath =====
local oldKit = vfx.FireBreath:FindFirstChild("Kit")
if oldKit then
	oldKit:Destroy()
end
local kit = Instance.new("Folder")
kit.Name = "Kit"
local trench = Instance.new("Beam")
trench.Name, trench.Texture, trench.FaceCamera, trench.Segments, trench.Enabled = "Trench", T.Trench, false, 1, false
trench.Width0, trench.Width1, trench.TextureMode, trench.TextureLength, trench.TextureSpeed =
	5, 34, Enum.TextureMode.Static, 34, 0
trench.LightEmission, trench.LightInfluence, trench.Brightness = 0, 0, 1.8
trench:SetAttribute("Wide", 26)
trench.Parent = kit
local function loose(name, props) -- no Emit attributes: the driver switches these on and off itself
	local e = emitter(kit, name, {}, props)
	e.Enabled = false
end
local function stream(name, scale, props)
	loose(name, props)
	kit[name]:SetAttribute("Scale", scale)
end
stream("Stream", 1.0, {
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.3,
	Brightness = 1.45,
	EmissionDirection = Front,
	Rate = 11,
	Lifetime = R(0.5, 0.85),
	Speed = R(65, 95),
	Drag = 0.7,
	SpreadAngle = Vector2.new(10, 10),
	Acceleration = Vector3.new(0, 12, 0),
	Rotation = R(0, 360),
	RotSpeed = R(-110, 110),
	Transparency = NS({ 0, 0.4, 0.1, 0, 0.75, 0.1, 1, 1 }),
})
stream("Heart", 0.55, { -- white-hot middle of the stream
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.6,
	Brightness = 1.45,
	EmissionDirection = Front,
	Rate = 8,
	Lifetime = R(0.3, 0.45),
	Speed = R(95, 125),
	SpreadAngle = Vector2.new(4, 4),
	Rotation = R(0, 360),
	RotSpeed = R(-80, 80),
	ZOffset = 3,
	Transparency = NS({ 0, 0.5, 0.15, 0.1, 0.6, 0.3, 1, 1 }),
})
stream("Tongue", 0.55, { -- flames torn off the top of the stream, so its outline licks instead of looking like a tube
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0.1,
	Brightness = 1.25,
	EmissionDirection = Top,
	Rate = 5,
	Color = CS({ 0, "FFC890", 0.4, "FFA860", 1, "FF7A38" }),
	Lifetime = R(0.45, 0.8),
	Speed = R(12, 26),
	Drag = 1.1,
	SpreadAngle = Vector2.new(42, 42),
	Acceleration = Vector3.new(0, 14, 0),
	Rotation = R(0, 360),
	RotSpeed = R(-90, 90),
	ZOffset = -2,
	Transparency = NS({ 0, 0.6, 0.15, 0, 0.7, 0.15, 1, 1 }),
})
stream("Soot", 0.75, {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0,
	LightInfluence = 0.2,
	Color = CS({ 0, "7A4222", 0.3, "302622", 1, "1C1A1A" }),
	EmissionDirection = Front,
	Rate = 1.4,
	Lifetime = R(1.3, 2.2),
	Speed = R(18, 34),
	Drag = 0.8,
	SpreadAngle = Vector2.new(25, 25),
	Acceleration = Vector3.new(0, 22, 0),
	Rotation = R(0, 360),
	ZOffset = -8,
	Transparency = NS({ 0, 1, 0.25, 0.6, 0.6, 0.75, 1, 1 }),
})
loose("Spark", {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = HOT,
	Brightness = 2.4,
	EmissionDirection = Front,
	Rate = 14,
	Lifetime = R(0.5, 1.1),
	Speed = R(60, 130),
	Drag = 1.2,
	SpreadAngle = Vector2.new(24, 24),
	Acceleration = Vector3.new(0, -14, 0),
	Size = NS({ 0, 0.8, 0.3, 2.8, 1, 0.4 }),
	Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
})
loose("Lick", {
	Texture = T.Lick,
	FlipbookLayout = G4,
	FlipbookMode = Enum.ParticleFlipbookMode.Loop,
	FlipbookFramerate = R(15, 20),
	FlipbookStartRandom = true,
	LightEmission = 0.3,
	Brightness = 1.4,
	Rate = 2.2,
	Lifetime = R(0.8, 1.2),
	Speed = R(0.2),
	EmissionDirection = Top,
	RotSpeed = R(-4, 4),
	Size = NS({ 0, 2, 1, 3 }),
	Transparency = NS({ 0, 1, 0.2, 0, 0.7, 0.1, 1, 1 }),
})
loose("Ember", {
	Texture = T.Glow,
	Color = CS({ 0, "FFD890", 1, "E03A08" }),
	Rate = 5,
	Brightness = 2,
	Lifetime = R(0.9, 1.8),
	Speed = R(5, 13),
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(35, 35),
	Acceleration = Vector3.new(0, 4, 0),
	Size = NS({ 0, 0.45, 1, 0.08 }),
	Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
})
loose("Smoulder", {
	Texture = T.Puff,
	FlipbookLayout = G4,
	FlipbookMode = One,
	LightEmission = 0,
	LightInfluence = 0.2,
	Color = CS({ 0, "5A3A28", 1, "1E1C1C" }),
	Rate = 1.3,
	Lifetime = R(1.8, 2.8),
	Speed = R(6, 11),
	EmissionDirection = Top,
	SpreadAngle = Vector2.new(12, 12),
	Rotation = R(0, 360),
	Size = NS({ 0, 2, 1, 8 }),
	Transparency = NS({ 0, 1, 0.25, 0.62, 1, 1 }),
})
kit.Parent = vfx.FireBreath
print(require(vfx.Emit).duration(model), table.concat(require(vfx.Emit).check(model), "\n"))
