-- Run in edit mode. Makes ReplicatedStorage.VFX.Rimebreaker (template), VFX.RimeBreaker.Kit (ice) and the tool. Safe to run again.
-- Needs: the module RimeBreaker, and once the import of RimeKit.glb (scripts/rime/kit.py) as workspace.Scene, or the ids below.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "Rimebreaker"
local T = {
	Sweep = "rbxassetid://71737038031623",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Puff = "rbxassetid://122557459397821",
}
local module = vfx.RimeBreaker
local fresh = module:Clone() -- require() keeps the first version it saw, so read a copy
local lib = require(fresh)
fresh:Destroy()
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
local t = lib.T

-- ===== the ice =====
local scene = workspace:FindFirstChild("Scene")
if scene and scene:FindFirstChild("Husk", true) then
	local kit = module:FindFirstChild("Kit")
	if kit then
		kit:Destroy()
	end
	kit = Instance.new("Folder")
	kit.Name = "Kit"
	for _, name in { "Tall", "Row", "Low", "Husk", "Chip1", "Chip2" } do
		local source
		for _, d in scene:GetDescendants() do
			if d:IsA("MeshPart") and d.Name == name then
				source = d
			end
		end
		local skin = source:FindFirstChildWhichIsA("SurfaceAppearance")
		local p = source:Clone()
		p:ClearAllChildren()
		p.Name, p.TextureID = name, skin and skin.ColorMapContent.Uri or source.TextureID
		p.Material, p.Color, p.Anchored, p.CFrame = Enum.Material.SmoothPlastic, Color3.new(1, 1, 1), true, CFrame.identity
		p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = false, false, false, false
		p.Parent = kit
	end
	kit.Parent = module
	local store = game:GetService("ServerStorage"):FindFirstChild("VFX_Backup") or game:GetService("ServerStorage")
	scene.Name, scene.Parent = "RimeKit_import", store
end
assert(module:FindFirstChild("Kit"), "import RimeKit.glb first")
for _, p in module.Kit:GetChildren() do -- not Neon: the lamps of the module light the facets, so the ice sits in the scene
	p.Material, p.Reflectance = Enum.Material.SmoothPlastic, 0.06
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
local VP, VL = Enum.ParticleOrientation.VelocityPerpendicular, Enum.ParticleOrientation.VelocityParallel
local Top, Front = Enum.NormalId.Top, Enum.NormalId.Front
local ICE = CS({ 0, "FFFFFF", 0.4, "CFE6FF", 1, "6FA6EE" })
local MIST = CS({ 0, "DCEBFF", 0.15, "A9C3E8", 0.55, "6B86B4", 1, "2C3C5C" })
local function flat(texture, size, life, alpha, more)
	local p = {
		Texture = texture,
		Orientation = VP,
		EmissionDirection = Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Lifetime = R(life),
		Size = size,
		Transparency = alpha,
	}
	for key, value in more or {} do
		p[key] = value
	end
	return p
end
local function puff(props)
	props.Texture = T.Puff
	props.FlipbookLayout, props.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
	props.LightEmission, props.LightInfluence = props.LightEmission or 0.08, 0.12
	props.ZOffset = props.ZOffset or 3 -- towards the camera, or the floor cuts them off in a straight line
	props.Rotation, props.Color = R(0, 360), props.Color or MIST
	return props
end
local function needle(props)
	props.Texture, props.Orientation, props.Rotation, props.Color = T.Fil, VL, R(-90), ICE
	return props
end
local function round(n, make)
	for i = 1, n do
		local a = (i - 0.5) / n * math.pi * 2
		make(i, Vector3.new(math.cos(a), 0, math.sin(a)))
	end
end

