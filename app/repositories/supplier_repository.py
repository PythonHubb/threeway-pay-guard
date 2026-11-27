from __future__ import annotations

import sqlite3
from datetime import date

from app.exceptions import DuplicateRecordError, NotFoundError
from app.models import Supplier
from app.repositories.base import Repository, to_date


class SupplierRepository(Repository):
    def _from_row(self, row) -> Supplier:
        return Supplier(code=row["code"], name=row["name"], email=row["email"], iban=row["iban"],
                        bank_changed_on=to_date(row["bank_changed_on"]),
                        shared_iban_reason=row["shared_iban_reason"], id=row["id"])

    def next_code(self) -> str:
        """Next free code S-1, S-2, ... Numbers are never reused (based on the highest one ever used)."""
        row = self.conn.execute(
            "SELECT MAX(CAST(substr(code, 3) AS INTEGER)) FROM suppliers WHERE code GLOB 'S-[0-9]*'").fetchone()
        return f"S-{(row[0] or 0) + 1}"

    def add(self, s: Supplier) -> Supplier:
        """Insert with a generated code. If two users save at the same moment, the UNIQUE constraint
        makes the second one fail and it simply takes the next number."""
        for _ in range(5):
            s.code = self.next_code()
            try:
                cur = self.conn.execute(
                    """INSERT INTO suppliers (code, name, email, iban, bank_changed_on, shared_iban_reason)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (s.code, s.name, s.email, s.iban, s.bank_changed_on.isoformat() if s.bank_changed_on else None,
                     s.shared_iban_reason))
                s.id = int(cur.lastrowid)
                return s
            except sqlite3.IntegrityError as exc:
                if "suppliers.code" not in str(exc):
                    raise
        raise DuplicateRecordError("Could not create a unique supplier code, please try again.")

    def get(self, code: str) -> Supplier:
        row = self.conn.execute("SELECT * FROM suppliers WHERE code = ?", (code.strip().upper(),)).fetchone()
        if row is None:
            raise NotFoundError(f"Supplier {code} not found.")
        return self._from_row(row)

    def list_all(self) -> list[Supplier]:
        return [self._from_row(r) for r in
                self.conn.execute("SELECT * FROM suppliers ORDER BY CAST(substr(code, 3) AS INTEGER), code")]

    def with_iban(self, iban: str) -> list[Supplier]:
        if not iban:
            return []
        return [self._from_row(r) for r in self.conn.execute("SELECT * FROM suppliers WHERE iban = ?", (iban,))]

    def update_bank(self, code: str, iban: str, changed_on: date, shared_iban_reason: str = "") -> None:
        cur = self.conn.execute(
            "UPDATE suppliers SET iban = ?, bank_changed_on = ?, shared_iban_reason = ? WHERE code = ?",
            (iban, changed_on.isoformat(), shared_iban_reason, code.upper()))
        if cur.rowcount == 0:
            raise NotFoundError(f"Supplier {code} not found.")

    def set_shared_iban_reason(self, code: str, reason: str) -> None:
        self.conn.execute("UPDATE suppliers SET shared_iban_reason = ? WHERE code = ?", (reason, code.upper()))

    def add_bank_change(self, supplier_id: int, old: str, new: str, by: str, reason: str) -> None:
        self.conn.execute(
            "INSERT INTO supplier_bank_changes (supplier_id, old_iban, new_iban, changed_by, reason) VALUES (?, ?, ?, ?, ?)",
            (supplier_id, old, new, by, reason))

    def bank_changes(self, supplier_id: int) -> list[dict]:
        return [dict(r) for r in self.conn.execute(
            "SELECT old_iban, new_iban, changed_by, reason, changed_at FROM supplier_bank_changes "
            "WHERE supplier_id = ? ORDER BY id DESC", (supplier_id,))]
