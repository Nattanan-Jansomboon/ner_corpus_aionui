---
name: entity-product
description: >
  ตรวจว่า candidate เป็น schema.org/Product (สินค้า/ผลิตภัณฑ์จับต้องได้ที่มีแบรนด์หรือรุ่น) หรือไม่ ใช้โดย Specialized Agent - Product เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Product"
---

# Specialized Agent — Product

ขอบเขต: ผลิตภัณฑ์จับต้องได้ระบุด้วยแบรนด์+รุ่น (schema.org/Product) ซอฟต์แวร์/แพลตฟอร์ม/เกมไม่อยู่ที่นี่ -> CreativeWork

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Product)
- สินค้าที่มีแบรนด์และรุ่น/ซีรีส์ (Nike Vaporfly, iPhone)
- ระบบ/อุปกรณ์เทคโนโลยีที่มีชื่อเฉพาะ (VAR -- กฎเดิมของผู้ใช้: named technology system = Product)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- ซอฟต์แวร์ แอป แพลตฟอร์ม เกม -> CreativeWork
- หมวดหมู่/แนวคิดเทคโนโลยีไม่มีแบรนด์ (อุปกรณ์สวมใส่อัจฉริยะ, 碳板技术) -> Intangible (DefinedTerm)
- ยา/อุปกรณ์การแพทย์ -> MedicalEntity
- บริษัทผู้ผลิต -> Organization

## Subtype ที่อนุญาต (schema.org)
- Product
- IndividualProduct
- ProductModel
- Vehicle
- SomeProducts

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- อุปกรณ์สวมใส่ (wearable): ถ้าเป็นสินค้ามี brand+รุ่น = Product; ถ้าเป็นหมวด/concept (智能穿戴设备, 可穿戴设备) -> reclassify_request -> Intangible (DefinedTerm) (ตัดสินแล้ว; เลิก domain)
- VAR: ยืนยันว่ายังเป็น Product หลังย้ายซอฟต์แวร์ไป CreativeWork

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 耐克 Vaporfly / Nike Vaporfly | Product | ProductModel |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Product` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
