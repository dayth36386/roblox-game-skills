-- LocalScript: StarterPlayerScripts. Plays any skill the server confirms.
local RS = game:GetService("ReplicatedStorage")

local vfx = RS:WaitForChild("VFX")
local Emit = require(vfx:WaitForChild("Emit"))
local ScreenFX = require(vfx:WaitForChild("ScreenFX"))
local quality = vfx:FindFirstChild("SkillQuality") -- optional: lighter effects on phones, before anything is preloaded
if quality then
	quality = require(quality)
	quality.start()
	task.spawn(quality.button)
end
local sounds = vfx:FindFirstChild("SkillSound") -- optional
local SkillSound = sounds and require(sounds)
local skills = RS:WaitForChild("Skills")
local config = require(skills:WaitForChild("SkillConfig"))
local remote = skills:WaitForChild("SkillCast")

-- In the first moment after joining every download fails. A picture is asked for again later, a mesh skin (SurfaceAppearance) is not:
-- it stays blank for the whole session. So nothing is preloaded before one picture has really arrived.
local awake = false
task.spawn(function()
	local probe, start = Instance.new("ImageLabel"), os.clock()
	for _, skill in config do
		local e = vfx:WaitForChild(skill.Effect):FindFirstChildWhichIsA("ParticleEmitter", true)
		if e and e.Texture ~= "" then
			probe.Image = e.Texture
			break
		end
	end
	repeat
		game:GetService("ContentProvider"):PreloadAsync({ probe }, function(_, status)
			awake = status == Enum.AssetFetchStatus.Success
		end)
		if not awake then
			task.wait(0.2)
		end
	until awake or os.clock() - start > 12
	awake = true
end)
local function waitAwake()
	while not awake do
		task.wait()
	end
end

local warm = vfx:FindFirstChild("SkillWarm") -- optional: keeps the pictures of the models in memory between casts
if warm then
	warm = require(warm)
	task.spawn(function()
		waitAwake()
		warm.start()
	end)
end
if SkillSound then
	task.spawn(function()
		waitAwake()
		SkillSound.preload()
	end)
end
for _, skill in config do
	-- preload can wait up to 10 s, so it must not hold up the connection below
	task.spawn(function()
		local player = skill.Player and require(vfx:WaitForChild(skill.Player)) or Emit -- Player: name of another player module
		waitAwake()
		player.preload(vfx:WaitForChild(skill.Effect))
	end)
	task.spawn(function() -- beside the template, not after it: the mesh skins are the slowest to arrive
		local extra = skill.Extra and require(vfx:WaitForChild(skill.Extra))
		if extra and extra.preload then
			waitAwake()
			extra.preload()
		end
	end)
end

local figures = vfx:FindFirstChild("DummyHit") -- optional: practice figures react to skills that do not handle them themselves
local running = {} -- [caster] = handle
remote.OnClientEvent:Connect(function(skillName, frame, caster, to, finish)
	local skill = config[skillName]
	if not skill then
		return
	end
	-- What is left of the caster's last skill goes first. Two at once fight over the sky, the camera, the figures and the caster's pose,
	-- and the new one comes out with pieces missing.
	if caster and running[caster] then
		running[caster]:stop()
	end
	if warm and skill.Extra then
		warm.cast(skill.Extra)
	end
	local handle = (skill.Player and require(vfx[skill.Player]) or Emit).play(vfx[skill.Effect], frame)
	if skill.Extra then -- module in VFX with attach(handle, frame), e.g. EpicDebris
		require(vfx[skill.Extra]).attach(
			handle,
			frame,
			skill.ExtraOptions,
			{ to = to, character = caster and caster.Character, finish = finish }
		)
	end
	if caster then
		running[caster] = handle
		handle:onDone(function()
			if running[caster] == handle then
				running[caster] = nil
			end
		end)
	end
	if quality then
		quality.watch(handle)
	end
	if figures then
		require(figures).attach(handle, skillName, frame, to)
	end
	if SkillSound then
		SkillSound.attach(handle, skillName, frame, { to = to, character = caster and caster.Character })
	end
	local camera = workspace.CurrentCamera
	if skill.Screen and camera and (camera.CFrame.Position - frame.Position).Magnitude <= skill.ScreenRange then
		local spec = table.clone(skill.Screen)
		spec.origin, spec.frame = frame.Position, frame
		spec.length = to and (to - frame.Position).Magnitude
		spec.rise = to and frame:PointToObjectSpace(to).Y
		spec.caster = caster == game:GetService("Players").LocalPlayer
		ScreenFX.attach(handle, spec, camera)
	end
end)
