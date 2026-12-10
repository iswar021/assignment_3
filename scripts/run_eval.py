#!/usr/bin/env python3
"""Run evaluation against local QA file (path via EVAL_QA_PATH). Does not commit results."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

# Allow running without install
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sk_assistant.agent.graph import build_agent  # noqa: E402
from sk_assistant.agent.llm import create_llm  # noqa: E402
from sk_assistant.config import Settings  # noqa: E402
from sk_assistant.models import REFUSAL_PHRASE  # noqa: E402
from sk_assistant.retrieval.service import KnowledgeService  # noqa: E402


def parse_part_a_table(text: str) -> list[dict]:
    rows = []
    in_table = False
    for line in text.splitlines():
        if line.startswith("| 1 |"):
            in_table = True
        if not in_table:
            continue
        if not line.startswith("|"):
            break
        if "---" in line or line.startswith("| #"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 5:
            continue
        rows.append(
            {
                "num": parts[0],
                "key": parts[1],
                "question": parts[2],
                "expected": parts[3],
                "citation": parts[4],
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="eval-output/results.json")
    args = parser.parse_args()

    qa_path = Path(os.environ.get("EVAL_QA_PATH", ""))
    if not qa_path.is_file():
        print("Set EVAL_QA_PATH to test_questions_all.md", file=sys.stderr)
        return 2

    settings = Settings()
    settings = Settings(
        documents_path=settings.documents_path,
        index_path=settings.index_path,
        embedding_model=os.environ.get("EMBEDDING_MODEL", settings.embedding_model),
        llm_provider=settings.llm_provider,
    )
    service = KnowledgeService(
        documents_path=settings.documents_path,
        index_path=settings.index_path,
        embedding_model=settings.embedding_model,
    )
    if not settings.index_path.exists():
        service.ingest()
    else:
        service.reload_index()

    agent = build_agent(service, create_llm(settings.llm_provider, settings.ollama_base_url, settings.ollama_model))
    text = qa_path.read_text(encoding="utf-8")
    cases = parse_part_a_table(text)

    key_map = {"hr": "hr_key", "finance": "finance_key", "general": "general_key"}
    results = []
    passed = 0
    for case in cases:
        team = case["key"]
        out = agent.invoke({"team": team, "question": case["question"], "rewrite_used": False})
        answer = str(out.get("answer", ""))
        ok = case["expected"].lower() in answer.lower()
        if REFUSAL_PHRASE in case["expected"]:
            ok = answer.strip() == REFUSAL_PHRASE
        results.append({"case": case["num"], "ok": ok, "answer": answer, "expected": case["expected"]})
        if ok:
            passed += 1

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    summary = {"part_a_passed": passed, "part_a_total": len(cases), "results": results}
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"part_a_passed": passed, "part_a_total": len(cases)}))
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())