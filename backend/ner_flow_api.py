"""
ner_flow_api.py
────────────────────────────
Stage 1 (POST /ingest)  -> ask the AionUi Team "NER Corpus" (leader + specialists), parse and validate its JSON
Stage 2 (POST /confirm) -> plain Python: apply user decisions -> write vault -> save json -> log -> index/summary

  candidates = await run_extraction_and_specialize(source_doc, raw_text)   # List[Candidate]
  output     = await resume_write_and_finalize(source_doc, candidates, decisions_map)   # list[dict]
"""

import os
import re
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from pydantic import BaseModel, Field
from dotenv import load_dotenv

from vault_mcp import SPECIALIZED_TYPES, norm_type as _norm_type

# Load <project root>/.env before any os.getenv; real env vars win (override=False).
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

# ─────────────────────────────────────────────
# Paths — อ่านจาก env var เสมอ ไม่ hardcode
# ─────────────────────────────────────────────
#
# ตั้งค่าใน .env หรือ export ก่อนรัน uvicorn:
#
#   Linux / WSL (Obsidian vault mount ผ่าน WSL):
#     export VAULT_ROOT="/mnt/c/path/to/ner_corpus_aionui/TH_ZN_Corpus"
#
#   Windows path (รันตรงบน Windows Python — ไม่ใช่ WSL):
#     set VAULT_ROOT=C:\path\to\ner_corpus_aionui\TH_ZN_Corpus
#
#   JSON output dir:
#     export JSON_OUTPUT_DIR="/mnt/c/path/to/ner_corpus_aionui/JSON_OUTPUT"

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _path_from_env(name: str, default: Path) -> str:
    value = os.getenv(name)
    if value:
        return str(Path(value).expanduser())
    return str(default)


# Stage 1 inference results per ingested file (before user confirmation), kept for later validation
OUTPUT_DIR = _path_from_env("OUTPUT_DIR", PROJECT_ROOT / "output")

JSON_OUTPUT_DIR = _path_from_env(
    "JSON_OUTPUT_DIR",
    PROJECT_ROOT / "JSON_OUTPUT",
)

_VAULT_ROOT_RAW = os.getenv(
    "VAULT_ROOT",
    str(PROJECT_ROOT / "TH_ZN_Corpus"),
)

def _resolve_vault_root(raw: str) -> str:
    """
    แปลง path ให้ถูกต้องตาม OS ที่รันจริง
    - Windows path (C:/...) บน Linux -> แปลงเป็น /mnt/c/... (WSL convention)
    - path ที่ถูกแล้ว -> คืนตรงๆ
    """
    import re
    # จับ pattern "C:/..." หรือ "C:\..." (Windows path บน Linux)
    win_match = re.match(r'^([A-Za-z]):[/\\](.*)', raw)
    if win_match and os.name != "nt":
        drive  = win_match.group(1).lower()
        rest   = win_match.group(2).replace("\\", "/").replace("//", "/")
        wsl    = f"/mnt/{drive}/{rest}"
        print(f"[VAULT_ROOT] Windows path ถูก map ไปยัง WSL: {raw!r} -> {wsl!r}")
        return wsl
    return raw

VAULT_ROOT = _resolve_vault_root(_VAULT_ROOT_RAW)

# ตรวจสอบว่า path ใช้งานได้จริงตอน import — เตือนล่วงหน้าถ้า vault ไม่เจอ
if not os.path.exists(VAULT_ROOT):
    print(
        f"[VAULT_ROOT] ⚠️  ไม่พบ path: {VAULT_ROOT!r}\n"
        f"  -> ตั้ง env var VAULT_ROOT ให้ถูกต้องก่อนรัน uvicorn\n"
        f"  -> WSL: export VAULT_ROOT=\"/mnt/c/Users/HP/Desktop/...\"\n"
        f"  -> ไฟล์จะยังเขียนไม่ได้จนกว่า path จะถูกต้อง"
    )
else:
    print(f"[VAULT_ROOT] ✓ {VAULT_ROOT!r}")

# ─────────────────────────────────────────────
# Langfuse monitoring (optional) — backend-level spans only
# ─────────────────────────────────────────────
LANGFUSE_ENABLED = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))
langfuse = None

