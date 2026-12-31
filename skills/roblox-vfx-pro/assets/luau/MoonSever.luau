-- ModuleScript: ReplicatedStorage.VFX.MoonSever
-- A katana, one draw. The caster is through the target before the eye follows; the world stops, cut after cut opens in the still
-- air; the blade goes slowly home, and when the guard clicks everything that was cut comes apart. Client only, on the effect's clock.
--
--   MoonSever.attach(handle, frame, options, { to = Vector3, character = Model, finish = CFrame (where the caster ends, behind the target) })
-- Child it needs: Kit (Folder) with the models Katana and Scabbard and the emitter Nick (made by MoonBuild).
-- In the effect template: attachments Hilt* ride the guard, Run* the caster, Past* the spot where the caster ends, Zone* the middle
-- of the cuts, G_* the ground under the target, Seam1.. the cuts in the floor.
local ContentProvider, RunService = game:GetService("ContentProvider"), game:GetService("RunService")
local Moon = {}

Moon.T = {
	stance = 0.35,
	glint = 0.95, -- the thumb pushes the guard
	hush = 1.2,
	draw = 1.4,
	past = 1.56, -- already behind the target
	cuts = 1.82,
	last = 2.6, -- all of them inside one breath
	turn = 2.72, -- the camera is elsewhere, the world has gone grey
	back = 2.85, -- seen again, on one knee
	flick = 2.95,
	home = 3.4, -- the tip finds the scabbard
	click = 4.85,
	burst = 4.93,
	reach = 5.55, -- only with finale = "moon": the last cut arrives at the moon
	stand = 6.1,
	leave = 7.4,
	length = 9.4,
}
Moon.BEYOND = 11 -- how far behind the target the caster ends
Moon.SEAMS = 11
Moon.WIDE = 30 -- radius of the place that is cut
local T = Moon.T

local CUTS, SHARDS, PLATES, GHOSTS = 72, 84, 34, 3
local BLADE, GRIP = 3.5, 0.55 -- blade length; from the guard to the middle of the hand
local TAU = math.pi * 2
local FAR = CFrame.new(0, -5000, 0)
local ART = { -- beam pictures, every one already uploaded or part of Roblox
	soft = "rbxassetid://130055490417522", -- a band with soft edges
	bristle = "rbxassetid://75081777458653", -- torn strokes along it
	molten = "rbxassetid://98759487532264",
	glow = "rbxassetid://118550155022438",
	moon = "rbxasset://sky/moon.jpg",
}

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end
local function out(x, power)
	return 1 - (1 - math.clamp(x, 0, 1)) ^ (power or 3)
end

local function warm(speck)
	for _, id in ART do
		local a, b, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
		b.Position = Vector3.new(0.05, 0, 0)
		beam.Attachment0, beam.Attachment1, beam.Texture, beam.FaceCamera = a, b, id, true
		beam.Width0, beam.Width1, beam.Transparency = 0.05, 0.05, NumberSequence.new(0.97)
		a.Parent, b.Parent, beam.Parent = speck, speck, speck
	end
end
-- draws every picture once, too small to notice, so that nothing shows up late in the first cast
function Moon.preload()
	local list, seen = {}, {}
	for _, id in ART do
		table.insert(list, id)
	end
	for _, source in { script:FindFirstChild("Kit"), script.Parent:FindFirstChild("Moonsever") } do
		for _, d in source:GetDescendants() do
			if d:IsA("ParticleEmitter") and not seen[d.Texture] then
				seen[d.Texture] = d
				table.insert(list, d.Texture)
			elseif d:IsA("MeshPart") or d:IsA("SurfaceAppearance") then
				table.insert(list, d)
			end
		end
	end
	pcall(ContentProvider.PreloadAsync, ContentProvider, list)
	local speck = Instance.new("Part")
	speck.Name, speck.Size, speck.Transparency, speck.Anchored = "MoonWarmUp", Vector3.one * 0.05, 1, true
	speck.CanCollide, speck.CanTouch, speck.CanQuery, speck.CastShadow = false, false, false, false
	for _, source in seen do
		local e = source:Clone()
		e.Size, e.Transparency = NumberSequence.new(0.05), NumberSequence.new(0.97)
		e.Speed, e.Acceleration, e.LockedToPart, e.ZOffset = NumberRange.new(0), Vector3.zero, true, 0
		e.Rate, e.Lifetime, e.Enabled, e.Parent = 10, NumberRange.new(0.5), true, speck
	end
	warm(speck)
	for _, plate in script.Kit.Plates:GetChildren() do -- preloading alone leaves them white for the first second
		local p = plate:Clone()
		p.Size *= 0.03 / math.max(p.Size.X, p.Size.Y, p.Size.Z)
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow, p.Name = true, false, false, false, false, "Plate"
		p.Parent = speck
	end
	local slice = script.Parent:FindFirstChild("SliceDummy") -- cut pieces cost a long frame the first time they are drawn
	for _, piece in slice and slice:FindFirstChild("Pieces") and slice.Pieces:GetChildren() or {} do
		local p = piece:Clone()
		p.Size *= 0.03 / math.max(p.Size.X, p.Size.Y, p.Size.Z)
		p.Parent = speck
	end
	local tint = Instance.new("Highlight")
	tint.FillTransparency, tint.OutlineTransparency, tint.Adornee, tint.Parent = 0.98, 0.98, speck, speck
	speck.Parent = workspace
	local start, follow = os.clock(), nil
	follow = RunService.RenderStepped:Connect(function()
		local place = workspace.CurrentCamera.CFrame * CFrame.new(0, 0, -4)
		speck.CFrame = place
		for _, p in speck:GetChildren() do
			if p:IsA("BasePart") then
				p.CFrame = place
			end
		end
		if os.clock() - start > 4 then
			follow:Disconnect()
			speck:Destroy()
		end
	end)
end

