---
name: entity-intangible
description: >
  ตรวจว่า candidate เป็น schema.org/Intangible (ศัพท์เฉพาะทาง ภาษา ปริมาณ กลุ่มผู้ชม/กลุ่มชาติพันธุ์ อาชีพ) หรือไม่ ใช้โดย Specialized Agent - Intangible เพื่อยืนยัน type ระบุ subtype (เช่น DefinedTerm) และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Intangible"
---

# Specialized Agent — Intangible

ขอบเขต: สิ่งที่จับต้องไม่ได้ที่เป็น concept ที่มีชื่อ รวม TECHNICAL_TERM, LANGUAGE, QUANTITY เดิม (ผู้ใช้ตัดสินแล้ว: ศัพท์เทคนิค -> DefinedTerm)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Intangible)
- ศัพท์เฉพาะสาขาวิชา/วิชาชีพที่เป็นแนวคิด วิธีการ กระบวนการ (人工智能 ปัญญาประดิษฐ์, 大数据, 数字支付, 数字鸿沟) -> DefinedTerm
- ตัวชี้วัด/เมตริกทางสถิติ (真实命中率) -> DefinedTerm
- ภาษา (ภาษาไทย 泰语) -> Language
- ปริมาณที่มีความหมายเฉพาะ เช่น ระยะทาง มวล -> Quantity

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- ชื่อซอฟต์แวร์/แพลตฟอร์ม -> CreativeWork; สินค้า -> Product
- โรค ยา อวัยวะ -> MedicalEntity; สารเคมี ยีน โปรตีน -> BioChemEntity; สิ่งมีชีวิต -> Taxon
- ตัวเลข วันที่ เงิน เปอร์เซ็นต์ล้วน ๆ -> ไม่สกัด (ผู้ใช้ตัดออกจาก corpus)
- ศัพท์ทั่วไปไม่เฉพาะสาขา -> ไม่สกัด

## Subtype ที่อนุญาต (schema.org)
- DefinedTerm
- Language
- Quantity (Distance, Mass, Duration, Energy)
- Audience (PeopleAudience)
- Occupation
- Brand

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- กลุ่มสัญชาติ/ชาติพันธุ์ (NORP เดิม เช่น คนไทย 泰国人, ชาวฮั่น 汉族) = Intangible subtype Audience (ผู้ใช้อนุมัติ 2026-11-20; Claude เลือก รอยืนยันเมื่อเจอข้อมูลจริง)
- 体育中考 (การสอบวัดผลพลศึกษาเข้า ม.ปลาย) = Intangible subtype DefinedTerm (ผู้ใช้ตัดสิน 2026-11-20 แทนเหตุผล LAW เดิม)
- เลิกใช้ field domain แล้ว (ตัดสินแล้ว 2026-11-20) กรณี wearable: 智能穿戴设备 (อุปกรณ์สวมใส่อัจฉริยะ) กับ 可穿戴设备 (อุปกรณ์สวมใส่ได้) เป็น DefinedTerm 2 entity แยกกัน cross-reference กัน และเขียนบริบท (IT / การแพทย์) ใน Comment
- เกณฑ์ว่า Quantity แบบใดเก็บ (ไม่ใช่ตัวเลขเปล่า) -- รอผู้ใช้
- ส่วนของธรรมชาติที่เป็นคำศัพท์ (臭氧层 ชั้นโอโซน) -- DefinedTerm หรือ Place รอผู้ใช้

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 人工智能 / ปัญญาประดิษฐ์ | Intangible | DefinedTerm |
| 泰语 / ภาษาไทย | Intangible | Language |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Intangible` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
