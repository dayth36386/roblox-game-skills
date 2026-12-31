-- Run in edit mode after the GLB from scripts/gyre/kit.py is imported (Workspace.Scene).
-- Makes ReplicatedStorage.VFX.GyrePalm.Kit and the particle template ReplicatedStorage.VFX.MaelstromPalm. Safe to run again.
local HttpService, RS = game:GetService("HttpService"), game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "MaelstromPalm"
local SPEC = HttpService:JSONDecode([[__KIT_JSON__]]) -- GyreKit.json: name -> {centre xyz, size xyz}
local T = {
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Rays = "rbxassetid://81016748378633",
	Shock = "rbxassetid://132912114329203",
	Puff = "rbxassetid://122557459397821",
	Arcs = "rbxassetid://117266475730698",
	Wisp = "rbxassetid://118810376099814",
}
local Gyre = vfx.GyrePalm
local fresh = Gyre:Clone() -- require() keeps the first version it saw, so read a copy
local lib = require(fresh)
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
local t = lib.T

-- ===== kit =====
local STRENGTH = { Thread = 0.9, Gale = 0.4, Vane = 0.5, Drill = 0.8, Band = 0.9, Carve = 0.5 } -- higher and the strokes melt into one white blob
local kit = Gyre:FindFirstChild("Kit")
local import = workspace:FindFirstChild("Scene")
if import and import:FindFirstChild("Gale", true) then
	if kit then
		kit:Destroy()
	end
	kit = Instance.new("Folder")
	kit.Name, kit.Parent = "Kit", Gyre
	local found, image = {}, {}
	for _, d in import:GetDescendants() do
		if d:IsA("MeshPart") then
			local key = SPEC[d.Name] and d.Name or d.Parent.Name:gsub("_Node$", "")
			local skin = d:FindFirstChildWhichIsA("SurfaceAppearance")
			found[key], image[key] = d, skin and skin.ColorMapContent.Uri or d.TextureID
		end
	end
	local sky = vfx:FindFirstChild("SkySword") -- an all-white picture that is already uploaded, for the glow mask
	local white = image.Tex_White or sky and sky.Kit.Cloud.Skin.EmissiveMaskContent.Uri
	assert(white, "no white mask: pack White.png with the kit")
	for name, strength in STRENGTH do
		local v = SPEC[name]
		local p = assert(found[name], "missing from the import: " .. name):Clone()
		p:ClearAllChildren()
		p.Name, p.Anchored, p.CanCollide, p.CastShadow, p.DoubleSided = name, true, false, false, true
		p.TextureID, p.Material, p.Color = "", Enum.Material.SmoothPlastic, Color3.new(1, 1, 1)
		p:SetAttribute("Center", Vector3.new(v[1], v[2], v[3]))
		p:SetAttribute("Rest", Vector3.new(v[4], math.max(v[5], 0.01), v[6]))
		p.Size, p.CFrame = p:GetAttribute("Rest"), CFrame.identity
		local a = Instance.new("SurfaceAppearance")
		a.Name, a.ColorMapContent, a.EmissiveMaskContent = "Skin", Content.fromUri(image[name]), Content.fromUri(white)
		a.EmissiveStrength, a.AlphaMode = strength, Enum.AlphaMode.Transparency
		a.Parent, p.Parent = p, kit
	end
end
assert(kit, "import the GLB first")
local stray = kit:FindFirstChild("Cloud")
if stray then
	stray:Destroy()
end
for name, strength in STRENGTH do
	kit[name].Skin.EmissiveStrength = strength
end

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
local gather = part("Gather", Vector3.one * 26, Enum.PartType.Ball)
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
local MIST = CS({ 0, "D3E6F8", 0.3, "9DB4CF", 1, "4C586C" })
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
local function whirl(size, life, rate, alpha) -- crescents of wind turning about one point
	return {
		Texture = T.Wisp,
		Rate = rate,
		Lifetime = life,
		LockedToPart = true,
		Rotation = R(0, 360),
		RotSpeed = R(500, 900),
		Size = size,
		Transparency = NS({ 0, 1, 0.25, alpha, 0.6, alpha, 1, 1 }),
		Brightness = 1.6,
		ZOffset = 1,
	}
end

