---
name: ner-corpus-conductor
description: >
  Thai–Chinese Simplified NER corpus maintenance via CrewAI Flows.
  Use when running NERExtractionFlow (Stage 1) or NERWriteFlow (Stage 2)
  for ingesting documents, confirming new entities, writing entity pages,
  updating corpus indexes, and returning final JSON output.
  Covers agent roles, tool scoping, schema bootstrap, reclassify loop,
  schema.org 11-type classification, subtype field, frontmatter contracts, and log/summary upkeep.
license: Proprietary
compatibility: crewai>=1.15.6
metadata:
  author: HoneyBadger
  version: "3.0"
allowed-tools: ReadRootTool WriteRootTool ReadOverviewTool ReadIndexTool WriteEntityTool FileReadTool
---

# NER Corpus Conductor — CrewAI Edition

## Trigger

Use this skill whenever the task involves `NERExtractionFlow`, `NERWriteFlow`,
or any of the corpus helper functions (`_count_entities_in_type`, `_update_type_index`,
`_update_log`, `_update_summary`, `_update_root_index`).
Do not bypass this skill and write ad-hoc corpus logic — the skill encodes the
correct sequence, tool scoping rules, and format contracts for this project.

---

## Required Reading

Before executing any task in this skill, read the following reference files
from the skill's `references/` directory using `FileReadTool` (or equivalent):

| File | When to read |
|------|-------------|
| `references/entity-classification-decisions.md` | **Always** — canonical rules for type assignment |
| `references/cross-reference-patterns.md` | **Always** — bidirectional wiring patterns |
| `references/handling-non-utf8-sources.md` | Before every ingest (Stage 1) |
| `references/repeated-a-shortcut.md` | During Stage 2 confirm loop |
| `references/sports-ingest-classification-decisions.md` | When domain is sports / sports-tech |

Resolve paths relative to this skill's directory (available at runtime via the skill's `path`).  
**Do not proceed to Stage 1 or Stage 2 without loading at least the first two files.**

---

## Architecture Overview

```
POST /ingest  →  NERExtractionFlow.kickoff_async()
                    └─ run_pipeline()          @start
                         ├─ Bootstrap corpus context (overview.md + index.md)
                         ├─ Manager scout Task  → ExtractionResult (Pydantic)
                         ├─ _run_specialize_pass()  [loop per candidate]
                         │    └─ Specialized Agent Task → SpecializeResult
                         └─ Reclassify while-loop (max MAX_HOP=2)
                    └─ finalize_extraction()   @listen(run_pipeline)
                         └─ reclassify_request → manual_review
                    → returns List[Candidate]  (FastAPI caches in job store)

POST /confirm →  NERWriteFlow.kickoff_async()
                    └─ apply_and_write()       @start
                         ├─ matched  → WriteEntityTool.write(..., mode="append")
                         └─ confirm/edit → WriteEntityTool.write(..., mode="create")
                    └─ save_json()             @listen(apply_and_write)
                    └─ write_log()             @listen(save_json)
                    └─ update_corpus_files()   @listen(write_log)
                         ├─ _update_type_index()   per changed type
                         ├─ _update_type_overview() per changed type
                         ├─ _update_root_index()
                         └─ _update_summary()
                    → returns list[dict]  (final JSON output)
```

---

## Stage 1 — NERExtractionFlow

### Bootstrap (once per flow instance)

`run_pipeline()` อ่าน 2 ไฟล์ก่อนทำอะไรทั้งสิ้น:

```python
corpus_overview = _read("overview.md")   # ภาพรวม corpus, สถิติ, coverage
corpus_index    = _read("index.md")      # map type → path ใน vault
```

ทั้งสองถูก inject เข้า Task description ของ manager เป็น `CORPUS CONTEXT` block
**ห้ามอ่านซ้ำในรอบ specialize หรือ reclassify** — อ่านแค่ครั้งเดียวต่อ flow instance

### Manager Scout Task