if LANGFUSE_ENABLED:
    try:
        from langfuse import get_client, propagate_attributes

        langfuse = get_client()
        try:
            is_authenticated = langfuse.auth_check()
        except Exception as auth_err:
            print(f"[Langfuse] auth_check ต่อไม่ได้ ({auth_err}) -> รันต่อโดยไม่มี monitoring")
            is_authenticated = False

        if is_authenticated:
            print(f"[Langfuse] เปิดแล้ว -> {os.getenv('LANGFUSE_HOST', 'https://cloud.langfuse.com')}")
        else:
            print("[Langfuse] auth_check ไม่ผ่าน -> เช็ค keys และ LANGFUSE_HOST (region) อีกครั้ง")
            langfuse = None
    except ImportError:
        print("[Langfuse] ยังไม่ได้ติดตั้ง -> ข้าม monitoring")
        langfuse = None
else:
    print("[Langfuse] ไม่พบ keys -> รันโดยไม่มี monitoring")

# ─────────────────────────────────────────────
# Corpus helpers (เหมือนเดิม)
# ─────────────────────────────────────────────

def _read(path: str) -> str:
    full_path = os.path.join(VAULT_ROOT, path)
    if not os.path.exists(full_path):
        return f"[ยังไม่มีไฟล์: {path}]"
    with open(full_path, encoding="utf-8") as f:
        return f.read()


def _write(path: str, content: str, append: bool = False) -> None:
    full_path = os.path.join(VAULT_ROOT, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    mode = "a" if append else "w"
    with open(full_path, mode, encoding="utf-8") as f:
        f.write(content + "\n")


# ─────────────────────────────────────────────
# Corpus metadata helpers (ตาม SOUL.md STEP 5d-f)
# ─────────────────────────────────────────────

_SKIP_MD = {"index.md", "overview.md"}

def _count_entities_in_type(entity_type: str) -> int:
    """นับจำนวน entity .md files ใน folder ของ type นั้น (ไม่นับ index.md / overview.md)
    """
    folder = os.path.join(VAULT_ROOT, "Entity_type", entity_type)
    if not os.path.isdir(folder):
        return 0
    return sum(
        1 for f in os.listdir(folder)
        if f.endswith(".md") and f not in _SKIP_MD
    )


def _count_all_entities() -> dict[str, int]:
    """นับ entity ทุก type คืน {type: count}"""
    counts: dict[str, int] = {}
    for t in SPECIALIZED_TYPES:
        counts[t] = _count_entities_in_type(t)
    return counts


def _update_type_index(entity_type: str, new_entities: list[dict]) -> None:
    """
    อัปเดต Entity_type/<TYPE>/index.md
    ตาม SOUL.md STEP 5-d: rebuild รายชื่อ entity ทั้งหมดใน type นั้น
    new_entities: list of {th, cn, status} ที่เพิ่งเพิ่ม/อัปเดตในรอบนี้
    """
    today = datetime.now().strftime("%Y-%m-%d")

    folder = os.path.join(VAULT_ROOT, "Entity_type", entity_type)
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)

    existing = sorted(
        f[:-3] for f in os.listdir(folder)
        if f.endswith(".md") and f not in _SKIP_MD
    )
    count = len(existing)

    lines = [
        f"# สารบัญ — {entity_type}",
        f"",
        f"อัปเดตล่าสุด: {today} | จำนวน entity: {count}",
        f"",
        f"## รายชื่อ Entity",
    ]
    for name in existing:
        lines.append(f"- [[{name}]]")

    if new_entities:
        lines.append("")
        lines.append(f"## เพิ่มล่าสุด ({today})")
        for e in new_entities:
            th   = e.get("th", "")
            cn   = e.get("cn") or ""
            stat = e.get("status", "")
            lines.append(f"- [[{th}]] {('/ ' + cn) if cn else ''} `{stat}`")

    _write(f"Entity_type/{entity_type}/index.md", "\n".join(lines), append=False)
    print(f"[update_type_index] อัปเดต {entity_type}/index.md ({count} entities)")


