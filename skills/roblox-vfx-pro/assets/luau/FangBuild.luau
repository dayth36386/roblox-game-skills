-- Run in edit mode. Makes ReplicatedStorage.VFX.Fangrush (template) and the tool. Safe to run again.
-- Needs the module FangRush. Pictures: scripts/fang/art.py, already on Roblox under these ids.
local RS = game:GetService("ReplicatedStorage")
local vfx = RS.VFX
local NAME = "Fangrush"
local T = {
	Burst = "rbxassetid://102138087043588", -- 4x4, one shot
	Rush = "rbxassetid://105324690133044",
	Crest = "rbxassetid://74712235441159",
	Claw = "rbxassetid://103275840809267", -- 2x2, one of four
	Scrap = "rbxassetid://74563936988264",
	Veil = "rbxassetid://109666910508355",
	Spear = "rbxassetid://77955092383999",
	Glow = "rbxassetid://118550155022438",
	Fil = "rbxassetid://130107571618907",
	Puff = "rbxassetid://122557459397821",
	Sweep = "rbxassetid://71737038031623",
}
local fresh = vfx.FangRush:Clone() -- require() keeps the first version it saw, so read a copy
local t = require(fresh).T
fresh:Destroy()
local player = require(vfx:FindFirstChild("EmitFree") or vfx.Emit)
local scene = workspace:FindFirstChild("Scene")
if scene and scene:FindFirstChild("Tex_Fang_Burst", true) then
	scene.Name, scene.Parent = "FangKit_import", game:GetService("ServerStorage"):FindFirstChild("VFX_Backup") or game:GetService("ServerStorage")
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
	e.Name, e.Enabled, e.Rate, e.LightInfluence, e.LightEmission, e.Speed = name, false, 0, 0, 0.1, R(0)
	for key, value in props do
		e[key] = value
	end
	e:SetAttribute("EmitDelay", when[1])
	e:SetAttribute("EmitCount", when.count)
	e:SetAttribute("EmitDuration", when.duration)
	e.Parent = parent
	return e
end
local ALL = Vector2.new(180, 180)
local ICE = CS({ 0, "FFFFFF", 0.4, "BFEFFF", 1, "4FB4F0" })
local DUST = CS({ 0, "C8DDF2", 0.2, "8FA9C8", 0.6, "56698A", 1, "2C3850" })
local function one(texture, props) -- one of the four drawings, picked at random; `boil` = pictures per second
	props.Texture = texture
	props.FlipbookLayout, props.FlipbookMode, props.FlipbookStartRandom = Enum.ParticleFlipbookLayout.Grid2x2, Enum.ParticleFlipbookMode.Loop, true
	props.FlipbookFramerate = R(props.boil or 0)
	props.boil = nil
	return props
end
local function burst(props)
	props.Texture = T.Burst
	props.FlipbookLayout, props.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
	props.Rotation = props.Rotation or R(0, 360)
	return props
end
local function puff(props)
	props.Texture = T.Puff
	props.FlipbookLayout, props.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
	props.LightEmission, props.LightInfluence = props.LightEmission or 0.08, 0.15
	props.Rotation, props.Color = R(0, 360), props.Color or DUST
	return props
end
local function needle(props)
	props.Texture, props.Orientation, props.Rotation, props.Color = T.Fil, Enum.ParticleOrientation.VelocityParallel, R(-90), props.Color or ICE
	props.LightEmission = 1
	return props
end
local function flat(texture, props)
	props.Texture, props.Orientation, props.EmissionDirection = texture, Enum.ParticleOrientation.VelocityPerpendicular, Enum.NormalId.Top
	props.SpreadAngle, props.Speed, props.LockedToPart = Vector2.zero, R(0.05), true
	return props
end

