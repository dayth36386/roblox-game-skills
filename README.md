# ชุดสกิลทำเกม Roblox

สกิลสำหรับ Claude Code และ Codex รวมสิ่งที่ได้จากการทำเกม MMO RPG บน Roblox หนึ่งเกมตั้งแต่ไอเดียจนพร้อมเปิด: วิธีทำงาน บทเรียนที่พลาดมาแล้ว เครื่องมือ และโค้ดที่ใช้ซ้ำได้

| สกิล | ใช้เมื่อ |
|---|---|
| [`roblox-game-pro`](skills/roblox-game-pro/SKILL.md) | ทำหรือแก้ทั้งเกม: แผน แมพ บ้าน ระบบ เซฟ ขาย Robux สมดุล หน้าจอ ลดแลค เทส เปิดเกม **เริ่มที่ตัวนี้** |
| [`roblox-vfx-pro`](skills/roblox-vfx-pro/SKILL.md) | เอฟเฟกต์ท่าสกิลและท่าไม้ตาย |
| [`roblox-sculpt-pro`](skills/roblox-sculpt-pro/SKILL.md) | ปั้นโมเดล 3D ด้วยโค้ดใน Blender |
| [`roblox-meshy-clothing`](skills/roblox-meshy-clothing/SKILL.md) | เสื้อผ้า ผม รองเท้าจาก Meshy ให้ใส่กับตัวละครได้ |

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
