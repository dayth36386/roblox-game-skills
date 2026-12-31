-- ModuleScript: ReplicatedStorage.Skills.SkillConfig
-- One row per skill, keyed by the Tool's name. Server and client both read it.
return {
	["My Skill"] = {
		Effect = "MySkill", -- template in ReplicatedStorage.VFX
		Cooldown = 4,
		MaxRange = 40, -- studs from the caster, flat distance
		ScreenRange = 150, -- beyond this the screen is left alone
		Screen = {
			grade = {
				{ 0.00, 0.00, 0.00, 0.00, "FFFFFF", 0.0 },
				{ 0.25, -0.28, 0.35, -0.25, "FFE6B8", 0.12 },
				{ 0.84, -0.34, 0.45, -0.35, "FFDFA8", 0.15 },
				{ 0.88, 0.05, 0.70, -1.00, "7FA8FF", 0.30 },
				{ 0.95, 0.12, 0.30, 0.15, "FFD08A", 0.20 },
				{ 1.25, -0.15, 0.35, -0.10, "FFC27A", 0.15 },
				{ 2.40, 0.00, 0.00, 0.00, "FFFFFF", 0.0 },
			},
			shakes = { { at = 0.90, power = 1.1, time = 0.5 } },
			fov = { { at = 0.90, kick = 10, time = 0.35 } },
			hitstops = { { at = 0.92, hold = 0.07 } },
		},
	},
}