-- where every cut lies and when it opens: slow at first, then faster than can be counted. Same for every player.
local function plan()
	local rng, list = Random.new(41), {}
	for i = 1, CUTS do
		local dir = rng:NextUnitVector()
		dir = Vector3.new(dir.X, dir.Y * 0.62, dir.Z).Unit
		local a, r = i * 2.39996, Moon.WIDE * 0.85 * math.sqrt((i * 0.618034) % 1) -- evenly round the middle
		list[i] = {
			at = Vector3.new(math.cos(a) * r, rng:NextNumber(-5, 13), math.sin(a) * r),
			dir = dir,
			long = rng:NextNumber(44, 110),
			wide = 0.09 + 0.26 * rng:NextNumber() ^ 2,
			bow = rng:NextNumber(-0.012, 0.012), -- as good as straight
			roll = rng:NextNumber(0, TAU),
			start = T.cuts + (T.last - T.cuts) * ((i - 1) / CUTS) ^ 0.8,

			wait = rng:NextNumber(0, 0.38),
			film = rng:NextNumber(0.5, 1.7), -- width of the torn light round the edge
		}
	end
	list[1] = {
		at = Vector3.zero,
		dir = Vector3.xAxis,
		long = 150,
		wide = 0.5,
		bow = 0.02,
		roll = 0,
		start = T.draw + 0.06,
		wait = 0,
		film = 6,
	}
	for i = 3, CUTS, 2 do -- every second one mirrors the one before, so that no side of the picture stays empty
		local a, b = list[i - 1], list[i]
		b.at = Vector3.new(a.at.X * 0.8, 8 - a.at.Y, -a.at.Z)
		b.dir = (Vector3.new(a.dir.X, a.dir.Y * 0.8, -a.dir.Z) + rng:NextUnitVector() * 0.35).Unit
	end
	return list
end
-- the cuts in the floor: middle, direction, half length
local function seams()
	local rng, list = Random.new(9), {}
	for i = 1, Moon.SEAMS do
		local a, r = i / Moon.SEAMS * TAU + rng:NextNumber(-0.3, 0.3), rng:NextNumber(3, 17)
		local turn = a + rng:NextNumber(0.9, 2.2)
		list[i] = {
			at = Vector3.new(math.cos(a) * r, 0, math.sin(a) * r),
			dir = Vector3.new(math.cos(turn), 0, math.sin(turn)),
			half = rng:NextNumber(17, 34),
			wait = rng:NextNumber(0, 0.12),
		}
	end
	return list
end
Moon.seams = seams

-- fewer pieces on phones (SkillQuality is optional)
local function few(n, least)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	return quality and require(quality).count(n, least) or n
end

