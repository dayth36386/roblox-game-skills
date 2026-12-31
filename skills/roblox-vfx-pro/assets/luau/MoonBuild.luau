-- Run in edit mode. Makes ReplicatedStorage.VFX.Moonsever and VFX.MoonSever.Kit (katana, scabbard) for the module MoonSever. Safe to run again.
-- The sword is built from parts and the pictures are ones that other skills already uploaded, so nothing has to be uploaded.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "Moonsever"
local T = {
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Shock = "rbxassetid://132912114329203",
	Puff = "rbxassetid://122557459397821",
	Swirl = "rbxassetid://124010948065981",
}
local fresh = vfx.MoonSever:Clone() -- require() keeps the first version it saw, so read a copy
local lib = require(fresh)
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
local t = lib.T

-- ===== the sword =====
-- frame of both models: the grip (or the mouth of the scabbard) at the origin, blade along -Z, its back towards +Y
local oldKit = vfx.MoonSever:FindFirstChild("Kit")
if oldKit then
	oldKit:Destroy()
end
local kit = Instance.new("Folder")
kit.Name, kit.Parent = "Kit", vfx.MoonSever
local BLADE, GRIP = 3.5, 0.55
local function smith(name)
	local sword = Instance.new("Model")
	sword.Name = name
	local core = Instance.new("Part")
	core.Name, core.Size, core.Transparency, core.Anchored = "Core", Vector3.one * 0.1, 1, true
	core.CanCollide, core.CanTouch, core.CanQuery, core.CastShadow = false, false, false, false
	core.CFrame, core.Parent = CFrame.identity, sword
	sword.PrimaryPart = core
	local function piece(size, cf, color, material, shine, shape)
		local p = Instance.new(shape == "Wedge" and "WedgePart" or "Part")
		if shape == "Round" then
			p.Shape = Enum.PartType.Cylinder
		end
		p.Size, p.CFrame, p.Color, p.Material, p.Reflectance = size, cf, Color3.fromHex(color), material, shine or 0
		p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Massless = false, false, false, false, true
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1, weld.Parent = core, p, p
		p.Parent = sword
		return p
	end
	sword.Parent = kit
	return piece
end
local METAL, SMOOTH, CLOTH = Enum.Material.Metal, Enum.Material.SmoothPlastic, Enum.Material.Fabric
local function curve(s) -- the shallow bow of the blade, s = 0 at the guard .. 1 at the tip
	return Vector3.new(0, 0.30 * s ^ 1.7, -BLADE * s)
end
local function along(n, from, to, place) -- n short pieces that follow the bow
	for i = 1, n do
		local a, b = curve(from + (to - from) * (i - 1) / n), curve(from + (to - from) * i / n)
		place(CFrame.lookAt((a + b) / 2, b), (b - a).Magnitude + 0.02, i)
	end
end
local gripAt = CFrame.new(0, 0, -GRIP)
local katana = smith("Katana")
along(18, 0, 0.94, function(cf, long)
	cf = gripAt * cf
	katana(Vector3.new(0.055, 0.10, long), cf * CFrame.new(0, 0.05, 0), "59626F", METAL, 0.18) -- back
	katana(Vector3.new(0.04, 0.09, long), cf * CFrame.new(0, -0.035, 0), "AEBBCB", SMOOTH, 0.35) -- flat
	katana(Vector3.new(0.02, 0.045, long), cf * CFrame.new(0, -0.095, 0), "EAF2FF", SMOOTH, 0.2) -- edge
end)
do -- the tip, cut on a slant
	local a, b = curve(0.94), curve(1.0)
	katana(
		Vector3.new(0.04, 0.22, 0.26),
		gripAt * CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, -0.01, 0) * CFrame.Angles(0, math.pi, math.pi),
		"C9D6E6",
		SMOOTH,
		0.35,
		"Wedge"
	)
end
katana(Vector3.new(0.09, 0.26, 0.16), gripAt * CFrame.new(0, 0, -0.06), "C9A25A", METAL, 0.2) -- collar
katana(
	Vector3.new(0.06, 0.62, 0.62),
	gripAt * CFrame.new(0, 0, 0.04) * CFrame.Angles(0, math.pi / 2, 0),
	"1B1D24",
	METAL,
	0.1,
	"Round"
) -- guard
katana(
	Vector3.new(0.05, 0.68, 0.68),
	gripAt * CFrame.new(0, 0, 0.05) * CFrame.Angles(0, math.pi / 2, 0),
	"A9853F",
	METAL,
	0.15,
	"Round"
)
for i = 1, 9 do -- wrapped grip
	local z = 0.13 + (i - 1) * 0.125
	katana(Vector3.new(0.15, 0.21, 0.13), gripAt * CFrame.new(0, 0, z), "E9E6DC", CLOTH)
	for s = -1, 1, 2 do
		katana(Vector3.new(0.175, 0.055, 0.17), gripAt * CFrame.new(0, 0, z) * CFrame.Angles(s * 0.85, 0, 0), "1E2A4A", CLOTH)
	end
