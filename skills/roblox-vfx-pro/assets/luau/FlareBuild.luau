-- Run in edit mode. Makes ReplicatedStorage.VFX.Counterflare and VFX.CounterFlare.Kit for the module CounterFlare. Safe to run again.
-- Uses only pictures that the fire breath already uploaded.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "Counterflare"
local T = {
	Flame = "rbxassetid://134308642719533",
	Lick = "rbxassetid://133957795872361",
	Trench = "rbxassetid://102827946944438",
	Molten = "rbxassetid://121250875656153",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Puff = "rbxassetid://122557459397821",
}
local fresh = vfx.CounterFlare:Clone() -- require() keeps the first version it saw, so read a copy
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

local GOLD = CS({ 0, "FFF8E0", 0.4, "FFD070", 1, "FF7A1C" }) -- the hard flame
local SOFT = CS({ 0, "FFA060", 0.4, "FF7A38", 1, "C83C16" }) -- the soft one
local function flame(props) -- one curl of fire, played once
	local base = {
		Texture = T.Flame,
		FlipbookLayout = G4,
		FlipbookMode = One,
		LightEmission = 0.3,
		Brightness = 1.45,
		Rotation = R(0, 360),
		RotSpeed = R(-90, 90),
	}
	for k, v in props do
		base[k] = v
	end
	return base
end
local function drawn(props) -- the same curl pulled long in the direction it flies
	local e = flame(props)
	e.Orientation, e.Rotation, e.RotSpeed = VL, R(0), R(0)
	e.Squash = props.Squash or NumberSequence.new(-1.6)
	return e
end
local function puff(props)
	local base = {
		Texture = T.Puff,
		FlipbookLayout = G4,
		FlipbookMode = One,
		LightEmission = 0.05,
		LightInfluence = 0.3,
		Color = CS({ 0, "D8A888", 0.3, "80685C", 1, "443C38" }),
		Rotation = R(0, 360),
	}
	for k, v in props do
		base[k] = v
	end
	return base
end
local function soft(props) -- pale smoke tinted and lit: a mild see-through flame
	local e = puff(props)
	e.LightEmission, e.LightInfluence = 0.75, 0
	e.Color, e.Brightness = SOFT, props.Brightness or 1.5
	e.Orientation, e.Rotation, e.Squash = VL, R(0), NumberSequence.new(-1.3)
	return e
end
local function spark(props)
	local base = {
		Texture = T.Fil,
		Orientation = VL,
		Rotation = R(-90),
		Color = HOT,
		Brightness = 2.2,
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
	}
	for k, v in props do
		base[k] = v
	end
	return base
end

-- ===== both hands catch fire =====
local palm, back = att("Palm"), att("Back")
local feet = att("Feet", CFrame.new(0, 0.3, 0))
for hand, till in { [palm] = t.quiet, [back] = t.brace + 0.2 } do
	emitter(
		hand,
		"Catch",
		{ t.light, count = 3, duration = till - t.light },
		drawn({
			EmissionDirection = Top,
			Rate = 20,
			Lifetime = R(0.3, 0.5),
			Speed = R(3, 6),
			SpreadAngle = Vector2.new(20, 20),
			Size = NS({ 0, 0.5, 0.4, 0.95, 1, 0.4 }),
			Transparency = NS({ 0, 0.6, 0.2, 0.2, 0.7, 0.35, 1, 1 }),
		})
	)
	emitter(
		hand,
		"CatchSparks",
		{ t.light, count = 12 },
		spark({
			Lifetime = R(0.2, 0.45),
			Speed = R(6, 18),
			Drag = 3,
			SpreadAngle = Vector2.new(180, 180),
			Size = NS({ 0, 0.5, 1, 0.12 }),
		})
	)
end

