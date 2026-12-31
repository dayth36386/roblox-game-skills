-- Effect builder. Edit the SPEC part, then run it with execute_luau in Edit mode.
-- Builds ReplicatedStorage.VFX.<NAME> for the Emit player (Emit.luau).
-- An existing template with that name is moved to ServerStorage.VFX_Backup, not deleted.
local NAME = "MySkill"

-- texture ids: ReadKit.luau prints them after the import
local T = {
	Sigil = "rbxassetid://0",
	Band = "rbxassetid://0",
	Glow = "rbxassetid://0",
	Flare = "rbxassetid://0",
	Streak = "rbxassetid://0",
	Impact = "rbxassetid://0",
	Cracks = "rbxassetid://0",
	Ring = "rbxassetid://0",
	Burst = "rbxassetid://0",
	Smoke = "rbxassetid://0",
}

-- ===== helpers =====
local function NS(points) -- {time, value, time, value, ...}
	local keys = {}
	for i = 1, #points, 2 do
		table.insert(keys, NumberSequenceKeypoint.new(points[i], points[i + 1]))
	end
	return NumberSequence.new(keys)
end
local function CS(points) -- {time, "RRGGBB", ...}
	local keys = {}
	for i = 1, #points, 2 do
		table.insert(keys, ColorSequenceKeypoint.new(points[i], Color3.fromHex(points[i + 1])))
	end
	return ColorSequence.new(keys)
end
local function R(a, b)
	return NumberRange.new(a, b or a)
end

local RS, SS = game:GetService("ReplicatedStorage"), game:GetService("ServerStorage")
local vfx = RS:FindFirstChild("VFX") or Instance.new("Folder")
vfx.Name, vfx.Parent = "VFX", RS
local previous = vfx:FindFirstChild(NAME)
if previous then
	local backup = SS:FindFirstChild("VFX_Backup") or Instance.new("Folder")
	backup.Name, backup.Parent = "VFX_Backup", SS
	previous.Name = NAME .. "_" .. os.time()
	previous.Parent = backup
end

local model = Instance.new("Model")
model.Name = NAME
local root = Instance.new("Part")
root.Name, root.Size, root.Anchored, root.Transparency = "Root", Vector3.one, true, 1
root.CanCollide, root.CanTouch, root.CanQuery, root.CastShadow = false, false, false, false
root.CFrame = CFrame.new()
root.Parent = model
model.PrimaryPart = root

local function att(name, x, y, z)
	local a = Instance.new("Attachment")
	a.Name, a.Position, a.Parent = name, Vector3.new(x, y, z), root
	return a
end

-- when = { delay = s, count = n } for a burst, or { delay = s, duration = s } with props.Rate for a stream
local function emitter(parent, name, when, props)
	local e = Instance.new("ParticleEmitter")
	e.Name, e.Enabled, e.Rate, e.LightInfluence, e.LightEmission = name, false, 0, 0, 1
	for key, value in props do
		e[key] = value
	end
	e:SetAttribute("EmitDelay", when.delay or 0)
	e:SetAttribute("EmitCount", when.count)
	e:SetAttribute("EmitDuration", when.duration)
	e.Parent = parent
	return e
end

-- lies on the floor; it needs a tiny speed, or it has no direction to be perpendicular to
local function flat(props)
	props.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
	props.EmissionDirection = Enum.NormalId.Top
	props.SpreadAngle = Vector2.zero
	props.Speed = props.Speed or R(0.05)
	if props.LockedToPart == nil then
		props.LockedToPart = true
	end
	return props
end

-- long axis follows the motion; use with the Streak texture
local function needle(props)
	props.Texture = T.Streak
	props.Orientation = Enum.ParticleOrientation.VelocityParallel
	props.Rotation = R(90) -- the art is drawn upright; without this it flies sideways
	return props
end

local function flipbook(props, texture)
	props.Texture = texture
	props.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
	props.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	return props
end

