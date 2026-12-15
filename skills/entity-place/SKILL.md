---
name: entity-place
description: >
  ตรวจว่า candidate เป็น schema.org/Place (ประเทศ เมือง จังหวัด แม่น้ำ ภูเขา สนามบิน สนามกีฬา สถานที่สำคัญ) หรือไม่ ใช้โดย Specialized Agent - Place เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Place"
---

# Specialized Agent — Place

ขอบเขต: สถานที่ทางภูมิศาสตร์/การปกครอง/สิ่งก่อสร้างที่มีชื่อเฉพาะ (schema.org/Place) รวม GPE, LOC, FAC เดิม

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Place)
- ประเทศ รัฐ จังหวัด เมือง (กรุงเทพมหานคร, หางโจว, เซี่ยงไฮ้)
- ลักษณะภูมิประเทศ แหล่งน้ำ (แม่น้ำเจ้าพระยา)
- สิ่งก่อสร้าง/สถานที่ (สนามบินสุวรรณภูมิ สนามกีฬา)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- องค์กรที่ตั้งชื่อตามเมือง (มหาวิทยาลัยกีฬาเซี่ยงไฮ้) -> Organization
- ทีมชาติ/ทีมที่ใช้ชื่อประเทศ (ทีมจีน) -> Organization
- สัญชาติ/กลุ่มคน (คนไทย) -> Intangible (Audience) รอผู้ใช้ยืนยัน
- งานที่จัดในเมืองนั้น -> Event

## Subtype ที่อนุญาต (schema.org)
- Country
- State
- City
- AdministrativeArea
- Landform / Mountain
- BodyOfWater
- CivicStructure
- Airport
- StadiumOrArena
- LandmarksOrHistoricalBuildings
- TouristAttraction

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- วัตถุท้องฟ้า (ดาวเสาร์ 土星, โลก) = Place subtype AstronomicalBody (ตั้งเอง ไม่มีใน schema.org; ผู้ใช้อนุมัติ 2026-11-20 รอยืนยันเมื่อเจอข้อมูลจริง)
- ชื่อเดียวกันถอดเสียงต่างกัน (หางโจว/หังโจว) -- ใช้ cn เป็นตัวยึดตอน match ผู้ใช้เลือกรูปไทย canonical

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 杭州 / หางโจว | Place | City |
| สนามบินสุวรรณภูมิ | Place | Airport |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Place` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
