from __future__ import annotations

import re
from pathlib import Path

from sk_assistant.ingestion.loader import is_indexable, load_markdown_file
from sk_assistant.models import ChunkRecord, DocumentMeta

_SECTION = re.compile(r"^(#{2,3})\s+(.+)$", re.MULTILINE)


def chunk_markdown_body(
    doc: DocumentMeta,
    body: str,
    *,
    level: str = "section",
) -> list[ChunkRecord]:
    """Split body into ## or ### sections."""
    min_hashes = 2 if level == "section" else 3
    matches = list(_SECTION.finditer(body))
    if not matches:
        return []

    chunks: list[ChunkRecord] = []
    for i, match in enumerate(matches):
        hashes, heading = match.group(1), match.group(2).strip()
        if len(hashes) < min_hashes:
            continue
        if level == "section" and len(hashes) > 2:
            continue
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        section_text = body[start:end].strip()
        full_text = f"{heading}\n\n{section_text}".strip()
        slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-") or "section"
        chunk_id = f"{doc.doc_id}/{slug}"
        chunks.append(
            ChunkRecord(
                chunk_id=chunk_id,
                doc_id=doc.doc_id,
                title=doc.title,
                team=doc.team,
                section=heading,
                text=full_text,
                version=doc.version,
                status=doc.status,
            )
        )
    return chunks


def chunk_markdown_file(path: Path, *, level: str = "section") -> list[ChunkRecord]:
    doc, body = load_markdown_file(path)
    if not is_indexable(doc):
        return []
    return chunk_markdown_body(doc, body, level=level)