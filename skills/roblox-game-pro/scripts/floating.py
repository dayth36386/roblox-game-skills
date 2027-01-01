"""What really hangs in the air: groups of parts that touch one another but nothing that stands on the terrain. A lamp on a cord that ends
below the roof, a roof that lies a hand above its walls. Shorter and truer than the "floating" list of audit_place.py, which judges each part alone.

    python3 floating.py                            everything in the workspace, as it stands in Edit
    python3 floating.py workspace.Map.Town 0.2     one folder, and how wide a gap still counts as touching (studs, 0.12)

Ground is Terrain, and any part larger than 200 x 200 studs."""
import re, sys
from project import find
from studio import Studio

root = next((a for a in sys.argv[1:] if a.startswith("workspace")), "workspace")
slack = next((a for a in sys.argv[1:] if re.fullmatch(r"[\d.]+", a)), ".12")
if "--help" in sys.argv:
    print(__doc__)
    sys.exit()
code = '''
local slack = %s
local map, list = workspace, {}
for _, n in string.split("%s", ".") do if n ~= "workspace" and n ~= "" then map = map[n] end end
for _, d in map:GetDescendants() do if d:IsA("BasePart") and d.Transparency < .95 then table.insert(list, d) end end
local up = {} for i = 1, #list do up[i] = i end
local function top(i) while up[i] ~= i do up[i] = up[up[i]] i = up[i] end return i end
-- boxes against boxes by hand: the engine's own search leaves out whatever has CanQuery off, and that is most of the leaves
local grid, half, lo, hi = {}, {}, {}, {}
local function cells(i, f) for x = lo[i].X // 24, hi[i].X // 24 do for z = lo[i].Z // 24, hi[i].Z // 24 do f(x * 4096 + z) end end end
for i, p in list do
	local c, s = p.CFrame, p.Size / 2 + Vector3.one * slack half[i] = s
	local e = Vector3.new(math.abs(c.XVector.X) * s.X + math.abs(c.YVector.X) * s.Y + math.abs(c.ZVector.X) * s.Z, math.abs(c.XVector.Y) * s.X + math.abs(c.YVector.Y) * s.Y + math.abs(c.ZVector.Y) * s.Z, math.abs(c.XVector.Z) * s.X + math.abs(c.YVector.Z) * s.Y + math.abs(c.ZVector.Z) * s.Z)
	lo[i], hi[i] = p.Position - e, p.Position + e
	cells(i, function(k) grid[k] = grid[k] or {} table.insert(grid[k], i) end)
end
local function touch(i, j)
	local a, b, A, B = lo[i], hi[j], hi[i], lo[j] if a.X > b.X or a.Y > b.Y or a.Z > b.Z or B.X > A.X or B.Y > A.Y or B.Z > A.Z then return false end
	local c, d, s, r = list[i].CFrame, list[j].CFrame, half[i], half[j] local t = d.Position - c.Position
	local u, v = { c.XVector, c.YVector, c.ZVector }, { d.XVector, d.YVector, d.ZVector }
	local function apart(n) return math.abs(t:Dot(n)) > s.X * math.abs(u[1]:Dot(n)) + s.Y * math.abs(u[2]:Dot(n)) + s.Z * math.abs(u[3]:Dot(n)) + r.X * math.abs(v[1]:Dot(n)) + r.Y * math.abs(v[2]:Dot(n)) + r.Z * math.abs(v[3]:Dot(n)) end
	for k = 1, 3 do if apart(u[k]) or apart(v[k]) then return false end end
	return true
end
local ray = RaycastParams.new() ray.FilterType = Enum.RaycastFilterType.Include ray.FilterDescendantsInstances = { workspace.Terrain } ray.IgnoreWater = true
local held = {}
for i, p in list do if p.Size.X * p.Size.Z > 40000 then held[i] = true end end -- a floor of the whole map counts as ground
for i, p in list do
	cells(i, function(k) for _, j in grid[k] do if j > i and top(i) ~= top(j) and touch(i, j) then up[top(i)] = top(j) end end end)
	local c, s = p.CFrame, p.Size / 2
	local tall = math.abs(c.XVector.Y) * s.X + math.abs(c.YVector.Y) * s.Y + math.abs(c.ZVector.Y) * s.Z
	for _, o in { Vector3.zero, Vector3.new(.7, 0, .7), Vector3.new(-.7, 0, .7), Vector3.new(.7, 0, -.7), Vector3.new(-.7, 0, -.7) } do
		local w = c:VectorToWorldSpace(Vector3.new(o.X * s.X, 0, o.Z * s.Z))
		local hit = workspace:Raycast(p.Position + w + Vector3.new(0, tall, 0), Vector3.new(0, -2 * tall - slack, 0), ray)
		if hit then held[i] = true break end
	end
	if i %% 150 == 0 then task.wait() end
end
local good, groups = {}, {}
for i in held do good[top(i)] = true end
for i, p in list do local t = top(i) if not good[t] then groups[t] = groups[t] or {} table.insert(groups[t], p) end end
local out = {}
for _, g in groups do local p = g[1] table.insert(out, string.format("%%3d parts  %%s  at %%.1f %%.1f %%.1f  size %%.1f %%.1f %%.1f", #g, p:GetFullName(), p.Position.X, p.Position.Y, p.Position.Z, p.Size.X, p.Size.Y, p.Size.Z)) end
table.sort(out, function(a, b) return a > b end)
return #list .. " parts looked at, " .. #out .. " groups hang in the air\\n" .. table.concat(out, "\\n", 1, math.min(#out, 60))
''' % (slack, root)
_, said = find()
with Studio(said["place"] or None) as s:
    print(s.run(code))
