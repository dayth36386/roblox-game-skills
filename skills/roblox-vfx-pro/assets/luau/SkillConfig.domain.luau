-- The domain's row for SkillConfig (Kind = "Beam" only because it gives the ground under the caster and holds them), with its camera path.
return {
	["Still Meridian"] = {
		Kind = "Beam",
		Effect = "StillMeridian", -- bead 0-2 s, dome open 3.35, time stops 5.6, cracks 10.5, shatters 11.6
		Extra = "StillDomain",
		ExtraOptions = { radius = 200 },
		Cooldown = 22,
		MinRange = 20,
		MaxRange = 60,
		Hold = 6.0, -- seconds the caster stands still
		Busy = 12.6, -- the next skill may start then: the last big moment is over
		ScreenRange = 420,
		Screen = {
			reach = 320,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.60, -0.04, 0.10, -0.35, "E8F4F0", 0.10 },
				{ 1.98, -0.08, 0.16, -0.60, "DCEFEA", 0.10 },
				{ 2.06, 0.03, 0.08, -0.25, "F0FFF8", 0.25 },
				{ 3.30, 0.00, 0.08, 0.05, "FFF6EE", 0.20 },
				{ 5.56, 0.00, 0.08, 0.08, "FFF6EE", 0.20 },
				{ 5.64, 0.14, 0.05, -0.65, "E6FFF6", 0.40 },
				{ 6.40, -0.02, 0.12, -0.28, "E2F4F2", 0.18 },
				{ 9.95, -0.02, 0.12, -0.28, "E2F4F2", 0.18 },
				{ 10.5, 0.00, 0.10, 0.05, "FFF4E8", 0.24 },
				{ 11.55, 0.04, 0.12, -0.05, "FFF8F0", 0.34 },
				{ 11.64, 0.20, 0.05, -0.25, "FFFFFF", 0.45 },
				{ 12.3, 0.02, 0.04, 0.00, "FFFFFF", 0.16 },
				{ 13.8, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			-- watch the bead fall, back off so the dome swallows the camera, swing round behind the caster for the view
			cine = {
				weight = { { 0, 0 }, { 0.5, 1 }, { 7.0, 1 }, { 8.2, 0 } },
				rig = function(t)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local sink, away, round, creep = ease(1.2, 1.95), ease(1.95, 2.75), ease(2.95, 4.7), ease(4.6, 8.0)
					local spot = Vector3.new(2.6, 3.6, -6.6)
						:Lerp(Vector3.new(2.4, 1.7, -7.4), sink)
						:Lerp(Vector3.new(15, 5.5, -22), away)
						:Lerp(Vector3.new(7.5, 3.0, 15), round)
						:Lerp(Vector3.new(4.5, 2.2, 11.5), creep)
					local look = Vector3.new(0, 3.2, -0.6)
						:Lerp(Vector3.new(0, 1.7, -1.0), sink)
						:Lerp(Vector3.new(0, 4.5, 0), away)
						:Lerp(Vector3.new(0, 14, -60), round)
						:Lerp(Vector3.new(0, 15, -60), creep)
					return spot, look
				end,
			},
			view = { { 0, 0 }, { 1.9, -10 }, { 2.8, 10 }, { 4.8, 14 }, { 7.0, 14 }, { 8.2, 6 }, { 11.6, 10 }, { 13.6, 0 } },
			rumble = {
				{ 1.95, 0 },
				{ 2.05, 0.9 },
				{ 3.2, 0.45 },
				{ 3.7, 0 },
				{ 10.4, 0 },
				{ 11.5, 0.6 },
				{ 11.66, 1.5 },
				{ 12.4, 0.3 },
				{ 13.2, 0 },
			},
			shakes = { { at = 5.6, power = 1.0, time = 0.3 } },
		},
	},
}
