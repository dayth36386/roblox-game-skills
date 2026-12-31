-- ModuleScript: ReplicatedStorage.VFX.SkillWarm (client). Keeps the pictures of every skill's models at hand.
-- A picture nobody looks at for a while is thrown out of the graphics memory, and coming back takes a second or two: the next skill then
-- starts with plain grey shapes. So one tiny, nearly invisible model per picture stays in front of the camera all the time.
--
--   SkillWarm.start()          -- once, after joining; waits, so call it inside task.spawn
--   SkillWarm.cast("SkySword") -- a skill begins: its pictures are shown larger for a moment, so the sharp versions come first
--   SkillWarm.has(kit)         -- true once every picture of that kit has really arrived
local ContentProvider = game:GetService("ContentProvider")
local Warm = {}
local OK = Enum.AssetFetchStatus.Success
local keep, parts, places = {}, {}, {} -- keep: { part, owner, unit = size with the longest side 1, big = until when }

local function pictures(kit) -- picture -> the model that wears it
	local found, any = {}, nil
	for _, d in kit:GetDescendants() do
		if d:IsA("MeshPart") then
			any = any or d
			if d.TextureID ~= "" then
				found[d.TextureID] = found[d.TextureID] or d
			end
		end
	end
	for _, d in kit:GetDescendants() do
		if d:IsA("StringValue") and d.Value:sub(1, 8) == "rbxasset" and any then
			found[d.Value] = found[d.Value] or any
		end
	end
	return found
end

function Warm.has(kit)
	for id in pictures(kit) do
		if ContentProvider:GetAssetFetchStatus(id) ~= OK then
			return false
		end
	end
	return true
end

function Warm.start()
	if Warm.on then
		return
	end
	Warm.on = true
	local folder = Instance.new("Folder")
	folder.Name = "SkillWarm"
	local ids = {}
	for _, module in script.Parent:GetChildren() do
		local kit = module:FindFirstChild("Kit")
		for id, source in kit and pictures(kit) or {} do
			local p = source:Clone()
			p:ClearAllChildren()
			p.Name, p.TextureID, p.Transparency = "Warm", id, 0.985
			p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
			local unit = p.Size / math.max(p.Size.X, p.Size.Y, p.Size.Z)
			p.Size, p.Parent = (unit * 0.04):Max(Vector3.one * 0.001), folder
			table.insert(keep, { part = p, owner = module.Name, unit = unit, big = 0 })
			table.insert(parts, p)
			table.insert(places, CFrame.identity)
			table.insert(ids, id)
		end
	end
	folder.Parent = workspace
	game:GetService("RunService").RenderStepped:Connect(function()
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local now, eye = os.clock(), camera.CFrame
		for i, k in keep do
			local big = now < k.big
			if big ~= k.shown then
				k.shown = big
				k.part.Size = big and k.unit * 9 or (k.unit * 0.04):Max(Vector3.one * 0.001)
			end
			local x, y = (i % 7 - 3), (i // 7 % 7 - 3)
			places[i] = eye * (big and CFrame.new(x * 11, y * 6, -90) or CFrame.new(x * 0.06, y * 0.06, -4)) * CFrame.Angles(1.2, 0, 0)
		end
		workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
	end)
	Warm.boost(3)
	for _ = 1, 12 do -- the first try often fails; ask again until everything is here
		local missing = {}
		for _, id in ids do
			if ContentProvider:GetAssetFetchStatus(id) ~= OK then
				table.insert(missing, id)
			end
		end
		if #missing == 0 then
			break
		end
		pcall(ContentProvider.PreloadAsync, ContentProvider, missing)
		task.wait(1)
	end
	Warm.boost(3)
end

function Warm.boost(seconds, owner)
	for _, k in keep do
		if not owner or k.owner == owner then
			k.big = os.clock() + seconds
		end
	end
end

function Warm.cast(owner)
	Warm.boost(1.6, owner)
end

return Warm
