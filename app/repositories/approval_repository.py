"""Manager decisions and payment records."""
from __future__ import annotations

from app.models.user import User
from app.repositories.base import Repository


class ApprovalRepository(Repository):
    def add(self, invoice_id: int, decision: str, manager: User, reason: str, fingerprint: str = "") -> int:
        cur = self.conn.execute(
            """INSERT INTO approvals (invoice_id, decision, manager_id, manager_name, reason, fingerprint)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (invoice_id, decision, manager.id, manager.display_name, reason, fingerprint))
        return int(cur.lastrowid)

    def valid_approval(self, invoice_id: int) -> dict | None:
        row = self.conn.execute(
            """SELECT * FROM approvals WHERE invoice_id = ? AND decision = 'APPROVED' AND invalidated_at IS NULL
               ORDER BY id DESC LIMIT 1""", (invoice_id,)).fetchone()
        return dict(row) if row else None

    def invalidate(self, approval_id: int, reason: str) -> None:
        self.conn.execute(
            "UPDATE approvals SET invalidated_at = datetime('now'), invalidated_reason = ? WHERE id = ? "
            "AND invalidated_at IS NULL", (reason, approval_id))

    def history(self, invoice_id: int) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            """SELECT decision, manager_name, reason, created_at, invalidated_at, invalidated_reason
               FROM approvals WHERE invoice_id = ? ORDER BY id DESC""", (invoice_id,))]

    # ------------------------------------------------------------ payments
    def add_payment(self, invoice_id: int, amount_kurus: int, reference: str, by: User) -> None:
        """UNIQUE(invoice_id) in the schema makes a second payment for the same invoice impossible."""
        self.conn.execute("INSERT INTO payments (invoice_id, amount_kurus, reference, paid_by) VALUES (?, ?, ?, ?)",
                          (invoice_id, amount_kurus, reference, by.display_name))

    def payment(self, invoice_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM payments WHERE invoice_id = ?", (invoice_id,)).fetchone()
        return dict(row) if row else None
