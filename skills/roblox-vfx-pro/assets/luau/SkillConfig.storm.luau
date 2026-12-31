-- Stormlark Lance's row for SkillConfig: lightning called into one hand, a dash, a lance through the target, a flock, a great strike.
return {
	["Stormlark Lance"] = {
		Kind = "Beam", -- aimed like a beam: from the caster to the first thing in the way
		Height = 3.2, -- aims this far above the floor
		Dash = { at = 2.66, stop = 4.6 }, -- when the caster arrives, and how far short of the target (StormLance.T.hit, StormLance.STOP)
		Effect = "StormlarkLance", -- called down 0.75-1.9 s, dash 2.35, hits 2.66, birds 3.64, great strike 6.0
		Extra = "StormLance",
		ExtraOptions = {
			debris = {
				hit = 6.0,
				core = 6,
				reach = 58,
				orbit = 0,
				blast = 30,
				slabs = 34,
				rim = 1.4,
				scale = 1.1,
				sink = 8.9,
				crushed = 0,
				ground = "5E6066",
				trail = { "EAF4FF", "5C9CFF", "10204A" },
			},
		},
		Cooldown = 16,
		MinRange = 26,
		MaxRange = 70,
		Hold = 4.6, -- seconds the caster stands still
		Busy = 7.2, -- the next skill may start then: the last big moment is over
		ScreenRange = 480,
		Screen = {
			reach = 380,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.50, -0.02, 0.06, -0.10, "EEF3FF", 0.24 },
				{ 2.20, -0.04, 0.10, -0.12, "E6EEFF", 0.30 },
				{ 2.64, -0.03, 0.10, -0.10, "EAF1FF", 0.28 },
				{ 2.70, 0.02, 0.10, -0.06, "F2F7FF", 0.26 },
				{ 3.40, 0.00, 0.08, -0.06, "EEF4FF", 0.24 },
				{ 3.60, -0.06, 0.12, -0.15, "E4ECFA", 0.16 },
				{ 3.66, 0.03, 0.08, -0.06, "F2F7FF", 0.20 },
				{ 4.20, 0.01, 0.08, 0.00, "EEF4FF", 0.28 },
				{ 5.30, 0.00, 0.08, -0.05, "EEF4FF", 0.26 },
				{ 5.95, -0.05, 0.12, -0.20, "DFE8F8", 0.20 },
				{ 6.01, 0.08, 0.10, -0.05, "F6FAFF", 0.34 },
				{ 6.60, 0.03, 0.08, -0.05, "F0F5FF", 0.28 },
				{ 8.50, 0.01, 0.06, -0.08, "F0F5FF", 0.20 },
				{ 10.10, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 0.75, power = 0.25, time = 0.2 },
				{ at = 1.2, power = 0.3, time = 0.2 },
				{ at = 1.56, power = 0.4, time = 0.2 },
				{ at = 1.86, power = 0.5, time = 0.25 },
				{ at = 2.67, power = 0.9, time = 0.3 },
				{ at = 3.65, power = 0.7, time = 0.3 },
				{ at = 6.01, power = 2.0, time = 1.0 },
			},
			hitstops = { { at = 2.69, hold = 0.06 } },
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "606A84",
				decay = "1A1E2C",
				glow = { -- the place lights up with every bolt
					{ 0.74, 0 },
					{ 0.76, 0.5 },
					{ 0.95, 0.05 },
					{ 1.19, 0.06 },
					{ 1.21, 0.6 },
					{ 1.42, 0.08 },
					{ 1.55, 0.08 },
					{ 1.57, 0.7 },
					{ 1.78, 0.1 },
					{ 1.85, 0.1 },
					{ 1.87, 0.8 },
					{ 2.15, 0.1 },
					{ 2.64, 0.1 },
					{ 2.68, 0.6 },
					{ 3.45, 0.4 },
					{ 3.6, 0.1 },
					{ 3.66, 0.6 },
					{ 4.6, 0.25 },
					{ 5.96, 0.08 },
					{ 6.01, 1.6 },
					{ 6.15, 0.7 },
					{ 6.21, 1.2 },
					{ 6.5, 0.5 },
					{ 7.4, 0.3 },
					{ 9.8, 0 },
				},
				glowColor = "7CA8F0",
			},
			-- low and wide so the cloud shows, in to the hand, alongside the dash, back for the lance, up with the flock, wide for the strike
			cine = {
				weight = { { 0, 0 }, { 0.6, 1 }, { 9.0, 1 }, { 10.2, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local function gone(at) -- how far the caster has dashed
						return (length - 4.6) * math.clamp((at - 2.35) / 0.31, 0, 1) ^ 1.35
					end
					local push, side, back, up, drift =
						ease(0.9, 2.05), ease(2.05, 2.42), ease(2.7, 3.3), ease(3.6, 4.9), ease(3.6, 9.4)
					local z = gone(t - 0.05) -- a touch late, so the dash pulls away from the camera
					local round = 0.45 * drift
					local rise = 34 * ease(6.05, 8.0) -- up a little afterwards, to show what is burnt into the floor
					local wide = Vector3.new(math.cos(round) * 114, 9 + rise, -length - 12 + math.sin(round) * 114)
					local spot = Vector3.new(9, 1.7, -15)
						:Lerp(Vector3.new(4.6, 2.2, -6.0), push)
						:Lerp(Vector3.new(9.5, 3.4, 2.5 - z), side)
						:Lerp(Vector3.new(30, 7, 4 - length), back)
						:Lerp(wide, up)
					local look = Vector3.new(-1, 9.5, 0)
						:Lerp(Vector3.new(0.4, 2.6, -0.6), push)
						:Lerp(Vector3.new(0, 3.2, -3 - gone(t)), side)
						:Lerp(Vector3.new(0, 7, -12 - length), back)
						:Lerp(Vector3.new(0, 50 - rise * 0.55, -length - 15), up)
					return spot, look
				end,
			},
			view = {
				{ 0, 0 },
				{ 2.2, -8 },
				{ 2.45, 8 },
				{ 2.9, 2 },
				{ 3.6, -4 },
				{ 3.8, 8 },
				{ 5.0, 2 },
				{ 5.95, -3 },
				{ 6.1, 9 },
				{ 8.0, 2 },
				{ 10.0, 0 },
			},
			rumble = {
				{ 0.4, 0 },
				{ 2.0, 0.22 },
				{ 2.3, 0.05 },
				{ 2.68, 0.7 },
				{ 3.45, 0.7 },
				{ 3.6, 0.1 },
				{ 3.68, 0.5 },
				{ 4.6, 0.15 },
				{ 5.95, 0.1 },
				{ 6.02, 1.8 },
				{ 7.2, 0.6 },
				{ 9.6, 0 },
			},
		},
	},
}
