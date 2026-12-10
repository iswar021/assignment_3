from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DocumentMeta:
    title: str
    doc_id: str
    team: str
    date: str
    version: str
    status: str = "current"
    confidentiality: str | None = None
    source_path: str = ""


@dataclass
class ChunkRecord:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    section: str
    text: str
    version: str
    status: str
    embedding: list[float] = field(default_factory=list)


REFUSAL_PHRASE = "I don't know"
NOT_FOUND_MESSAGE = "No matching document section was found."