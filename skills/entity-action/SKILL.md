---
name: entity-action
description: >
  ตรวจว่า candidate เป็น schema.org/Action (การกระทำที่มีชื่อเฉพาะซึ่งมีผู้กระทำ วัตถุ และผลลัพธ์) หรือไม่ ใช้โดย Specialized Agent - Action เพื่อยืนยัน type ระบุ subtype และ match กับ index.md ใช้น้อยมาก ส่วนใหญ่ควรส่งต่อไป type อื่น
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Action"
---

# Specialized Agent — Action

ขอบเขต: การกระทำ/กระบวนการที่ถูกอ้างถึงเป็นหน่วยเฉพาะ (schema.org/Action) -- ขอบเขตแคบและทับซ้อนกับ Event/Intangible มาก

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Action)
- การกระทำที่มีชื่อเรียกเฉพาะและมีผู้กระทำ-วัตถุชัด (เช่น ภารกิจ/โครงการที่ระบุชื่อ)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- เหตุการณ์ที่มีชื่อ จัดเป็นครั้ง -> Event
- ศัพท์กระบวนการ/วิธีการเชิงแนวคิด (การชำระเงินดิจิทัล, 垂直起降) -> Intangible (DefinedTerm)
- กริยาทั่วไป -> ไม่สกัด

## Subtype ที่อนุญาต (schema.org)
- ConsumeAction
- CreateAction
- TradeAction
- TransferAction
- AchieveAction
- SearchAction

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- เกณฑ์เข้า type นี้ยังไม่มีกฎ/ตัวอย่างจากข้อมูลจริง -- ผู้ใช้ต้องกำหนดเกณฑ์ก่อน จนกว่าจะกำหนดให้ส่ง reclassify_request ไป Event หรือ Intangible ตามที่ใกล้ที่สุด

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| (ยังไม่มีตัวอย่างจากข้อมูลจริง) | | |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Action` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
