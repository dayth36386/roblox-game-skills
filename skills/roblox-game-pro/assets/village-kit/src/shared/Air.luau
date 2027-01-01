--!strict
-- Sky, light and air of every hour, and what the village does when it gets dark: windows, lamps, lanterns. Air.set(hour) works while editing too.
-- The colours are bright and soft: a warm sun, blue shade that is never black, a pale haze that makes the hills light.
local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local Air = {}
Air.night = 0

local rgb = Color3.fromRGB
type Key = { h: number, bright: number, night: number, out: Color3, amb: Color3, top: Color3, density: number, haze: number, air: Color3, decay: Color3, sat: number, contrast: number, tint: Color3, rays: number }
local function key(h: number, bright: number, night: number, out: Color3, amb: Color3, top: Color3, density: number, haze: number, air: Color3, decay: Color3, sat: number, contrast: number, tint: Color3, rays: number): Key
	return { h = h, bright = bright, night = night, out = out, amb = amb, top = top, density = density, haze = haze, air = air, decay = decay, sat = sat, contrast = contrast, tint = tint, rays = rays }
end
local function dark(h: number): Key return key(h, .95, 1, rgb(92, 104, 168), rgb(84, 90, 140), rgb(4, 14, 48), .24, .95, rgb(76, 122, 186), rgb(46, 80, 144), .14, .05, rgb(232, 238, 255), 0) end
local function noon(h: number): Key return key(h, 2.6, 0, rgb(184, 176, 182), rgb(120, 114, 122), rgb(34, 22, 4), .22, .7, rgb(196, 224, 250), rgb(150, 190, 235), .05, .05, rgb(255, 252, 246), .02) end
local KEYS: { Key } = {
	dark(0), dark(4.6),
	key(5.7, 1.0, .85, rgb(152, 132, 162), rgb(104, 94, 122), rgb(44, 20, 20), .25, 1.7, rgb(250, 196, 196), rgb(176, 130, 184), .16, .05, rgb(255, 246, 244), 0),
	key(6.5, 2.0, .2, rgb(174, 156, 162), rgb(114, 106, 118), rgb(56, 32, 10), .24, 1.5, rgb(255, 226, 208), rgb(220, 178, 190), .15, .05, rgb(255, 249, 240), .03),
	noon(7.8), noon(16.2),
	key(17.3, 2.3, .15, rgb(178, 156, 158), rgb(116, 106, 116), rgb(64, 36, 6), .24, 1.5, rgb(255, 222, 184), rgb(238, 178, 160), .16, .06, rgb(255, 248, 236), .05),
	key(18.1, 1.0, .75, rgb(162, 130, 154), rgb(108, 94, 120), rgb(56, 20, 16), .25, 1.7, rgb(248, 180, 172), rgb(170, 112, 170), .17, .06, rgb(255, 245, 244), 0),
	dark(19.4), dark(24),
}
-- our own painted skies (already on Roblox, made for our game)
local SKIES = {
	Day = { Bk = "127280209841764", Dn = "132217604882036", Ft = "90316446980365", Lf = "122315454521082", Rt = "115551251914731", Up = "133468900470380" },
	Dusk = { Bk = "71827155768164", Dn = "135391760543152", Ft = "77330022899919", Lf = "122025930371289", Rt = "128670155909071", Up = "98191760506972" },
	Night = { Bk = "93918684669761", Dn = "135559320200595", Ft = "101359684116613", Lf = "84489169406702", Rt = "102185200715076", Up = "121721025403120" },
}
local function find(class: string): any
	local e = Lighting:FindFirstChildOfClass(class)
	if not e then
		e = Instance.new(class :: any)
		e.Parent = Lighting
	end
	return e
end

local GLASS, LIT = Color3.fromHex("BFE6F6"), Color3.fromHex("FFC56A")
function Air.lamps(n: number)
	Air.night = n
	for _, l: any in CollectionService:GetTagged("NightLight") do
		local full = l:GetAttribute("Full") or 1
		l.Brightness = full * (if l:GetAttribute("Room") then .22 + .16 * n else .42 * n)
		l.Enabled = l.Brightness > .02
	end
	local on = n > .5
	for _, p: any in CollectionService:GetTagged("Pane") do -- lit from inside: warm, still clear enough to look in
		p.Material = if on then Enum.Material.Neon else Enum.Material.Glass
		p.Color = if on then LIT else GLASS
		p.Transparency = if on then .50 else .62
	end
end

function Air.set(hour: number)
	local h = hour % 24
	local a, b = KEYS[1], KEYS[2]
	for i = 1, #KEYS - 1 do if KEYS[i].h <= h and h <= KEYS[i + 1].h then a, b = KEYS[i], KEYS[i + 1] end end
	local t = if b.h > a.h then (h - a.h) / (b.h - a.h) else 0
	local function n(k: string): number return (a :: any)[k] + ((b :: any)[k] - (a :: any)[k]) * t end
	local function c(k: string): Color3 return (a :: any)[k]:Lerp((b :: any)[k], t) end
	-- Roblox darkens every sky at night. So the sun of the engine never sets: after dark the same sun is the moon, the painted night does the rest
	Lighting.ClockTime, Lighting.GeographicLatitude = if h >= 5.1 and h < 18.7 then math.clamp(h, 7.3, 16.7) else 9 + ((h - 18.7) % 24) / 10.4 * 6, 32
	Lighting.Brightness, Lighting.OutdoorAmbient, Lighting.Ambient, Lighting.ColorShift_Top = n("bright"), c("out"), c("amb"), c("top")
	Lighting.EnvironmentDiffuseScale, Lighting.EnvironmentSpecularScale, Lighting.GlobalShadows, Lighting.ExposureCompensation = .3, .35, true, 0
	local air = find("Atmosphere")
	air.Density, air.Haze, air.Color, air.Decay, air.Glare, air.Offset = n("density"), n("haze"), c("air"), c("decay"), 0, .1
	local cc = find("ColorCorrectionEffect")
	cc.Saturation, cc.Contrast, cc.TintColor, cc.Brightness = n("sat"), n("contrast"), c("tint"), 0
	local bloom = find("BloomEffect")
	bloom.Intensity, bloom.Size, bloom.Threshold = .35, 26, 1.7
	local rays = find("SunRaysEffect")
	rays.Intensity, rays.Spread = n("rays"), .8
	local sky = find("Sky")
	local name = if h < 5.1 or h >= 18.8 then "Night" elseif h < 6.9 or h >= 17.2 then "Dusk" else "Day"
	if sky:GetAttribute("Shown") ~= name then
		sky:SetAttribute("Shown", name)
		for side, id in SKIES[name] do sky["Skybox" .. side] = "rbxassetid://" .. id end
		sky.CelestialBodiesShown, sky.StarCount = false, 0
	end
	local night = n("night")
	if math.abs(night - Air.night) > .02 or t == 0 then Air.lamps(night) end
end

return Air
