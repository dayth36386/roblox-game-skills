-- Moonsever's row for SkillConfig: one draw of a katana, the world stops, the cuts open, the guard clicks, everything comes apart.
return {
	["Moonsever"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 3.2,
		Dash = { at = 1.56, stop = -11 }, -- below zero: through the target and that far beyond (MoonSever.T.past, MoonSever.BEYOND)
		Effect = "Moonsever", -- glint 0.95, draw 1.4, cuts 1.82-2.6, on one knee 2.85, click 4.85, breaks 4.93
		Extra = "MoonSever",
		Cooldown = 16,
		MinRange = 30,
		MaxRange = 70,
		Hold = 7.0, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 380,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.60, -0.01, 0.06, -0.15, "ECF0FF", 0.10 },
				{ 1.36, -0.05, 0.12, -0.30, "DCE4FA", 0.10 },
				{ 1.44, 0.10, 0.10, -0.20, "E6E0FF", 0.30 }, -- the flash of the draw is violet
				{ 1.62, -0.02, 0.16, -0.20, "C8CCFF", 0.18 },
				{ 1.82, 0.00, 0.16, -0.45, "D0D8FF", 0.14 },
				{ 2.55, 0.00, 0.14, -0.80, "DCE4FA", 0.12 },
				{ 2.74, 0.10, -0.06, -1.00, "C6D4EE", 0.06 }, -- all colour is gone
				{ 4.84, 0.10, -0.04, -1.00, "C6D4EE", 0.06 },
				{ 4.94, 0.10, 0.02, -0.30, "D9C6FF", 0.16 }, -- and comes back at once
				{ 5.16, 0.06, 0.04, -0.05, "DECFFF", 0.14 },
				{ 5.70, 0.05, 0.06, 0.05, "E8E4FF", 0.16 },
				{ 7.00, 0.02, 0.05, 0.00, "EEF0FF", 0.12 },
				{ 9.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 1.44, power = 0.8, time = 0.22 },
				{ at = 4.94, power = 2.2, time = 0.9 },
			},
			hitstops = { { at = 4.95, hold = 0.08 } },
			sky = { -- the grey world is a fog that everything stands in
				weight = { { 2.55, 0 }, { 2.78, 1 }, { 4.86, 1 }, { 5.0, 0.25 }, { 6.6, 0 } },
				exposure = 0.7,
				density = 0.46,
				haze = 2.4,
				color = "AEB6C4",
				decay = "7C8494",
				glow = {
					{ 0.3, 0 },
					{ 1.36, 0.06 },
					{ 1.44, 0.7 },
					{ 1.7, 0.16 },
					{ 2.5, 0.24 },
					{ 2.78, 0.62 },
					{ 4.84, 0.56 },
					{ 4.94, 0.95 },
					{ 5.5, 0.6 },
					{ 7.0, 0.25 },
					{ 9.0, 0 },
				},
				glowColor = "AEB0E4",
			},
			-- low in front of the stance; aside, wide, for the storm; then the caster large on the left with the target behind, and still
			cine = {
				weight = { { 0, 0 }, { 0.4, 1 }, { 7.6, 1 }, { 9.0, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					if t < 2.72 then
						local push, whip, drift = ease(0.3, 1.2), ease(1.36, 1.6), (t - 2) * 0.1
						local round = Vector3.new(math.cos(drift) * 25, 3.6 + 2 * drift, -length + math.sin(drift) * 25)
						return Vector3.new(-5.4, 2.6, -8.0):Lerp(Vector3.new(-3.6, 2.5, -4.6), push):Lerp(round, whip),
							Vector3.new(0, 3.0, 0)
								:Lerp(Vector3.new(-0.6, 2.3, -0.5), push)
								:Lerp(Vector3.new(0, 8.5, -length), whip)
					end
					local there = -length - 11
					local creep, away = ease(2.7, 4.8), ease(5.1, 7.0)
					return Vector3.new(-9.4, 1.9, there - 6.6)
						:Lerp(Vector3.new(-8.6, 1.7, there - 5.8), creep)
						:Lerp(Vector3.new(-11, 3.4, there - 11), away),
						Vector3.new(4.6, 3.6, there + 6)
							:Lerp(Vector3.new(4.3, 3.3, there + 6), creep)
							:Lerp(Vector3.new(3, 5.5, there + 6), away)
				end,
			},
			view = {
				{ 0, 0 },
				{ 1.2, -10 },
				{ 1.38, -12 },
				{ 1.52, 10 },
				{ 2.6, 3 },
				{ 2.71, 0 },
				{ 2.73, -14 },
				{ 4.8, -19 },
				{ 4.98, 16 },
				{ 5.8, 4 },
				{ 8.4, 0 },
			},
			rumble = {
				{ 0.4, 0 },
				{ 1.3, 0.06 },
				{ 1.44, 0.4 },
				{ 2.6, 0.12 },
				{ 2.8, 0 },
				{ 4.9, 0 },
				{ 4.96, 1.5 },
				{ 6.0, 0.4 },
				{ 7.6, 0 },
			},
		},
	},
}
