-- Run in edit mode after the GLB from vfx_sword kit.py is inserted: Workspace.SkyfallKit with its MeshParts.
-- Makes ReplicatedStorage.VFX.SkySword.Kit and the particle template ReplicatedStorage.VFX.SkyfallVerdict. Safe to run again.
local HttpService, RS = game:GetService("HttpService"), game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "SkyfallVerdict"
local SPEC = HttpService:JSONDecode([[__KIT_JSON__]]) -- kit.json: name -> {centre xyz, size xyz}
local T = {
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Rays = "rbxassetid://81016748378633",
	Shock = "rbxassetid://132912114329203",
	Arcs = "rbxassetid://117266475730698",
	Puff = "rbxassetid://122557459397821",
}
local Sky = vfx.SkySword
local fresh = Sky:Clone() -- require() keeps the first version it saw, so read a copy
local lib = require(fresh)
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit) -- EmitFree: only where another tool already owns the name Emit
local HIT, CRACK = lib.T.hit, lib.T.crack

-- ===== kit =====
local kit = Sky:FindFirstChild("Kit")
local import = workspace:FindFirstChild("SkyfallKit") or workspace:FindFirstChild("Scene") -- the importer calls it Scene
if import then
	if kit then
		kit:Destroy()
	end
	kit = Instance.new("Folder")
	kit.Name, kit.Parent = "Kit", Sky
	local found, image = {}, {}
	for _, d in import:GetDescendants() do
		if d:IsA("MeshPart") then
			local key = d.Name
			if not SPEC[key] then -- named after the mesh data instead of the object: the object's name is one level up
				key = d.Parent.Name:gsub("_Node$", "")
			end
			found[key] = d
			local sa = d:FindFirstChildWhichIsA("SurfaceAppearance")
			image[key] = sa and sa.ColorMapContent.Uri or d.TextureID
		end
	end
	local function skin(color, mask, strength, clear)
		local a = Instance.new("SurfaceAppearance")
		a.Name, a.ColorMapContent, a.EmissiveMaskContent = "Skin", Content.fromUri(color), Content.fromUri(mask)
		a.EmissiveStrength = strength
		a.AlphaMode = clear and Enum.AlphaMode.Transparency or Enum.AlphaMode.Overlay
		return a
	end
	local blade = skin(image.Piece01, image.TexBladeGlow, 3)
	local hilt = skin(image.Hilt, image.TexHiltGlow, 1.6)
	blade.EmissiveTint, hilt.EmissiveTint = Color3.fromHex("FF5A32"), Color3.fromHex("FFE2D8") -- white glow over red runes reads pink; the hilt stays silver
	for name, v in SPEC do
		if name:sub(1, 3) == "Tex" then
			continue
		end
		local p = assert(found[name], "missing from the import: " .. name):Clone()
		p:ClearAllChildren()
		p.Name, p.Anchored, p.CanCollide, p.CastShadow, p.DoubleSided = name, true, false, false, true
		p.TextureID, p.Material, p.Color = "", Enum.Material.SmoothPlastic, Color3.new(1, 1, 1)
		p:SetAttribute("Center", Vector3.new(v[1], v[2], v[3]))
		p:SetAttribute("Rest", Vector3.new(math.max(v[4], 0.01), math.max(v[5], 0.01), math.max(v[6], 0.01)))
		p.Size = p:GetAttribute("Rest")
		p.CFrame = CFrame.identity
		local s = name == "Hilt" and hilt:Clone()
			or (name == "BladeWhole" or name:sub(1, 5) == "Piece") and blade:Clone()
			or skin(image[name], image.TexWhite, ({ Cloud = 0.9, Cracks = 2.2, Seal = 2.2, Dust = 0.55, Wind = 1.6 })[name], true)
		s.Parent = p
		p.Parent = kit
	end
	local shaft = Instance.new("Beam")
	shaft.Name, shaft.Texture, shaft.FaceCamera, shaft.Segments = "Shaft", image.TexShaft, true, 10
	shaft.TextureMode, shaft.TextureLength, shaft.TextureSpeed = Enum.TextureMode.Stretch, 1, 0
	shaft.LightEmission, shaft.LightInfluence, shaft.Brightness, shaft.Enabled = 1, 0, 1.6, false
	shaft.Color = ColorSequence.new(Color3.fromHex("FF5A5E"), Color3.fromHex("FFC2B8"))
	shaft.Parent = kit
