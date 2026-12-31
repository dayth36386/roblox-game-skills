-- Run in edit mode after importing AbyssKit.glb. Makes VFX.AbyssBeam.Kit (models and beams) and VFX.AbyssTorrent (the flat layers). Safe to run again.
-- The import is looked for as Workspace.Scene, then as ServerStorage.AbyssKitImport, where this script puts it afterwards.
local RS, SS = game:GetService("ReplicatedStorage"), game:GetService("ServerStorage")
local vfx = RS.VFX
local NAME = "AbyssTorrent"
local scene = workspace:FindFirstChild("Scene")
if not (scene and scene:FindFirstChild("Maw", true)) then
	scene = SS:FindFirstChild("AbyssKitImport")
end
assert(scene, "import AbyssKit.glb first")
local T = { -- pictures that were already there
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Shock = "rbxassetid://132912114329203",
	Puff = "rbxassetid://122557459397821",
	Rays = "rbxassetid://81016748378633",
}
for _, d in scene:GetDescendants() do -- the new ones come as cards named Tex_Abyss_<Name>
	if d:IsA("MeshPart") and d.Name:sub(1, 10) == "Tex_Abyss_" then
		local skin = d:FindFirstChildWhichIsA("SurfaceAppearance")
		local id = skin and skin.ColorMapContent.Uri or d.TextureID
		T[d.Name:sub(11):gsub("%.flipbook$", "")] = id
	end
end

-- ===== the models: unlit, the picture is the light =====
local oldKit = vfx.AbyssBeam:FindFirstChild("Kit")
if oldKit then
	oldKit:Destroy() -- only ever this script's own output
end
local kit = Instance.new("Folder")
kit.Name = "Kit"
-- centre of each mesh in Roblox axes, from AbyssKit.json; the importer turns the models half round, so x and z change sign
local CENTRE = {
	Core = Vector3.new(-0.0987, -0.0397, 0.0133),
	Rope = Vector3.new(-0.045, -0.0271, -0.0014),
	Maw = Vector3.new(-0.0871, 0.0097, -0.4868),
	Thorns = Vector3.new(0.0363, 1.3753, -0.1203),
	Tendril = Vector3.new(0.0402, 1.1938, -0.0003),
}
for _, d in scene:GetDescendants() do
	if d:IsA("MeshPart") and CENTRE[d.Name] then
		local p = d:Clone()
		-- the picture goes on as a plain TextureID with Neon: unlit, and it is asked for again until it arrives. A SurfaceAppearance
		-- that fails once (right after the upload, or in the first moment after joining) stays blank for as long as Studio runs
		local skin = p:FindFirstChildWhichIsA("SurfaceAppearance")
		if skin then
			p.TextureID = skin.ColorMapContent.Uri
		end
		p:ClearAllChildren()
		p.Material, p.Color, p.Reflectance = Enum.Material.Neon, Color3.new(1, 1, 1), 0
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.CFrame, p.Parent = CFrame.identity, kit
		p:SetAttribute("Middle", CENTRE[d.Name] * Vector3.new(-1, 1, -1))
	end
end
for name, color in { Dome = "05020A", Ball = "000000" } do
	local p = vfx.StarBomb.Globe:Clone()
	p:ClearAllChildren()
	p.Name, p.TextureID, p.Material, p.DoubleSided, p.Color = name, "", Enum.Material.Neon, name == "Dome", Color3.fromHex(color)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Transparency = true, false, false, false, false, 0
	p.Size = Vector3.one * 2 -- radius 1
	p.CFrame, p.Parent = CFrame.identity, kit
	p:SetAttribute("Middle", Vector3.zero)
end
do
	local p = vfx.EnergyBeam.Rock:Clone()
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	p.Material, p.Color, p.CFrame, p.Parent = Enum.Material.Basalt, Color3.fromHex("2A2530"), CFrame.identity, kit
	p:SetAttribute("Middle", Vector3.zero)
end
if scene.Parent == workspace then
	scene.Name, scene.Parent = "AbyssKitImport", SS
end

