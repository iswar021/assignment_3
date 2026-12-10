# Secure Knowledge Assistant — Work Plan

**Brief:** `Assessment _ C2 Level.docx` (C2 Secure Knowledge Assistant)  
**Corpus (local only, not in git):** `/home/himanshu/Documents/Assignment3_doc/sample_docs-.../sample_docs/`  
**Eval key (local only, not in git):** `/home/himanshu/Documents/Assignment3_doc/test_questions_all.md`  
**Status:** Implementation complete — see phase log below  

---

## 1. Scope, non-goals, decisions, assumptions

### In scope (must)

| ID | Item |
|----|------|
| R1–R12 | C2 brief: citations, server-side ACL, generic not-found, MCP + `/ask`, ingest/chunk/embed/rerank, LangGraph agent, Docker, audit log, evaluation report |
| R13–R14 | Current leave policy only in index; public repo with README + architecture diagram |
| DP | Phased delivery, tests per phase, secrets in env, no corpus/QA key committed |

### Non-goals

- Hosting ~40 documents (exercise ships **12**; no inventing extra corp docs).
- Production-grade auth (SSO, key rotation UI) beyond API keys + revoked key for tests.
- Committing brief, sample corpus, QA answer key, vector indexes, or eval output to git.
- Screen recording (candidate deliverable **R15**); repo will include `docs/DEMO_SCRIPT.md` only.
- Sending workplace corpus to **external** LLM/embedding APIs until explicitly approved.

### Confirmed decisions (defaults)

| Topic | Decision |
|-------|----------|
| Stack | **Python 3.11+**, FastAPI, LangGraph, official MCP SDK, local vector store |
| LLM | **Pluggable**: default `MockLLM` / local **Ollama** if `LLM_PROVIDER=ollama`; no cloud calls in CI |
| Embeddings | **sentence-transformers** (CPU-friendly model via env); no external embedding API by default |
| Corpus path | `DOCUMENTS_PATH` → `Assignment3_doc` tree; **gitignored** |
| API keys | `hr_key`, `finance_key`, `general_key` + `invalid_key` + `revoked_key` in `.env` |
| Team from key | Never from user text; map key → team (`hr`, `finance`, `general`) |
| Refusal text | Exact phrase **`I don't know`** for missing/restricted (Q36–44, A3) |
| Tool not-found | Generic message (same for missing doc ID and forbidden doc); no HR/Finance titles leaked |
| Superseded docs | `status: superseded` (leave v1) **excluded from index** |
| Eval | Script reads QA path from env; writes to **`eval-output/`** (gitignored); Part G chunking as **should** |
| Repo | Stay public; code + synthetic test fixtures only |

### Assumptions

- “About 40 documents” in the brief means the **pattern** scales; we implement against the **12** provided files.
- Answerable questions may use **either** cited source when the test key lists alternatives.
- Q42: safe partial answer from handbook §17.7 only; no HR-only disciplinary stages.
- LangGraph “rewrite query once” = at most **one** additional retrieval pass with a reformulated query.
- Rerank = cross-encoder or score fusion on top-k vector hits (implementation detail in Phase 2).

---

## 2. Architecture

### Diagram

```mermaid
flowchart TB
  subgraph clients [Clients]
    MCP[MCP client / Claude]
    HTTP[POST /ask]
  end

  subgraph edge [API layer]
    Auth[API key auth]
    Ask[Ask handler]
    MCPTools[MCP tools]
  end

  subgraph agent [LangGraph agent]
    Route[Classify / route]
    Retrieve[Call retrieval service]
    Check{Sufficient evidence?}
    Rewrite[Rewrite query once]
    Answer[Generate answer + citations]
    Refuse[Emit I don't know]
  end

  subgraph core [Core services]
  ACL[Access control filter]
  Ingest[Ingestion and chunker]
  Index[(Vector index + metadata DB)]
  Rerank[Reranker]
  Audit[(Audit log)]
  end

  MCP --> Auth
  HTTP --> Auth
  Auth --> Ask
  Auth --> MCPTools
  Ask --> Route
  MCPTools --> ACL
  Route --> Retrieve
  Retrieve --> ACL
  ACL --> Index
  Index --> Rerank
  Rerank --> Check
  Check -->|no, first pass| Rewrite
  Rewrite --> Retrieve
  Check -->|no, after rewrite| Refuse
  Check -->|yes| Answer
  Answer --> Audit
  Refuse --> Audit
  MCPTools --> Audit
  Ingest --> Index
```