def _update_type_overview(entity_type: str, new_entities: list[dict]) -> None:
    """
    อัปเดต Entity_type/<TYPE>/overview.md
    ตาม SOUL.md: ภาพรวมและแนวทางการจำแนก — append session summary ต่อท้าย
    ถ้ายังไม่มีไฟล์จะสร้าง skeleton ใหม่
    """
    path = f"Entity_type/{entity_type}/overview.md"
    full_path = os.path.join(VAULT_ROOT, path)
    today = datetime.now().strftime("%Y-%m-%d")

    if not os.path.exists(full_path):
        # สร้าง skeleton overview ครั้งแรก
        skeleton = (
            f"# Overview — {entity_type}\n\n"
            f"## คำอธิบาย\n<!-- กรอกคำอธิบาย type นี้ -->\n\n"
            f"## Inclusion criteria\n<!-- เกณฑ์ว่า entity ไหนเข้า type นี้ -->\n\n"
            f"## Exclusion criteria\n<!-- เกณฑ์ว่า entity ไหนไม่เข้า type นี้ -->\n\n"
            f"## ตัวอย่าง entity\n<!-- ตัวอย่างที่ดี -->\n\n"
            f"## Session log\n"
        )
        _write(path, skeleton, append=False)

    if new_entities:
        session_note = (
            f"\n### {today} — ingest session\n"
            + "\n".join(
                f"- `{e.get('th','')}` ({e.get('cn') or 'cn=null'}) → {e.get('status','')}"
                for e in new_entities
            )
        )
        _write(path, session_note, append=True)
        print(f"[update_type_overview] append session log ไปยัง {entity_type}/overview.md")


def _update_root_index(counts: dict[str, int]) -> None:
    """
    อัปเดต root index.md ตาม SOUL.md STEP 5-e
    rebuild ทั้งไฟล์เพื่อให้ตัวเลขถูกต้องเสมอ
    """
    today = datetime.now().strftime("%Y-%m-%d")
    total = sum(counts.values())

    lines = [
        "# สารบัญ — TH_ZN NER Corpus",
        "",
        "## สถิติ",
        f"- จำนวน entity ทั้งหมด: {total}",
        f"- อัปเดตล่าสุด: {today}",
        "",
        "## Entity Types",
    ]
    for t in SPECIALIZED_TYPES:
        n = counts.get(t, 0)
        desc_map = {
            "Action": "การกระทำ/กิจกรรม", "BioChemEntity": "สารชีวเคมี/ยีน/โปรตีน",
            "CreativeWork": "งานสร้างสรรค์/สื่อ/กฎหมาย", "Event": "งาน/เหตุการณ์",
            "Intangible": "นามธรรม/ภาษา/คำศัพท์/ปริมาณ", "MedicalEntity": "การแพทย์/โรค/ยา",
            "Organization": "องค์กร", "Person": "บุคคล", "Place": "สถานที่",
            "Product": "ผลิตภัณฑ์/แพลตฟอร์ม", "Taxon": "อนุกรมวิธาน/สิ่งมีชีวิต",
        }
        lines.append(f"- [[Entity_type/{t}/index|{t}]] — {desc_map.get(t, t)} ({n} entries)")

    _write("index.md", "\n".join(lines), append=False)
    print(f"[update_root_index] อัปเดต root index.md (total={total})")


def _update_summary(counts: dict[str, int], source_doc: str, session_new: int, session_matched: int) -> None:
    """
    อัปเดต summary.md ตาม SOUL.md STEP 5-e
    rebuild ทั้งไฟล์ให้แสดงสถิติล่าสุดเสมอ
    """
    today = datetime.now().strftime("%Y-%m-%d")
    total = sum(counts.values())
    non_empty = sum(1 for n in counts.values() if n > 0)

    # ตาราง coverage
    table_rows = ["| entity_type | entries |", "|-------------|---------|"]
    for t in SPECIALIZED_TYPES:
        table_rows.append(f"| {t} | {counts.get(t, 0)} |")

    lines = [
        "# ภาพรวม Corpus — TH_ZN NER",
        "",
        "## สถิติรวม",
        f"- จำนวน entity ทั้งหมด: **{total}**",
        f"- จำนวน type ที่มีข้อมูล: {non_empty} / {len(SPECIALIZED_TYPES)}",
        f"- อัปเดตล่าสุด: {today}",
        f"- เอกสารล่าสุดที่ ingest: `{source_doc}`",
        "",
        "## สถิติ session ล่าสุด",
        f"- entity ใหม่: {session_new}",
        f"- entity ที่ match corpus เดิม: {session_matched}",
        "",
        "## Coverage ต่อ Type",
        *table_rows,
    ]

    _write("summary.md", "\n".join(lines), append=False)
    print(f"[update_summary] อัปเดต summary.md (total={total})")


