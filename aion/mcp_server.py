"""
MCP server (เวอร์ชัน DEMO ไม่มี token): เปิด Team ใน AionUi เป็น tool ชื่อ ask_team

อยู่โฟลเดอร์เดียวกับ gateway.py (ใช้ make_client / aion_ask_team ร่วมกัน)
session (cookie + CSRF) อ่านจาก session_state.json ที่รากโปรเจกต์ ใส่ด้วย aion/update_session.py

รัน (จากรากโปรเจกต์):
    # โหมด stdio (client ในเครื่อง เช่น Claude Desktop / Claude Code)
    python aion/mcp_server.py

    # โหมด HTTP (ไม่มีการตรวจ token ใช้ในเครื่องเท่านั้น)
    MCP_MODE=http python aion/mcp_server.py   # http://127.0.0.1:8001/mcp

ตัวอย่างตั้งใน Claude Desktop (claude_desktop_config.json):
    {
      "mcpServers": {
        "aionui-team": {
          "command": "python",
          "args": ["/path/to/ner_corpus_aionui/aion/mcp_server.py"],
          "env": {
            "AION_BASE": "http://127.0.0.1:25808",
            "AION_TEAM_ID": "id ของ Team",
            "AION_LEAD_CONVERSATION_ID": "id conversation ของ lead"
          }
        }
      }
    }
"""

import asyncio
import os
import sys
import traceback

import httpx
import websockets
import websockets.exceptions  # websockets>=14 ไม่ import submodule ให้อัตโนมัติ
try:
    from mcp.server.mcpserver import MCPServer as FastMCP  # mcp 2.x (เปลี่ยนชื่อจาก FastMCP)
except ModuleNotFoundError:
    from mcp.server.fastmcp import FastMCP  # mcp 1.x

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)  # ก่อน import gateway (อ่าน env ตอน import)

from gateway import AION_MAX_WAIT, SessionExpired, aion_ask_team, make_client

MCP_MODE = os.environ.get("MCP_MODE", "stdio")
MCP_PORT = int(os.environ.get("MCP_PORT", "8001"))
# ค่าตั้งต้น 2000 เท่าเดิม; client ที่ส่งเอกสารยาว (เช่น NER corpus) ตั้งเพิ่มได้
MCP_MAX_QUESTION = int(os.environ.get("MCP_MAX_QUESTION", "2000"))

mcp = FastMCP("aionui-team")


@mcp.tool()
async def ask_team(question: str) -> str:
    """ส่งคำถามหรืองานให้ Team ใน AionUi แล้วรอคำตอบรวมของทีม

    ใช้เมื่อต้องการให้ทีมหลาย agent ช่วยกันคิด อาจใช้เวลาหลายนาที
    """
    question = question.strip()
    if not question:
        return "ไม่มีคำถามให้ส่ง"
    if len(question) > MCP_MAX_QUESTION:
        return f"คำถามยาวเกิน {MCP_MAX_QUESTION} ตัวอักษร ช่วยย่อให้สั้นลง"

    try:
        async with make_client() as client:
            return await asyncio.wait_for(aion_ask_team(client, question), timeout=AION_MAX_WAIT + 30)
    except NotImplementedError as e:
        return f"ยังใช้ไม่ได้: {e} (ต้องเติม TODO ใน gateway.py ก่อน)"
    except RuntimeError as e:
        return f"ตั้งค่าไม่ครบหรือ AionUi ไม่รับข้อความ: {e}"
    except SessionExpired as e:
        return (
            f"session ของ AionUi ใช้ไม่ได้: {e}"
            + ("" if "update_session.py" in str(e) else " (pair ใหม่แล้วรัน python aion/update_session.py ไม่ต้องรีสตาร์ท)")
        )
    except asyncio.TimeoutError:
        return "Team ใช้เวลานานเกินไป ลองแบ่งงานให้เล็กลง"
    except (httpx.HTTPError, websockets.exceptions.WebSocketException, OSError) as e:
        traceback.print_exc(file=sys.stderr)  # สาเหตุจริงดูได้ใน stderr (เช่นช่อง Error ของ Inspector)
        if isinstance(e, httpx.HTTPStatusError) and e.response.status_code == 404:
            return "ไม่พบ Team หรือ conversation ของ lead ใน AionUi (404) เช็ก AION_TEAM_ID / AION_LEAD_CONVERSATION_ID ใน .env ว่าทีมยังอยู่และเป็นคู่เดียวกัน"
        return f"ติดต่อ AionUi ไม่ได้ เช็กว่า WebUI เปิดอยู่และ AION_BASE ถูกต้อง ({type(e).__name__}: {str(e)[:200]})"


if __name__ == "__main__":
    if MCP_MODE == "http":
        import uvicorn

        # ผูกกับ 127.0.0.1 เท่านั้น เพราะไม่มีการยืนยันตัวตน
        uvicorn.run(mcp.streamable_http_app(), host="127.0.0.1", port=MCP_PORT)
    else:
        mcp.run()