end
assert(kit, "insert the GLB as Workspace.SkyfallKit first")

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
model:SetAttribute("Length", lib.T.length)
local root = Instance.new("Part")
root.Name, root.Size, root.Anchored, root.Transparency = "Root", Vector3.one, true, 1
root.CanCollide, root.CanTouch, root.CanQuery, root.CastShadow = false, false, false, false
root.CFrame, root.Parent = CFrame.identity, model
model.PrimaryPart = root
local function att(name, cf)
	local a = Instance.new("Attachment")
	a.Name, a.CFrame, a.Parent = name, typeof(cf) == "Vector3" and CFrame.new(cf) or cf or CFrame.identity, root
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
local G4, One = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
local RED = CS({ 0, "FFF0EA", 0.3, "FF6A66", 1, "B00818" })
local ASH = CS({ 0, "FFD8CC", 0.08, "B89A98", 0.4, "77707A", 1, "3A3842" })
local function flat(size, life, texture, color, alpha)
	return {
		Texture = texture,
		Orientation = VP,
		EmissionDirection = Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Color = color,
		Lifetime = R(life),
		Rotation = R(0, 360),
		Size = size,
		Transparency = alpha,
	}
end
local function puff(props)
	props.Texture, props.FlipbookLayout, props.FlipbookMode = T.Puff, G4, One
	props.LightEmission, props.LightInfluence = 0.04, 0.08
	props.Rotation = R(0, 360)
	props.Color = props.Color or ASH
	return props
end
local function needle(props)
	props.Texture, props.Orientation, props.Rotation = T.Fil, VL, R(-90)
	props.Color = props.Color or RED
	return props
end

-- ===== the calling =====
local floor, core, sky =
	att("Floor", Vector3.new(0, 0.3, 0)), att("Core", Vector3.new(0, 5, 0)), att("Sky", Vector3.new(0, 116, 0))
for i = 1, 8 do
	local a = i / 8 * math.pi * 2
	emitter(att("Rim" .. i, Vector3.new(math.cos(a) * 26, 0.2, math.sin(a) * 26)), "Rise", { 0.3, duration = 2.9 }, {
		Texture = T.Glow,
		Color = RED,
		Rate = 9,
		Lifetime = R(0.9, 1.7),
		Speed = R(6, 20),
		SpreadAngle = Vector2.new(14, 14),
		Size = NS({ 0, 0.9, 1, 0.1 }),
		Transparency = NS({ 0, 1, 0.12, 0, 1, 1 }),
		Brightness = 2,
	})
end
emitter(sky, "Bolts", { 0.7, duration = 2.6 }, { -- lightning inside the storm
	Texture = T.Arcs,
	FlipbookLayout = Enum.ParticleFlipbookLayout.Grid2x2,
	FlipbookMode = Enum.ParticleFlipbookMode.Random,
	Color = CS({ 0, "FFE8E0", 1, "FF3040" }),
	Rate = 9,
	Lifetime = R(0.10, 0.2),
	Speed = R(60, 260),
	SpreadAngle = Vector2.new(180, 6),
	EmissionDirection = Front,
	Rotation = R(0, 360),
	Size = NS({ 0, 26, 1, 34 }),
	Transparency = NS({ 0, 0, 0.5, 0.35, 1, 1 }),
	Brightness = 2,
	ZOffset = 4,
})

emitter(
	att("Hole", Vector3.new(0, 132, 0)),
	"Backlight",
	{ 1.2, count = 1 },
	{ -- the sky behind the hole burns, so the blade reads as a silhouette
		Texture = T.Glow,
		Color = CS({ 0, "FF7A78", 1, "FFC4BA" }),
		Lifetime = R(lib.T.crack + 0.6 - 1.2),
		LockedToPart = true,
		Size = NS({ 0, 60, 0.4, 118, 0.52, 150, 1, 110 }),
		Transparency = NS({ 0, 1, 0.3, 0.45, 0.5, 0.25, 0.8, 0.5, 1, 1 }),
		ZOffset = -12,
	}
)

