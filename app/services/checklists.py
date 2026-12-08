"""Persistence for issued checklists (SQLite).

A checklist is 'active' until it is replaced by a revised one ('superseded') or
discarded by the user ('discarded'). Replacing is done in one transaction, so a
session can never end up with two active checklists for the same plan.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from typing import List, Optional

from app import config

ACTIVE, SUPERSEDED, DISCARDED = "active", "superseded", "discarded"


class ChecklistError(Exception):
    pass


class ChecklistStore:
    def __init__(self, db_path: str = config.DB_PATH):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS checklists ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, crop TEXT NOT NULL, "
                "storage_type TEXT NOT NULL, days INTEGER NOT NULL, start_date TEXT NOT NULL, "
                "moisture REAL, body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active', "
                "replaces TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
            self.conn.commit()

    @staticmethod
    def _public_id(row_id: int) -> str:
        return "CHK-%d" % (1000 + row_id)

    @staticmethod
    def _row_id(checklist_id: str) -> int:
        try:
            return int(checklist_id.split("-")[1]) - 1000
        except (IndexError, ValueError, AttributeError):
            raise ChecklistError("bad_id")

    def create(self, session_id: str, crop: str, storage_type: str, days: int, start_date: str,
               body: dict, moisture: Optional[float] = None, replaces: Optional[str] = None) -> str:
        """Save a checklist. When ``replaces`` is given, that checklist is marked superseded in the
        same transaction; it must be an active checklist of the same session."""
        if days <= 0:
            raise ChecklistError("bad_duration")
        with self.lock:
            try:
                if replaces:
                    cur = self.conn.execute(
                        "UPDATE checklists SET status=? WHERE id=? AND session_id=? AND status=?",
                        (SUPERSEDED, self._row_id(replaces), session_id, ACTIVE))
                    if cur.rowcount != 1:
                        raise ChecklistError("nothing_to_replace")
                cur = self.conn.execute(
                    "INSERT INTO checklists (session_id, crop, storage_type, days, start_date, moisture, body, replaces) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (session_id, crop, storage_type, days, start_date, moisture, json.dumps(body), replaces))
                self.conn.commit()
            except ChecklistError:
                self.conn.rollback()
                raise
        return self._public_id(cur.lastrowid)

    def discard(self, checklist_id: str, session_id: str) -> bool:
        with self.lock:
            cur = self.conn.execute("UPDATE checklists SET status=? WHERE id=? AND session_id=? AND status=?",
                                    (DISCARDED, self._row_id(checklist_id), session_id, ACTIVE))
            self.conn.commit()
        return cur.rowcount == 1

    def _to_dict(self, row) -> dict:
        d = dict(row)
        d["id"] = self._public_id(row["id"])
        d["body"] = json.loads(row["body"])
        return d

    def get(self, checklist_id: str) -> Optional[dict]:
        with self.lock:
            row = self.conn.execute("SELECT * FROM checklists WHERE id=?", (self._row_id(checklist_id),)).fetchone()
        return self._to_dict(row) if row else None

    def for_session(self, session_id: str, status: Optional[str] = None) -> List[dict]:
        sql, args = "SELECT * FROM checklists WHERE session_id=?", [session_id]
        if status:
            sql, args = sql + " AND status=?", args + [status]
        with self.lock:
            rows = self.conn.execute(sql + " ORDER BY id", args).fetchall()
        return [self._to_dict(r) for r in rows]

    def all(self) -> List[dict]:
        with self.lock:
            rows = self.conn.execute("SELECT * FROM checklists ORDER BY id").fetchall()
        return [self._to_dict(r) for r in rows]
