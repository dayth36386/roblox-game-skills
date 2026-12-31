---
name: roblox-meshy-clothing
description: Turn Meshy AI (or other AI-generated) FBX clothing, hair, shoes and accessories into Roblox avatar items (layered clothing with inner/outer cages, or rigid accessories), put them on the try-on mannequin in Roblox Studio, test them in Play, and prepare them for Marketplace upload. Use this whenever the user drops a Meshy_AI_* folder or an .fbx of clothing/hair/shoes/hat/tail/bow and wants it in Roblox, asks to "เอาชุดนี้เข้า", "เพิ่มเสื้อ", "ใส่ในหุ่น", fix how an item looks on their avatar (สีหาย, คอหาย, บวม, ทะลุ, หยาบ), upload an item to the store, or asks how to generate an item in Meshy so it works in Roblox. Also use it for the anime-avatar body work in the same project.
---

# Meshy FBX → Roblox avatar item

This skill is a living record of how this user's Roblox clothing project is done, what worked and what failed. **Update it after every item** (see the last section): the value is in the lessons, and they only exist if you write them down.

The user writes in Thai: answer in Thai, plainly and briefly. They design items in Meshy AI and try them on their own avatar (a chibi R15 body with a very large head, about 1.47 × 1.49 × 1.54 studs, Classic scale) in their own try-on place (ask which file, if it is not known yet).

## Before you start: read these

- `references/lessons.md`: every problem met so far and its fix, per item. Read it first; most "new" problems are already in there.
- `references/roblox-rules.md`: Roblox limits, validation thresholds, WrapLayer settings, template coordinates, upload steps.
- `references/tryon-system.md`: how the try-on mannequin and menu in the place work, and how to add an item.

## Ground rules with this user

- Never modify the user's original files. Write results to a new folder such as `~/Desktop/<Item>_RobloxReady/` (FBX with cages, .blend, textures, a preview).
- Never upload to the Marketplace or spend Robux: the user does Save to Roblox and Submit. Prepare a clean `ServerStorage.<Item>_ForUpload` copy instead.
- Ask before stopping a Play session the user started; you may stop sessions you started.
- Screen control of Roblox Studio was refused by the user: don't ask for it again. Open places with the Roblox Studio MCP `open_place` (`open -a RobloxStudio file.rbxl` only shows the start page).
- Changes in Studio are not saved until the user presses Cmd+S (or you call `save_place` if they ask). Remind them at the end.

## Tools and who does what

| Job | Tool |
|---|---|
| Heavy mesh work: inspect, close holes, fit to the template, reduce triangles, bake textures, build cages, render previews | Local headless Blender `/opt/homebrew/bin/blender -b -P script.py` |
| Send meshes/textures into Studio (uploads them as assets, returns MeshIds) | Ropilot: `ropilot_blender_run_python` to load objects into a collection, then `ropilot_blender_import` (`collection`, `name`, `position` = bottom centre) |
| Edit-mode changes (build Accessory, set WrapLayer, move items) | Ropilot `ropilot_edit_ctx_run_command`, or Roblox Studio MCP `execute_luau` with `datamodel_type: Edit` |
| Play/Stop, screenshots in game, client/server code | Roblox Studio MCP: `start_stop_play`, `screen_capture` (`datamodel_type: Client`, camera_position/look_at_position), `execute_luau` (Client/Server) |

Ropilot's own screenshot helper fails on this machine (port 13469 is taken by the Studio MCP): use `screen_capture`. Wait about 8 s between Stop and Start, then about 30–40 s for the avatar to load. `CageMeshId`, `ShrinkFactor` and SurfaceAppearance maps can only be written in Edit, not during Play.

Ready-made scripts are in `scripts/` (see `scripts/README.md`). They are working examples with item-specific numbers, not a finished library: copy them to the scratchpad and adapt.

## Pipeline

1. **Inspect the source.** Triangle count, open edges, non-manifold edges, islands, size, which way it faces (Meshy exports face -Y), texture sizes. Render front/side/back/¾ so you and the user see the same thing.
2. **Choose the item type.**
   - Rigid accessory (moves stiffly with one body part): hair, bows, hats, tails, wings. Attach to the right attachment (HairAttachment, WaistBackAttachment …).
   - Layered clothing (stretches over the body and other clothes): shirts, jackets, skirts, pants, shoes, suits. Needs the template inner cage and a fitted outer cage.
   - If one model covers several regions (a whole onesie), or has parts that stick out (ears, tails), split it: each accessory gets its own 4,000-triangle budget, and rigid parts stay in shape. A one-piece cat onesie looked rough; see lessons.
