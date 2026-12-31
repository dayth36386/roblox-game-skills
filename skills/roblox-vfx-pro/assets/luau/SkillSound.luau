-- ModuleScript: ReplicatedStorage.VFX.SkillSound
-- Plays the sounds of a skill on the effect's own clock. Client only. What is played is in the child module Cues.
--
--   SkillSound.attach(handle, skillName, frame, { to = Vector3?, character = Model? })
--   SkillSound.preload(skillName?)   -- waits; call it inside task.spawn
--
-- Everything goes through the SoundGroup SoundService.SkillSound: change its Volume to make all skills louder or softer.
local ContentProvider = game:GetService("ContentProvider")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Cues = require(script:WaitForChild("Cues"))
local LIBRARY, SKILLS = Cues.library, Cues.skills

local SkillSound = {}
local LEVEL = 0.5 -- every file is brought to this peak first, so Volume in a cue means the same for all of them
local NEAR, FAR = 130, 620 -- full volume up to NEAR studs from the camera, silent at FAR: the camera moves a lot during a skill
local LATE = 0.25 -- a hit that could not start within this time is dropped: a late bang is worse than none

local function group()
	local g = SoundService:FindFirstChild("SkillSound")
	if not g then
		g = Instance.new("SoundGroup")
		g.Name = "SkillSound"
		g.Parent = SoundService
	end
	return g
end

local function volume(cue)
	return (cue[3] or 1) * LEVEL / LIBRARY[cue[2]].peak
end

local function make(cue)
	local file = LIBRARY[cue[2]]
	local s = Instance.new("Sound")
	s.Name = cue[2]
	s.SoundId = "rbxassetid://" .. file.id
	s.Volume = volume(cue)
	s.PlaybackSpeed = cue[4] or 1
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance, s.RollOffMaxDistance = NEAR, FAR
	s.Looped = cue.stop ~= nil
	s.SoundGroup = group()
	return s
end

-- { when to press play, second in the file to start from }. With `peak = true` the cue's time is when the file is loudest, not when it starts.
local function start(cue)
	local file = LIBRARY[cue[2]]
	local from = cue.from or file.from or 0
	if cue.peak then
		local at = cue[1] - (file.top - from) / (cue[4] or 1)
		if at < 0 then -- the skill is shorter than the build-up: come in later in the file
			from -= at * (cue[4] or 1)
			at = 0
		end
		return at, from
	end
	return cue[1], from
end
SkillSound.start = start

-- A Sound made at the moment of casting needs about half a second before it can play, even when its file is already in memory.
-- So every skill keeps one finished set waiting; a second caster of the same skill at the same time gets a fresh one.
local shelf, ready = nil, {}
local function newSet(name)
	local set = {}
	for i, cue in SKILLS[name] do
		set[i] = make(cue)
		set[i].Parent = shelf
	end
	return set
end

function SkillSound.preload(name)
	if not shelf then
		shelf = Instance.new("Folder")
		shelf.Name = "SkillSoundShelf"
		shelf.Parent = SoundService
	end
	local list = {}
	for skill in SKILLS do
		if (name == nil or name == skill) and not ready[skill] then
			ready[skill] = newSet(skill)
			table.move(ready[skill], 1, #ready[skill], #list + 1, list)
		end
	end
	ContentProvider:PreloadAsync(list)
end

function SkillSound.attach(handle, name, frame, cast)
	local cues = SKILLS[name]
	if not cues then
		return
	end
	cast = cast or {}
	local folder = Instance.new("Folder")
	folder.Name = "SkillSound"
	local root = cast.character and cast.character:FindFirstChild("HumanoidRootPart")
	local spots = {}
	local function spot(id, position)
		local p = Instance.new("Part")
		p.Name, p.Size, p.Transparency = id, Vector3.one, 1
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
		p.Position = position
		p.Parent = folder
		spots[id] = p
	end
	spot("self", root and root.Position or frame.Position)
	spot("goal", cast.to or frame.Position)

	local waiting, playing = {}, {}
	local set = ready[name] or newSet(name)
	ready[name] = nil
	for i, cue in cues do
		local at, from = start(cue)
		local s = set[i]
		s.Parent = spots[cue.on or "goal"]
		table.insert(waiting, { at = at, from = from, cue = cue, sound = s, full = volume(cue) })
	end
	folder.Parent = workspace

	local function fade(s, time)
		TweenService:Create(s, TweenInfo.new(time, Enum.EasingStyle.Linear), { Volume = 0 }):Play()
		task.delay(time + 0.05, s.Stop, s)
	end

	handle:onStep(function(t)
		if root and root.Parent then
			spots.self.Position = root.Position
		end
		for i = #waiting, 1, -1 do
			local x = waiting[i]
			local late, cue = t - x.at, x.cue
			if late < 0 then
				continue
			end
			local over = (cue.stop and t >= cue.stop) or (not cue.stop and not cue.peak and late > LATE)
			if x.sound.IsLoaded and not over then
				table.remove(waiting, i)
				x.sound.TimePosition = x.from + late * x.sound.PlaybackSpeed -- a long frame, or a build-up that arrived late, stays in step
				if cue.rise then
					x.sound.Volume = 0
					TweenService:Create(x.sound, TweenInfo.new(cue.rise, Enum.EasingStyle.Quad), { Volume = x.full }):Play()
				end
				x.sound:Play()
				if cue.stop or cue.cut then
					table.insert(playing, x)
				end
			elseif over or late > 3 then
				table.remove(waiting, i)
			end
		end
		for i = #playing, 1, -1 do
			local cue = playing[i].cue
			if t >= (cue.stop or cue.cut) then
				fade(playing[i].sound, cue.fade or 0.3)
				table.remove(playing, i)
			end
		end
	end)
	handle:onDone(function()
		for _, s in folder:GetDescendants() do
			if s:IsA("Sound") then
				TweenService:Create(s, TweenInfo.new(0.8, Enum.EasingStyle.Linear), { Volume = 0 }):Play()
			end
		end
		task.delay(0.9, function()
			if ready[name] or not shelf then -- another set is already waiting
				for _, s in set do
					s:Destroy()
				end
			else
				for i, s in set do
					s:Stop()
					s.Volume, s.Parent = volume(cues[i]), shelf
				end
				ready[name] = set
			end
			folder:Destroy()
		end)
	end)
	return folder
end

return SkillSound
