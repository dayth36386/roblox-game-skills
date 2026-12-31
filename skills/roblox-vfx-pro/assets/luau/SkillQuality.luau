-- ModuleScript: ReplicatedStorage.VFX.SkillQuality (client only). Lighter versions of every skill for phones and slow computers.
-- What makes a skill slow is not the number of particles but how many big see-through sprites lie on top of each other. So each template is
-- looked at along its own time line, and only where it covers the screen more often than the budget allows are sprites taken away; the ones
-- that stay get a little larger and denser, so the cloud keeps its shape. New skills need no table: it reads the same attributes as Emit.
--
--   Quality.start()            -- once, before anything is preloaded: phone or tablet = Light, else Full
--   Quality.set("Auto" | "Full" | "Medium" | "Light" | "Lowest")      or set the attribute Choice of this module on the client
--   Quality.watch(handle)      -- in Auto: when a skill stutters, the next cast is one step lighter
--   Quality.count(n, least)    -- for code that makes n of something
--   Quality.button()           -- small button for the player
-- It edits the templates in ReplicatedStorage on this client only and keeps the originals, so every step can be undone.
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local vfx = script.Parent

local Quality = { choice = "Auto", level = "Full" }
local ORDER = { "Full", "Medium", "Light", "Lowest" }
-- screens = how often the soft sprites may cover the whole screen at once; small = share of sparks and dust; many = share for Quality.count
local LEVELS = {
	Full = { many = 1 },
	Medium = { screens = 5, small = 0.75, many = 0.75 },
	Light = { screens = 2.6, small = 0.5, many = 0.5 },
	Lowest = { screens = 1.2, small = 0.3, many = 0.34 },
}
-- The attribute Cover of an emitter says which part of the screen one of its sprites really takes at most, seen by the skill's own camera
-- (scripts/measure.py writes it). Without it the size is compared with what a camera sees at the distance of the target:
local SCREEN = 34000 -- square studs
local FILL = 0.55 -- part of a sprite that is really drawn on
local SLOT = 0.25 -- seconds
local saved = {} -- [instance] = { property or @attribute = original }

local function change(d, key, value)
	local old = saved[d] or {}
	saved[d] = old
	if key:sub(1, 1) == "@" then
		old[key] = old[key] or d:GetAttribute(key:sub(2))
		d:SetAttribute(key:sub(2), value)
	else
		old[key] = old[key] or d[key]
		d[key] = value
	end
end
local function restore()
	for d, old in saved do
		for key, value in old do
			if key:sub(1, 1) == "@" then
				d:SetAttribute(key:sub(2), value)
			else
				d[key] = value
			end
		end
	end
	table.clear(saved)
end

local function mean(sequence)
	local sum, keys = 0, sequence.Keypoints
	for i = 2, #keys do
		sum += (keys[i].Value + keys[i - 1].Value) / 2 * (keys[i].Time - keys[i - 1].Time)
	end
	return sum
end
local function map(sequence, fn)
	local keys = {}
	for i, k in sequence.Keypoints do
		keys[i] = NumberSequenceKeypoint.new(k.Time, fn(k.Value), k.Envelope)
	end
	return NumberSequence.new(keys)
end

-- one emitter as the budget sees it
local function read(e)
	local burst, stream, delay = e:GetAttribute("EmitCount"), e:GetAttribute("EmitDuration"), e:GetAttribute("EmitDelay")
	local life = (e.Lifetime.Min + e.Lifetime.Max) / 2
	local size = mean(e.Size)
	local live = (burst or 0) + ((stream or not delay) and e.Rate * math.min(life, stream or life) or 0)
	return {
		e = e,
		burst = burst,
		live = live,
		size = size,
		area = e:GetAttribute("Cover") or math.min(size * size * FILL / SCREEN, 1),
		from = math.floor((delay or 0) / SLOT),
		to = math.ceil(((delay or 0) + (stream or 0) + life) / SLOT),
	}
end

local function thin(x, share)
	local e = x.e
	local n = x.burst and x.burst > 0 and math.max(math.round(x.burst * share), 1)
	local kept = n and n / x.burst or share
	if kept > 0.97 then
		return
	end
	if n then
		change(e, "@EmitCount", n)
	end
	if e.Rate > 0 then
		change(e, "Rate", e.Rate * (x.burst and share or kept))
	end
	if x.size >= 6 or x.area >= 0.012 then -- sparks may simply be fewer; a cloud has to stay a cloud
		local gain = math.min(1 / kept, 2.4)
		change(e, "Size", map(e.Size, function(v)
			return v * math.min(gain ^ 0.3, 1.32)
		end))
		change(e, "Transparency", map(e.Transparency, function(v)
			return math.clamp(v, 0, 1) ^ (1 + (gain - 1) * 0.55)
		end))
	end
end