-- ===== the ring of swords =====
for i, s in lib.sites() do
	local a = att("Site" .. i, s.position + Vector3.new(0, 0.4, 0))
	emitter(a, "Ring", { s.at, count = 1 }, flat(NS({ 0, 3, 0.4, 15, 1, 20 }), 0.35, T.Shock, RED, NS({ 0, 0.1, 1, 1 })))
	emitter(
		a,
		"Sparks",
		{ s.at, count = 9 },
		needle({
			Lifetime = R(0.25, 0.5),
			Speed = R(35, 80),
			Drag = 3,
			SpreadAngle = Vector2.new(65, 65),
			Size = NS({ 0, 5, 1, 1 }),
			Transparency = NS({ 0, 0, 1, 1 }),
			Brightness = 2,
		})
	)
	emitter(
		a,
		"Dust",
		{ s.at + 0.02, count = 3 },
		puff({
			Lifetime = R(0.9, 1.4),
			Speed = R(10, 20),
			Drag = 3,
			SpreadAngle = Vector2.new(75, 75),
			Size = NS({ 0, 4, 0.3, 9, 1, 14 }),
			Transparency = NS({ 0, 1, 0.08, 0.35, 0.5, 0.65, 1, 1 }),
		})
	)
	local up = att("SiteTop" .. i, s.position + Vector3.new(0, 80, 0))
	local streak = Instance.new("Beam")
	streak.Name, streak.Attachment0, streak.Attachment1, streak.Width0, streak.Width1 = "Streak" .. i, a, up, 2.2, 0.4
	streak.Texture, streak.TextureMode, streak.TextureLength = kit.Shaft.Texture, Enum.TextureMode.Stretch, 1
	streak.FaceCamera, streak.LightEmission, streak.LightInfluence, streak.Brightness = true, 1, 0, 2
	streak.Color, streak.Transparency, streak.Enabled = RED, NS({ 0, 0, 0.6, 0.4, 1, 1 }), false
	streak:SetAttribute("EmitDelay", s.at - 0.1)
	streak:SetAttribute("EmitDuration", 0.17)
	streak.Parent = root
end

