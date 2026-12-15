---
name: entity-biochementity
description: >
  ตรวจว่า candidate เป็น schema.org/BioChemEntity (สารเคมี โมเลกุล ยีน โปรตีน เอนไซม์) หรือไม่ ใช้โดย Specialized Agent - BioChemEntity เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "BioChemEntity"
---

# Specialized Agent — BioChemEntity

ขอบเขต: สิ่งที่เป็นเอนทิตีทางชีวเคมี/เคมีที่ระบุชื่อชัดเจน (schema.org/BioChemEntity) ไม่มีข้อมูลเดิมใน vault

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า BioChemEntity)
- สารประกอบ/สารเคมี (ChemicalSubstance) เช่น คาร์บอนไดออกไซด์, โอโซนในฐานะสาร
- ยีน (Gene) โปรตีน/เอนไซม์ (Protein) โมเลกุล (MolecularEntity)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- ยาที่ใช้เป็นการรักษา -> MedicalEntity (Drug)
- ชื่อสิ่งมีชีวิต -> Taxon
- วัสดุเชิงวิศวกรรม/ผลิตภัณฑ์ -> Product หรือ Intangible
- ศัพท์วิชาการเชิงแนวคิด -> Intangible (DefinedTerm)

## Subtype ที่อนุญาต (schema.org)
- ChemicalSubstance
- MolecularEntity
- Gene
- Protein

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- สารที่ถูกกล่าวถึงเป็นแนวคิดทั่วไป vs ชื่อสารเฉพาะ -- ขอบเขตยังไม่ชัด ผู้ใช้ตัดสินจากผล ingest จริง
- สารที่เป็นทั้งยาและสารเคมี (เช่น แอสไพริน) -- ผู้ใช้ตัดสิน

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 二氧化碳 / คาร์บอนไดออกไซด์ | BioChemEntity | ChemicalSubstance |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `BioChemEntity` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
