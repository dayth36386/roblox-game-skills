-- The beam skill's row for SkillConfig (Kind = "Beam"), with a camera path for the caster.
return {
	["Azure Torrent"] = {
		Kind = "Beam", -- starts at the caster, ends at the first thing in the way
		Effect = "AzureTorrent", -- charge 0-2.8 s, beam 2.8-5.0, blast at 4.85
		Extra = "EnergyBeam",
		ExtraOptions = {
			hit = 2.8,
			stop = 5.0,
			debris = {
				hit = 4.85,
				core = 14,
				reach = 42,
				orbit = 0,
				blast = 24,
				slabs = 32,
				rim = 1.5,
				scale = 1.1,
				sink = 7.6,
				crushed = 0,
				ground = "5E6066",
				trail = { "E6F8FF", "3C9CFF", "10204A" },
			},
		},
		Cooldown = 12,
		MinRange = 60,
		MaxRange = 170,
		Hold = 5.7, -- seconds the caster stands still
		Busy = 6.3, -- the next skill may start then: the last big moment is over
		ScreenRange = 450,
		Screen = {
			reach = 330,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.00, -0.03, 0.08, -0.05, "EAF3FF", 0.12 },
				{ 2.55, -0.06, 0.14, -0.10, "DCEBFF", 0.20 },
				{ 2.76, -0.12, 0.16, -0.20, "DCEBFF", 0.20 },
				{ 2.84, 0.08, 0.10, 0.00, "F0F8FF", 0.30 },
				{ 3.30, 0.00, 0.10, 0.04, "EAF5FF", 0.22 },
				{ 4.80, 0.00, 0.10, 0.04, "EAF5FF", 0.24 },
				{ 4.90, 0.08, 0.10, 0.00, "F0F8FF", 0.30 },
				{ 5.80, 0.00, 0.08, 0.00, "F2F8FF", 0.18 },
				{ 8.40, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			sky = {
				weight = { { 0, 0 } }, -- the air stays as it is, only the glow is used
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "606A84",
				decay = "1A1E2C",
				glow = {
					{ 0.4, 0 },
					{ 2.5, 0.16 },
					{ 2.76, 0.05 },
					{ 2.86, 0.6 },
					{ 3.4, 0.35 },
					{ 4.8, 0.4 },
					{ 4.92, 1 },
					{ 5.8, 0.6 },
					{ 8, 0 },
				},
				glowColor = "4E9CF0",
			},
			-- charge seen from the front right, one swing out behind the shoulder, then a drift towards the blast
			cine = {
				weight = { { 0, 0 }, { 0.8, 1 }, { 7.3, 1 }, { 8.8, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local push, swing, drift = ease(0.4, 2.6), ease(2.4, 3.2), ease(4.1, 6.2)
					local near = Vector3.new(7.5, 4, -8):Lerp(Vector3.new(4.6, 2.9, -5.4), push)
					local wide = Vector3.new(17, 7.5, 11):Lerp(Vector3.new(58, 22, -length * 0.25), drift)
					local look = Vector3.new(0.5, 2.6, 0)
						:Lerp(Vector3.new(0, 5, -length * 0.2), swing)
						:Lerp(Vector3.new(0, 56, -length), drift)
					return near:Lerp(wide, swing) + Vector3.new(7, 1, 0) * math.sin(math.pi * swing), look
				end,
			},
			view = { { 0, 0 }, { 2.6, -6 }, { 3.2, 10 }, { 6.4, 6 }, { 8.6, 0 } },
			rumble = {
				{ 0.6, 0 },
				{ 2.5, 0.22 },
				{ 2.76, 0.08 },
				{ 2.86, 1.1 },
				{ 3.4, 0.5 },
				{ 4.8, 0.7 },
				{ 4.95, 1.6 },
				{ 5.8, 0.6 },
				{ 7.4, 0 },
			},
		},
	},
}
