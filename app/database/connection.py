"""Opening the SQLite database and running work inside transactions."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.exceptions import PayGuardError

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


class DatabaseError(PayGuardError):
    """The database file cannot be opened or a query failed unexpectedly."""


class Database:
    """Wraps one SQLite connection.

    Why SQLite: the app is used by one or two accountants on one office computer, with a few
    hundred invoices a month. It needs safe transactions (a decision and a status change are
    saved together or not at all) but no database server. SQLite is a single file, needs no
    setup, and gives full ACID transactions.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        try:
            if str(self.path) != ":memory:":
                self.path.parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(str(self.path), check_same_thread=False)
        except (OSError, sqlite3.Error) as exc:
            raise DatabaseError(f"Cannot open database at {self.path}: {exc}") from None
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA busy_timeout = 5000")  # wait up to 5 s if another request is writing

    def init_schema(self) -> bool:
        """Create the tables, or safely upgrade an older database. Returns True if an upgrade happened."""
        from app.database.migrations import migrate
        return migrate(self)

    def has_schema(self) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='invoices'").fetchone()
        return row is not None

    @contextmanager
    def transaction(self, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        """Everything inside the `with` block is saved together, or rolled back on any error.

        immediate=True takes the write lock at the start (BEGIN IMMEDIATE). Used for payments, so two
        requests at the same moment are handled one after the other, never in parallel.
        """
        if immediate and not self.conn.in_transaction:
            self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def close(self) -> None:
        self.conn.close()
