-- Example build: a domain with a mirror sea, engraved rings, stopped rain and a sky that shatters. Run in edit mode after
-- importing the "Domain" collection from vfx_domain.meshes (it lands in Workspace as a Model of 16 shards and one ring).
-- Makes ReplicatedStorage.VFX.StillMeridian and VFX.StillDomain.Kit. Times match StillDomain's options.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "StillMeridian"
local SPLASH, OPEN, FREEZE, BOOM = 2.0, 3.35, 5.6, 11.6
local T = {
	Front = "rbxassetid://77999251231596",
	Right = "rbxassetid://131647027840073",
	Back = "rbxassetid://82352803647028",
	Left = "rbxassetid://90879369161923",
	Up = "rbxassetid://125387006515685",
	Down = "rbxassetid://118070351141563",
	Ring = "rbxassetid://105757333475475",
	RingGlow = "rbxassetid://121185916754923",
	Rock = "rbxassetid://94132705452154",
	Bead = "rbxassetid://72341645054926",
	Glitter = "rbxassetid://74992174980594",
	White = "rbxassetid://73570267130286",
	Puff = "rbxassetid://122557459397821",
	Ripple = "rbxassetid://83266173720900",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Rays = "rbxassetid://81016748378633",
}
-- where the panel is cut, from vfx_domain._cells(16, 4); the cracks run along these lines
local EDGES =
	"[[0,0.45,0.23,0.247],[0,0.47,0.236,0.659],[0,0.858,0.247,0.749],[0.144,0,0.23,0.247],[0.23,0.247,0.351,0.298],[0.236,0.659,0.259,0.729],[0.236,0.659,0.407,0.379],[0.247,0.749,0.259,0.729],[0.247,0.749,0.269,1],[0.259,0.729,0.521,0.758],[0.303,0,0.488,0.13],[0.351,0.298,0.407,0.379],[0.351,0.298,0.488,0.13],[0.407,0.379,0.516,0.415],[0.488,0.13,0.58,0.081],[0.516,0.415,0.574,0.624],[0.516,0.415,0.689,0.326],[0.521,0.758,0.548,0.795],[0.521,0.758,0.574,0.624],[0.528,1,0.548,0.795],[0.548,0.795,0.828,0.836],[0.574,0.624,0.838,0.556],[0.58,0.081,0.6,0],[0.58,0.081,0.7,0.268],[0.689,0.326,0.7,0.268],[0.689,0.326,0.816,0.448],[0.7,0.268,1,0.081],[0.816,0.448,0.838,0.556],[0.816,0.448,1,0.308],[0.828,0.836,0.859,0.579],[0.828,0.836,0.961,1],[0.838,0.556,0.859,0.579],[0.859,0.579,1,0.579]]"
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
local Top = Enum.NormalId.Top
local JADE = CS({ 0, "F4FFF9", 0.4, "9FF5D8", 1, "36B895" })
local ROSE = CS({ 0, "FFF6E8", 0.4, "FFD0A8", 1, "E88A72" })

-- ===== bead of light =====
local bead, water = att("Bead"), att("Water", CFrame.new(0, 0.3, -1.3))
emitter(bead, "Drop", { 0.3, count = 1 }, {
	Texture = T.Glow,
	LightEmission = 1,
	Brightness = 2,
	Lifetime = R(SPLASH - 0.3),
	LockedToPart = true,
	ZOffset = 0.6,
	Size = NS({ 0, 0, 0.35, 0.55, 0.7, 0.8, 1, 0.6 }),
	Transparency = NS({ 0, 0.3, 0.2, 0, 1, 0 }),
})
emitter(bead, "Halo", { 0.3, count = 1 }, {
	Texture = T.Glow,
	Color = JADE,
	Lifetime = R(SPLASH - 0.3),
	LockedToPart = true,
	Size = NS({ 0, 0.2, 0.6, 2.4, 1, 1.6 }),
	Transparency = NS({ 0, 1, 0.3, 0.55, 1, 0.4 }),
})
emitter(bead, "Gather", { 0.25, duration = 1.0 }, {
	Texture = T.Fil,
	Orientation = VL,
	Rotation = R(-90),
	Color = JADE,
	Rate = 46,
	Shape = Enum.ParticleEmitterShape.Sphere,
	Lifetime = R(0.4, 0.6),
	Speed = R(-9, -5),
	SpreadAngle = Vector2.new(180, 180),
	Size = NS({ 0, 0.2, 0.5, 0.7, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.3, 0.3, 1, 0 }),
})

