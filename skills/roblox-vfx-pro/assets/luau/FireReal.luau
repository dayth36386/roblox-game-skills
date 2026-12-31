-- ModuleScript: ReplicatedStorage.VFX.FireReal (client only)
-- What makes fire look real is mostly not the fire: it is the light it throws, the smoke it turns into and the ground that cools afterwards.
-- FireRealBuild puts the smoke, the glow on the floor and the cooling colours into the template; this module does what needs the clock:
--   * the biggest fires on the ground each carry their own small, restless light, so the floor stays lit while anything burns
--   * one main light throws real shadows (left out on phones)
--   * the burnt track cools from white through orange and dark red to black
--
--   FireReal.attach(handle, { fires = {{ at = Vector3, size = n, on = t, off = t }}, key = PointLight?, track = Beam?, hit = t, stop = t, cold = t })
local FireReal = {}

local HEAT = { { 0, "FFFFFF" }, { 0.4, "FFDCAC" }, { 0.6, "FF9A50" }, { 0.8, "C04018" }, { 0.92, "54180C" }, { 1, "1C0A08" } }
for _, h in HEAT do
	h[2] = Color3.fromHex(h[2])
end
function FireReal.heat(k) -- 0 = just burnt, 1 = cold
	for i = 2, #HEAT do
		local a, b = HEAT[i - 1], HEAT[i]
		if k <= b[1] then
			return a[2]:Lerp(b[2], math.clamp((k - a[1]) / (b[1] - a[1]), 0, 1))
		end
	end
	return HEAT[#HEAT][2]
end

local function ease(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- a burnt track may not end in a straight edge
function FireReal.soft(clear)
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.08, clear),
		NumberSequenceKeypoint.new(0.72, clear),
		NumberSequenceKeypoint.new(1, 1),
	})
end

function FireReal.attach(handle, o)
	local quality = script.Parent:FindFirstChild("SkillQuality")
	quality = quality and require(quality)
	local phone = quality and quality.light()
	if o.key and not phone then
		o.key.Shadows = true
	end

	-- the biggest fires that are far enough from each other get a light
	local want = quality and quality.count(o.lamps or 6, 2) or o.lamps or 6
	local list = table.clone(o.fires)
	table.sort(list, function(a, b)
		return a.size > b.size
	end)
	local folder = Instance.new("Part")
	folder.Name, folder.Anchored, folder.Transparency, folder.Size, folder.CFrame = "FireLight", true, 1, Vector3.one, CFrame.identity
	folder.CanCollide, folder.CanTouch, folder.CanQuery, folder.CastShadow = false, false, false, false
	local lamps = {}
	for _, f in list do
		local near = false
		for _, l in lamps do
			near = near or (l.f.at - f.at).Magnitude < (o.apart or 17)
		end
		if not near and #lamps < want then
			local a, l = Instance.new("Attachment"), Instance.new("PointLight")
			l.Shadows, l.Range, l.Brightness = false, 20 + f.size * 1.6, 0
			a.Parent, l.Parent = folder, a
			table.insert(lamps, { f = f, at = a, light = l, seed = #lamps * 7.3 })
		end
	end
	folder.Parent = workspace

	local warm, red = Color3.fromHex("FFA04A"), Color3.fromHex("FF641E")
	local function step(t)
		for _, l in lamps do
			local on = ease((t - l.f.on) / 0.5) * (1 - ease((t - l.f.off + 0.3) / 1.3))
			local gust = math.noise(t * 6.5, l.seed) + 0.6 * math.noise(t * 17, l.seed + 3)
			l.light.Brightness = on * (o.glow or 1.7) * (0.85 + 0.55 * gust)
			l.light.Color = warm:Lerp(red, ease((t - o.stop) / (o.cold - o.stop)))
			l.at.WorldPosition = l.f.at + Vector3.new(gust * 0.7, 1.6 + gust * 0.5, 0.7 * math.noise(t * 5, l.seed + 9))
		end
		if o.track then
			o.track.Color = ColorSequence.new(FireReal.heat(0.9 * ease((t - o.stop + 0.8) / (o.cold - o.stop + 0.8))))
		end
	end
	step(0)
	handle:onStep(step)
	handle:onDone(function()
		folder:Destroy()
	end)
end

return FireReal
