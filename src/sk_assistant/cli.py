from __future__ import annotations

import uvicorn

from sk_assistant.api.app import create_app
from sk_assistant.config import get_settings


def ingest_main() -> None:
    settings = get_settings()
    service = __import__("sk_assistant.retrieval.service", fromlist=["KnowledgeService"]).KnowledgeService(
        documents_path=settings.documents_path,
        index_path=settings.index_path,
        embedding_model=settings.embedding_model,
        chunk_level=settings.chunk_level,
    )
    count = service.ingest()
    print(f"Ingested {count} chunks into {settings.index_path}")


def serve_main() -> None:
    settings = get_settings()
    app = create_app(settings)
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "ingest":
        ingest_main()
    else:
        serve_main()