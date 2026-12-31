-- The fire breath's row for SkillConfig (Kind = "Beam": the server finds the end point the same way), with its camera path.
return {
	["Inferno Breath"] = {
		Kind = "Beam",
		Effect = "InfernoBreath", -- signs 0-1.5 s, inhale to 2.6, one long breath of fire until 6.0
		Extra = "FireBreath",
		ExtraOptions = { blow = 2.6, stop = 6.0 },
		Cooldown = 14,
		MinRange = 70,
		MaxRange = 170,
		Hold = 6.5, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 340,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.30, 0.02, 0.06, 0.00, "FFF1E4", 0.14 },
				{ 2.45, -0.03, 0.12, -0.04, "FFE8D4", 0.16 },
				{ 2.70, 0.03, 0.10, 0.05, "FFF0E0", 0.26 },
				{ 5.90, 0.01, 0.12, 0.08, "FFEEDC", 0.26 },
				{ 6.80, 0.00, 0.10, 0.06, "FFF0E0", 0.18 },
				{ 10.2, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "6A6058",
				decay = "2A1C14",
				glow = {
					{ 1.2, 0 },
					{ 2.4, 0.10 },
					{ 2.8, 0.5 },
					{ 3.6, 0.75 },
					{ 5.9, 0.75 },
					{ 7, 0.4 },
					{ 9, 0.2 },
					{ 10.4, 0 },
				},
				glowColor = "E07A34",
			},
			-- close on the hand signs, creep in for the breath, whip out as the fire leaves, then hold the whole stream in view
			cine = {
				weight = { { 0, 0 }, { 0.45, 1 }, { 8.2, 1 }, { 9.8, 0 } },
				rig = function(t, length, rise)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local air = rise > 26
					local creep, whip, wide, leave = ease(0.2, 2.4), ease(2.35, 3.1), ease(3.3, 5.0), ease(5.8, 8.4)
					local spot = Vector3.new(3.4, 3.4, -7)
						:Lerp(Vector3.new(2.8, 3.7, -4.8), creep)
						:Lerp(Vector3.new(17, 5, 2), whip)
						:Lerp(Vector3.new(60, air and rise * 0.4 or 13, -length * 0.4), wide)
						:Lerp(Vector3.new(74, air and rise * 0.6 or 28, -length * 0.3), leave)
					local look = Vector3.new(0, 3.1, 0)
						:Lerp(Vector3.new(0, 3.5, 0), creep)
						:Lerp(Vector3.new(0, 6, -length * 0.2), whip)
						:Lerp(Vector3.new(0, air and rise * 0.55 or 13, -length * 0.62), wide)
						:Lerp(Vector3.new(0, air and rise or 16, -length * 0.8), leave)
					return spot, look
				end,
			},
			view = { { 0, 0 }, { 2.4, -8 }, { 3.0, 12 }, { 6, 12 }, { 9.6, 0 } },
			rumble = {
				{ 1.5, 0 },
				{ 2.45, 0.10 },
				{ 2.72, 0.9 },
				{ 3.6, 0.65 },
				{ 5.9, 0.6 },
				{ 6.6, 0.15 },
				{ 7.6, 0 },
			},
		},
	},
}
