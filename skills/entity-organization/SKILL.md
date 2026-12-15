---
name: entity-organization
description: >
  ตรวจว่า candidate เป็น schema.org/Organization (องค์กร บริษัท สถาบัน หน่วยงาน ทีมกีฬา) หรือไม่ ใช้โดย Specialized Agent - Organization เพื่อยืนยัน type ระบุ subtype และ match กับ index.md
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  version: "0.2-draft"
  schema-org-type: "Organization"
---

# Specialized Agent — Organization

ขอบเขต: องค์กรทุกชนิดที่มีชื่อเฉพาะ (schema.org/Organization)

> DRAFT: เขียนจากนิยาม schema.org + กฎที่ผู้ใช้ตัดสินไว้แล้ว ข้อที่ยังกำกวมอยู่ในหัวข้อ "กรณีกำกวม" (ผู้ใช้เป็นผู้ตัดสิน ห้ามเดา)

## Inclusion criteria (เข้า Organization)
- บริษัท/แบรนด์ในฐานะผู้ผลิต (ไนกี้, Nike, 耐克)
- มหาวิทยาลัย สถาบันวิจัย ศูนย์วิจัย ห้องปฏิบัติการของหน่วยงาน
- หน่วยงานรัฐ องค์กรระหว่างประเทศ สมาคม ลีก (NBA, World Athletics, ธนาคารแห่งประเทศไทย)
- ทีมกีฬา/อีสปอร์ต (EDG, ทีมจีน)

## Exclusion criteria (ไม่เข้า -> ส่ง reclassify_request)
- ชื่อเมือง/ประเทศ -> Place
- ตัวสินค้า -> Product; ซอฟต์แวร์/แพลตฟอร์ม/เกม -> CreativeWork
- งานแข่งขัน/ประชุม -> Event

## Subtype ที่อนุญาต (schema.org)
- Corporation
- EducationalOrganization (CollegeOrUniversity)
- GovernmentOrganization
- NGO
- SportsOrganization
- SportsTeam
- ResearchOrganization
- MedicalOrganization
- NewsMediaOrganization
- LocalBusiness

## กรณีกำกวม (รอผู้ใช้ตัดสิน)
- วารสารวิชาการ: ชื่อวารสารเป็น Organization เสมอ แม้มี 《》 (ตัดสินแล้ว 2026-11-20); ชื่อบทความ/หนังสือเฉพาะเล่ม -> reclassify_request -> CreativeWork
- ราชวงศ์ (汉朝 ฮั่น / 明朝 หมิง) = Organization subtype GovernmentOrganization (ผู้ใช้อนุมัติ 2026-11-20; Claude เลือก รอยืนยันเมื่อเจอข้อมูลจริง) ส่วนกลุ่มคน เช่น 汉族 (ชาวฮั่น) -> reclassify_request -> Intangible

## ตัวอย่าง
| cn / th | type | subtype |
|---|---|---|
| 北京体育大学 / มหาวิทยาลัยกีฬาปักกิ่ง | Organization | CollegeOrUniversity |
| EDG | Organization | SportsTeam |

## รูปแบบคำตอบ (SpecializeResult)
- `status`: `matched` | `no_match` | `reclassify_request`
- `inferred_type`: `Organization` เมื่อเข้าเกณฑ์ เมื่อไม่เข้าเกณฑ์ให้ใส่ type ที่เหมาะกว่าจากรายการ type ที่ระบบรองรับ พร้อม `inference_reason`
- `subtype`: ค่า schema.org จากรายการข้างบน หรือเว้นว่างถ้าไม่แน่ใจ (ห้ามเดา)
- `matched`: ต้องเรียก `read_index` จริงและคัดลอกบรรทัดที่ตรงมาใส่ `matched_evidence` (fuzzy >= 80%) ไม่เช่นนั้นตอบ `no_match`
- ห้ามตัดสินกรณีในหัวข้อ "กรณีกำกวม" เอง ให้ตอบ `no_match` (หรือ `reclassify_request` ถ้าชัดว่าไม่ใช่ type นี้) พร้อมระบุความกำกวมใน `inference_reason` เพื่อให้ผู้ใช้ตัดสิน
