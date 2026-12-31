--!strict
-- The one door for what players ask of the server. A changed client can send anything, at any speed, in any state: so every request goes
-- through a table of handlers, a purse of requests, and checks that turn what came in into a safe value or nil.
--
--	Gate.open(remoteFunction, {
--		buy = function(player, id, n)
--			local count = Gate.whole(n, 1, 99)
--			local item = Gate.key(id, Shop.items)
--			if not count or not item or not Gate.near(player, SHOP, 14) then return { ok = false } end
--			...the price comes from the server's own table, never from the request
--		end,
--	})
--
-- open() expects the name of the request first: remote:FireServer("buy", id, n). An old remote of a game that is running already, such as
-- Buy:FireServer(id, price, n), keeps its own OnServerEvent and asks Gate.may, Gate.key and Gate.whole itself.
local Players = game:GetService("Players")
local Gate = {}
local RATE, FULL = 30, 40 -- so many requests a second, and so many at once
local purse: { [Player]: { n: number, at: number } } = {}
Players.PlayerRemoving:Connect(function(p) purse[p] = nil end)

function Gate.may(player: Player, cost: number?): boolean
	local now, k = os.clock(), cost or 1
	local q = purse[player]
	if not q then q = { n = FULL, at = now } purse[player] = q end
	q.n = math.min(FULL, q.n + (now - q.at) * RATE)
	q.at = now
	if q.n < k then return false end
	q.n -= k
	return true
end

-- a whole number between two others, or nil. NaN is not equal to itself and slips through every "<", so it is asked first
function Gate.whole(v: any, lo: number, hi: number): number?
	if type(v) ~= "number" or v ~= v then return nil end
	v = math.floor(v)
	return if v >= lo and v <= hi then v else nil
end
function Gate.number(v: any, lo: number, hi: number): number? return if type(v) == "number" and v == v and v >= lo and v <= hi then v else nil end
function Gate.text(v: any, most: number): string? return if type(v) == "string" and #v <= most and utf8.len(v) ~= nil then v else nil end
-- the row of this name in a table of the server: an unknown name is nil, never an error
function Gate.key(v: any, of: { [any]: any }): any? return if type(v) == "string" or type(v) == "number" and v == v then of[v] else nil end
function Gate.spot(v: any, far: number?): Vector3? -- a place in the world without NaN or infinity
	if typeof(v) ~= "Vector3" or v ~= v or v.Magnitude > (far or 1e5) then return nil end
	return v
end
-- distance is measured from the body as the server knows it, never from a place the client sends
function Gate.near(player: Player, spot: Vector3, r: number): boolean
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return root ~= nil and (root.Position - spot).Magnitude <= r
end

function Gate.open(remote: RemoteEvent | RemoteFunction, doors: { [string]: (Player, ...any) -> ...any })
	local function on(player: Player, what: any, ...: any): any
		local f = type(what) == "string" and doors[what]
		if not f or not Gate.may(player) then return nil end
		return f(player, ...)
	end
	if remote:IsA("RemoteEvent") then remote.OnServerEvent:Connect(on) else (remote :: RemoteFunction).OnServerInvoke = on end
end
return Gate