- **Agent**: `manager_agent` (Scout/Manager role)
- **Tools**: `ReadRootTool`, `WriteRootTool`
- **Output schema**: `ExtractionResult` → `List[CandidateExtraction]`
- **Responsibilities**:
  - สกัด named entity ทุกตัวจาก raw text
  - ตั้ง `guessed_type` เป็นชื่อ CamelCase จาก `SPECIALIZED_TYPES` เท่านั้น (Action, BioChemEntity, CreativeWork, Event, Intangible, MedicalEntity, Organization, Person, Place, Product, Taxon) — โค้ด `_norm_type()` แปลงตัวพิมพ์ให้ แต่ให้สะกดตามนี้เสมอ
  - **ไม่สกัด** วันที่ เวลา จำนวนเงิน เปอร์เซ็นต์ ตัวเลข/ลำดับที่ (ตัด type เหล่านี้ออกจาก corpus แล้ว)
  - บันทึก `context_sentence` (ประโยคภาษาไทย) และ `context_sentence_cn` (ประโยคภาษาจีน) ต้นฉบับของแต่ละ entity คัดลอกจากเอกสารตรงตัว ห้ามแปลเอง ถ้าเอกสารไม่มีฝั่งจีนให้เป็น null (`cn` ใช้กติกาเดียวกัน)
  - กรองคำทั่วไป/ตำแหน่ง (เช่น "นายก") ออก — เก็บเฉพาะ named entity จริง
  - ใช้ corpus context ช่วย classify ให้แม่นขึ้น

### Specialize Pass (`_run_specialize_pass`)

วนทุก candidate ที่ยังไม่ `matched` หรือ `manual_review`:

- **Agent**: `specialized_agents[entity_type]` — 1 agent ต่อ 1 type
- **Tools ต่อ agent** (scoped เฉพาะ type ของตัวเอง):
  - `ReadOverviewTool(entity_type=T)` — อ่าน `Entity_type/T/overview.md`
  - `ReadIndexTool(entity_type=T)` — อ่าน `Entity_type/T/index.md`
  - `WriteEntityTool(entity_type=T)` — เขียนเฉพาะ `Entity_type/T/`
- **Output schema**: `SpecializeResult`
- **Sequence ที่ agent ต้องทำ**:
  1. เรียก `read_overview` → ยืนยันว่า candidate เข้าเกณฑ์ type นี้จริง (เช็ค exclusion rule)
  2. ถ้าเข้าเกณฑ์ → เรียก `read_index` → fuzzy match ≥ 80% กับรายชื่อที่อ่านได้จริง
  3. ถ้าไม่เข้าเกณฑ์ → ตอบ `status=reclassify_request` พร้อม `inference_reason` ระบุ type ที่เหมาะกว่า

**กฎ matched evidence** — ถ้า `status=matched` ต้อง set `matched_evidence` เป็นบรรทัดที่คัดลอกมาจาก index.md จริง
ถ้า `matched_evidence` ว่าง → code จะ auto-downgrade เป็น `no_match`:

```python
if r.status == "matched" and not (r.matched_evidence or "").strip():
    r.status = "no_match"
```

### Reclassify Loop

```python
for _ in range(MAX_HOP):   # MAX_HOP = 2
    pending = [c for c in candidates if c.status == "reclassify_request" and c.hop_count < MAX_HOP]
    if not pending:
        break
    for c in pending:
        c.hop_count += 1
        c.guessed_type = c.inferred_type or c.guessed_type
    _run_specialize_pass(candidates)
```

- CrewAI Flows ไม่รองรับ circular edge → loop เป็น plain Python while ใน `@start` method เดียว
- เกิน MAX_HOP → `finalize_extraction()` บังคับเป็น `manual_review`

### Candidate Status Values (Stage 1 output)

| status | ความหมาย |
|--------|-----------|
| `matched` | พบใน corpus แล้ว — ใช้ canonical form |
| `no_match` | ไม่พบใน corpus — ส่งไป user confirm |
| `reclassify_request` | agent แนะนำ type อื่น — วน loop ใหม่ |
| `manual_review` | เกิน MAX_HOP หรือ specialize error |

