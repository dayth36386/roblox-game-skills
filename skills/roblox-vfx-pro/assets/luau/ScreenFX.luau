-- Screen grade, camera shake, FOV punch, impact flash and hitstop for one skill cast.
-- ModuleScript, client only. Everything lives on the camera; only spec.sky touches Lighting.
--
--   local h = Emit.play(VFX.MySkill, cf)
--   ScreenFX.attach(h, {
--       grade  = { {0, 0,0,0,"FFFFFF",0}, {.3, -.28,.35,-.25,"FFE6B8",1.2}, ... },
--       shakes = { {at = .9, power = 1.2, time = .45} },
--       fov    = { {at = .9, kick = 12, time = .35} },
--       hitstops = { {at = .92, hold = .07} },
--       origin = cf.Position,
--       -- optional, for huge effects; every track is { {time, value}, ... }
--       reach = 420, rumble = {...}, view = {...},        -- shake distance, slow shaking, extra FOV
--       sky = { weight = {...}, exposure = -.5, density = .42, haze = 2.4, color = "A9A39B", decay = "6A6058",
--               glow = {...}, glowColor = "E08A48" }, -- glow: how much the blast lights the map
--       caster = true, cine = { weight = {...}, dist = {...}, height = {...}, look = {...} },
--   })
--
-- Time comes from the effect's own clock (handle:onStep). Never add a wall-clock cleanup such as
-- task.delay(10, cleanup): slow motion or a paused capture outlives it and the grade drops out midway.
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")

local ScreenFX = {}
ScreenFX.Reduced = false -- bind to the player's "reduce effects" setting: no shake, no FOV, softer flashes

local stopCurrent -- one cast owns the screen; the newest wins

-- grade key: { time, brightness, contrast, saturation, tint hex, bloom }
local function sampleGrade(keys, t)
	local a = keys[1]
	if t <= a[1] then
		return a[2], a[3], a[4], Color3.fromHex(a[5]), a[6]
	end
	for i = 2, #keys do
		local b = keys[i]
		if t <= b[1] then
			local f = (t - a[1]) / math.max(b[1] - a[1], 1e-4)
			return a[2] + (b[2] - a[2]) * f,
				a[3] + (b[3] - a[3]) * f,
				a[4] + (b[4] - a[4]) * f,
				Color3.fromHex(a[5]):Lerp(Color3.fromHex(b[5]), f),
				a[6] + (b[6] - a[6]) * f
		end
		a = b
	end
	return a[2], a[3], a[4], Color3.fromHex(a[5]), a[6]
end

-- strongest pulse at t, 0..1, falling off quadratically
local function pulse(list, t, field)
	local best = 0
	for _, p in list or {} do
		local age = t - p.at
		if age >= 0 and age < p.time then
			best = math.max(best, p[field] * (1 - age / p.time) ^ 2)
		end
	end
	return best
end

