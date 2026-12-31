-- Skyfall Verdict's row for SkillConfig: a storm opens, a ring of swords lands, one giant blade falls, stands and breaks into light.
return {
	["Skyfall Verdict"] = {
		Effect = "SkyfallVerdict", -- ring of swords 1.0-2.1 s, the giant one appears 1.9, falls 3.53, lands 3.75, breaks from 6.2
		Extra = "SkySword",
		ExtraOptions = {
			debris = {
				hit = 3.75,
				core = 3,
				reach = 50,
				orbit = 0,
				blast = 24,
				slabs = 34,
				rim = 1.25,
				scale = 1.1,
				sink = 6.9,
				crushed = 0,
				ground = "4A4650",
				trail = { "FFE4DC", "FF3A44", "2A0A10" },
			},
		},
		Cooldown = 16,
		MinRange = 38,
		MaxRange = 75,
		Hold = 4.4, -- seconds the caster stands still
		Busy = 5.6, -- the next skill may start then: the last big moment is over
		ScreenRange = 480,
		Screen = {
			reach = 360,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.00, 0.00, 0.05, -0.05, "FFF6F4", 0.16 },
				{ 3.10, 0.02, 0.06, -0.04, "FFF6F4", 0.26 },
				{ 3.45, -0.04, 0.12, -0.45, "F0EEF6", 0.16 },
				{ 3.72, -0.02, 0.14, -0.40, "F6F2F8", 0.20 },
				{ 3.76, 0.08, 0.12, -0.10, "FFFAF8", 0.34 },
				{ 4.30, 0.01, 0.10, -0.06, "FAF8FC", 0.24 },
				{ 6.20, 0.00, 0.08, -0.04, "FAF8FC", 0.24 },
				{ 8.60, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = { { at = 3.75, power = 1.6, time = 0.8 } },
			fov = { { at = 3.75, kick = 12, time = 0.45 } },
			hitstops = { { at = 3.77, hold = 0.09 } },
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "4C5268",
				decay = "141826",
				glow = {
					{ 0.4, 0 },
					{ 3.0, 0.35 },
					{ 3.5, 0.15 },
					{ 3.74, 0.2 },
					{ 3.8, 1.1 },
					{ 4.8, 0.55 },
					{ 6.2, 0.4 },
					{ 8.4, 0 },
				},
				glowColor = "7C86A8",
			},
			-- low behind the caster for the ring, look up as the tip comes through, follow it down, then drift round the standing blade
			cine = {
				weight = { { 0, 0 }, { 0.9, 1 }, { 7.0, 1 }, { 8.5, 0 } },
				rig = function(t)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local up, down, round = ease(1.7, 3.0), ease(3.46, 3.8), ease(3.9, 7.4)
					local spot = Vector3.new(26, 15, 92)
						:Lerp(Vector3.new(15, 6, 100), up)
						:Lerp(Vector3.new(22, 9, 92), down)
						:Lerp(Vector3.new(62, 24, 70), round)
					local look = Vector3.new(0, 24, 0)
						:Lerp(Vector3.new(0, 62, 0), up)
						:Lerp(Vector3.new(0, 34, 0), down)
						:Lerp(Vector3.new(0, 31, 0), round)
					return spot, look
				end,
			},
			view = { { 0, 0 }, { 2.8, 6 }, { 3.5, -3 }, { 3.8, 12 }, { 5.2, 4 }, { 8, 0 } },
			rumble = {
				{ 0.8, 0 },
				{ 1.2, 0.25 },
				{ 2.2, 0.3 },
				{ 3.1, 0.4 },
				{ 3.5, 0.08 },
				{ 3.76, 1.9 },
				{ 4.6, 0.6 },
				{ 6.0, 0.12 },
				{ 6.4, 0.3 },
				{ 7.6, 0 },
			},
		},
	},
}
