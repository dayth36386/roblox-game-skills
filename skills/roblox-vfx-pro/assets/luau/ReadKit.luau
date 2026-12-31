-- Run in edit mode right after importing a GLB made by vfx_kit.pack(). Returns the texture and mesh ids as Luau text to paste
-- into a builder's T table. Set MODEL if the import has another name (Studio usually calls it Scene).
local MODEL = "Scene"

local model = assert(workspace:FindFirstChild(MODEL), "no Workspace." .. MODEL .. "; look at what the import is called")
local images, meshes = {}, {}
for _, d in model:GetDescendants() do
	if d:IsA("MeshPart") then
		local skin = d:FindFirstChildWhichIsA("SurfaceAppearance")
		local id = skin and skin.ColorMapContent.Uri or d.TextureID
		-- the part is named after its mesh data; if that got lost, the object's name is one level up
		local name = d.Name:match("^Tex_") and d.Name or d.Parent.Name:match("^(Tex_.-)_?N?o?d?e?$") or d.Name
		if name:sub(1, 4) == "Tex_" then
			table.insert(images, ('\t["%s"] = "%s",'):format(name:sub(5), id))
		else
			table.insert(meshes, ("\t-- %s: size %s, texture %s, mesh %s"):format(name, tostring(d.Size), id, d.MeshId))
		end
	end
end
table.sort(images)
table.sort(meshes)
return "local T = {\n" .. table.concat(images, "\n") .. "\n}\n" .. table.concat(meshes, "\n")
