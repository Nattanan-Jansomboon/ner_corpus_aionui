---
name: entity-taxon
description: >
  ตรวจว่า candidate เป็น schema.org/Taxon (หน่วยอนุกรมวิธาน: สปีชีส์ สกุล วงศ์ ฯลฯ ของสิ่งมีชีวิต) หรือไม่ ใช้โดย Specialized Agent - Taxon เพื่อยืนยัน type และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Taxon"
---

# Specialized Agent — Taxon

ขอบเขต: ชื่อกลุ่ม/ชนิดของสิ่งมีชีวิตที่ระบุได้ทางอนุกรมวิธาน (schema.org/Taxon) ไม่มีข้อมูลเดิมใน vault

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Taxon)
- ชื่อสปีชีส์/สกุล/วงศ์ ทั้งชื่อวิทยาศาสตร์และชื่อสามัญที่ชี้ชนิดชัดเจน (เสือโคร่ง Panthera tigris, 大熊猫 แพนด้ายักษ์)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- คำกว้าง ๆ ที่ไม่ระบุชนิด (นก ปลา ต้นไม้) -> ไม่สกัด
- ชื่อเล่น/มาสคอตที่ใช้ชื่อสัตว์ -> พิจารณา Person/Product ตามบริบท
- เชื้อโรคในบริบททางการแพทย์ -> พิจารณา MedicalEntity ผู้ใช้ตัดสิน

## Subtype ที่อนุญาต (schema.org)
- Taxon (schema.org ไม่มี subtype; ถ้ามี taxonRank ให้เขียนในหมายเหตุ)

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- อาหาร/วัตถุดิบที่ชื่อเดียวกับสิ่งมีชีวิต (ปลาเก๋าในเมนู) -- ผู้ใช้ตัดสิน
- ไวรัส/แบคทีเรีย -- Taxon หรือ MedicalEntity รอผู้ใช้

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 大熊猫 / แพนด้ายักษ์ | Taxon | - |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Taxon` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
