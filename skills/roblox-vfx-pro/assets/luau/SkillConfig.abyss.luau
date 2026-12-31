-- Abyss Torrent's row for SkillConfig: a beam of darkness with a clawed front, a second push, a ball that eats the light, a burst of thorns.
return {
	["Abyss Torrent"] = {
		Kind = "Beam", -- starts at the caster, ends at the first thing in the way
		Effect = "AbyssTorrent", -- swallows 0.55/1.35/2.15, quiet 3.1, fire 3.4, bite 3.95, second push 4.9, eats 6.1, burst 7.3, figures back 10.0
		Extra = "AbyssBeam",
		Cooldown = 18,
		MinRange = 60,
		MaxRange = 150,
		Hold = 8.2, -- seconds the caster stands still
		ScreenRange = 480,
		Screen = {
			reach = 420,
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
				{ 1.20, -0.03, 0.12, -0.10, "EADCFF", 0.15 },
				{ 3.05, -0.05, 0.20, -0.15, "E4D0FF", 0.25 },
				{ 3.20, -0.12, 0.25, -0.55, "D8C8FF", 0.10 },
				{ 3.38, -0.14, 0.30, -0.70, "D8C8FF", 0.05 },
				{ 3.42, 0.05, 0.22, 0.00, "F6E6FF", 0.35 },
				{ 3.70, 0.00, 0.16, 0.10, "F0E0FF", 0.25 },
				{ 4.88, 0.00, 0.16, 0.10, "F0E0FF", 0.25 },
				{ 4.95, 0.04, 0.20, 0.15, "FFDCEC", 0.40 },
				{ 6.10, 0.00, 0.18, 0.12, "FFE0F0", 0.30 },
				{ 6.90, -0.05, 0.22, -0.10, "E4D0FF", 0.20 },
				{ 7.28, -0.16, 0.30, -0.70, "D8C8FF", 0.05 },
				{ 7.33, 0.06, 0.24, 0.00, "FBF0FF", 0.45 },
				{ 7.80, 0.00, 0.16, 0.08, "F0E0FF", 0.30 },
				{ 9.60, 0.00, 0.08, 0.00, "F6EEFF", 0.12 },
				{ 11.4, 0.00, 0.00, 0.00, "FFFFFF", 0.00 },
			},
			shakes = {
				{ at = 0.55, power = 0.2, time = 0.25 },
				{ at = 1.35, power = 0.35, time = 0.3 },
				{ at = 2.15, power = 0.55, time = 0.3 },
				{ at = 3.40, power = 1.8, time = 0.5 },
				{ at = 3.95, power = 1.2, time = 0.4 },
				{ at = 4.90, power = 2.2, time = 0.6 },
				{ at = 7.30, power = 3.6, time = 1.1 },
			},
			hitstops = { { at = 3.44, hold = 0.06 }, { at = 7.34, hold = 0.12 } },
			sky = {
				weight = { { 0.3, 0 }, { 1.4, 1 }, { 9.8, 1 }, { 11.3, 0 } },
				exposure = 0,
				density = 0.22,
				haze = 0,
				color = "3A1470",
				decay = "14062A",
				glow = {
					{ 0.4, 0 }, { 3.0, 0.22 }, { 3.2, 0.03 }, { 3.39, 0.03 }, { 3.43, 0.6 }, { 4.0, 0.4 }, { 4.88, 0.4 }, { 4.95, 0.7 }, { 6.1, 0.55 },
					{ 6.9, 0.25 }, { 7.28, 0.02 }, { 7.33, 1 }, { 8.2, 0.6 }, { 9.6, 0.3 }, { 11.3, 0 },
				},
				glowColor = "8A4BE0",
			},
			cine = {
				weight = { { 0, 0 }, { 0.45, 1 }, { 9.9, 1 }, { 11.2, 0 } },
				rig = function(t, length, rise)
					local up = Vector3.new(0, rise or 0, 0) -- target higher or lower than the caster
					local function ease(a, b)
						local x = math.clamp((t - a) / (b - a), 0, 1)
						return x * x * x * (x * (x * 6 - 15) + 10)
					end
					if t < 3.40 then -- low in front of the hip, creeping up on the ball
						local push, tight = ease(0.2, 2.4), ease(2.4, 3.25)
						return Vector3.new(6.5, 1.8, -9.5):Lerp(Vector3.new(5.0, 1.6, -7.0), push):Lerp(Vector3.new(4.2, 1.9, -5.4), tight),
							Vector3.new(0.4, 3.4, 0):Lerp(Vector3.new(0.6, 3.0, 0), push):Lerp(Vector3.new(0.9, 2.6, 0), tight)
					elseif t < 3.92 then -- over the shoulder, the maw tears away
						local go = ease(3.3, 3.9)
						return Vector3.new(12, 6.5, 8):Lerp(Vector3.new(16, 8.5, 10), go), Vector3.new(-1, 3.5, -14):Lerp(Vector3.new(-1, 4, -24), go) + up * 0.2
					elseif t < 4.72 then -- at the far end: it comes straight at us
						local slow = (t - 3.92) / 0.8
						return Vector3.new(13, 3.2, -length - 19):Lerp(Vector3.new(16, 3.6, -length - 24), slow) + up, Vector3.new(0, 7.5, -length + 6) + up
					elseif t < 5.42 then -- his face over the beam, the second push
						local back = 1 - (1 - math.clamp((t - 4.9) / 0.3, 0, 1)) ^ 3
						return Vector3.new(13, 3.2, -7):Lerp(Vector3.new(20, 4.4, -13), back), Vector3.new(0, 3.4, -2):Lerp(Vector3.new(0, 5, -5), back)
					end
					-- the whole thing from the side, then only the far end
					local drift, far, late = ease(5.42, 6.6), 1 - (1 - math.clamp((t - 7.3) / 1.1, 0, 1)) ^ 3, ease(7.6, 9.8)
					return Vector3.new(50, 9, -length * 0.36):Lerp(Vector3.new(74, 9, -length + 34) + up * 0.5, drift):Lerp(Vector3.new(142, 13, -length + 70) + up * 0.5, far):Lerp(Vector3.new(118, 22, -length + 84), late),
						(Vector3.new(0, 9, -length * 0.52) + up * 0.5):Lerp(Vector3.new(0, 19, -length) + up, drift):Lerp(Vector3.new(0, 50, -length) + up * 0.6, far):Lerp(Vector3.new(0, 34, -length) + up * 0.6, late)
				end,
			},
			view = {
				{ 0, 0 }, { 0.54, -4 }, { 0.62, -9 }, { 1.0, -5 }, { 1.34, -6 }, { 1.42, -12 }, { 1.8, -8 }, { 2.14, -9 }, { 2.22, -16 }, { 2.7, -12 }, { 3.2, -22 }, { 3.39, -24 },
				{ 3.41, 6 }, { 3.55, 18 }, { 3.91, 10 }, { 3.93, 4 }, { 4.05, 12 }, { 4.71, 2 }, { 4.73, -8 }, { 4.89, -12 }, { 4.98, 12 }, { 5.41, 6 },
				{ 5.43, 0 }, { 6.8, -6 }, { 7.27, -14 }, { 7.36, 12 }, { 8.4, 4 }, { 10.6, 0 },
			},
			rumble = {
				{ 0.5, 0 }, { 2.9, 0.26 }, { 3.12, 0.02 }, { 3.39, 0 }, { 3.43, 1.2 }, { 4.0, 0.7 }, { 4.88, 0.6 }, { 4.95, 1.5 }, { 6.1, 0.9 }, { 6.9, 0.5 }, { 7.26, 0.02 },
				{ 7.33, 1.9 }, { 8.4, 0.5 }, { 9.6, 0 },
			},
		},
	},
}
