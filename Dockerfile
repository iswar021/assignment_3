FROM python:3.8-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[dev]"

ENV PYTHONUNBUFFERED=1
ENV DOCUMENTS_PATH=/data/documents
ENV INDEX_PATH=/data/index/vector_index.json
ENV AUDIT_DB_PATH=/data/index/audit.db
ENV EMBEDDING_MODEL=deterministic
ENV LLM_PROVIDER=mock

EXPOSE 8000

CMD ["ska-serve"]