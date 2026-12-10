from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from sk_assistant.agent.graph import build_agent
from sk_assistant.agent.llm import create_llm
from sk_assistant.audit.logger import AuditLogger
from sk_assistant.config import Settings, get_settings
from sk_assistant.models import NOT_FOUND_MESSAGE, REFUSAL_PHRASE
from sk_assistant.retrieval.service import KnowledgeService
from sk_assistant.security.auth import AuthContext, KeyResolver


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class AskResponse(BaseModel):
    answer: str
    citations: List[Dict[str, str]] = Field(default_factory=list)


class AppState:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.service = KnowledgeService(
            documents_path=settings.documents_path,
            index_path=settings.index_path,
            embedding_model=settings.embedding_model,
            chunk_level=settings.chunk_level,
        )
        if not settings.index_path.exists() and settings.documents_path.exists():
            self.service.ingest()
        else:
            self.service.reload_index()
        self.llm = create_llm(
            settings.llm_provider,
            settings.ollama_base_url,
            settings.ollama_model,
        )
        self.agent = build_agent(self.service, self.llm)
        self.audit = AuditLogger(settings.audit_db_path)
        self.keys = KeyResolver(settings)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or get_settings()
    state = AppState(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield

    app = FastAPI(title="Secure Knowledge Assistant", lifespan=lifespan)
    app.state.ska = state

    def auth_dep(
        x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    ) -> AuthContext:
        return state.keys.resolve(x_api_key)

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=AskResponse)
    def ask(
        body: AskRequest,
        auth: AuthContext = Depends(auth_dep),
    ) -> AskResponse:
        result: dict[str, Any] = state.agent.invoke(
            {"team": auth.team, "question": body.question, "rewrite_used": False}
        )
        answer = str(result.get("answer", REFUSAL_PHRASE))
        citations = result.get("citations") or []
        state.audit.log(
            team=auth.team,
            tool="ask",
            query=body.question,
            outcome="answered" if answer != REFUSAL_PHRASE else "refused",
        )
        return AskResponse(answer=answer, citations=citations)

    @app.get("/sources")
    def list_sources(auth: AuthContext = Depends(auth_dep)) -> List[dict]:
        items = state.service.list_sources(auth.team)
        state.audit.log(team=auth.team, tool="list_sources", query="", outcome=f"count={len(items)}")
        return items

    @app.post("/tools/search_knowledge")
    def tool_search(
        query: str,
        auth: AuthContext = Depends(auth_dep),
    ) -> List[dict]:
        hits = state.service.search_knowledge(auth.team, query)
        state.audit.log(team=auth.team, tool="search_knowledge", query=query, outcome=f"hits={len(hits)}")
        return hits

    @app.post("/tools/get_document_section")
    def tool_get_section(
        doc_id: str,
        section: Optional[str] = None,
        auth: AuthContext = Depends(auth_dep),
    ) -> Dict[str, Any]:
        result = state.service.get_document_section(auth.team, doc_id, section_name=section)
        outcome = "found" if result.get("found") else "not_found"
        state.audit.log(
            team=auth.team,
            tool="get_document_section",
            query=f"{doc_id}/{section or ''}",
            outcome=outcome,
        )
        return result

    return app