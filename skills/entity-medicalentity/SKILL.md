---
name: entity-medicalentity
description: >
  ตรวจว่า candidate เป็น schema.org/MedicalEntity (โรค อาการ ยา หัตถการ การตรวจ อวัยวะ อุปกรณ์การแพทย์) หรือไม่ ใช้โดย Specialized Agent - MedicalEntity เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "MedicalEntity"
---

# Specialized Agent — MedicalEntity

ขอบเขต: ศัพท์/ชื่อเฉพาะทางการแพทย์ที่ระบุสิ่งหนึ่งชัดเจน (schema.org/MedicalEntity)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า MedicalEntity)
- โรค/ภาวะ/อาการ (MedicalCondition)
- ยา/สารออกฤทธิ์ที่ใช้รักษา (Drug)
- หัตถการ/การรักษา/การตรวจ (MedicalProcedure, MedicalTherapy, MedicalTest)
- โครงสร้างกายวิภาค (AnatomicalStructure)
- อุปกรณ์การแพทย์ (MedicalDevice)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- สารเคมี/โมเลกุล/ยีน/โปรตีนในมุมชีวเคมี -> BioChemEntity
- ศัพท์สุขภาพทั่วไปที่ไม่ระบุสิ่งเฉพาะ -> Intangible (DefinedTerm)
- โรงพยาบาล/หน่วยงานการแพทย์ -> Organization
- สินค้าสุขภาพที่มีแบรนด์ -> Product

## Subtype ที่อนุญาต (schema.org)
- MedicalCondition
- Drug
- MedicalProcedure
- MedicalTest
- MedicalTherapy
- AnatomicalStructure
- MedicalDevice
- MedicalSign

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- ความดันโลหิต (เดิม TECHNICAL_TERM / Healthcare) -- MedicalSign หรือ DefinedTerm ผู้ใช้ตัดสิน
- อุปกรณ์สวมใส่ (wearable) ด้านสุขภาพ: หมวด/concept เช่น 可穿戴设备 = Intangible (DefinedTerm) ตามกฎที่ตัดสินแล้ว (2026-11-20); เฉพาะรุ่นสินค้ามี brand = Product; MedicalDevice ยังรอผู้ใช้ตัดสิน

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 高血压 / ความดันโลหิตสูง | MedicalEntity | MedicalCondition |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `MedicalEntity` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