def _update_log(source_doc: str, new_count: int, matched_count: int,
                skipped_count: int, decisions: list[dict]) -> None:
    """
    append log.md ตาม SOUL.md STEP 5-f
    format: ## [YYYY-MM-DD] ingest | <ชื่อเอกสาร> | N new, N matched
    + บรรทัด confirm ต่อ entity ที่ user ตัดสินใจ
    """
    today = datetime.now().strftime("%Y-%m-%d")
    entries = [
        f"\n## [{today}] ingest | {source_doc} | "
        f"{new_count} new, {matched_count} matched"
    ]
    for d in decisions:
        th     = d.get("th", "")
        choice = d.get("choice", "")
        entries.append(f"## [{today}] confirm | {th} | user: {choice}")

    _write("log.md", "\n".join(entries), append=True)
    print(f"[update_log] append {len(entries)} entries ไปยัง log.md")


# ─────────────────────────────────────────────
# Pydantic schemas (เหมือนเดิม)
# ─────────────────────────────────────────────

class CandidateExtraction(BaseModel):
    candidate_id: str
    th: str
    cn: Optional[str] = None
    guessed_type: str
    context_sentence: str
    context_sentence_cn: Optional[str] = None


class ExtractionResult(BaseModel):
    candidates: List[CandidateExtraction] = Field(default_factory=list)


class SpecializeResult(BaseModel):
    candidate_id: str
    status: str
    inferred_type: Optional[str] = None
    match_score: Optional[float] = None
    inference_reason: Optional[str] = None
    matched_evidence: Optional[str] = None
    subtype: Optional[str] = None  # schema.org subtype เช่น City, LocalBusiness


class Candidate(BaseModel):
    candidate_id: str
    th: str
    cn: Optional[str] = None
    guessed_type: str
    inferred_type: Optional[str] = None
    context_sentence: str
    context_sentence_cn: Optional[str] = None  # Chinese sentence copied from the source; null if none
    status: Optional[str] = None
    hop_count: int = 0
    match_score: Optional[float] = None
    inference_reason: Optional[str] = None
    matched_evidence: Optional[str] = None  # line copied from index.md; required when status=matched
    subtype: Optional[str] = None


class ConfirmDecision(BaseModel):
    choice: str          # "confirm" | "skip" | "edit"
    edited_th: Optional[str] = None
    edited_type: Optional[str] = None
    edited_subtype: Optional[str] = None



# ─────────────────────────────────────────────
# Stage 1 — AionUi Team
# ─────────────────────────────────────────────

MAX_HOP = 2
ANSWER_RETRIES = int(os.getenv("AION_ANSWER_RETRIES", "2"))
_VALID_STATUS = {"matched", "no_match", "reclassify_request", "manual_review"}
# mcp_server.py (MCP tool ask_team) lives in ./aion (own copy of the gateway, own session_state.json)
_GATEWAY_SRC = _path_from_env(
    "AION_GATEWAY_SRC", PROJECT_ROOT / "aion"
)


def build_stage1_prompt(source_doc: str, raw_text: str) -> str:
    return (
        f"งาน: สกัด named entity ไทย–จีนจากเอกสาร '{source_doc}' ตาม skill ner-corpus-conductor\n"
        f"flow: scout -> ส่งให้ specialist ของแต่ละ type -> reclassify ไม่เกิน {MAX_HOP} รอบ "
        f"(เกินแล้ว status=manual_review)\n"
        f"type ที่ใช้ได้เท่านั้น: {', '.join(SPECIALIZED_TYPES)}\n"
        f"status ที่ใช้ได้: matched | no_match | reclassify_request | manual_review "
        f"(matched ต้องมี matched_evidence เป็นบรรทัดที่คัดลอกจาก index.md จริง)\n\n"
        f"ตอบเป็น raw JSON array ของ object อย่างเดียว ไม่มี markdown fence ไม่มีข้อความอื่น "
        f"แต่ละ object มี field: candidate_id, th, cn, guessed_type, inferred_type, context_sentence, "
        f"context_sentence_cn, status, hop_count, match_score, inference_reason, matched_evidence, subtype\n"
        f"th และ context_sentence = ชื่อและประโยคบริบทภาษาไทย; cn และ context_sentence_cn = ชื่อและประโยคบริบทภาษาจีน "
        f"คัดลอกจากเอกสารตรงตัว ห้ามแปลเอง ถ้าเอกสารไม่มีฝั่งจีนของ entity นั้นให้ใส่ null\n\n"
        f"=== เอกสาร ===\n{raw_text}\n=== จบเอกสาร ==="
    )