end
katana(Vector3.new(0.18, 0.24, 0.08), gripAt * CFrame.new(0, 0, 1.27), "A9853F", METAL, 0.15)
local scabbard = smith("Scabbard")
along(16, 0, 1.03, function(cf, long, i)
	scabbard(Vector3.new(0.17, 0.32, long), cf, i % 16 < 2 and "A9853F" or "0E1220", SMOOTH, i % 16 < 2 and 0.1 or 0.22)
end)
for i = 1, 4 do -- cord
	scabbard(Vector3.new(0.21, 0.36, 0.05), CFrame.lookAt(curve(0.17 + 0.02 * i), curve(0.3)), "35508C", CLOTH)
end

-- pieces of sky for the moment the air breaks: the broken dome of Still Meridian, turned blue
local plates = Instance.new("Folder")
plates.Name, plates.Parent = "Plates", kit
local white = vfx.SkySword.Kit.Cloud.Skin.EmissiveMaskContent
for _, source in vfx.StillDomain.Kit.Shards:GetChildren() do
	local p = source:Clone()
	p:ClearAllChildren()
	local skin = Instance.new("SurfaceAppearance")
	skin.Name, skin.ColorMapContent, skin.Color = "Skin", Content.fromUri(source.TextureID), Color3.fromHex("6F9CFF")
	skin.EmissiveMaskContent, skin.EmissiveStrength, skin.AlphaMode = white, 0.35, Enum.AlphaMode.Transparency
	p.TextureID, p.Material, p.Reflectance, p.DoubleSided = "", Enum.Material.SmoothPlastic, 0, true
	skin.Parent, p.Parent = p, plates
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
local DUST = CS({ 0, "C9DAF6", 0.12, "8FA8D2", 0.5, "566A96", 1, "273352" })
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

-- ===== the stance: cold mist creeps in over the floor =====
local hilt, run = att("Hilt"), att("Run", CFrame.new(0, 1, 0))
for i = 1, 8 do
	local a = i / 8 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("Mist" .. i, CFrame.lookAt(dir * 15 + Vector3.new(0, 1.2, 0), Vector3.new(0, 1.2, 0)))
	emitter(
		seat,
		"Creep",
		{ 0.1, count = 1, duration = t.hush - 0.4 },
		puff({
			EmissionDirection = Front,
			Rate = 3.4,
			Lifetime = R(1.1, 1.5),
			Speed = R(7, 11),
			SpreadAngle = Vector2.new(16, 3),
			Size = NS({ 0, 3, 0.5, 5.5, 1, 7 }),
			Transparency = NS({ 0, 1, 0.3, 0.5, 0.7, 0.62, 1, 1 }),
			ZOffset = 1,
		})
	)
end
emitter(att("Stance", CFrame.new(0, 1, 0)), "Motes", { 0.3, duration = t.hush - 0.4 }, {
	Texture = T.Glow,
	Color = BLUE,
	Rate = 16,
	Lifetime = R(0.7, 1.3),
	Speed = R(2, 7),
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, 3, 0),
	Size = NS({ 0, 0.05, 0.4, 0.16, 1, 0 }),
	Transparency = NS({ 0, 0.2, 1, 0.6 }),
	Brightness = 2,
})
emitter(
	att("Coil", CFrame.new(0, 0.2, 0)),
	"Coil",
	{ 0.25, count = 3, duration = t.hush - 0.9 },
	{ -- the air turns round the feet
		Texture = T.Swirl,
		Orientation = VP,
		EmissionDirection = Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Color = BLUE,
		Rate = 3,
		Lifetime = R(0.9, 1.2),
		Rotation = R(0, 360),
		RotSpeed = R(150, 230),
		Size = NS({ 0, 22, 1, 7 }),
		Transparency = NS({ 0, 1, 0.4, 0.78, 0.8, 0.8, 1, 1 }),
	}
)
emitter(
	att("Rise", CFrame.new(0, 0.4, 0)),
	"Threads",
	{ 0.4, duration = t.hush - 0.5 },
	needle({ -- thin light climbs past the caster
		EmissionDirection = Top,
		Shape = Enum.ParticleEmitterShape.Cylinder,
		Rate = 26,
		Lifetime = R(0.5, 1.0),
		Speed = R(6, 15),
		SpreadAngle = Vector2.new(60, 60),
		Acceleration = Vector3.new(0, 16, 0),
		Drag = 1.5,
		Size = NS({ 0, 0.4, 0.4, 1.5, 1, 0.2 }),
		Transparency = NS({ 0, 1, 0.25, 0.25, 0.7, 0.4, 1, 1 }),
		Brightness = 2,
	})
)
for i, when in { t.glint, t.click } do -- a glint runs along the steel where the guard moves
	local big = i == 2 and 0.8 or 1
	emitter(hilt, "Glint" .. i, { when, count = 1 }, {
		Texture = T.Glow,
		Color = CS({ 0, "FFFFFF", 1, "8CB8FF" }),
		Lifetime = R(0.3),
		LockedToPart = true,
		ZOffset = 1.5,
		Size = NS({ 0, 0.3, 0.2, 1.7 * big, 1, 0.2 }),
		Transparency = NS({ 0, 0, 0.4, 0.3, 1, 1 }),
		Brightness = 2,
	})
	emitter(hilt, "Line" .. i, { when, count = 1 }, {
		Texture = T.Fil,
		Rotation = R(68),
		Color = BLUE,
		Lifetime = R(0.26),
		LockedToPart = true,
		ZOffset = 1.6,
		Size = NS({ 0, 0.6, 0.25, 4.6 * big, 1, 1.5 }),
		Transparency = NS({ 0, 0, 0.5, 0.35, 1, 1 }),
		Brightness = 2.5,
	})