---

## Stage 2 — NERWriteFlow

### apply_and_write()

วนทุก candidate และตัดสินใจตาม status + decision:

```
matched  → WriteEntityTool.write(mode="append")   # append context sentence ทันที ไม่รอ confirm
confirm  → WriteEntityTool.write(mode="create")   # สร้างไฟล์ entity ใหม่
edit     → ใช้ edited_th / edited_type จาก ConfirmDecision แทน
skip     → c.status = f"{c.status}_skipped"       # ไม่เขียนอะไร
```

**ห้ามเรียก `WriteEntityTool._run()` ตรงๆ** — ใช้ `WriteEntityTool.write()` เสมอ
เพราะ `BaseTool._run()` ถูก CrewAI wrap และ argument passing อาจผิดพลาด

### Entity File — Frontmatter Schema (ครบทุก field)

```yaml
---
title: {final_th}
th: {final_th}
cn: {final_cn | null}
entity_type: {Type}             # CamelCase หนึ่งใน 11 type ของ schema.org
subtype: {subtype | null}       # ชนิดย่อยของ schema.org เช่น City, DefinedTerm
aliases: []
source_count: 1
first_seen: YYYY-MM-DD
updated: YYYY-MM-DD
tags: [lowercase_type]
confidence: medium
---
```

**กฎ subtype field**:
- เป็น subtype ของ schema.org ใต้ type หลัก เช่น `Place` → `City`, `Intangible` → `DefinedTerm`
- ไม่แน่ใจ → `null` (ห้ามเดา) — ไม่มี field `domain` อีกแล้ว

### Entity File — Body Sections (ครบทุก section)

```markdown
# {entity_name}

## ข้อมูลพื้นฐาน
- **ภาษาไทย:** {th}
- **ภาษาจีน:** {cn | -}
- **ประเภท:** {entity_type} ({subtype | null})
- **Aliases:** -

## บริบทที่พบ
| เอกสาร | ประโยคบริบท (ไทย) | ประโยคบริบท (จีน) | วันที่ ingest |
|--------|-------------------|-------------------|--------------|
| {source_doc} | {context_sentence} | {context_sentence_cn | -} | YYYY-MM-DD |

## หมายเหตุ / Comment

## Cross-references
```

### Corpus File Update Order (Stage 2 — ห้ามสลับลำดับ)

```
apply_and_write  →  save_json  →  write_log  →  update_corpus_files
                                                    ├─ _update_type_index()      ← per changed type
                                                    ├─ _update_type_overview()   ← per changed type
                                                    ├─ _update_root_index()      ← rebuild ทั้งไฟล์
                                                    └─ _update_summary()         ← rebuild ทั้งไฟล์
```

**อัปเดต corpus files ที่ปลาย flow เสมอ** — ไม่ใช่ทันทีหลัง write entity แต่ละตัว

---

## Log Format Contract

```
## [YYYY-MM-DD] ingest | {source_doc} | {N} new, {N} matched
## [YYYY-MM-DD] confirm | {th} | user: {choice}
```

**ห้ามใส่ skipped count** ใน ingest line — format กำหนดแค่ `new` และ `matched`
`skipped_count` คำนวณได้แต่ไม่เขียนลง log

---

## JSON Output Contract (Stage 2 สุดท้าย)

```json
[
  {
    "th": "...",
    "cn": "... | null",
    "entity_type": "Person | Place | ...",
    "subtype": "... | null",
    "status": "matched | new | skipped",
    "context_sentence": "...",
    "context_sentence_cn": "... | null"
  }
]
```

- **ทุก candidate ต้องอยู่ใน JSON** รวม matched และ skipped — ไม่ใช่แค่ new
- เรียงลำดับ: `entity_type` A-Z ก่อน, แล้ว `th` A-Z
- Raw JSON เท่านั้น — ห้ามมี markdown fence หรือ preamble
- `null` เมื่อ language form ไม่มั่นใจและ confidence ไม่ high