def _extract_json_array(text: str) -> list:
    """First JSON array of objects found in text (prose / fences around it are ignored)."""
    dec, empty_seen = json.JSONDecoder(), False
    for m in re.finditer(r"\[", text):
        try:
            obj, _ = dec.raw_decode(text, m.start())
        except ValueError:
            continue
        if isinstance(obj, list) and all(isinstance(x, dict) for x in obj):
            if obj:
                return obj
            empty_seen = True
    if empty_seen:
        return []
    raise ValueError("ไม่พบ JSON array ในคำตอบของ Team")


def _evidence_in_index(entity_type: str, evidence: str) -> bool:
    ev = " ".join((evidence or "").split())
    index = " ".join(_read(f"Entity_type/{entity_type}/index.md").split())
    return bool(ev) and ev in index


def parse_team_answer(text: str) -> List[Candidate]:
    """Team answer -> validated List[Candidate]. Raises ValueError/ValidationError if unusable."""
    candidates = []
    for i, item in enumerate(_extract_json_array(text)):
        item = dict(item)
        item.setdefault("candidate_id", f"c{i + 1}")
        item.setdefault("guessed_type", item.get("inferred_type") or "")
        c = Candidate(**item)
        c.guessed_type = _norm_type(c.guessed_type)
        c.inferred_type = _norm_type(c.inferred_type) if c.inferred_type else None
        final_type = c.inferred_type or c.guessed_type

        if c.status not in _VALID_STATUS:
            c.status = "manual_review"
            c.inference_reason = (c.inference_reason or "") + " [status ไม่ถูกต้อง -> manual_review]"
        elif final_type not in SPECIALIZED_TYPES:
            c.status = "manual_review"
            c.inference_reason = f"ไม่รู้จัก entity_type '{final_type}'"
        elif c.status == "reclassify_request":  # Team should finish hops itself; leftovers need a human
            c.status = "manual_review"
        elif c.status == "matched" and not _evidence_in_index(final_type, c.matched_evidence):
            c.status = "no_match"
            c.inference_reason = (c.inference_reason or "") + " [auto-downgrade: matched_evidence ไม่อยู่ใน index.md]"
        candidates.append(c)
    return candidates


# mcp_server.py returns failures as plain text, not isError; retrying those only wastes Team runs
_MCP_ERROR_PREFIXES = ("session ของ AionUi", "ติดต่อ AionUi ไม่ได้", "Team ใช้เวลานานเกินไป",
                       "ตั้งค่าไม่ครบ", "ยังใช้ไม่ได้", "คำถามยาวเกิน", "ไม่มีคำถามให้ส่ง")


async def _ask_team(prompt: str) -> str:
    """Call the `ask_team` tool of the gateway's MCP server.

    Default: spawn `python <gateway src>/mcp_server.py` over stdio per call.
    Set AION_MCP_URL (e.g. http://127.0.0.1:8001/mcp, server run with MCP_MODE=http) to use a running server.
    """
    from datetime import timedelta
    from importlib.metadata import version
    from mcp import ClientSession

    seconds = int(os.getenv("AION_MAX_WAIT", "300")) + 60
    # mcp 1.x wants a timedelta, mcp 2.x wants float seconds
    timeout = seconds if int(version("mcp").split(".")[0]) >= 2 else timedelta(seconds=seconds)
    url = os.getenv("AION_MCP_URL")

    async def call(read, write) -> tuple:
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool("ask_team", {"question": prompt}, read_timeout_seconds=timeout)
        is_err = getattr(res, "isError", getattr(res, "is_error", False))  # mcp 1.x / 2.x
        return "".join(getattr(p, "text", "") for p in res.content), is_err

    # raise only after the MCP contexts close, or anyio wraps it in an ExceptionGroup
    async def ask() -> str:
        if url:
            try:
                from mcp.client.streamable_http import streamablehttp_client as http_client  # mcp 1.x
                kw = {"timeout": timeout}
            except ImportError:
                from mcp.client.streamable_http import streamable_http_client as http_client  # mcp 2.x
                kw = {}
            async with http_client(url, **kw) as streams:
                text, is_err = await call(streams[0], streams[1])
        else:
            from mcp import StdioServerParameters
            from mcp.client.stdio import stdio_client
            params = StdioServerParameters(
                command=sys.executable,
                args=[str(Path(_GATEWAY_SRC) / "mcp_server.py")],
                # the child only gets a minimal env by default; it needs AION_* and the raised length cap
                env={**os.environ, "MCP_MAX_QUESTION": os.getenv("MCP_MAX_QUESTION", "200000"),
                     "PYTHONIOENCODING": "utf-8"},
            )
            async with stdio_client(params) as (read, write):
                text, is_err = await call(read, write)
        if is_err or text.startswith(_MCP_ERROR_PREFIXES):
            raise RuntimeError(f"ask_team: {text[:300]}")
        return text

    return await ask()


