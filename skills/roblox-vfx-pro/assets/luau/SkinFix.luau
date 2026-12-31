-- Run in edit mode after the *Build scripts. Takes every SurfaceAppearance off the skills' models and puts the picture on as a plain
-- TextureID with Neon. Why: a SurfaceAppearance needs a texture pack that Studio makes by itself, the number per hour is limited, and one
-- that failed once is never tried again: the sword, the sky, the clouds then show up as plain grey shapes. A TextureID is just asked for again.
-- The old skins are moved (not copied: every copy asks for a new pack) to ServerStorage.VFX_Backup.OldSkins. Safe to run again.
local vfx = game:GetService("ReplicatedStorage").VFX
local storage = game:GetService("ServerStorage")
local function folder(parent, name)
	local f = parent:FindFirstChild(name) or Instance.new("Folder")
	f.Name, f.Parent = name, parent
	return f
end
local store = folder(folder(storage, "VFX_Backup"), "OldSkins")
local LIT = { Wave = true, Bead = true } -- shaded by the map like the ground around them
local report = {}
for _, module in vfx:GetChildren() do
	local kit = module:FindFirstChild("Kit")
	local count = 0
	for _, skin in kit and kit:GetDescendants() or {} do
		if not skin:IsA("SurfaceAppearance") then
			continue
		end
		local owner, picture = skin.Parent, skin.ColorMapContent.Uri
		if owner:IsA("MeshPart") then
			owner.TextureID = picture
			owner.Material = LIT[owner.Name] and Enum.Material.SmoothPlastic or Enum.Material.Neon
			owner.Color, owner.Reflectance = Color3.new(1, 1, 1), 0
			owner:SetAttribute("Sheet", skin.AlphaMode == Enum.AlphaMode.Transparency)
			skin.Name = owner.Name
		else -- a skin kept on its own (StillDomain.Kit.Skins): leave the address of the picture in its place
			local value = Instance.new("StringValue")
			value.Name, value.Value, value.Parent = skin.Name, picture, owner
		end
		skin.Parent = folder(store, module.Name)
		count += 1
	end
	if count > 0 then
		table.insert(report, module.Name .. " " .. count)
	end
end
return "SkinFix: " .. table.concat(report, ", ")