-- ===== the stance: the cold comes to the blade =====
local along = att("BladeLong", CFrame.new(0, 0, -1.8))
emitter(along, "Frost", { 0.25, duration = t.pull - 0.4 }, puff({ -- vapour falls off the steel
	Rate = 13,
	Lifetime = R(0.7, 1.2),
	Speed = R(0.3, 1.2),
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -3.4, 0),
	Size = NS({ 0, 0.5, 0.4, 1.3, 1, 2.3 }),
	Transparency = NS({ 0, 1, 0.2, 0.62, 0.6, 0.78, 1, 1 }),
	ZOffset = 0.4,
	LightEmission = 0.3,
}))
emitter(along, "Sheen", { 0.3, duration = t.hush - 0.2 }, {
	Texture = T.Glow,
	Color = ICE,
	Rate = 24,
	Lifetime = R(0.3, 0.6),
	Speed = R(0.4, 2),
	SpreadAngle = Vector2.new(180, 180),
	Size = NS({ 0, 0.1, 0.4, 0.5, 1, 0 }),
	Transparency = NS({ 0, 0.2, 1, 0.8 }),
	Brightness = 2,
	Rotation = R(0, 360),
})
round(8, function(i, dir)
	local seat = att("RunIn" .. i, CFrame.lookAt(dir * 13 + Vector3.new(0, 0.4, 0), Vector3.new(0, 0.6, 0)))
	seat.Parent = root
	seat.Name = "Draw" .. i -- stays where the caster began
	emitter(seat, "Creep", { 0.05, count = 1, duration = t.hush - 0.4 }, puff({
		EmissionDirection = Front,
		Rate = 3.4,
		Lifetime = R(0.9, 1.3),
		Speed = R(8, 12),
		SpreadAngle = Vector2.new(18, 3),
		Size = NS({ 0, 2.4, 0.5, 4.6, 1, 5.6 }),
		Transparency = NS({ 0, 1, 0.3, 0.58, 0.7, 0.68, 1, 1 }),
		ZOffset = 1,
	}))
end)
emitter(att("Flakes", CFrame.new(0, 2.5, 0)), "Flakes", { 0.1, duration = t.hush - 0.3 }, {
	Texture = T.Glow,
	Color = ICE,
	Rate = 34,
	Lifetime = R(0.6, 1.1),
	Speed = R(-9, -4), -- inwards
	SpreadAngle = Vector2.new(180, 180),
	Size = NS({ 0, 0.05, 0.4, 0.17, 1, 0.05 }),
	Transparency = NS({ 0, 1, 0.2, 0.1, 1, 0.5 }),
	Brightness = 2,
})

-- ===== the dash =====
emitter(att("Run"), "Wake", { t.dash, duration = t.strike - t.dash }, puff({
	Rate = 150,
	Lifetime = R(0.7, 1.3),
	Speed = R(4, 20),
	Drag = 2.4,
	SpreadAngle = Vector2.new(180, 60),
	Size = NS({ 0, 1.6, 0.3, 5, 1, 9 }),
	Transparency = NS({ 0, 1, 0.12, 0.7, 0.5, 0.84, 1, 1 }),
}))

-- ===== the blade goes in: frost races out over the floor =====
local S = t.strike
-- (the frozen floor and the bright front that runs over it are beams of the module: a single sprite this large is not always drawn)
for i, o in { { 15, 0.16, 0.05, 0 }, { 25, -0.1, -0.12, 0.05 }, { 37, 0.05, 0.1, 0.1 } } do -- the sweep of the blade before it goes in
	emitter(
		att("S_Sweep" .. i, CFrame.new(0, 1.2 + i * 1.3, 0) * CFrame.Angles(o[2], 0, o[3])),
		"Sweep",
		{ S - 0.04 + o[4], count = 1 },
		flat(T.Sweep, NS({ 0, o[1] * 1.3, 0.3, o[1] * 2, 1, o[1] * 2.25 }), 0.42, NS({ 0, 0, 0.35, 0.15, 1, 1 }), {
			Rotation = R(i * 130),
			RotSpeed = R(i == 2 and 760 or -760),
			Drag = 0,
			Brightness = 2.4,
		})
	)
end
emitter(att("S_Hit", CFrame.new(0, 0.6, 0)), "Glare", { S, count = 1 }, {
	Texture = T.Glow,
	Color = ICE,
	Lifetime = R(0.35),
	Size = NS({ 0, 3, 0.25, 15, 1, 22 }),
	Transparency = NS({ 0, 0.1, 0.3, 0.5, 1, 1 }),
	Brightness = 2,
	ZOffset = 2,
})
emitter(att("S_Chip", CFrame.new(0, 0.6, 0)), "Splinters", { S, count = 46 }, needle({
	EmissionDirection = Top,
	Lifetime = R(0.4, 1.0),
	Speed = R(24, 95),
	Drag = 2,
	SpreadAngle = Vector2.new(78, 78),
	Acceleration = Vector3.new(0, -60, 0),
	Size = NS({ 0, 1.6, 0.6, 1, 1, 0.2 }),
	Transparency = NS({ 0, 0.1, 0.7, 0.3, 1, 1 }),
	Brightness = 2,
}))
round(14, function(i, dir) -- cold air is pushed ahead of the frost and stays lying
	local s = att("S_Roll" .. i, CFrame.lookAt(dir * 3 + Vector3.new(0, 1, 0), dir * 30 + Vector3.new(0, 2.2, 0)))
	emitter(s, "Roll", { S + 0.02, count = 3 }, puff({
		EmissionDirection = Front,
		Lifetime = R(0.65, 1.05), -- gone before the camera comes down to the floor (2.6)
		Speed = R(50, 130),
		Drag = 2.9,
		SpreadAngle = Vector2.new(13, 3),
		Size = NS({ 0, 2, 0.2, 7, 1, 15 }),
		Transparency = NS({ 0, 1, 0.06, 0.5, 0.45, 0.76, 1, 1 }),
	}))
end)

