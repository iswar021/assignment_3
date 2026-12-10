from __future__ import annotations

import json

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # pragma: no cover
    raise SystemExit("Install optional [ml] extras for MCP server: pip install -e '.[ml]'")

from sk_assistant.agent.graph import build_agent
from sk_assistant.agent.llm import create_llm
from sk_assistant.audit.logger import AuditLogger
from sk_assistant.config import get_settings
from sk_assistant.retrieval.service import KnowledgeService
from sk_assistant.security.auth import KeyResolver

mcp = FastMCP("secure-knowledge-assistant")

_settings = get_settings()
_service = KnowledgeService(
    documents_path=_settings.documents_path,
    index_path=_settings.index_path,
    embedding_model=_settings.embedding_model,
)
if not _settings.index_path.exists() and _settings.documents_path.exists():
    _service.ingest()
else:
    _service.reload_index()
_audit = AuditLogger(_settings.audit_db_path)
_keys = KeyResolver(_settings)
_agent = build_agent(_service, create_llm(_settings.llm_provider, _settings.ollama_base_url, _settings.ollama_model))

_current_key = None


def _team() -> str:
    if not _current_key:
        raise ValueError("API key not set")
    ctx = _keys.resolve(_current_key)
    return ctx.team


@mcp.tool()
def set_api_key(api_key: str) -> str:
    """Set the API key for subsequent tool calls (maps to team)."""
    global _current_key
    _keys.resolve(api_key)
    _current_key = api_key
    return "ok"


@mcp.tool()
def search_knowledge(query: str) -> str:
    """Search permitted knowledge snippets for the authenticated team."""
    hits = _service.search_knowledge(_team(), query)
    _audit.log(team=_team(), tool="search_knowledge", query=query, outcome=f"hits={len(hits)}")
    return json.dumps(hits)


@mcp.tool()
def get_document_section(doc_id: str, section: str = "") -> str:
    """Return a document section if the team may access it."""
    result = _service.get_document_section(_team(), doc_id, section_name=section or None)
    _audit.log(
        team=_team(),
        tool="get_document_section",
        query=f"{doc_id}/{section}",
        outcome="found" if result.get("found") else "not_found",
    )
    return json.dumps(result)


@mcp.tool()
def list_sources() -> str:
    """List documents visible to the authenticated team."""
    items = _service.list_sources(_team())
    _audit.log(team=_team(), tool="list_sources", query="", outcome=f"count={len(items)}")
    return json.dumps(items)


def main() -> None:
    mcp.run()