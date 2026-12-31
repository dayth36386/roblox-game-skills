-- Run in edit mode after importing JoyKit.glb. Makes VFX.JoyQuake.Kit (the models) and VFX.Joyquake (the flat layers). Safe to run again.
-- The import is looked for as Workspace.Scene, then as ServerStorage.JoyKitImport, where this script puts it afterwards.
local RS, SS = game:GetService("ReplicatedStorage"), game:GetService("ServerStorage")
local vfx = RS.VFX
local NAME = "Joyquake"
local T = {
	Star = "rbxassetid://73600058966262",
	Ring = "rbxassetid://138047550243914",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Sun = "rbxassetid://118159482207689",
}
local scene = workspace:FindFirstChild("Scene")
if not (scene and scene:FindFirstChild("Fist", true)) then
	scene = SS:FindFirstChild("JoyKitImport")
end
assert(scene, "import JoyKit.glb first")

-- ===== the models: unlit, the picture is the light =====
local oldKit = vfx.JoyQuake:FindFirstChild("Kit")
if oldKit then
	oldKit:Destroy()
end
local kit = Instance.new("Folder")
kit.Name = "Kit"
local white = vfx.SkySword.Kit.Cloud.Skin.EmissiveMaskContent
local GLOW = { Wave = 0.12, StormA = 0.6, StormB = 0.6, Fist = 0.85, SegIron = 0.85 }
local function model3d(source, name, tint)
	local p = source:Clone()
	local skin = p:FindFirstChildWhichIsA("SurfaceAppearance")
	if not skin then
		skin = Instance.new("SurfaceAppearance")
		skin.ColorMapContent, skin.Parent = Content.fromUri(p.TextureID), p
		p.TextureID = ""
	end
	for _, c in p:GetChildren() do
		if c ~= skin then
			c:Destroy()
		end
	end
	skin.Name, skin.EmissiveMaskContent, skin.EmissiveStrength = "Skin", white, GLOW[name] or 0.7
	skin.AlphaMode = Enum.AlphaMode.Overlay
	p.Name, p.Material, p.Color, p.Reflectance = name, Enum.Material.SmoothPlastic, Color3.new(1, 1, 1), 0
	if tint then
		skin.Color = Color3.fromHex(tint)
	end
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, name == "Fist"
	p.CFrame, p.Parent = CFrame.identity, kit
end
for _, d in scene:GetDescendants() do
	if d:IsA("MeshPart") and d.Name:sub(1, 4) ~= "Tex_" then
		model3d(d, d.Name, d.Name == "Wave" and "6E7488" or nil)
		if d.Name:sub(1, 5) == "Cloud" then
			model3d(d, "Storm" .. d.Name:sub(6), "7A7FC4")
		end
	end
end
do -- a plain sphere seen from inside: the painted sky
	local dome = vfx.StarBomb.Globe:Clone()
	dome:ClearAllChildren()
	dome.Name, dome.TextureID, dome.Material, dome.DoubleSided = "Dome", "", Enum.Material.Neon, true
	dome.Anchored, dome.CanCollide, dome.CanTouch, dome.CanQuery, dome.CastShadow = true, false, false, false, false
	dome.CFrame, dome.Parent = CFrame.identity, kit
end
kit.Parent = vfx.JoyQuake
if scene.Parent == workspace then
	scene.Name, scene.Parent = "JoyKitImport", SS
end

local fresh = vfx.JoyQuake:Clone() -- require() keeps the first version it saw, so read a copy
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
local function dash(props)
	props.Texture, props.Orientation, props.Rotation, props.LightEmission = T.Fil, VL, R(-90), 1
	return props
end
local function floorRing(size, life)
	return {
		Texture = T.Ring,
		Orientation = VP,
		EmissionDirection = Top,
		SpreadAngle = Vector2.zero,
		Speed = R(0.05),
		LockedToPart = true,
		Lifetime = R(life),
		Rotation = R(0, 360),
		Size = size,
		Transparency = NS({ 0, 0, 0.55, 0.1, 1, 1 }),
	}
end