-- ===== the hard flame is squeezed in front of the palm =====
local GATHER = t.quiet - t.gather
emitter(
	palm,
	"Knot",
	{ t.gather, duration = GATHER + 0.12 },
	flame({ -- tight, bright, turning fast
		Color = GOLD,
		LightEmission = 0.6,
		Rate = 34,
		Lifetime = R(0.18, 0.28),
		LockedToPart = true,
		RotSpeed = R(260, 420),
		ZOffset = 0.6,
		Size = NS({ 0, 1.7, 1, 0.8 }),
		Transparency = NS({ 0, 0.8, 0.3, 0.3, 0.8, 0.35, 1, 1 }),
	})
)
emitter(palm, "Heart", { t.gather, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFC060", 1, "FFFBEA" }),
	Lifetime = R(t.fire - t.gather),
	LockedToPart = true,
	ZOffset = 1,
	Size = NS({ 0, 0.2, 0.5, 1.3, 0.84, 2.1, 0.92, 0.6, 1, 0.5 }),
	Transparency = NS({ 0, 1, 0.3, 0.35, 1, 0 }),
	Brightness = 1.5,
})
local pull = part("Pull", Vector3.one * 11)
emitter(
	pull,
	"Strands",
	{ t.gather + 0.1, duration = GATHER - 0.35 },
	spark({ -- heat drawn in from all round
		Rate = 80,
		Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		Lifetime = R(0.32, 0.38),
		Speed = R(13, 16),
		Size = NS({ 0, 0.3, 0.4, 1.2, 1, 0.25 }),
		Transparency = NS({ 0, 1, 0.3, 0.25, 0.85, 0, 1, 1 }),
	})
)
emitter(
	pull,
	"Curls",
	{ t.gather + 0.1, duration = GATHER - 0.4 },
	drawn({
		Squash = NumberSequence.new(-0.7),
		Rate = 26,
		Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		Lifetime = R(0.4, 0.46),
		Speed = R(10, 13),
		Size = NS({ 0, 0.4, 0.4, 1.1, 1, 0.25 }),
		Transparency = NS({ 0, 1, 0.4, 0.55, 0.8, 0.4, 1, 1 }),
	})
)
emitter(
	feet,
	"Heat",
	{ t.brace + 0.1, duration = t.fire - t.brace },
	puff({ -- dust driven off the floor by the soft flame
		EmissionDirection = Enum.NormalId.Back,
		Rate = 13,
		Lifetime = R(0.9, 1.5),
		Speed = R(14, 34),
		Drag = 1.8,
		SpreadAngle = Vector2.new(4, 40),
		Size = NS({ 0, 2, 1, 10 }),
		Transparency = NS({ 0, 1, 0.12, 0.62, 0.5, 0.78, 1, 1 }),
	})
)

-- ===== the shot =====
local SHOT = t.stop - t.fire
emitter(palm, "Flash", { t.fire, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFDF2", 1, "FF9A40" }),
	Lifetime = R(0.3),
	LockedToPart = true,
	ZOffset = 2,
	Size = NS({ 0, 3, 0.3, 9, 1, 11 }),
	Transparency = NS({ 0, 0.3, 0.35, 0.65, 1, 1 }),
	Brightness = 1.5,
})
emitter(palm, "Throat", { t.fire, duration = SHOT }, { -- keeps the root of the column hot without hiding the hand
	Texture = T.Glow,
	Color = CS({ 0, "FFF6DC", 1, "FFA040" }),
	EmissionDirection = Front,
	Rate = 60,
	Lifetime = R(0.10, 0.16),
	Speed = R(70, 100),
	SpreadAngle = Vector2.new(2, 2),
	Size = NS({ 0, 2.6, 1, 8 }),
	Transparency = NS({ 0, 0.35, 1, 1 }),
})
emitter(
	palm,
	"Root",
	{ t.fire, count = 6, duration = SHOT },
	drawn({
		Color = GOLD,
		LightEmission = 0.45,
		EmissionDirection = Front,
		Rate = 70,
		Lifetime = R(0.16, 0.26),
		Speed = R(80, 120),
		SpreadAngle = Vector2.new(5, 5),
		Size = NS({ 0, 1.8, 0.4, 7, 1, 12 }),
		Transparency = NS({ 0, 0.1, 0.7, 0.15, 1, 1 }),
	})
)
emitter(
	palm,
	"Backwash",
	{ t.fire, count = 10, duration = SHOT },
	drawn({ -- rags of fire thrown sideways off the palm
		EmissionDirection = Front,
		Rate = 20,
		Lifetime = R(0.25, 0.45),
		Speed = R(16, 34),
		Drag = 3,
		SpreadAngle = Vector2.new(78, 78),
		Size = NS({ 0, 0.6, 0.4, 1.8, 1, 2.2 }),
		Transparency = NS({ 0, 0.2, 0.6, 0.3, 1, 1 }),
	})
)
emitter(
	palm,
	"PalmSparks",
	{ t.fire, count = 30, duration = SHOT },
	spark({
		EmissionDirection = Front,
		Rate = 60,
		Lifetime = R(0.35, 0.8),
		Speed = R(50, 130),
		Drag = 1.6,
		SpreadAngle = Vector2.new(24, 24),
		Acceleration = Vector3.new(0, -20, 0),
		Size = NS({ 0, 0.5, 0.3, 1.9, 1, 0.3 }),
	})
)
emitter(
	back,
	"Kick",
	{ t.fire, count = 9 },
	soft({ -- the soft flame bursts open as it takes the recoil
		EmissionDirection = Front,
		Lifetime = R(0.6, 1.0),
		Speed = R(22, 62),
		Drag = 2.4,
		SpreadAngle = Vector2.new(26, 26),
		Size = NS({ 0, 2, 0.4, 7, 1, 11 }),
		Transparency = NS({ 0, 0.8, 0.4, 0.68, 1, 1 }),
	})
)
for i, when in { t.fire, t.swell } do
	emitter(
		feet,
		"Shove" .. i,
		{ when, count = 14 },
		puff({
			EmissionDirection = Top,
			Lifetime = R(1, 1.8),
			Speed = R(24, 52),
			Drag = 3,
			SpreadAngle = Vector2.new(88, 88),
			Size = NS({ 0, 2.5, 0.3, 7, 1, 13 }),
			Transparency = NS({ 0, 1, 0.08, 0.5, 0.6, 0.74, 1, 1 }),
		})
	)