local fresh = vfx.AbyssBeam:Clone() -- require() keeps the first version it saw, so read a copy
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
	e.Name, e.Enabled, e.Rate, e.LightInfluence, e.LightEmission, e.Speed = name, false, 0, 0, 0, R(0)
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
local Top = Enum.NormalId.Top
local G2, G4 = Enum.ParticleFlipbookLayout.Grid2x2, Enum.ParticleFlipbookLayout.Grid4x4
local One = Enum.ParticleFlipbookMode.OneShot
local HOT = CS({ 0, "FFF0FF", 0.3, "D27BFF", 1, "5A16D8" })
local function streak(props)
	props.Texture, props.Orientation, props.Rotation, props.LightEmission = T.Fil, VL, R(-90), 1
	props.Color, props.Brightness = props.Color or HOT, props.Brightness or 2
	return props
end
local function lying(props) -- flat on the ground
	props.Orientation, props.EmissionDirection, props.SpreadAngle, props.Speed, props.LockedToPart = VP, Top, Vector2.zero, R(0.05), true
	return props
end
local function box(name, size)
	local p = root:Clone()
	p:ClearAllChildren()
	p.Name, p.Size, p.Parent = name, Vector3.one * size, model
	return p
end
local function inward(props)
	props.Shape, props.ShapeInOut, props.ShapeStyle = Enum.ParticleEmitterShape.Sphere, Enum.ParticleEmitterShapeInOut.Inward, Enum.ParticleEmitterShapeStyle.Surface
	return streak(props)
end

-- ===== charge =====
local start, hand = att("Start", CFrame.new(0, 0.12, 0)), att("Hand")
local grow = t.hush - t.gulps[1]
emitter(start, "Pool", { 0.4, count = 1 }, lying({
	Texture = T.Pool,
	Lifetime = R(t.fire + 1.1 - 0.4),
	RotSpeed = R(7),
	Size = NS({ 0, 1, 0.12, 10, 0.24, 13, 0.36, 21, 0.48, 24, 0.62, 31, 0.68, 32, 0.74, 9, 0.78, 44, 1, 50 }),
	Transparency = NS({ 0, 0.2, 0.05, 0, 0.8, 0, 1, 1 }),
	Brightness = 1.4,
}))
emitter(hand, "Rim", { t.gulps[1], count = 1 }, { -- burning edge round the black ball
	Texture = T.Corona,
	LightEmission = 0.8,
	LockedToPart = true,
	Lifetime = R(t.fire - t.gulps[1]),
	RotSpeed = R(60),
	ZOffset = -0.4,
	Size = NS({ 0, 0.4, 0.1, 1.5, 0.28, 1.4, 0.36, 2.7, 0.54, 2.6, 0.64, 4.2, 0.88, 4.1, 0.94, 1.5, 1, 1 }),
	Transparency = NS({ 0, 0.3, 0.9, 0.1, 1, 0.5 }),
	Brightness = 1.8,
})
emitter(hand, "Haze", { t.gulps[1], count = 1 }, {
	Texture = T.Glow,
	LightEmission = 1,
	LockedToPart = true,
	Lifetime = R(t.fire - t.gulps[1]),
	Color = CS({ 0, "5A16D8", 1, "9A4BFF" }),
	ZOffset = -0.8,
	Size = NS({ 0, 1, 0.3, 5, 0.64, 10, 0.88, 11, 0.94, 3, 1, 2 }),
	Transparency = NS({ 0, 0.8, 0.5, 0.5, 0.88, 0.35, 1, 0.8 }),
})
emitter(box("Gather", 15), "Pull", { t.gulps[1], duration = grow - 0.25 }, inward({
	Rate = 60,
	Lifetime = R(0.34, 0.42),
	Speed = R(15, 19),
	Size = NS({ 0, 0.3, 0.4, 1.9, 1, 0.5 }),
	Transparency = NS({ 0, 1, 0.3, 0.2, 0.85, 0, 1, 1 }),
}))
emitter(hand, "Smother", { 0.9, duration = t.hush - 1.0 }, { -- black fire that licks off the ball
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	Rate = 11,
	Lifetime = R(0.4, 0.65),
	Speed = R(1, 3),
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 7, 0),
	Rotation = R(0, 360),
	ZOffset = -0.6,
	Size = NS({ 0, 1.2, 1, 3.2 }),
	Transparency = NS({ 0, 0, 0.25, 0.05, 0.42, 0.7, 0.5, 1, 1, 1 }),
	Brightness = 1.4,
})
for i, at in t.gulps do -- the ground feels every swallow
	emitter(start, "Gulp" .. i, { at, count = 1 }, lying({
		Texture = T.Shock,
		LightEmission = 1,
		Color = HOT,
		Lifetime = R(0.45),
		Rotation = R(0, 360),
		Size = NS({ 0, 16 + 8 * i, 0.7, 5, 1, 2 }),
		Transparency = NS({ 0, 1, 0.3, 0.45, 0.9, 0.3, 1, 1 }),
	}))
