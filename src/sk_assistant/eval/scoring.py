from __future__ import annotations

import re
from typing import List, Optional, Tuple

from sk_assistant.models import REFUSAL_PHRASE


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def answer_matches(expected: str, actual: str) -> bool:
    if normalize(expected) == normalize(REFUSAL_PHRASE):
        return normalize(actual) == normalize(REFUSAL_PHRASE)
    exp = normalize(expected)
    act = normalize(actual)
    if exp in act or act in exp:
        return True
    # numbers overlap for numeric answers
    exp_nums = set(re.findall(r"\d+", expected))
    act_nums = set(re.findall(r"\d+", actual))
    if exp_nums and exp_nums <= act_nums:
        return True
    return False


def citation_matches(expected_citation: str, citations: List[dict]) -> bool:
    if not expected_citation or not citations:
        return bool(not expected_citation)
    blob = " ".join(
        f"{c.get('title', '')} {c.get('section', '')}" for c in citations
    ).lower()
    # expected may be "Leave Policy v2, Annual Leave" or "5.4" handbook refs
    parts = re.split(r"[,;(]", expected_citation.lower())
    hits = 0
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if part in blob:
            hits += 1
        elif any(tok in blob for tok in part.split() if len(tok) > 3):
            hits += 1
    return hits >= 1


def score_qa_case(expected: str, actual: str, expected_citation: str, citations: List[dict]) -> Tuple[bool, bool]:
    ok_answer = answer_matches(expected, actual)
    ok_cite = citation_matches(expected_citation, citations) if expected_citation else True
    return ok_answer, ok_cite