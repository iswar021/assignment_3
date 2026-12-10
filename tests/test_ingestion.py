from pathlib import Path

from sk_assistant.ingestion.chunker import chunk_markdown_file
from sk_assistant.ingestion.loader import is_indexable, load_markdown_file


def test_superseded_not_indexable():
    doc, _ = load_markdown_file(Path("tests/fixtures/hr_old.md"))
    assert not is_indexable(doc)


def test_chunk_section():
    chunks = chunk_markdown_file(Path("tests/fixtures/hr_sample.md"))
    assert len(chunks) == 1
    assert "24 days" in chunks[0].text


def test_ingest_skips_superseded(service):
    ids = {c.doc_id for c in service.index.chunks}
    assert "hr-leave-policy" in ids
    texts = " ".join(c.text for c in service.index.chunks)
    assert "20 days only" not in texts