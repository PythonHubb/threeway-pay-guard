"""Append-only audit history. There is no update or delete method on purpose."""
from __future__ import annotations

from app.models.user import User
from app.repositories.base import Repository


class AuditRepository(Repository):
    def add(self, entity_type: str, entity_ref: str, event: str, user: User | None = None, *,
            old: str = "", new: str = "", reason: str = "", status: str = "") -> None:
        self.conn.execute(
            """INSERT INTO audit_log (entity_type, entity_ref, event, username, role, old_value, new_value,
                                      reason, result_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (entity_type, entity_ref, event, user.username if user else "system",
             user.role.value if user else "", str(old)[:300], str(new)[:300], reason[:300], status))

    def for_entity(self, entity_type: str, entity_ref: str) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            """SELECT event, username, role, old_value, new_value, reason, result_status, created_at
               FROM audit_log WHERE entity_type = ? AND entity_ref = ? ORDER BY id DESC""",
            (entity_type, entity_ref))]

    def recent(self, limit: int = 100) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]
