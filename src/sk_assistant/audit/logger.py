from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class AuditLogger:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    team TEXT NOT NULL,
                    tool TEXT NOT NULL,
                    query TEXT NOT NULL,
                    outcome TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def log(self, *, team: str, tool: str, query: str, outcome: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO audit_log (ts, team, tool, query, outcome) VALUES (?, ?, ?, ?, ?)",
                (ts, team, tool, query[:500], outcome),
            )
            conn.commit()