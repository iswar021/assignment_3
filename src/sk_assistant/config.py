from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    documents_path: Path = Field(
        default=Path("./data/documents"),
        validation_alias="DOCUMENTS_PATH",
    )
    index_path: Path = Field(default=Path(".indexes/vector_index"), validation_alias="INDEX_PATH")
    audit_db_path: Path = Field(default=Path(".indexes/audit.db"), validation_alias="AUDIT_DB_PATH")
    api_keys: str = Field(
        default="hr_key:hr,finance_key:finance,general_key:general",
        validation_alias="API_KEYS",
    )
    revoked_api_keys: str = Field(default="revoked_key", validation_alias="REVOKED_API_KEYS")
    embedding_model: str = Field(
        default="deterministic",
        validation_alias="EMBEDDING_MODEL",
    )
    llm_provider: str = Field(default="mock", validation_alias="LLM_PROVIDER")
    ollama_base_url: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.2", validation_alias="OLLAMA_MODEL")
    chunk_level: str = Field(default="section", validation_alias="CHUNK_LEVEL")  # section | subsection
    host: str = Field(default="0.0.0.0", validation_alias="HOST")
    port: int = Field(default=8000, validation_alias="PORT")

    def parse_api_keys(self) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for part in self.api_keys.split(","):
            part = part.strip()
            if not part or ":" not in part:
                continue
            key, team = part.split(":", 1)
            mapping[key.strip()] = team.strip()
        return mapping

    def parse_revoked_keys(self) -> set[str]:
        return {k.strip() for k in self.revoked_api_keys.split(",") if k.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()