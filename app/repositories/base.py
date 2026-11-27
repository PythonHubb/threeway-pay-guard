"""Shared helpers for repositories. Every query uses ? placeholders (no SQL injection)."""
from __future__ import annotations

import sqlite3
from datetime import date

from app.database.connection import Database
from app.exceptions import DuplicateRecordError


class Repository:
    """A repository hides SQL from the rest of the app: services ask for objects, not rows."""

    def __init__(self, db: Database):
        self.db = db

    @property
    def conn(self) -> sqlite3.Connection:
        return self.db.conn

    def _insert(self, sql: str, params: tuple, what: str) -> int:
        try:
            cur = self.conn.execute(sql, params)
        except sqlite3.IntegrityError as exc:
            if "UNIQUE" in str(exc):
                raise DuplicateRecordError(f"{what} already exists.") from None
            raise
        return int(cur.lastrowid)


def to_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None
