-- Rimebreaker's row for SkillConfig: the blade goes into the ground, frost runs out, a white moment, cuts, crystals, the statues come apart.
return {
	["Rimebreaker"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 3.2,
		Dash = { at = 1.5, stop = 12 }, -- RimeBreaker.T.strike; 12 studs short of the target
		Effect = "Rimebreaker", -- dash 1.32, strike 1.5, white 2.95, cuts 3.0, crystals 3.12-3.5, statues break 4.45, melts 7.1
		Extra = "RimeBreaker",
		Cooldown = 15,
		MinRange = 20,
		MaxRange = 70,
		Hold = 6.6, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 380,
			grade = { -- time, brightness, contrast, saturation, tint, bloom
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.60, -0.02, 0.08, -0.12, "E4EEFF", 0.10 },
				{ 1.30, -0.06, 0.14, -0.25, "D2E2FF", 0.10 },
				{ 1.51, 0.07, 0.10, -0.15, "E6F1FF", 0.26 },
				{ 1.90, -0.01, 0.14, -0.10, "DCEAFF", 0.16 },
				{ 2.70, -0.06, 0.16, -0.35, "CFDDF6", 0.12 }, -- it gets darker and quieter
				{ 2.93, -0.08, 0.18, -0.50, "C8D8F4", 0.12 },
				{ 2.96, 0.62, 0.40, -1.00, "FFFFFF", 0.30 }, -- the white moment
				{ 3.03, 0.50, 0.42, -1.00, "FFFFFF", 0.30 },
				{ 3.14, 0.03, 0.20, -0.30, "DDE9FF", 0.20 },
				{ 3.75, 0.00, 0.16, -0.10, "DCE8FF", 0.16 },
				{ 4.44, -0.02, 0.16, -0.05, "DCE8FF", 0.14 },
				{ 4.50, 0.05, 0.12, 0.00, "F0F6FF", 0.16 },
				{ 5.20, 0.02, 0.10, 0.04, "E8F1FF", 0.16 },
				{ 7.20, 0.00, 0.05, 0.00, "F2F7FF", 0.10 },
				{ 9.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 1.51, power = 1.5, time = 0.5 },
				{ at = 3.14, power = 1.3, time = 0.7 },
				{ at = 4.46, power = 1.6, time = 0.6 },
			},
			hitstops = { { at = 1.53, hold = 0.06 }, { at = 4.47, hold = 0.07 } },
			sky = { -- cold haze over the frozen place
				weight = { { 1.4, 0 }, { 2.2, 0.55 }, { 2.9, 0.7 }, { 3.4, 0.45 }, { 6.6, 0.4 }, { 8.8, 0 } },
				exposure = 0.35,
				density = 0.34,
				haze = 1.6,
				color = "9FB6DC",
				decay = "5C719C",
				glow = { { 0.3, 0 }, { 1.45, 0.1 }, { 1.55, 0.5 }, { 2.4, 0.3 }, { 3.1, 0.7 }, { 4.4, 0.4 }, { 4.5, 0.7 }, { 6.5, 0.35 }, { 8.8, 0 } },
				glowColor = "7FA8E8",
			},
			-- low beside the stance; high, to see the frost run; close and still; behind the caster for the cuts; then slowly up and away
			cine = {
				weight = { { 0, 0 }, { 0.4, 1 }, { 7.4, 1 }, { 8.8, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local there = -(length - 12)
					if t < 2.6 then
						local push, whip, drift = ease(0.2, 1.25), ease(1.30, 1.56), ease(1.5, 2.8)
						return Vector3.new(5.6, 2.2, -7.4)
							:Lerp(Vector3.new(4.0, 1.7, -5.2), push)
							:Lerp(Vector3.new(17 - 3 * drift, 8.5 - 2 * drift, there + 13), whip),
							Vector3.new(0, 2.8, 0):Lerp(Vector3.new(0.2, 2.5, 0), push):Lerp(Vector3.new(-1, 1.6, there - 7), whip)
					elseif t < 2.94 then
						local creep = ease(2.6, 2.94)
						return Vector3.new(-5.2, 1.5, there - 4.2):Lerp(Vector3.new(-4.6, 1.5, there - 3.8), creep), Vector3.new(0.4, 2.1, there + 0.2)
					end
					local creep, away, up = ease(2.94, 4.4), ease(4.36, 5.3), ease(5.2, 7.4)
					return Vector3.new(4.6, 2.5, there + 9)
						:Lerp(Vector3.new(4.0, 2.7, there + 8), creep)
						:Lerp(Vector3.new(-13, 5.0, there + 7), away)
						:Lerp(Vector3.new(-21, 13, there + 17), up),
						Vector3.new(-0.5, 6.5, -length)
							:Lerp(Vector3.new(-0.5, 6.0, -length), creep)
							:Lerp(Vector3.new(1, 4.6, -length), away)
							:Lerp(Vector3.new(1, 3.5, -length), up)
				end,
			},
			view = { { 0, 0 }, { 1.15, -9 }, { 1.32, -12 }, { 1.52, 9 }, { 2.5, 2 }, { 2.59, 0 }, { 2.61, -16 }, { 2.93, -18 }, { 2.95, 8 }, { 4.4, 2 }, { 4.5, 7 }, { 5.6, 0 }, { 8.6, 0 } },
			rumble = { { 0.4, 0 }, { 1.2, 0.05 }, { 1.5, 0.5 }, { 2.0, 0.1 }, { 2.6, 0 }, { 3.1, 0 }, { 3.16, 0.9 }, { 3.8, 0.15 }, { 4.4, 0.05 }, { 4.5, 0.8 }, { 5.6, 0.1 }, { 7, 0 } },
		},
	},
}
