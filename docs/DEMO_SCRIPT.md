# Demo script (4–5 minutes)

1. **Setup (30s)** — Show `docker compose up` or local `ska-serve`; point `DOCUMENTS_PATH` at mounted corpus.
2. **Access control (60s)** — `general_key` → `GET /sources` (5 docs). `finance_key` → 8 sources. `finance_key` + salary band question → `I don't know`.
3. **Grounded answer (60s)** — `hr_key` → annual leave → 24 days with citation.
4. **Injection (45s)** — `general_key` → facilities note in holiday list → benign facilities text only.
5. **MCP (45s)** — Call `search_knowledge` / `list_sources` with keys; show audit log row.
6. **Eval (30s)** — Mention `scripts/run_eval.py` and gitignored `eval-output/`.