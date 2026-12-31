local DataStoreService = game:GetService("DataStoreService")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local store = DataStoreService:GetDataStore("PlayerData")
local data = {}

Players.PlayerAdded:Connect(function(player)
	local ok, saved = pcall(function() return store:GetAsync(player.UserId) end)
	data[player] = ok and saved or { gold = 0, potions = 0, bag = {} }
end)

Players.PlayerRemoving:Connect(function(player)
	pcall(function() store:SetAsync(player.UserId, data[player]) end)
	data[player] = nil
end)

MarketplaceService.ProcessReceipt = function(info)
	local player = Players:GetPlayerByUserId(info.PlayerId)
	if player then
		if info.ProductId == 111222333 then
			data[player].potions += 5
		end
	end
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

game.ReplicatedStorage.Buy.OnServerEvent:Connect(function(player, item, price, amount)
	if data[player].gold >= price * amount then
		data[player].gold -= price * amount
		data[player].bag[item] = (data[player].bag[item] or 0) + amount
	end
end)
