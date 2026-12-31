--!strict
-- Keeps what a player owns: one save for each player, held by one server at a time, never written over with something older.
--
--	local Store = require(ServerScriptService.Server.Store)
--	local saves = Store.new({ name = "Hunter_v1", fresh = function() return { v = 1, gold = 0, bag = {} } end })
--	saves:join(player.UserId) -> session or nil         nil: it could not be read. Tell the player and let them join again (Kick with a
--	                                                    kind word), or let them play a round that is never saved. Never save a fresh table over it
--	session.data                                        the live table; change it freely
--	saves:save(session) -> boolean                      true only when it is really written down
--	saves:leave(session)                                the last write, and the lock is opened
--	Store.bind(saves)                                   every two minutes, on leaving, and when the server closes
--
-- A game that has players already: keep the name of its data store and tell how its key was made, or everybody starts from nothing:
--	Store.new({ name = "PlayerData", key = function(user) return tostring(user) end, fresh = ... })
-- A save that is not in the form of this module is taken as the player's table itself. adopt = function(saved) return data end when it needs
-- to be changed first. There is no way back to the old scripts afterwards: they would show everybody an empty bag. Then restart all servers after publishing: an old one still writes the old way, without looking at any lock.
--
-- In Studio another store is used (the name with _Studio behind it), so that a playtest never touches the saves of real players; live = true turns that off.
--
-- Why it is made like this (each line was a way to lose or double things):
--  * UpdateAsync with a lock and a session id: a player who hops servers would otherwise be read by the new one before the old one has written.
--  * A failed read is not an empty save. Whoever writes the fresh table over it has deleted a player.
--  * Writes are joined: whoever asks while one is on its way shares the next, so a busy minute does not run into Roblox's limits.
--  * "saved" is told as it is: a trade or a purchase only counts when save() came back true.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")

local Store = {}
Store.__index = Store
export type Session = { user: number, data: any, id: string, writing: boolean, asked: number, wrote: number, kept: boolean, last: boolean, ink: number, inkAt: number }
type Make = { name: string, fresh: () -> any, lock: number?, gap: number?, burst: number?, shelf: any?, wait: ((number) -> ())?, now: (() -> number)?, job: string?, key: ((number) -> string)?, adopt: ((any) -> any)?, live: boolean?, open: (() -> any)? }

local function mend(p: any, fresh: any): any -- an older save gets whatever was added since
	for k, v in fresh do if p[k] == nil then p[k] = v end end
	return p
end

function Store.new(q: Make)
	local self = setmetatable({}, Store) :: any
	self.fresh = q.fresh
	self.key = q.key or function(user: number) return "User_" .. user end
	self.adopt = q.adopt or function(saved: any) return saved end
	self.lock = q.lock or 240 -- seconds after which the lock of a server that died no longer counts; more than the time between two writes
	self.gap, self.burst = q.gap or 6, q.burst or 4 -- a few writes at once, then one every gap seconds for each player
	self.wait, self.now, self.job = q.wait or task.wait, q.now or os.time, q.job or game.JobId
	self.going = {} :: { [number]: number } -- who has left and is still being written down
	self.open = {} :: { [number]: Session }
	self.reading = 0
	self.latest = {} :: { [number]: string } -- the last session that asked for this save on this server
	self.shelf = q.shelf
	self.real = q.shelf ~= nil
	local name = if RunService:IsStudio() and not q.live then q.name .. "_Studio" else q.name
	self.get = q.open or function()
		local d = DataStoreService:GetDataStore(name)
		d:GetAsync("probe")
		return d
	end
	if not self.shelf and not self:reach(if RunService:IsStudio() then 1 else 5) and RunService:IsStudio() and not q.open then
		self.shelf = Store.memory() -- Studio without access: kept until the game stops. A real server tries again with everybody who joins
	end
	return self
end
function Store.reach(self: any, tries: number): boolean
	for i = 1, tries do
		local ok, got = pcall(self.get)
		if ok and got then
			self.shelf, self.real = got, true
			return true
		end
		if i < tries then self.wait(i) end
	end
	return false
end

-- stands in for a data store: for Studio, and for tests/test_store.luau
function Store.memory(): any
	local all: { [string]: any } = {}
	local copy: (any) -> any
	copy = function(v) if type(v) ~= "table" then return v end local o = {} for k, x in v do o[k] = copy(x) end return o end
	return {
		all = all,
		GetAsync = function(_: any, key: string) return copy(all[key]) end,
		UpdateAsync = function(self: any, key: string, f: (any) -> any)
			if self.fail then error("the store does not answer") end
			local new = f(copy(all[key]))
			if new == nil then return nil end
			all[key] = copy(new)
			return copy(new)
		end,
	}
end

local function try(self: any, f: () -> any, times: number): (boolean, any)
	local good, v
	for i = 1, times do
		good, v = pcall(f)
		if good then return true, v end
		if i < times then self.wait(math.min(i * 1.5, 10)) end
	end
	return false, v