async def _team_candidates(source_doc: str, raw_text: str) -> List[Candidate]:
    prompt = build_stage1_prompt(source_doc, raw_text)
    last_err: Exception = RuntimeError("no attempt")
    for attempt in range(ANSWER_RETRIES + 1):
        answer = await _ask_team(prompt)
        try:
            return parse_team_answer(answer)
        except ValueError as e:  # pydantic ValidationError is a ValueError
            last_err = e
            print(f"[stage1] คำตอบ Team ใช้ไม่ได้ (รอบ {attempt + 1}): {e}")
            prompt = (
                "คำตอบก่อนหน้าไม่ใช่ JSON array ที่ถูกต้อง "
                f"({str(e)[:200]}) ตอบใหม่เป็น raw JSON array อย่างเดียว ไม่มี markdown fence\n\n"
                + build_stage1_prompt(source_doc, raw_text)
            )
    raise RuntimeError(f"Team ตอบ JSON ไม่ถูกต้องหลัง retry {ANSWER_RETRIES} ครั้ง: {last_err}")


# ─────────────────────────────────────────────
# Stage 2 — apply decisions and write corpus (no LLM)
# ─────────────────────────────────────────────

def _write_entity(entity_type: str, name: str, content: str, mode: str = "create") -> None:
    name = (name or "").strip()
    if not name or any(s in name for s in ("/", "\\")) or ".." in name:
        raise ValueError(f"unsafe entity name: {name!r}")
    _write(f"Entity_type/{entity_type}/{name}.md", content, append=(mode == "append"))


