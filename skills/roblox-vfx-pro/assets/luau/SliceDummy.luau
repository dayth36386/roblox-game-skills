-- ModuleScript: ReplicatedStorage.VFX.SliceDummy
-- What a blade skill does to a practice figure: it is caught in mid-flinch, lines of light open on it one after another, it stands
-- there as if nothing had happened, and when the blade is home it slides apart and falls. Then it is whole again.
-- Client only: the real figure is just hidden meanwhile. Nothing here does damage, and players are never touched.
--
--   SliceDummy.attach(handle, { center = Vector3, radius = 30, from = Vector3, first = 1.94, start = 2.15, stop = 3.6,
--       click = 5.2, burst = 5.32, back = 9.6, length = 10.8, spark = ParticleEmitter? })
-- Child it needs: Pieces (made by DummyBuild). Figures are models with the attribute Dummy = true.
local Slice = {}
local MARKS, GRAVITY = 9, 58
local SOFT = "rbxassetid://130055490417522"

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function span(t, a, b)
	return math.clamp((t - a) / (b - a), 0, 1)
end

function Slice.attach(handle, o)
	local found = {}
	for _, h in workspace:QueryDescendants("Humanoid") do
		local model = h.Parent
		if model and model:GetAttribute("Dummy") and not model:GetAttribute("Sliced") then
			local flat = (model:GetPivot().Position - o.center) * Vector3.new(1, 0, 1)
			if flat.Magnitude <= o.radius then
				table.insert(found, model)
			end
		end
	end
	if #found == 0 then
		return 0
	end
	local folder = Instance.new("Folder")
	folder.Name = "SliceDummy"
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery, anchor.CastShadow = true, false, false, false, false
	anchor.Transparency, anchor.Size, anchor.CFrame, anchor.Parent = 1, Vector3.one, CFrame.identity, folder

	local parts, places, figures = {}, {}, {}
	for n, model in found do
		local rng = Random.new(20 + n)
		local home = model:GetPivot()
		local away = (home.Position - o.from) * Vector3.new(1, 0, 1)
		away = away.Magnitude > 0.1 and away.Unit or home.LookVector
		local free = o.clear and (home.Position - o.clear) * Vector3.new(1, 0, 1) or away
		free = free.Magnitude > 0.1 and free.Unit or away
		local figure = {
			home = home,
			bits = {},
			marks = {},
			real = {},
			wait = (n - 1) * 0.06,
			axis = home:VectorToObjectSpace(Vector3.new(0, 1, 0):Cross(away)),
		}
		model:SetAttribute("Sliced", true)
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				table.insert(figure.real, d)
			end
		end
		local slabs = {} -- everything on the same side of the cuts moves off together, then comes loose
		for _, source in script.Pieces:GetChildren() do
			local zone = source:GetAttribute("Zone")
			if not slabs[zone] then
				local out = rng:NextUnitVector() * Vector3.new(1, 0, 1)
				slabs[zone] = {
					push = free * rng:NextNumber(4, 10) + out * rng:NextNumber(2, 6) + Vector3.new(0, rng:NextNumber(5, 15), 0),
					slide = home:VectorToWorldSpace(
						Vector3.new(zone:sub(1, 1) == "1" and 0.32 or -0.12, zone:sub(1, 1) == "1" and 0.22 or 0, 0)
					),
				}
			end
			local slab = slabs[zone]
			local p = source:Clone()
			p.Transparency = 1
			local rest = home * source.CFrame
			local push = slab.push + rng:NextUnitVector() * 3.4
			local size = math.min(source.Size.X, source.Size.Y, source.Size.Z) / 2
			local floor = home.Y + size
			local drop = math.max(rest.Y - floor, 0)
			local land = (push.Y + math.sqrt(push.Y ^ 2 + 2 * GRAVITY * drop)) / GRAVITY
			table.insert(figure.bits, {
				part = p,
				rest = source.CFrame,
				from = rest,
				push = push,
				slide = slab.slide,
				land = land,
				floor = floor,
				hop = 0.28 * math.abs(push.Y - GRAVITY * land),
				axis = rng:NextUnitVector(),
				spin = rng:NextNumber(2, 9),
			})
			p.CFrame, p.Parent = rest, folder
			table.insert(parts, p)
			table.insert(places, rest)
		end
		for i = 1, MARKS do -- lines of light laid close over the body
			local a, b, c = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
			local side = i % 4 == 0 and 1 or -1 -- most of them where the caster came from
			local middle = Vector3.new(rng:NextNumber(-0.3, 0.3), rng:NextNumber(1.3, 4.9), 0.75 * side)
			local turn = rng:NextNumber(-1.1, 1.1)
			local half = Vector3.new(math.cos(turn), math.sin(turn), 0) * rng:NextNumber(1.4, 2.6)
			c.Attachment0, c.Attachment1, c.Texture, c.FaceCamera, c.Enabled = a, b, SOFT, true, false
			c.Color, c.LightEmission, c.LightInfluence, c.Brightness =
				ColorSequence.new(Color3.fromHex("DCE8FF"), Color3.fromHex("6E9CFF")), 1, 0, 2.6
			a.Parent, b.Parent, c.Parent = anchor, anchor, anchor
			table.insert(figure.marks, {
				a = a,
				b = b,
				beam = c,
				from = middle - half,
				to = middle + half,
				at = i == 1 and o.first or o.start + (o.stop - o.start) * ((i - 1) / MARKS) ^ 0.7 + figure.wait,
			})
		end
		if o.spark then
			local seat = Instance.new("Attachment")
			seat.WorldPosition = (home * CFrame.new(0, 3.4, 0)).Position
			seat.Parent = anchor
			figure.spark = o.spark:Clone()
			figure.spark.Enabled, figure.spark.Parent = false, seat
		end
		figures[n] = figure
	end
	folder.Parent = workspace

	local shown = nil
	local function show(broken) -- the real figures, or the ones in pieces
		if shown ~= broken then
			shown = broken
			for _, f in figures do
				for _, d in f.real do
					d.LocalTransparencyModifier = broken and 1 or 0
				end
				for _, bit in f.bits do
					bit.part.Transparency = broken and 0 or 1
				end
			end
		end
	end
	show(false)

	handle:onStep(function(t)
		if t < o.first or shown == nil then
			return
		end
		show(t < o.back)
		local i = 0
		for _, f in figures do
			-- thrown back by the first cut and caught there; every further cut jerks it
			local jerk = 0
			for _, mark in f.marks do
				local age = t - mark.at
				if age >= 0 and not mark.hit then
					mark.hit = true
					if f.spark then
						f.spark:Emit(mark == f.marks[1] and 14 or 4)
					end
				end
				if age >= 0 then
					jerk += math.exp(-age * 16)
				end
			end
			local lean = 0.20 * (1 - math.exp(-math.max(t - o.first, 0) * 14)) + 0.045 * math.min(jerk, 1.5)
			local body = f.home * CFrame.fromAxisAngle(f.axis, lean)
			local since = t - o.burst - f.wait
			for _, mark in f.marks do
				local age = t - mark.at
				local flare = math.exp(-math.max(age, 0) * 8) + 0.55 * ease(span(t, o.click, o.click + 0.06))
				local gone = span(since, 0.05, 0.34)
				local on = age >= 0 and gone < 1
				mark.beam.Enabled = on
				if on then
					mark.a.WorldPosition = body * mark.from
					mark.b.WorldPosition = body * mark.from:Lerp(mark.to, ease(age / 0.07))
					local width = (0.13 + 0.5 * flare) * (1 - gone)
					mark.beam.Width0, mark.beam.Width1 = width * 0.25, width
				end
			end
			for _, bit in f.bits do
				i += 1
				local cf = body * bit.rest
				if since > 0 then
					local slid = ease(since / 0.3) -- first it only slips along the cut
					local fly = math.max(since - 0.24, 0)
					local at = cf.Position + bit.slide * slid
					local flat = bit.push * Vector3.new(1, 0, 1)
					if fly < bit.land then
						at += flat * fly + Vector3.new(0, bit.push.Y * fly - GRAVITY * fly * fly / 2, 0)
					else -- one low hop, then it slides to a stop
						local after = fly - bit.land
						local hop = 2 * bit.hop / GRAVITY
						at += flat * (bit.land + 0.34 * (1 - math.exp(-after * 3)))
						at = Vector3.new(
							at.X,
							bit.floor + (after < hop and bit.hop * after - GRAVITY * after * after / 2 or 0),
							at.Z
						)
					end
					at = Vector3.new(at.X, math.max(at.Y, bit.floor), at.Z)
					local turn = bit.spin * (math.min(fly, bit.land) + 0.3 * (1 - math.exp(-math.max(fly - bit.land, 0) * 4)))
					cf = CFrame.new(at) * CFrame.fromAxisAngle(bit.axis, turn) * cf.Rotation
				end
				places[i] = cf
			end
		end
		if t < o.back then
			workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
			local fade = ease(span(t, o.back - 0.9, o.back - 0.05))
			if fade > 0 then
				for _, p in parts do
					p.Transparency = fade
				end
			end
		else -- whole again
			local fade = 1 - ease(span(t, o.back, o.length - 0.1))
			for _, f in figures do
				for _, d in f.real do
					d.LocalTransparencyModifier = fade
				end
			end
		end
	end)
	handle:onDone(function()
		for n, f in figures do
			for _, d in f.real do
				d.LocalTransparencyModifier = 0
			end
			found[n]:SetAttribute("Sliced", nil)
		end
		folder:Destroy()
	end)
	return #found
end

return Slice