end

-- ===== release =====
for i, at in { t.fire, t.surge } do
	emitter(hand, "Flash" .. i, { at, count = 1 }, {
		Texture = T.Glow,
		LightEmission = 1,
		LockedToPart = true,
		Color = CS({ 0, "FFE6FF", 1, i == 1 and "7A22F0" or "E0309A" }),
		Lifetime = R(0.45),
		ZOffset = 1,
		Size = NS({ 0, 8, 0.15, 20, 1, 26 }),
		Transparency = NS({ 0, 0.1, 0.2, 0.35, 1, 1 }),
	})
	for k = 1, 3 do -- pressure rings flung along the beam
		emitter(hand, "Ring" .. i .. k, { at + 0.05 * (k - 1), count = 1 }, {
			Texture = T.Shock,
			Orientation = VP,
			EmissionDirection = Enum.NormalId.Front,
			LightEmission = 1,
			Speed = R(i == 1 and 26 * k or 18 * k), -- the second time the camera stands in front: they must not reach it
			Drag = i == 1 and 3 or 4,
			SpreadAngle = Vector2.zero,
			Color = HOT,
			Rotation = R(0, 360),
			Lifetime = R(0.42),
			Size = NS({ 0, 3, 0.35, i == 1 and 20 or 17, 1, i == 1 and 32 or 24 }),
			Transparency = NS({ 0, 0.1, 0.4, 0.4, 1, 1 }),
		})
	end
	emitter(start, "Shove" .. i, { at, count = 9 }, {
		Texture = T.Puff,
		FlipbookLayout = G4,
		FlipbookMode = One,
		Color = CS({ 0, "B08CF0", 0.3, "6A4C98", 1, "2A1C3C" }),
		Lifetime = R(0.6, 1.0),
		Speed = R(40, 70),
		Drag = 3.2,
		EmissionDirection = Top,
		SpreadAngle = Vector2.new(88, 88),
		Rotation = R(0, 360),
		Size = NS({ 0, 2, 0.3, 5, 1, 9 }),
		Transparency = NS({ 0, 1, 0.08, 0.55, 0.6, 0.75, 1, 1 }),
	})
	emitter(start, "Wave" .. i, { at, count = 1 }, lying({
		Texture = T.Shock,
		LightEmission = 1,
		Color = HOT,
		Lifetime = R(0.5),
		Size = NS({ 0, 5, 0.4, 42, 1, 60 }),
		Transparency = NS({ 0, 0.1, 0.4, 0.45, 1, 1 }),
	}))