function Moon.attach(handle, frame, options, cast)
	CUTS, SHARDS, PLATES, GHOSTS = few(72, 46), few(84, 44), few(34, 18), few(3, 2)
	options, cast = options or {}, cast or {}
	local character = cast.character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = cast.to or frame * Vector3.new(0, 3.2, -40)
	local flat = (target - frame.Position) * Vector3.new(1, 0, 1)
	local ahead = CFrame.lookAt(Vector3.zero, flat.Magnitude > 0.1 and flat or frame.LookVector)
	local forward = ahead.LookVector

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = character and { character } or {}
	local floor = workspace:Raycast(target + Vector3.new(0, 1, 0), Vector3.new(0, -16, 0), params)
	local under = floor and floor.Position or target - Vector3.new(0, 3.2, 0)
	local zone = under + Vector3.new(0, 9, 0)

	local from = root and frame.Rotation + root.Position or frame + Vector3.new(0, 3, 0)
	local to = cast.finish or from + forward * (flat.Magnitude + Moon.BEYOND)
	local landed = false

	local folder = Instance.new("Folder")
	folder.Name = "MoonSever"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder
	local function spot(at)
		local a = Instance.new("Attachment")
		a.Position, a.Parent = at or Vector3.zero, anchor
		return a
	end

	-- ===== the body and the sword =====
	-- everything here is in the space of the root part; the blade runs along -Z of its own frame, its back is +Y
	local arm, shoulder, leg = 2, Vector3.new(0, 1, 0), 2
	local function mouth(drop) -- of the scabbard, at the left hip
		return shoulder + Vector3.new(-0.44, -0.86, -0.34) * arm - Vector3.new(0, drop, 0)
	end
	local WAY = Vector3.new(-0.30, -0.34, 1).Unit -- where the scabbard points: back and down
	local function sheath(drop)
		local m = mouth(drop)
		return CFrame.lookAt(m, m + WAY) * CFrame.Angles(0, 0, math.pi) -- worn edge up
	end
	local function crouch(t)
		local low = ease(span(t, 0, 0.55)) * 0.34 + 0.08 * ease(span(t, 0.8, T.hush))
		local again = math.max(0.66, math.min(0.72 / leg, 0.9)) * (1 - ease(span(t, T.stand, T.stand + 1))) -- short legs have to go further down
		return leg * (t < T.back - 0.2 and low or again)
	end
	-- keys of the drawn sword: time, hand (arm lengths from the shoulders), blade direction, its back
	local KEYS = {
		{ T.draw, Vector3.new(-0.2, -0.75, -0.75), Vector3.new(1, -0.1, 0.5), Vector3.yAxis },
		{ T.draw + 0.07, Vector3.new(0.25, -0.15, -0.95), Vector3.new(0.35, 0.1, -1), Vector3.yAxis },
		{ T.past, Vector3.new(0.95, -0.05, -0.35), Vector3.new(1, 0.12, 0.15), Vector3.yAxis },
		{ T.back, Vector3.new(0.80, -0.74, -0.46), Vector3.new(0.72, -0.42, -0.55), Vector3.yAxis },
		{ T.flick, Vector3.new(0.80, -0.68, -0.46), Vector3.new(0.70, -0.30, -0.62), Vector3.yAxis },
		{ T.flick + 0.12, Vector3.new(0.86, -0.78, -0.16), Vector3.new(0.92, -0.42, 0.30), Vector3.new(0, 1, 0.3) }, -- shakes the blade clean
	}
	local function drawn(t)
		local a, b = KEYS[1], KEYS[1]
		for i, key in KEYS do
			if t >= key[1] then
				a, b = key, KEYS[i + 1] or key
			end
		end
		local k = a == b and 0 or ease(span(t, a[1], b[1]))
		local function pose(key)
			local at = shoulder + key[2] * arm
			return CFrame.lookAt(at, at + key[3], key[4])
		end
		return pose(a):Lerp(pose(b), k)
	end
	local function sword(t) -- frame of the grip
		local drop = crouch(t)
		local rest = sheath(drop) * CFrame.new(0, 0, GRIP)
		if t < T.draw or t >= T.click then
			local lift = 0.13 * ease(span(t, T.glint - 0.03, T.glint + 0.05)) * (t < T.click and 1 or 0)
			return rest * CFrame.new(0, 0, lift), true
		end
		if t < T.flick + 0.2 then
			return drawn(t), false
		end
		local reach = math.min(arm * 0.95, BLADE * 0.8)
		local slide = 1 - ease(span(t, T.home, T.click - 0.07)) * 0.94 - 0.06 * span(t, T.click - 0.03, T.click)
		local near = rest * CFrame.new(0, 0, reach * slide)
		return drawn(t):Lerp(near, ease(span(t, T.flick + 0.2, T.home))), t >= T.home
	end

	local kit = script:FindFirstChild("Kit")
	local katana, scabbard = kit.Katana:Clone(), kit.Scabbard:Clone()
	katana.Parent, scabbard.Parent = folder, folder
	local steel, shown = {}, -1
	for _, d in folder:GetDescendants() do
		if d:IsA("BasePart") and d ~= anchor and d.Transparency < 1 then
			table.insert(steel, d)
		end
	end
	local hand = character and character:FindFirstChild("RightHand")

	local body = {} -- what is hidden while the caster is everywhere at once
	if character then
		for _, d in character:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				table.insert(body, d)
			end
		end
	end
	local hidden = false
	local function hide(on)
		if on or on ~= hidden then
			hidden = on
			for _, d in body do
				d.LocalTransparencyModifier = on and 1 or 0
			end
		end
	end

	if root then
		local pose = require(script.Parent.CasterPose).attach(handle, character, function(t, b)
			arm, shoulder, leg = b.arm, b.shoulder, b.leg
			local drop = crouch(t)
			local go = out(span(t, T.draw, T.past))
			local after = span(t, T.back - 0.2, T.back - 0.1)
			local home = ease(span(t, T.flick + 0.2, T.home))
			local grip = sword(t).Position
			local m = mouth(drop)
			return {
				weight = ease(t / 0.25) * (1 - ease(span(t, T.leave - 0.6, T.leave))),
				drop = drop,
				back = 0.12 * ease(span(t, 0.6, T.hush)) * (1 - go) - 0.3 * go * (1 - after),
				twist = 0.62 * ease(span(t, 0, 0.6)) * (1 - go) - 0.75 * go * (1 - home) + 0.4 * home,
				lean = 0.42 * ease(span(t, 0.2, 0.8)) * (1 - after)
					+ (0.46 + 0.16 * ease(span(t, T.home, T.click))) * after * (1 - ease(span(t, T.burst, T.stand + 0.6))),
				stance = leg * (0.62 + 0.45 * after) * (1 - 0.6 * ease(span(t, T.stand, T.stand + 1))),
				hands = grip,
				right = grip,
				left = m + WAY * 0.12,
				gap = 0.2,
				palms = 0,
			}
		end)
		if not pose then
			hand = nil
		end
	end

	-- ===== afterimages: rim-lit copies of the body in the pose it left with =====
	-- whole copies, because layered clothes only look right on a whole character. Made one at a time during the stance.
	local ghosts, waiting = {}, {}
	local function makeGhost()
		local was = character.Archivable
		character.Archivable = true
		local model = character:Clone()
		character.Archivable = was
		if not model then
			return
		end
		local ghost = { parts = {}, off = {}, list = {}, twins = {}, model = model }
		for _, d in model:GetDescendants() do
			local pack = d:IsA("Accessory") and d.AccessoryType == Enum.AccessoryType.Back -- hides the figure from behind
			if
				pack
				or d:IsA("Tool")
				or d:IsA("LuaSourceContainer")
				or d:IsA("Animator")
				or d:IsA("Sound")
				or d:IsA("ForceField")
				or d:IsA("ParticleEmitter")
			then
				d:Destroy()
			elseif d:IsA("Humanoid") then
				d.EvaluateStateMachine, d.DisplayDistanceType = false, Enum.HumanoidDisplayDistanceType.None
				d.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
			end
		end
		local function twin(copy, source) -- which part of the caster each part of the copy follows
			for _, c in copy:GetChildren() do
				local s = source:FindFirstChild(c.Name)
				if s and c:IsA("BasePart") then
					c.Anchored, c.CanCollide, c.CanTouch, c.CanQuery, c.CastShadow = true, false, false, false, false
					c.LocalTransparencyModifier, c.CFrame = 1, FAR
					table.insert(ghost.parts, c)
					table.insert(ghost.twins, s)
					table.insert(ghost.list, FAR)
				end
				if s and (c:IsA("Accessory") or c:IsA("BasePart")) then
					twin(c, s)
				elseif c:IsA("Decal") then
					c.LocalTransparencyModifier = 1
				end
			end
		end
		twin(model, character)
		ghost.blade = Instance.new("Part")
		ghost.blade.Material, ghost.blade.Color, ghost.blade.Size =
			Enum.Material.Neon, Color3.fromHex("CFE0FF"), Vector3.new(0.04, 0.16, BLADE)
		ghost.blade.Anchored, ghost.blade.CanCollide, ghost.blade.CanTouch, ghost.blade.CanQuery, ghost.blade.CastShadow =
			true, false, false, false, false
		ghost.blade.LocalTransparencyModifier, ghost.blade.CFrame, ghost.blade.Parent = 1, FAR, model
		table.insert(ghost.parts, ghost.blade)
		table.insert(ghost.list, FAR)
		ghost.fade = {}
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				table.insert(ghost.fade, d)
			end
		end
		local tint = Instance.new("Highlight")
		tint.FillColor, tint.FillTransparency = Color3.fromHex("3F78F0"), 0.55
		tint.OutlineColor, tint.OutlineTransparency = Color3.fromHex("CFE0FF"), 0.3
		tint.DepthMode, tint.Enabled, tint.Adornee, tint.Parent = Enum.HighlightDepthMode.Occluded, false, model, model
		ghost.tint = tint
		model.Name, model.Parent = "Afterimage", folder
		table.insert(ghosts, ghost)
	end
	local function holdPose() -- they keep the pose of the cut
		for _, ghost in ipairs(ghosts) do
			for i, s in ghost.twins do
				ghost.off[i] = root.CFrame:ToObjectSpace(s.CFrame)
			end
			table.insert(ghost.off, drawn(T.past) * CFrame.new(0, 0, -GRIP - BLADE / 2))
		end
	end
	local rng = Random.new(5)
	local seen = {} -- when and where each afterimage shows
	for i = 1, 9 do
		local a, r = i * 2.4 + rng:NextNumber(-0.4, 0.4), rng:NextNumber(9, 26)
		local at = Vector3.new(math.cos(a) * r, i % 3 == 0 and rng:NextNumber(4, 13) or 0, math.sin(a) * r)
		seen[i] = {
			start = T.cuts + 0.05 + (T.last - T.cuts) * (i - 1) / 9,
			at = at,
			face = CFrame.Angles(0, rng:NextNumber(0, TAU), 0)
				* CFrame.Angles(rng:NextNumber(-0.25, 0.1), 0, rng:NextNumber(-0.5, 0.5)),
		}
	end
	local function showGhosts(t)
		if root and #waiting < GHOSTS and t >= 0.35 + 0.22 * #waiting and t < T.hush then
			table.insert(waiting, true)
			makeGhost()
		end
		if not ghosts.posed and t >= T.past - 0.02 then
			ghosts.posed = true
			holdPose()
		end
		for g, ghost in ipairs(ghosts) do
			local now
			for i = g, #seen, GHOSTS do
				local age = t - seen[i].start
				if age >= 0 and age < 0.26 then
					now = { seen[i], age }
				end
			end
			if now then
				local s, age = now[1], now[2]
				local lift = root.Position.Y - under.Y
				local base = ahead
					* CFrame.new(ahead:VectorToObjectSpace(under) + s.at + Vector3.new(0, lift, 0))
					* s.face
					* CFrame.new(0, 0, -7 * out(age / 0.3))
				for i, off in ghost.off do
					ghost.list[i] = base * off
				end
				workspace:BulkMoveTo(ghost.parts, ghost.list, Enum.BulkMoveMode.FireCFrameChanged)
				local fade = ease(age / 0.26)
				for _, d in ghost.fade do
					d.LocalTransparencyModifier = 0.2 + 0.8 * fade
				end
				ghost.tint.FillTransparency, ghost.tint.OutlineTransparency = 0.55 + 0.45 * fade, 0.3 + 0.7 * fade
				ghost.tint.Enabled = true
				ghost.lit = true
			elseif g <= 2 and root and t >= T.back and t < T.burst + 0.12 then -- time has not closed yet: they are still beside themselves
				local apart = 1 - 0.55 * ease(span(t, T.back + 0.3, T.click)) - 0.45 * ease(span(t, T.click, T.burst + 0.1))
				local side = g == 1 and Vector3.new(-1.5, 0, 2.3) or Vector3.new(1.7, 0, -2.0)
				local shift = root.CFrame * CFrame.new(side * apart) * root.CFrame:Inverse()
				for i, s in ghost.twins do
					ghost.list[i] = shift * s.CFrame
				end
				ghost.list[#ghost.parts] = FAR
				workspace:BulkMoveTo(ghost.parts, ghost.list, Enum.BulkMoveMode.FireCFrameChanged)
				local flicker = 0.42 + 0.14 * math.noise(t * 9, g * 7) + 0.5 * span(t, T.burst, T.burst + 0.1)
				for _, d in ghost.fade do
					d.LocalTransparencyModifier = math.clamp(flicker, 0, 1)
				end
				ghost.tint.FillColor, ghost.tint.OutlineColor = Color3.fromHex("DCE6F6"), Color3.new(1, 1, 1)
				ghost.tint.FillTransparency, ghost.tint.OutlineTransparency = 0.72, 0.1 + 0.9 * span(t, T.burst, T.burst + 0.1)
				ghost.tint.Enabled, ghost.lit = true, true
			elseif ghost.lit then
				ghost.lit, ghost.tint.Enabled = false, false
				for _, d in ghost.fade do
					d.LocalTransparencyModifier = 1
				end
			end
		end
	end

	-- ===== the cuts in the air =====
	local EDGE = ColorSequence.new(Color3.fromHex("F6F9FF"), Color3.fromHex("C2D2F4"))
	local FILM = ColorSequence.new(Color3.fromHex("B4C8FF"), Color3.fromHex("6A7CE8"))
	local function ray(a, b, color, facing, bright, curved, picture)
		local beam = Instance.new("Beam")
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = picture or "", Enum.TextureMode.Stretch, 1, 0
		beam.Attachment0, beam.Attachment1, beam.Color, beam.FaceCamera, beam.Segments = a, b, color, facing, curved and 20 or 1
		beam.LightEmission, beam.LightInfluence, beam.Brightness, beam.Enabled = 1, 0, bright, false
		beam.Parent = anchor
		return beam
	end
	local early = Instance.new("Part") -- cast right after joining: the pictures get their time during the stance
	early.Size, early.Transparency, early.Anchored, early.CastShadow = Vector3.one * 0.05, 1, true, false
	early.CanCollide, early.CanTouch, early.CanQuery, early.Parent = false, false, false, folder
	warm(early)
	local cuts = plan()

	local LIMIT = Moon.BEYOND - 5 -- the caster comes out in front of all of it
	for i, c in cuts do
		c.at, c.dir = zone + ahead * c.at, ahead * c.dir
		if i > 1 then
			local lead, slope = (c.at - zone):Dot(forward), c.dir:Dot(forward)
			local over = lead + math.abs(slope) * c.long / 2 - LIMIT
			if over > 0 then
				c.at -= forward * over
			end
		end
		local side = c.dir:Cross(Vector3.yAxis)
		side = side.Magnitude > 0.05 and side.Unit or Vector3.xAxis
		c.up = CFrame.fromAxisAngle(c.dir, c.roll) * side
		c.mid, c.tip, c.tail, c.dim = spot(), spot(), spot(), spot()
		c.rays = { ray(c.mid, c.tip, EDGE, true, 1.7, true, ART.soft), ray(c.dim, c.tail, EDGE, true, 1.7, true, ART.soft) }
		c.films =
			{ ray(c.mid, c.tip, FILM, true, 1.5, true, ART.bristle), ray(c.dim, c.tail, FILM, true, 1.5, true, ART.bristle) }
	end
	local nicks = {}
	for i = 1, 10 do
		local a = spot()
		local e = kit.Nick:Clone()
		e.Enabled, e.Parent = false, a
		nicks[i] = { at = a, e = e }
	end
	local eye = workspace.CurrentCamera
	local function lay(c, a, b, width, veil, film)
		local half = (b - a).Magnitude / 2
		local bow = c.bow * half * math.min(2 * half / c.long, 1)
		local mid = (a + b) / 2 + c.up * bow
		if width > 0.012 then -- never thinner than about a pixel, or it breaks up into dots
			width = math.max(width, (eye.CFrame.Position - mid).Magnitude * 0.0019)
		end
		c.mid.WorldCFrame = CFrame.fromMatrix(mid, c.dir, c.up)
		c.dim.WorldCFrame = CFrame.fromMatrix(mid, -c.dir, c.up)
		local fall = c.up * (2 * bow)
		local right, left = (c.dir * half - fall).Unit, (-c.dir * half - fall).Unit
		c.tip.WorldCFrame = CFrame.fromMatrix(b, right, c.up:Cross(right).Unit)
		c.tail.WorldCFrame = CFrame.fromMatrix(a, left, c.up:Cross(left).Unit)
		for _, pair in { c.rays, c.films } do
			local wide = pair == c.rays and width * 1.6 or film > 0.02 and c.film * (0.35 + 0.65 * film) or 0
			for _, beam in pair do
				beam.Enabled, beam.Width0, beam.Width1 = wide > 0.012, wide, 0
				beam.CurveSize0, beam.CurveSize1 = half / 3, half / 3
				beam.Transparency = pair == c.rays and (typeof(veil) == "NumberSequence" and veil or NumberSequence.new(veil))
					or NumberSequence.new(1 - film)
			end
		end
	end
	local function openCuts(t)
		for i, c in cuts do
			local age = t - c.start
			local flares = i % 3 == 0 -- these open once more when everything breaks
			local state = age < 0 and 0
				or t < T.last and 1
				or t < T.last + 0.5 and 2
				or flares and t >= T.burst and t < T.burst + 0.9 and 3
				or 4
			if state ~= 0 and state ~= 4 or state ~= c.state then
				local a, b = c.at - c.dir * c.long / 2, c.at + c.dir * c.long / 2
				if state == 0 or state == 4 then
					lay(c, a, b, 0, 1, 0)
				elseif state == 1 then -- the edge runs along it, flares, and leaves a fine line hanging
					local run = out(age / 0.05, 2)
					local flare = math.exp(-age * 11)
					lay(
						c,
						a,
						a:Lerp(b, math.max(run, 0.02)),
						c.wide * (0.45 + 2.6 * flare),
						0.3 * (1 - flare),
						0.8 * math.exp(-age * 7)
					)
				elseif state == 2 then -- it comes apart into dashes that drift off
					local p = span(t, T.last + c.wait * 0.3, T.last + 0.48)
					local keys = {}
					for k = 0, 19 do
						local off = ((i * 7 + k * 11) % 19) / 19 < p * 1.15
						keys[k + 1] = NumberSequenceKeypoint.new(k / 19, off and 1 or 0.3 + 0.3 * p)
					end
					local drift = c.up * (p * p * 3)
					lay(c, a + drift, b + drift, c.wide * (0.5 + 0.35 * (1 - p)), NumberSequence.new(keys), 0)
				else
					local since = t - T.burst - c.wait * 0.3
					local go = since > 0 and math.exp(-since * 9) or 0
					lay(c, a, b, c.wide * 2.6 * go, 0.1, 0.7 * go)
				end
				if state == 1 and c.state ~= 1 then
					local n = nicks[i % #nicks + 1]
					n.at.WorldPosition = c.at
					n.e:Emit(i == 1 and 16 or 5)
				end
				c.state = state
			end
		end
	end

	-- ===== crescents: the sweep of the draw, and the last cut, which flies on to the moon =====
	local PALE = ColorSequence.new(Color3.fromHex("DCE8FF"))
	local COLD = ColorSequence.new(Color3.fromHex("6E9CFF"))
	local VIOLET = ColorSequence.new(Color3.fromHex("9A86FF"))
	local function crescent(n, level, color)
		local arc = { n = n, dots = {}, rays = {}, torn = {} }
		for i = 0, n do
			arc.dots[i] = spot()
		end
		for i = 1, n do
			arc.rays[i] = ray(arc.dots[i - 1], arc.dots[i], color or PALE, not level, 1.8, true, ART.soft)
			arc.torn[i] = ray(arc.dots[i - 1], arc.dots[i], color or COLD, not level, 2, true, ART.bristle)
		end
		return arc
	end
	local sweep, wave = crescent(8), crescent(12, true)
	local rings = { crescent(8, false, VIOLET), crescent(8, false, VIOLET) }
	local finale = options.finale == "moon" -- the last cut flies on and halves the moon
	local function bend(arc, center, radius, a, b, width, veil)
		local bulge = 4 / 3 * math.tan(math.abs(b - a) / arc.n / 4) * radius
		for i = 0, arc.n do
			local k = i / arc.n
			local at = center * CFrame.Angles(0, a + (b - a) * k, 0)
			local thick = width * math.sin(math.pi * k) ^ 1.3 -- the outer edge stays a true circle
			arc.dots[i].WorldCFrame = CFrame.fromMatrix(at * Vector3.new(0, 0, thick / 2 - radius), at.RightVector, at.LookVector)
			local after = width * math.sin(math.pi * math.min(i + 1, arc.n) / arc.n) ^ 1.3
			for _, layer in i < arc.n and { arc.rays, arc.torn } or {} do
				local beam, grow = layer[i + 1], layer == arc.torn and 2.1 or 1
				beam.Enabled, beam.Width0, beam.Width1 = width > 0.02, thick * grow, after * grow
				beam.CurveSize0, beam.CurveSize1 = bulge, bulge
				beam.Transparency = NumberSequence.new(veil)
			end
		end
	end

	-- a moon hangs over the still world; the last cut goes through it too
	local HUGE = 78
	local TILT = 0.62 -- of the cut across it
	local own = character and character == game:GetService("Players").LocalPlayer.Character
	local halves = {}
	for i = 1, 2 do
		local a, b = spot(), spot()
		local beam = ray(a, b, ColorSequence.new(Color3.fromHex("C4D6FF")), false, 1.5, false, ART.moon)
		beam.TextureLength = 0.5
		beam:SetTextureOffset(i == 1 and 0 or 0.5)
		beam.Width0, beam.Width1 = HUGE * 2, HUGE * 2
		halves[i] = { a = a, b = b, beam = beam }
	end
	local haloA, haloB, slitA, slitB = spot(), spot(), spot(), spot()
	local halo = ray(haloA, haloB, ColorSequence.new(Color3.fromHex("5C86E8")), false, 1, false, ART.glow)
	halo.Width0, halo.Width1 = HUGE * 6, HUGE * 6
	local slit = ray(slitA, slitB, PALE, false, 3, false, ART.soft)
	local slitTorn = ray(slitA, slitB, COLD, false, 3, false, ART.bristle)
	slit.Segments, slitTorn.Segments = 12, 12 -- one segment only knows the transparency of its two ends
	local function moonAt(t) -- beside the storm of cuts for the caster's camera, then behind it all
		local side = own and t < T.turn
		local rise = 5 * ease(span(t, T.past, T.burst))
		local place = side and Vector3.new(-250, 84 + rise, -40) or Vector3.new(52, 92 + rise, 250)
		local at = zone + ahead * place
		return CFrame.lookAt(at, zone + ahead * (side and Vector3.new(34, 0, 0) or Vector3.new(0, 0, -30)))
	end
	local function hangMoon(t)
		local shine = ease(span(t, T.past, T.past + 0.5)) * (1 - ease(span(t, T.length - 2.2, T.length - 0.5)))
		local face = moonAt(t) * CFrame.Angles(0, 0, TILT)
		local cut = finale and t - T.reach or -1
		if not finale then -- it belongs to the dark world only
			shine *= 1 - ease(span(t, T.last, T.turn))
		end

		local open = cut > 0 and out(cut / 2.2, 2.4) or 0
		for i, h in halves do
			local s = i == 1 and -1 or 1
			local shift = face * CFrame.new(s * 11 * open, s * 24 * open, 0) * CFrame.Angles(0, 0, s * 0.09 * open)
			h.a.WorldCFrame = shift * CFrame.new(i == 1 and -HUGE or 0, 0, 0)
			h.b.WorldCFrame = shift * CFrame.new(i == 1 and 0 or HUGE, 0, 0)
			h.beam.Enabled = shine > 0.01
			h.beam:SetTextureOffset(i == 1 and 0 or 0.5) -- forgotten whenever the beam is switched on, so set it every time
			h.beam.Transparency = NumberSequence.new(1 - 0.92 * shine)
		end
		haloA.WorldCFrame, haloB.WorldCFrame = face * CFrame.new(-HUGE * 3, 0, 1), face * CFrame.new(HUGE * 3, 0, 1)
		halo.Enabled, halo.Transparency = shine > 0.01, NumberSequence.new(1 - 0.3 * shine)
		slitA.WorldCFrame = face * CFrame.new(0, -HUGE * 1.9, -1) * CFrame.Angles(0, 0, math.pi / 2)
		slitB.WorldCFrame = face * CFrame.new(0, HUGE * 1.9, -1) * CFrame.Angles(0, 0, math.pi / 2)
		local glare = cut > -0.02 and math.exp(-math.max(cut, 0) * 1.3) or 0
		slit.Enabled, slitTorn.Enabled = glare > 0.02, glare > 0.02
		slit.Width0, slit.Width1, slitTorn.Width0, slitTorn.Width1 = 9 * glare, 9 * glare, 34 * glare, 34 * glare
		slit.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0),
			NumberSequenceKeypoint.new(0.7, 0),
			NumberSequenceKeypoint.new(1, 1),
		})
		slitTorn.Transparency = slit.Transparency
	end

	-- ===== the floor =====
	local lines = seams()
	for _, l in lines do
		local at, dir = under + ahead * l.at + Vector3.new(0, 0.09, 0), ahead * l.dir
		local side = dir:Cross(Vector3.yAxis)
		l.a, l.b, l.mid = spot(), spot(), spot()
		l.half *= 1.25
		l.a.CFrame = CFrame.fromMatrix(at - dir * l.half, -dir, side)
		l.mid.CFrame = CFrame.fromMatrix(at, dir, side)
		l.b.CFrame = CFrame.fromMatrix(at + dir * l.half, dir, side)
		l.dark, l.hot = {}, {}
		for _, tip in { l.a, l.b } do
			local dark = ray(l.mid, tip, ColorSequence.new(Color3.fromHex("05070C")), false, 1)
			dark.LightEmission = 0
			table.insert(l.dark, dark)
			table.insert(l.hot, ray(l.mid, tip, EDGE, false, 2.4, false, ART.soft))
			table.insert(l.hot, ray(l.mid, tip, ColorSequence.new(Color3.new(1, 1, 1)), false, 3, false, ART.molten))
		end
	end
	local function openFloor(t)
		if not floor then
			return
		end
		for k, l in lines do
			local since = t - T.burst - l.wait
			local scored = span(t, T.cuts + (T.last - T.cuts) * k / #lines, T.cuts + (T.last - T.cuts) * k / #lines + 0.08)
			local on = scored > 0 and t < T.length
			if on and since <= 0 then
				for i, beam in l.hot do
					beam.Enabled, beam.Width0, beam.Width1 = true, (i % 2 == 0 and 1.6 or 0.34) * scored, 0
					beam.Transparency = NumberSequence.new(i % 2 == 0 and 0.45 or 0.25)
				end
				l.on = true
			elseif on or l.on then
				local gone = ease(span(t, T.length - 2.2, T.length - 0.6))
				local heat = math.exp(-math.max(since, 0) * 0.55)
				for _, beam in l.dark do
					beam.Enabled, beam.Width0, beam.Width1 = on, 0.4 * out(since / 0.12), 0
					beam.Transparency = NumberSequence.new(0.1 + 0.9 * gone)
				end
				for i, beam in l.hot do
					beam.Enabled, beam.Width0, beam.Width1 = on and heat > 0.03, (i % 2 == 0 and 5 or 0.6) * heat, 0
					beam.Transparency = NumberSequence.new(0.7 * (1 - heat))
				end
				l.on = on
			end
		end
	end

	-- ===== the air breaks like glass =====
	local shards, pieces, places = {}, {}, {}
	local panes, blue = Instance.new("Model"), Instance.new("Highlight") -- a TextureID cannot be tinted, a Highlight over all of them can
	blue.FillColor, blue.FillTransparency, blue.OutlineTransparency = Color3.fromHex("2445D8"), 0.45, 1
	blue.DepthMode, blue.Enabled, blue.Adornee, blue.Parent = Enum.HighlightDepthMode.Occluded, false, panes, panes
	panes.Name, panes.Parent = "Panes", folder
	for i = 1, SHARDS do
		local sky = i <= PLATES and kit.Plates:GetChildren()
		local p = sky and sky[(i - 1) % #sky + 1]:Clone() or Instance.new("WedgePart")
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
		p.Material, p.Reflectance, p.Color, p.Transparency = Enum.Material.SmoothPlastic, 0.45, Color3.fromHex("C6DAFA"), 1
		local size = 0.5 + 3.5 * rng:NextNumber() ^ 2.2
		if sky then -- a piece of another sky
			p.Material, p.Reflectance = Enum.Material.Neon, 0
			p.Size *= (4 + 14 * rng:NextNumber() ^ 1.7) / math.max(p.Size.X, p.Size.Y, p.Size.Z)
		else
			size *= 0.42
			p.Size = Vector3.new(size * rng:NextNumber(0.2, 0.7), size * rng:NextNumber(0.5, 1.3), size)
			p.Reflectance, p.Color, p.Material = 0, Color3.fromHex("30333F"), Enum.Material.Slate
		end
		local way = rng:NextUnitVector()
		way = Vector3.new(way.X, math.abs(way.Y) * 0.8, way.Z).Unit
		shards[i] = {
			sky = sky and true,

			at = zone + way * Vector3.new(1, 0.6, 1) * rng:NextNumber(5, 27),
			push = way * rng:NextNumber(26, 82) + Vector3.new(0, rng:NextNumber(6, 30), 0),
			face = CFrame.Angles(rng:NextNumber(0, TAU), rng:NextNumber(0, TAU), 0),
			axis = rng:NextUnitVector(),
			spin = rng:NextNumber(1.5, 9),
			wait = rng:NextNumber(0, 0.1),
			veil = 0,
		}
		local near = shards[i].push:Dot(forward)
		if near > 0 then -- not into the camera, which stands in front of the caster
			shards[i].push -= forward * near * 0.85
		end
		p.CFrame, p.Parent = FAR, sky and panes or folder
		pieces[i], places[i] = p, FAR
	end
	local falling = false
	local function breakAir(t)
		local on = t >= T.turn and t < T.burst + 3.4
		if not on and not falling then
			return
		end
		falling = on
		blue.Enabled = on
		blue.FillTransparency = 0.45 + 0.55 * span(t, T.burst + 1.9, T.burst + 3.2)
		for i, s in shards do
			local age = t - T.burst - s.wait
			if on and age > 0 then
				local flown = (1 - math.exp(-1.5 * age)) / 1.5 -- fast, then held by the air
				local at = s.at + s.push * flown - Vector3.new(0, 11 * age * age, 0)
				local gone = span(age, 1.7, 3.2)
				if at.Y < under.Y then -- gone into the floor
					at = Vector3.new(at.X, under.Y - 6, at.Z)
				end
				places[i] = CFrame.new(at) * s.face * CFrame.fromAxisAngle(s.axis, s.spin * age)
				pieces[i].Transparency = s.veil + (1 - s.veil) * gone
			elseif on and not s.sky then -- crumbs of the place, held where they were thrown
				places[i] = CFrame.new(s.at) * s.face * CFrame.fromAxisAngle(s.axis, s.spin * (t - T.turn) * 0.05)
				pieces[i].Transparency = 0
			else
				places[i] = FAR
			end
		end
		workspace:BulkMoveTo(pieces, places, Enum.BulkMoveMode.FireCFrameChanged)
	end

	-- ===== light =====
	local function lamp(range, color)
		local a, l = spot(), Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = Color3.fromHex(color), range, 0, false, a
		return a, l
	end
	local nearSpot, near = lamp(16, "A9C8FF")
	local farSpot, far = lamp(60, "86B0FF")
	farSpot.WorldPosition = zone

	-- ===== template pieces =====
	local hilts, runs = {}, {}
	for _, model in handle do
		if typeof(model) == "Instance" and model:IsA("Model") then
			for _, d in model:GetDescendants() do
				if d:IsA("Attachment") then
					local n = tonumber(d.Name:match("^Seam(%d+)"))
					if d.Name:match("^Hilt") then
						table.insert(hilts, d)
					elseif d.Name:match("^Run") then
						table.insert(runs, d)
					elseif d.Name:match("^Past") then
						d.WorldCFrame = (ahead + to.Position) * d.CFrame
					elseif d.Name:match("^Zone") then
						d.WorldCFrame = (ahead + zone) * d.CFrame
					elseif d.Name:match("^G_") then
						d.WorldCFrame = (ahead + under) * d.CFrame
					elseif n and lines[n] then
						local l = lines[n]
						local at = under + ahead * l.at + Vector3.new(0, 0.6, 0)
						d.WorldCFrame = CFrame.lookAt(at, at + ahead * l.dir)
					end
					if not floor and (n or d.Name:match("^G_")) then
						for _, e in d:GetChildren() do
							e.Transparency = NumberSequence.new(1)
						end
					end
				end
			end
		end
	end

	folder.Parent = workspace

	local function step(t)
		if root and t >= T.draw and not landed then
			landed = t >= T.past
			root.CFrame = from:Lerp(to, span(t, T.draw, T.past) ^ 1.3)
		end
		local here = root and root.CFrame or from:Lerp(to, span(t, T.draw, T.past) ^ 1.3)
		local gone = t >= T.draw + 0.05 and t < T.back - 0.08
		if root and (gone or hidden) then
			if gone and t >= T.past - 0.03 or not gone then
				hide(gone)
			end
		end
		-- the sword sits in the hand; in the scabbard it belongs to the hip
		local grip, sheathed = sword(t)
		local place = here * grip
		if hand and hand.Parent and not sheathed and t > T.draw + 0.02 then
			place = place.Rotation + hand.Position
		end
		katana.PrimaryPart.CFrame = place
		scabbard.PrimaryPart.CFrame = here * sheath(crouch(t))
		local veil = 1 - ease(span(t, 0.02, 0.3)) * (1 - ease(span(t, T.leave - 0.1, T.leave + 0.5)))
		if gone and t >= T.past - 0.03 then
			veil = 1
		end
		if veil ~= shown then
			shown = veil
			for _, p in steel do
				p.LocalTransparencyModifier = veil
			end
		end
		local guard = place * Vector3.new(0, 0, -GRIP)
		for _, a in hilts do
			a.WorldPosition = guard
		end
		for _, a in runs do
			a.WorldCFrame = ahead + here.Position - Vector3.new(0, here.Position.Y - under.Y - 1, 0)
		end

		if early then
			early.CFrame = eye.CFrame * CFrame.new(0, 0, -4)
			if t > T.hush then
				early:Destroy()
				early = nil
			end
		end
		showGhosts(t)
		openCuts(t)
		openFloor(t)
		breakAir(t)

		local swing = t - T.draw - 0.02
		bend(
			sweep,
			(ahead + from.Position + forward * 9) * CFrame.Angles(0.06, 0, 0.16),
			15,
			1.5,
			1.5 - 3.1 * math.max(out(swing / 0.08, 2), 0.01),
			swing > 0 and 2.6 * math.exp(-swing * 8) or 0,
			0
		)
		local rise = t - T.burst - 0.05
		local fly = span(t, T.burst + 0.04, T.reach) ^ 1.5
		local goal = moonAt(math.max(t, T.back))
		local start = CFrame.lookAt(zone, zone + goal.LookVector)
		bend(
			wave,
			start:Lerp(goal, fly) * CFrame.Angles(0, 0, TILT + math.pi / 2) * CFrame.Angles(math.pi / 2, 0, 0),
			18 + 46 * fly,
			1.3,
			-1.3,
			finale and rise > 0 and t < T.reach + 0.3 and 8 + 10 * fly or 0,
			0.05 + 0.95 * span(t, T.reach - 0.05, T.reach + 0.3)
		)
		hangMoon(t)
		for i, ring in rings do -- two great round sweeps before the straight ones
			local age = t - T.past - 0.03 - (i - 1) * 0.1
			local open = out(age / 0.12, 2)
			local plane = (ahead + zone - Vector3.new(0, 5, 0))
				* CFrame.Angles(0, i == 1 and 0.15 or -0.5, 0)
				* CFrame.Angles(0, 0, math.pi / 2 + (i == 1 and 0.1 or -0.35))
			local first = i == 1 and 0.35 or -3.4
			local last = i == 1 and -3.3 or 0.2
			bend(
				ring,
				plane,
				i == 1 and 21 or 27,
				math.max(first, last),
				math.max(first, last) - 3.6 * math.max(open, 0.02),
				age > 0 and 1.5 * math.exp(-age * 6) or 0,
				0
			)
		end

		nearSpot.WorldPosition = guard + Vector3.new(0, 0.5, 0) - forward * 0.6
		local wink =
			math.max(t >= T.glint and math.exp(-(t - T.glint) * 7) or 0, t >= T.click and 0.2 * math.exp(-(t - T.click) * 7) or 0)
		near.Brightness = (0.25 * ease(span(t, 0.2, 0.8)) + 1.1 * wink) * (1 - veil)
		local pulse = 0
		for i = 1, #cuts, 4 do
			local age = t - cuts[i].start
			pulse = math.max(pulse, age >= 0 and math.exp(-age * 7) or 0)
		end
		local open = t >= T.burst and math.exp(-(t - T.burst) * 1.5) or 0
		far.Brightness = 0.55 * pulse * (t < T.click and 1 or 0)
			+ 0.5 * span(t, T.cuts, T.cuts + 0.2) * (1 - span(t, T.burst, T.burst + 1))
			+ 1.8 * open
	end
	local slice = script.Parent:FindFirstChild("SliceDummy")
	if slice then -- practice figures near the target come apart with everything else
		require(slice).attach(handle, {
			center = under,
			radius = Moon.WIDE,
			from = from.Position,
			clear = to.Position, -- nothing is thrown at the caster
			first = T.draw + 0.05,
			start = T.cuts,
			stop = T.last,
			click = T.click,
			burst = T.burst,
			back = T.length - 1.2,
			length = T.length,
			spark = kit.Nick,
		})
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		hide(false)
		folder:Destroy()
	end)
	if options.debris then
		local debris = table.clone(options.debris)
		debris.slabs = floor and debris.slabs or 0
		require(script.Parent.EpicDebris).attach(handle, ahead + under, debris)
	end
end

return Moon
