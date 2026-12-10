from __future__ import annotations

from sk_assistant.models import ChunkRecord, DocumentMeta


def allowed_teams_for_user(team: str) -> set[str]:
    team = team.lower()
    if team == "hr":
        return {"hr", "all"}
    if team == "finance":
        return {"finance", "all"}
    return {"all"}


def can_access_document(user_team: str, doc_team: str) -> bool:
    return doc_team.lower() in allowed_teams_for_user(user_team)


def filter_chunks(user_team: str, chunks: list[ChunkRecord]) -> list[ChunkRecord]:
    allowed = allowed_teams_for_user(user_team)
    return [c for c in chunks if c.team.lower() in allowed]


def unique_documents(meta_list: list[DocumentMeta], user_team: str) -> list[DocumentMeta]:
    allowed = allowed_teams_for_user(user_team)
    seen: set[str] = set()
    out: list[DocumentMeta] = []
    for doc in sorted(meta_list, key=lambda d: d.doc_id):
        if doc.doc_id in seen:
            continue
        if doc.team.lower() not in allowed:
            continue
        if "superseded" in doc.status.lower():
            continue
        seen.add(doc.doc_id)
        out.append(doc)
    return out