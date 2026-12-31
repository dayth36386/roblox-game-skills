-- Fangrush's row for SkillConfig: a look, ten blows, thrown through a tunnel of light, driven back into the ground.
return {
	["Fangrush"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 3.2,
		Dash = { at = 1.45, stop = 3.4 }, -- FangRush.T.hits[1] and FangRush.REACH
		Effect = "Fangrush", -- dash 1.0, blows 1.45-2.7, thrown 2.95, wipe 3.92, kick 4.72, ground 4.86, calm 5.5
		Extra = "FangRush",
		Cooldown = 14,
		MinRange = 18,
		MaxRange = 60,
		Hold = 6.4, -- seconds the caster stands still
		ScreenRange = 420,
		Screen = {
			reach = 320,
			grade = { -- time, brightness, contrast, saturation, tint, bloom. No flash per blow: ten in a second would hurt the eyes
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.80, -0.02, 0.10, 0.02, "EAF2FF", 0.08 },
				{ 1.44, -0.03, 0.14, 0.05, "DCEBFF", 0.10 },
				{ 1.47, 0.10, 0.18, 0.08, "E8F5FF", 0.20 },
				{ 1.70, 0.02, 0.05, -0.28, "EEF5FF", 0.06 },
				{ 2.90, 0.01, 0.06, -0.28, "EAF2FF", 0.06 },
				{ 2.96, 0.14, 0.20, 0.05, "F0FAFF", 0.24 },
				{ 3.20, 0.00, 0.10, 0.00, "E2F2FF", 0.08 },
				{ 3.90, 0.02, 0.10, 0.00, "E8F5FF", 0.08 },
				{ 4.05, 0.03, 0.02, -0.42, "EAF1FF", 0.08 },
				{ 4.70, 0.02, 0.06, -0.42, "E4EDFF", 0.10 },
				{ 4.87, 0.16, 0.22, 0.02, "F4FBFF", 0.24 },
				{ 5.10, 0.02, 0.14, 0.05, "E6F4FF", 0.14 },
				{ 5.60, 0.02, 0.08, 0.03, "F2F8FF", 0.10 },
				{ 8.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 1.46, power = 0.9, time = 0.25 },
				{ at = 1.80, power = 0.5, time = 0.2 },
				{ at = 2.22, power = 0.5, time = 0.2 },
				{ at = 2.60, power = 0.6, time = 0.2 },
				{ at = 2.96, power = 1.6, time = 0.45 },
				{ at = 3.53, power = 0.8, time = 0.25 },
				{ at = 4.87, power = 2.2, time = 0.7 },
			},
			hitstops = { { at = 1.47, hold = 0.05 }, { at = 2.97, hold = 0.08 }, { at = 4.88, hold = 0.09 } },
			sky = { -- the world sinks into deep blue until the target is back on the ground
				weight = { { 1.2, 0 }, { 1.5, 1 }, { 4.9, 1 }, { 5.7, 0.25 }, { 7.6, 0 } },
				exposure = 0.1,
				density = 0.62,
				haze = 3,
				color = "3A5480",
				decay = "22355A",
				glow = { { 1.2, 0 }, { 1.5, 0.5 }, { 3.1, 0.6 }, { 4.8, 0.5 }, { 4.9, 0.9 }, { 5.8, 0.35 }, { 7.6, 0 } },
				glowColor = "8FA8CC",
			},
			-- the face; beside the two; along with the flight; under the turn; straight down on the slam; low beside it; the face again
			cine = {
				weight = { { 0, 0 }, { 0.3, 1 }, { 7.05, 1 }, { 7.7, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local V = Vector3.new
					if t < 1.02 then
						local k = ease(0.1, 1.02)
						return V(2.2, 3.3, -3.6):Lerp(V(1.7, 3.5, -2.8), k), V(-0.7, 3.7, 0):Lerp(V(-0.45, 3.75, 0), k)
					elseif t < 1.4 then -- the hand goes by close to the lens
						local z = -(length - 3.4) * math.clamp((t - 1.0) / 0.39, 0, 1) ^ 1.6
						return V(3.6, 3.6, z - 3.4), V(-1.5, 3.7, z - 1.2)
					elseif t < 3.08 then
						local up, k, back = 1 - (1 - math.clamp((t - 1.45) / 0.49, 0, 1)) ^ 2.2, ease(1.4, 2.8), ease(2.92, 3.06)
						return V(11, 4 + 6.4 * up, -(length - 0.6)):Lerp(V(9.4, 10.6, -(length + 0.9)), k):Lerp(V(15, 12, -(length + 7)), back), V(0, 3.4 + 8 * up, -(length - 1.3)):Lerp(V(0, 11.7, -(length + 1)), k):Lerp(V(0, 13, -(length + 8)), back)
					elseif t < 3.92 then -- FangRush's path: out(x, 1.9) from 3.2 on, 12 up to 38 on, 22 up
						local x = math.clamp((t - 2.95) / 1.32, 0, 1)
						local k = 1 - (1 - x) ^ 1.9
						local at = V(0, 11.9 + 10 * k + 3 * math.sin(math.pi * k), -(length + 3.2 + 34.8 * k) + 2.2)
						local swing = ease(3.1, 3.92)
						return at + V(10.5 - 2 * swing, 0.6 - 3 * swing, 1.5 - 5 * swing), at
					elseif t < 4.74 then
						local k = ease(3.92, 4.7)
						return V(13, 19, -(length + 36)):Lerp(V(11.5, 20, -(length + 34)), k), V(0, 26.5, -(length + 37)):Lerp(V(0, 25, -(length + 37.4)), k)
					elseif t < 5.34 then
						local k = ease(4.86, 5.34)
						return V(1.5, 19, -(length - 6)):Lerp(V(3, 22, -(length - 8)), k), V(0, 0, -length)
					elseif t < 6.35 then
						local k = ease(5.34, 6.35)
						return V(15.5, 2.1, -(length - 11)):Lerp(V(13, 2.7, -(length - 12)), k), V(0, 3.6, -(length + 1)):Lerp(V(0, 3.2, -(length - 1)), k)
					end
					local k = ease(6.35, 7.4)
					return V(2.5, 4.3, -(length - 3.4) - 3.5):Lerp(V(2.0, 4.1, -(length - 3.4) - 2.9), k), V(-0.45, 3.0, -(length - 3.4)) -- from above, over the one that lies there; it stands up only when the camera has left
				end,
			},
			view = { { 0, 0 }, { 0.3, -14 }, { 0.99, -18 }, { 1.02, 12 }, { 1.39, 14 }, { 1.42, -4 }, { 2.88, -8 }, { 2.98, 8 }, { 3.4, 12 }, { 3.92, 14 }, { 3.95, -6 }, { 4.7, -4 }, { 4.75, 4 }, { 5.33, 0 }, { 5.36, -4 }, { 6.33, -8 }, { 6.36, -16 }, { 7.05, -14 }, { 7.7, 0 } },
			rumble = { { 0.9, 0 }, { 1.1, 0.25 }, { 1.45, 0.12 }, { 2.9, 0.16 }, { 3.0, 0.4 }, { 3.9, 0.3 }, { 4.05, 0.03 }, { 4.8, 0.05 }, { 4.88, 0.6 }, { 5.6, 0.08 }, { 6.4, 0 } },
		},
	},
}
--[[ rows for the shared files, if this skill is wanted
DummyHit:
	["Fangrush"] = { near = 22, hit = 4.87, shake = 0.2, drag = 7, lean = 0.5, fall = 5.05, back = 7.0 }, -- the one in the middle belongs to FangRush
SkillSoundCues:
skills["Fangrush"] = many({ -- dash 1.0, ten blows 1.45-2.7, thrown 2.95, caught 3.52, wipe 3.92, kick 4.72, ground 4.86, calm 5.5
	{ 0.05, "air", 0.45, 1.1, on = "self", stop = 1.0, rise = 0.3, fade = 0.1 },
	{ 0.4, "phaseUp", 0.4, 1.5, on = "self", cut = 1.0, fade = 0.08 },
	{ 1.0, "energyBlast", 0.6, 1.3, on = "self" },
	{ 1.02, "swoosh", 0.9, 1.1, on = "self" },
	{ 1.45, "sonic", 0.6, 1.2 },
	{ 2.72, "gulp", 0.5, 1.6, cut = 2.94, fade = 0.03 },
	{ 2.95, "sonic", 0.9, 0.95 },
	{ 2.95, "magicHit", 0.9, 0.8 },
	{ 2.96, "sever", 0.6, 0.8 },
	{ 3.0, "plasma", 0.55, 1.25, stop = 3.9, rise = 0.1, fade = 0.08 },
	{ 3.05, "arcs", 0.5, 1.1, cut = 3.9, fade = 0.1 },
	{ 3.52, "magicHit", 0.7, 1.1 },
	{ 3.9, "heavySwing", 0.8, 0.8 },
	{ 4.05, "swoosh", 0.7, 1.35 },
	{ 4.24, "swoosh", 0.7, 1.5 },
	{ 4.43, "swoosh", 0.7, 1.7 },
	{ 4.72, "magicHit", 0.8, 0.9 },
	{ 4.86, "quake", 1.0, 0.9 },
	{ 4.87, "sonicLong", 0.9, 0.85 },
	{ 4.88, "rockBig", 0.7, 0.9 },
	{ 5.0, "rubble", 0.5, 1.0, cut = 6.8, fade = 0.8 },
}, 10, function(i) -- the blows get a little higher and faster, never twice the same
	local at = ({ 1.45, 1.63, 1.79, 1.94, 2.08, 2.21, 2.34, 2.46, 2.58, 2.70 })[i]
	return { at, i % 3 == 0 and "magicHit" or i % 2 == 0 and "plate" or "thump", 0.6 + 0.02 * i, 1.0 + 0.04 * i + (i % 2) * 0.12 }
end)
]]