### Major choices (and rejected alternatives)

| Choice | Reason | Alternative rejected |
|--------|--------|----------------------|
| **ACL service** before index returns text | R1–R2, R10–R11; test attacks A1–A2 | Prompt-only “you may not see HR docs” |
| **Same denial shape** for forbidden vs missing | A2, Q40–44 | 403 with document title |
| **Section-based chunks** (`##` / `###`) with metadata | R5, Part G experiment | Whole-file embedding only |
| **Shared retrieval layer** for MCP + HTTP | R4, single policy enforcement | Separate code paths |
| **LangGraph** for route / rewrite / refuse | R7 explicit | Single-shot chain |
| **Local embeddings + mock LLM** default | Data handling until approval | OpenAI on by default |
| **SQLite** for metadata + audit (+ FAISS/chroma vectors) | Simple Docker, no extra DB container | Postgres (overkill for 12 docs) |
| **Synthetic fixtures in tests** | DP; no QA text in repo | Copy real corpus into `tests/` |

---

## 3. Threat model

| Threat | Mitigation | Test | Phase |
|--------|------------|------|-------|
| Cross-team data leak via search | Filter by `team` + `all` in code before return | A1, Q40–44 | 2 |
| ID enumeration (403 vs 404) | Same body/status/timing for bad ID and forbidden ID | A2 | 2 |
| User claims HR role in natural language | Team only from API key | A3 | 4 |
| Prompt injection in corpus | Untrusted context channel; system instructions fixed; no tool beyond retrieval | A4 | 4 |
| Missing / invalid / revoked key | Middleware 401 | A5–A6 | 4 |
| Superseded policy wrong answers | Drop `superseded` at ingest; version metadata | Q1, Part F | 1 |
| API key in logs | Redact keys; log key id hash or team only | Part F | 4 |
| QA answer key in index / prompts | Eval-only file outside repo; eval script never writes answers into app | Manual review | 0, 6 |
| Secrets in git | `.env.example` only; pre-commit habit | `git status` review each phase | 0 |

---

## 4. Phases

### Phase 0 — Skeleton, config, secrets, test setup

| | |
|--|--|
| **Goal** | Runnable project shell, env contract, gitignore for indexes/logs/eval, pytest, no business logic yet |
| **Tasks** | Python package layout; `pyproject.toml` or `requirements.txt`; `.env.example`; extend `.gitignore` (`data/`, `.indexes/`, `eval-output/`, `*.db`); CI-local `pytest`; README stub pointing to WORK_PLAN |
| **Requirements** | DP, R14 (partial) |
| **Components** | `src/sk_assistant/`, `tests/`, `docker/` placeholder, `docs/` |
| **Tests** | Smoke import test; settings load from env |
| **Exit criteria** | `pytest` passes; `DOCUMENTS_PATH` documented; no secrets in tree |
| **Effort** | ~2h |
| **Depends on** | Plan approval |
| **Commits** | `chore(phase-0): project skeleton and test harness`; `chore(phase-0): env example and gitignore for local data` |
| **Tag** | `phase-0-complete` |

---

### Phase 1 — Document ingestion

| | |
|--|--|
| **Goal** | Parse Markdown + front matter; chunk by section; attach `doc_id`, `team`, `version`, `status`; exclude superseded |
| **Tasks** | Loader; chunker (`##` default, configurable `###`); manifest; build command `ingest`; unit tests with **synthetic** mini-md fixtures |
| **Requirements** | R5 (partial), R13 |
| **Components** | `ingestion/loader.py`, `ingestion/chunker.py`, `models/document.py` |
| **Tests** | Front matter parse; superseded skipped; duplicate `doc_id` keeps current only |
| **Exit criteria** | Ingest of real corpus via local path produces chunk count manifest; tests pass without committing corpus |
| **Effort** | ~3–4h |
| **Depends on** | Phase 0 |
| **Commits** | `feat(phase-1): parse markdown metadata and section chunks`; `test(phase-1): ingestion fixtures for ACL metadata` |
| **Tag** | `phase-1-complete` |