-- ===== splash =====
for i, v in { { SPLASH, 40, 0.9 }, { SPLASH + 0.12, 110, 1.4 }, { SPLASH + 0.3, 210, 1.9 } } do
	emitter(water, "Wave" .. i, { v[1], count = 1 }, {
		Texture = T.Ripple,
		Orientation = VP,
		EmissionDirection = Top,
		Speed = R(0.05),
		LockedToPart = true,
		Color = i == 1 and ROSE or JADE,
		Lifetime = R(v[3]),
		Size = NS({ 0, 1, 0.4, v[2] * 0.6, 1, v[2] }),
		Transparency = NS({ 0, 0, 0.5, 0.35, 1, 1 }),
	})
end
emitter(water, "Crown", { SPLASH, count = 34 }, {
	Texture = T.Glow,
	LightEmission = 0.5,
	EmissionDirection = Top,
	Lifetime = R(0.5, 0.95),
	Speed = R(10, 24),
	SpreadAngle = Vector2.new(38, 38),
	Acceleration = Vector3.new(0, -48, 0),
	Size = NS({ 0, 0.5, 1, 0.15 }),
	Transparency = NS({ 0, 0, 0.8, 0.1, 1, 1 }),
})
emitter(water, "Flash", { SPLASH, count = 1 }, {
	Texture = T.Rays,
	Color = JADE,
	Lifetime = R(0.45),
	ZOffset = 2,
	Size = NS({ 0, 3, 0.3, 13, 1, 18 }),
	Transparency = NS({ 0, 0.1, 1, 1 }),
})

-- water thrown outward: at the splash, at the clap and when it all breaks
for i, v in { { SPLASH + 0.02, 70, 26, 62, 4 }, { FREEZE + 0.02, 90, 50, 105, 6 }, { BOOM + 0.05, 130, 60, 150, 8 } } do
	emitter(water, "Spray" .. i, { v[1], count = v[2] }, { -- threads of water, not smoke
		Texture = T.Fil,
		Orientation = VL,
		Rotation = R(-90),
		Color = CS({ 0, "FFFFFF", 0.5, "BFF3E6", 1, "6FB7B4" }),
		Brightness = 1.4,
		EmissionDirection = Top,
		Lifetime = R(0.6, 1.4),
		Speed = R(v[3] * 0.5, v[4]),
		Drag = 1.6,
		SpreadAngle = Vector2.new(74, 74),
		Acceleration = Vector3.new(0, -70, 0),
		Size = NS({ 0, v[5] * 0.4, 0.3, v[5], 1, v[5] * 0.3 }),
		Transparency = NS({ 0, 0.1, 0.6, 0.4, 1, 1 }),
	})
	emitter(water, "Mist" .. i, { v[1], count = 9 }, {
		Texture = T.Puff,
		FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
		FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
		LightEmission = 0.8,
		Color = CS({ 0, "DFFFF6", 1, "7FB8B8" }),
		EmissionDirection = Top,
		Lifetime = R(0.9, 1.5),
		Speed = R(v[3], v[4]),
		Drag = 3,
		SpreadAngle = Vector2.new(84, 84),
		Rotation = R(0, 360),
		Size = NS({ 0, 2, 0.3, v[5] * 1.6, 1, v[5] * 3 }),
		Transparency = NS({ 0, 1, 0.15, 0.86, 0.6, 0.93, 1, 1 }),
	})
end
-- the sun behind the dial, bright enough to flood the sea
local sun = att("G_Sun", CFrame.new(0, 19, -158))
emitter(sun, "Sun", { OPEN - 0.1, count = 1 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFE2B8", 1, "FFC08C" }),
	Lifetime = R(BOOM - OPEN + 0.1),
	LockedToPart = true,
	Size = NS({ 0, 40, 0.1, 74, 0.27, 74, 0.29, 100, 0.36, 70, 0.95, 74, 1, 150 }),
	Transparency = NS({ 0, 1, 0.12, 0.45, 0.95, 0.4, 1, 0.1 }),
})
emitter(sun, "SunRays", { OPEN + 0.3, count = 1 }, {
	Texture = T.Rays,
	Color = CS({ 0, "FFD8A8", 1, "FFB27E" }),
	Lifetime = R(BOOM - OPEN - 0.3),
	LockedToPart = true,
	RotSpeed = R(3),
	Size = NS({ 0, 60, 0.2, 110, 1, 130 }),
	Transparency = NS({ 0, 1, 0.15, 0.72, 0.9, 0.7, 1, 0.3 }),
})
-- a pillar of light answers the bead
emitter(water, "Pillar", { SPLASH, count = 2 }, {
	Texture = T.Glow,
	Color = JADE,
	Lifetime = R(0.5, 1.1),
	LockedToPart = true,
	Squash = NS({ 0, 2.2, 1, 3 }),
	Size = NS({ 0, 3, 0.2, 16, 1, 24 }),
	Transparency = NS({ 0, 0.2, 0.4, 0.6, 1, 1 }),
})

