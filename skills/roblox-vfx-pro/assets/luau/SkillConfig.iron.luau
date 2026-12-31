-- Ironheel's row for SkillConfig: jab, cross, roundhouse, back kick, uppercut, somersault heel.
return {
	["Ironheel"] = {
		Kind = "Beam", -- aimed from the caster to the first thing in the way
		Height = 3.2,
		Dash = { at = 4.34, stop = -9 }, -- IronHeel.T.land; the fight moves 9 studs past the place where the target stood
		Effect = "Ironheel", -- blows .92 1.20 1.62 2.10 2.90 3.80, on the floor 3.94, lands 4.34
		Extra = "IronHeel",
		ExtraOptions = {
			debris = { hit = 3.94, core = 1.5, reach = 24, orbit = 0, blast = 11, slabs = 16, rim = 0.36, scale = 0.36, sink = 6.4, crushed = 0, ground = "5E6066",
				trail = { "FFE2A8", "FF7A24", "5A1C0A" }, thin = 0.35, picture = "rbxassetid://118550155022438", hot = "FF7A34" },
		},
		Cooldown = 10,
		MinRange = 14,
		MaxRange = 60,
		Hold = 5.2, -- seconds the caster stands still
		ScreenRange = 260,
		Screen = {
			reach = 200,
			grade = { -- time, brightness, contrast, saturation, tint, bloom
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 0.50, 0.01, 0.10, -0.08, "FFF6EC", 0.05 },
				{ 3.10, 0.01, 0.12, -0.08, "FFF4E8", 0.06 },
				{ 3.70, 0.02, 0.12, -0.12, "F2F0FF", 0.06 },
				{ 3.95, 0.10, 0.18, 0.00, "FFF2E0", 0.20 },
				{ 4.25, 0.01, 0.12, 0.00, "FFF0DE", 0.10 },
				{ 6.80, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 0.92, power = 0.25, time = 0.15 },
				{ at = 1.20, power = 0.4, time = 0.18 },
				{ at = 1.62, power = 0.6, time = 0.22 },
				{ at = 2.10, power = 0.8, time = 0.28 },
				{ at = 2.90, power = 0.9, time = 0.3 },
				{ at = 3.80, power = 0.6, time = 0.14 },
				{ at = 3.95, power = 1.8, time = 0.6 },
			},
			-- every blow bites for a moment, the heavy ones longer; before the heel falls time slows down
			hitstops = { { at = 0.93, hold = 0.04 }, { at = 1.21, hold = 0.06 }, { at = 1.63, hold = 0.09 }, { at = 2.11, hold = 0.12 }, { at = 2.91, hold = 0.12 }, { at = 3.5, hold = 0.34, scale = 0.3 }, { at = 3.81, hold = 0.08 }, { at = 3.95, hold = 0.09 } },
			sky = { -- the map is dark: enough light to see hands and feet
				weight = { { 0.1, 0 }, { 0.5, 1 }, { 5.4, 1 }, { 6.8, 0 } },
				exposure = 0.55,
				density = 0.3,
				haze = 1,
				color = "8E93A8",
				decay = "4A4C5E",
				glow = { { 0.1, 0 }, { 0.5, 0.42 }, { 5.4, 0.42 }, { 6.8, 0 } },
				glowColor = "B4B8CC",
			},
			-- one long shot from the left side: the camera walks along, never cuts. Low for the throw, down with the heel, then round to the front
			cine = {
				weight = { { 0, 0 }, { 0.45, 1 }, { 5.7, 1 }, { 6.7, 0 } },
				rig = function(t, length)
					local V = Vector3.new
					local KEYS = {
						{ 0.0, V(-6.2, 3.0, -3.5), V(0, 2.9, -1) },
						{ 0.6, V(-6.0, 2.7, -4.5), V(0, 2.8, -1.5) },
						{ 0.92, V(-6.4, 3.0, -length + 0.6), V(0, 3.0, -length + 0.9) },
						{ 1.62, V(-6.6, 2.6, -length - 1.2), V(0, 3.4, -length - 0.2) },
						{ 2.12, V(-6.6, 2.6, -length - 2.0), V(0, 3.0, -length - 1.2) },
						{ 2.75, V(-6.4, 1.6, -length - 8.4), V(0, 3.0, -length - 8.6) },
						{ 2.95, V(-6.8, 1.5, -length - 8.4), V(0, 4.2, -length - 8.8) },
						{ 3.45, V(-7.0, 11.4, -length - 9.0), V(0, 15.2, -length - 10.2) },
						{ 3.78, V(-6.8, 11.2, -length - 9.4), V(0, 14.6, -length - 10.4) },
						{ 3.98, V(-10, 3.6, -length - 8.0), V(0, 3.4, -length - 10.6) },
						{ 4.6, V(-8.0, 3.0, -length - 11.0), V(0, 2.3, -length - 10.2) },
						{ 5.7, V(-7.4, 3.9, -length - 14.8), V(0, 2.3, -length - 10.6) },
					}
					for i = 2, #KEYS do
						local a, b = KEYS[i - 1], KEYS[i]
						if t < b[1] or i == #KEYS then
							local x = math.clamp((t - a[1]) / (b[1] - a[1]), 0, 1)
							x = x * x * (3 - 2 * x)
							return a[2]:Lerp(b[2], x), a[3]:Lerp(b[3], x)
						end
					end
				end,
			},
			view = { { 0, 0 }, { 0.5, -10 }, { 0.9, -4 }, { 2.0, -6 }, { 2.9, 2 }, { 3.75, -4 }, { 3.96, 8 }, { 4.7, -4 }, { 5.7, -10 }, { 6.7, 0 } },
		},
	},
}