end

-- somebody took the save but does not play: it stays as it was and is free at once, or the next server waits for minutes
function Store.free(self: any, user: number, id: string)
	try(self, function()
		return self.shelf:UpdateAsync(self.key(user), function(old: any)
			if type(old) ~= "table" or old.id ~= id or not old.lock then return nil end -- a newer session has it by now
			old.lock = nil
			return old, { user }
		end)
	end, 16)
end
function Store.join(self: any, user: number): Session?
	self.reading += 1
	local good, s = pcall(self.read, self, user)
	self.reading -= 1
	if not good then warn("save: " .. tostring(s)) end
	return if good then s else nil
end
function Store.read(self: any, user: number): Session?
	local id = HttpService:GenerateGUID(false)
	self.latest[user] = id
	-- he left, or left and came back to this very server: a late write of this session would shut out the newer one, which then saves nothing
	local function gone(): boolean return self.latest[user] ~= id or self.closing or self.here ~= nil and not self.here(user) end
	local waited = 0
	while self.going[user] do -- has only just left this very server, and that is still being written
		if waited > 40 or gone() then return nil end
		waited += self.wait(.2) or .2
	end
	if not self.shelf and not self:reach(3) then return nil end
	for turn = 1, 5 do
		if gone() then return nil end
		local busy = false
		local good, got = try(self, function()
			return self.shelf:UpdateAsync(self.key(user), function(old: any)
				if gone() then return nil end
				if old ~= nil and (type(old) ~= "table" or type(old.data) ~= "table" or old.id == nil) then old = { data = self.adopt(old) } end -- from before this module
				old = old or { data = self.fresh() }
				busy = old.lock ~= nil and old.lock.job ~= self.job and self.now() - old.lock.t < self.lock
				if busy then return nil end -- writes nothing
				old.lock = { job = self.job, t = self.now() }
				old.id = id -- from now on only this session may write here
				return old, { user }
			end)
		end, 4)
		if gone() then -- also after an error: the write may have arrived although the answer did not
			self:free(user, id)
			return nil
		end
		if not good then return nil end
		if got and not busy then
			local s: Session = { user = user, data = mend(got.data, self.fresh()), id = id, writing = false, asked = 0, wrote = 0, kept = true, last = false, ink = self.burst, inkAt = os.clock() }
			self.open[user] = s
			return s
		end
		if turn < 5 then self.wait(6) end -- still open on the server the player came from
	end
	return nil
end

local function write(self: any, s: Session, leaving: boolean): boolean
	local good, new = try(self, function()
		return self.shelf:UpdateAsync(self.key(s.user), function(old: any)
			if type(old) == "table" and old.id and old.id ~= s.id then return nil end -- a newer session has begun: what this one still wants to write is old
			return { data = s.data, id = s.id, lock = if leaving then nil else { job = self.job, t = self.now() } }, { s.user }
		end)
	end, if leaving then 16 else 4)
	return good and new ~= nil
end

function Store.save(self: any, s: Session?): boolean
	if not s or not self.shelf then return false end
	s.asked += 1
	local mine = s.asked
	while s.writing do self.wait(.1) end
	if s.wrote < mine then
		s.writing = true
		while not s.last do -- a leaving player waits for nothing
			local t = os.clock()
			s.ink = math.min(self.burst, s.ink + (t - s.inkAt) / self.gap)
			s.inkAt = t
			if s.ink >= 1 then break end
			self.wait(.2)
		end
		s.ink = math.max(0, s.ink - 1)
		local upto = s.asked
		local good, fine = pcall(write, self, s, s.last)
		s.wrote, s.kept, s.writing = upto, good and fine == true, false
	end
	return s.kept
end

function Store.leave(self: any, s: Session?): boolean
	if not s then return false end
	s.last = true
	self.going[s.user] = (self.going[s.user] or 0) + 1
	local kept = self:save(s)
	local n = self.going[s.user] - 1
	self.going[s.user] = if n > 0 then n else nil
	if self.open[s.user] == s then self.open[s.user] = nil end
	return kept
end

-- may this player hand things on to others? Not while the own save is not being written down: what they give away would come back at the next start
function Store.sound(self: any, s: Session?): boolean return s ~= nil and self.shelf ~= nil and s.kept end

function Store.bind(self: any)
	self.here = function(user: number) return game:GetService("Players"):GetPlayerByUserId(user) ~= nil end
	game:GetService("Players").PlayerRemoving:Connect(function(p) self:leave(self.open[p.UserId]) end)
	task.spawn(function()
		while task.wait(120) do for _, s in self.open do task.spawn(self.save, self, s) end end
	end)
	game:BindToClose(function()
		self.closing = true -- whose save is still being read gives it back
		local left = 0
		for _, s in table.clone(self.open) do
			left += 1
			task.spawn(function() self:leave(s) left -= 1 end)
		end
		while left > 0 or next(self.going) or self.reading > 0 do task.wait() end
	end)
end

return Store
