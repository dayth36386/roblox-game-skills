-- Counterflare's row for SkillConfig: a soft flame behind braces the caster, a hard one in front goes straight through the target.
return {
	["Counterflare"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 6, -- aims this far above the floor, so the column rides over it
		Effect = "Counterflare", -- hands light 0.3, brace 0.8, squeeze 1.6, fires 3.05, full power 4.7, stops 6.5
		Extra = "CounterFlare",
		ExtraOptions = {
			debris = {
				hit = 4.7,
				core = 6,
				reach = 58,
				orbit = 0,
				blast = 24,
				slabs = 26,
				rim = 1.2,
				scale = 1.0,
				sink = 9.2,
				crushed = 0,
				ground = "5E6066",
				trail = { "FFE2A8", "FF7A24", "5A1C0A" },
				thin = 0.45,
				picture = "rbxassetid://118550155022438",
				hot = "FF7A34",
			},
		},
		Cooldown = 15,
		MinRange = 70,
		MaxRange = 150,
		Hold = 7.0, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 380,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.80, 0.01, 0.06, 0.00, "FFF2E6", 0.14 },
				{ 2.75, -0.02, 0.10, -0.02, "FFECDC", 0.18 },
				{ 2.95, -0.10, 0.14, -0.15, "FFE6D2", 0.10 },
				{ 3.07, 0.05, 0.10, 0.02, "FFF6EA", 0.20 },
				{ 3.40, -0.02, 0.12, 0.04, "FFF0E0", 0.13 },
				{ 4.62, 0.00, 0.12, 0.04, "FFEEDC", 0.18 },
				{ 4.74, 0.15, 0.12, 0.02, "FFF6EA", 0.42 },
				{ 4.92, -0.03, 0.16, 0.04, "FFF0DE", 0.28 },
				{ 5.30, 0.01, 0.12, 0.06, "FFEEDC", 0.26 },
				{ 6.50, 0.00, 0.10, 0.06, "FFF0E0", 0.20 },
				{ 10.60, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 3.06, power = 1.3, time = 0.5 },
				{ at = 4.71, power = 1.7, time = 0.9 },
			},
			hitstops = { { at = 3.08, hold = 0.05 } },
			sky = {
				weight = { { 0, 0 } },
				exposure = 0,
				density = 0.3,
				haze = 0.6,
				color = "6A6058",
				decay = "2A1C14",
				glow = {
					{ 0.4, 0 },
					{ 1.4, 0.12 },
					{ 2.8, 0.2 },
					{ 2.95, 0.05 },
					{ 3.08, 0.7 },
					{ 4.6, 0.6 },
					{ 4.75, 1.1 },
					{ 6.4, 0.9 },
					{ 7.4, 0.4 },
					{ 9.4, 0.2 },
					{ 10.8, 0 },
				},
				glowColor = "E07A34",
			},
			-- hands catching fire, round to the side for the brace, in to the front palm, whipped back by the shot, wide for full power
			cine = {
				weight = { { 0, 0 }, { 0.45, 1 }, { 9.0, 1 }, { 10.6, 0 } },
				rig = function(t, length)
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					local side, palm, whip, wide, full, leave =
						ease(0.55, 1.35), ease(1.75, 2.75), ease(2.98, 3.4), ease(3.45, 4.5), ease(4.6, 5.3), ease(6.4, 9.0)
					local spot = Vector3.new(3.6, 2.8, -6.5)
						:Lerp(Vector3.new(18, 3.2, 0), side)
						:Lerp(Vector3.new(6.2, 3.2, -6.4), palm)
						:Lerp(Vector3.new(27, 5, -1), whip)
						:Lerp(Vector3.new(62, 13, 6 - length * 0.3), wide)
						:Lerp(Vector3.new(86, 20, -length * 0.42), full)
						:Lerp(Vector3.new(84, 40, -length * 0.25), leave)
					local look = Vector3.new(0, 2.8, 0)
						:Lerp(Vector3.new(0, 3.8, 3.5), side)
						:Lerp(Vector3.new(0, 3.2, -1.8), palm)
						:Lerp(Vector3.new(0, 5, -5), whip)
						:Lerp(Vector3.new(0, 10, -length * 0.55), wide)
						:Lerp(Vector3.new(0, 22, -length * 0.66), full)
						:Lerp(Vector3.new(0, 8, -length * 0.7), leave)
					return spot, look
				end,
			},
			view = { { 0, 0 }, { 2.7, -8 }, { 2.98, -11 }, { 3.2, 13 }, { 4.5, 8 }, { 4.8, 14 }, { 6.4, 8 }, { 9.6, 0 } },
			rumble = {
				{ 0.8, 0 },
				{ 2.7, 0.16 },
				{ 2.95, 0.02 },
				{ 3.08, 1.0 },
				{ 4.6, 0.75 },
				{ 4.76, 1.3 },
				{ 6.4, 0.9 },
				{ 7.0, 0.2 },
				{ 8.4, 0 },
			},
		},
	},
}
