from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sk_assistant.api.app import create_app
from sk_assistant.config import Settings, get_settings
from sk_assistant.retrieval.service import KnowledgeService

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    monkeypatch.setenv("DOCUMENTS_PATH", str(FIXTURES))
    monkeypatch.setenv("INDEX_PATH", str(tmp_path / "index.json"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("EMBEDDING_MODEL", "deterministic")
    monkeypatch.setenv("API_KEYS", "hr_key:hr,finance_key:finance,general_key:general")
    monkeypatch.setenv("REVOKED_API_KEYS", "revoked_key")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    return get_settings()


@pytest.fixture
def service(settings) -> KnowledgeService:
    svc = KnowledgeService(
        documents_path=settings.documents_path,
        index_path=settings.index_path,
        embedding_model="deterministic",
    )
    svc.ingest()
    return svc


@pytest.fixture
def client(settings) -> TestClient:
    app = create_app(settings)
    return TestClient(app)