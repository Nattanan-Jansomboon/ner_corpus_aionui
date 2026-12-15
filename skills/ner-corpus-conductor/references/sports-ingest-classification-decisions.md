# Sports-domain ingest: classification decisions

Decisions made during the 2026-07-10 batch ingest (files 403, 407, 409, 412, 414),
covering e-sports, sports data analytics, running shoe tech, sports medicine,
and youth sports education.
แปลงเป็น 11 type ของ schema.org แล้ว (2026-11-20)

## Academic journals as Organization (not CreativeWork)

ชื่อวารสารวิชาการเป็น **Organization** เสมอ (ผู้ใช้ตัดสิน) ไม่ว่าจะเป็นประธานของประโยค ถูกอ้างเป็นแหล่งอ้างอิง หรือมี 《》:

- "Journal of Sports Research ก็ได้ตีพิมพ์บทความ" (วารสารวิจัยการกีฬาตีพิมพ์บทความ) → Organization
- "《中国运动医学杂志》作为国内权威的学术期刊" (วารสารการแพทย์การกีฬาจีน ในฐานะวารสารวิชาการชั้นนำของประเทศ) → Organization

Rule of thumb: ชื่อวารสาร = Organization / ชื่อบทความหรือหนังสือเฉพาะเล่ม = CreativeWork

> [!note] แก้ความขัดแย้งเดิม
> ไฟล์เดิมเขียนว่า 《中国运动医学杂志》 เป็น WORK_OF_ART ทั้งที่หัวข้อบอก ORG — ตัดสินแล้วว่าเป็น Organization

**Edge case — user correction history:**
- 409.zh-th.txt: initially classified `Journal of Sports Research` as CreativeWork,
  user corrected → "ในบริบทนี้ Journal of Sports Research เป็น Organization"
- 414.zh-th.txt: `Journal of Physical Education / 《体育学刊》` (วารสารพลศึกษา) — user skipped entirely

## Sports policy/exam system as Intangible

`体育中考` (การสอบวัดผลพลศึกษาเข้า ม.ปลาย) — classified as **Intangible** (`DefinedTerm`)
เป็นระบบ/นโยบายที่เป็นแนวคิด ไม่ใช่ตัวบทกฎหมาย และไม่ใช่ Event (เกิดซ้ำ ไม่ใช่ครั้งเดียว) ไม่ใช่ Organization

> [!note] เปลี่ยนเหตุผลตามคำสั่งผู้ใช้ 2026-11-20
> เดิมจัดเป็น LAW (กฎหมาย) เพราะรัฐบังคับใช้ คล้ายกฎระเบียบ

## Wearable device split (ไม่มี domain แล้ว)

| Chinese | Thai | Type (subtype) | บริบทที่ใส่ใน Comment |
|---------|------|----------------|------------------------|
| 智能穿戴设备 | อุปกรณ์สวมใส่อัจฉริยะ | Intangible (`DefinedTerm`) | sports-tech / IT — เน้นเทคโนโลยีอัจฉริยะที่เชื่อมต่อ |
| 可穿戴设备 | อุปกรณ์สวมใส่ได้ (wearable devices) | Intangible (`DefinedTerm`) | injury-prevention / การแพทย์ — เน้นการติดตามสรีรวิทยา |

แยกเป็น 2 entity พร้อม cross-reference กัน การแยกยังยึดบริบทเอกสาร: 智能穿戴设备 อยู่ในบริบท sports-tech-IT, 可穿戴设备 อยู่ในบริบท sports-injury-prevention-and-medicine

## Entity types per document

ตารางนับจากการ ingest เดิมที่ใช้ type เก่า (แปลงเป็น type ใหม่แล้ว; วันที่ไม่ถูกสกัดอีก)

| File | Topic | Organization | Product | Intangible (term) | Other | Skipped |
|------|-------|--------------|---------|-------------------|-------|---------|
| 403 | e-sports | 4 | 1 | 1 | 3 Event, 2 Place, 1 CreativeWork (เดิมมี 1 DATE ซึ่งเลิกเก็บ) | 0 |
| 407 | sports analytics | 3 | 1 | 1 | 0 | 3 (term, ordinal) |
| 409 | running shoe tech | 3 | 1 | 1 | 0 | 1 (org) |
| 412 | injury prevention | 2 | 0 | 4 | 1 CreativeWork | 1 (term) |
| 414 | youth sports ed | 1 | 0 | 0 | 1 Intangible (เดิม LAW) | 1 (work) |