---

## Source Encoding — ตรวจก่อน ingest ทุกครั้ง

ไฟล์ต้นทางจาก Windows (หรือโฟลเดอร์ข้อมูล เช่น `data/`) บางไฟล์ไม่ใช่ UTF-8 — `_read()` อ่านเป็น UTF-8 ตรงๆ จะได้ garbage หรือ error

### ลำดับตรวจสอบ

```bash
# ตั้ง path ตามเครื่องที่ใช้ (relative หรือ absolute ก็ได้ — ไม่ต้องแก้ skill)
SRC="data/<โฟลเดอร์>/<ไฟล์>.txt"
TMP="${TMPDIR:-${TEMP:-/tmp}}/ingest_utf8.txt"

# 1. ตรวจ encoding ก่อนเสมอ
file "$SRC"

# 2. แปลงถ้าจำเป็น (เลือก -f ตามตารางด้านล่าง)
iconv -f UTF-16LE -t UTF-8 "$SRC" > "$TMP"

# 3. ส่ง path ของไฟล์ที่แปลงแล้วเข้า NERExtractionFlow
```

> [!tip] ไม่ผูก path
> ใช้ตัวแปร `SRC`/`TMP` หรือ path สัมพัทธ์จากรากโปรเจกต์เสมอ ห้าม hard-code `/mnt/c/...` หรือชื่อผู้ใช้ — บน Windows ใช้ Git Bash หรือ WSL แล้ว path แบบ relative ใช้ได้เหมือนกัน

### ตาราง encoding ที่พบบ่อย

| `file` output | Encoding | คำสั่ง iconv |
|---------------|----------|--------------|
| `Unicode text, UTF-16, little-endian` | UTF-16 LE | `-f UTF-16LE` |
| `ISO-8859 text` | TIS-620 (Thai) | `-f TIS-620` |
| `CJK text` | GBK (Chinese) | `-f GBK` |
| `UTF-8 Unicode text` | UTF-8 | อ่านตรงได้เลย |

### Pitfalls encoding

- **BOM:** UTF-16 จาก Windows มี BOM (`\uFEFF`) — `iconv` ลบให้อัตโนมัติ
- **CRLF:** ยังคงอยู่หลัง `iconv` — ใช้ `dos2unix` ถ้า cosmetic issue
- **`read_file` flag binary:** เพราะเห็น null byte ของ UTF-16 — ต้อง convert ก่อนเสมอ
- **Mixed encoding:** ไฟล์บางตัวมี GBK + TIS-620 ในไฟล์เดียว → flag `confidence: low`

---

## Entity Classification Rules

> [!info] ที่มาของกฎ
> กฎด้านล่างคงการตัดสินเดิมของผู้ใช้ทุกข้อ แค่แปลงชื่อ type จาก 19 type เดิมเป็น 11 type ของ schema.org
> รายการที่ติด `รอยืนยัน` ผู้ใช้ให้ Claude เลือกแทน (2026-11-20) แก้ได้ภายหลัง

### Journal / Publishing Body

| บริบท | Classify As | เหตุผล |
|--------|-------------|--------|
| ชื่อวารสาร เช่น `Journal of Sports Research`, `《体育与科学》` (วารสารกีฬาและวิทยาศาสตร์) | **Organization** | วารสารเป็นองค์กรผู้ตีพิมพ์ (ผู้ใช้แก้ไฟล์ 409 ว่าเป็นองค์กร) |
| ชื่อบทความหรือหนังสือเฉพาะเล่ม | **CreativeWork** | เป็นงานชิ้นเดียว |

กฎ: ชื่อวารสาร → Organization **เสมอ** แม้มี 《》 / ชื่อบทความหรือหนังสือเฉพาะเล่ม → CreativeWork

### Brand Product vs Technical Concept