local function beam(name, a0, a1, w0, w1, color, transparency, delay, duration)
	local b = Instance.new("Beam")
	b.Name, b.Attachment0, b.Attachment1, b.Width0, b.Width1 = name, a0, a1, w0, w1
	b.FaceCamera, b.LightEmission, b.LightInfluence, b.Segments, b.Enabled = true, 1, 0, 10, false
	b.Color, b.Transparency = color, transparency
	b:SetAttribute("EmitDelay", delay)
	b:SetAttribute("EmitDuration", duration)
	b.Parent = root
	return b
end

local function light(parent, name, hex, brightness, range, delay, duration)
	local l = Instance.new("PointLight")
	l.Name, l.Color, l.Brightness, l.Range, l.Enabled = name, Color3.fromHex(hex), brightness, range, false
	l:SetAttribute("EmitDelay", delay)
	l:SetAttribute("EmitDuration", duration)
	l.Parent = parent
	return l
end

-- One mesh tween. from/to = { size = multiplier or Vector3, y = height or cf = CFrame, alpha = Transparency }.
-- The part vanishes when its tween ends, so end on alpha 1 or chain a second pair 0.02 s early.
local function meshPair(name, source, from, to, o)
	local folder = Instance.new("Folder")
	folder.Name = name
	for label, k in { Start = from, End = to } do
		local p = source:Clone()
		p.Name, p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = label, true, false, false, false, false
		p.Material = o.material or Enum.Material.Neon
		p.Transparency = p:IsA("MeshPart") and p.TextureID ~= "" and math.max(k.alpha, 0.02) or k.alpha -- at 0 the texture's alpha turns solid
		p.Color = o.color or p.Color
		pcall(function()
			p.DoubleSided = true
		end)
		p.Size = source.Size * k.size
		p.CFrame = k.cf or CFrame.new(0, k.y, 0) * CFrame.Angles(0, math.rad(o.yaw or 0), 0)
		p.Parent = folder
	end
	folder:SetAttribute("EmitDelay", o.delay)
	folder:SetAttribute("Duration", o.duration)
	folder:SetAttribute("Spin", o.spin or 0)
	folder:SetAttribute("Easing", o.easing or "Quad")
	folder:SetAttribute("EasingDirection", o.direction or "Out")
	folder.Parent = model
	return folder
end

-- n attachments in a circle: particles born here clear the bright centre and stay readable
local function rim(n, radius, y, fn)
	for i = 1, n do
		local a = (i - 1) / n * math.pi * 2
		fn(att("Rim" .. i, math.cos(a) * radius, y, math.sin(a) * radius), i)
	end
end

-- ===== SPEC: replace from here. HIT is the contact time; hang everything off it. =====
local HIT = 0.9
local floor, core = att("Floor", 0, 0.15, 0), att("Core", 0, 4, 0)
local bottom, top = att("PillarBottom", 0, 0.2, 0), att("PillarTop", 0, 34, 0)