end
for hand, size in { [palm] = 1, [back] = 1.6 } do -- the hands go on smoking
	emitter(
		hand,
		"Spent",
		{ t.stop + 0.2, duration = 1.1 },
		puff({
			EmissionDirection = Top,
			LightEmission = 0,
			Rate = 14,
			Lifetime = R(0.9, 1.5),
			Speed = R(2, 5),
			SpreadAngle = Vector2.new(14, 14),
			Size = NS({ 0, 0.4 * size, 1, 2.4 * size }),
			Transparency = NS({ 0, 0.5, 1, 1 }),
		})
	)
end

-- ===== round the target =====
local ARRIVE = t.fire + t.rush * 0.7
emitter(att("G_Floor", CFrame.new(0, 0.25, 0)), "Scorch", { ARRIVE, count = 1 }, {
	Texture = T.Molten,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.02),
	LockedToPart = true,
	LightEmission = 0.1,
	Brightness = 1.5,
	Lifetime = R(t.length - ARRIVE - 0.4),
	Size = NS({ 0, 14, 0.08, 34, 0.22, 40, 0.28, 66, 1, 68 }),
	Transparency = NS({ 0, 1, 0.06, 0.15, 0.6, 0.05, 1, 1 }),
})
for i = 1, 8 do -- fire shed sideways, along the ground and then curling up; far more of it at full power
	local a = (i - 0.5) / 8 * math.pi * 2
	local out = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("G_Wash" .. i, CFrame.lookAt(out * 6 + Vector3.new(0, 6, 0), out * 40 + Vector3.new(0, 14, 0)))
	local function wash(name, when, big)
		emitter(
			seat,
			name,
			when,
			flame({
				LightEmission = 0.22,
				EmissionDirection = Front,
				Rate = big and 6 or 3,
				Lifetime = big and R(0.8, 1.4) or R(0.6, 1.0),
				Speed = big and R(45, 105) or R(24, 52),
				Drag = 1.7,
				SpreadAngle = Vector2.new(17, 11),
				Acceleration = Vector3.new(0, big and 30 or 20, 0),
				RotSpeed = R(-50, 50),
				Size = big and NS({ 0, 8, 0.4, 21, 1, 28 }) or NS({ 0, 4, 0.4, 10, 1, 13 }),
				Transparency = NS({ 0, 0.3, 0.1, 0, 0.72, 0.15, 1, 1 }),
			})
		)
	end
	wash("Wash", { ARRIVE, count = 1, duration = t.swell - ARRIVE }, false)
	wash("Surge", { t.swell + 0.03, count = 3, duration = t.stop - t.swell - 0.2 }, true)
	emitter(
		seat,
		"Dust",
		{ t.swell + 0.06, count = 2 },
		puff({
			EmissionDirection = Front,
			Lifetime = R(1.8, 3.0),
			Speed = R(60, 120),
			Drag = 2.2,
			SpreadAngle = Vector2.new(16, 8),
			Size = NS({ 0, 8, 0.25, 20, 1, 38 }),
			Transparency = NS({ 0, 1, 0.08, 0.5, 0.5, 0.72, 1, 1 }),
		})
	)