def apply_and_write(source_doc: str, candidates: List[Candidate], decisions_map: dict) -> List[Candidate]:
    for c in candidates:
        try:
            agent_type = _norm_type(c.inferred_type or c.guessed_type)

            if agent_type not in SPECIALIZED_TYPES:
                c.status = f"{c.status or 'unknown'}_unsupported_type"
                print(f"[apply_and_write] SKIP {c.th!r}: type {agent_type!r} ไม่รู้จัก")
                continue

            # matched -> append context directly, no confirm needed
            if c.status == "matched":
                print(f"[apply_and_write] MATCHED append: {c.th!r} -> {agent_type}")
                cn_part = f" | context_cn: {c.context_sentence_cn}" if c.context_sentence_cn else ""
                _write_entity(agent_type, c.th, f"context: {c.context_sentence}{cn_part} | source: {source_doc}", "append")
                continue

            # decisions_map values come from main.py as ConfirmDecision objects
            decision: Optional[ConfirmDecision] = decisions_map.get(c.candidate_id)
            if not decision:
                print(f"[apply_and_write] SKIP {c.th!r}: ไม่มี decision (candidate_id={c.candidate_id!r})")
                continue

            if decision.choice == "skip":
                c.status = f"{c.status}_skipped"
                print(f"[apply_and_write] SKIPPED by user: {c.th!r}")
                continue

            final_th = decision.edited_th or c.th
            final_type = _norm_type(decision.edited_type or agent_type)
            if final_type not in SPECIALIZED_TYPES:
                c.status = f"{c.status}_unsupported_edited_type"
                print(f"[apply_and_write] SKIP {c.th!r}: edited_type {final_type!r} ไม่รู้จัก")
                continue

            print(f"[apply_and_write] WRITE {decision.choice}: {final_th!r} -> {final_type}")
            today_str = datetime.now().strftime("%Y-%m-%d")
            final_cn = getattr(decision, "edited_cn", None) or c.cn
            subtype_val = decision.edited_subtype or c.subtype or "null"

            frontmatter = (
                f"---\n"
                f"title: {final_th}\n"
                f"th: {final_th}\n"
                f"cn: {final_cn or 'null'}\n"
                f"entity_type: {final_type}\n"
                f"subtype: {subtype_val}\n"
                f"aliases: []\n"
                f"source_count: 1\n"
                f"first_seen: {today_str}\n"
                f"updated: {today_str}\n"
                f"tags: [{final_type.lower()}]\n"
                f"confidence: medium\n"
                f"---\n"
            )
            body = (
                f"# {final_th}\n\n"
                f"## ข้อมูลพื้นฐาน\n"
                f"- **ภาษาไทย:** {final_th}\n"
                f"- **ภาษาจีน:** {final_cn or '-'}\n"
                f"- **ประเภท:** {final_type} ({subtype_val})\n"
                f"- **Aliases:** -\n\n"
                f"## บริบทที่พบ\n"
                f"| เอกสาร | ประโยคบริบท (ไทย) | ประโยคบริบท (จีน) | วันที่ ingest |\n"
                f"|--------|-------------------|-------------------|--------------|\n"
                f"| {source_doc} | {c.context_sentence} | {c.context_sentence_cn or '-'} | {today_str} |\n\n"
                f"## หมายเหตุ / Comment\n\n"
                f"## Cross-references\n"
            )
            _write_entity(final_type, final_th, frontmatter + body, "create")
            c.status = f"{c.status}_{decision.choice}"

        except Exception as e:
            c.status = f"{c.status or 'unknown'}_write_error"
            c.inference_reason = f"{c.inference_reason or ''} [write error: {e}]"
            import traceback
            traceback.print_exc()
    return candidates