end
emitter(hand, "Spray", { t.fire, duration = t.stop - t.fire }, streak({
	EmissionDirection = Enum.NormalId.Front,
	Rate = 70,
	Lifetime = R(0.16, 0.4),
	Speed = R(45, 110),
	Drag = 3,
	SpreadAngle = Vector2.new(42, 42),
	Size = NS({ 0, 1.4, 0.3, 3.2, 1, 0.6 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
}))

-- ===== where it bites =====
local tip = att("Tip")
emitter(tip, "TipGlow", { t.fire + 0.05, duration = t.stop - t.fire }, {
	Texture = T.Glow,
	LightEmission = 1,
	Color = CS({ 0, "F2C8FF", 1, "6A1FE8" }),
	Rate = 20,
	Lifetime = R(0.12, 0.2),
	LockedToPart = true,
	ZOffset = -4,
	Size = NS({ 0, 22, 1, 34 }),
	Transparency = NS({ 0, 0.5, 1, 1 }),
})
emitter(tip, "TipFire", { t.bite, duration = t.stop - t.bite }, {
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	Rate = 26,
	Lifetime = R(0.5, 0.9),
	Speed = R(16, 44),
	Drag = 1.5,
	SpreadAngle = Vector2.new(80, 80),
	EmissionDirection = Enum.NormalId.Front,
	Rotation = R(0, 360),
	Size = NS({ 0, 5, 1, 17 }),
	Transparency = NS({ 0, 0, 0.25, 0.05, 0.42, 0.7, 0.5, 1, 1, 1 }),
	Brightness = 1.4,
})
emitter(tip, "TipSpray", { t.bite, duration = t.stop - t.bite }, streak({
	Rate = 80,
	Lifetime = R(0.3, 0.8),
	Speed = R(50, 130),
	Drag = 1.6,
	SpreadAngle = Vector2.new(85, 85),
	EmissionDirection = Enum.NormalId.Front,
	Acceleration = Vector3.new(0, -50, 0),
	Size = NS({ 0, 3, 0.4, 5, 1, 1 }),
	Transparency = NS({ 0, 0, 0.7, 0.3, 1, 1 }),
}))
local flat = att("G_Floor", CFrame.new(0, 0.2, 0))
emitter(flat, "FarPool", { t.bite, count = 1 }, lying({
	Texture = T.Pool,
	Lifetime = R(t.boom - t.bite + 0.1),
	RotSpeed = R(-6),
	Size = NS({ 0, 6, 0.12, 48, 0.5, 62, 0.66, 104, 0.86, 112, 0.98, 20, 1, 10 }),
	Transparency = NS({ 0, 0, 1, 0 }),
	Brightness = 1.5,
}))

-- ===== the ball that eats the light =====
local heart = att("End")
emitter(heart, "Halo", { t.devour, count = 1 }, {
	Texture = T.Corona,
	LightEmission = 0.8,
	LockedToPart = true,
	Lifetime = R(t.boom - t.devour - 0.05),
	RotSpeed = R(35),
	ZOffset = -8,
	Size = NS({ 0, 2, 0.5, lib.BALL * 2.6, 0.76, lib.BALL * 2.8, 1, 3 }),
	Transparency = NS({ 0, 0, 0.9, 0, 1, 0.4 }),
	Brightness = 2,
})
emitter(box("Devour", 130), "Pull", { t.devour, duration = t.fold - t.devour }, inward({
	Rate = 130,
	Lifetime = R(0.38, 0.5),
	Speed = R(110, 135),
	Size = NS({ 0, 2, 0.4, 9, 1, 3 }),
	Transparency = NS({ 0, 1, 0.3, 0.25, 0.85, 0.1, 1, 1 }),
}))

-- ===== the burst =====
local B = t.boom
local core = att("G_Core", CFrame.new(0, 16, 0))
emitter(core, "Flash", { B, count = 1 }, {
	Texture = T.Glow,
	LightEmission = 1,
	Color = CS({ 0, "FFF0FF", 1, "7A22F0" }),
	Lifetime = R(0.8),
	ZOffset = -10,
	Size = NS({ 0, 70, 0.12, 150, 1, 180 }),
	Transparency = NS({ 0, 0.05, 0.15, 0.25, 0.5, 0.7, 1, 1 }),
})
emitter(core, "Shafts", { B, count = 1 }, {
	Texture = T.Rays,
	LightEmission = 1,
	Color = HOT,
	Lifetime = R(0.9),
	ZOffset = -8,
	Size = NS({ 0, 70, 0.2, 170, 1, 220 }),
	Transparency = NS({ 0, 0, 0.3, 0.35, 1, 1 }),
	Brightness = 1.6,
})
emitter(att("G_After", CFrame.new(0, 58, 0)), "Afterglow", { B + 0.1, count = 1 }, { -- stays behind the cloud so that the smoke is seen as a black shape
	Texture = T.Glow,
	LightEmission = 1,
	Color = CS({ 0, "D88BFF", 0.4, "8A3BFF", 1, "4A12B0" }),
	Lifetime = R(3.4),
	ZOffset = -70,
	Size = NS({ 0, 120, 0.2, 260, 1, 300 }),
	Transparency = NS({ 0, 0.5, 0.1, 0.05, 0.6, 0.2, 1, 1 }),
})
emitter(core, "Sparks", { B + 0.02, count = 80 }, streak({
	EmissionDirection = Top,
	Lifetime = R(0.7, 1.7),
	Speed = R(80, 210),
	Drag = 1.3,
	SpreadAngle = Vector2.new(88, 88),
	Acceleration = Vector3.new(0, -55, 0),
	Size = NS({ 0, 6, 0.4, 7, 1, 1 }),
	Transparency = NS({ 0, 0, 0.7, 0.25, 1, 1 }),
}))
for i, v in { { 0, 230, 1.0 }, { 0.14, 160, 1.2 }, { 0.32, 110, 1.3 } } do
	emitter(flat, "Shock" .. i, { B + v[1], count = 1 }, lying({
		Texture = T.Shock,
		LightEmission = 1,
		Color = HOT,
		Rotation = R(0, 360),
		Lifetime = R(v[3]),
		Size = NS({ 0, 10, 0.4, v[2] * 0.74, 1, v[2] }),
		Transparency = NS({ 0, 0, 0.4, 0.3, 1, 1 }),
		Brightness = 1.6,
	}))
end
emitter(flat, "Crater", { B, count = 1 }, lying({
	Texture = T.Crater,
	Lifetime = R(t.length - B - 0.6),
	Size = NS({ 0, 40, 0.05, 104, 1, 108 }),
	Transparency = NS({ 0, 0, 0.6, 0.05, 1, 1 }),
	Brightness = 1.6,
}))
-- simulated cloud: three sheets, each new one covers the last frame of the one before
local N, pace, at = 118, { 0.085, 0.19, 0.44 }, B
local up, life, from = N * 0.89, 4 * 0.085, 0.35
local size1 = {}
for i = 0, 16 do
	local u = i / 16
	size1[#size1 + 1] = u
	size1[#size1 + 1] = N * (from + (1 - from) * (1 - math.exp(-9 * u * life)))
end
local cloud = att("G_Cloud", CFrame.new(0, up - 3, 0))
for i = 1, 3 do
	local d, is1 = pace[i], i == 1
	local f = is1 and 0.08 or 0.92 * pace[i - 1] / (4 * d)
	local e = emitter(is1 and att("G_Ignite", CFrame.new(0, up * from - 3, 0)) or cloud, "Burst" .. i, { at, count = 1 }, {
		Texture = T["Burst" .. i],
		FlipbookLayout = G2,
		FlipbookMode = One,
		ZOffset = -6 + i * 0.2,
		Color = CS(({ { 0, "C98CFF", 1, "B77AFF" }, { 0, "C08CFF", 1, "C8A8FF" }, { 0, "C8A8FF", 1, "FFFFFF" } })[i]),
		Brightness = ({ 1.3, 1.5, 3.4 })[i],
		Lifetime = R(4 * d),
		Size = is1 and NS(size1) or NS({ 0, N, 1, N * (i == 3 and 1.05 or 1) }),
		Transparency = i == 3 and NS({ 0, 1, f, 0, 0.45, 0.12, 1, 1 }) or NS({ 0, 1, f, 0, 1, 0 }),
	})
	if is1 then
		e.EmissionDirection, e.SpreadAngle, e.Speed, e.Drag = Top, Vector2.zero, R(9 * up * (1 - from)), 9 / math.log(2)
	end
	at += 3 * d
end
for i = 1, 12 do -- wall of black smoke pushed out by the blast
	local a = (i - 1) / 12 * math.pi * 2
	emitter(att("G_Surge" .. i, CFrame.lookAt(Vector3.new(math.cos(a) * 12, 5, math.sin(a) * 12), Vector3.new(math.cos(a) * 60, 12, math.sin(a) * 60))), "Smoke", { B + 0.04, count = 2 }, {
		Texture = T.Puff,
		FlipbookLayout = G4,
		FlipbookMode = One,
		EmissionDirection = Enum.NormalId.Front,
		Color = CS({ 0, "B06CFF", 0.12, "5A2F94", 0.4, "251A34", 1, "0E0A14" }),
		Lifetime = R(1.8, 2.8),
		Speed = R(55, 115),
		Drag = 2.4,
		SpreadAngle = Vector2.new(12, 8),
		Rotation = R(0, 360),
		Size = NS({ 0, 7, 0.2, 19, 1, 36 }),
		Transparency = NS({ 0, 1, 0.06, 0.25, 0.5, 0.5, 1, 1 }),
	})
end
emitter(core, "Fire", { B + 0.05, count = 16 }, {
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	EmissionDirection = Top,
	Lifetime = R(0.8, 1.5),
	Speed = R(40, 105),
	Drag = 2,
	SpreadAngle = Vector2.new(80, 80),
	Rotation = R(0, 360),
	Size = NS({ 0, 14, 1, 42 }),
	Transparency = NS({ 0, 0, 0.25, 0.05, 0.42, 0.7, 0.5, 1, 1, 1 }),
	Brightness = 1.4,
})
emitter(core, "Ash", { B + 0.7, duration = 2.2 }, {
	Texture = T.Glow,
	LightEmission = 1,
	Color = CS({ 0, "F2C8FF", 1, "6A1FE8" }),
	Rate = 34,
	Lifetime = R(1.4, 2.2),
	Speed = R(10, 40),
	Drag = 0.9,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -8, 0),
	Size = NS({ 0, 1.1, 1, 0.2 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
})

-- ===== the black sun =====
emitter(att("Eclipse"), "Edge", { 0.8, count = 1 }, {
	Texture = T.Corona,
	LightEmission = 0.8,
	LockedToPart = true,
	Lifetime = R(t.sink + 0.6 - 0.8),
	RotSpeed = R(4),
	Size = NS({ 0, 10, 0.16, 205, 0.9, 226, 1, 40 }),
	Transparency = NS({ 0, 1, 0.12, 0.1, 0.9, 0, 1, 1 }),
	Brightness = 1.8,
})
model.Parent = vfx

-- ===== kit: what the module drives =====
local function beam(name, tex, w0, w1, z, props)
	local b = Instance.new("Beam")
	b.Name, b.Texture, b.Width0, b.Width1, b.ZOffset = name, tex, w0, w1, z
	b.FaceCamera, b.LightEmission, b.LightInfluence, b.Segments, b.Enabled, b.TextureMode = true, 0, 0, 60, false, Enum.TextureMode.Static
	local alpha = props.alpha or 0
	props.alpha = nil
	for key, v in props do
		b[key] = v
	end
	b.Transparency = b.FaceCamera and NS({ 0, 1, 0.04, alpha, 1, alpha }) or NS({ 0, alpha, 1, alpha })
	b.Parent = kit
end
beam("Halo", T.Sheath, 1.6, 6.4, -3, { alpha = 0.55, TextureLength = 95, TextureSpeed = 2.4, LightEmission = 1, Brightness = 0.9 })
beam("Sheath", T.Sheath, 1.1, 3.9, -1.5, { alpha = 0.1, TextureLength = 58, TextureSpeed = 5, LightEmission = 0.9, Brightness = 1.3 })
beam("Flow", T.Flow, 1.2, 3.9, 0, { TextureLength = 44, TextureSpeed = 5.5, Brightness = 1.6 })
beam("FlowB", T.Flow, 1.0, 3.2, 0.1, { TextureLength = 71, TextureSpeed = 3.7, Brightness = 1.6 })
beam("Coil", T.Coil, 0.9, 4.2, 4, { TextureLength = 40, TextureSpeed = 5, LightEmission = 1, Brightness = 2 })
beam("Trench", T.Trench, 15, 18, 0, { FaceCamera = false, TextureLength = 26, TextureSpeed = 0, Brightness = 1.9 })
beam("Bolt", T.Bolt, 4, 4, 0, {})
beam("Shaft", "rbxassetid://130055490417522", 1, 1, 0, {}) -- soft-edged strip for the light that escapes past the ball
emitter(kit, "Fire", { nil }, {
	Texture = T.Flame,
	FlipbookLayout = G4,
	FlipbookMode = One,
	Rate = 13,
	Lifetime = R(0.35, 0.6),
	Speed = R(20, 46),
	Drag = 1.2,
	EmissionDirection = Enum.NormalId.Front,
	SpreadAngle = Vector2.new(50, 50),
	Rotation = R(0, 360),
	ZOffset = -1,
	Size = NS({ 0, 5, 1, 12 }),
	Transparency = NS({ 0, 0, 0.25, 0.05, 0.42, 0.7, 0.5, 1, 1, 1 }),
	Brightness = 1.4,
})
kit.Parent = vfx.AbyssBeam

fresh:Destroy()
local problems = player.check(model)
local count, burst = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		burst += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %d kit pieces, %s"):format(NAME, player.duration(model), count, burst, #kit:GetChildren(), #problems == 0 and "check ok" or table.concat(problems, "\n"))
