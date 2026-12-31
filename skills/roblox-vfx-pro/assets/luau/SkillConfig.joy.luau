-- Joyquake's row for SkillConfig: heartbeats, a white cartoon burst, a leap in front of the sun, and a giant rubber fist out of the storm.
return {
	["Joyquake"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 3.2,
		Effect = "Joyquake", -- heart 0.35/0.85/1.25, burst 1.55, leap 2.5, arm 3.55, fist 4.05, hit 5.15, shrinks 6.35, figures pop up 6.72, lands 7.7
		Extra = "JoyQuake",
		Cooldown = 16,
		MinRange = 36,
		MaxRange = 75,
		Hold = 8.6, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 420,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.35, -0.04, 0.10, -0.25, "E6E0FF", 0.10 },
				{ 1.30, -0.06, 0.16, -0.35, "E6DCFF", 0.15 },
				{ 1.54, -0.08, 0.20, -0.40, "FFE0E6", 0.20 },
				{ 1.58, 0.06, 0.06, 0.05, "FFFFFF", 0.10 },
				{ 1.85, 0.00, 0.10, 0.12, "FFFFFF", 0.12 },
				{ 2.70, 0.02, 0.10, 0.22, "FFFDF2", 0.12 },
				{ 3.55, 0.02, 0.10, 0.22, "FFFDF2", 0.12 },
				{ 3.95, -0.03, 0.14, 0.12, "D8DCFF", 0.12 },
				{ 4.90, -0.03, 0.18, 0.12, "D8DCFF", 0.12 },
				{ 5.15, 0.00, 0.12, 0.10, "FFFFFF", 0.12 },
				{ 5.18, 0.06, 0.10, 0.00, "F2F8FF", 0.12 },
				{ 5.45, 0.02, 0.12, 0.16, "F4F8FF", 0.14 },
				{ 8.00, 0.00, 0.06, 0.10, "FFFFFF", 0.08 },
				{ 9.60, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 0.35, power = 0.25, time = 0.25 },
				{ at = 0.85, power = 0.40, time = 0.25 },
				{ at = 1.25, power = 0.55, time = 0.25 },
				{ at = 1.55, power = 1.4, time = 0.5 },
				{ at = 4.05, power = 0.9, time = 0.4 },
				{ at = 5.15, power = 3.4, time = 1.0 },
				{ at = 7.7, power = 0.4, time = 0.25 },
			},
			hitstops = { { at = 1.60, hold = 0.06 }, { at = 5.19, hold = 0.13 } },
			sky = { -- the night turns into a drawn, saturated blue
				weight = { { 1.54, 0 }, { 1.75, 0.35 }, { 2.5, 0.8 }, { 2.9, 1 }, { 3.6, 1 }, { 4.1, 0.42 }, { 5.1, 0.42 }, { 5.3, 0.7 }, { 8.0, 0.5 }, { 9.4, 0 } },
				exposure = 0.12,
				density = 0.2,
				haze = 0,
				color = "3F7BFF",
				decay = "2A3FC8",
				glow = {
					{ 0.2, 0 },
					{ 1.5, 0.05 },
					{ 1.57, 0.6 },
					{ 2.2, 0.55 },
					{ 3.5, 0.55 },
					{ 4.1, 0.25 },
					{ 5.12, 0.25 },
					{ 5.17, 0.7 },
					{ 6.0, 0.55 },
					{ 8.0, 0.5 },
					{ 9.6, 0 },
				},
				glowColor = "B9C8FF",
			},
			cine = {
				weight = { { 0, 0 }, { 0.3, 1 }, { 8.0, 1 }, { 9.2, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					if t < 2.42 then -- in his face, then thrown back by the burst
						local push, back = ease(0.2, 1.4), 1 - (1 - math.clamp((t - 1.55) / 0.4, 0, 1)) ^ 3
						return Vector3.new(3.4, 1.7, -8.2):Lerp(Vector3.new(2.2, 1.6, -5.6), push):Lerp(Vector3.new(2.6, 1.3, -8.4), back),
							Vector3.new(0, 2.7, 0):Lerp(Vector3.new(0, 2.3, 0), push):Lerp(Vector3.new(0, 3.9, 0), back)
					elseif t < 3.62 then -- from the ground, against the sun
						local up = 1 - (1 - math.clamp((t - 2.5) / 0.55, 0, 1)) ^ 2.4
						return Vector3.new(9, 2.4, -21):Lerp(Vector3.new(7.8, 3.6, -17.5), ease(2.5, 3.6)),
							Vector3.new(0, 5, 0):Lerp(Vector3.new(0, 23.5, 0), up)
					elseif t < 4.86 then -- under the fist
						local rise = ease(3.62, 4.3)
						return Vector3.new(17, 2.2, -length - 27):Lerp(Vector3.new(15, 1.8, -length - 24), ease(3.6, 4.8)),
							Vector3.new(0, 30, -length * 0.35):Lerp(Vector3.new(0, 31, -length + 2), rise)
					end
					local far = 1 - (1 - math.clamp((t - 5.15) / 0.8, 0, 1)) ^ 3
					local near, home = ease(6.2, 6.75), ease(7.05, 7.6) -- to the flattened figures, then to the caster
					return Vector3.new(66, 7, -length - 32)
						:Lerp(Vector3.new(82, 12, -length - 38), far)
						:Lerp(Vector3.new(13, 4.5, -length - 22), near)
						:Lerp(Vector3.new(4.6, 2.6, -10), home),
						Vector3.new(0, 22, -length + 6)
							:Lerp(Vector3.new(0, 23, -length + 8), far)
							:Lerp(Vector3.new(0, 6.5, -length + 4), near)
							:Lerp(Vector3.new(0, 3.4, 0), home)
				end,
			},
			view = {
				{ 0, 0 },
				{ 0.34, -6 },
				{ 0.40, -13 },
				{ 0.6, -8 },
				{ 0.84, -9 },
				{ 0.90, -17 },
				{ 1.1, -11 },
				{ 1.24, -12 },
				{ 1.30, -22 },
				{ 1.54, -20 },
				{ 1.64, 10 },
				{ 2.3, 4 },
				{ 2.42, 0 },
				{ 2.6, 10 },
				{ 3.2, -14 },
				{ 3.61, -20 },
				{ 3.63, 8 },
				{ 4.85, 6 },
				{ 4.87, -4 },
				{ 5.14, -8 },
				{ 5.2, 12 },
				{ 6.0, 4 },
				{ 6.7, -8 },
				{ 7.6, 0 },
			},
			rumble = {
				{ 1.25, 0 },
				{ 1.5, 0.22 },
				{ 1.6, 0.5 },
				{ 2.2, 0.05 },
				{ 3.6, 0.05 },
				{ 4.05, 0.45 },
				{ 4.7, 0.25 },
				{ 4.82, 0 },
				{ 5.12, 0.1 },
				{ 5.2, 1.6 },
				{ 6.3, 0.2 },
				{ 7.0, 0 },
			},
		},
	},
}