-- value at t from { {time, value}, ... }, eased between keys
local function track(keys, t)
	if not keys then
		return 0
	end
	for i = 2, #keys do
		local a, b = keys[i - 1], keys[i]
		if t <= b[1] then
			local f = math.clamp((t - a[1]) / math.max(b[1] - a[1], 1e-4), 0, 1)
			return a[2] + (b[2] - a[2]) * f * f * (3 - 2 * f)
		end
	end
	return keys[#keys][2]
end

function ScreenFX.attach(handle, spec, camera)
	camera = camera or workspace.CurrentCamera
	if not camera then
		return function() end
	end
	if stopCurrent then
		stopCurrent()
	end

	local grade = Instance.new("ColorCorrectionEffect")
	grade.Name, grade.Parent = "SkillGrade", camera
	local bloom = Instance.new("BloomEffect")
	bloom.Name, bloom.Size, bloom.Threshold, bloom.Intensity, bloom.Parent = "SkillBloom", 20, 1.4, 0, camera

	local falloff = 1 -- casts far away shake less
	if spec.origin then
		falloff = math.clamp(1 - ((camera.CFrame.Position - spec.origin).Magnitude - 30) / (spec.reach or 120), 0, 1)
	end
	local now, done = 0, false
	local baseFov = camera.FieldOfView
	local stepName = "SkillShake_" .. tostring(math.random(1, 1e9))
	local live = RunService:IsRunning() and RunService:IsClient()
	local seed = math.random() * 1000

	-- spec.sky: haze, dimmer daylight and a hidden sun while the skill runs. This client only, put back afterwards.
	local sky, air, sun, base = spec.sky, nil, nil, nil
	if sky then
		air, sun = Lighting:FindFirstChildOfClass("Atmosphere"), Lighting:FindFirstChildOfClass("Sky")
		base = { exposure = Lighting.ExposureCompensation, sun = sun and sun.SunAngularSize }
		base.ambient, base.outdoor = Lighting.Ambient, Lighting.OutdoorAmbient
		for _, k in air and { "Density", "Haze", "Color", "Decay" } or {} do
			base[k] = air[k]
		end
	end
	local function setSky(w, glow)
		if not sky then
			return
		end
		if sky.glow then -- the blast lights the whole place, further than any PointLight reaches
			local c = Color3.fromHex(sky.glowColor)
			Lighting.Ambient, Lighting.OutdoorAmbient = base.ambient:Lerp(c, glow * 0.6), base.outdoor:Lerp(c, glow)
		end
		Lighting.ExposureCompensation = base.exposure + (sky.exposure or 0) * w
		if sun then
			sun.SunAngularSize = base.sun * (1 - w)
		end
		if air then
			air.Density = base.Density + (sky.density - base.Density) * w
			air.Haze = base.Haze + (sky.haze - base.Haze) * w
			air.Color = base.Color:Lerp(Color3.fromHex(sky.color), w)
			air.Decay = base.Decay:Lerp(Color3.fromHex(sky.decay), w)
		end
	end

	local function cleanup()
		if done then
			return
		end
		done = true
		setSky(0, 0)
		if stopCurrent == cleanup then
			stopCurrent = nil
		end
		if live then
			RunService:UnbindFromRenderStep(stepName)
			camera.FieldOfView = baseFov
		end
		grade:Destroy()
		bloom:Destroy()
	end
	stopCurrent = cleanup

	-- spec.cine: for the caster only, the camera drifts to a spot where the whole effect fits
	-- cine.rig = function(t, length, rise) -> position, look; both relative to spec.frame, rise = height of the target. Replaces dist/height/look
	local cine = spec.caster and spec.origin and spec.cine
	local side = spec.origin and (camera.CFrame.Position - spec.origin) * Vector3.new(1, 0, 1)
	side = side and side.Magnitude > 1 and side.Unit or Vector3.zAxis
	local function cineFrame()
		local look, spot
		if cine.rig then
			local at, to = cine.rig(now, spec.length or 150, spec.rise or 0)
			spot, look = spec.frame * at, spec.frame * to
		else
			look = spec.origin + Vector3.new(0, track(cine.look, now), 0)
			spot = spec.origin + side * track(cine.dist, now) + Vector3.new(0, track(cine.height, now), 0)
		end
		local from = camera.CFrame.Position
		local wall = workspace:Raycast(from, spot - from) -- never back the camera through a wall
		if wall then
			spot = wall.Position - (spot - from).Unit * 2
		end
		return CFrame.lookAt(spot, look)
	end

	local stopped = {}
	local function step(t)
		if done then
			return
		end
		now = t
		setSky(sky and track(sky.weight, t) or 0, sky and track(sky.glow, t) or 0)
		if spec.grade then
			local b, c, s, tint, glow = sampleGrade(spec.grade, t)
			if ScreenFX.Reduced then
				b, c, glow = b * 0.4, c * 0.4, glow * 0.4
			end
			grade.Brightness, grade.Contrast, grade.Saturation, grade.TintColor = b, c, s, tint
			bloom.Intensity = glow
		end
		for i, stop in spec.hitstops or {} do
			if live and t >= stop.at and not stopped[i] then
				stopped[i] = true
				handle:setTimeScale(stop.scale or 0.05)
				task.delay(stop.hold, function() -- real seconds on purpose: hitstop is felt, not animated
					if not handle:isDone() then
						handle:setTimeScale(1)
					end
				end)
			end
		end
	end

	step(0)
	handle:onStep(step)
	handle:onDone(cleanup)

	if live then
		-- After the camera script, which rewrites CFrame every frame, so the offset never accumulates.
		RunService:BindToRenderStep(stepName, Enum.RenderPriority.Camera.Value + 1, function()
			if handle:isDone() then
				cleanup()
				return
			end
			if ScreenFX.Reduced then
				return
			end
			local w = cine and track(cine.weight, now) or 0
			if w > 0.001 then
				camera.CFrame = camera.CFrame:Lerp(cineFrame(), w)
			end
			local power = math.max(pulse(spec.shakes, now, "power"), track(spec.rumble, now)) * falloff
			if power > 0.001 then
				local c = os.clock() * 22
				local x, y, z = math.noise(c, seed), math.noise(c, seed + 50), math.noise(c, seed + 99)
				camera.CFrame *= CFrame.new(x * power, math.abs(y) * power * 0.6, 0) * CFrame.Angles(
					0,
					0,
					math.rad(z * power * 3)
				)
			end
			-- spec.view widens the lens for effects too big for the normal camera
			camera.FieldOfView = math.min(baseFov + track(spec.view, now) + pulse(spec.fov, now, "kick") * falloff, 118)
		end)
	end
	return cleanup
end

return ScreenFX