-- ===== the look: wind goes by, light collects in the hand =====
emitter(att("LensWind", CFrame.new(3.5, 1.5, -16)), "Wind", { 0.15, duration = 0.75 }, {
	Texture = T.Rush,
	Rate = 11,
	Lifetime = R(0.16, 0.24),
	Size = NS({ 0, 8, 1, 15 }),
	Transparency = NS({ 0, 1, 0.3, 0.6, 1, 1 }),
	Speed = R(0, 30),
	SpreadAngle = Vector2.new(60, 40),
	ZOffset = -4,
})
emitter(att("HandGather"), "Gather", { 0.35, duration = t.dash - 0.4 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 0.5, "FF9BE2", 1, "E03CB4" }),
	LightEmission = 1,
	Rate = 46,
	Lifetime = R(0.25, 0.45),
	Speed = R(-7, -3),
	SpreadAngle = ALL,
	Size = NS({ 0, 0.05, 0.6, 0.24, 1, 0.04 }),
	Transparency = NS({ 0, 0.6, 0.4, 0, 1, 0.2 }),
	Brightness = 2,
})
-- ===== the dash =====
emitter(att("BodyDash", CFrame.new(0, 0, 2)), "Dash", { t.dash, duration = t.hits[1] - t.dash }, {
	Texture = T.Rush,
	Rate = 34,
	Lifetime = R(0.12, 0.22),
	Size = NS({ 0, 9, 1, 15 }),
	Transparency = NS({ 0, 0.05, 0.5, 0.25, 1, 1 }),
	Speed = R(0, 8),
	SpreadAngle = ALL,
})
emitter(att("Start_Kick", CFrame.new(0, -2.4, 0)), "Dust", { t.dash, count = 9 }, puff({
	Lifetime = R(0.6, 1.1),
	Speed = R(6, 26),
	Drag = 3,
	SpreadAngle = Vector2.new(80, 80),
	Size = NS({ 0, 1.5, 0.3, 4.5, 1, 8 }),
	Transparency = NS({ 0, 1, 0.08, 0.5, 0.5, 0.75, 1, 1 }),
}))

-- ===== the hand itself: a pink flame with claws =====
local fist = att("HandSpear", CFrame.new(0, 0, -1.5))
emitter(
	fist,
	"Spear",
	{ t.dash + 0.1, duration = t.go - t.dash },
	one(T.Spear, {
		boil = 16,
		Rate = 17,
		Lifetime = R(0.09, 0.13),
		LockedToPart = true,
		Rotation = R(-7, 7),
		Size = NS({ 0, 3.5, 1, 4.1 }),
		Transparency = NS({ 0, 0, 0.7, 0.05, 1, 0.7 }),
		LightEmission = 0.1,
		ZOffset = 1,
	})
)

-- ===== ten blows =====
for i, at in t.hits do
	local s = att("Hit" .. i)
	local big = i == 1 or i % 3 == 0
	emitter(s, "Burst", { at, count = 1 }, burst({
		Lifetime = R(big and 0.3 or 0.22),
		Size = NS({ 0, big and 7 or 5, 1, big and 12 or 8 }),
		Transparency = NS({ 0, 0, 0.7, 0.1, 1, 1 }),
		ZOffset = i % 3 == 0 and 0.8 or -1.8, -- most of them behind the two, or nobody sees who is fighting
	}))
	emitter(att("Hit" .. i .. "Rush", CFrame.new(-3, ({ 1.6, -1.8, 0.4 })[i % 3 + 1], 0)), "Rush", { at, count = i % 2 }, {
		Texture = T.Rush,
		Lifetime = R(0.12, 0.15),
		Size = NS({ 0, 10, 1, 16 }),
		Transparency = NS({ 0, 0.3, 0.5, 0.45, 1, 1 }),
		Rotation = R(-6, 6),
		ZOffset = i % 3 == 0 and 2 or -4,
	})
	emitter(
		att("Hit" .. i .. "Claw", CFrame.new(0, 0, (i % 2 - 0.5) * 1.6)),
		"Claw",
		{ at + 0.03, count = 1 },
		one(T.Claw, {
			Lifetime = R(0.24, 0.32),
			Rotation = R(-30, 30),
			Size = NS({ 0, 4, 0.3, 6.5, 1, 7.2 }),
			Transparency = NS({ 0, 0, 0.5, 0.15, 1, 1 }),
			LightEmission = 0.3,
			ZOffset = 1.2,
		})
	)
	if i % 2 == 1 then
		emitter(
			s,
			"Veil",
			{ at + 0.02, count = 1 },
			one(T.Veil, {
				Lifetime = R(0.4, 0.55),
				Rotation = R(0, 360),
				RotSpeed = R(-160, 160),
				Size = NS({ 0, 12, 0.4, 20, 1, 24 }),
				Transparency = NS({ 0, 0.55, 0.4, 0.68, 1, 1 }),
				LightEmission = 0.2,
				ZOffset = -4,
			})
		)
	end
	emitter(s, "Splinters", { at, count = 9 }, needle({
		Lifetime = R(0.18, 0.42),
		Speed = R(20, 60),
		Drag = 4,
		SpreadAngle = ALL,
		Size = NS({ 0, 1.6, 0.6, 1.1, 1, 0.2 }),
		Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
		Brightness = 2,
	}))
