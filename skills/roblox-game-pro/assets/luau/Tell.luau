--!strict
-- Sends a player's own state, but of it only what has changed. A full bag is ten kilobytes and more; sent whole with every blow it was
-- the largest thing on the wire. At most eight times a second, and only when something was marked.
--
--	server: local told = Tell.new()   told:mark(player)   after every change of data
--	        told:run(function(player) return sessions[player] and sessions[player].data end, remoteEvent)
--	client: state = Tell.merge(state, new, gone)
local Tell = {}
Tell.__index = Tell

local function same(a: any, b: any): boolean
	if a == b then return true end
	if type(a) ~= "table" or type(b) ~= "table" then return false end
	for k, v in a do if not same(v, b[k]) then return false end end
	for k in b do if a[k] == nil then return false end end
	return true
end
local function copy(v: any): any
	if type(v) ~= "table" then return v end
	local o = {}
	for k, q in v do o[k] = copy(q) end
	return o
end

function Tell.new() return setmetatable({ told = {}, dirty = {} }, Tell) :: any end
function Tell.mark(self: any, who: any) self.dirty[who] = true end
function Tell.forget(self: any, who: any) self.told[who], self.dirty[who] = nil, nil end -- on leaving; and when a client asks for everything anew

-- what this one does not know yet: changed keys, names of keys that are gone. nil when there is nothing to say
function Tell.news(self: any, who: any, data: any): ({ [string]: any }?, { string }?)
	local told = self.told[who]
	if not told then
		self.told[who] = copy(data)
		return data, nil
	end
	local new, gone, any = {}, nil :: { string }?, false
	for k, v in data do if not same(v, told[k]) then new[k], told[k], any = v, copy(v), true end end
	for k in table.clone(told) do
		if data[k] == nil then
			gone = gone or {}
			table.insert(gone :: any, k)
			told[k], any = nil, true
		end
	end
	if not any then return nil, nil end
	return new, gone
end
function Tell.merge(state: any?, new: any, gone: { string }?): any
	local s = state or {}
	for k, v in new do s[k] = v end
	for _, k in gone or {} do s[k] = nil end
	return s
end
function Tell.run(self: any, of: (any) -> any?, remote: RemoteEvent)
	game:GetService("Players").PlayerRemoving:Connect(function(p) self:forget(p) end)
	return task.spawn(function()
		while task.wait(.125) do
			for who in table.clone(self.dirty) do
				local data = of(who)
				if not data then continue end
				self.dirty[who] = nil
				local new, gone = self:news(who, data)
				if new then remote:FireClient(who, new, gone) end
			end
		end
	end)
end
return Tell
