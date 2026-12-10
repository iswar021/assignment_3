from __future__ import annotations

import json
from pathlib import Path

from sk_assistant.models import ChunkRecord
from sk_assistant.retrieval.embeddings import Embedder


class VectorIndex:
    def __init__(self) -> None:
        self.chunks: list[ChunkRecord] = []

    def build(self, chunks: list[ChunkRecord], embedder: Embedder) -> None:
        texts = [c.text for c in chunks]
        vectors = embedder.embed_texts(texts)
        for chunk, vec in zip(chunks, vectors):
            chunk.embedding = vec
        self.chunks = chunks

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "title": c.title,
                "team": c.team,
                "section": c.section,
                "text": c.text,
                "version": c.version,
                "status": c.status,
                "embedding": c.embedding,
            }
            for c in self.chunks
        ]
        path.write_text(json.dumps(payload), encoding="utf-8")

    def load(self, path: Path) -> None:
        if not path.exists():
            self.chunks = []
            return
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.chunks = [
            ChunkRecord(
                chunk_id=item["chunk_id"],
                doc_id=item["doc_id"],
                title=item["title"],
                team=item["team"],
                section=item["section"],
                text=item["text"],
                version=item["version"],
                status=item["status"],
                embedding=item["embedding"],
            )
            for item in raw
        ]