end
emitter(att("PreyAir"), "Flecks", { t.hits[1], duration = t.kick - t.hits[1] }, {
	Texture = T.Glow,
	Color = ICE,
	LightEmission = 1,
	Rate = 26,
	Lifetime = R(0.5, 1.1),
	Speed = R(4, 26),
	Drag = 2,
	SpreadAngle = ALL,
	Size = NS({ 0, 0.1, 0.3, 0.3, 1, 0.05 }),
	Transparency = NS({ 0, 0.2, 0.7, 0.3, 1, 1 }),
	Brightness = 2,
})

-- ===== thrown away =====
local G = t.go
local go = att("GoHit")
emitter(go, "Burst", { G, count = 1 }, burst({
	Lifetime = R(0.45),
	Size = NS({ 0, 16, 1, 25 }),
	Transparency = NS({ 0, 0, 0.7, 0.1, 1, 1 }),
	
	ZOffset = 1,
}))
emitter(go, "Rush", { G, count = 4 }, {
	Texture = T.Rush,
	Lifetime = R(0.18, 0.34),
	Speed = R(0, 24),
	SpreadAngle = Vector2.new(20, 60),
	Size = NS({ 0, 15, 1, 28 }),
	Transparency = NS({ 0, 0, 0.5, 0.15, 1, 1 }),
	Rotation = R(-4, 4),
	ZOffset = 2,
})
emitter(
	go,
	"Scraps",
	{ G + 0.03, count = 7 },
	one(T.Scrap, {
		EmissionDirection = Enum.NormalId.Front,
		Lifetime = R(0.35, 0.6),
		Speed = R(22, 80),
		Drag = 2.5,
		SpreadAngle = Vector2.new(38, 38),
		Rotation = R(0, 360),
		RotSpeed = R(-260, 260),
		Size = NS({ 0, 1.6, 0.3, 4, 1, 2.2 }),
		Transparency = NS({ 0, 0, 0.6, 0.15, 1, 1 }),
		LightEmission = 0.2,
	})
)
emitter(
	go,
	"Veil",
	{ G, count = 2 },
	one(T.Veil, {
		Lifetime = R(0.5, 0.7),
		Rotation = R(0, 360),
		RotSpeed = R(-120, 120),
		Size = NS({ 0, 14, 0.4, 26, 1, 32 }),
		Transparency = NS({ 0, 0.45, 0.4, 0.62, 1, 1 }),
		LightEmission = 0.2,
		ZOffset = -3,
	})
)

-- ===== the tunnel: strokes race by, sparks jump over the bodies =====
local slope = 24
emitter(att("PreyStream", CFrame.new(0, 0, 5)), "Stream", { G + 0.12, duration = t.whip - G - 0.15 }, {
	Texture = T.Rush,
	Rate = 9,
	Lifetime = R(0.1, 0.16),
	Speed = R(0, 34),
	SpreadAngle = ALL,
	ZOffset = -4,
	Size = NS({ 0, 9, 1, 18 }),
	Transparency = NS({ 0, 0.4, 0.5, 0.5, 1, 1 }),
	Rotation = R(slope - 3, slope + 3),
})
emitter(
	att("PreyScrap"),
	"Scraps",
	{ G + 0.15, duration = t.whip - G - 0.2 },
	one(T.Scrap, {
		Rate = 15,
		Lifetime = R(0.25, 0.45),
		Speed = R(4, 18),
		SpreadAngle = ALL,
		Rotation = R(0, 360),
		RotSpeed = R(-200, 200),
		Size = NS({ 0, 1, 0.3, 3.2, 1, 1.6 }),
		Transparency = NS({ 0, 0, 0.6, 0.15, 1, 1 }),
		LightEmission = 0.2,
	})
)
emitter(att("MidHit"), "Burst", { t.mid, count = 1 }, burst({
	Lifetime = R(0.34),
	Size = NS({ 0, 12, 1, 18 }),
	Transparency = NS({ 0, 0, 0.7, 0.1, 1, 1 }),
	
	ZOffset = 1,
}))

