# ชุดสกิลทำเกม Roblox

![หมู่บ้านแฟนตาซีที่ต่อจากชิ้นส่วนชุดเดียว ถ่ายตอนเล่นจริงใน Roblox Studio](docs/village-square.jpg)

สกิลสำหรับ Claude Code และ Codex รวมสิ่งที่ได้จากการทำเกม MMO RPG บน Roblox หนึ่งเกมตั้งแต่ไอเดียจนพร้อมเปิด: วิธีทำงาน บทเรียนที่พลาดมาแล้ว เครื่องมือ และโค้ดที่ใช้ซ้ำได้

| สกิล | ใช้เมื่อ |
|---|---|
| [`roblox-game-pro`](skills/roblox-game-pro/SKILL.md) | ทำหรือแก้ทั้งเกม: แผน แมพ บ้าน ระบบ เซฟ ขาย Robux สมดุล หน้าจอ ลดแลค เทส เปิดเกม **เริ่มที่ตัวนี้** |
| [`roblox-vfx-pro`](skills/roblox-vfx-pro/SKILL.md) | เอฟเฟกต์ท่าสกิลและท่าไม้ตาย |
| [`roblox-sculpt-pro`](skills/roblox-sculpt-pro/SKILL.md) | ปั้นโมเดล 3D ด้วยโค้ดใน Blender |
| [`roblox-meshy-clothing`](skills/roblox-meshy-clothing/SKILL.md) | เสื้อผ้า ผม รองเท้าจาก Meshy ให้ใส่กับตัวละครได้ |

## ตัวอย่างงาน

### หมู่บ้านจากชิ้นส่วนชุดเดียว

บ้าน 11 หลัง เดินเข้าได้ทุกหลัง ต่อจากชิ้นส่วนที่ปั้นด้วยโค้ด 129 แบบ ภาพทั้งหมดถ่ายตอนเล่นจริง โค้ดอยู่ใน [`village-kit`](skills/roblox-game-pro/assets/village-kit/README.md) บทเรียนอยู่ใน [`kit.md`](skills/roblox-game-pro/references/kit.md) ต้นไม้และดอกไม้ในภาพไม่ได้อยู่ใน repo นี้

| | |
|---|---|
| ![มองจากบนเนินฝั่งใต้](docs/village-above.jpg) | ![ลานกลางหมู่บ้านตอนกลางคืน](docs/village-night.jpg) |
| ![สะพานหินข้ามลำธาร](docs/village-bridge.jpg) | ![ในโรงเตี๊ยม](docs/village-inn.jpg) |

ชิ้นส่วนทั้งชุด:

![ชิ้นส่วน 129 แบบ](skills/roblox-game-pro/assets/village-kit/pieces.jpg)

### เอฟเฟกต์ท่าไม้ตาย (`roblox-vfx-pro`)

| ดาบตกจากฟ้า | ลูกลมหมุน |
|---|---|
| ![ดาบตกจากฟ้า](skills/roblox-vfx-pro/assets/gallery_sky.jpg) | ![ลูกลมหมุน](skills/roblox-vfx-pro/assets/gallery_gyre.jpg) |
| **น้ำแข็ง** | **การ์ตูนวาดมือ** |
| ![น้ำแข็ง](skills/roblox-vfx-pro/assets/gallery_rime.jpg) | ![การ์ตูนวาดมือ](skills/roblox-vfx-pro/assets/gallery_joy.jpg) |

### ปั้นโมเดลด้วยโค้ด (`roblox-sculpt-pro`)

![หัวมังกร ขวาน หีบสมบัติ](skills/roblox-sculpt-pro/assets/gallery.jpg)

## ติดตั้ง

```bash
./install.sh
```

ใส่ให้ทั้ง `~/.claude/skills` และ `~/.codex/skills` (ถ้ามี Codex) สกิลที่มีอยู่แล้วและไม่เหมือนกันจะถูกข้าม ไม่เขียนทับ ใส่เฉพาะเกมเดียวใช้ `./install.sh --to my-game/.claude/skills`

ต้องมี: Roblox Studio (เปิด MCP server ในหน้าต่าง Assistant), Python 3, Blender เฉพาะงานปั้นและ VFX

## ลองว่าใช้ได้

เปิดแมพเปล่าใน Studio แล้วรัน

```bash
python3 skills/roblox-game-pro/scripts/selftest.py
```

ลองทั้งโมดูลเซฟ การซื้อ กันคำขอปลอม กันวิ่งเร็ว และตัวตรวจแมพ ไม่เปลี่ยนอะไรในแมพและไม่แตะ DataStore จริง

จากนั้นพูดกับ Claude ตามปกติ เช่น "อยากทำเกมล่ามอน", "แมพโล่งอะ", "คนซื้อแล้วไม่ได้ของ", "พร้อมเปิดยัง"

## ลองอะไรแล้ว อะไรยัง

| เรื่อง | สถานะ |
|---|---|
| เขียนโค้ดเข้า Studio, playtest, ตรวจแมพ, โมดูลเซิร์ฟเวอร์ | ลองใน Studio บน Mac แล้ว (31 ธ.ค. 2026) |
| วิธีทำแมพ บ้าน VFX โมเดล | ใช้จริงในเกมที่ทำ |
| หมู่บ้านจากชิ้นส่วน (`village-kit`) | เดินผ่านทุกประตูและบันไดใน playtest แล้ว 30 เส้นทาง โมเดลยังไม่เคยอัปโหลดขึ้น Roblox |
| เซฟและการซื้อบนเซิร์ฟเวอร์จริง ผู้เล่นจริงหลายคน มือถือจริง | **ยังไม่ได้พิสูจน์** โมดูลลองกับที่เก็บข้อมูลจำลองเท่านั้น |
| Windows | ยังไม่ได้ลอง |

## ไม่ได้ใส่มา

- `Combined_Templates.zip` แม่แบบเสื้อผ้าเป็นของ Roblox ดาวน์โหลดเองตาม `roblox-meshy-clothing/references/roblox-rules.md`
- สกิลที่คนอื่นทำ และ `roblox-map-pro` ที่ยังเขียนไม่เสร็จ

## เพิ่มบทเรียน

เจอกับดักใหม่ เขียนลง `references/` ของสกิลที่ตรงหมวด ก่อน push ทุกครั้งรัน

```bash
python3 skills/roblox-game-pro/scripts/scan_secrets.py .
```