| Candidate | Classify As | เหตุผล |
|-----------|-------------|--------|
| `Nike Vaporfly` | **Product** | มี brand name + product series (สินค้าจับต้องได้) |
| `VAR (Video Assistant Referee)` (ระบบผู้ช่วยผู้ตัดสินวิดีโอ) | **Product** | ระบบเทคโนโลยีเฉพาะที่มีชื่อ |
| `智能穿戴设备 / อุปกรณ์สวมใส่อัจฉริยะ` | **Intangible** (`DefinedTerm`) | หมวดหมู่/concept ไม่มี brand |
| `碳板技术 / เทคโนโลยีแผ่นคาร์บอน` | **Intangible** (`DefinedTerm`) | concept ด้านวัสดุ |
| ซอฟต์แวร์ แพลตฟอร์ม เกม เช่น League of Legends | **CreativeWork** (`SoftwareApplication` / `VideoGame`) | ตามนิยาม schema.org (ผู้ใช้ตัดสิน 2026-11-20) |

กฎ: brand name + model ของสินค้าจับต้องได้ → Product / ซอฟต์แวร์-เกม → CreativeWork / หมวดหมู่หรือ concept ไม่มี brand → Intangible

### Sports Analytics Metrics

ตัวชี้วัดผลงานและสถิติด้านกีฬา → **Intangible** (`DefinedTerm`)

- `真实命中率 / อัตราการทำประตูที่แท้จริง` (true shooting %)
- `每回合得分 / แต้มต่อการครองบอล` (points per possession)

### Recurring Policy vs One-time Event

- `体育中考` (การสอบวัดผลพลศึกษาเข้า ม.ปลายที่รัฐกำหนด) → **Intangible** (`DefinedTerm`)
- ไม่ใช่ Event (Event = เหตุการณ์ครั้งเดียวหรือ named occurrence เฉพาะครั้ง)

> [!note] เปลี่ยนเหตุผลจากเดิม
> เดิมจัดเป็น LAW (กฎหมาย) เพราะมีผลบังคับ ตอนนี้ผู้ใช้สั่งให้จัดเป็น Intangible (2026-11-20) โดยถือเป็นระบบ/นโยบายที่เป็นแนวคิด ไม่ใช่ตัวบทกฎหมาย (`Legislation`)

### คำศัพท์ที่ขึ้นกับบริบท — ตัวอย่าง wearable

ไม่มี field `domain` แล้ว เมื่อ concept คล้ายกันแต่บริบทต่างกัน ให้แยกเป็น 2 entity และ cross-reference กัน โดยเขียนบริบทไว้ในหัวข้อ `หมายเหตุ / Comment`

| Chinese | Thai | Type (subtype) | บริบทที่ใส่ใน Comment |
|---------|------|----------------|------------------------|
| 智能穿戴设备 | อุปกรณ์สวมใส่อัจฉริยะ | Intangible (`DefinedTerm`) | sports-tech / IT |
| 可穿戴设备 | อุปกรณ์สวมใส่ได้ | Intangible (`DefinedTerm`) | injury-prevention / การแพทย์ |

### รอยืนยัน — Claude เลือกแทนผู้ใช้ (2026-11-20)

| กรณี | Classify As |
|------|-------------|
| ราชวงศ์ เช่น `汉朝` (ราชวงศ์ฮั่น), `明朝` (ราชวงศ์หมิง) | **Organization** (`GovernmentOrganization`) |
| กลุ่มคน/ชาติพันธุ์ เช่น `泰国人` (คนไทย), `汉族` (ชาวฮั่น) | **Intangible** (`Audience`) |
| วัตถุท้องฟ้า เช่น `土星` (ดาวเสาร์) | **Place** (`AstronomicalBody` — ไม่มีใน schema.org ตั้งเอง) |

---

## Cross-Reference Wiring Patterns

Wire cross-references ที่ **entity creation time** เสมอ — ไม่ใช่ follow-up pass

### Pattern ที่พบบ่อยในเอกสาร Sports / Tech

