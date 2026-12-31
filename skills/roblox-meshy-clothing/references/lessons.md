# Lessons log

One section per item, newest entries at the bottom of each section. Each entry: what was done, what went wrong and why, what fixed it, what the user said. When a lesson becomes a general rule, copy it into SKILL.md and leave it here as history.

## Summary of rules learnt so far

- Studio images: a freshly uploaded texture can take minutes before the game can load it ("No asset content representation found"), and a Studio session can cache the failure. Re-upload from the original, or set TextureID to "" and back. → item showed grey/no colour (corset).
- Outer cage over the neck hides the neck: Roblox removes body faces under an item's outer cage. Keep neck, face and hand cage points unmoved.
- Thick inner layers make the whole outfit puffy, because every layer above inflates over them. Keep inner garments thin (corset fixed at about .04 mid thickness). `Puffiness` barely helps.
- Auto-skinning tears hanging cloth (skirts) when running. Give it its own bone weights (EditableMesh AddBone/SetVertexBones/SetVertexBoneWeights, then `AssetService:CreateAssetAsync`) and `AutoSkin = Disabled`.
- Layer Order follows what the user wants, not physics: here corset 1 (under), skirt 2, jacket 3; shoes 1.
- Rigid accessories fit only one body exactly; tune the attachment CFrame on the user's avatar and say that other bodies may sit slightly differently.
- Simulated clicks on some menu buttons don't register in tests: use `TryOnRemote:FireServer(name)` from the Client and ask the user to try the button.
- A one-piece full-body item from Meshy comes out rough: splitting the budget over head, body, arms, legs and feet, plus heavy reshaping, loses detail. Ask for separate pieces generated on a body.
- Protrusions inside a big cage envelope get flattened on big heads; outside a tight cage they stay upright.

## Anime hair (2026-12-19), rigid Hair accessory

- User supplied their own fixed FBX and asked to close the surfaces ("ปิดผิวให้เลย"); they designed it themselves ("ออกแบบเอง"), so don't treat odd shapes as mistakes.
- Hole fill: trace boundary loops wound opposite to the neighbouring face. Result 3,884 tris, 0 open edges.
- Black patches after closing: partly normals and UVs jumping across the atlas (fixed by filling with one flat texture spot), partly a Cycles render artifact (clean in EEVEE and Studio).
- Sat too low (bangs over the eyes): raised HairAttachment Y to about .692.
- Passed: menu open/wear/remove/respawn; fits the user's avatar.

## Tang jacket (2026-12-19), layered Jacket

- AutoSkin EnabledOverride, Order 3 (outermost).
- First outer cages ballooned. The user stopped the cage rework: "มันเป็น design เดะมันมีชุดในอีก" (the inner top comes later). Outer cage matters only for what goes on top.
- About 24% of cloth points outside the cage (measured properly; I first said 13%: measure with a ray-parity inside test, not nearest-face sign).
- Collar wrinkles slightly at the back on the user's short-necked avatar.

## Pleated skirt (2026-12-19), layered DressSkirt

- Fit: scale 1.85, offset (0,-.085,-.20). Attachment WaistCenterAttachment (0,.2,.085).
- Problem: pointed front hem and torn chain on the user's avatar. Reshaping the cage (leg cages spread to meet at the centre like Roblox's skirt example) helped shape but not the tearing. Real cause was auto-skinning during animation → own bone weights + AutoSkin Disabled. Fixed.
- Still: the front thigh shows past the skirt when running.
- User: "ทำไมกระโปรงมันทับเสื้อ" then "เสื้อตัวในต้องไว้ใต้กระโปรงวะ" → inner top goes under the skirt (Order corset 1 < skirt 2).

## Platform shoes (2026-12-19), layered LeftShoe + RightShoe

- Meshy gave one left shoe; mirror it for the right (reverse faces after mirroring). Fit scale .92, offset (.665,-.125), bottom about z -3.045; lower the sole arch points to z -3.004 so skin doesn't show through.
- In the try-on menu they are one item with `PairName` = "PlatformShoe_Right" in `TryOnPairs`.
- For upload: one Model `PlatformShoes_ForUpload` holding LeftShoeAccessory and RightShoeAccessory (I first wrongly said upload them separately).
- Sock opening too wide → squeeze toward the leg (fit3 shoe opening code).
- SurfaceAppearance (normal/roughness/metal) turned the shoes grey; removed, colour texture only. Parked in `ServerStorage.PlatformShoe_Surface`. Upload check refuses TextureID and SurfaceAppearance together on rigid items. Untested whether it works after reopening Studio.
- 3,962 tris.

## Heart bow (2026-12-19), rigid Waist accessory

