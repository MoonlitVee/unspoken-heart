"""Small optional SQLite adapter for the pure state engine."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .core import initial, transition, wrap


class AffectStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS affect_state (
            conversation_id TEXT PRIMARY KEY,
            snapshot TEXT NOT NULL,
            revision INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL)"""
        )
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS affect_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            event TEXT NOT NULL,
            snapshot TEXT NOT NULL,
            created_at TEXT NOT NULL)"""
        )
        self.db.commit()

    @staticmethod
    def _now() -> tuple[str, float]:
        stamp = datetime.now(timezone.utc)
        return stamp.isoformat(), stamp.timestamp() * 1000

    def get(self, conversation_id: str) -> dict | None:
        row = self.db.execute(
            "SELECT snapshot FROM affect_state WHERE conversation_id=?",
            (conversation_id,),
        ).fetchone()
        return json.loads(row[0]) if row else None

    def apply(
        self, conversation_id: str, event: dict | None,
        *, interaction: bool = True, now_ms: float | None = None,
    ) -> dict:
        when, current_ms = self._now()
        current_ms = current_ms if now_ms is None else now_ms
        previous = self.get(conversation_id)
        state = previous["affect"] if previous else initial(current_ms)
        state = transition(state, event, current_ms, interaction=interaction)
        snapshot = wrap(state, when)
        raw = json.dumps(snapshot, ensure_ascii=False)
        self.db.execute(
            """INSERT INTO affect_state VALUES(?,?,0,?)
            ON CONFLICT(conversation_id) DO UPDATE SET
              snapshot=excluded.snapshot,
              revision=affect_state.revision+1,
              updated_at=excluded.updated_at""",
            (conversation_id, raw, when),
        )
        if event:
            self.db.execute(
                "INSERT INTO affect_events(conversation_id,event,snapshot,created_at) VALUES(?,?,?,?)",
                (conversation_id, json.dumps(event, ensure_ascii=False), raw, when),
            )
        self.db.commit()
        return snapshot

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "AffectStore":
        return self

    def __exit__(self, *_args) -> None:
        self.close()

