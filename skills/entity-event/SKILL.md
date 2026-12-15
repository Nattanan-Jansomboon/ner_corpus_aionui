---
name: entity-event
description: >
  ตรวจว่า candidate เป็น schema.org/Event (งานหรือเหตุการณ์ที่มีชื่อเฉพาะ เช่น การแข่งขัน การประชุม เทศกาล) หรือไม่ ใช้โดย Specialized Agent - Event เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Event"
---

# Specialized Agent — Event

ขอบเขต: งาน/เหตุการณ์ที่มีชื่อเฉพาะและมีช่วงเวลาจัด (schema.org/Event)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Event)
- การแข่งขันกีฬาหรืออีสปอร์ตที่มีชื่อ (เอเชียนเกมส์หางโจว2023, LoL World Championship)
- การประชุม/ซัมมิต/นิทรรศการ/เทศกาล (การประชุมเอเปค)
- ชื่อชุดงานทั่วไปเป็น parent (เอเชียนเกมส์) -- เก็บได้และ cross-reference กับครั้งที่จัดเฉพาะ

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- นโยบาย/การสอบที่จัดประจำและมีผลบังคับ (体育中考) -> Intangible (ดูหัวข้อกรณีกำกวม)
- วันที่/ช่วงเวลาล้วน ๆ -> ไม่สกัด
- องค์กรผู้จัด -> Organization; สถานที่จัด -> Place

## Subtype ที่อนุญาต (schema.org)
- SportsEvent
- MusicEvent
- Festival
- BusinessEvent
- EducationEvent
- ExhibitionEvent
- SocialEvent
- PublicationEvent

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- 体育中考 (เดิม LAW) = Intangible (DefinedTerm) ไม่ใช่ Event (ตัดสินแล้ว 2026-11-20) ส่ง `reclassify_request` -> Intangible
- เหตุการณ์ในอดีตเชิงประวัติศาสตร์ (สงคราม ปฏิวัติ) -- ยังไม่มีกฎ

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 2023年杭州亚运会 / เอเชียนเกมส์หางโจว2023 | Event | SportsEvent |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Event` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