end

-- ===== the draw =====
emitter(hilt, "Flash", { t.draw, count = 1 }, { -- one level line of light right across the picture
	Texture = T.Fil,
	Rotation = R(90),
	Color = BLUE,
	Lifetime = R(0.2),
	LockedToPart = true,
	ZOffset = 2,
	Size = NS({ 0, 9, 0.3, 34, 1, 40 }),
	Transparency = NS({ 0, 0, 0.5, 0.2, 1, 1 }),
	Brightness = 3,
})
emitter(
	run,
	"Kick",
	{ t.draw, count = 16 },
	puff({
		EmissionDirection = Top,
		Lifetime = R(0.9, 1.6),
		Speed = R(14, 36),
		Drag = 3,
		SpreadAngle = Vector2.new(86, 86),
		Size = NS({ 0, 2, 0.3, 6, 1, 11 }),
		Transparency = NS({ 0, 1, 0.08, 0.5, 0.5, 0.74, 1, 1 }),
	})
)
emitter(
	run,
	"Wake",
	{ t.draw, duration = t.past - t.draw + 0.02 },
	puff({
		Rate = 150,
		Lifetime = R(0.9, 1.7),
		Speed = R(8, 34),
		Drag = 2.4,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 3, 0.3, 9, 1, 17 }),
		Transparency = NS({ 0, 1, 0.12, 0.8, 0.5, 0.88, 1, 1 }),
	})
)

-- ===== the still air while the cuts open =====
local zone = att("Zone")
emitter(
	zone,
	"Haze",
	{ t.cuts, count = 5, duration = t.burst - t.cuts - 0.5 },
	glowing({
		Rate = 7,
		Lifetime = R(1.4, 2.2),
		Speed = R(4, 16),
		Drag = 1,
		SpreadAngle = Vector2.new(180, 60),
		Size = NS({ 0, 10, 1, 26 }),
		Transparency = NS({ 0, 1, 0.3, 0.88, 0.7, 0.9, 1, 1 }),
	})
)
emitter(zone, "Dust", { t.cuts + 0.1, count = 24, duration = t.burst - t.cuts - 0.4 }, { -- hangs without falling
	Texture = T.Glow,
	Color = BLUE,
	Rate = 34,
	Lifetime = R(1.6, 2.6),
	Speed = R(10, 90),
	Drag = 3,
	SpreadAngle = Vector2.new(180, 180),
	Size = NS({ 0, 0.1, 0.2, 0.42, 1, 0.1 }),
	Transparency = NS({ 0, 0.2, 0.7, 0.4, 1, 1 }),
	Brightness = 2,
})