-- ===== the clap: time stops =====
local heart = att("Heart", CFrame.new(0, 3.2, -1.6))
for i, v in { { FREEZE, 390, 1.6 }, { FREEZE + 0.12, 230, 2.0 }, { FREEZE + 0.3, 110, 2.2 } } do
	emitter(water, "Still" .. i, { v[1], count = 1 }, {
		Texture = T.Ripple,
		Orientation = VP,
		EmissionDirection = Top,
		Speed = R(0.05),
		LockedToPart = true,
		Color = JADE,
		Lifetime = R(v[3]),
		Size = NS({ 0, 4, 0.3, v[2] * 0.62, 1, v[2] }),
		Transparency = NS({ 0, 0, 0.5, 0.4, 1, 1 }),
	})
end
emitter(heart, "Clap", { FREEZE, count = 1 }, {
	Texture = T.Rays,
	Color = ROSE,
	Lifetime = R(0.4),
	ZOffset = 1,
	Size = NS({ 0, 1.5, 0.3, 9, 1, 13 }),
	Transparency = NS({ 0, 0.1, 1, 1 }),
})
emitter(heart, "Sphere", { FREEZE, count = 1 }, { -- a thin front of stillness passing through everything
	Texture = T.Ripple,
	Color = JADE,
	Lifetime = R(0.8),
	Size = NS({ 0, 1, 1, 90 }),
	Transparency = NS({ 0, 0.2, 0.6, 0.7, 1, 1 }),
})

-- ===== the end: splinters and dust where the sky was =====
local high = part("G_Dust", Vector3.new(260, 90, 260))
high.CFrame = CFrame.new(0, 80, 0)
emitter(high, "Dust", { BOOM, duration = 0.9 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 0.5, "BFF7E6", 1, "FFC9A8" }),
	Brightness = 2,
	Rate = 320,
	Shape = Enum.ParticleEmitterShape.Box,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	EmissionDirection = Enum.NormalId.Bottom,
	Lifetime = R(1.1, 1.7),
	Speed = R(8, 26),
	Acceleration = Vector3.new(0, -14, 0),
	SpreadAngle = Vector2.new(30, 30),
	Size = NS({ 0, 0.7, 1, 0.2 }),
	Transparency = NS({ 0, 1, 0.1, 0, 0.7, 0.3, 1, 1 }),
})
emitter(water, "Last", { BOOM, count = 1 }, {
	Texture = T.Ripple,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.05),
	LockedToPart = true,
	Color = ROSE,
	Lifetime = R(2.4),
	Size = NS({ 0, 20, 0.3, 270, 1, 390 }),
	Transparency = NS({ 0, 0.1, 0.5, 0.55, 1, 1 }),
})
model.Parent = vfx

-- ===== kit =====
local driver = vfx.StillDomain
local kit = driver:FindFirstChild("Kit")
local source = workspace:FindFirstChild("Domain")
if source then -- fresh meshes: the import centres every part, so remember where each one sits on a dome of radius 100
	if kit then
		kit:Destroy()
	end
	kit = Instance.new("Folder")
	kit.Name = "Kit"
	local shards = Instance.new("Folder")
	shards.Name, shards.Parent = "Shards", kit
	-- the ring lies at the dome's centre
	local ring = source:FindFirstChild("Ring", true)
	local center = ring.Position
	for _, p in source:GetDescendants() do
		if p:IsA("MeshPart") then
			local c = p:Clone()
			c.Anchored, c.CanCollide, c.CanTouch, c.CanQuery, c.CastShadow = true, false, false, false, false
			if p == ring then
				c.Name, c.TextureID, c.Parent = "Ring", "", kit
				c:SetAttribute("Full", p.Size / 10) -- per stud of radius
			else
				c:SetAttribute("Offset", p.CFrame - center)
				c:SetAttribute("Full", p.Size)
				c.Parent = shards
			end
		end
	end
	kit.Parent = driver
	source:Destroy()
end
for name, unit in { Bead = 1, Ring = 10, Rock = 1 } do -- meshes imported one at a time as DomainBead, DomainRing, DomainRock
	local source2 = workspace:FindFirstChild("Domain" .. name)
	if source2 then
		local skin2
		local was = kit:FindFirstChild(name)
		if was then
			skin2 = was:FindFirstChild("Skin")
			if skin2 then
				skin2.Parent = nil
			end
			was:Destroy()
		end
		local c = source2:FindFirstChildWhichIsA("MeshPart", true):Clone()
		c.Name, c.Anchored, c.CanCollide, c.CanTouch, c.CanQuery, c.CastShadow = name, true, false, false, false, false
		c:SetAttribute("Full", c.Size / unit)
		c.Parent = kit
		if skin2 then
			skin2.Parent = c
		end
		source2:Destroy()
	end
