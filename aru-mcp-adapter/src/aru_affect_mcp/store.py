"""Transactional SQLite persistence for Affect Desire Engine."""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from affect_desire_engine.core import background, initial, tick, transition, wrap

class PersistentAffectStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        Path(self.path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS schema_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS affect_state(conversation_id TEXT PRIMARY KEY,snapshot TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS affect_events(id INTEGER PRIMARY KEY AUTOINCREMENT,conversation_id TEXT NOT NULL,event TEXT NOT NULL,snapshot TEXT NOT NULL,created_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_affect_events_conversation ON affect_events(conversation_id,id);
            """)
            db.execute("INSERT OR IGNORE INTO schema_meta(key,value) VALUES(?,?)",("version","1"))

    @staticmethod
    def _clock(now_ms: float | None = None) -> tuple[str,float]:
        if now_ms is None:
            stamp=datetime.now(timezone.utc)
            return stamp.isoformat(),stamp.timestamp()*1000
        stamp=datetime.fromtimestamp(now_ms/1000,timezone.utc)
        return stamp.isoformat(),now_ms

    @staticmethod
    def _check_id(conversation_id: str) -> str:
        value=conversation_id.strip()
        if not value or len(value)>200:
            raise ValueError("conversation_id must contain 1 to 200 characters")
        return value

    def get(self,conversation_id: str,*,now_ms: float|None=None)->dict[str,Any]:
        conversation_id=self._check_id(conversation_id)
        when,current_ms=self._clock(now_ms)
        with self._connect() as db:
            row=db.execute("SELECT snapshot,revision FROM affect_state WHERE conversation_id=?",(conversation_id,)).fetchone()
        if row is None:
            state=initial(current_ms); revision=0
        else:
            state=tick(json.loads(row["snapshot"])["affect"],current_ms); revision=int(row["revision"])
        snapshot=wrap(state,when)
        return {"conversationId":conversation_id,"revision":revision,"snapshot":snapshot,"background":background(snapshot,current_ms)}

    def apply(self,conversation_id: str,event: dict[str,str]|None,*,interaction: bool=True,now_ms: float|None=None)->dict[str,Any]:
        conversation_id=self._check_id(conversation_id)
        when,current_ms=self._clock(now_ms)
        with self._connect() as db:
            try:
                db.execute("BEGIN IMMEDIATE")
                row=db.execute("SELECT snapshot,revision FROM affect_state WHERE conversation_id=?",(conversation_id,)).fetchone()
                if row is None:
                    state=initial(current_ms); revision=0
                else:
                    state=json.loads(row["snapshot"])["affect"]; revision=int(row["revision"])
                state=transition(state,event,current_ms,interaction=interaction)
                snapshot=wrap(state,when); next_revision=revision+1
                raw=json.dumps(snapshot,ensure_ascii=False,separators=(",",":"))
                db.execute("""INSERT INTO affect_state(conversation_id,snapshot,revision,updated_at) VALUES(?,?,?,?) ON CONFLICT(conversation_id) DO UPDATE SET snapshot=excluded.snapshot,revision=excluded.revision,updated_at=excluded.updated_at""",(conversation_id,raw,next_revision,when))
                if event:
                    db.execute("INSERT INTO affect_events(conversation_id,event,snapshot,created_at) VALUES(?,?,?,?)",(conversation_id,json.dumps(event,ensure_ascii=False),raw,when))
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK"); raise
        return {"conversationId":conversation_id,"revision":next_revision,"snapshot":snapshot,"background":background(snapshot,current_ms)}
