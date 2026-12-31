-- Store, Till, Gate, Tell and Guard against made-up trouble: two servers, a store that fails, a purchase told twice, nonsense from a client.
-- Runs in Edit without touching the place or any real data store (see scripts/selftest.py).
local out = {}
local function ok(what: string, good: any) table.insert(out, (if good then "PASS " else "FAIL ") .. what) end
local shelf = Store.memory()
local clock = 1000
local function server(job: string): any
	return Store.new({ name = "x", fresh = function() return { v = 1, gold = 30, bag = {} } end, shelf = shelf, job = job, wait = function(n) clock += n return n end, now = function() return clock end, gap = .01 })
end
local a, b = server("A"), server("B")

local s = a:join(7)
ok("a new player gets the fresh table", s and s.data.gold == 30)
s.data.gold = 500
ok("a save is written", a:save(s) and shelf.all.User_7.data.gold == 500)
ok("another server may not read while this one holds it", b:join(7) == nil)
ok("leaving opens the lock", a:leave(s) and shelf.all.User_7.lock == nil)
local s2 = b:join(7)
ok("the next server reads what was written", s2 and s2.data.gold == 500)
s.data.gold = 1
ok("the old session cannot write over the new one", not a:save(s) and shelf.all.User_7.data.gold == 500)
clock += 1000
local s3 = a:join(7)
ok("the lock of a dead server runs out", s3 ~= nil)
s2.data.gold = 2
ok("and the dead server cannot come back with old things", not b:save(s2) and shelf.all.User_7.data.gold == 500)
shelf.fail = true
s3.data.gold = 900
ok("a failed write says so", not a:save(s3) and not a:sound(s3))
ok("a failed read is no empty save", b:join(8) == nil)
shelf.fail = false
ok("after that it can be written again", a:save(s3) and a:sound(s3) and shelf.all.User_7.data.gold == 900)
shelf.all.User_9 = { data = { v = 1, gold = 5 }, id = "x" }
local old = a:join(9)
ok("an older save gets what was added since", old and old.data.bag ~= nil and old.data.gold == 5)
shelf.all["12"] = { gold = 77, potions = 3 }
local from = Store.new({ name = "x", fresh = function() return { v = 1, gold = 30, bag = {} } end, shelf = shelf, job = "C", key = function(u) return tostring(u) end, adopt = function(p) p.v = 1 return p end })
local was = from:join(12)
ok("a save from before this module is taken over", was and was.data.gold == 77 and was.data.potions == 3 and was.data.bag ~= nil)
ok("and is written in the new form under the same key", was and from:leave(was) and shelf.all["12"].data.gold == 77)
from.here = function() return false end
ok("who left while the save was read leaves no lock behind", from:join(12) == nil and shelf.all["12"].lock == nil and shelf.all["12"].data.gold == 77)

local newer, turned = nil, false
a.shelf = { UpdateAsync = function(_, k, f, more)
	if not turned then
		turned = true
		newer = a:join(13)
	end
	return shelf:UpdateAsync(k, f, more)
end }
local older = a:join(13)
a.shelf = shelf
ok("who left and came back to the same server while it was read: the newer session keeps the save", older == nil and newer ~= nil and a:save(newer) and shelf.all[a.key(13)].id == newer.id)

local up = false
local late = Store.new({ name = "x", fresh = function() return { v = 1, gold = 30, bag = {} } end, job = "D", wait = function(n) return n end, open = function() if not up then error("down") end return shelf end })
ok("a server that began while the store was down saves nobody", late:join(20) == nil and not late.real)
up = true
ok("and reads again as soon as the store is back", late:join(20) ~= nil and late.real)

