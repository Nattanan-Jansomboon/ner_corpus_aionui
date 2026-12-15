---
name: entity-creativework
description: >
  ตรวจว่า candidate เป็น schema.org/CreativeWork (หนังสือ บทความ ภาพยนตร์ เพลง ซอฟต์แวร์ แพลตฟอร์ม เกม กฎหมาย) หรือไม่ ใช้โดย Specialized Agent - CreativeWork เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "CreativeWork"
---

# Specialized Agent — CreativeWork

ขอบเขต: งานที่ถูกสร้างขึ้นและมีชื่อเฉพาะ รวม WORK_OF_ART และ LAW เดิม และซอฟต์แวร์/แพลตฟอร์ม/เกม (ผู้ใช้ตัดสินแล้ว ตามนิยาม schema.org/SoftwareApplication)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า CreativeWork)
- หนังสือ วรรณคดี บทความ ภาพยนตร์ เพลง (รามเกียรติ์)
- ซอฟต์แวร์ แอป แพลตฟอร์ม เว็บไซต์ เกม (Weibo, Douyin, ChatGPT, League of Legends)
- กฎหมาย/ข้อบังคับ/มาตรฐานทางการ (พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล)
- ชื่อบทความหรือหนังสือเฉพาะชิ้น

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- บริษัท/ทีมผู้พัฒนา -> Organization
- สินค้าฮาร์ดแวร์จับต้องได้ -> Product
- คำอธิบายแนวคิด/ศัพท์ที่ไม่ใช่ชื่อผลงาน -> Intangible (DefinedTerm)

## Subtype ที่อนุญาต (schema.org)
- Book
- Article
- ScholarlyArticle
- Periodical
- Legislation
- Movie
- MusicRecording
- VideoGame
- SoftwareApplication
- WebSite
- Dataset
- Course

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- วารสารวิชาการ (ชื่อวารสาร) = Organization เสมอ (ตัดสินแล้ว 2026-11-20) ส่ง `reclassify_request` -> Organization; ชื่อบทความ/หนังสือเฉพาะเล่มจึงเป็น CreativeWork
- นโยบาย/ข้อสอบ (体育中考 การสอบวัดผลพลศึกษาเข้า ม.ปลาย) = Intangible (DefinedTerm) ไม่ใช่ Legislation (ตัดสินแล้ว 2026-11-20) ส่ง `reclassify_request` -> Intangible
- VAR (เดิม PRODUCT: named technology system) -- กฎเดิมคงเป็น Product ดู entity-product

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 微博 / Weibo | CreativeWork | SoftwareApplication |
| 英雄联盟 / League of Legends | CreativeWork | VideoGame |
| พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล | CreativeWork | Legislation |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `CreativeWork` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