- Not rotated (the heart faces the back). Attribute `ThumbYaw = 180` so the menu thumbnail shows the front.
- Tails cut into the skirt, then floated too far: user "ห่างหลังไปมั้ย". Final attachment: `(CFrame.new(0,.46,.145)*CFrame.Angles(math.rad(-33),0,0)*CFrame.new(0,-.27,0)):Inverse()` on WaistBackAttachment. Re-tune whenever layers under it change thickness.

## Qipao corset (2026-12-19), layered Shirt (inner top)

- Colour missing ("เสื้อตัวไหนไม่มีสีแก้หน่อยดิ"): the uploaded image was not loadable yet; re-uploaded from the 2048 original. Fixed.
- Neck vanished ("คอหายอะ" … "หายจริง"): I first blamed the collar; wrong. The cage covered the neck, so Roblox hid it. Fix: neck cage points left on the neck (env NECK=1.46,1.58 NR=.20,.28 in fit3). Lesson: when the user says something is missing, check the cage before explaining it away.
- Whole outfit puffy ("พอใส่ครบเช็ตแล้วบวมๆ วะ"): corset too thick (.070 mid). Thin version .042 mid fixed it; chest a bit flatter.

## Cat hooded onesie (2026-12-21), layered Jacket + rigid tail, REMOVED

- Source: one closed mesh, 1.59M tris, chibi proportions, hood with ears, tail, cat slippers. Reshaped region by region onto the template (lab.py labels, warp.py maps), reduced to 3,900 tris with a baked 1024 texture.
- First result on the user's avatar: user "งานโครตหยาบเลยแก้หน่อย". Hood squashed, ears gone, tail crumpled, slipper ears flat.
- Fixes that worked:
  - Tail split into its own rigid Waist accessory (WaistBackAttachment) → solid tail. Needs `PairName` so it is worn with the suit.
  - Full-body suit must take off the avatar's other accessories: `CoversAll` attribute in TryOnServer (restores them on removal). Classic Shirt/Pants still show through any gap (light blue patches).
  - Hood: a big envelope cage made the hood balloon and press the ears flat. A tight cage that passes under the ears (ears outside the cage) gave upright ears, and removed the neck-back spikes and side hole.
- Still off: a stretched sheet behind the back heel when running; thin curl at the tail root.
- User asked why earlier items were fine: one piece for the whole body + 400× reduction + protrusions + chibi head 3× the template. User decided: "ลบออกไปก่อนเดะทำใหม่ ที่ไม่เกิน 4000" → removed from Studio; files kept in `~/Desktop/CatOnesie_RobloxReady/`. They will regenerate in Meshy as separate, lower-poly pieces.

## Anime girl R15 avatar (2026-12-19), not built

- Started, then stopped by the user. Notes for when it resumes: body spec (15 parts, triangle limits, attachments, FACS head needed for Marketplace, modesty rules: characters that look young must cover the stomach) and Avatar Setup / `AvatarCreationService:AutoSetupAvatarAsync` are summarised in roblox-rules.md.

## ตู้เสื้อผ้าของผู้เล่นในเกม (AvatarEditorService)
- อ่านตู้ได้เฉพาะบนเครื่องผู้เล่น ต้องเรียก `PromptAllowInventoryReadAccess` และผู้เล่นกดยอมรับเองทุกครั้งที่เข้าเกม จากนั้นใช้ `GetInventoryAsync` กับ `GetOutfitsAsync`
- `GetHumanoidDescriptionFromUserIdAsync` ไม่ต้องขออนุญาต ใช้ทำปุ่มดึงตัวล่าสุดจาก Roblox ได้เลย
- แก้ชุดโดยลบหรือเพิ่ม `AccessoryDescription` ใต้ HumanoidDescription ส่วนเสื้อกางเกงแบบเก่าอยู่ที่ `Shirt`, `Pants`, `GraphicTShirt`
- เซิร์ฟเวอร์ต้องเช็กชนิดด้วย `GetProductInfoAsync` และเช็กเจ้าของด้วย `PlayerOwnsAssetAsync` แล้วใส่ด้วย `AssetTypeVerification.Always`
- ถ้าเกมปรับขนาดตัวละคร ให้ `ScaleTo(1)` ก่อน `ApplyDescriptionAsync` แล้วค่อยปรับใหม่ ไม่งั้นเลขสเกลบวมขึ้นทุกครั้งที่เปลี่ยน
- วัดความสูงจาก RigAttachment ไม่ใช่จากตำแหน่งหัวจริง เพราะหัวขยับตามท่าทาง
- ข้อต่อถูกสร้างใหม่หลังเปลี่ยนตัว โค้ดที่จำ Motor6D ไว้ต้องหาใหม่
- ถ้าถอดเสื้อตัวสุดท้าย ให้คืนตัวเดิม ผู้เล่นจะได้ไม่เดินตัวเปล่า

