--!native
--!strict
-- For the tools in tools/, never for the game: turns the numbers of a .kit file (see blender/kitio.py) into live meshes and pictures,
-- either to upload them (tools/upload.py) or to look at a model before that (tools/push.py kit). ServerStorage.KitData holds the numbers.
-- What is only looked at is lost when the place is saved: nothing made here may stay in the map.
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Builder = {}
-- Set this to a number of seconds and the building stops for a frame whenever it has worked that long. nil = do it all at once
Builder.budget = nil :: number?
local began = os.clock()
function Builder.breathe()
	local b = Builder.budget
	if b and os.clock() - began > b and coroutine.isyieldable() then
		task.wait()
		began = os.clock()
	end
end
local breathe = Builder.breathe

type Part = { name: string, mat: string, nv: number, nt: number, c: { number }, s: { number }, uv: boolean, col: boolean, skin: boolean, at: number, tex: number?, pic: string?, wear: string?, uvk: number?, trans: number?, shadow: boolean?, double: boolean?, tint: string? }
type Head = { name: string, parts: { Part }, bones: { { name: string, parent: number, at: { number } } }, textures: { { w: number, h: number, at: number } }, lo: { number }, hi: { number } }

-- a machine may only hold a handful of live meshes and pictures at once, however small they are. Who finds no room waits in line
Builder.room = 6
local taken = 0
local line: { thread } = {}
local function take(n: number)
	n = math.min(n, Builder.room)
	while taken > 0 and taken + n > Builder.room and coroutine.isyieldable() do
		table.insert(line, coroutine.running())
		coroutine.yield()
	end
	taken += n
end
local function give(n: number)
	taken -= math.min(n, Builder.room)
	local go = line
	line = {}
	for _, w in go do task.spawn(w) end
end
-- asks again for a while when the machine says it is full
local function live(make: () -> any): any
	for _ = 1, 200 do
		local ok, got = pcall(make)
		if ok and got then return got end
		if not coroutine.isyieldable() then break end
		task.wait(.05)
	end
	error("no room for a model on this machine")
end

local function keep(object: Object): Content
	local result, content = AssetService:CreateDataModelContentAsync(Content.fromObject(object))
	if result ~= Enum.CreateContentResult.Success then
		error("the place could not keep a model: " .. tostring(result))
	end
	return content
end

