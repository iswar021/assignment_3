from __future__ import annotations

import re
from pathlib import Path

import yaml

from sk_assistant.models import DocumentMeta

_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_front_matter(text: str) -> tuple[dict, str]:
    match = _FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta = yaml.safe_load(match.group(1)) or {}
    body = text[match.end() :]
    return meta, body


def load_markdown_file(path: Path) -> tuple[DocumentMeta, str]:
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_front_matter(raw)
    doc = DocumentMeta(
        title=str(meta.get("title", path.stem)),
        doc_id=str(meta.get("doc_id", path.stem)),
        team=str(meta.get("team", "all")),
        date=str(meta.get("date", "")),
        version=str(meta.get("version", "")),
        status=str(meta.get("status", "current")),
        confidentiality=meta.get("confidentiality"),
        source_path=str(path),
    )
    return doc, body


def load_corpus(documents_path: Path) -> list[tuple[DocumentMeta, str]]:
    if not documents_path.is_dir():
        raise FileNotFoundError(f"DOCUMENTS_PATH not found: {documents_path}")
    items: list[tuple[DocumentMeta, str]] = []
    for path in sorted(documents_path.glob("*.md")):
        items.append(load_markdown_file(path))
    return items


def is_indexable(doc: DocumentMeta) -> bool:
    status = doc.status.lower()
    return "superseded" not in status