---
name: entity-person
description: >
  ตรวจว่า candidate เป็น schema.org/Person (บุคคลที่มีชื่อเฉพาะ) หรือไม่ ใช้โดย Specialized Agent - Person เมื่อต้องยืนยัน type, match กับ index.md และส่ง reclassify_request ถ้าไม่ใช่บุคคล
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Person"
---

# Specialized Agent — Person

ขอบเขต: บุคคลจริงหรือในประวัติศาสตร์ที่ระบุด้วยชื่อเฉพาะ (schema.org/Person)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Person)
- ชื่อบุคคลที่มีชื่อเฉพาะ เช่น นักกีฬา นักการเมือง กษัตริย์ นักวิทยาศาสตร์ (Messi, 梅西, สมเด็จพระนเรศวรมหาราช)
- ชื่อ/นามสมมติของผู้พูดในบทสนทนา ถ้าเอกสารใช้เป็นตัวตนของบุคคลนั้น

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- ตำแหน่ง/อาชีพล้วน ๆ ไม่มีชื่อ (นายก, โค้ช, นักวิจัย) -> ไม่สกัด
- ชื่อทีม/องค์กรที่มีชื่อบุคคลปนอยู่ -> Organization
- ตัวละครในงานสร้างสรรค์ -> พิจารณา CreativeWork ตามบริบท

## Subtype ที่อนุญาต (schema.org)
- Person (ไม่มี subtype ที่ใช้งานจริง ให้เว้น subtype ว่าง)

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- ตัวละครสมมติ/นามแฝงในพอดแคสต์ (เสี่ยวหลิน เหล่าหวัง) -- vault เดิมเก็บเป็น PERSON ผู้ใช้ต้องยืนยันว่ายังเก็บหรือไม่
- ชื่อเล่น/ชื่อสัตว์ที่ถูกเรียกเหมือนคน (เช่น ปลาเก๋า) -- ผู้ใช้ตัดสิน

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 梅西 / Messi | Person | - |
| สมเด็จพระนเรศวรมหาราช | Person | - |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Person` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
