# Architecture

See the diagram in [WORK_PLAN.md](WORK_PLAN.md). Runtime layers:

1. **Auth** — `X-API-Key` → team (`hr`, `finance`, `general`).
2. **Retrieval** — chunk index with embeddings; **ACL filter** before any snippet is returned.
3. **Agent** — retrieve → optional single query rewrite → grounded answer or `I don't know`.
4. **Audit** — SQLite rows: timestamp, team, tool, query summary, outcome.

## Ingestion

- Markdown + YAML front matter (`team`, `doc_id`, `version`, `status`).
- Chunks split on `##` (configurable to `###`).
- Documents with `status` containing `superseded` are skipped.

## Index

- JSON file of chunks + embedding vectors (path `INDEX_PATH`).
- Default dev embedder: deterministic hash vectors; production: `sentence-transformers` via env.

## Threat controls

| Control | Implementation |
|---------|----------------|
| ACL | `security/access.py` filters chunks and `list_sources` |
| Uniform not-found | `NOT_FOUND_MESSAGE` for forbidden and missing |
| Injection | Retrieved text is context-only; MockLLM ignores pseudo system notes |
| Logging | `audit/logger.py` without document bodies or API keys |