-- ===== the click, and everything comes apart =====
local B = t.burst
emitter(zone, "Flash", { B, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 1, "A88CFF" }),
	Lifetime = R(0.4),
	LockedToPart = true,
	Size = NS({ 0, 20, 0.3, 44, 1, 58 }),
	Transparency = NS({ 0, 0.72, 0.35, 0.88, 1, 1 }),
	Brightness = 1.4,
	ZOffset = 10,
})
emitter(
	zone,
	"Vapour",
	{ B + 0.02, count = 12 },
	glowing({
		Lifetime = R(0.9, 1.9),
		Speed = R(30, 120),
		Drag = 2.8,
		SpreadAngle = Vector2.new(180, 70),
		Size = NS({ 0, 7, 0.25, 19, 1, 36 }),
		Transparency = NS({ 0, 1, 0.05, 0.66, 0.45, 0.82, 1, 1 }),
	})
)
emitter(
	zone,
	"Slivers",
	{ B, count = 54 },
	needle({
		Lifetime = R(0.6, 1.6),
		Speed = R(70, 260),
		Drag = 1.5,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -40, 0),
		Size = NS({ 0, 3.4, 0.6, 2.2, 1, 0.3 }),
		Transparency = NS({ 0, 1, 0.04, 0.75, 0.16, 0.1, 0.7, 0.25, 1, 1 }),
		Brightness = 1.6,
	})
)
emitter(
	att("G_Ring", CFrame.new(0, 0.35, 0)),
	"Front",
	{ B, count = 1 },
	flat(NS({ 0, 16, 0.4, 150, 1, 210 }), 0.8, NS({ 0, 0.55, 0.4, 0.82, 1, 1 }))
)
for i = 1, lib.SEAMS do -- the floor is sliced: air and dust jump out along every line
	for s = 1, 2 do
		local seat = att("Seam" .. i)
		emitter(
			seat,
			"Jet" .. s,
			{ B + 0.02, count = 4 },
			puff({
				EmissionDirection = s == 1 and Front or Enum.NormalId.Back,
				Lifetime = R(0.8, 1.4),
				Speed = R(14, 96),
				Drag = 2.6,
				SpreadAngle = Vector2.new(5, 9),
				Acceleration = Vector3.new(0, 9, 0),
				Size = NS({ 0, 1.5, 0.25, 6, 1, 15 }),
				Transparency = NS({ 0, 1, 0.05, 0.62, 0.5, 0.82, 1, 1 }),
			})
		)
	end
end
for i = 1, 12 do -- and rolls away
	local a = (i - 0.5) / 12 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local seat = att("G_Surge" .. i, CFrame.lookAt(dir * 24 + Vector3.new(0, 6, 0), dir * 80 + Vector3.new(0, 13, 0)))
	emitter(
		seat,
		"Dust",
		{ B + 0.08, count = dir.Z < -0.4 and 1 or 3 },
		puff({
			EmissionDirection = Front,
			Lifetime = dir.Z < -0.4 and R(0.7, 1.2) or R(1.5, 2.6), -- short on the caster's side: the camera backs through there,
			Speed = R(36, 105),
			Drag = 2.3,
			SpreadAngle = Vector2.new(12, 9),
			Size = NS({ 0, 6, 0.2, 15, 1, 34 }),
			Transparency = NS({ 0, 1, 0.05, 0.5, 0.5, 0.74, 1, 1 }),
		})
	)
end
emitter(
	att("Past", CFrame.new(0, 0.5, 9)),
	"Gust",
	{ B + 0.16, count = 3, duration = 0.4 },
	puff({ -- the wind of it blows past the caster's back
		EmissionDirection = Front,
		Rate = 4,
		ZOffset = -4,

		Lifetime = R(0.6, 0.9),
		Speed = R(40, 90),
		Drag = 1.4,
		SpreadAngle = Vector2.new(6, 40),
		Size = NS({ 0, 2, 0.3, 6, 1, 13 }),
		Transparency = NS({ 0, 1, 0.15, 0.7, 0.5, 0.84, 1, 1 }),
	})
)
emitter(
	att("G_Smoke", CFrame.new(0, 3, 0)),
	"Rise",
	{ B + 0.4, duration = 2.0 },
	puff({
		Rate = 8,
		Lifetime = R(1.4, 2.4),
		Speed = R(5, 14),
		Drag = 0.7,
		SpreadAngle = Vector2.new(50, 50),
		Size = NS({ 0, 8, 1, 22 }),
		Transparency = NS({ 0, 1, 0.15, 0.68, 0.5, 0.82, 1, 1 }),
	})
)
emitter(zone, "Snow", { B + 0.3, count = 46, duration = 2.2 }, { -- what is left of the light sinks slowly
	Texture = T.Glow,
	Color = BLUE,
	Rate = 26,
	Lifetime = R(1.3, 2.4),
	Speed = R(20, 130),
	Drag = 1.6,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -7, 0),
	Size = NS({ 0, 1.0, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.2, 0.1, 0.7, 0.3, 1, 1 }),
	Brightness = 2,
})

-- a few sparks where a cut opens; the module fires them
emitter(
	kit,
	"Nick",
	{},
	needle({
		Lifetime = R(0.5, 1.3),
		Speed = R(20, 70),
		Drag = 6,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 1.5, 1, 0.3 }),
		Transparency = NS({ 0, 0, 0.6, 0.3, 1, 1 }),
		Brightness = 2.4,
	})
).Enabled =
	false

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
