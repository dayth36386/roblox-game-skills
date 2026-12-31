-- ModuleScript: ReplicatedStorage.VFX.DummyHit
-- What a skill does to the practice figures (models with the attribute Dummy = true) when its own module does not handle them:
-- they shake, are pushed, burn black, are swept up or swallowed, come apart, and put themselves together again.
-- Client only: the real figure is just hidden meanwhile. Nothing here does damage, and players are never touched.
--
--   DummyHit.attach(handle, skillName, frame, to)     to = nil for skills that are placed on the ground at frame
local Hit = {}
local GRAVITY = 58
local FAR = CFrame.new(0, -5000, 0)

-- seconds on the effect's clock. near = who is hit (studs from the goal), path = studs beside the line caster-goal
--   tremble, hit = shaking starts, blow lands   shake = studs   drag = pushed back this far until `burst`   lean = radians
--   tint, tintBy = colour and when it is reached   fall = topples over   freeze = stands still from then on
--   swirl = { start, stop, radius, height, turns }   pull = { start, stop, height }: swallowed
--   skin = material once the colour is there ("Ice")
--   burst = comes apart, power, up, along = 1 thrown on in the direction of the beam, 0 away from the goal   back = whole again
Hit.moves = {
	["Void Collapse"] = { near = 62, tremble = 1.0, shake = 0.12, pull = { 2.4, 4.7, 48 }, tint = "1A1410", tintBy = 4.4, back = 9.2 },
	["Azure Torrent"] = { near = 24, path = 12, hit = 2.95, shake = 0.3, drag = 7, lean = 0.55, tint = "8CC8FF", tintBy = 3.3, burst = 4.85, power = 46, up = 30, along = 0.7, back = 7.3 },
	["Genesis Star"] = { near = 34, tremble = 5.2, hit = 6.1, shake = 0.35, lean = 0.4, tint = "BFE4FF", tintBy = 7.1, burst = 7.2, power = 62, up = 42, along = 0.1, back = 9.7 },
	["Inferno Breath"] = { near = 26, path = 14, hit = 3.35, shake = 0.16, drag = 3, lean = 0.5, tint = "120C0A", tintBy = 4.9, fall = 6.1, back = 9.4 },
	["Still Meridian"] = { near = 90, caster = true, tremble = 3.2, shake = 0.05, freeze = 5.6, tint = "D8E6FF", tintBy = 6.4, burst = 11.6, power = 20, up = 22, along = 0, back = 13.0 },
	["Skyfall Verdict"] = { near = 34, tremble = 2.2, shake = 0.1, burst = 3.75, power = 52, up = 40, along = 0, back = 6.9 },
	["Maelstrom Palm"] = { near = 26, hit = 2.64, shake = 0.3, lean = 0.5, swirl = { 3.8, 7.6, 15, 58, 5 }, burst = 7.6, power = 16, up = 8, along = 0, back = 9.6 },
	["Stormlark Lance"] = { near = 26, hit = 2.66, shake = 0.34, drag = 5, lean = 0.35, tint = "20242E", tintBy = 3.6, burst = 6.0, power = 56, up = 44, along = 0.4, back = 8.8 },
	["Counterflare"] = { near = 26, path = 14, hit = 3.2, shake = 0.26, drag = 9, lean = 0.6, tint = "120C0A", tintBy = 4.4, burst = 4.75, power = 58, up = 34, along = 0.85, back = 9.3 },
	["Ironheel"] = { near = 17, hit = 3.95, shake = 0.2, drag = 4, lean = 0.4, fall = 4.1, back = 6.2 }, -- the one in the middle belongs to IronHeel
	["Rimebreaker"] = { near = 34, tremble = 1.5, shake = 0.06, freeze = 1.85, tint = "5B8FD6", tintBy = 1.95, skin = "Ice", burst = 4.45, power = 30, up = 26, along = 0.35, back = 7.3 },
}

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end