-- ===== the wipe =====
emitter(att("LensWipe", CFrame.new(0, 0, -7)), "Wipe", { t.whip - 0.06, count = 3 }, {
	Texture = T.Rush,
	Lifetime = R(0.13, 0.2),
	LockedToPart = true,
	Speed = R(0, 6),
	SpreadAngle = ALL,
	Size = NS({ 0, 16, 0.5, 24, 1, 36 }),
	Transparency = NS({ 0, 0, 0.6, 0.05, 1, 1 }),
	Rotation = R(-3, 3),
	ZOffset = 2,
})

-- ===== two turns above it: crescents hang where the hands and feet went =====
for i = 1, 6 do
	emitter(
		att("BodyTurn" .. i),
		"Arc",
		{ t.spin + 0.02 + i * 0.075, count = 1 },
		{
			Texture = T.Sweep,
			Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
			EmissionDirection = Enum.NormalId.Right,
			SpreadAngle = Vector2.new(14, 14),
			Speed = R(0.05),
			LockedToPart = true,
			Lifetime = R(0.26),
			Rotation = R(i * 118),
			RotSpeed = R(-900),
			Size = NS({ 0, 8, 0.4, 11.5, 1, 13 }),
			Transparency = NS({ 0, 0, 0.5, 0.1, 1, 1 }),
			LightEmission = 1,
			Brightness = 1.6,
		}
	)
end

-- ===== down =====
emitter(att("AirKick"), "Burst", { t.kick, count = 1 }, burst({
	Lifetime = R(0.3),
	Size = NS({ 0, 12, 1, 19 }),
	Transparency = NS({ 0, 0, 0.7, 0.1, 1, 1 }),
	
	ZOffset = 2,
}))
emitter(att("PreyFall"), "Fall", { t.kick, duration = t.ground - t.kick }, needle({
	Rate = 260,
	Lifetime = R(0.15, 0.3),
	Speed = R(30, 80),
	EmissionDirection = Enum.NormalId.Top,
	SpreadAngle = Vector2.new(25, 25),
	Size = NS({ 0, 4, 1, 1 }),
	Transparency = NS({ 0, 0, 1, 0.8 }),
	Brightness = 2,
}))
local B = t.ground
emitter(att("G_Crest", CFrame.new(0, 0.25, 0)), "Crest", { B, count = 1 }, flat(T.Crest, {
	Lifetime = R(0.95),
	Rotation = R(20),
	RotSpeed = R(26),
	Drag = 0,
	Size = NS({ 0, 9, 0.08, 23, 0.4, 28, 1, 30 }),
	Transparency = NS({ 0, 0, 0.55, 0.05, 1, 1 }),
	LightEmission = 0.45,
	Brightness = 1.2,
}))
emitter(att("G_Fire", CFrame.new(0, 0.6, 0)), "Burst", { B, count = 2 }, flat(T.Burst, {
	FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
	FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
	Lifetime = R(0.4, 0.6),
	Rotation = R(0, 360),
	Size = NS({ 0, 24, 1, 40 }),
	Transparency = NS({ 0, 0, 0.7, 0.1, 1, 1 }),
	
}))
for i = 1, 3 do -- tongues of light straight up, seen from the side
	emitter(att("G_Up" .. i, CFrame.new((i - 2) * 3.2, 3, 0)), "Up", { B + 0.02 * i, count = 1 }, {
		Texture = T.Rush,
		Orientation = Enum.ParticleOrientation.FacingCameraWorldUp, -- or they lie across the ring when it is seen from above
		Rotation = R(-90),
		Lifetime = R(0.3, 0.45),
		Size = NS({ 0, 9, 0.4, 16, 1, 19 }),
		Transparency = NS({ 0, 0.05, 0.5, 0.2, 1, 1 }),
		ZOffset = -2,
	})
