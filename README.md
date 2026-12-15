# NER Corpus x AionUi Team

สกัด Named Entity ไทย–จีนจากบทความสองภาษาลง Obsidian vault (`TH_ZN_Corpus/`) โดยให้ **AionUi Team "NER Corpus"** (Leader + Specialist ต่อ entity type เป็น CLI agent) คุม Stage 1 แทน CrewAI
โฟลเดอร์นี้แยกขาด: มี gateway และ session ของตัวเอง ไม่ใช้ไฟล์ของโปรเจกต์อื่น (ที่มา: `docs/ner-corpus-migration/HANDOFF.md`)

```
ner_corpus_aionui/
├── backend/
│   ├── main.py            # FastAPI: /ingest /jobs/{id} /pending /confirm /result
│   ├── ner_flow_api.py    # Stage 1: ask_team (MCP) -> parse/validate JSON · Stage 2: เขียน vault (Python ล้วน)
│   └── vault_mcp.py       # MCP "ner-vault" (read-only) ให้ agent ใน AionUi อ่าน vault
├── aion/                  # gateway ไป AionUi (สำเนาของตัวเอง)
│   ├── gateway.py · session_store.py · mcp_server.py   # MCP tool ask_team + ต่ออายุ session
│   └── update_session.py  # ใส่/ดู session
├── frontend/index.html    # หน้ายืนยัน entity (ชี้ http://localhost:8888)
├── docs/                  # เอกสารอ้างอิงและคู่มือ (รายงาน/สไลด์ส่วนตัวไม่ขึ้น git)
├── skills/                # ner-corpus-conductor + entity-<type> x11
├── output/                # ผล inference Stage 1 ต่อไฟล์ (json) ไว้ validate ภายหลัง ไม่ขึ้น git
├── TH_ZN_Corpus/          # vault (สำเนาสำหรับทดสอบ)
├── tests/                 # unittest (ไม่เรียก AionUi จริง ไม่แตะ vault จริง)
├── requirements.txt · .env.example · .gitignore
└── session_state.json     # สร้างตอน pair (ไม่ขึ้น git)
```

## Flow

1. `POST /ingest` -> `ask_team` (MCP, spawn `aion/mcp_server.py` แบบ stdio) -> Leader ส่งต่อ specialist -> ตอบ raw JSON `List[Candidate]`
2. backend ตรวจด้วย Pydantic: ไม่ใช่ JSON -> ถามใหม่ (`AION_ANSWER_RETRIES`); `matched` ที่ `matched_evidence` ไม่อยู่ใน `index.md` -> `no_match`; `reclassify_request` ที่เหลือ -> `manual_review`
3. นักภาษาศาสตร์ยืนยันผ่านหน้าเว็บ -> `POST /confirm` -> Stage 2 เขียน entity + index/overview/summary/log (ไม่ใช้ LLM)

## ติดตั้งและรัน

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # เติม AION_TEAM_ID, AION_LEAD_CONVERSATION_ID
$env:PYTHONIOENCODING="utf-8"
python aion\update_session.py # ใส่ session ของ AionUi (pair ในเบราว์เซอร์ก่อน)
python -m uvicorn main:app --app-dir backend --port 8888
```
เปิด `frontend/index.html` ในเบราว์เซอร์ (หน้าเว็บชี้พอร์ต 8888 ถ้าเปลี่ยนพอร์ตให้แก้ `API_BASE`)

รอคำตอบ Team ตั้งต้น 300 วินาที (`AION_MAX_WAIT`) งานจริงแนะนำ 1200

## ตั้ง Team ใน AionUi (ทำในหน้า AionUi)

- Leader ติด skill `ner-corpus-conductor` · สมาชิก 11 คนติด `entity-<type>` ของตัวเอง
- ทุกคนผูก MCP server `ner-vault`: `python backend/vault_mcp.py` (ตั้ง `VAULT_ROOT` ถ้าไม่ใช้ `TH_ZN_Corpus/` ในโฟลเดอร์นี้)
- Leader ต้องตอบ **raw JSON array อย่างเดียว** ไม่มี markdown fence

## ทดสอบ

```powershell
python -m unittest tests.test_aionui_orchestration -v
```

## ข้อควรระวัง

- **ห้าม commit** `.env`, `session_state.json` (เทียบเท่ารหัสผ่านของ AionUi) `.gitignore` กันไว้แล้ว แต่เช็ก `git status` ทุกครั้ง
- `AION_TEAM_ID` / `AION_LEAD_CONVERSATION_ID` ไม่มีค่าตั้งต้น ต้องตั้งใน `.env` และเป็นของทีมเดียวกัน (ลบหรือสร้างทีมใหม่ต้องเปลี่ยนทั้งคู่)
- `MCP_MAX_QUESTION` ใน `aion/mcp_server.py` ค่าตั้งต้น 2000 ส่วน backend ตั้ง 200000 ให้เองตอน spawn
- ทดสอบกับ Team จริงแล้วบางส่วน (ประโยคบริบทไทย–จีนครบ 6/6 entity) แต่ยังไม่ได้ทดสอบ ingest ผ่านหน้าเว็บครบทั้งเส้นทาง
- ถ้าเครดิตของผู้ให้บริการโมเดลหมด AionUi จะพักสมาชิกไว้ หลังเติมเครดิตต้องกด resume ก่อนส่งงาน
- ชื่อ entity ที่มี `: * ? " < > |` ยังเขียนลง vault บน Windows ไม่ถูก (เช่น `:` ทำให้ได้ไฟล์ว่าง)
- session `aionui-webhost-session` มีอายุ 30 วันนับจาก pair
- API ภายในของ AionUi ไม่มีเอกสารทางการ อาจเปลี่ยนตามเวอร์ชัน
