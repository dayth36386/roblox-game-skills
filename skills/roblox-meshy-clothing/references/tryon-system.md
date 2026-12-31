# Try-on mannequin system (lives in the user's own try-on place)

The scripts are in `assets/TryOnServer.lua` and `assets/TryOnClient.lua` (copies of the live ones as of 2026-12-21; refresh them here if you change the live ones).

## Layout

- `Workspace.TryOnMannequin`: R15 rig, anchored, with WrapTargets so layered clothing fits. `HumanoidRootPart.TryOnPrompt` is a ProximityPrompt (E, "เลือกส่วนที่จะใส่", range 12) that opens the menu. Each worn piece is an Accessory named `<Item>Accessory` with attribute `ItemName` and a ClickDetector `Handle.TryOnClick`.
- `ReplicatedStorage.TryOnItems`: one Accessory per menu row. Attributes:
  - `DisplayName` (Thai name in the menu), `PartName` (short Thai part name)
  - `PairName` = name of a second piece in `TryOnPairs` worn together (right shoe, a tail)
  - `ThumbYaw` = degrees to turn the menu thumbnail (180 for back-facing items)
  - `CoversAll` = true for full-body suits: takes off all the avatar's accessories while worn and gives them back on removal
- `ReplicatedStorage.TryOnPairs`: second halves (e.g. `PlatformShoe_Right`).
- `ReplicatedStorage.TryOnRemote`: RemoteEvent; `FireServer(itemName)` toggles an item.
- `ServerScriptService.TryOnServer`: wear/remove, keeps and restores what the avatar wore in that slot, re-wears after respawn, publishes `player:GetAttribute("TryOnWorn")` (comma list).
- `StarterPlayerScripts.TryOnClient`: the menu (thumbnail, name, ใส่/ถอด button) and hover highlight on the mannequin.
- `ServerStorage.<Item>_ForUpload`: clean copies without try-on attributes, for Save to Roblox.

## Current items (2026-12-21)

| Item | Type | Order | Notes |
|---|---|---|---|
| AnimeHair | Hair (rigid) | – | HairAttachment Y ≈ .692 |
| TangJacket | Jacket | 3 | AutoSkin EnabledOverride |
| PleatedSkirt | DressSkirt | 2 | own bone weights, AutoSkin Disabled |
| PlatformShoe (+ PlatformShoe_Right) | LeftShoe/RightShoe | 1 | PairName |
| HeartBow | Waist (rigid) | – | ThumbYaw 180, attachment in lessons.md |
| QipaoCorset | Shirt | 1 | thin version |

Inner cage mesh reused by all layered items: rbxassetid://140573028625226.

## Adding an item

1. Import garment + cages with Ropilot; build the Accessory (Handle, attachment, WrapLayer) — the easiest start is cloning a similar item (e.g. `TangJacket`) and swapping its Handle, then fixing type, Order and origins.
2. Clear old attributes, set `DisplayName`/`PartName` (+ `PairName`, `ThumbYaw`, `CoversAll` as needed), parent to `TryOnItems` (and the second half to `TryOnPairs`).
3. Optional: put a copy on the mannequin with `ItemName` and a `TryOnClick` ClickDetector on its Handle.
4. Clone a clean copy to `ServerStorage.<Item>_ForUpload` (attributes cleared).
5. Move the raw imported model out of Workspace into ServerStorage, or delete it.

## Removing an item

Delete it from `TryOnItems`, `TryOnPairs`, the mannequin and `ServerStorage` (`_ForUpload` and raw sets). Leave the scripts; they adapt to whatever is in the folders.

## Recreating in another place

Create the folders/RemoteEvent above, a mannequin rig named `TryOnMannequin` with the ProximityPrompt `TryOnPrompt` on its HumanoidRootPart, then paste the two scripts.

## Testing tricks

- From the Client: `game.ReplicatedStorage.TryOnRemote:FireServer("Item")`, then read `TryOnWorn` and list the character's accessories.
- Hide menus before captures: disable every ScreenGui in PlayerGui.
- Running pose for a still capture: `Humanoid:Move(Vector3.zero)`, anchor HumanoidRootPart, `Animate.Disabled = true`, load `Animate.run`'s Animation on the Animator, play it with `AdjustSpeed(0.35)`.
- The avatar spawns facing -Z; place `screen_capture` cameras relative to `HumanoidRootPart.Position`.