-- ===== the silence: mist creeps, single flakes hang in the air =====
round(9, function(i, dir)
	local s = att("G_Low" .. i, CFrame.new(dir * (12 + 13 * (i % 3)) + Vector3.new(0, 1.0, 0)))
	emitter(s, "Mist", { t.strike + 0.7, count = 1, duration = t.melt - t.strike - 0.9 }, puff({
		Rate = 0.9,
		Lifetime = R(2.2, 3.4),
		Speed = R(1, 4),
		SpreadAngle = Vector2.new(180, 6),
		Size = NS({ 0, 9, 1, 19 }),
		Transparency = NS({ 0, 1, 0.3, 0.8, 0.7, 0.86, 1, 1 }),
		LightInfluence = 0.5,
	}))
end)
emitter(att("Zone"), "Hang", { t.strike + 0.5, count = 26, duration = t.melt - t.strike }, {
	Texture = T.Glow,
	Color = ICE,
	Rate = 26,
	Lifetime = R(1.6, 2.8),
	Speed = R(10, 80),
	Drag = 3,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -1.2, 0),
	Size = NS({ 0, 0.08, 0.3, 0.3, 1, 0.06 }),
	Transparency = NS({ 0, 1, 0.2, 0.15, 0.7, 0.35, 1, 1 }),
	Brightness = 2,
})
for i = 1, lib.MEN do
	local s = att("Man" .. i)
	emitter(s, "Breath", { t.strike + 0.35, count = 2, duration = t.shatter - t.strike - 0.7 }, puff({ -- vapour runs down the statues
		Rate = 2.4,
		Lifetime = R(0.9, 1.5),
		Speed = R(0.5, 2),
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -4, 0),
		Size = NS({ 0, 2, 0.5, 4, 1, 6.5 }),
		Transparency = NS({ 0, 1, 0.25, 0.7, 0.6, 0.82, 1, 1 }),
		LightEmission = 0.2,
	}))
	local B = t.shatter + (i - 1) * 0.03
	emitter(s, "Wink", { t.second, count = 1 }, {
		Texture = T.Fil,
		Color = ICE,
		Lifetime = R(0.24),
		Rotation = R(30, 60),
		Size = NS({ 0, 1, 0.3, 7, 1, 2 }),
		Transparency = NS({ 0, 0, 0.5, 0.3, 1, 1 }),
		Brightness = 3,
		ZOffset = 4,
	})
	emitter(s, "Powder", { B, count = 7 }, puff({ -- ground ice, the body of the burst
		Lifetime = R(0.8, 1.7),
		Speed = R(10, 42),
		Drag = 3.2,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -3, 0),
		Size = NS({ 0, 2, 0.15, 7, 1, 14 }),
		Transparency = NS({ 0, 1, 0.04, 0.34, 0.4, 0.68, 1, 1 }),
		LightEmission = 0.25,
	}))
	emitter(s, "Slivers", { B, count = 26 }, needle({
		Lifetime = R(0.4, 1.1),
		Speed = R(30, 120),
		Drag = 2,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -50, 0),
		Size = NS({ 0, 1.8, 0.6, 1.1, 1, 0.2 }),
		Transparency = NS({ 0, 0.05, 0.7, 0.3, 1, 1 }),
		Brightness = 2,
	}))
	emitter(s, "Glitter", { B + 0.05, count = 30 }, { -- and stays in the air for a long time
		Texture = T.Glow,
		Color = ICE,
		Lifetime = R(1.2, 2.6),
		Speed = R(8, 48),
		Drag = 2.2,
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -4.5, 0),
		Rotation = R(0, 360),
		RotSpeed = R(-140, 140),
		Size = NS({ 0, 0.5, 0.2, 0.42, 0.5, 0.2, 0.62, 0.5, 0.8, 0.16, 1, 0.05 }),
		Transparency = NS({ 0, 0, 0.6, 0.25, 1, 1 }),
		Brightness = 2,
	})