end
for i = 1, 5 do -- pillars of fire standing up out of the column at full power
	local a = i / 5 * math.pi * 2
	emitter(
		att("G_Pyre" .. i, CFrame.new(math.cos(a) * 14, 7, math.sin(a) * 14)),
		"Pyre",
		{ t.swell + 0.05, count = 2, duration = t.stop - t.swell - 0.1 },
		flame({
			LightEmission = 0.2,
			Rate = 5,
			Lifetime = R(1, 1.7),
			Speed = R(28, 66),
			Drag = 0.6,
			EmissionDirection = Top,
			SpreadAngle = Vector2.new(17, 17),
			RotSpeed = R(-40, 40),
			ZOffset = 2,
			Size = NS({ 0, 11, 0.4, 22, 1, 17 }),
			Transparency = NS({ 0, 0.4, 0.15, 0, 0.7, 0.15, 1, 1 }),
		})
	)
end
local pall = att("G_Pall", CFrame.new(0, 34, 0))
emitter(
	pall,
	"Pall",
	{ t.swell + 0.4, duration = t.stop - t.swell + 1.4 },
	puff({ -- dark smoke rolling off the top, lit from below
		LightEmission = 0,
		LightInfluence = 0.2,
		Color = CS({ 0, "8A4A24", 0.3, "3A2A22", 1, "1C1A1A" }),
		Rate = 7,
		Lifetime = R(2, 3.2),
		Speed = R(14, 30),
		Drag = 0.5,
		EmissionDirection = Top,
		SpreadAngle = Vector2.new(40, 40),
		ZOffset = -6,
		Size = NS({ 0, 13, 1, 40 }),
		Transparency = NS({ 0, 1, 0.2, 0.5, 0.6, 0.7, 1, 1 }),
	})
)
emitter(pall, "Embers", { t.swell, count = 40, duration = t.stop - t.swell + 2.6 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFE0A0", 0.5, "FF8A30", 1, "C02808" }),
	Rate = 42,
	Lifetime = R(1.4, 2.4),
	Speed = R(10, 60),
	Drag = 0.9,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 6, 0),
	Size = NS({ 0, 1.0, 1, 0.15 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx

-- ===== kit for the module =====
local oldKit = vfx.CounterFlare:FindFirstChild("Kit")
if oldKit then
	oldKit:Destroy()
end
local kit = Instance.new("Folder")
kit.Name = "Kit"
local function middle(name, near, far, color, transparency, brightness, z)
	local b = Instance.new("Beam")
	b.Name, b.Texture, b.FaceCamera, b.Segments, b.Enabled = name, T.Glow, true, 1, false
	b.TextureMode, b.TextureLength, b.TextureSpeed = Enum.TextureMode.Stretch, 1, 0
	b.Color, b.Transparency, b.LightEmission, b.LightInfluence, b.Brightness, b.ZOffset =
		color, NumberSequence.new(transparency), 1, 0, brightness, z
	b:SetAttribute("Near", near)
	b:SetAttribute("Far", far)
	b.Parent = kit
end
middle("Core", 6, 16, CS({ 0, "FFFBEC", 1, "FFE3A4" }), 0, 2.4, 12)
middle("Sheath", 9, 46, CS({ 0, "FFB050", 1, "FF6A1C" }), 0.45, 1.4, -4)
local trench = Instance.new("Beam")
trench.Name, trench.Texture, trench.FaceCamera, trench.Segments, trench.Enabled = "Trench", T.Trench, false, 1, false
trench.Width0, trench.Width1, trench.TextureMode, trench.TextureLength, trench.TextureSpeed =
	10, 26, Enum.TextureMode.Static, 34, 0
trench.LightEmission, trench.LightInfluence, trench.Brightness = 0, 0, 1.8
trench:SetAttribute("Wide", 26)
trench.Parent = kit
local function loose(name, props) -- no Emit attributes: the module switches these on and off itself
	emitter(kit, name, {}, props).Enabled = false
end
local function fed(name, scale, props)
	loose(name, props)
	kit[name]:SetAttribute("Scale", scale)
end
fed(
	"Hard",
	1.0,
	drawn({ -- the skin of the column: long flames lying along it
		EmissionDirection = Front,
		Rate = 17,
		Lifetime = R(0.26, 0.42),
		Speed = R(120, 170),
		SpreadAngle = Vector2.new(4, 4),
		Transparency = NS({ 0, 0.5, 0.12, 0.1, 0.7, 0.2, 1, 1 }),
	})
)
fed(
	"Heart",
	0.7,
	drawn({
		Color = GOLD,
		LightEmission = 0.7,
		EmissionDirection = Front,
		Rate = 11,
		Lifetime = R(0.2, 0.32),
		Speed = R(170, 220),
		SpreadAngle = Vector2.new(2, 2),
		ZOffset = 3,
		Squash = NumberSequence.new(-2.2),
		Transparency = NS({ 0, 0.5, 0.15, 0.1, 0.6, 0.3, 1, 1 }),
	})
)
fed(
	"Lash",
	1.5,
	spark({ -- bright threads racing down the outside
		Color = GOLD,
		EmissionDirection = Front,
		Rate = 16,
		Lifetime = R(0.18, 0.32),
		Speed = R(180, 250),
		SpreadAngle = Vector2.new(3, 3),
		ZOffset = 6,
		Transparency = NS({ 0, 1, 0.2, 0.25, 0.7, 0.4, 1, 1 }),
	})
)
fed(
	"Tongue",
	0.55,
	drawn({ -- torn off and left behind, so the outline licks instead of looking like a pipe
		LightEmission = 0.1,
		Brightness = 1.25,
		EmissionDirection = Front,
		Squash = NumberSequence.new(-0.9),
		Rate = 11,
		Color = CS({ 0, "FFC890", 0.4, "FFA860", 1, "FF7A38" }),
		Lifetime = R(0.35, 0.65),
		Speed = R(45, 95),
		Drag = 1.1,
		SpreadAngle = Vector2.new(32, 32),
		Acceleration = Vector3.new(0, 26, 0),
		ZOffset = -2,
		Transparency = NS({ 0, 0.6, 0.15, 0.1, 0.6, 0.3, 1, 1 }),
	})
)
fed(
	"Soot",
	1.0,
	puff({
		LightEmission = 0,
		LightInfluence = 0.2,
		Color = CS({ 0, "7A4222", 0.3, "302622", 1, "1C1A1A" }),
		EmissionDirection = Front,
		Rate = 1.6,
		Lifetime = R(1.3, 2.2),
		Speed = R(24, 44),
		Drag = 0.8,
		SpreadAngle = Vector2.new(28, 28),
		Acceleration = Vector3.new(0, 20, 0),
		ZOffset = -8,
		Transparency = NS({ 0, 1, 0.25, 0.6, 0.6, 0.75, 1, 1 }),
	})
)
fed(
	"Soft",
	1.5,
	soft({ -- behind the caster: slow, wide and see-through
		EmissionDirection = Front,
		Brightness = 1.05,
		Rate = 16,
		Lifetime = R(0.45, 0.8),
		Speed = R(18, 36),
		Drag = 0.8,
		SpreadAngle = Vector2.new(13, 13),
		Acceleration = Vector3.new(0, 6, 0),
		Transparency = NS({ 0, 1, 0.3, 0.64, 0.6, 0.76, 1, 1 }),
	})
)
fed(
	"Wisp",
	0.6,
	drawn({ -- a few real flames in it
		LightEmission = 0.2,
		EmissionDirection = Front,
		Rate = 7,
		Lifetime = R(0.35, 0.6),
		Speed = R(26, 46),
		Drag = 0.8,
		SpreadAngle = Vector2.new(12, 12),
		Acceleration = Vector3.new(0, 8, 0),
		Transparency = NS({ 0, 0.9, 0.3, 0.45, 0.6, 0.6, 1, 1 }),
	})
)
fed("Haze", 1.9, {
	Texture = T.Glow,
	Color = CS({ 0, "FF7A34", 1, "C83A14" }),
	Rate = 7,
	Lifetime = R(0.5, 0.8),
	Speed = R(8, 16),
	EmissionDirection = Front,
	ZOffset = -3,
	Transparency = NS({ 0, 1, 0.5, 0.82, 1, 1 }),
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
kit.Parent = vfx.CounterFlare
local problems = player.check(model)
return ("%s: %.1f s, %s"):format(NAME, player.duration(model), #problems == 0 and "check ok" or table.concat(problems, "\n"))