-- ===== the blow =====
emitter(core, "Flash", { HIT, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "FF5058" }),
	Lifetime = R(0.28),
	LockedToPart = true,
	ZOffset = 8,
	Size = NS({ 0, 60, 0.3, 120, 1, 150 }),
	Transparency = NS({ 0, 0.05, 0.35, 0.45, 1, 1 }),
	Brightness = 2,
})
emitter(core, "Rays", { HIT, count = 2 }, {
	Texture = T.Rays,
	Color = RED,
	Lifetime = R(0.35, 0.55),
	LockedToPart = true,
	Rotation = R(0, 360),
	RotSpeed = R(-14, 14),
	ZOffset = 6,
	Size = NS({ 0, 40, 0.3, 105, 1, 125 }),
	Transparency = NS({ 0, 0.2, 0.4, 0.5, 1, 1 }),
	Brightness = 1.6,
})
emitter(
	floor,
	"Front",
	{ HIT, count = 1 },
	flat(NS({ 0, 10, 0.4, 130, 1, 190 }), 0.7, T.Shock, RED, NS({ 0, 0, 0.5, 0.35, 1, 1 }))
)
emitter(
	floor,
	"Front2",
	{ HIT + 0.2, count = 1 },
	flat(NS({ 0, 8, 0.4, 90, 1, 135 }), 0.9, T.Shock, RED, NS({ 0, 0.3, 0.5, 0.6, 1, 1 }))
)
emitter(
	core,
	"Needles",
	{ HIT + 0.01, count = 90 },
	needle({
		Lifetime = R(0.45, 1.1),
		Speed = R(80, 210),
		Drag = 2.6,
		EmissionDirection = Top,
		SpreadAngle = Vector2.new(84, 84),
		Acceleration = Vector3.new(0, -60, 0),
		Size = NS({ 0, 11, 0.5, 6, 1, 1 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2.4,
	})
)
for i = 1, 12 do
	local a = (i - 0.5) / 12 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("Surge" .. i, CFrame.lookAt(dir * 7 + Vector3.new(0, 3, 0), dir * 60 + Vector3.new(0, 12, 0)))
	emitter(
		seat,
		"Dust",
		{ HIT + 0.03, count = 2 },
		puff({
			EmissionDirection = Front,
			Lifetime = R(1.8, 2.8),
			Speed = R(40, 100),
			Drag = 2.5,
			SpreadAngle = Vector2.new(13, 9),
			Size = NS({ 0, 6, 0.2, 16, 1, 32 }),
			Transparency = NS({ 0, 1, 0.05, 0.35, 0.5, 0.62, 1, 1 }),
		})
	)
end
emitter(
	core,
	"Plume",
	{ HIT + 0.05, count = 12 },
	puff({ -- thrown up along the blade
		EmissionDirection = Top,
		Lifetime = R(1.6, 2.6),
		Speed = R(25, 75),
		Drag = 2.2,
		SpreadAngle = Vector2.new(26, 26),
		Size = NS({ 0, 7, 0.25, 15, 1, 28 }),
		Transparency = NS({ 0, 1, 0.05, 0.4, 0.5, 0.68, 1, 1 }),
		ZOffset = -4,
	})
)
-- ===== it stands there, burning =====
emitter(core, "Embers", { HIT + 0.25, duration = CRACK - HIT }, {
	Texture = T.Glow,
	Color = RED,
	Rate = 46,
	Lifetime = R(1.2, 2.3),
	Speed = R(12, 42),
	Drag = 0.8,
	SpreadAngle = Vector2.new(70, 70),
	Acceleration = Vector3.new(0, 6, 0),
	Size = NS({ 0, 1.3, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2.2,
})
emitter(core, "Smoulder", { HIT + 0.02, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FF5A58", 1, "C00C20" }),
	Lifetime = R(CRACK + 0.8 - HIT),
	LockedToPart = true,
	Size = NS({ 0, 34, 0.1, 44, 0.7, 38, 1, 20 }),
	Transparency = NS({ 0, 0.5, 0.15, 0.68, 0.7, 0.72, 1, 1 }),
	ZOffset = -2,
})
-- ===== it breaks into light, from the ground up =====
for i = 0, 5 do
	local y = 2 + i * 10.5
	emitter(att("Break" .. i, Vector3.new(y * 0.087, y, 0)), "Motes", { CRACK + i * 0.15, duration = 0.45 }, {
		Texture = T.Glow,
		Color = CS({ 0, "FFFFFF", 0.3, "FF8A80", 1, "D01428" }),
		Rate = 42,
		Lifetime = R(0.8, 1.35),
		Speed = R(6, 26),
		Drag = 1.2,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, 18, 0),
		Size = NS({ 0, 1.5, 1, 0.1 }),
		Transparency = NS({ 0, 0, 0.6, 0.1, 1, 1 }),
		Brightness = 2.4,
	})
end
local function lamp(seat, name, hex, power, range, delay, duration)
	local l = Instance.new("PointLight")
	l.Name, l.Color, l.Brightness, l.Range, l.Enabled = name, Color3.fromHex(hex), power, range, false
	l:SetAttribute("EmitDelay", delay)
	l:SetAttribute("EmitDuration", duration)
	l.Parent = seat
end
lamp(att("Lamp", Vector3.new(0, 14, 0)), "Blow", "FF6A48", 4.5, 60, HIT, 3.4)
lamp(att("Lamp2", Vector3.new(0, 10, 16)), "Call", "FF3040", 2.4, 46, 0.3, 3.2)

model.Parent = vfx
fresh:Destroy()
local problems = player.check(model)
local parts, count = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		parts += 1
		count += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, kit %d; %s"):format(
	NAME,
	player.duration(model),
	parts,
	count,
	#kit:GetChildren(),
	#problems == 0 and "check ok" or table.concat(problems, "\n")
)