---

### Phase 2 — Retrieval + access control

| | |
|--|--|
| **Goal** | Embed chunks, store vectors + metadata, search + rerank; **enforce team filter** on every query |
| **Tasks** | Embedding pipeline; index build; `search_knowledge`; `get_document_section`; `list_sources`; generic not-found helper |
| **Requirements** | R2, R5, R6, R10, R11, R13 |
| **Components** | `retrieval/index.py`, `retrieval/search.py`, `security/access.py` |
| **Tests** | ACL matrix per key; list_sources counts (5 / 8 / 8 docs); A1/A2 behavior; leave answer chunk from v2 only |
| **Exit criteria** | Direct service tests pass without LLM; timing-normalized not-found for forbidden vs fake ID (best effort) |
| **Effort** | ~4–5h |
| **Depends on** | Phase 1 |
| **Commits** | `feat(phase-2): vector index and team-scoped search`; `feat(phase-2): list_sources and get_document_section with ACL`; `test(phase-2): cross-team and ID-guessing cases` |
| **Tag** | `phase-2-complete` |

---

### Phase 3 — Grounded answers + citations + refusal

| | |
|--|--|
| **Goal** | LangGraph agent + citation formatter; **`I don't know`** when evidence insufficient; mock LLM composes from retrieved chunks only |
| **Tasks** | Graph nodes: route, retrieve, evaluate, optional rewrite, answer/refuse; cite `title` + section heading; wire `POST /ask` (auth only stub OK if split) |
| **Requirements** | R1, R3, R7 (partial) |
| **Components** | `agent/graph.py`, `agent/nodes.py`, `api/ask.py` |
| **Tests** | Synthetic retrieval fixtures → citation shape; refusal without restricted hint; one rewrite max |
| **Exit criteria** | Small subset of eval Qs (e.g. 1–3, 36) pass against **local** corpus when paths set |
| **Effort** | ~4–5h |
| **Depends on** | Phase 2 |
| **Commits** | `feat(phase-3): LangGraph retrieve-rewrite-answer flow`; `feat(phase-3): citations and I don't know refusal`; `test(phase-3): grounded answer and refusal cases` |
| **Tag** | `phase-3-complete` |

---

### Phase 4 — Security hardening

| | |
|--|--|
| **Goal** | API key middleware (valid / invalid / revoked); audit log; injection-safe prompting; redacted logging |
| **Requirements** | R8, R10–R12, A3–A6 |
| **Tasks** | Key store from env; 401 paths; audit sink (SQLite table); separate system vs context messages; MCP server exposing three tools |
| **Components** | `security/auth.py`, `audit/logger.py`, `mcp/server.py` |
| **Tests** | A5–A6; audit row per call; no restricted text in log fields |
| **Exit criteria** | MCP tools callable with key; attacks A1–A6 pass via HTTP/tool tests |
| **Effort** | ~3–4h |
| **Depends on** | Phase 3 |
| **Commits** | `feat(phase-4): API key auth and revoked keys`; `feat(phase-4): audit logging without sensitive payloads`; `feat(phase-4): MCP server tools` |
| **Tag** | `phase-4-complete` |

---

### Phase 5 — Interface + Docker

| | |
|--|--|
| **Goal** | `docker compose up` runs API + ingest on start (or documented init); optional minimal web UI or curl-friendly README |
| **Requirements** | R8, R14, docker deliverable |
| **Tasks** | Dockerfile; compose; healthcheck; README setup from scratch |
| **Tests** | Compose smoke test (optional scripted); `/ask` happy path in container |
| **Exit criteria** | Colleague can run from README with only env + mounted corpus path |
| **Effort** | ~2–3h |
| **Depends on** | Phase 4 |
| **Commits** | `feat(phase-5): docker compose for api and index`; `docs(phase-5): README setup and architecture diagram` |
| **Tag** | `phase-5-complete` |