-- brightness per point and colour per 2x2, each stored as the change from the point on its left
function Builder.image(b: buffer, t: { w: number, h: number, at: number, a: number?, raw: number? }): EditableImage
	local w, h, at = t.w, t.h, t.at
	if t.raw then -- slopes: three whole planes
		local out = buffer.create(w * h * 4)
		for y = 0, h - 1 do
			local r, g, bl = 0, 0, 0
			local p, o = at + y * w, y * w * 4
			for x = 0, w - 1 do
				r = (r + buffer.readu8(b, p + x)) % 256
				g = (g + buffer.readu8(b, p + w * h + x)) % 256
				bl = (bl + buffer.readu8(b, p + 2 * w * h + x)) % 256
				buffer.writeu32(out, o + x * 4, 0xFF000000 + bl * 65536 + g * 256 + r)
			end
			if y % 64 == 0 then breathe() end
		end
		local size = Vector2.new(w, h)
		local image = live(function() return AssetService:CreateEditableImage({ Size = size }) end)
		image:WritePixelsBuffer(Vector2.zero, size, out)
		return image
	end
	local hw, hh = w // 2, h // 2
	local clear = t.a and at + w * h + hw * hh * 2
	local out = buffer.create(w * h * 4)
	local cbAt, crAt = at + w * h, at + w * h + hw * hh
	local cbs, crs = table.create(hw, 0), table.create(hw, 0)
	for y = 0, h - 1 do
		if y % 2 == 0 then
			local cb, cr, row = 0, 0, y // 2 * hw
			for x = 0, hw - 1 do
				cb = (cb + buffer.readu8(b, cbAt + row + x)) % 256
				cr = (cr + buffer.readu8(b, crAt + row + x)) % 256
				cbs[x + 1], crs[x + 1] = cb - 128, cr - 128
			end
		end
		local v, row, o = 0, at + y * w, y * w * 4
		if y % 32 == 0 then breathe() end
		local a, top = 0, 0xFF000000
		for x = 0, w - 1 do
			if clear then
				a = (a + buffer.readu8(b, (clear :: number) + y * w + x)) % 256
				top = a * 0x1000000
			end
			v = (v + buffer.readu8(b, row + x)) % 256
			local cb, cr = cbs[x // 2 + 1], crs[x // 2 + 1]
			local r, g, bl = v + 1.4025 * cr, v - .3443 * cb - .7144 * cr, v + 1.773 * cb
			r = if r < 0 then 0 elseif r > 255 then 255 else r
			g = if g < 0 then 0 elseif g > 255 then 255 else g
			bl = if bl < 0 then 0 elseif bl > 255 then 255 else bl
			buffer.writeu32(out, o + x * 4, top + (bl + .5) // 1 * 65536 + (g + .5) // 1 * 256 + (r + .5) // 1)
		end
	end
	local size = Vector2.new(w, h)
	local image = live(function() return AssetService:CreateEditableImage({ Size = size }) end)
	image:WritePixelsBuffer(Vector2.zero, size, out)
	return image
end
function Builder.picture(b: buffer, t: { w: number, h: number, at: number, a: number? }): Content
	take(1)
	local ok, content = pcall(function()
		local image = Builder.image(b, t)
		local c = keep(image)
		image:Destroy()
		return c
	end)
	give(1)
	if not ok then error(content) end
	return content
end

-- points, normals, picture places, colours and triangles are handed over in whole lists: measured a third faster than one by one
local ATTR = Enum.MeshAttribute
function Builder.raw(b: buffer, p: Part, bones: { any }, stiff: boolean?): EditableMesh
	local mesh: EditableMesh = live(function() return AssetService:CreateEditableMesh() end)
	local nv, nt, o = p.nv, p.nt, p.at
	local sx, sy, sz = p.s[1] / 65535, p.s[2] / 65535, p.s[3] / 65535
	local mx, my, mz = p.s[1] / 2, p.s[2] / 2, p.s[3] / 2
	local cx, cy, cz = p.c[1], p.c[2], p.c[3]
	local list: { any } = table.create(nv)
	for i = 0, nv - 1 do
		local q = o + i * 6
		list[i + 1] = Vector3.new(buffer.readu16(b, q) * sx - mx, buffer.readu16(b, q + 2) * sy - my, buffer.readu16(b, q + 4) * sz - mz)
	end
	local V = mesh:BatchAdd(ATTR.Vertex, list) :: { number }
	breathe()
	o += nv * 6
	for i = 0, nv - 1 do
		local q = o + i * 3
		list[i + 1] = Vector3.new(buffer.readi8(b, q), buffer.readi8(b, q + 1), buffer.readi8(b, q + 2)).Unit
	end
	local N = mesh:BatchAdd(ATTR.Normal, list) :: { number }
	breathe()
	o += nv * 3
	local U: { number }, C: { number }
	if p.uv then
		local k = p.uvk
		if k then -- a picture that repeats
			for i = 0, nv - 1 do list[i + 1] = Vector2.new(buffer.readi16(b, o + i * 4) / k, buffer.readi16(b, o + i * 4 + 2) / k) end
		else
			for i = 0, nv - 1 do list[i + 1] = Vector2.new(buffer.readu16(b, o + i * 4) / 65535, buffer.readu16(b, o + i * 4 + 2) / 65535) end
		end
		U = mesh:BatchAdd(ATTR.UV, list) :: { number }
		breathe()
		o += nv * 4
	end
	if p.col and p.pic == "Glass" then -- the light in a window decides its colour, day and night
		C = (mesh :: any):BatchAdd(ATTR.Color, table.create(nv, Color3.new(1, 1, 1)), table.create(nv, 1)) :: { number }
		o += nv * 3
	elseif p.col then
		for i = 0, nv - 1 do list[i + 1] = Color3.fromRGB(buffer.readu8(b, o + i * 3), buffer.readu8(b, o + i * 3 + 1), buffer.readu8(b, o + i * 3 + 2)) end
		C = (mesh :: any):BatchAdd(ATTR.Color, list, table.create(nv, 1)) :: { number }
		breathe()
		o += nv * 3
	end
	if p.skin and not stiff then
		local ids: { number } = {}
		for i, bone in bones do
			local at = CFrame.new(bone.at[1] - cx, bone.at[2] - cy, bone.at[3] - cz)
			ids[i] = mesh:AddBone(if bone.parent >= 0 then { Name = bone.name, ParentId = ids[bone.parent + 1], CFrame = at, Virtual = false } else { Name = bone.name, CFrame = at, Virtual = false })
		end
		local w = o + nv * 4
		for i = 0, nv - 1 do
			local who, much = {}, {}
			for k = 0, 3 do
				local m = buffer.readu8(b, w + i * 4 + k)
				if m > 0 then
					table.insert(who, ids[buffer.readu8(b, o + i * 4 + k) + 1])
					table.insert(much, m / 255)
				end
			end
			mesh:SetVertexBones(V[i + 1], who)
			mesh:SetVertexBoneWeights(V[i + 1], much)
			if i % 256 == 0 then breathe() end
		end
	end
	if p.skin then o += nv * 8 end
	-- a few thousand triangles at a time, so that a frame never waits long
	local STEP = 3000
	for from = 0, nt - 1, STEP do
		local n = math.min(STEP, nt - from)
		local fv, fn, fu, fc = table.create(n), table.create(n), if p.uv then table.create(n) else nil, if p.col then table.create(n) else nil
		for i = 1, n do
			local q = o + (from + i - 1) * 6
			local x, y, z = buffer.readu16(b, q) + 1, buffer.readu16(b, q + 2) + 1, buffer.readu16(b, q + 4) + 1
			fv[i], fn[i] = { V[x], V[y], V[z] }, { N[x], N[y], N[z] }
			if fu then fu[i] = { U[x], U[y], U[z] } end
			if fc then fc[i] = { C[x], C[y], C[z] } end
		end
		local f = mesh:BatchAdd(ATTR.Face, fv) :: { number }
		mesh:BatchSetFaceAttributes(f, fn)
		breathe()
		if fu then mesh:BatchSetFaceAttributes(f, fu) end
		if fc then mesh:BatchSetFaceAttributes(f, fc) end
		breathe()
	end
	return mesh
end

function Builder.mesh(b: buffer, p: Part, bones: { any }, stiff: boolean?): Content
	take(1)
	local ok, content = pcall(function()
		local mesh = Builder.raw(b, p, bones, stiff)
		local c = keep(mesh)
		mesh:Destroy()
		return c
	end)
	give(1)
	if not ok then error(content) end
	return content
end

-- everything stored for one kit, unpacked: its description and its numbers
function Builder.read(store: Instance): (Head, buffer)
	local n = store:GetAttribute("Pieces") :: number
	local size = store:GetAttribute("Bytes") :: number
	local packed, at = buffer.create(size), 0
	for i = 1, n do
		local piece = EncodingService:Base64Decode(buffer.fromstring((store:FindFirstChild(tostring(i)) :: StringValue).Value))
		buffer.copy(packed, at, piece)
		at += buffer.len(piece)
	end
	local raw = EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
	local cut = buffer.readu32(raw, 0)
	local head = HttpService:JSONDecode(buffer.readstring(raw, 4, cut)) :: Head
	local body = buffer.create(buffer.len(raw) - 4 - cut)
	buffer.copy(body, 0, raw, 4 + cut)
	return head, body
end

-- Painted surfaces. KitData.Paint holds grey brush work (0 deep shade, about .7 the plain colour, 1 light). A colour is mixed in here,
-- once for every pair of picture and colour, because a part with a picture does not listen to Color. Shade shifts to lilac.
local BRIGHT = .88
local LOW, TOP = Vector3.new(.36, .31, .44), Vector3.new(1, 1, 1)
local OWN = { Runner = true, Rug = true, Signs = true, Signs2 = true, Windows = true, WindowsNight = true, Deco = true, Spines = true, View = true, ViewNight = true, Rugs = true, Wares = true, Wares2 = true, Papers = true, Inside = true, Inside2 = true, Stained = true, Heroes = true, Saints = true, Sacred = true, Stars = true, Mages = true, Keeps = true, Guildwin = true, Guildmar = true, Notices = true, Lifewin = true, Lifewin2 = true, Icevault = true, Icebanner = true, Meltpool = true, Meltflow = true, Lavabed = true, Icedoor = true, Icerose = true, Icerunner = true, Fortbanner = true, Forgebanner = true, Fortrose = true, Fortrunner = true, Arcane = true, Arcane2 = true, Dome = true, Trade = true, Trade2 = true, Royal1 = true, Royal2 = true, Arena1 = true, Mirror1 = true, Grandwin = true, Grandfrieze = true, Grandsilk = true, Grandart = true, Grandart2 = true, Grandrug = true, Manorfrieze = true, Manorwin = true, Seaview = true } -- these have their own colours
local painted: { [string]: Content } = {}
local Up: any = nil -- what is on Roblox already: Up.paint[key] and Up.art[kit][name] are numbers of pictures
do
	local m = ReplicatedStorage:FindFirstChild("Shared") and ReplicatedStorage.Shared:FindFirstChild("Up")
	if m then
		Up = require(m:Clone() :: ModuleScript)
		for key, id in Up.paint do painted[key] = Content.fromUri("rbxassetid://" .. id) end
	end
end
Builder.up = Up
local painting: { [string]: { thread } } = {}
local greys: { [string]: { w: number, h: number, at: number, name: string } }? = nil
local greyBody: buffer
local function shelf(): Instance? -- while editing every command starts from nothing, so finished pictures are remembered here
	return ServerStorage:FindFirstChild("PaintKeep")
end
-- the picture of a painted surface in one colour, live: draw with it, keep it or upload it, then let it go
function Builder.surface(name: string, hex: string?): EditableImage
	if not greys then
		local head: any, body = Builder.read(ServerStorage.KitData.Paint)
		local list = {}
		for _, t in head.textures do list[t.name] = t end
		greys, greyBody = list, body
	end
	local lit = string.sub(name, -1) == "!" -- "Glass!": the same drawing as light that shines from behind, without dark places
	local t = (greys :: any)[if lit then string.sub(name, 1, -2) else name]
	if not t then error("no painted surface called " .. name) end
	if OWN[name] then return Builder.image(greyBody, t) end
	local c = if hex then Color3.fromHex(hex) else Color3.new(1, 1, 1)
	local tone = if hex then Vector3.new(math.min(c.R / BRIGHT, 1), math.min(c.G / BRIGHT, 1), math.min(c.B / BRIGHT, 1)) else TOP
	local lut = table.create(256, 0)
	for i = 0, 255 do
		local v = i / 255
		local q = if v < .7 then LOW:Lerp(TOP * BRIGHT, v / .7) else (TOP * BRIGHT):Lerp(TOP, (v - .7) / .3)
		q *= tone
		if lit then q = Vector3.new(c.R, c.G, c.B):Lerp(Vector3.new(1, .93, .68), v * v) end
		lut[i + 1] = 0xFF000000 + math.round(q.Z * 255) * 65536 + math.round(q.Y * 255) * 256 + math.round(q.X * 255)
	end
	local w, h, at = t.w, t.h, t.at
	local out = buffer.create(w * h * 4)
	for y = 0, h - 1 do
		local v, row, o = 0, at + y * w, y * w * 4
		for x = 0, w - 1 do
			v = (v + buffer.readu8(greyBody, row + x)) % 256
			buffer.writeu32(out, o + x * 4, lut[v + 1])
		end
		if y % 64 == 0 then breathe() end
	end
	local size = Vector2.new(w, h)
	local image = live(function() return AssetService:CreateEditableImage({ Size = size }) end)
	image:WritePixelsBuffer(Vector2.zero, size, out)
	return image
end
local function mixed(name: string, hex: string?, key: string): Content
	local keepIn = shelf()
	local old = keepIn and keepIn:FindFirstChild(key)
	if old and (old :: Decal).TextureContent.SourceType ~= Enum.ContentSourceType.None then
		painted[key] = (old :: Decal).TextureContent
		return painted[key]
	end
	take(1)
	local ok, got = pcall(function()
		local image = Builder.surface(name, hex)
		local c = keep(image)
		image:Destroy()
		return c
	end)
	give(1)
	if not ok then error(got) end
	painted[key] = got
	if keepIn then
		if old then old:Destroy() end
		local d = Instance.new("Decal")
		d.Name = key
		d.TextureContent = got
		d.Parent = keepIn
	end
	return got
end
-- the finished picture, if there is one: never waits
function Builder.painted(name: string, hex: string?): Content? return painted[if hex and not OWN[name] then name .. "_" .. hex else name] end
function Builder.paint(name: string, hex: string?): Content
	local key = if hex and not OWN[name] then name .. "_" .. hex else name
	if painted[key] then return painted[key] end
	local queue = painting[key]
	if queue and coroutine.isyieldable() and Builder.budget then
		table.insert(queue, coroutine.running())
		coroutine.yield()
		if painted[key] then return painted[key] end
	end
	painting[key] = painting[key] or {}
	local ok, got = pcall(mixed, name, hex, key)
	local waiting = painting[key] or {}
	painting[key] = nil :: any
	for _, w in waiting do task.spawn(w) end
	if not ok then error(got) end
	return got
end

-- Leaves and flowers are cards cut out by the clear parts of their picture. Only a live picture can do that, so the whole world shares
-- one of each sheet; a card part gets a copy of the skin that shows it (a copy costs no picture), tinted or not.
local CARDS = { Leaves = true, Flowers = true, Crowns = true, Grasses = true, Wilds = true, Hangs = true, Litter = true, Life = true, Faces = true, Mouths = true }
-- Surfaces with real relief (blender/relief.py): a see-through layer of shade and stains over the plain colour of the part, with slopes and
-- shine of its own. The colour of a house is simply the Color of the part, times the shade baked into the points of the model.
local RELIEF = { Sheet = true, Lifebark = true, Elderbark = true, Liftcol = true, Liftband = true, Stairside = true, Forgeplate = true, Forgeband = true, Icecarve = true, Iceshaft = true, Block = true, Brick = true, Slabs = true, Cobble = true, Plaster = true, Tile = true, Plank = true, Grain = true, Lacquer = true, Marble = true, Metal = true, Steel = true, Cloth = true, Leaf = true, Rock = true, Bark = true, Pane = true }
-- Pane is window glass one looks through: its picture says how much of the sky one sees in it
local PLAIN = Color3.fromHex("E0E0E0") -- the colours baked into the points were made lighter by this much
local skins: { [string]: SurfaceAppearance } = {}
local skinning: { [string]: { thread } } = {}
local function alive(s: Instance?): SurfaceAppearance?
	if not s then return nil end
	local ok, dead = pcall(function() return (s :: any).ColorMapContent.SourceType ~= Enum.ContentSourceType.Uri and (s :: any).ColorMapContent.Object == nil end)
	return if ok and dead then nil else s :: SurfaceAppearance
end
function Builder.skin(name: string): SurfaceAppearance
	if skins[name] then return skins[name] end
	local queue = skinning[name]
	if queue and coroutine.isyieldable() then
		table.insert(queue, coroutine.running())
		coroutine.yield()
		if skins[name] then return skins[name] end
	end
	skinning[name] = skinning[name] or {}
	local keepIn = shelf()
	local up = ReplicatedStorage:FindFirstChild("KitUp")
	local s = up and up:FindFirstChild("Skin" .. name) or alive(keepIn and keepIn:FindFirstChild("Skin" .. name) or nil)
	local ok, why = true, nil :: any
	if not s then
		ok, why = pcall(function()
			local own = string.match(name, "^[^~]+") :: string
			local here = ReplicatedStorage:FindFirstChild("KitData") -- players only see this shelf: the few skins that all models share
			local head: any, body = Builder.read(here and here:FindFirstChild(own) or ServerStorage.KitData[own]) -- "Guard~2" is the second skin of the kit Guard
			if head.wear then -- a model with pictures of its own (blender/meshin.py, folkin.py): colour, slopes, roughness, metal
				local function own(label: string): Content
					for _, t in head.textures do
						if t.name == label .. "_" .. name then return Content.fromObject(Builder.image(body, t)) end
					end
					error("no picture " .. label)
				end
				local worn = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = own("C"), NormalMap = own("N"), RoughnessMap = own("R"), MetalnessMap = own("M") })
				if head.over then worn.AlphaMode = Enum.AlphaMode.Overlay end -- shade and stains over the colour of the part
				worn.Name = "Skin" .. name
				if keepIn then
					local old = keepIn:FindFirstChild(worn.Name)
					if old then old:Destroy() end
					worn.Parent = keepIn
				end
				s = worn
				return
			end
			local image = Builder.image(body, head.textures[1])
			-- leaves do not shine like plastic: a tiny white picture says "rough" everywhere
			local rough = live(function() return AssetService:CreateEditableImage({ Size = Vector2.new(4, 4) }) end)
			rough:DrawRectangle(Vector2.zero, Vector2.new(4, 4), Color3.new(1, 1, 1), 0, Enum.ImageCombineType.Overwrite)
			local made = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = Content.fromObject(image), RoughnessMap = Content.fromObject(rough) })
			made.AlphaMode = Enum.AlphaMode.Transparency
			made.Name = "Skin" .. name
			if keepIn then
				local old = keepIn:FindFirstChild(made.Name)
				if old then old:Destroy() end
				made.Parent = keepIn
			end
			s = made
		end)
	end
	if ok then skins[name] = s :: SurfaceAppearance end
	local waiting = skinning[name] or {}
	skinning[name] = nil :: any
	for _, w in waiting do task.spawn(w) end
	if not ok then error(why) end
	return s :: SurfaceAppearance
