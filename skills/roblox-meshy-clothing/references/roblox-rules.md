# Roblox rules and numbers

Roblox changes often: when in doubt, re-read the docs with the Roblox Studio MCP `http_get` (e.g. `https://create.roblox.com/docs/avatar/layered-accessories/caging-best-practices.md`, `.../art/accessories/clothing-specifications.md`). Update this file when something here is out of date.

## Accessory limits

- One mesh per accessory, at most 4,000 triangles, watertight, textures up to 2048 for layered clothing (1024 is used here; rigid accessories: 1024 at most, see below).
- Layered accessories: skinned to R15 (max 4 influences per vertex) or `WrapLayer.AutoSkin`; need `<Name>_InnerCage` and `<Name>_OuterCage` with the template's vertex count and UVs unchanged.

## Rigid accessories for the Marketplace (read from Studio's own rules, 2026-12-27)

Ask Roblox itself, the numbers change: `AvatarCreationService:GetValidationRules()` in Studio, and in Play on the server `AvatarCreationService:ValidateUGCAccessoryAsync(player, accessory, accessory.AccessoryType)` → `true` (plus a table) when it passes. No upload, no Robux. Run it on every item before telling the user it is ready.
- `ValidateUGCAccessoryAsync` answers only 10 calls per 60 seconds, more calls fail without a reason: check at most 9 pieces in one run. An `AccessoryDescription` of the avatar's own things comes back with `Instance = nil`; find the worn Accessory by its name (`Accessory (NAME)`) or, when it is the only one of that type, by `AccessoryType`.

- 4,000 triangles, pictures at most **1024** for these.
- Size box, centred on the attachment: Hat `HatAttachment` 3×4×3; Back `BodyBackAttachment` 10×7×4.5, centre moved (0,0,.75); Shoulder `RightCollarAttachment` / `LeftCollarAttachment` 3×3×3; Neck 3×3×2; Front 3×3×3; Waist 4×3.5×7, centre moved (0,-.25,0).
- Not allowed inside: Script, LocalScript, ModuleScript, **ParticleEmitter, Fire, Smoke, Sparkles**. Moving effects can only live in one's own game.
- Accessory → Handle (MeshPart, not anchored, Plastic, Transparency 0, colour "Medium stone grey", no TextureID, no CustomPhysicalProperties) → one Attachment, SurfaceAppearance named "SurfaceAppearance", StringValue "AvatarPartScaleType" = "Classic". No attributes, no tags.

## WrapLayer

- `ReferenceMeshId` = inner cage, `CageMeshId` = outer cage.
- `ReferenceOrigin` / `CageOrigin` = `handle.CFrame:ToObjectSpace(CFrame.new(cagePart.Position))` using the parts Ropilot imported together with the garment. When only the outer cage is re-imported: `CageOrigin = ReferenceOrigin * CFrame.new(inner.Position):ToObjectSpace(CFrame.new(outer.Position))` with both new parts.
- `Order`: higher = outer layer. `AutoSkin = EnabledOverride` for most; `Disabled` with own bone weights for hanging cloth.
- `Puffiness` hardly changes anything. `CageMeshId`, `ShrinkFactor` and SurfaceAppearance maps can only be set in Edit.

## Caging (from Roblox's caging best practices, checked 2026-12-21)

- Inner cage = template unchanged. Outer cage = copy pushed out along normals, close to the cloth, even spacing, no stacked vertices, same shape as the inner cage.
- Cloth between inner and outer cage is deformed; cloth outside the outer cage is not deformed (moves rigidly). Use that on purpose for protrusions (hood ears, spikes, puffy hood rims meant to stay visible).
- Don't move cage areas the item doesn't cover. Oversized outer cages cause severe deformation with other layers.
- Hidden surface removal hides body faces under the outer cage.

## Studio's local UGC validation (default limits, read from the Studio package)

Package: `/Applications/RobloxStudio.app/Contents/Resources/ExtraContent/LuaPackages/Packages/_Index/UGCValidation/UGCValidation`. Fails when: more than 65% of the mesh is outside the outer cage; cage–mesh max distance > .6; average cage distance > .6 or negative; negative SDF > 30%; coincident cage vertices > 15%; cage relevancy < 10%. Not yet run on these items: the Roblox Studio skill `rbx-ugc-validation` can do it.

## Template (Combined-Template.blend, from Roblox's Combined_Templates.zip)

The template belongs to Roblox and is not copied here. Download it from the Creator Hub documentation (layered clothing, project files) and put it at `assets/Combined_Templates.zip`. Tell the user the file, where it comes from and its size (about 6 MB) before downloading.

- Faces -Y in Blender, left side is +X, feet bottom about z -2.99, head top about 2.5. Final items are rotated 180° about Z; Ropilot import maps Blender -Y to Studio +Z, so the front ends up facing Roblox -Z.
- Objects: `Armature` (R15), `YourClothingName_InnerCage` / `_OuterCage` (1,358 verts, 1,360 faces, UV `map1`), per-part `*_OuterCage`, `*_Att` attachment markers.
- Bone heads (x,y,z): UpperTorso 0,-.056,.305; Head 0,-.02,1.663; LeftUpperArm .47,-.012,1.379; LeftLowerArm .885,-.012,.809; LeftHand 1.35,-.193,.121; LeftUpperLeg .312,-.063,-.123; LeftLowerLeg .494,-.021,-1.436; LeftFoot .651,.074,-2.922 (right mirrored).
- Body: head x ±.26, y -.478…+.208, z 1.585…2.507; torso x ±.50, z .245…1.712, y -.418….26; waist z≈.3 x ±.41; hips z -.15 x ±.48; upper legs x .10….645, z -1.458…-.005; feet x .526….819, y -.463….208, bottom -2.99; hands down to z -.33. Attachments in the unrotated template: BodyFront_Att about (0,-.385,1.055); after the 180° turn WaistBack_Att is (0,-.2467,.2147). Blender (x,y,z) becomes a Studio offset (x,z,-y), so from the template origin in Studio: BodyFront (0,1.055,-.385), WaistBack (0,.2147,.2467).

## Uploading (the user does this)

1. Save the place. 2. ServerStorage → right-click `<Item>_ForUpload` → Save to Roblox → Submit As Avatar Asset → asset type (Hair, Jacket, Shirt, Dress/Skirt, Waist, Shoes …). Studio validates before payment. 3. After approval: Creator Hub → Creations → set price → Publish Item.
- Needs ID verification (or verified parent account) and Roblox Plus/Premium. About 80 Robux per submission, usually not refunded on rejection, plus a publishing advance. Shoes go up as one Model with both shoes.

## Avatar bodies (for the paused anime-avatar job)

- 15 parts `<Part>_Geo`, capped; outer cages `<Part>_OuterCage`. Triangle max: head 4,000, torso 1,750, each arm/leg 1,248, total 10,742.
- Marketplace bodies need a dynamic FACS head (≥17 poses, separate eyes, teeth, tongue). Modesty: opaque layer different from skin over chest and hips; characters that look young must also cover the stomach.
- Studio Avatar tab → Avatar Setup (preset Platform Avatar), or `AvatarCreationService:AutoSetupAvatarAsync` (server, in Play; untested in an unpublished place).
