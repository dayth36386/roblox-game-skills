-- Menu for the try-on mannequin, plus a hover highlight on its clickable pieces.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local items = ReplicatedStorage:WaitForChild("TryOnItems")
local remote = ReplicatedStorage:WaitForChild("TryOnRemote")
local mannequin = workspace:WaitForChild("TryOnMannequin")
local prompt = mannequin:WaitForChild("HumanoidRootPart"):WaitForChild("TryOnPrompt")

local PINK = Color3.fromRGB(226, 110, 154)
local GREY = Color3.fromRGB(90, 84, 98)
local ROW = 84

local function make(class, props, parent)
	local object = Instance.new(class)
	for key, value in props do object[key] = value end
	object.Parent = parent
	return object
end
local function round(parent, radius)
	make("UICorner", { CornerRadius = UDim.new(0, radius) }, parent)
end

local gui = make("ScreenGui", { Name = "TryOnGui", ResetOnSpawn = false, Enabled = false }, player:WaitForChild("PlayerGui"))
local panel = make("Frame", {
	Name = "Panel", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -20, 0.5, 0),
	Size = UDim2.fromOffset(360, 70), AutomaticSize = Enum.AutomaticSize.Y,
	BackgroundColor3 = Color3.fromRGB(36, 32, 42), BorderSizePixel = 0,
}, gui)
round(panel, 14)
make("TextLabel", {
	Name = "Title", Position = UDim2.fromOffset(16, 8), Size = UDim2.new(1, -70, 0, 40), BackgroundTransparency = 1,
	Text = "เลือกส่วนที่จะใส่", TextColor3 = Color3.new(1, 1, 1), TextSize = 26, Font = Enum.Font.GothamBold,
	TextXAlignment = Enum.TextXAlignment.Left,
}, panel)
local close = make("TextButton", {
	Name = "Close", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -8, 0, 6), Size = UDim2.fromOffset(44, 44),
	BackgroundTransparency = 1, Text = "X", TextColor3 = Color3.fromRGB(220, 214, 226), TextSize = 20, Font = Enum.Font.GothamBold,
}, panel)
local list = make("Frame", {
	Name = "List", Position = UDim2.fromOffset(12, 56), Size = UDim2.new(1, -24, 0, 0),
	AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1,
}, panel)
make("UIListLayout", { Padding = UDim.new(0, 8) }, list)
make("UIPadding", { PaddingBottom = UDim.new(0, 12) }, list)

local buttons = {}
local function refresh()
	local worn = {}
	for _, name in string.split(player:GetAttribute("TryOnWorn") or "", ",") do worn[name] = true end
	for name, button in buttons do
		button.Text = worn[name] and "ถอด" or "ใส่"
		button.BackgroundColor3 = worn[name] and GREY or PINK
	end
end

local function addRow(item)
	if not item:IsA("Accessory") or buttons[item.Name] then return end
	local row = make("Frame", {
		Name = item.Name, Size = UDim2.new(1, 0, 0, ROW), BackgroundColor3 = Color3.fromRGB(52, 47, 60), BorderSizePixel = 0,
	}, list)
	round(row, 10)
	local view = make("ViewportFrame", {
		Position = UDim2.fromOffset(6, 6), Size = UDim2.fromOffset(ROW - 12, ROW - 12), BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(200, 200, 200), LightColor = Color3.fromRGB(150, 150, 150), LightDirection = Vector3.new(0, -1, -1),
	}, row)
	local handle = item:WaitForChild("Handle"):Clone()
	local attachment = handle:FindFirstChildWhichIsA("Attachment")
	local turn = CFrame.Angles(0, math.rad(item:GetAttribute("ThumbYaw") or 0), 0)
	handle.CFrame = turn * (attachment and attachment.CFrame.Rotation:Inverse() or CFrame.identity)
	handle.Parent = view
	local camera = make("Camera", { FieldOfView = 30 }, view)
	camera.CFrame = CFrame.lookAt(Vector3.new(0, 0.15, -1) * handle.Size.Magnitude * 1.45, Vector3.zero)
	view.CurrentCamera = camera
	make("TextLabel", {
		Position = UDim2.fromOffset(ROW, 0), Size = UDim2.new(1, -ROW - 76, 1, 0), BackgroundTransparency = 1,
		Text = item:GetAttribute("DisplayName") or item.Name, TextColor3 = Color3.new(1, 1, 1), TextSize = 22,
		Font = Enum.Font.GothamMedium, TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Left,
	}, row)
	local button = make("TextButton", {
		Name = "Toggle", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -8, 0.5, 0), Size = UDim2.fromOffset(62, 44),
		TextColor3 = Color3.new(1, 1, 1), TextSize = 24, Font = Enum.Font.GothamBold, BorderSizePixel = 0,
	}, row)
	round(button, 10)
	button.Activated:Connect(function() remote:FireServer(item.Name) end)
	buttons[item.Name] = button
	refresh()
end

for _, item in items:GetChildren() do addRow(item) end
items.ChildAdded:Connect(addRow)
player:GetAttributeChangedSignal("TryOnWorn"):Connect(refresh)

local function setOpen(open)
	gui.Enabled = open
	prompt.Enabled = not open
end
prompt.Triggered:Connect(function() setOpen(true) end)
close.Activated:Connect(function() setOpen(false) end)

for _, click in mannequin:GetDescendants() do
	if click:IsA("ClickDetector") then
		local glow = make("Highlight", {
			Adornee = click.Parent, Enabled = false, FillTransparency = 0.75, FillColor = PINK, OutlineColor = Color3.new(1, 1, 1),
		}, gui.Parent)
		click.MouseHoverEnter:Connect(function() glow.Enabled = true end)
		click.MouseHoverLeave:Connect(function() glow.Enabled = false end)
	end
end