end
kit.Bead.Material, kit.Bead.TextureID = Enum.Material.SmoothPlastic, ""
for _, name in { "Edges", "Rain", "RainFar", "Rings", "Motes", "Glitter", "Column" } do
	local was = kit:FindFirstChild(name)
	if was then
		was:Destroy()
	end
end
-- Studio uploads a texture pack for every new SurfaceAppearance and the hourly quota is small, so finished ones are kept
local function skin(parent, name, color, strength, mask)
	mask = mask or T.White
	local key = color .. mask .. strength
	local was = parent:FindFirstChild(name)
	if was and was:GetAttribute("Key") == key then
		return
	end
	if was then
		was:Destroy()
	end
	local a = Instance.new("SurfaceAppearance")
	a.Name, a.ColorMapContent, a.EmissiveMaskContent = name, Content.fromUri(color), Content.fromUri(mask)
	a.EmissiveStrength = strength
	a:SetAttribute("Key", key)
	a.Parent = parent
end
local skins = kit:FindFirstChild("Skins") or Instance.new("Folder")
skins.Name, skins.Parent = "Skins", kit
for _, face in { "Front", "Right", "Back", "Left", "Up", "Down" } do
	skin(skins, face, T[face], 1)
end
for _, p in { kit.Ring, kit.Bead, kit.Rock } do
	p.TextureID = ""
	for _, c in p:GetChildren() do
		if c:IsA("SurfaceAppearance") and c.Name ~= "Skin" then
			c:Destroy()
		end
	end
end
skin(kit.Ring, "Skin", T.Ring, 2.4, T.RingGlow) -- dim metal, shining marks
skin(kit.Rock, "Skin", T.Rock, 0.9)
skin(kit.Bead, "Skin", T.Bead, 1.1)
local function strip(name, texture, props)
	local b = Instance.new("Beam")
	b.Name, b.Texture, b.LightInfluence, b.LightEmission, b.Enabled, b.Segments = name, texture, 0, 1, false, 12
	for key, value in props do
		b[key] = value
	end
	b.Parent = kit
end
strip(
	"Column",
	T.Glow,
	{ FaceCamera = true, TextureMode = Enum.TextureMode.Stretch, TextureLength = 1, TextureSpeed = 0, Brightness = 1.6 }
)
strip("Glitter", T.Glitter, {
	FaceCamera = false,
	TextureMode = Enum.TextureMode.Static,
	TextureLength = 70,
	Width0 = 64,
	Width1 = 22,
	Brightness = 2.2,
	Color = CS({ 0, "FFE0B4", 1, "FFB98C" }),
})
local edges = Instance.new("StringValue")
edges.Name, edges.Value, edges.Parent = "Edges", EDGES, kit
local function loose(name, props) -- no Emit attributes: the driver runs these, because it has to stop their time
	emitter(kit, name, {}, props).Enabled = false
end
loose("RainFar", { -- the driver stretches these with Squash while they fall
	Texture = T.Glow,
	Color = CS({ 0, "E9FFFA", 1, "FFE3C8" }),
	Brightness = 1.5,
	Rate = 420,
	Shape = Enum.ParticleEmitterShape.Box,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	EmissionDirection = Enum.NormalId.Bottom,
	Speed = R(42),
	Lifetime = R(1.38),
	Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.36, 0.20), NumberSequenceKeypoint.new(1, 0.36, 0.20) }),
	Transparency = NS({ 0, 1, 0.1, 0.35, 0.95, 0.35, 1, 1 }),
})
loose("Rings", {
	Texture = T.Ripple,
	Orientation = VP,
	EmissionDirection = Top,
	Speed = R(0.02),
	Color = JADE,
	Rate = 34,
	Shape = Enum.ParticleEmitterShape.Box,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	Lifetime = R(0.9, 1.5),
	Size = NS({ 0, 0.2, 1, 3.6 }),
	Transparency = NS({ 0, 0.25, 1, 1 }),
})
loose("Motes", {
	Texture = T.Glow,
	Color = ROSE,
	Brightness = 1.6,
	Rate = 16,
	Shape = Enum.ParticleEmitterShape.Box,
	ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	EmissionDirection = Top,
	Lifetime = R(3, 5),
	Speed = R(0.3, 1.4),
	SpreadAngle = Vector2.new(60, 60),
	Size = NS({ 0, 0.25, 1, 0.1 }),
	Transparency = NS({ 0, 1, 0.2, 0.1, 0.8, 0.2, 1, 1 }),
})
print(#kit.Shards:GetChildren(), require(vfx.Emit).duration(model), table.concat(require(vfx.Emit).check(model), "\n"))
