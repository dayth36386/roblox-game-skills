-- Builds a small room with one fault of every kind and asks audit.luau for them. It lies in ServerStorage while this one call runs (rays
-- and overlaps find nothing in a WorldModel that is nowhere) and is gone after it.
local w = Instance.new("WorldModel")
w.Name, w.Archivable = "AuditTest", false
w.Parent = game:GetService("ServerStorage")
local function part(name: string, at: Vector3, size: Vector3, more: any?): BasePart
	local p: any = Instance.new(if more and more.seat then "Seat" else "Part")
	p.Name, p.Anchored, p.Size, p.CFrame = name, true, size, CFrame.new(at) * CFrame.Angles(0, math.rad(more and more.yaw or 0), 0)
	if more then
		if more.ghost then p.CanCollide = false end
		if more.free then p.Anchored = false end
	end
	local m = Instance.new("Model")
	m.Name = name
	p.Parent = m
	m.Parent = w
	return p
end
part("Floor", Vector3.new(0, -.5, 0), Vector3.new(60, 1, 60))
part("Table", Vector3.new(0, 1.5, 0), Vector3.new(6, 3, 6)) -- good
part("Lost", Vector3.new(12, 6, 0), Vector3.new(2, 2, 2)) -- hangs
part("Ghost", Vector3.new(-15, 5, 0), Vector3.new(10, 10, 1), { ghost = true }) -- no collision
part("Backed", Vector3.new(-15, 5, 12), Vector3.new(10, 10, 1), { ghost = true }) -- has a block behind it: good
part("Block", Vector3.new(-15, 5, 12), Vector3.new(10, 10, .8))
part("Bench", Vector3.new(3.2, 1, 0), Vector3.new(4, 2, 2)) -- in the table
part("Wall", Vector3.new(0, 5, 20), Vector3.new(20, 10, 1))
part("BadSeat", Vector3.new(0, .5, 18.4), Vector3.new(2, 1, 2), { seat = true, yaw = 180 }) -- looks at the wall (+Z)
part("GoodSeat", Vector3.new(8, .5, 18.4), Vector3.new(2, 1, 2), { seat = true })
part("Loose", Vector3.new(20, 1, -10), Vector3.new(2, 2, 2), { free = true })
local a = Audit.begin({ root = w })
local fine, why = pcall(Audit.step, a, 10)
w:Destroy()
if not fine then return "FAIL the audit broke: " .. tostring(why) end
local all = game:GetService("HttpService"):JSONEncode(a.found)
local out = {}
local function want(kind: string, who: string, yes: boolean)
	local hit = false
	for _, r in a.found[kind] or {} do if string.find(r, who, 1, true) then hit = true end end
	table.insert(out, (if hit == yes then "PASS " else "FAIL ") .. kind .. ": " .. who .. (if yes then "" else " is left alone"))
end
want("floating", "Lost", true)
want("floating", "Table", false)
want("one walks through", "Ghost", true)
want("one walks through", "Backed", false)
want("stands in something", "Bench", true)
want("seat", "BadSeat", true)
want("seat", "GoodSeat", false)
want("not anchored", "Loose", true)
return table.concat(out, "\n") .. "\n" .. all
