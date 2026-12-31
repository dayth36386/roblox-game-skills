-- Lets players put on / take off the accessories in ReplicatedStorage.TryOnItems.
-- Add another item: drop an Accessory in that folder and set its DisplayName attribute.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local items = ReplicatedStorage:WaitForChild("TryOnItems")
local pairItems = ReplicatedStorage:WaitForChild("TryOnPairs")
local remote = ReplicatedStorage:WaitForChild("TryOnRemote")
local mannequin = workspace:WaitForChild("TryOnMannequin")

local COOLDOWN = 0.2
local state = {} -- [player] = { worn = {[itemName]=true}, saved = {[AccessoryType]={Accessory}}, last = 0 }

-- an item plus its second half (the other shoe), named by the PairName attribute
local function pieces(item)
	local other = item:GetAttribute("PairName")
	return { item, other and pairItems:FindFirstChild(other) or nil }
end

local function publish(player)
	local names = {}
	for name in state[player].worn do
		table.insert(names, name)
	end
	table.sort(names)
	player:SetAttribute("TryOnWorn", table.concat(names, ","))
end

local function remove(player, itemName)
	local data, character = state[player], player.Character
	local item = items:FindFirstChild(itemName)
	data.worn[itemName] = nil
	if not (item and character) then return end
	for _, child in character:GetChildren() do
		if child:IsA("Accessory") and child:GetAttribute("TryOnItem") == itemName then
			child:Destroy()
		end
	end
	-- give back what the avatar was wearing in that slot
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if item:GetAttribute("CoversAll") then
		for _, original in data.saved.All or {} do
			if humanoid then humanoid:AddAccessory(original) end
		end
		data.saved.All = nil
	end
	for _, piece in pieces(item) do
		for _, original in data.saved[piece.AccessoryType] or {} do
			if humanoid then humanoid:AddAccessory(original) end
		end
		data.saved[piece.AccessoryType] = nil
	end
end

local function wear(player, itemName)
	local data, character = state[player], player.Character
	local item = items:FindFirstChild(itemName)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not (item and item:IsA("Accessory") and humanoid and humanoid.Health > 0) then return end

	for otherName in table.clone(data.worn) do
		local other = items:FindFirstChild(otherName)
		if other and (other.AccessoryType == item.AccessoryType or other:GetAttribute("CoversAll")) then
			remove(player, otherName)
		end
	end

	-- a full-body suit (CoversAll): take off everything else first, the avatar's own clothes and hair included
	if item:GetAttribute("CoversAll") then
		for otherName in table.clone(data.worn) do
			remove(player, otherName)
		end
		local saved = {}
		for _, child in character:GetChildren() do
			if child:IsA("Accessory") then
				table.insert(saved, child)
				child.Parent = nil
			end
		end
		data.saved.All = saved
	end

	for _, piece in pieces(item) do
		local saved = {}
		for _, child in character:GetChildren() do
			if child:IsA("Accessory") and child.AccessoryType == piece.AccessoryType then
				table.insert(saved, child)
				child.Parent = nil
			end
		end
		data.saved[piece.AccessoryType] = saved

		local copy = piece:Clone()
		copy:SetAttribute("TryOnItem", itemName)
		humanoid:AddAccessory(copy)
	end
	data.worn[itemName] = true
end

local function toggle(player, itemName)
	local data = state[player]
	if not data or typeof(itemName) ~= "string" or not items:FindFirstChild(itemName) then return end
	if os.clock() - data.last < COOLDOWN then return end
	data.last = os.clock()
	if data.worn[itemName] then remove(player, itemName) else wear(player, itemName) end
	publish(player)
end

local function onAppearance(player)
	local data = state[player]
	if not data then return end
	-- new character after a respawn: put the chosen items back on
	local again = data.worn
	data.worn, data.saved = {}, {}
	for itemName in again do
		wear(player, itemName)
	end
	publish(player)
end

local function onPlayer(player)
	if state[player] then return end
	state[player] = { worn = {}, saved = {}, last = 0 }
	publish(player)
	player.CharacterAppearanceLoaded:Connect(function()
		onAppearance(player)
	end)
end

Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do onPlayer(player) end
Players.PlayerRemoving:Connect(function(player) state[player] = nil end)

remote.OnServerEvent:Connect(toggle)

-- click a piece on the mannequin itself to wear that piece
for _, accessory in mannequin:GetChildren() do
	local itemName = accessory:IsA("Accessory") and accessory:GetAttribute("ItemName")
	local click = itemName and accessory:FindFirstChild("TryOnClick", true)
	if click then
		click.MouseClick:Connect(function(player) toggle(player, itemName) end)
	end
end
