# Entity Classification Decisions — Sports & Technology Domain

Patterns observed during ingest of bilingual ZH-TH documents in the sports data and sports technology domain.
แปลงเป็น 11 type ของ schema.org แล้ว (2026-11-20) — เหตุผลของการตัดสินเดิมคงไว้ทั้งหมด

> [!info] Type ที่ใช้
> Action · BioChemEntity · CreativeWork · Event · Intangible · MedicalEntity · Organization · Person · Place · Product · Taxon
> ชนิดย่อยเก็บใน frontmatter field `subtype` ไม่มี field `domain` อีกแล้ว

## Academic Journals and Publishing Bodies

| Candidate | Classify As | Reason |
|-----------|-------------|--------|
| Journal of Sports Research / 《体育学研究》 (วารสารวิจัยการกีฬา) | Organization | Publishing institution / media outlet with ISSN, editorial board, regular issues |
| Sports and Science / 《体育与科学》 (กีฬาและวิทยาศาสตร์) | Organization | Same logic — journal as publishing platform |

**Rule:** ชื่อวารสารเป็น Organization **เสมอ** แม้มี 《》 หรือถูกอ้างถึงเป็นแหล่งอ้างอิง Classify เป็น CreativeWork เฉพาะงานชิ้นเดียว (ชื่อบทความ ชื่อหนังสือ เพลง ภาพยนตร์)

## Technology Systems and Platforms

| Candidate | Classify As | Reason |
|-----------|-------------|--------|
| VAR (Video Assistant Referee / ระบบผู้ช่วยผู้ตัดสินวิดีโอ) | Product | Specific named technology system used in football — not a generic concept |
| Nike Vaporfly | Product | Specific named product series from a manufacturer |
| League of Legends (เกมออนไลน์) | CreativeWork (`VideoGame`) | ซอฟต์แวร์/เกม ตามนิยาม schema.org (ผู้ใช้ตัดสิน 2026-11-20) |
| 智能穿戴设备 / อุปกรณ์สวมใส่อัจฉริยะ | Intangible (`DefinedTerm`) | General class of technology, not a specific branded product |
| 碳板技术 / เทคโนโลยีแผ่นคาร์บอน | Intangible (`DefinedTerm`) | Materials/engineering concept, not a branded product |

**Rule:** brand name + product model ของสินค้าจับต้องได้ → Product / ซอฟต์แวร์ แพลตฟอร์ม เกม → CreativeWork / หมวดหมู่หรือ concept ของเทคโนโลยี → Intangible

## Sports Analytics Metrics

| Candidate | Classify As | Reason |
|-----------|-------------|--------|
| 真实命中率 / อัตราการทำประตูที่แท้จริง (true shooting %) | Intangible (`DefinedTerm`) | Data analytics metric |
| 每回合得分 / แต้มต่อการครองบอล (points per possession) | Intangible (`DefinedTerm`) | Data analytics metric |

**Rule:** ตัวชี้วัดผลงานและสถิติด้านกีฬา → Intangible (`DefinedTerm`) (เดิมแยกเป็น IT Domain — เลิก `domain` แล้ว)

## International Sports Organizations

| Candidate | Classify As | Reason |
|-----------|-------------|--------|
| World Athletics / 国际田联 (สหพันธ์กรีฑานานาชาติ) | Organization | International governing body |
| NBA | Organization | Professional sports league / organization |

## Parent–Subunit Organization Relationships

| Parent Organization | Subunit Organization | Relationship |
|---------------------|----------------------|--------------|
| 北京体育大学 (มหาวิทยาลัยกีฬาปักกิ่ง) | 中国体育大数据中心 (ศูนย์ข้อมูลใหญ่ด้านกีฬาจีน) | University → Research Center |
| Nike (耐克) | Nike Sports Research Lab (耐克运动研究实验室) | Company → R&D Lab |

**Cross-reference both directions at entity creation time.**

## Recurring Policy / Exam System

| Candidate | Classify As | Reason |
|-----------|-------------|--------|
| 体育中考 (การสอบวัดผลพลศึกษาเข้า ม.ปลาย) | Intangible (`DefinedTerm`) | ระบบ/นโยบายที่เป็นแนวคิด ไม่ใช่ Event (เกิดซ้ำ ไม่ใช่ครั้งเดียว) |

> [!note] เปลี่ยนเหตุผลตามคำสั่งผู้ใช้ 2026-11-20
> เดิมจัดเป็น LAW (มีผลบังคับ คล้ายกฎระเบียบ) ตอนนี้เป็น Intangible ไม่ใช่ตัวบทกฎหมาย (`Legislation`)

## Context-dependent Terms (แทนกฎ domain เดิม)

เลิกใช้ field `domain` — คำที่ความหมายใกล้กันแต่บริบทต่างกันให้แยกเป็น 2 entity, cross-reference กัน และเขียนบริบทใน `หมายเหตุ / Comment`

| Chinese | Thai | Type (subtype) | บริบท |
|---------|------|----------------|--------|
| 智能穿戴设备 | อุปกรณ์สวมใส่อัจฉริยะ | Intangible (`DefinedTerm`) | sports-tech / IT |
| 可穿戴设备 | อุปกรณ์สวมใส่ได้ | Intangible (`DefinedTerm`) | injury-prevention / การแพทย์ |

## รอยืนยัน — Claude เลือกแทนผู้ใช้ (2026-11-20)

> [!warning] ยังไม่ใช่การตัดสินสุดท้าย
> ผู้ใช้อนุมัติตามข้อเสนอ แต่ยังไม่เคยเจอกรณีจริงใน ingest ถ้าเจอข้อมูลจริงที่ขัดแย้ง ให้ถามผู้ใช้ก่อน

| กรณี | Classify As | เหตุผล |
|------|-------------|--------|
| ราชวงศ์ 汉朝 (ราชวงศ์ฮั่น) / 明朝 (ราชวงศ์หมิง) | Organization (`GovernmentOrganization`) | ระบอบปกครองใกล้เคียงองค์กรรัฐที่สุด |
| กลุ่มคน/ชาติพันธุ์ 泰国人 (คนไทย) / 汉族 (ชาวฮั่น) | Intangible (`Audience`) | schema.org ไม่มี type กลุ่มชาติพันธุ์ `Audience` ใกล้สุด |
| วัตถุท้องฟ้า 土星 (ดาวเสาร์) | Place (`AstronomicalBody`) | schema.org ไม่มี type นี้ จึงตั้ง subtype เอง |