end
emitter(att("G_Splint", CFrame.new(0, 0.8, 0)), "Splinters", { B, count = 60 }, needle({
	EmissionDirection = Enum.NormalId.Top,
	Lifetime = R(0.4, 1.1),
	Speed = R(30, 120),
	Drag = 2,
	SpreadAngle = Vector2.new(82, 82),
	Acceleration = Vector3.new(0, -60, 0),
	Size = NS({ 0, 2.4, 0.6, 1.5, 1, 0.2 }),
	Transparency = NS({ 0, 0, 0.7, 0.2, 1, 1 }),
	Brightness = 2,
}))
for i = 1, 14 do -- real dust runs out over the floor and stays lying
	local a = (i - 0.5) / 14 * math.pi * 2
	local dir = Vector3.new(math.cos(a), 0, math.sin(a))
	local s = att("G_Roll" .. i, CFrame.lookAt(dir * 3 + Vector3.new(0, 1, 0), dir * 30 + Vector3.new(0, 3, 0)))
	emitter(s, "Roll", { B + 0.03, count = 3 }, puff({
		EmissionDirection = Enum.NormalId.Front,
		Lifetime = R(0.8, 1.45),
		Speed = R(26, 84),
		Drag = 3,
		SpreadAngle = Vector2.new(13, 5),
		Size = NS({ 0, 2, 0.2, 6, 1, 13 }),
		Transparency = NS({ 0, 1, 0.06, 0.42, 0.45, 0.7, 1, 1 }),
		ZOffset = 2,
	}))
end
emitter(att("G_Smoke", CFrame.new(0, 2, 0)), "Smoke", { B + 0.12, count = 8 }, puff({
	EmissionDirection = Enum.NormalId.Top,
	Lifetime = R(0.9, 1.4), -- gone before the camera comes close to the face (6.35)
	Speed = R(4, 22),
	Drag = 2,
	SpreadAngle = Vector2.new(60, 60),
	Acceleration = Vector3.new(0, 2, 0),
	Size = NS({ 0, 3, 0.3, 8, 1, 15 }),
	Transparency = NS({ 0, 1, 0.1, 0.5, 0.5, 0.76, 1, 1 }),
}))
emitter(
	att("G_Veil", CFrame.new(0, 3, 0)),
	"Veil",
	{ B + 0.06, count = 3 },
	one(T.Veil, {
		Lifetime = R(0.5, 0.9),
		Rotation = R(-40, 40),
		RotSpeed = R(-70, 70),
		Size = NS({ 0, 14, 0.3, 28, 1, 36 }),
		Transparency = NS({ 0, 0.4, 0.4, 0.6, 1, 1 }),
		LightEmission = 0.2,
		ZOffset = -2,
	})
)
-- ===== afterwards: a few strokes of wind, the last pink sparks =====
emitter(att("HandRest"), "Embers", { t.calm + 0.2, duration = 1.5 }, {
	Texture = T.Glow,
	Color = CS({ 0, "FFFFFF", 0.4, "FF8ADC", 1, "C01E9A" }),
	LightEmission = 1,
	Rate = 15,
	Lifetime = R(0.5, 1),
	Speed = R(0.6, 2.4),
	SpreadAngle = ALL,
	Acceleration = Vector3.new(0, 3, 0),
	Size = NS({ 0, 0.05, 0.3, 0.26, 1, 0.03 }),
	Transparency = NS({ 0, 0.1, 0.6, 0.2, 1, 1 }),
	Brightness = 2,
})
model.Parent = vfx

-- ===== the tool, like the others =====
local pack = game:GetService("StarterPack")
if not pack:FindFirstChild(NAME) then
	local tool = pack:FindFirstChild("Moonsever"):Clone()
	tool.Name, tool.Parent = NAME, pack
end
local problems = player.check(model)
local count, shots = 0, 0
for _, d in model:GetDescendants() do
	if d:IsA("ParticleEmitter") then
		count += 1
		shots += d:GetAttribute("EmitCount") or 0
	end
end
return ("%s: %.1f s, %d emitters, %d burst particles, %s"):format(NAME, player.duration(model), count, shots, #problems == 0 and "check ok" or table.concat(problems, "\n"))
