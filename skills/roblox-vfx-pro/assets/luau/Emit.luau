-- ModuleScript: ReplicatedStorage.VFX.Emit
-- Plays an effect template: clones it, fires every layer on one clock, cleans up after itself. No other tool or plugin needed.
--
--   local h = Emit.play(VFX.MySkill, cframe)              -- options: { parent = Instance, stopAt = seconds }
--   h:onStep(function(t, dt) end)   h:onDone(function() end)
--   h:setTimeScale(0.1)  h:getTime()  h:isDone()  h:stop()  h:freeze()  h:add(instance)
--   for _, model in h do ... end                          -- the clones
--
-- Attributes the player reads (seconds):
--   ParticleEmitter  EmitDelay, EmitCount (a burst) and/or EmitDuration (a stream at the emitter's Rate)
--   Beam, Trail      EmitDelay, EmitDuration
--   Light            EmitDelay, EmitDuration (fades out by itself)
--   Folder or Model with parts named Start and End: EmitDelay, Duration, Easing, EasingDirection, Spin (degrees, about Y)
--   the template     Length (optional): keeps the effect alive at least this long, for code-driven parts
-- stopAt freezes the effect at that moment, to take a picture of it: works in edit mode too.
local ContentProvider = game:GetService("ContentProvider")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Emit = {}
local MAX_BURST = 500 -- ParticleEmitter:Emit ignores anything above this

local Handle = {}
Handle.__index = Handle
Handle.__iter = function(self)
	return next, self._models
end

local function isPair(d)
	return (d:IsA("Folder") or d:IsA("Model")) and d:FindFirstChild("Start") ~= nil and d:FindFirstChild("End") ~= nil
end

local function num(d, name)
	return d:GetAttribute(name) or 0
end

-- when the last visible trace of this layer is gone
local function finish(d)
	if d:IsA("ParticleEmitter") then
		return num(d, "EmitDelay") + num(d, "EmitDuration") + d.Lifetime.Max
	elseif d:IsA("Trail") then
		return num(d, "EmitDelay") + num(d, "EmitDuration") + d.Lifetime
	elseif d:IsA("Beam") or d:IsA("Light") then
		return num(d, "EmitDelay") + num(d, "EmitDuration")
	elseif isPair(d) then
		return num(d, "EmitDelay") + num(d, "Duration")
	end
	return 0
end

local function timed(d)
	return d:GetAttribute("EmitDelay") ~= nil
		and (d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") or d:IsA("Light") or isPair(d))
end

function Emit.duration(template)
	local last = num(template, "Length")
	for _, d in template:GetDescendants() do
		if timed(d) then
			last = math.max(last, finish(d))
		end
	end
	return last
end

-- list of mistakes that would make a layer invisible; empty means fine
function Emit.check(template)
	local out = {}
	local function bad(d, why)
		table.insert(out, d:GetFullName() .. ": " .. why)
	end
	if template:IsA("Model") and not template.PrimaryPart then
		bad(template, "no PrimaryPart, so it cannot be placed")
	end
	for _, d in template:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			local count, stream = d:GetAttribute("EmitCount"), d:GetAttribute("EmitDuration")
			if d:GetAttribute("EmitDelay") == nil then
				continue -- driven by code
			elseif not count and not stream then
				bad(d, "has neither EmitCount nor EmitDuration")
			elseif count and count > MAX_BURST then
				bad(d, "EmitCount is above " .. MAX_BURST)
			elseif stream and d.Rate <= 0 then
				bad(d, "is a stream with Rate 0")
			end
			if d.Texture == "" or d.Texture == "rbxassetid://0" then
				bad(d, "has no texture")
			end
			if d.Orientation == Enum.ParticleOrientation.VelocityPerpendicular and d.Speed.Max == 0 then
				bad(d, "is VelocityPerpendicular with Speed 0, so it has no direction to lie across")
			end
		elseif d:IsA("Beam") and d:GetAttribute("EmitDelay") ~= nil then
			if not (d.Attachment0 and d.Attachment1) then
				bad(d, "is missing an attachment")
			elseif not d:GetAttribute("EmitDuration") then
				bad(d, "has no EmitDuration")
			end
		elseif isPair(d) and not (num(d, "Duration") > 0) then
			bad(d, "has no Duration")
		end
	end
	return out
end

-- waits until the images are in memory; call it inside task.spawn
function Emit.preload(template)
	ContentProvider:PreloadAsync({ template })
end

function Handle:getTime()
	return self._t
end
function Handle:isDone()
	return self._done
end
function Handle:onStep(fn)
	table.insert(self._steps, fn)
end
function Handle:onDone(fn)
	if self._done then
		task.spawn(fn)
	else
		table.insert(self._ends, fn)
	end
end
function Handle:setTimeScale(scale)
	self._scale = scale
	for _, e in self._emitters do
		e.TimeScale = math.clamp(scale, 0, 1)
	end
end
function Handle:freeze()
	self:setTimeScale(0)
end
-- anything given here is destroyed with the effect; its emitters follow the effect's clock
function Handle:add(instance)
	table.insert(self._extra, instance)
	for _, d in instance:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			table.insert(self._emitters, d)
			d.TimeScale = math.clamp(self._scale, 0, 1)
		end
	end
	return instance
end
function Handle:stop()
	if self._done then
		return
	end
	self._done = true
	self._link:Disconnect()
	for _, fn in self._ends do
		task.spawn(fn)
	end
	for _, list in { self._models, self._extra } do
		for _, i in list do
			i:Destroy()
		end
	end
end

-- one job per layer: called every frame with the time since its start, returns true when it is over
local function job(d)
	if d:IsA("ParticleEmitter") then
		local count, stream = d:GetAttribute("EmitCount"), d:GetAttribute("EmitDuration")
		local fired = false
		return function(age)
			if not fired then
				fired = true
				if count then
					d:Emit(math.min(count, MAX_BURST))
				end
				d.Enabled = stream ~= nil
			end
			if age >= (stream or 0) then
				d.Enabled = false
				return true
			end
		end
	elseif d:IsA("Light") then
		local full, length = d.Brightness, math.max(num(d, "EmitDuration"), 1e-3)
		return function(age)
			d.Enabled = age < length
			d.Brightness = full * math.max(0, 1 - age / length)
			return age >= length
		end
	elseif isPair(d) then
		local a, b = d.Start, d.End
		local length, spin = math.max(num(d, "Duration"), 1e-3), math.rad(num(d, "Spin"))
		local style = Enum.EasingStyle[d:GetAttribute("Easing") or "Quad"]
		local way = Enum.EasingDirection[d:GetAttribute("EasingDirection") or "Out"]
		local from = { cf = a.CFrame, size = a.Size, alpha = a.Transparency, color = a.Color }
		local to = { cf = b.CFrame, size = b.Size, alpha = b.Transparency, color = b.Color }
		a.Transparency = 1
		b:Destroy()
		return function(age)
			local x = math.clamp(age / length, 0, 1)
			local k = TweenService:GetValue(x, style, way)
			a.CFrame = from.cf:Lerp(to.cf, k) * CFrame.Angles(0, spin * x, 0)
			a.Size = from.size:Lerp(to.size, k)
			a.Color = from.color:Lerp(to.color, math.clamp(k, 0, 1))
			a.Transparency = x >= 1 and 1 or from.alpha + (to.alpha - from.alpha) * k
			return x >= 1
		end
	end
	local length = num(d, "EmitDuration") -- Beam, Trail
	return function(age)
		d.Enabled = age < length
		return age >= length
	end
end

function Emit.play(template, cframe, options)
	options = options or {}
	local model = template:Clone()
	local self = setmetatable({
		_t = 0,
		_scale = 1,
		_done = false,
		_steps = {},
		_ends = {},
		_emitters = {},
		_models = { model },
		_extra = {},
	}, Handle)
	if model:IsA("Model") then
		model:PivotTo(cframe)
	end
	local jobs = {}
	for _, d in model:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			table.insert(self._emitters, d)
		end
		if timed(d) then
			table.insert(jobs, { at = num(d, "EmitDelay"), run = job(d) })
		end
	end
	table.sort(jobs, function(a, b)
		return a.at < b.at
	end)
	model.Parent = options.parent or workspace
	local length = Emit.duration(template)

	-- drawn frames on a client, so motion is as smooth as the screen; Heartbeat in edit mode, where nothing else runs
	local beat = RunService:IsRunning() and RunService:IsClient() and RunService.PreRender or RunService.Heartbeat
	self._link = beat:Connect(function(dt)
		if not model.Parent then
			self:stop()
			return
		end
		dt *= self._scale
		if options.stopAt and self._t + dt >= options.stopAt and self._scale > 0 then
			dt = options.stopAt - self._t
			task.defer(self.freeze, self)
		end
		self._t += dt
		local t = self._t
		local i = 1
		while jobs[i] and jobs[i].at <= t do
			if jobs[i].run(t - jobs[i].at) then
				table.remove(jobs, i)
			else
				i += 1
			end
		end
		for _, fn in self._steps do
			fn(t, dt)
		end
		if t >= length and not options.stopAt then
			self:stop()
		end
	end)
	return self
end

return Emit