local me = {}
local q = { saves = a, find = function() return s3 end, player = function() return me end, goods = { [11] = function(_, d) d.gems = (d.gems or 0) + 5 end, [12] = function() error("broken") end } }
local YES, LATER = Enum.ProductPurchaseDecision.PurchaseGranted, Enum.ProductPurchaseDecision.NotProcessedYet
ok("a purchase is granted once it is kept", Till.receipt(q, { ProductId = 11, PlayerId = 7, PurchaseId = "p1" }) == YES and shelf.all.User_7.data.gems == 5)
ok("told twice, given once", Till.receipt(q, { ProductId = 11, PlayerId = 7, PurchaseId = "p1" }) == YES and s3.data.gems == 5)
shelf.fail = true
ok("not kept: Roblox is asked to come again", Till.receipt(q, { ProductId = 11, PlayerId = 7, PurchaseId = "p2" }) == LATER)
shelf.fail = false
ok("and then it is not given a second time", Till.receipt(q, { ProductId = 11, PlayerId = 7, PurchaseId = "p2" }) == YES and shelf.all.User_7.data.gems == 10)
ok("a broken product is not swallowed", Till.receipt(q, { ProductId = 12, PlayerId = 7, PurchaseId = "p3" }) == LATER and s3.data.receipts.p3 == nil)
local looks = 0
ok("a purchase waits for a save that is still being read", Till.receipt({ saves = a, find = function() looks += 1 return if looks > 3 then s3 else nil end, player = q.player, goods = q.goods, wait = function(n) return n end }, { ProductId = 11, PlayerId = 7, PurchaseId = "p5" }) == YES and s3.data.gems == 15)
ok("no save, no grant", Till.receipt({ saves = a, wait = function(n) return n end, find = function() return nil end, player = q.player, goods = q.goods }, { ProductId = 11, PlayerId = 7, PurchaseId = "p4" }) == LATER)

ok("numbers: NaN, infinity, text, too many", Gate.whole(0 / 0, 1, 9) == nil and Gate.whole(math.huge, 1, 9) == nil and Gate.whole("3", 1, 9) == nil and Gate.whole(10, 1, 9) == nil and Gate.whole(3.7, 1, 9) == 3)
ok("a negative number is no number of things", Gate.whole(-5, 1, 99) == nil)
ok("places: NaN and far away", Gate.spot(Vector3.new(0 / 0, 0, 0)) == nil and Gate.spot(Vector3.new(1e9, 0, 0)) == nil and Gate.spot(Vector3.new(1, 2, 3)) ~= nil)
ok("an unknown name is nothing", Gate.key("nope", { sword = 1 }) == nil and Gate.key({}, { sword = 1 }) == nil and Gate.key("sword", { sword = 1 }) == 1)
local many = 0
for _ = 1, 500 do if Gate.may(me :: any) then many += 1 end end
ok("a flood of requests is cut (" .. many .. " of 500)", many >= 40 and many < 60)

local t = Tell.new()
local d: any = { gold = 1, bag = { { id = "a", n = 1 } }, tmp = true }
local there = Tell.merge(nil, (t:news(me, d)))
ok("nothing new, nothing sent", t:news(me, d) == nil)
there = game:GetService("HttpService"):JSONDecode(game:GetService("HttpService"):JSONEncode(there)) -- as if it had gone over the wire
d.gold, d.tmp = 2, nil
local new, gone = t:news(me, d)
ok("only what changed is sent", new.gold == 2 and new.bag == nil and gone[1] == "tmp")
d.bag[1].n = 4
local new2, gone2 = t:news(me, d)
ok("also a change deep inside", new2.bag[1].n == 4 and new2.gold == nil)
there = Tell.merge(Tell.merge(there, new, gone), new2, gone2)
ok("the client ends with the same state", there.gold == 2 and there.tmp == nil and there.bag[1].n == 4)

local function run(steps: { Vector3 }, dt: number): string?
	local g: any = {}
	for _, p in steps do local why = Guard.check(g, p, 16, dt) if why then return why end end
	return nil
end
local walk, fast, jump, quiet = {}, {}, {}, {}
for i = 0, 200 do walk[i + 1] = Vector3.new(i * 4, 0, 0) fast[i + 1] = Vector3.new(i * 12, 0, 0) end
jump = { Vector3.zero, Vector3.zero, Vector3.new(400, 0, 0) }
for i = 0, 20 do quiet[i + 1] = Vector3.new(i * 4, 0, 0) end
for _ = 1, 12 do table.insert(quiet, quiet[21]) end
table.insert(quiet, Vector3.new(80 + 48, 0, 0)) -- three seconds of silence, then all of the way at once
ok("a walk is left alone", run(walk, .25) == nil)
ok("three times the speed is seen", run(fast, .25) == "too fast")
ok("a jump across the map is seen", run(jump, .25) == "too fast")
ok("a line that was silent for three seconds is forgiven", run(quiet, .25) == nil)
return table.concat(out, "\n")