-- ===== in the hand =====
local orb = att("Orb")
emitter(orb, "Halo", { t.form + 0.1, duration = t.hit - t.form - 0.1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "6FC4FF", 1, "2A7BFF" }),
	Rate = 24,
	Lifetime = R(0.18),
	LockedToPart = true,
	Size = NS({ 0, 4.4, 1, 5.6 }),
	Transparency = NS({ 0, 1, 0.5, 0.84, 1, 1 }),
	ZOffset = -1.5,
})
emitter(orb, "Whirl", { 0.45, duration = t.dash - 0.45 }, whirl(NS({ 0, 2.2, 1, 4.2 }), R(0.2, 0.32), 9, 0.45))
gather.CFrame = CFrame.identity
emitter(
	gather,
	"Streams",
	{ 0.25, duration = t.draw - 0.35 },
	needle({ -- air drawn in from all round
		Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		SpreadAngle = Vector2.zero,
		Rate = 60,
		Lifetime = R(0.4, 0.55),
		Speed = R(22, 27),
		Size = NS({ 0, 1.7, 1, 0.4 }),
		Transparency = NS({ 0, 1, 0.3, 0.55, 0.85, 0.5, 1, 1 }),
		Brightness = 1.6,
	})
)
local feet = att("Feet", CFrame.new(0, 0.4, 0))
emitter(
	feet,
	"Stir",
	{ 0.5, duration = t.draw - 0.5 },
	puff({
		EmissionDirection = Front,
		Rate = 18,
		Lifetime = R(0.9, 1.5),
		Speed = R(14, 28),
		Drag = 2,
		SpreadAngle = Vector2.new(4, 180),
		Size = NS({ 0, 3, 1, 11 }),
		Transparency = NS({ 0, 1, 0.15, 0.7, 0.5, 0.8, 1, 1 }),
	})
)
emitter(
	orb,
	"Wake", -- dust torn along behind the runner
	{ t.dash, duration = t.hit - t.dash },
	puff({
		Rate = 95,
		Lifetime = R(0.7, 1.3),
		Speed = R(2, 9),
		Drag = 2,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 2.5, 0.3, 6, 1, 11 }),
		Transparency = NS({ 0, 1, 0.08, 0.45, 0.5, 0.7, 1, 1 }),
	})
)
-- ===== the dash =====
emitter(feet, "Kick", { t.dash, count = 1 }, flat(NS({ 0, 4, 0.4, 34, 1, 48 }), 0.45, NS({ 0, 0.5, 1, 1 })))
emitter(
	feet,
	"KickDust",
	{ t.dash, count = 18 },
	puff({
		EmissionDirection = Front,
		Lifetime = R(0.8, 1.4),
		Speed = R(12, 30),
		Drag = 3,
		SpreadAngle = Vector2.new(8, 180),
		Size = NS({ 0, 3, 0.3, 7, 1, 12 }),
		Transparency = NS({ 0, 1, 0.08, 0.4, 0.5, 0.65, 1, 1 }),
	})
)
-- ===== the grind =====
local GRIND = t.squeeze - t.hit
local hit = att("Hit") -- looks back at the caster
emitter(hit, "Flash", { t.hit, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "3C90FF" }),
	Lifetime = R(0.22),
	LockedToPart = true,
	Size = NS({ 0, 9, 0.3, 17, 1, 22 }),
	Transparency = NS({ 0, 0.1, 0.4, 0.55, 1, 1 }),
	Brightness = 2,
	ZOffset = 3,
})
emitter(hit, "Ring", { t.hit, count = 1 }, flat(NS({ 0, 5, 0.4, 28, 1, 38 }), 0.4, NS({ 0, 0.6, 0.5, 0.82, 1, 1 }), Front))
emitter(
	hit,
	"Sparks",
	{ t.hit, count = 14, duration = GRIND },
	needle({
		EmissionDirection = Front,
		Rate = 55,
		Lifetime = R(0.25, 0.55),
		Speed = R(45, 140),
		Drag = 2.5,
		SpreadAngle = Vector2.new(82, 82),
		Acceleration = Vector3.new(0, -50, 0),
		Size = NS({ 0, 2.6, 1, 0.4 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.2,
	})
)
emitter(hit, "Glow", { t.hit, duration = GRIND }, {
	Texture = T.Glow,
	Color = CS({ 0, "62B8FF", 1, "2266FF" }),
	Rate = 22,
	Lifetime = R(0.2),
	LockedToPart = true,
	Size = NS({ 0, 14, 1, 18 }),
	Transparency = NS({ 0, 1, 0.5, 0.74, 1, 1 }),
	ZOffset = -2,
})
emitter(hit, "Whirl", { t.hit + 0.05, duration = GRIND - 0.05 }, whirl(NS({ 0, 6, 1, 13 }), R(0.18, 0.3), 9, 0.5))
emitter(
	hit,
	"Chips",
	{ t.hit + 0.05, duration = GRIND },
	puff({
		EmissionDirection = Front,
		Rate = 30,
		Lifetime = R(0.8, 1.4),
		Speed = R(14, 34),
		Drag = 2.4,
		SpreadAngle = Vector2.new(80, 80),
		Size = NS({ 0, 3, 1, 14 }),
		Transparency = NS({ 0, 1, 0.1, 0.6, 0.5, 0.75, 1, 1 }),
	})
)
-- ===== the storm =====
local B = t.burst
local blast = att("Blast")
emitter(blast, "Flash", { B, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "3C8CFF" }),
	Lifetime = R(0.26),
	LockedToPart = true,
	ZOffset = 8,
	Size = NS({ 0, 30, 0.3, 62, 1, 74 }),
	Transparency = NS({ 0, 0.1, 0.35, 0.5, 1, 1 }),
	Brightness = 2,
})
emitter(blast, "Halo", { B + 0.02, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "4FA8FF", 1, "1A50E0" }),
	Lifetime = R(t.rise + 0.6 - B),
	LockedToPart = true,
	Size = NS({ 0, 46, 0.15, 74, 0.75, 80, 1, 50 }),
	Transparency = NS({ 0, 0.35, 0.15, 0.55, 0.75, 0.62, 1, 1 }),
	ZOffset = 64, -- in front of the dust, as if it shone through
})
emitter(blast, "Whirl", { B + 0.05, duration = t.rise - B }, whirl(NS({ 0, 38, 1, 64 }), R(0.35, 0.6), 5, 0.6))
emitter(
	blast,
	"Needles",
	{ B + 0.01, count = 26 },
	needle({
		EmissionDirection = Top,
		Lifetime = R(0.4, 0.9),
		Speed = R(90, 260),
		Drag = 2.4,
		SpreadAngle = Vector2.new(130, 130),
		Size = NS({ 0, 6, 0.5, 4, 1, 0.6 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.2,
	})
)
emitter(blast, "Motes", { B + 0.4, duration = t.rise - B }, {
	Texture = T.Glow,
	Color = BLUE,
	Rate = 34,
	Lifetime = R(0.9, 1.7),
	Speed = R(14, 40),
	Drag = 1,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 5, 0),
	Size = NS({ 0, 1.2, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
emitter(
	blast,
	"Vapour", -- damp air squeezed out in a pale ball
	{ B + 0.02, count = 26 },
	glowing({
		Lifetime = R(0.9, 1.7),
		Speed = R(45, 120),
		Drag = 3.2,
		ZOffset = 14,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 10, 0.25, 24, 1, 42 }),
		Transparency = NS({ 0, 1, 0.05, 0.3, 0.45, 0.6, 1, 1 }),
	})
)
local ground = att("G_Ring", CFrame.new(0, 0.35, 0))
emitter(ground, "Front", { B, count = 1 }, flat(NS({ 0, 14, 0.4, 150, 1, 215 }), 0.7, NS({ 0, 0.55, 0.4, 0.8, 1, 1 })))
emitter(ground, "Front2", { B + 0.22, count = 1 }, flat(NS({ 0, 12, 0.4, 100, 1, 150 }), 0.9, NS({ 0, 0.6, 0.5, 0.8, 1, 1 })))
for i = 1, 12 do -- dust is thrown sideways, the way the storm turns
	local a = (i - 0.5) / 12 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local along = Vector3.new(dir.Z, 0, -dir.X)
	local seat =
		att("G_Surge" .. i, CFrame.lookAt(dir * 17 + Vector3.new(0, 9, 0), dir * 48 + along * 42 + Vector3.new(0, 19, 0)))
	emitter(
		seat,
		"Dust",
		{ B + 0.03, count = 4 },
		puff({
			EmissionDirection = Front,
			Lifetime = R(1.6, 3.2),
			Speed = R(50, 115),
			Drag = 2.4,
			SpreadAngle = Vector2.new(12, 9),
			ZOffset = 5,
			Size = NS({ 0, 8, 0.2, 20, 1, 40 }),
			Transparency = NS({ 0, 1, 0.05, 0.4, 0.5, 0.66, 1, 1 }),
		})
	)
end

-- ===== the cyclone =====
local RISE, LOOSE = t.rise, t.loose
emitter(ground, "Rise", { RISE, count = 1 }, flat(NS({ 0, 20, 0.4, 130, 1, 190 }), 0.9, NS({ 0, 0.6, 0.5, 0.8, 1, 1 })))
for i = 1, 8 do -- dust dragged round the foot and up
	local a = i / 8 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local along = Vector3.new(dir.Z, 0, -dir.X)
	local seat = att("G_Foot" .. i, CFrame.lookAt(dir * 25 + Vector3.new(0, 3, 0), dir * 16 + along * 26 + Vector3.new(0, 15, 0)))
	emitter(
		seat,
		"Dust",
		{ RISE - 0.2, duration = LOOSE - RISE },
		puff({
			EmissionDirection = Front,
			Rate = 4,
			Lifetime = R(1.2, 1.9),
			Speed = R(26, 48),
			Drag = 0.8,
			SpreadAngle = Vector2.new(10, 10),
			ZOffset = 12,
			Size = NS({ 0, 7, 0.3, 16, 1, 30 }),
			Transparency = NS({ 0, 1, 0.15, 0.55, 0.5, 0.7, 1, 1 }),
		})
	)
end
for i = 1, 26 do -- dust that shows the wind; GyrePalm runs these seats round (see swirl)
	local lit = i % 2 == 0 -- the inner half is lit by the ball, the outer half is thin and dark: together they read as light inside dust
	local k = (i - 1) / 25
	local seat = att("Swirl" .. i)
	seat:SetAttribute("Index", i)
	seat:SetAttribute("K", k)
	seat:SetAttribute("Wide", lit and 0.72 or 1.12)
	local wide = (lit and 11 or 9) + (lit and 15 or 13) * k
	local cloud = puff({
		Rate = lit and 10 or 12,
		Lifetime = lit and R(0.8, 1.3) or R(0.9, 1.5),
		Speed = R(1, 6),
		SpreadAngle = Vector2.new(180, 180),
		RotSpeed = R(-50, 50),
		VelocityInheritance = 0.12,
		Acceleration = Vector3.new(0, 7, 0),
		Size = NS({ 0, wide * 0.5, 0.25, wide, 1, wide * 1.7 }),
		Transparency = lit and NS({ 0, 1, 0.12, 0.3, 0.55, 0.6, 1, 1 }) or NS({ 0, 1, 0.12, 0.62, 0.55, 0.78, 1, 1 }),
	})
	cloud.Color = lit and LIT or MIST
	cloud.LightEmission = lit and 0.45 or 0.1
	emitter(seat, "Dust", { B + 0.04 + 0.01 * i, duration = LOOSE - B }, cloud)
end
for i = 1, 12 do -- the turning cloud it hangs from
	local seat = att("Swirl" .. 40 + i)
	seat:SetAttribute("Index", i * 1.31)
	seat:SetAttribute("K", 1.05 + 0.95 * i / 12)
	local cloud = puff({
		Rate = 5,
		Lifetime = R(2.0, 3.0),
		Speed = R(1, 5),
		SpreadAngle = Vector2.new(180, 180),
		RotSpeed = R(-20, 20),
		Size = NS({ 0, 22, 0.3, 40, 1, 60 }),
		Transparency = NS({ 0, 1, 0.25, 0.5, 0.6, 0.66, 1, 1 }),
	})
	cloud.Color = CS({ 0, "8E9DB2", 0.4, "5F6B7E", 1, "2E343F" })
	emitter(seat, "Cloud", { RISE - 0.1, duration = LOOSE - RISE + 0.1 }, cloud)
end
for i = 1, 4 do -- lightning in the funnel
	local seat = att("G_Bolt" .. i, CFrame.new(0, i * 30 - 12, 0))
	emitter(seat, "Bolts", { RISE + 0.35 + i * 0.12, duration = LOOSE - RISE - 0.6 }, {
		Texture = T.Arcs,
		FlipbookLayout = Enum.ParticleFlipbookLayout.Grid2x2,
		FlipbookMode = Enum.ParticleFlipbookMode.Random,
		Color = CS({ 0, "F4FCFF", 1, "4FA4FF" }),
		Rate = 3,
		Lifetime = R(0.1, 0.2),
		Speed = R(40, 160),
		SpreadAngle = Vector2.new(180, 20),
		EmissionDirection = Front,
		Rotation = R(0, 360),
		Size = NS({ 0, 26 + 5 * i, 1, 34 + 6 * i }),
		Transparency = NS({ 0, 0, 0.5, 0.35, 1, 1 }),
		Brightness = 2,
		ZOffset = 8,
	})
end
emitter(att("G_Embers", CFrame.new(0, 12, 0)), "Lift", { RISE, duration = LOOSE - RISE }, { -- light carried up the middle
	Texture = T.Glow,
	Color = BLUE,
	Rate = 24,
	Lifetime = R(1.4, 2.2),
	Speed = R(40, 80),
	SpreadAngle = Vector2.new(24, 24),
	Size = NS({ 0, 1.8, 1, 0.3 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})
local climb = att("Climb")
emitter(climb, "Halo", { RISE + 0.3, duration = LOOSE - RISE - 0.4 }, {
	Texture = T.Glow,
	Color = CS({ 0, "6FC4FF", 1, "2A7BFF" }),
	Rate = 14,
	Lifetime = R(0.3),
	LockedToPart = true,
	Size = NS({ 0, 58, 1, 74 }),
	Transparency = NS({ 0, 1, 0.5, 0.74, 1, 1 }),
	ZOffset = 34,
})
-- ===== the sky =====
local sky = att("Top")
emitter(sky, "Flash", { LOOSE, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "3C8CFF" }),
	Lifetime = R(0.4),
	LockedToPart = true,
	ZOffset = 70,
	Size = NS({ 0, 60, 0.3, 135, 1, 165 }),
	Transparency = NS({ 0, 0.1, 0.35, 0.5, 1, 1 }),
	Brightness = 2,
})
emitter(sky, "Front", { LOOSE + 0.02, count = 1 }, flat(NS({ 0, 30, 0.4, 190, 1, 270 }), 1.1, NS({ 0, 0.55, 0.4, 0.8, 1, 1 })))
emitter(
	sky,
	"Needles",
	{ LOOSE + 0.01, count = 30 },
	needle({
		Lifetime = R(0.8, 1.6),
		Speed = R(90, 260),
		Drag = 1.8,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -40, 0),
		Size = NS({ 0, 7, 0.5, 5, 1, 0.6 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.2,
	})
)
emitter(
	sky,
	"Vapour",
	{ LOOSE + 0.02, count = 46 },
	glowing({
		EmissionDirection = Front,
		Lifetime = R(1.3, 2.3),
		Speed = R(80, 230),
		Drag = 2.6,
		ZOffset = 46,
		SpreadAngle = Vector2.new(28, 180),
		Size = NS({ 0, 14, 0.25, 32, 1, 58 }),
		Transparency = NS({ 0, 1, 0.05, 0.2, 0.45, 0.55, 1, 1 }),
	})
)
emitter(sky, "Fall", { LOOSE + 0.1, count = 80 }, { -- what is left drifts down over the crater
	Texture = T.Glow,
	Color = BLUE,
	Lifetime = R(1.6, 2.4),
	Speed = R(20, 95),
	ZOffset = 30,
	Drag = 1.3,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -22, 0),
	Size = NS({ 0, 4.2, 1, 0.5 }),
	Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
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
return ("%s: %.1f s, %d emitters, %d burst particles, kit %d; %s"):format(
	NAME,
	player.duration(model),
	count,
	burst,
	#kit:GetChildren(),
	#problems == 0 and "check ok" or table.concat(problems, "\n")
)