end

-- ===== the wink before the white moment =====
local tip = att("BladeTip", CFrame.new(0, 0.1, -2.6))
for i, o in { { 90, 9 }, { 0, 5 } } do
	emitter(tip, "Star" .. i, { t.glint, count = 1 }, {
		Texture = T.Fil,
		Rotation = R(o[1] + 12),
		Color = ICE,
		Lifetime = R(0.26),
		LockedToPart = true,
		ZOffset = 1.5,
		Size = NS({ 0, 0.4, 0.35, o[2], 1, 0.6 }),
		Transparency = NS({ 0, 0, 0.5, 0.2, 1, 1 }),
		Brightness = 3,
	})
end

-- ===== the crystals tear the floor open =====
local E = t.erupt
round(16, function(i, dir)
	local back = dir.Z > 0.5 -- the side that stays open, where the camera stands
	if back then
		return
	end
	local s = att("G_Tear" .. i, CFrame.new(dir * lib.RING + Vector3.new(0, 1.2, 0)))
	local late = 0.34 * math.clamp((1 - dir.Z) / 2, 0, 1)
	emitter(s, "Vapour", { E + late, count = 4 }, puff({
		EmissionDirection = Top,
		Lifetime = R(0.9, 1.9),
		Speed = R(8, 40),
		Drag = 2.4,
		SpreadAngle = Vector2.new(62, 62),
		Size = NS({ 0, 3, 0.2, 9, 1, 17 }),
		Transparency = NS({ 0, 1, 0.05, 0.5, 0.45, 0.76, 1, 1 }),
	}))
	emitter(s, "Splinters", { E + late, count = 9 }, needle({
		EmissionDirection = Top,
		Lifetime = R(0.5, 1.2),
		Speed = R(28, 90),
		Drag = 1.4,
		SpreadAngle = Vector2.new(48, 48),
		Acceleration = Vector3.new(0, -70, 0),
		Size = NS({ 0, 2.2, 0.6, 1.4, 1, 0.2 }),
		Transparency = NS({ 0, 0.05, 0.7, 0.3, 1, 1 }),
		Brightness = 1.8,
	}))
	if i % 2 == 0 then
		emitter(s, "Fall", { E + 1.2, count = 1, duration = t.melt - E - 1 }, puff({ -- cold runs down the crystals and out over the floor
			Rate = 0.8,
			Lifetime = R(2, 3),
			Speed = R(2, 5),
			SpreadAngle = Vector2.new(180, 8),
			Size = NS({ 0, 6, 1, 15 }),
			Transparency = NS({ 0, 1, 0.3, 0.76, 0.7, 0.85, 1, 1 }),
			LightInfluence = 0.4,
		}))
	end
end)

-- ===== after the statues: the air is full of light that slowly sinks =====
emitter(att("ZoneHigh", CFrame.new(0, 5, 0)), "Snow", { t.shatter + 0.15, count = 30, duration = 2.3 }, {
	Texture = T.Glow,
	Color = ICE,
	Rate = 24,
	Lifetime = R(1.6, 2.8),
	Speed = R(14, 90),
	Drag = 2.2,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -4, 0),
	Rotation = R(0, 360),
	RotSpeed = R(-90, 90),
	Size = NS({ 0, 0.1, 0.25, 0.4, 0.45, 0.14, 0.6, 0.46, 0.8, 0.14, 1, 0.05 }),
	Transparency = NS({ 0, 1, 0.15, 0.1, 0.7, 0.3, 1, 1 }),
	Brightness = 1.8,
})
model.Parent = vfx

-- ===== the tool, like the others =====
local pack = game:GetService("StarterPack")
if not pack:FindFirstChild(NAME) then
	local tool = pack:FindFirstChild("Moonsever"):Clone()
	tool.Name, tool.Parent = NAME, pack
end
local problems = player.check(model)
local count, burst = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		burst += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %s"):format(NAME, player.duration(model), count, burst, #problems == 0 and "check ok" or table.concat(problems, "\n"))
