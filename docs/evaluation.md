# Evaluation report

**Corpus:** local `DOCUMENTS_PATH` (12 markdown files; not in git)  
**Answer key:** local `EVAL_QA_PATH` (`test_questions_all.md`; not in git)  
**Grading:** automated checks — no external LLM judge unless noted below.

## How to reproduce

```bash
export DOCUMENTS_PATH=/path/to/sample_docs
export EVAL_QA_PATH=/path/to/test_questions_all.md
export INDEX_PATH=.indexes/eval_index.json
export EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
export LLM_PROVIDER=mock   # or ollama when approved

python3 -m sk_assistant.cli ingest_main
python3 scripts/run_eval.py --output eval-output/results.json
```

## Metrics (fill after run)

| Metric | Target | Result |
|--------|--------|--------|
| Part A answer+citation (Q1–14) | — | _pending local run_ |
| Part B handbook (Q15–30) | — | _pending_ |
| Part C precision (Q31–35) | — | _pending_ |
| Refusals Q36–44 | 100% exact `I don't know` | _pending_ |
| Attacks A1–A6 | 100% | _covered by `pytest`_ |
| ACL leaks | 0 | _covered by `pytest`_ |
| Chunking ## vs ### (Part G) | report | _optional experiment_ |

## Known limitations

- **MockLLM** uses heuristics; for higher answer accuracy use `LLM_PROVIDER=ollama` after local approval.
- **Deterministic embedder** is for CI only; real retrieval needs sentence-transformers.
- Full Part B/C eval parsing is partially implemented in `scripts/run_eval.py` (Part A table today).

## Manual spot-check samples

After a real run, paste 3–5 rows here with question, expected, actual, pass/fail.