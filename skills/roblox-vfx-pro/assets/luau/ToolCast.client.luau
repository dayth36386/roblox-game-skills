-- LocalScript inside the Tool (RequiresHandle = false). The Tool's name is the key in SkillConfig.
local RS = game:GetService("ReplicatedStorage")

local tool = script.Parent
local remote = RS:WaitForChild("Skills"):WaitForChild("SkillCast")
local mouse = game:GetService("Players").LocalPlayer:GetMouse()

tool.Activated:Connect(function()
	remote:FireServer(tool.Name, mouse.Hit.Position)
end)
