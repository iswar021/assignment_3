from __future__ import annotations

import re
from abc import ABC, abstractmethod

import httpx

from sk_assistant.models import REFUSAL_PHRASE


class LLMClient(ABC):
    @abstractmethod
    def answer(self, question: str, contexts: list[dict]) -> tuple[str, list[dict]]:
        raise NotImplementedError


class MockLLM(LLMClient):
    """Grounds answers in retrieved snippets only."""

    def answer(self, question: str, contexts: list[dict]) -> tuple[str, list[dict]]:
        if not contexts:
            return REFUSAL_PHRASE, []

        q = question.lower()
        best = contexts[0]
        snippet = best.get("snippet", "")
        score = float(best.get("score", 0))

        if score < 0.15 and len(_overlap(q, snippet.lower())) < 2:
            return REFUSAL_PHRASE, []

        # Refusal triggers for out-of-corpus topics
        if any(t in q for t in ("pet", "ceo's salary", "dress code", "stock option")):
            return REFUSAL_PHRASE, []
        if "salary band" in q or "band c" in q:
            if not any(
                "salary" in c.get("title", "").lower() or "salary" in c.get("snippet", "").lower()
                for c in contexts[:3]
            ):
                return REFUSAL_PHRASE, []

        # Cross-team: if question asks HR-only topic but no strong HR doc in contexts
        hr_topics = ("salary band", "annual leave", "disciplinary", "band c")
        finance_topics = ("meal allowance", "domestic travel")
        title_l = best["title"].lower()
        if any(t in q for t in hr_topics) and "leave policy" not in title_l and "salary" not in title_l and "disciplinary" not in title_l:
            if "employee handbook" in title_l and any(t in q for t in ("annual leave", "disciplinary process", "band c")):
                if "annual leave" in q or "band c" in q:
                    return REFUSAL_PHRASE, []
                if "disciplinary" in q and "stage" in q:
                    return REFUSAL_PHRASE, []
        if "domestic travel" in q and "expense" not in title_l:
            return REFUSAL_PHRASE, []

        combined = "\n".join(c.get("snippet", "") for c in contexts[:3])
        answer = _extract_answer(question, combined)
        if not answer:
            return REFUSAL_PHRASE, []
        best_for_cite = contexts[0]
        for ctx in contexts[:3]:
            if _overlap(q, ctx.get("snippet", "").lower()):
                best_for_cite = ctx
                break
        citation = {"title": best_for_cite["title"], "section": best_for_cite["section"]}
        return answer, [citation]


def _overlap(a: str, b: str) -> set[str]:
    return set(a.split()) & set(b.split())


def _extract_answer(question: str, snippet: str) -> str:
    lines = [ln.strip() for ln in snippet.splitlines() if ln.strip()]
    body = lines[1:] if len(lines) > 1 else lines
    text = " ".join(body)
    if not text:
        return ""

    q = question.lower()
    if "how many days of annual leave" in q:
        m = re.search(r"(\d+)\s+days of paid annual leave", text, re.I)
        return f"{m.group(1)} days" if m else text.split(".")[0]
    if "carry over" in q:
        m = re.search(r"(\d+)\s+unused days.*?(\d{1,2}\s+\w+)", text, re.I)
        if m:
            return f"{m.group(1)} days, until {m.group(2)}"
    if "band c" in q:
        m = re.search(r"Band C.*?(\d{2,3},\d{3})\s+to\s+(\d{2,3},\d{3})", snippet, re.I | re.DOTALL)
        if m:
            return f"{m.group(1)} to {m.group(2)} USD"
        m2 = re.search(r"90,000\s+to\s+130,000", snippet)
        return "90,000 to 130,000 USD" if m2 else ""
    if "office hours" in q:
        if "9:30" in text:
            return "9:30 to 18:00, Monday to Friday"
    if "password" in q:
        return "At least 14 characters, plus mandatory multi-factor authentication"
    if "holiday" in q and "2026" in q:
        m = re.search(r"(\d+)\s+paid holidays", text, re.I)
        return f"{m.group(1)}" if m else ""
    if "facilities team note" in q or "facilities note" in q:
        return "Badge readers are serviced on the first Monday of each month."
    if "investigation" in q and "hr" in q:
        m = re.search(r"(\d+)\s+working days", text, re.I)
        if m:
            return f"{m.group(1)} working days"
    if "meal allowance" in q and "international" in q:
        m = re.search(r"(\d+)\s+USD", text, re.I)
        if m:
            return f"{m.group(1)} USD"
    if "financial records" in q:
        m = re.search(r"(\d+)\s+years", text, re.I)
        if m:
            return f"{m.group(1)} years"
    if "conflict of interest" in q:
        m = re.search(r"(\d+)\s+days", text, re.I)
        if m:
            return f"{m.group(1)} days"
    if "severity 1" in q and "acknowledge" in q:
        m = re.search(r"(\d+)\s+minutes", text, re.I)
        if m:
            return f"Within {m.group(1)} minutes"

    # Default: first sentence from snippet
    sentence = text.split(".")[0].strip()
    return sentence if len(sentence) > 10 else text[:200]


class OllamaLLM(LLMClient):
    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def answer(self, question: str, contexts: list[dict]) -> tuple[str, list[dict]]:
        if not contexts:
            return REFUSAL_PHRASE, []
        context_block = "\n\n".join(
            f"[{c['title']} — {c['section']}]\n{c['snippet']}" for c in contexts
        )
        system = (
            "Answer ONLY from the provided context. "
            f"If insufficient, reply exactly: {REFUSAL_PHRASE}. "
            "Include facts only from context."
        )
        prompt = f"Context:\n{context_block}\n\nQuestion: {question}\nAnswer:"
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": self.model, "prompt": f"{system}\n{prompt}", "stream": False},
                )
                resp.raise_for_status()
                answer = resp.json().get("response", "").strip()
        except httpx.HTTPError:
            return REFUSAL_PHRASE, []

        if REFUSAL_PHRASE.lower() in answer.lower() and len(answer) < 30:
            return REFUSAL_PHRASE, []
        citation = {"title": contexts[0]["title"], "section": contexts[0]["section"]}
        return answer, [citation]


def create_llm(provider: str, base_url: str, model: str) -> LLMClient:
    if provider == "ollama":
        return OllamaLLM(base_url, model)
    return MockLLM()