## ของสวมใส่แบบแข็งในเกมของเราเอง ชุดสี่ฤดู 32 ชิ้น (2026-12-27)
ไม่ได้ขายบน Marketplace เป็นโมเดลที่เกมเชื่อมเข้ากับตัวเอง ใช้ `blender/meshin.py` ของโปรเจกต์ของเกม ตัดออกจากแผ่นรวม 2×2 ชิ้นต่อหนึ่งใบสั่ง (30 เครดิตได้ 4 ชิ้น) สูตรทั้งหมดอยู่ใน `tools/meshy/jobs.py`

| ชิ้น | ตัวเลือก | ที่ต้องรู้ |
|---|---|---|
| มงกุฎ พวงมาลัย | `wide=1.72 ring=<องศา> zero=hoop` | Meshy มักปั้นวงเอียง ต้องวัดมุมเอียงของวงแล้วหมุนกลับ จุดวางคือกลางวงด้านหลังหัว ไม่ใช่กลางกล่อง |
| หูบนที่คาดผม | `zero=band` | จุดวางคือใต้ท้องที่คาด และขยายให้ที่คาดกว้างเท่าหัว |
| ไหล่ | `bend=150 zero=joint twin=1` | ภาพแผ่นรวมทำให้ไหล่ออกมาแบน ต้องดัดโค้งรอบแขน จุดวางคือแกนแขน |
| ปีก | `turn=180 zero=hinge twin=1` | ปั้นข้างเดียวแล้วกลับด้านเป็นอีกข้าง จุดหมุนอยู่ที่โคนปีกใกล้กระดูกสันหลัง กระพือได้เลย |
| วงแสงหลังหัว | `zero=mid` | จุดวางคือกลางวง หมุนรอบแกนตัวเอง |

- ชิ้นข้างกันในแผ่นมีปลายล้ำเข้ามาในช่อง (ปลายปีก ปลายริบบิ้น) ใช้ `keep=.10` ถึง `.22` ตัดเศษที่เล็กกว่าสัดส่วนนั้นทิ้ง แล้วดูภาพทุกชิ้นว่าของจริงไม่หายไปด้วย
- เศษสามเหลี่ยมยาวบางที่เห็นเป็นเส้นลอยข้างตัว หาได้ด้วย `tools/slivers.py`
- ถ่ายหน้า หลัง และข้างตอนสวมบนตัวจริงเสมอ ภาพชิ้นเดี่ยวสวยไม่ได้แปลว่าไม่จมหัวหรือไม่ลอยจากไหล่
- ปีกกับกระเป๋าอยู่ที่เดียวกัน ให้ซ่อนกระเป๋าตอนใส่ปีก

## ชุดแฟชั่นสี่ฤดูทำเป็นไอเท็มอวตารจริง 16 ชิ้น (2026-12-27, เกม MMO)
ผู้ใช้บอก: "ชุดตามฤดูกาลอยากให้ซื้อละเข้าตัวถาวรไปด้วย ราคาตั้งขนาดนี้แต่ใส่ได้แค่ในเกมเดียวออกจะน่าเสียดาย"
- ตัดโมเดลเดิมใหม่ให้เหลือ 3,900 สามเหลี่ยม (ปีกข้างละ 1,950) แล้วอบภาพจากตัวละเอียด ลายยังคมชัดมาก ไม่ต้องสั่ง Meshy ใหม่ เวลาตัด 2 ถึง 6 นาทีต่อชิ้น
- `tools/avataritems.py` รวมชิ้นเป็น Handle เดียวและเช็กกรอบ `tools/avatarshelf.luau` ตั้งเป็น Accessory ใน `ServerStorage.AvatarItems` แล้วให้ `ValidateUGCAccessoryAsync` ตรวจ
- ตำแหน่งที่นั่งพอดี: มงกุฎ HatAttachment ×1.1 (0, -.42, -.06) · วงแสง BodyBack (0, 1.22, .55) · ปีก BodyBack ×.94 (0, -.20, .10) กาง 24 องศา · สัตว์บนไหล่ RightCollar ×.98 (.50, .68, 0)
- ดูบนหุ่นเปล่าในโหมดแก้ไขก่อน (สร้างด้วย `CreateHumanoidModelFromDescription`) เร็วกว่าเปิดเล่น ผมหนาของตัวผู้เล่นบังมงกุฎได้ ให้ดันมงกุฎมาข้างหน้า
- เกมที่ขายชุดพร้อมเอฟเฟกต์: เช็ก `PlayerOwnsAssetAsync` ครบทุกชิ้นแล้วเปิดเอฟเฟกต์ในเกมให้ และซ่อนชิ้นของตัวอวตารตอนใส่ชุดในเกม ไม่งั้นมงกุฎซ้อนสองอัน (หาได้จาก `AccessoryDescription.Instance`)