3. **Make it watertight.** Roblox wants closed meshes. `scripts/general/lib.py` `Closer` fills holes and bridges loops; check 0 open edges and 0 non-manifold edges afterwards.
4. **Fit it onto the Roblox template body** (Roblox's own `Combined_Templates.zip` → `Combined-Template.blend`, open with `use_scripts=False`; it is not part of this repo: see `references/roblox-rules.md`). Simple items: scale + offset, then push cloth out of the body (`fit3.py`). Items made for another body shape: warp region by region (`scripts/onesie/warp.py`). Check that no cloth is inside the body/inner cage.
5. **Stay under 4,000 triangles.** Aim for about 3,900. If the source is far above that, reduce on a copy, give it new UVs and bake the colour from the detailed mesh (`low2.py`), and copy the normals over. The more you have to reduce, the rougher it looks: ask the user to generate lower-poly or split pieces instead.
6. **Build the outer cage** from the template inner cage (same vertices and UVs, never delete or reorder): push each vertex out along its smoothed normal until it just covers the cloth, plus a small gap (.02). Keep it tight and even. Rules learnt the hard way:
   - Don't move cage points over parts of the body the item doesn't cover: Roblox hides body faces under the outer cage (the neck vanished once; face and hands must stay at zero push).
   - Leave protrusions (ears on a hood, spikes) **outside** the outer cage with the cage passing under them: they then stay rigid and visible. Wrapping them inside a big envelope flattens them.
   - An oversized or puffy cage makes the item balloon on big bodies and makes clothes on top swell.
7. **Export and import.** Rotate garment and both cages 180° about Z (so the front faces Roblox -Z), export FBX, import with Ropilot. Build the Accessory: Handle (the mesh), the right attachment, WrapLayer with `ReferenceMeshId` = inner cage, `CageMeshId` = outer cage, `ReferenceOrigin`/`CageOrigin` = `handle.CFrame:ToObjectSpace(cage.CFrame)`, `Order` (higher = outer), `AutoSkin = EnabledOverride` (hanging cloth like skirts may need its own bone weights instead).
8. **Add to the try-on system** (`references/tryon-system.md`): item in `ReplicatedStorage.TryOnItems` with `DisplayName`/`PartName` attributes, copy on the mannequin, clean `_ForUpload` copy in ServerStorage.
9. **Test in Play on the user's avatar.** Wear via `ReplicatedStorage.TryOnRemote:FireServer("<Item>")` from the Client. Capture front, side, back and close-ups; then a running pose (anchor HumanoidRootPart, disable `Animate`, play its run animation at 0.35 speed); then remove (the avatar's own clothes must come back) and respawn. Look at every capture yourself before claiming it works.
10. **Deliver.** Update the Desktop folder, then tell the user in Thai what works, what is still off, and what was not tested. Remind them to press Cmd+S.

## Advice for the user when they generate in Meshy

- One item per file, split by body region (hood, suit, shoes, tail). Each piece gets 4,000 triangles.
- Generate it worn on a human body in A-pose (arms down at an angle), close to Roblox's template proportions, so little reshaping is needed.
- Ask for low poly / a target polycount under 4,000 if Meshy offers it.
- Put small details (zips, fur, faces, lace) in the texture, not the shape. Export the normal map too if Meshy offers it.
- Keep hoods close to the head and ears short; the user's chibi head is about 3× wider than the template head.

## Keep this skill up to date

After every item, and whenever the user points out a problem or something turns out better than expected, edit this skill before you finish the turn:

1. Add a dated entry to `references/lessons.md` under the item: what was done, what failed and why, what fixed it, and what the user liked or rejected (quote their words).
2. If a lesson has shown up twice or is clearly general, move it into the rules above (Pipeline step 6, ground rules or Meshy advice) and keep the entry in lessons as history.
3. If something in this skill turned out wrong, correct it where it is written; don't just append a contradiction.
4. New numbers that worked (attachment CFrames, Orders, cage gaps, asset ids) go in `references/roblox-rules.md` or `references/tryon-system.md`.
5. New or improved scripts go in `scripts/`, with a line in `scripts/README.md`.

Tell the user in one line which part of the skill you updated.