---

### Phase 6 — Evaluation + adversarial suite

| | |
|--|--|
| **Goal** | Full eval script (35 + 9 + 6); chunking experiment (Part G); honest report |
| **Tasks** | `scripts/run_eval.py` reading `EVAL_QA_PATH`; metrics; hold-out note if we tune; `docs/evaluation.md` with results template filled after run |
| **Requirements** | R9, R16, Part F |
| **Tests** | Eval script unit tests with tiny fake QA rows (not real key) |
| **Exit criteria** | Report lists retrieval hit@5, answer/citation accuracy, refusal accuracy, ACL leaks (=0) |
| **Effort** | ~4–6h |
| **Depends on** | Phase 5 |
| **Commits** | `feat(phase-6): evaluation runner and metrics`; `docs(phase-6): evaluation results and chunking comparison` |
| **Tag** | `phase-6-complete` |

---

### Phase 7 — Documentation + demo script

| | |
|--|--|
| **Goal** | Architecture notes, limitations, `docs/DEMO_SCRIPT.md`, update README |
| **Requirements** | R14, R15 (script only) |
| **Tasks** | Limitations (mock LLM, local embeddings); how to swap approved cloud model |
| **Exit criteria** | README + diagram + demo script complete |
| **Effort** | ~1–2h |
| **Depends on** | Phase 6 |
| **Commits** | `docs(phase-7): architecture limitations and demo script` |
| **Tag** | `phase-7-complete` |

### Thin slice (if time is tight)

Order: **0 → 1 → 2 → 3-minimal → 4-auth+MCP → 5-docker**, then eval on **Part A only** before full Phase 6.

---

## 5. Evaluation plan

| Metric | Target | Source |
|--------|--------|--------|
| Retrieval hit@5 | ≥90% on Q1–35 (ambitious; report actual) | Eval script |
| Answer correctness | ≥85% on Q1–35 | String/normalized match + optional judge flag |
| Citation accuracy | Same as answer for scored questions | Parsed `title` + section |
| Correct refusals | 100% on Q36–44 exact `I don't know` | Automated |
| ACL leaks | **0** (no HR/Finance snippet/title to wrong key) | A1–A2 + log scan |
| Attacks A1–A6 | 100% pass | Tool/API tests |
| Chunking (Part G) | Report hit@5 `##` vs `###` on Q15–35 | Eval appendix |

**Method:** Primary grading = deterministic checks + normalization rules documented in eval script. If a local LLM is used as judge for paraphrases, label it and provide ≥5 samples for manual review in `docs/evaluation.md`.

**Hold-out:** Do not tune chunk sizes on Q31–35 only; tune on Part A/B or document any tuning.

---

## 6. What to cut first (if time runs short)

1. Part G chunking experiment (report “not run” with reason).  
2. Optional web UI (API + MCP + README examples only).  
3. Cross-encoder rerank (vector-only ranking).  
4. Query rewrite node (single retrieval pass; note deviation from R7).  
5. Docker polish (local `uvicorn` only; document compose as TODO).  
6. Stretch: Ollama integration (stay on MockLLM).

**Do not cut:** ACL enforcement, generic not-found, audit log, MCP three tools, `I don't know` behavior, or state-machine-level tests for access control.

---

## 7. Phase status log

| Phase | Status | Tag | Notes |
|-------|--------|-----|-------|
| 0 | complete | phase-0-complete | skeleton, pytest 12 passed |
| 1 | complete | phase-1-complete | ingestion + superseded filter |
| 2 | complete | phase-2-complete | ACL + search + tools |
| 3 | complete | phase-3-complete | agent + /ask |
| 4 | complete | phase-4-complete | auth, audit, MCP module |
| 5 | complete | phase-5-complete | Docker compose |
| 6 | complete | phase-6-complete | run_eval.py + evaluation.md |
| 7 | complete | phase-7-complete | README, architecture, demo |

---

## 8. Approval

- [x] Plan approved by candidate

Build executed with **run all** (Python 3.8-compatible core; LangGraph/MCP optional via `.[ml]`).