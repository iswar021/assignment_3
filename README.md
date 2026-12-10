# Secure Knowledge Assistant

C2 assessment project: team-scoped RAG with **server-side access control**, MCP tools, LangGraph-style agent flow, and `POST /ask`.

## Prerequisites

- Python 3.8+ (3.11+ recommended for optional LangGraph/MCP extras)
- Docker & Docker Compose (optional)
- Local copy of sample documents (**not** in this public repo)

## Quick start (local)

```bash
cp .env.example .env
# Edit DOCUMENTS_PATH to your local sample_docs folder

python3 -m pip install -e ".[dev]"

export PYTHONPATH=src
python3 -m sk_assistant.cli ingest_main  # or: ska-ingest if installed

python3 -m sk_assistant.cli serve_main   # or: ska-serve
```

API:

```bash
curl -s -H "X-API-Key: general_key" \
  -H "Content-Type: application/json" \
  -d '{"question":"What are the office hours?"}' \
  http://127.0.0.1:8000/ask
```

Endpoints:

- `GET /health`
- `POST /ask` — JSON body `{ "question": "..." }`, header `X-API-Key`
- `GET /sources`
- `POST /tools/search_knowledge?query=...`
- `POST /tools/get_document_section?doc_id=...&section=...`

## Docker

Mount your local corpus read-only:

```bash
export DOCUMENTS_HOST_PATH=/home/you/Documents/Assignment3_doc/sample_docs-.../sample_docs
docker compose up --build
```

Set `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2` for real semantic search (downloads model on first run).

## MCP server

```bash
pip install -e ".[ml]"
python -m sk_assistant.mcp.server
```

Use `set_api_key` before other tools in MCP clients.

## Evaluation

Point to the local answer key (never commit it):

```bash
export DOCUMENTS_PATH=...
export EVAL_QA_PATH=...
export EMBEDDING_MODEL=deterministic   # or sentence-transformers/...
python3 scripts/run_eval.py
```

Results land in `eval-output/` (gitignored).

## Security notes

- Team is derived from **API key only**.
- Restricted documents return the same **not found** shape as missing IDs.
- Refusal phrase: **`I don't know`** when evidence is missing or not permitted.
- Audit log stores metadata only (no raw keys or restricted chunk text).

## Docs

- [Work plan](docs/WORK_PLAN.md)
- [Architecture](docs/architecture.md)
- [Evaluation](docs/evaluation.md)
- [Demo script](docs/DEMO_SCRIPT.md)