| Pattern | ทิศทาง | ตัวอย่าง |
|---------|--------|---------|
| City ↔ Event (host city) | bidirectional | `Place/หางโจว` ↔ `Event/เอเชียนเกมส์หางโจว2023` |
| City ↔ Institution | bidirectional | `Place/เซี่ยงไฮ้` ↔ `Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้` |
| Parent Org ↔ Subunit Org | bidirectional | `Organization/มหาวิทยาลัยกีฬาเซี่ยงไฮ้` ↔ `Organization/ศูนย์วิจัยกีฬาอิเล็กทรอนิกส์ฯ` |
| Product ↔ Manufacturer | bidirectional | `Product/Nike_Vaporfly` ↔ `Organization/ไนกี้` |
| Manufacturer ↔ R&D Lab | bidirectional | `Organization/ไนกี้` ↔ `Organization/ห้องปฏิบัติการวิจัยด้านกีฬาของไนกี้` |
| Game ↔ Event (featuring) | bidirectional | `CreativeWork/League_of_Legends` ↔ `Event/LoL World Championship` |
| Generic Event ↔ Specific Instance | bidirectional | `Event/เอเชียนเกมส์` ↔ `Event/เอเชียนเกมส์หางโจว2023` |
| Team ↔ Event (participant) | bidirectional | `Organization/EDG` ↔ `Event/LoL World Championship` |

### รูปแบบ Cross-references ใน entity file

```markdown
## Cross-references
- [[Entity_type/Place/หางโจว]]              <!-- host city -->
- [[Entity_type/Event/เอเชียนเกมส์]]        <!-- parent event -->
```

ไม่ wire ไปหน้า DATE (ตัด type วันที่ออกแล้ว) — วันที่ให้เขียนใน `บริบทที่พบ` เท่านั้น

### Triangle pattern (Product + Manufacturer + Lab)

เมื่อมีทั้ง 3 ใน batch เดียวกัน ต้อง wire ทุก edge:

```
Product/Nike_Vaporfly  ↔  Organization/ไนกี้  ↔  Organization/ห้องปฏิบัติการวิจัยด้านกีฬาของไนกี้
```

---


## Pitfalls

### `WriteEntityTool._run()` vs `.write()`
ห้ามเรียก `_run()` ตรงจาก Python — CrewAI wrap argument อาจเสีย
เรียก `.write(entity_name, content, mode)` เสมอเมื่อ call จาก code โดยตรง

### matched แต่ไม่มี matched_evidence
Code จะ auto-downgrade เป็น `no_match` — agent ต้อง copy บรรทัดจาก index.md จริงมาใส่เสมอ
ห้าม claim matched จากความรู้เดิมโดยไม่อ่าน index

### ลำดับ update corpus files
ต้องทำหลัง `save_json` เสมอ — ถ้า update ก่อน JSON output จะแสดงตัวเลขจาก session ก่อน

### Reclassify loop ไม่ใช้ circular Flow edge
CrewAI Flows ไม่รองรับ — ใช้ plain `while` loop ใน `@start` method เดียว
ห้ามพยายามใช้ `@listen` วนกลับมายัง `@start`

---

## Format Contracts (summary)

| Item | Value |
|------|-------|
| Obsidian cross-reference | `[[path/to/page]]` |
| Date fields | ISO `YYYY-MM-DD` |
| Confidence values | `high` \| `medium` \| `low` |
| Subtype field | schema.org subtype หรือ `null` |
| Log ingest line | `## [YYYY-MM-DD] ingest \| <doc> \| <N> new, <N> matched` |
| Log confirm line | `## [YYYY-MM-DD] confirm \| <th> \| user: <choice>` |
| Entity types (11) | `Action` \| `BioChemEntity` \| `CreativeWork` \| `Event` \| `Intangible` \| `MedicalEntity` \| `Organization` \| `Person` \| `Place` \| `Product` \| `Taxon` |
| MAX_HOP | `2` |
| Fuzzy match threshold | `≥ 80%` |