function Hit.attach(handle, name, frame, to)
	local m = Hit.moves[name]
	if not m then
		return 0
	end
	local LEVEL = Vector3.new(1, 0, 1)
	local start = frame.Position
	local goal = (m.caster or not to) and start or to
	local line = (goal - start) * LEVEL
	local ahead = line.Magnitude > 1 and line.Unit or frame.LookVector * LEVEL
	local first = math.min(m.tremble or math.huge, m.hit or math.huge)
	local folder = Instance.new("Folder")
	folder.Name = "DummyHit"
	local figures, parts, places = {}, {}, {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if not (model and model:GetAttribute("Dummy")) or model:GetAttribute("Sliced") then
			continue
		end
		local home = model:GetPivot()
		local off = (home.Position - goal) * LEVEL
		local along = math.clamp((home.Position - start):Dot(ahead), 0, line.Magnitude)
		local beside = ((home.Position - start) * LEVEL - ahead * along).Magnitude
		if off.Magnitude > m.near and not (m.path and beside <= m.path) or math.abs(home.Position.Y - goal.Y) > 24 then
			continue
		end
		local rng = Random.new(70 + #figures)
		local f = { model = model, home = home, real = {}, bits = {}, wait = #figures * 0.08, phase = rng:NextNumber(0, 6), off = off }
		f.away = off.Magnitude > 2 and off.Unit or ahead
		f.axis = home:VectorToObjectSpace(Vector3.yAxis:Cross(m.along and m.along > 0 and ahead or f.away))
		model:SetAttribute("Sliced", true) -- taken: no other skill plays with it now
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				local p = d:Clone()
				p:ClearAllChildren()
				p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, true
				p.LocalTransparencyModifier, p.CFrame, p.Parent = 0, FAR, folder
				table.insert(parts, p)
				table.insert(places, FAR)
				local throw = (ahead * (m.along or 0) + f.away * (1 - (m.along or 0))) * (m.power or 0) * rng:NextNumber(0.45, 1.1)
				table.insert(f.real, d)
				table.insert(f.bits, {
					i = #parts,
					part = p,
					color = d.Color,
					material = d.Material,
					rest = home:ToObjectSpace(d.CFrame),
					size = math.min(d.Size.X, d.Size.Y, d.Size.Z) / 2,
					push = throw + rng:NextUnitVector() * (m.power or 0) * 0.28 + Vector3.yAxis * (m.up or 0) * rng:NextNumber(0.5, 1.15),
					axis = rng:NextUnitVector(),
					spin = rng:NextNumber(3, 13),
					late = rng:NextNumber(0, 0.3),
				})
			end
		end
		table.insert(figures, f)
	end
	if #figures == 0 then
		folder:Destroy()
		return 0
	end
	folder.Parent = workspace
	local tint = m.tint and Color3.fromHex(m.tint)

	-- where the whole figure is while it still holds together
	local function body(f, t)
		if m.pull then
			local k = span(t, m.pull[1] + f.wait * 2, m.pull[2])
			if k > 0 then -- up and round into the hole, faster and faster
				local fall = k ^ 2.2
				local turn = CFrame.Angles(0, fall * 5, 0)
				local at = goal + turn * (f.off * (1 - fall)) + Vector3.yAxis * (m.pull[3] * k ^ 1.6 + (f.home.Y - goal.Y) * (1 - k))
				return CFrame.new(at) * f.home.Rotation * CFrame.Angles(k * 7, k * 5, 0), 1 - 0.75 * ease(span(k, 0.75, 1))
			end
		end
		local blow = m.hit and t - m.hit - f.wait or -1
		local k = m.hit and (blow > 0 and 1 or 0) or 1
		local calm = m.freeze and 1 - span(t, m.freeze - 0.05, m.freeze) or 1
		local grow = m.tremble and ease(span(t, m.tremble, (m.hit or m.burst or m.tremble + 1))) * (m.hit and 0.4 or 1) or 0
		local shake = (m.shake or 0) * calm * math.max(grow, k * (blow > 0 and 1 or grow))
		if m.fall then
			shake *= 1 - span(t, m.fall, m.fall + 0.2)
		end
		local cf = f.home
		if m.swirl and t > m.swirl[1] then
			local s = m.swirl
			local x = span(t, s[1] + f.wait, s[2])
			local angle = f.phase + x ^ 1.3 * s[5] * math.pi * 2
			local r = s[3] * (0.35 + 0.65 * x)
			local swept = goal * LEVEL + Vector3.new(math.cos(angle) * r, f.home.Y + 2 + s[4] * x ^ 1.4, math.sin(angle) * r)
			local join = ease(span(t, s[1] + f.wait, s[1] + f.wait + 0.45))
			return CFrame.new(f.home.Position:Lerp(swept, join)) * f.home.Rotation * CFrame.Angles(x * 17, x * 11, x * 7), 1
		end
		if blow > 0 then
			local lean = (m.lean or 0) * (1 - math.exp(-blow * 9))
			if m.fall then
				local x = span(t, m.fall + f.wait, m.fall + f.wait + 0.65)
				lean += (math.pi / 2 - 0.08 - lean) * x * x
			end
			cf = CFrame.new((m.along and m.along > 0 and ahead or f.away) * (m.drag or 0) * (1 - math.exp(-blow * 1.3)))
				* f.home
				* CFrame.fromAxisAngle(f.axis, lean)
			if m.fall then
				cf += Vector3.yAxis * 0.4 * span(t, m.fall, m.fall + 0.65)
			end
		end
		return cf
			* CFrame.new(math.sin(t * 83 + f.phase) * shake, math.abs(math.sin(t * 61 + f.phase)) * shake * 0.5, math.cos(t * 71 + f.phase) * shake),
			1
	end

	local shown
	local function show(on)
		if on ~= shown then
			shown = on
			for _, f in figures do
				for _, d in f.real do
					d.LocalTransparencyModifier = on and 1 or 0
				end
			end
		end
	end

	handle:onStep(function(t)
		local on = t >= first and t < m.back + 1.3
		show(on)
		if not on then
			if t >= first and folder.Parent then
				folder.Parent = nil
			end
			return
		end
		for _, f in figures do
			local burst = m.burst and m.burst + (m.swirl and f.wait or f.wait * 0.4)
			local loose = burst and t >= burst
			local cf, scale = body(f, loose and burst or math.min(t, m.back))
			local swallowed = m.pull and t >= m.pull[2]
			local dark = tint and ease(span(t, first, m.tintBy)) * (1 - ease(span(t, m.back + 0.3, m.back + 1.2))) or 0
			for _, bit in f.bits do
				local place = cf * CFrame.new(bit.rest.Position * scale) * bit.rest.Rotation
				if loose then
					local age = math.min(t, m.back + bit.late) - burst
					local floor = f.home.Y + bit.size
					local drop = math.max(place.Y - floor, 0)
					local land = (bit.push.Y + math.sqrt(bit.push.Y ^ 2 + 2 * GRAVITY * drop)) / GRAVITY
					local flat = bit.push * LEVEL
					local at
					if age < land then
						at = place.Position + flat * age + Vector3.yAxis * (bit.push.Y * age - GRAVITY * age * age / 2)
					else -- a low hop, then it rolls out
						local after, hop = age - land, 0.25 * (GRAVITY * land - bit.push.Y)
						at = place.Position + flat * (land + 0.3 * (1 - math.exp(-after * 3)))
						at = Vector3.new(at.X, floor + math.max(hop * after - GRAVITY * after * after / 2, 0), at.Z)
					end
					at = Vector3.new(at.X, math.max(at.Y, floor), at.Z)
					local turn = bit.spin * (math.min(age, land) + 0.3 * (1 - math.exp(-math.max(age - land, 0) * 4)))
					place = CFrame.new(at) * CFrame.fromAxisAngle(bit.axis, turn) * place.Rotation
				elseif swallowed then -- gone; at the end it drops out of the sky
					place = CFrame.new(f.home.Position + Vector3.yAxis * 60) * bit.rest
				end
				local home = ease(span(t, m.back + bit.late, m.back + bit.late + 0.75))
				if home > 0 then
					place = place:Lerp(f.home * bit.rest, home) + Vector3.yAxis * math.sin(home * math.pi) * (loose and 2.5 or 0)
				elseif swallowed then
					place = FAR
				end
				places[bit.i] = place
				if tint and bit.dark ~= dark then
					bit.dark = dark
					bit.part.Color = bit.color:Lerp(tint, dark)
					if m.skin then
						local iced = dark > 0.5
						bit.part.Material = iced and Enum.Material[m.skin] or bit.material
						bit.part.Reflectance = iced and 0.12 or 0
					end
				end
			end
		end
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
	end)
	handle:onDone(function()
		for _, f in figures do
			for _, d in f.real do
				d.LocalTransparencyModifier = 0
			end
			f.model:SetAttribute("Sliced", nil)
		end
		folder:Destroy()
	end)
	return #figures
end

return Hit
