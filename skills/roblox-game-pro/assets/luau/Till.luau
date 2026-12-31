--!strict
-- Hands over what was paid for with Robux. Roblox calls again and again until it hears "granted", also days later and on another server,
-- so every purchase is written into the save by its number, together with the thing itself, and only a written save counts as granted.
--
--	Till.start({
--		saves = saves,                                   Store.luau
--		find = function(player) return session end,      nil while the save is still being read (it waits up to 40 seconds) or could not be read
--		goods = { [123456] = function(player, data) data.potions += 5 end },   product id -> what it gives. Changes data only, does not yield
--	})
--
-- Not before the save: a thing given and not kept is a complaint. Not twice: the number is looked up first.
-- A thing one can only own once needs a substitute in its function: nobody may pay for nothing.
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local Till = {}
local KEEP = 100 -- numbers of old purchases that stay in the save

function Till.receipt(q: any, info: any): Enum.ProductPurchaseDecision
	local LATER = Enum.ProductPurchaseDecision.NotProcessedYet
	local give = q.goods[info.ProductId]
	local player = (q.player or function(id: number) return Players:GetPlayerByUserId(id) end)(info.PlayerId)
	local s = player and q.find(player)
	if not give then warn("a product nobody gives anything for: " .. tostring(info.ProductId)) return LATER end
	-- purchases that wait are told the moment somebody joins, often before the save has been read; "later" may then mean another day
	local waited = 0
	while player and not s and waited < (q.patience or 40) and (typeof(player) ~= "Instance" or player.Parent) do
		waited += (q.wait or task.wait)(.25) or .25
		s = q.find(player)
	end
	if not s then return LATER end
	local data = s.data
	data.receipts = data.receipts or {}
	local seen: { [string]: number }, key = data.receipts, tostring(info.PurchaseId)
	if not seen[key] then
		local good, why = pcall(give, player, data)
		if not good then warn("till: " .. tostring(why)) return LATER end
		seen[key] = os.time()
		local n, oldest = 0, nil :: string?
		for k, t in seen do
			n += 1
			if k ~= key and (not oldest or t < seen[oldest]) then oldest = k end
		end
		if n > KEEP and oldest then seen[oldest] = nil end
	end
	-- the thing stays in the live table when this fails; the number beside it keeps the next call from giving it again
	return if q.saves:save(s) then Enum.ProductPurchaseDecision.PurchaseGranted else LATER
end

function Till.start(q: any) MarketplaceService.ProcessReceipt = function(info) return Till.receipt(q, info) end end
return Till
