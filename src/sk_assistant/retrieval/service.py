from __future__ import annotations

from pathlib import Path

from sk_assistant.ingestion.chunker import chunk_markdown_body
from sk_assistant.ingestion.loader import is_indexable, load_corpus, load_markdown_file
from sk_assistant.models import ChunkRecord, DocumentMeta, NOT_FOUND_MESSAGE
from sk_assistant.retrieval.embeddings import Embedder, create_embedder
from sk_assistant.retrieval.search import rerank, search_chunks
from sk_assistant.retrieval.store import VectorIndex
from sk_assistant.security.access import (
    can_access_document,
    filter_chunks,
    unique_documents,
)


class KnowledgeService:
    def __init__(
        self,
        documents_path: Path,
        index_path: Path,
        embedder: Embedder | None = None,
        embedding_model: str = "deterministic",
        chunk_level: str = "section",
        handbook_chunk_level: str = "subsection",
    ) -> None:
        self.documents_path = documents_path
        self.index_path = index_path
        self.embedder = embedder or create_embedder(embedding_model)
        self.chunk_level = chunk_level
        self.handbook_chunk_level = handbook_chunk_level
        self.index = VectorIndex()
        self._doc_meta: list[DocumentMeta] = []
        if index_path.exists():
            self.index.load(index_path)

    def ingest(self) -> int:
        corpus = load_corpus(self.documents_path)
        self._doc_meta = [doc for doc, _ in corpus]
        chunks: list[ChunkRecord] = []
        for doc, body in corpus:
            if not is_indexable(doc):
                continue
            level = (
                self.handbook_chunk_level
                if doc.doc_id == "all-employee-handbook"
                else self.chunk_level
            )
            chunks.extend(chunk_markdown_body(doc, body, level=level))
        self.index.build(chunks, self.embedder)
        self.index.save(self.index_path)
        return len(chunks)

    def reload_index(self) -> None:
        self.index.load(self.index_path)
        if self.documents_path.is_dir():
            self._doc_meta = [load_markdown_file(p)[0] for p in sorted(self.documents_path.glob("*.md"))]

    def _visible_chunks(self, user_team: str) -> list[ChunkRecord]:
        return filter_chunks(user_team, self.index.chunks)

    def search_knowledge(self, user_team: str, query: str, *, top_k: int = 5) -> list[dict]:
        visible = self._visible_chunks(user_team)
        if not visible or not query.strip():
            return []
        q_emb = self.embedder.embed_query(query)
        hits = rerank(query, search_chunks(q_emb, visible, top_k=top_k * 2))
        hits = hits[:top_k]
        return [
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "title": c.title,
                "section": c.section,
                "snippet": c.text[:400],
                "score": round(score, 4),
            }
            for c, score in hits
        ]

    def get_document_section(
        self,
        user_team: str,
        doc_id: str,
        section_slug: str | None = None,
        *,
        section_name: str | None = None,
    ) -> dict:
        # ACL check: document must exist in corpus AND be allowed for team
        doc_meta = next((d for d in self._all_meta() if d.doc_id == doc_id), None)
        if doc_meta is None or not can_access_document(user_team, doc_meta.team):
            return {"found": False, "message": NOT_FOUND_MESSAGE}

        visible = [c for c in self._visible_chunks(user_team) if c.doc_id == doc_id]
        if not visible:
            return {"found": False, "message": NOT_FOUND_MESSAGE}

        if section_slug:
            match = next((c for c in visible if c.chunk_id.endswith(section_slug)), None)
        elif section_name:
            match = next((c for c in visible if c.section.lower() == section_name.lower()), None)
        else:
            match = visible[0]

        if not match:
            return {"found": False, "message": NOT_FOUND_MESSAGE}

        return {
            "found": True,
            "doc_id": match.doc_id,
            "title": match.title,
            "section": match.section,
            "text": match.text,
        }

    def list_sources(self, user_team: str) -> list[dict]:
        docs = unique_documents(self._all_meta(), user_team)
        return [
            {"doc_id": d.doc_id, "title": d.title, "team": d.team, "version": d.version}
            for d in docs
        ]

    def _all_meta(self) -> list[DocumentMeta]:
        if self._doc_meta:
            return self._doc_meta
        if not self.documents_path.is_dir():
            return []
        return [load_markdown_file(p)[0] for p in sorted(self.documents_path.glob("*.md"))]