-- ===== the awakening =====
local start = att("Start", CFrame.new(0, 0.3, 0))
for i, at in t.beats do
	emitter(start, "Beat" .. i, { at, count = 1 }, floorRing(NS({ 0, 3, 0.4, 13 + 5 * i, 1, 18 + 6 * i }), 0.38))
end
emitter(start, "Ring", { t.burst, count = 1 }, floorRing(NS({ 0, 8, 0.35, 62, 1, 84 }), 0.5))
emitter(att("Self"), "Pop", { t.burst, count = 1 }, {
	Texture = T.Star,
	LockedToPart = true,
	Lifetime = R(0.14),
	Rotation = R(0, 360),
	Size = NS({ 0, 10, 0.4, 26, 1, 30 }),
	Transparency = NS({ 0, 0, 0.8, 0, 1, 1 }),
	ZOffset = -6,
})

-- ===== the leap =====
emitter(att("Sun"), "Sun", { t.leap + 0.02, count = 1 }, {
	Texture = T.Sun,
	LockedToPart = true,
	Lifetime = R(t.throw - t.leap + 0.1),
	Size = NS({ 0, 0, 0.1, 88, 0.2, 126, 0.3, 112, 0.4, 118, 0.92, 122, 1, 20 }),
	Transparency = NS({ 0, 0, 0.94, 0, 1, 1 }),
})
emitter(start, "Up", { t.leap, count = 1 }, floorRing(NS({ 0, 5, 0.4, 24, 1, 32 }), 0.36))

-- ===== the fist breaks through =====
emitter(att("Knuckle"), "Gust", { t.break_ + 0.05, duration = 0.4 }, dash({
	EmissionDirection = Enum.NormalId.Bottom,
	Rate = 60,
	Lifetime = R(0.25, 0.5),
	Speed = R(60, 130),
	SpreadAngle = Vector2.new(40, 40),
	Color = CS({ 0, "FFFFFF", 1, "7FCBFF" }),
	Size = NS({ 0, 4, 1, 1 }),
	Transparency = NS({ 0, 0.2, 1, 1 }),
	Brightness = 1.6,
}))

-- ===== the blow =====
local H = t.hit
local ground = att("G_Hit", CFrame.new(0, 0.35, 0))
emitter(att("G_Star", CFrame.new(0, 9, 0)), "Star", { H, count = 1 }, {
	Texture = T.Star,
	LockedToPart = true,
	Lifetime = R(0.17),
	Rotation = R(-15, 15),
	Size = NS({ 0, 60, 0.35, 118, 1, 138 }),
	Transparency = NS({ 0, 0, 0.8, 0, 1, 1 }),
	ZOffset = -12,
})
for i = 1, 2 do
	emitter(ground, "Ring" .. i, { H + (i - 1) * 0.12, count = 1 }, floorRing(NS({ 0, 24, 0.35, 130 - 30 * i, 1, 200 - 40 * i }), 0.62))
end
emitter(att("G_Spark", CFrame.new(0, 6, 0)), "Sparks", { H, count = 46 }, dash({
	Lifetime = R(0.4, 1.1),
	Speed = R(80, 230),
	Drag = 1.6,
	SpreadAngle = Vector2.new(180, 180),
	Acceleration = Vector3.new(0, -60, 0),
	Color = CS({ 0, "FFFFFF", 0.4, "9FE0FF", 1, "3F8BFF" }),
	Size = NS({ 0, 5, 0.6, 3, 1, 0.3 }),
	Transparency = NS({ 0, 0.2, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
}))

-- ===== home again =====
emitter(start, "Land", { t.land, count = 1 }, floorRing(NS({ 0, 4, 0.4, 18, 1, 25 }), 0.34))

model.Parent = vfx
fresh:Destroy()
local loose = vfx:FindFirstChild("JoyKit") -- from trying the models out
if loose then
	loose:Destroy()
end
local problems = player.check(model)
local count, burst = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		burst += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %d models, %s"):format(
	NAME,
	player.duration(model),
	count,
	burst,
	#kit:GetChildren(),
	#problems == 0 and "check ok" or table.concat(problems, "\n")
)
