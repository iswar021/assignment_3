from __future__ import annotations

import math

from sk_assistant.models import ChunkRecord


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    return dot


def search_chunks(
    query_embedding: list[float],
    chunks: list[ChunkRecord],
    *,
    top_k: int = 5,
) -> list[tuple[ChunkRecord, float]]:
    scored: list[tuple[ChunkRecord, float]] = []
    for chunk in chunks:
        score = cosine_similarity(query_embedding, chunk.embedding)
        scored.append((chunk, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]


def rerank(
    query: str,
    hits: list[tuple[ChunkRecord, float]],
) -> list[tuple[ChunkRecord, float]]:
    """Lexical boost on top of vector score."""
    qtokens = set(query.lower().split())

    def boosted(item: tuple[ChunkRecord, float]) -> float:
        chunk, score = item
        text_tokens = set(chunk.text.lower().split())
        overlap = len(qtokens & text_tokens)
        return score + 0.05 * overlap

    return sorted(hits, key=boosted, reverse=True)