end

function Builder.part(head: Head, i: number, meshes: Content, pictures: { Content }): MeshPart
	local p = head.parts[i]
	-- the lighter shapes that Roblox makes for the distance tear leaf cards into streaks. Trees have a light model of their own
	local fidelity = if p.pic and CARDS[p.pic] then Enum.RenderFidelity.Precise else Enum.RenderFidelity.Automatic
	local m = AssetService:CreateMeshPartAsync(meshes, { CollisionFidelity = Enum.CollisionFidelity.Box, RenderFidelity = fidelity })
	m.Name, m.Anchored, m.CanCollide, m.CanTouch, m.CanQuery = p.name, true, false, false, false
	m.Material = (Enum.Material :: any)[p.mat]
	if p.tex then m.TextureContent = pictures[p.tex + 1] end
	if p.trans then m.Transparency = p.trans end
	if p.shadow == false then m.CastShadow = false end
	if p.double then m.DoubleSided = true end
	if p.wear then
		Builder.skin(p.wear):Clone().Parent = m
		m.Color = if p.plain then Color3.fromHex(p.plain) else Color3.new(1, 1, 1) -- seen only until the pictures have arrived
	elseif p.pic and CARDS[p.pic] then
		local s = Builder.skin(p.pic):Clone()
		if p.tint then s.Color = Color3.fromHex(p.tint) end
		s.Parent = m
	elseif p.pic and RELIEF[p.pic] then
		Builder.skin(p.pic):Clone().Parent = m
		if p.pic == "Pane" then m.Transparency = .02 end -- without a trace of it a see-through skin is only cut out, and thin glass is not drawn at all
		m.Color = if p.tint then Color3.fromHex(p.tint) else PLAIN
	elseif p.pic then
		m.TextureContent = Builder.paint(p.pic, if p.pic == "Glass" then "61B1F2" else p.tint)
		m:SetAttribute("Pic", p.pic)
	elseif p.tint then
		m.Color = Color3.fromHex(p.tint)
	elseif m.Material ~= Enum.Material.Neon and m.Material ~= Enum.Material.Glass then
		m.Color = Color3.new(1, 1, 1) -- else Roblox's default grey multiplies the colours of the model: gold turns olive, cream turns grey
	end
	m.CFrame = CFrame.new(p.c[1], p.c[2], p.c[3])
	m:SetAttribute("Kit", head.name .. "/" .. i)
	if p.skin then
		local made: { Bone } = {}
		for k, bone in head.bones do
			local b = Instance.new("Bone")
			b.Name = bone.name
			local up = head.bones[bone.parent + 1]
			local from = if bone.parent >= 0 then up.at else p.c
			b.CFrame = CFrame.new(bone.at[1] - from[1], bone.at[2] - from[2], bone.at[3] - from[3])
			b.Parent = if bone.parent >= 0 then made[bone.parent + 1] else m
			made[k] = b
		end
	end
	return m
end

function Builder.model(store: Instance): Model
	local head, body = Builder.read(store)
	local pictures = {}
	for i, t in head.textures do pictures[i] = Builder.picture(body, t) end
	local model = Instance.new("Model")
	model.Name = head.name
	for i, p in head.parts do Builder.part(head, i, Builder.mesh(body, p, head.bones), pictures).Parent = model end
	model.WorldPivot = CFrame.identity
	model:SetAttribute("Lo", Vector3.new(head.lo[1], head.lo[2], head.lo[3]))
	model:SetAttribute("Hi", Vector3.new(head.hi[1], head.hi[2], head.hi[3]))
	for _, key in { "solid", "ramps", "lamps", "seats", "spots", "nock" } do
		local v = (head :: any)[key]
		if v then model:SetAttribute(key, HttpService:JSONEncode(v)) end
	end
	return model
end

return Builder
