from __future__ import annotations

from typing import Any, Dict, List, TypedDict

from sk_assistant.agent.llm import LLMClient
from sk_assistant.retrieval.service import KnowledgeService

try:
    from langgraph.graph import END, StateGraph

    _HAS_LANGGRAPH = True
except ImportError:  # pragma: no cover
    _HAS_LANGGRAPH = False


class AgentState(TypedDict, total=False):
    team: str
    question: str
    query: str
    rewrite_used: bool
    hits: List[dict]
    answer: str
    citations: List[dict]


def _rewrite_query(question: str) -> str:
    q = question.strip()
    replacements = {
        "how many paid holidays": "company holidays 2026 count",
        "annual leave": "annual leave days policy",
        "band c": "Band C salary range",
        "meal allowance": "daily meal allowance international",
    }
    lower = q.lower()
    for needle, alt in replacements.items():
        if needle in lower:
            return alt
    return q


def run_agent_pipeline(
    service: KnowledgeService,
    llm: LLMClient,
    state: AgentState,
) -> AgentState:
    team = state["team"]
    question = state["question"]
    query = state.get("query") or question
    rewrite_used = bool(state.get("rewrite_used"))

    hits = service.search_knowledge(team, query, top_k=5)
    if not rewrite_used and (not hits or float(hits[0].get("score", 0)) < 0.12):
        rewritten = _rewrite_query(question)
        if rewritten != query:
            hits = service.search_knowledge(team, rewritten, top_k=5)
            query = rewritten
        rewrite_used = True

    answer, citations = llm.answer(question, hits)
    return {
        "team": team,
        "question": question,
        "query": query,
        "rewrite_used": rewrite_used,
        "hits": hits,
        "answer": answer,
        "citations": citations,
    }


def build_agent(service: KnowledgeService, llm: LLMClient):
    if not _HAS_LANGGRAPH:

        class _Runner:
            def invoke(self, state: AgentState) -> Dict[str, Any]:
                return run_agent_pipeline(service, llm, state)

        return _Runner()

    def retrieve(state: AgentState) -> AgentState:
        query = state.get("query") or state["question"]
        hits = service.search_knowledge(state["team"], query, top_k=5)
        return {**state, "query": query, "hits": hits}

    def maybe_rewrite(state: AgentState) -> AgentState:
        hits = state.get("hits") or []
        if state.get("rewrite_used"):
            return state
        if not hits or float(hits[0].get("score", 0)) < 0.12:
            rewritten = _rewrite_query(state["question"])
            if rewritten != state.get("query"):
                new_hits = service.search_knowledge(state["team"], rewritten, top_k=5)
                return {**state, "query": rewritten, "rewrite_used": True, "hits": new_hits}
            return {**state, "rewrite_used": True}
        return state

    def generate(state: AgentState) -> AgentState:
        answer, citations = llm.answer(state["question"], state.get("hits") or [])
        return {**state, "answer": answer, "citations": citations}

    graph = StateGraph(AgentState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("maybe_rewrite", maybe_rewrite)
    graph.add_node("generate", generate)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "maybe_rewrite")
    graph.add_edge("maybe_rewrite", "generate")
    graph.add_edge("generate", END)
    return graph.compile()