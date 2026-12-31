-- The thrown star's row for SkillConfig (Kind = "Beam": the server finds the end point the same way), with its camera path.
return {
	["Genesis Star"] = {
		Kind = "Beam",
		Effect = "GenesisStar", -- gather 0-4.8 s, flight to 6.1, grinds until 7.2, burst
		Extra = "StarBomb",
		ExtraOptions = {
			throw = 4.8,
			land = 6.1,
			boom = 7.2,
			debris = {
				{
					hit = 6.1,
					core = 5,
					reach = 40,
					orbit = 0,
					blast = 14,
					slabs = 26,
					rim = 1.1,
					scale = 0.9,
					sink = 7.3,
					crushed = 0,
					ground = "5E6066",
					trail = { "E6F8FF", "3C9CFF", "10204A" },
				},
				{
					hit = 7.2,
					core = 16,
					reach = 62,
					orbit = 0,
					blast = 30,
					slabs = 40,
					rim = 1.4,
					scale = 1.4,
					sink = 10.6,
					crushed = 0,
					ground = "5E6066",
					trail = { "E6F8FF", "3C9CFF", "10204A" },
					air = true,
				},
			},
		},
		Cooldown = 18,
		MinRange = 80,
		MaxRange = 180,
		Hold = 5.8, -- seconds the caster stands still
		Busy = 8.4, -- the next skill may start then: the last big moment is over
		ScreenRange = 520,
		Screen = {
			reach = 380,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.20, -0.04, 0.08, -0.08, "E4EEFF", 0.14 },
				{ 4.20, -0.05, 0.12, -0.06, "E0EEFF", 0.24 },
				{ 4.75, -0.10, 0.15, -0.15, "DCEBFF", 0.22 },
				{ 5.00, 0.02, 0.10, 0.00, "EEF7FF", 0.26 },
				{ 6.10, 0.06, 0.10, 0.00, "F0F8FF", 0.30 },
				{ 6.95, -0.02, 0.14, -0.05, "E4F2FF", 0.28 },
				{ 7.12, -0.16, 0.20, -0.25, "D8E8FF", 0.16 },
				{ 7.22, 0.14, 0.10, 0.00, "F4FAFF", 0.38 },
				{ 8.20, 0.02, 0.08, 0.00, "F2F8FF", 0.22 },
				{ 11.2, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "606A84",
				decay = "1A1E2C",
				glow = {
					{ 0.5, 0 },
					{ 4.2, 0.42 },
					{ 4.75, 0.3 },
					{ 5.9, 0.4 },
					{ 6.12, 0.75 },
					{ 6.9, 0.6 },
					{ 7.12, 0.2 },
					{ 7.24, 1.2 },
					{ 8.4, 0.7 },
					{ 11, 0 },
				},
				glowColor = "5AA4F0",
			},
			-- close on the raised arms, pull back low so the ball towers, swing behind for the throw, then chase it
			cine = {
				weight = { { 0, 0 }, { 0.9, 1 }, { 9.8, 1 }, { 11.4, 0 } },
				rig = function(t, length, rise)
					local air = rise > 26 -- aimed at the sky: look up at the ball
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local pull, swing, chase, leave = ease(0.9, 3.2), ease(3.7, 5.0), ease(4.9, 6.4), ease(6.9, 9.0)
					local spot = Vector3.new(4.5, 2.6, -8)
						:Lerp(Vector3.new(22, 2.5, -31), pull)
						:Lerp(Vector3.new(30, 17, 44), swing)
						:Lerp(Vector3.new(56, air and rise * 0.5 or 13, -length * 0.52), chase)
						:Lerp(Vector3.new(116, air and rise * 0.6 or 30, -length * 0.3), leave)
					local look = Vector3.new(0, 5, 0)
						:Lerp(Vector3.new(0, 15.5, 0), pull)
						:Lerp(Vector3.new(0, 16, -length * 0.3), swing)
						:Lerp(Vector3.new(0, air and rise or 15, -length), chase)
						:Lerp(Vector3.new(0, air and rise or 60, -length), leave)
					return spot + Vector3.new(14, 0, 0) * math.sin(math.pi * swing), look
				end,
			},
			view = { { 0, 0 }, { 3, 8 }, { 4.6, 4 }, { 5.2, 14 }, { 7.1, 6 }, { 7.6, 16 }, { 11, 0 } },
			rumble = {
				{ 0.8, 0 },
				{ 4.2, 0.28 },
				{ 4.75, 0.12 },
				{ 4.95, 0.8 },
				{ 5.9, 0.4 },
				{ 6.14, 1.5 },
				{ 6.5, 0.7 },
				{ 7.08, 1.0 },
				{ 7.26, 2.2 },
				{ 8.4, 0.8 },
				{ 10, 0 },
			},
		},
	},
}