def save_json(source_doc: str, candidates: List[Candidate]) -> list:
    output = [
        {
            "th": c.th,
            "cn": c.cn,
            "entity_type": c.inferred_type or c.guessed_type,
            "status": c.status,
            "context_sentence": c.context_sentence,
            "context_sentence_cn": c.context_sentence_cn,
        }
        for c in candidates
    ]
    os.makedirs(JSON_OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in source_doc) or "output"
    with open(os.path.join(JSON_OUTPUT_DIR, f"{safe_name}_{timestamp}.json"), "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    return output


def write_log(source_doc: str, candidates: List[Candidate]) -> None:
    new_count = sum(1 for c in candidates if "confirm" in (c.status or ""))
    matched_count = sum(1 for c in candidates if c.status == "matched")
    skipped_count = sum(1 for c in candidates if "skip" in (c.status or ""))
    decision_log = [
        {"th": c.th, "choice": c.status}
        for c in candidates
        if c.status and any(x in c.status for x in ("confirm", "skip", "edit"))
    ]
    _update_log(source_doc, new_count, matched_count, skipped_count, decision_log)


def update_corpus_files(source_doc: str, candidates: List[Candidate]) -> None:
    changed_types: dict[str, list[dict]] = {}
    for c in candidates:
        # only entities actually written (not skipped / errored)
        if not c.status or "skip" in c.status or "error" in c.status or "unsupported" in c.status:
            continue
        final_type = _norm_type(c.inferred_type or c.guessed_type)
        if final_type not in SPECIALIZED_TYPES:
            continue
        changed_types.setdefault(final_type, []).append({"th": c.th, "cn": c.cn, "status": c.status})

    for entity_type, entities in changed_types.items():
        try:
            _update_type_index(entity_type, entities)
        except Exception as e:
            print(f"[update_corpus_files] ERROR update {entity_type}/index.md: {e}")
        try:
            _update_type_overview(entity_type, entities)
        except Exception as e:
            print(f"[update_corpus_files] ERROR update {entity_type}/overview.md: {e}")

    try:
        counts = _count_all_entities()
        new_count = sum(1 for c in candidates if "confirm" in (c.status or ""))
        matched_count = sum(1 for c in candidates if c.status == "matched")
        _update_root_index(counts)
        _update_summary(counts, source_doc, new_count, matched_count)
    except Exception as e:
        print(f"[update_corpus_files] ERROR update root files: {e}")
    print(f"[update_corpus_files] เสร็จ ({len(changed_types)} types affected)")


def run_write_stage(source_doc: str, candidates: List[Candidate], decisions_map: dict) -> list:
    """Order matters: write entities -> save json -> log -> type index/overview -> root index -> summary."""
    candidates = apply_and_write(source_doc, candidates, decisions_map)
    output = save_json(source_doc, candidates)
    write_log(source_doc, candidates)
    update_corpus_files(source_doc, candidates)
    return output


def save_stage1_output(source_doc: str, candidates: List[Candidate]) -> Optional[str]:
    """Write output/<doc>_<time>.json: every candidate as inferred by the Team, plus entities grouped by context."""
    try:
        by_context: dict[str, list] = {}
        items = []
        for c in candidates:
            item = {
                "candidate_id": c.candidate_id, "th": c.th, "cn": c.cn,
                "guessed_type": c.guessed_type, "inferred_type": c.inferred_type, "subtype": c.subtype,
                "status": c.status, "match_score": c.match_score,
                "inference_reason": c.inference_reason, "matched_evidence": c.matched_evidence,
                "context_sentence": c.context_sentence,
                "context_sentence_cn": c.context_sentence_cn,
            }
            items.append(item)
            by_context.setdefault(c.context_sentence, []).append(
                {k: item[k] for k in ("candidate_id", "th", "cn", "context_sentence_cn",
                                      "inferred_type", "subtype", "status")}
            )
        now = datetime.now()
        doc = {
            "source_doc": source_doc,
            "stage": "stage1_inference",
            "created_at": now.isoformat(timespec="seconds"),
            "candidate_count": len(items),
            "candidates": items,
            "by_context": [{"context_sentence": k, "entities": v} for k, v in by_context.items()],
        }
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in source_doc) or "output"
        path = os.path.join(OUTPUT_DIR, f"{safe_name}_{now.strftime('%Y%m%d_%H%M%S_%f')}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        print(f"[stage1] บันทึกผล inference -> {path}")
        return path
    except Exception as e:  # never fail the job because the audit copy could not be written
        print(f"[stage1] บันทึก output ไม่สำเร็จ: {e}")
        return None


async def _stage1(source_doc: str, raw_text: str) -> List[Candidate]:
    candidates = await _team_candidates(source_doc, raw_text)
    save_stage1_output(source_doc, candidates)
    return candidates


# ─────────────────────────────────────────────
# Langfuse-wrapped entry points (used by FastAPI background tasks)
# ─────────────────────────────────────────────

async def run_extraction_and_specialize(source_doc: str, raw_text: str) -> List[Candidate]:
    """Stage 1 entry point (POST /ingest)."""
    if not langfuse:
        return await _stage1(source_doc, raw_text)

    with propagate_attributes(session_id=source_doc, tags=["ner-corpus", "stage1-aionui-team"]):
        with langfuse.start_as_current_observation(
            name="ner_ingest_stage1",
            as_type="span",
            input={"source_doc": source_doc, "raw_text_preview": raw_text[:200]},
        ) as span:
            candidates = await _stage1(source_doc, raw_text)
            for c in candidates:
                with langfuse.start_as_current_observation(
                    name="candidate", as_type="span",
                    input={"th": c.th, "guessed_type": c.guessed_type},
                ) as cs:
                    cs.update(output={"status": c.status, "type": c.inferred_type, "score": c.match_score})
            span.update(output={
                "candidate_count": len(candidates),
                "statuses": [c.status for c in candidates],
            })
            return candidates


async def resume_write_and_finalize(
    source_doc: str,
    candidates: List[Candidate],
    decisions_map: dict,
) -> list[dict]:
    """Stage 2 entry point (POST /jobs/{id}/confirm)."""
    if not langfuse:
        return run_write_stage(source_doc, candidates, decisions_map)

    with propagate_attributes(session_id=source_doc, tags=["ner-corpus", "stage2-confirm-write"]):
        with langfuse.start_as_current_observation(
            name="ner_ingest_stage2",
            as_type="span",
            input={"source_doc": source_doc, "decision_count": len(decisions_map)},
        ) as span:
            output = run_write_stage(source_doc, candidates, decisions_map)
            span.update(output={"result_count": len(output)})
            return output
