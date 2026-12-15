"""
vault_mcp.py — read-only MCP server "ner-vault" for the AionUi Team "NER Corpus".

Tools: read_overview(type), read_index(type), read_root(file).
Stage 1 agents may only read the vault; writing happens in Stage 2 (plain Python).

Run (stdio, register it per team member in AionUi):
    python backend/vault_mcp.py
Env: VAULT_ROOT (defaults to <project>/TH_ZN_Corpus).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

# First level under schema.org Thing; subtype lives in the entity frontmatter.
SPECIALIZED_TYPES = [
    "Action", "BioChemEntity", "CreativeWork", "Event", "Intangible",
    "MedicalEntity", "Organization", "Person", "Place", "Product", "Taxon",
]
_TYPE_LOOKUP = {t.lower(): t for t in SPECIALIZED_TYPES}

VAULT_ROOT = os.getenv("VAULT_ROOT") or str(Path(__file__).resolve().parent.parent / "TH_ZN_Corpus")


def norm_type(raw) -> str:
    """Case-insensitive -> canonical type name; unknown values come back stripped."""
    raw = (raw or "").strip()
    return _TYPE_LOOKUP.get(raw.lower(), raw)


def _read_vault_file(rel: str) -> str:
    root = Path(VAULT_ROOT).resolve()
    full = (root / rel).resolve()
    if not full.is_relative_to(root) or full.suffix != ".md":
        raise ValueError(f"path not allowed: {rel!r}")
    if not full.is_file():
        return f"[ยังไม่มีไฟล์: {rel}]"
    return full.read_text(encoding="utf-8")


def _checked_type(entity_type: str) -> str:
    t = norm_type(entity_type)
    if t not in SPECIALIZED_TYPES:
        raise ValueError(f"unknown entity type {entity_type!r}; use one of {SPECIALIZED_TYPES}")
    return t


def read_overview(entity_type: str) -> str:
    """Read Entity_type/<type>/overview.md (inclusion/exclusion criteria)."""
    return _read_vault_file(f"Entity_type/{_checked_type(entity_type)}/overview.md")


def read_index(entity_type: str) -> str:
    """Read Entity_type/<type>/index.md (list of existing entities)."""
    return _read_vault_file(f"Entity_type/{_checked_type(entity_type)}/index.md")


def read_root(filename: str) -> str:
    """Read a root file such as overview.md, index.md or summary.md."""
    return _read_vault_file(filename)


def _build_server():
    try:
        from mcp.server.mcpserver import MCPServer as FastMCP  # mcp 2.x
    except ModuleNotFoundError:
        from mcp.server.fastmcp import FastMCP  # mcp 1.x

    server = FastMCP("ner-vault")
    for fn in (read_overview, read_index, read_root):
        server.tool()(fn)
    return server


if __name__ == "__main__":
    _build_server().run()