-- anticipation
emitter(
	floor,
	"Sigil",
	{ delay = 0, count = 1 },
	flat({
		Texture = T.Sigil,
		Color = CS({ 0, "FFD54A", 1, "FFB000" }),
		Lifetime = R(HIT + 0.2),
		RotSpeed = R(28),
		Size = NS({ 0, 10, 0.12, 26, 0.88, 24, 1, 4 }),
		Transparency = NS({ 0, 1, 0.08, 0, 0.9, 0.1, 1, 1 }),
	})
)
rim(8, 10.5, 0.2, function(a)
	emitter(
		a,
		"Rays",
		{ delay = 0.15, duration = HIT - 0.25 },
		needle({
			Color = CS({ 0, "FFF3C0", 1, "FF9A00" }),
			Lifetime = R(0.35, 0.6),
			Rate = 9,
			Speed = R(28, 55),
			SpreadAngle = Vector2.new(12, 12),
			Size = NS({ 0, 2.5, 0.3, 5, 1, 1 }),
			Transparency = NS({ 0, 0.2, 1, 1 }),
		})
	)
end)
-- contact
emitter(core, "Flash", { delay = HIT, count = 1 }, {
	Texture = T.Flare,
	Lifetime = R(0.12),
	Speed = R(0),
	LockedToPart = true,
	ZOffset = 3,
	Size = NS({ 0, 30, 1, 44 }),
	Transparency = NS({ 0, 0, 1, 1 }),
})
beam("Pillar", bottom, top, 12, 5, CS({ 0, "FFFFFF", 1, "FF9A1A" }), NS({ 0, 0, 0.6, 0.3, 1, 1 }), HIT, 0.2)
emitter(
	floor,
	"Ring",
	{ delay = HIT, count = 1 },
	flat({
		Texture = T.Ring,
		Color = CS({ 0, "FFFFFF", 1, "FF9A1A" }),
		Lifetime = R(0.4),
		Size = NS({ 0, 6, 0.35, 44, 1, 56 }),
		Transparency = NS({ 0, 0, 0.5, 0.2, 1, 1 }),
	})
)
emitter(
	floor,
	"Cracks",
	{ delay = HIT, count = 1 },
	flat({
		Texture = T.Cracks,
		Color = CS({ 0, "FFF3C0", 0.3, "FF7A10", 1, "5A1A00" }),
		Lifetime = R(1.6),
		Rotation = R(0, 360),
		Size = NS({ 0, 12, 0.08, 30, 1, 30 }),
		Transparency = NS({ 0, 0, 0.6, 0.2, 1, 1 }),
	})
)
-- burst
emitter(
	core,
	"Fire",
	{ delay = HIT + 0.03, count = 3 },
	flipbook({
		Color = CS({ 0, "FFE9A0", 0.35, "FF9A1A", 1, "FF4A00" }),
		Lifetime = R(0.65, 0.8),
		Speed = R(0, 4),
		SpreadAngle = Vector2.new(180, 180),
		Rotation = R(0, 360),
		Size = NS({ 0, 26, 1, 38 }),
	}, T.Burst)
)
emitter(
	core,
	"Needles",
	{ delay = HIT + 0.02, count = 60 },
	needle({
		Color = CS({ 0, "FFFFFF", 0.4, "FFB020", 1, "FF5A00" }),
		Lifetime = R(0.4, 0.85),
		Speed = R(70, 130),
		Drag = 3,
		SpreadAngle = Vector2.new(180, 180),
		Size = NS({ 0, 7, 1, 2 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
	})
)
-- aftermath
emitter(
	core,
	"Smoke",
	{ delay = HIT + 0.12, count = 7 },
	flipbook({
		Color = CS({ 0, "C89060", 1, "5A4A40" }),
		LightEmission = 0,
		Lifetime = R(1.2, 1.6),
		Speed = R(14, 26),
		Drag = 3,
		SpreadAngle = Vector2.new(180, 60),
		Rotation = R(-25, 25),
		Size = NS({ 0, 8, 1, 17 }),
		ZOffset = -1,
		Transparency = NS({ 0, 0.5, 0.2, 0.25, 0.7, 0.5, 1, 1 }),
	}, T.Smoke)
)
light(core, "HitLight", "FF9A1A", 5, 45, HIT, 0.4)
-- meshPair("Dome", workspace.MySkill.Dome, { size = 0.25, y = 1.25, alpha = 0.9 }, { size = 1, y = 5, alpha = 0.3 },
-- 	{ delay = 0.1, duration = 0.35, easing = "Back" })

-- ===== finish: publish the template and report what it costs =====
model.Parent = vfx
local burst, stream, big, lights = 0, 0, 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		burst += d:GetAttribute("EmitCount") or 0
		if d:GetAttribute("EmitDuration") then
			stream += d.Rate * math.min(d.Lifetime.Max, d:GetAttribute("EmitDuration"))
		end
		for _, k in d.Size.Keypoints do
			if k.Value >= 25 then
				big += d:GetAttribute("EmitCount") or 1
				break
			end
		end
		if d.Texture == "" or d.Texture == "rbxassetid://0" then
			warn("no texture id: " .. d:GetFullName())
		end
	elseif d:IsA("Light") then
		lights += 1
	end
end
print(
	("%s: %d burst particles, ~%d alive from streams, %d screen-filling sprites, %d lights"):format(
		NAME,
		burst,
		stream,
		big,
		lights
	)
)
local emit = vfx:FindFirstChild("Emit")
if emit then
	local problems = require(emit).check(model)
	print(#problems == 0 and "Emit.check ok" or table.concat(problems, "\n"))
end