-- What stands in the scene for seconds (a storm, a wall of smoke) is the picture of the skill and is served first;
-- puffs that last a moment share what is left.
local BODY = 2.5 -- seconds
local function lighten(root, o)
	local groups, fixed = { { list = {}, load = {} }, { list = {}, load = {} } }, {}
	for _, d in root:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			local x = read(d)
			local group
			if x.live >= 2 and (x.area >= 0.012 or x.size >= 10) then
				group = groups[(x.to - x.from) * SLOT >= BODY and 1 or 2]
				table.insert(group.list, x)
			elseif x.live >= 4 then
				thin(x, o.small)
			end
			local sum = group and group.load or fixed
			for i = x.from, x.to do
				sum[i] = (sum[i] or 0) + x.area * math.min(x.live, 400)
			end
		end
	end
	for k, group in groups do
		local taken = {}
		for _, x in group.list do
			local share = 1
			for i = x.from, x.to do
				local room = math.max(o.screens - (fixed[i] or 0), o.screens * 0.5) * (k == 1 and 0.65 or 1)
				share = math.min(share, room / math.max(group.load[i], 0.01))
			end
			share = math.max(share, k == 1 and 0.28 or 0.08)
			thin(x, share)
			for i = x.from, x.to do
				taken[i] = (taken[i] or 0) + x.area * x.live * share
			end
		end
		for i, v in taken do
			fixed[i] = (fixed[i] or 0) + v
		end
	end
end

local listeners = {}
local function apply(level)
	if level == Quality.level and Quality.applied then
		return
	end
	restore()
	Quality.level, Quality.applied = level, true
	script:SetAttribute("Level", level)
	local o = LEVELS[level]
	if o.screens then
		for _, d in vfx:GetChildren() do
			if d:IsA("Model") then
				lighten(d, o)
			else
				local kit = d:FindFirstChild("Kit")
				if kit then
					lighten(kit, o)
				end
			end
		end
	end
	for _, fn in listeners do
		task.spawn(fn)
	end
end

function Quality.count(n, least)
	local lowest = Quality.level == "Lowest" and 0.65 or 1
	return math.max(math.round(n * LEVELS[Quality.level].many), math.min(math.ceil((least or 1) * lowest), n))
end
function Quality.light() -- true on a phone's level: leave out what only adds polish
	return Quality.level == "Light" or Quality.level == "Lowest"
end
function Quality.changed(fn)
	table.insert(listeners, fn)
end

local function guess()
	local phone = UserInputService.PreferredInput == Enum.PreferredInput.Touch
		or UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled and not UserInputService.MouseEnabled
	return phone and "Light" or "Full"
end
function Quality.set(choice)
	Quality.choice = choice
	script:SetAttribute("Choice", choice)
	apply(choice == "Auto" and (Quality.auto or guess()) or choice)
end
function Quality.start()
	if Quality.applied then
		return
	end
	Quality.set(script:GetAttribute("Choice") or Quality.choice)
	-- the attribute works from a settings menu of the game too, and from the Studio command bar, where require makes a second copy
	script:GetAttributeChangedSignal("Choice"):Connect(function()
		local choice = script:GetAttribute("Choice")
		if choice ~= Quality.choice and (choice == "Auto" or LEVELS[choice]) then
			Quality.set(choice)
		end
	end)
end

-- Auto looks at real frame times while a skill runs: 1.2 s in all below 33 fps is too much, and the next cast is one step lighter.
function Quality.watch(handle)
	if Quality.watching then
		return
	end
	Quality.watching = true
	local slow = 0
	local link = RunService.RenderStepped:Connect(function(dt)
		if dt > 1 / 33 and dt < 0.5 then -- longer ones are loading or a window in the background, not the effect
			slow += dt
		end
	end)
	handle:onDone(function()
		link:Disconnect()
		Quality.watching = false
		local i = table.find(ORDER, Quality.level)
		if Quality.choice == "Auto" and slow > 1.2 and i < #ORDER then
			Quality.auto = ORDER[i + 1]
			apply(Quality.auto)
		end
	end)
end

-- three choices, in the corner that phones leave free
function Quality.button()
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.ResetOnSpawn, gui.DisplayOrder = "SkillQuality", false, 5
	local b = Instance.new("TextButton")
	b.Name, b.AnchorPoint, b.Position, b.Size = "Choice", Vector2.new(1, 0), UDim2.new(1, -12, 0, 8), UDim2.fromOffset(150, 44)
	b.BackgroundColor3, b.BackgroundTransparency, b.TextColor3 = Color3.fromHex("10131C"), 0.35, Color3.new(1, 1, 1)
	b.FontFace, b.TextSize = Font.fromEnum(Enum.Font.GothamMedium), 14
	local corner = Instance.new("UICorner")
	corner.CornerRadius, corner.Parent = UDim.new(0, 10), b
	local names = { Full = "เต็ม", Medium = "กลาง", Light = "เบา", Lowest = "เบาสุด" }
	local after = { Auto = "Full", Full = "Light", Light = "Auto" }
	local function show()
		b.Text = Quality.choice == "Auto" and `เอฟเฟกต์: ออโต้ ({names[Quality.level]})` or `เอฟเฟกต์: {names[Quality.level]}`
	end
	b.Activated:Connect(function()
		Quality.set(after[Quality.choice] or "Auto")
		show()
	end)
	Quality.changed(show)
	show()
	b.Parent, gui.Parent = gui, game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
	return gui
end

return Quality
