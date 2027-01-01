# หมู่บ้านจากชุดชิ้นส่วน

ชิ้นส่วน 129 แบบปั้นด้วยโค้ดใน Blender เปล่า (ดู `pieces.jpg`) บ้าน 11 หลังที่เข้าได้ หลังที่มีสองชั้นขึ้นได้ (ยกเว้นหอคอย) และผังหมู่บ้านหนึ่งแห่ง เหตุผลของแต่ละเรื่องอยู่ใน `references/kit.md` ของสกิล `roblox-game-pro`

## เริ่ม

1. เปิดแมพเปล่าใน Roblox Studio (ยังไม่เผยแพร่ หน้าต่างชื่อ Place1 ถ้าชื่ออื่นใส่ `PLACE=ชื่อ` นำหน้าคำสั่ง) เครื่องมือปฏิเสธแมพที่เผยแพร่แล้ว
2. `tools/all.sh` ทำทุกขั้นตั้งแต่ปั้นชิ้นจนหมู่บ้านอยู่ในแมพ
3. กด Play เดินดู กด N สลับกลางวันกลางคืน

ทุกอย่างอยู่ในหน่วยความจำ ไม่อัปโหลด ปิด Studio แล้วหาย รัน `tools/all.sh` ซ้ำได้ ถ้าหลังคาหรือใบไม้หายไปจากแมพระหว่างทำงาน:

```bash
python3 tools/push.py kit again && python3 village/world.py out/village.json && python3 tools/push.py run tools/setup.luau
```

## แก้ตรงไหน

| อยากได้ | แก้ |
|---|---|
| บ้านแบบใหม่ | ฟังก์ชันใหม่ใน `village/houses.py` ลอกหลังที่ใกล้ที่สุดมาแก้ |
| สีบ้าน | `LOOKS` ใน `village/assemble.py` |
| ตำแหน่งบ้าน | `SITES` ใน `village/plan.py` |
| ถนน ลำธาร เนิน | `WAYS` `STREAM` `HILL` ใน `village/land.py` |
| ชิ้นใหม่ | `@piece()` ใน `blender/walls.py` `roofs.py` `props.py` `rooms.py` `details.py` แล้ว `tools/make.sh ภาพ.jpg 4 400 front,back ชื่อ` ดูใกล้ ๆ ก่อนใช้ |
| แสงแต่ละเวลา | `KEYS` ใน `src/shared/Air.luau` ภาพท้องฟ้าใน `SKIES` เป็นของเกมต้นทาง เปลี่ยนเป็นของตัวเอง |

แก้บ้านหลังเดียว: `python3 village/plan.py && python3 village/check.py && python3 village/world.py out/village.json Inn`

## ต้นไม้

ไม่ได้มาด้วย ผังเรียกชื่อ `Oak Oak2 Birch Pine Apple` (มีตัวไกลต่อท้ายว่า `Far`) `Meadow Lupin Daisy Fern Reeds` ถ้าไม่มีไฟล์ใน `out/kit/` ผังจะข้ามและบอกชื่อ ทำเองด้วย `roblox-sculpt-pro` แล้วเขียนด้วย `blender/kitio.py` หรือใช้โมเดลที่อยู่ในแมพแล้ว

## เทส

`python3 tools/playtest.py tests/look.py tests/walk.py` ถ่ายภาพ แล้วเดินผ่านทุกประตูและขึ้นลงทุกบันไดด้วยตัวละครจริง `tests/gallery.py` หาโมเดลที่หายตอนเล่น `tests/cost.py` วัดความหนัก `tests/pictures.py` ถ่ายภาพกลางวัน เย็น กลางคืน
