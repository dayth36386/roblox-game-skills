-- Maelstrom Palm's row for SkillConfig: a ball of wind in the palm, a dash, a grind, a storm, a cyclone, and a burst in the sky.
return {
	["Maelstrom Palm"] = {
		Kind = "Beam", -- aimed like a beam: from the caster to the first thing in the way
		Height = 3.2, -- aims this far above the floor
		Dash = { at = 2.64, stop = 4.6 }, -- when the caster arrives, and how far short of the target (GyrePalm.T.hit, GyrePalm.STOP)
		Effect = "MaelstromPalm", -- forms 0.3-1.9 s, dash 2.3, hits 2.64, storm 3.8, cyclone 5.1, sky 8.2
		Extra = "GyrePalm",
		ExtraOptions = {
			debris = {
				hit = 3.8,
				core = 12,
				reach = 62,
				orbit = 0,
				blast = 30,
				slabs = 38,
				rim = 1.6,
				scale = 1.2,
				sink = 8.8,
				crushed = 0,
				ground = "5E6066",
				trail = { "E6F8FF", "3C9CFF", "10204A" },
			},
		},
		Cooldown = 16,
		MinRange = 26,
		MaxRange = 70,
		Hold = 5.9, -- seconds the caster stands still
		Busy = 9.0, -- the next skill may start then: the last big moment is over
		ScreenRange = 480,
		Screen = {
			reach = 380,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.20, 0.00, 0.06, -0.25, "F2F6FC", 0.08 },
				{ 2.62, -0.02, 0.10, -0.28, "EEF3FA", 0.10 },
				{ 2.68, 0.03, 0.10, -0.26, "F4F8FF", 0.12 },
				{ 3.40, 0.00, 0.08, -0.26, "F0F4FA", 0.12 },
				{ 3.77, -0.10, 0.12, -0.55, "E8EEF6", 0.10 },
				{ 3.82, 0.05, 0.10, -0.15, "F6FAFF", 0.16 },
				{ 4.60, 0.01, 0.08, -0.12, "F0F4FA", 0.16 },
				{ 7.90, 0.01, 0.08, -0.12, "F0F4FA", 0.16 },
				{ 8.16, -0.10, 0.12, -0.55, "E8EEF6", 0.10 },
				{ 8.22, 0.05, 0.10, -0.12, "F6FAFF", 0.18 },
				{ 9.00, 0.01, 0.06, -0.35, "F0F4FA", 0.12 },
				{ 10.50, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 2.65, power = 0.8, time = 0.3 },
				{ at = 3.81, power = 1.7, time = 0.9 },
				{ at = 8.21, power = 1.4, time = 0.8 },
			},
			hitstops = { { at = 2.67, hold = 0.06 } },
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "606A84",
				decay = "1A1E2C",
				glow = {
					{ 0.4, 0 },
					{ 2.1, 0.16 },
					{ 2.6, 0.12 },
					{ 2.7, 0.35 },
					{ 3.74, 0.1 },
					{ 3.83, 1.0 },
					{ 4.6, 0.5 },
					{ 6.5, 0.5 },
					{ 8.14, 0.35 },
					{ 8.23, 1.3 },
					{ 9.2, 0.5 },
					{ 10.5, 0 },
				},
				glowColor = "4E9CF0",
			},
			-- wide while the wind gathers, in to the ball, alongside the dash, out as it opens, then up with the climbing ball
			cine = {
				weight = { { 0, 0 }, { 0.7, 1 }, { 9.3, 1 }, { 10.6, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local function gone(at) -- how far the caster has dashed
						return (length - 4.6) * math.clamp((at - 2.3) / 0.34, 0, 1) ^ 1.35
					end
					local push, side, fly, up, drift =
						ease(0.7, 2.0), ease(2.02, 2.42), ease(3.7, 4.1), ease(4.7, 6.3), ease(4.0, 9.6)
					local z = gone(t - 0.05) -- a touch late, so the dash pulls away from the camera
					local round = 0.5 * drift -- slow orbit from the side of the storm
					local far = 82 + 46 * up
					local wide = Vector3.new(math.cos(round) * far, 17 - 7 * up, -length - 16 + math.sin(round) * far)
					local spot = Vector3.new(13, 8.5, -17)
						:Lerp(Vector3.new(4.4, 3.4, -6.4), push)
						:Lerp(Vector3.new(9.5, 3.6, 2.5 - z), side)
						:Lerp(wide, fly)
					local look = Vector3.new(0.4, 2.6, -0.5)
						:Lerp(Vector3.new(0, 3.3, -3 - gone(t)), side)
						:Lerp(Vector3.new(0, 15 + 57 * up + 16 * ease(7.0, 8.6), -length - 24 + 5 * up), fly)
					return spot, look
				end,
			},
			view = {
				{ 0, 0 },
				{ 2.1, -8 },
				{ 2.4, 8 },
				{ 2.8, 0 },
				{ 3.7, -6 },
				{ 3.95, 12 },
				{ 5.2, 4 },
				{ 8.1, 2 },
				{ 8.35, 12 },
				{ 10.4, 0 },
			},
			rumble = {
				{ 0.5, 0 },
				{ 2.0, 0.2 },
				{ 2.26, 0.05 },
				{ 2.66, 0.6 },
				{ 3.5, 0.8 },
				{ 3.75, 0.1 },
				{ 3.83, 1.7 },
				{ 4.7, 0.6 },
				{ 6.0, 0.7 },
				{ 8.1, 0.4 },
				{ 8.22, 1.5 },
				{ 9.4, 0.4 },
				{ 10.4, 0 },
			},
		},
	},
}
