"""Invoices, their check history and their events."""
from __future__ import annotations

from datetime import date

from app.exceptions import NotFoundError
from app.models import Invoice, InvoiceStatus, Money, PricedLine
from app.repositories.base import Repository
from app.rules import MatchResult


class InvoiceRepository(Repository):
    _SELECT = """SELECT i.*, s.code AS supplier_code, po.number AS po_number FROM invoices i
                 JOIN suppliers s ON s.id = i.supplier_id
                 JOIN purchase_orders po ON po.id = i.po_id"""

    def _build(self, row) -> Invoice:
        lines = [PricedLine(r["item_code"], r["quantity"], Money(r["unit_price_kurus"]), r["description"])
                 for r in self.conn.execute("SELECT * FROM invoice_lines WHERE invoice_id = ? ORDER BY id", (row["id"],))]
        return Invoice(row["number"], row["supplier_invoice_no"], row["supplier_code"], row["po_number"],
                       date.fromisoformat(row["invoice_date"]), lines, InvoiceStatus(row["status"]), row["id"])

    def add(self, inv: Invoice, supplier_id: int, po_id: int, created_by: str = "") -> Invoice:
        inv.id = self._insert(
            """INSERT INTO invoices (number, supplier_invoice_no, supplier_id, po_id, invoice_date, status, created_by)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (inv.number, inv.supplier_invoice_no, supplier_id, po_id, inv.doc_date.isoformat(), inv.status.value,
             created_by),
            f"Invoice {inv.number}")
        self._write_lines(inv)
        return inv

    def _write_lines(self, inv: Invoice) -> None:
        self.conn.executemany(
            """INSERT INTO invoice_lines (invoice_id, item_code, description, quantity, unit_price_kurus)
               VALUES (?, ?, ?, ?, ?)""",
            [(inv.id, l.item_code, l.description, l.quantity, l.unit_price.kurus) for l in inv.lines])  # type: ignore[attr-defined]

    def get(self, number: str) -> Invoice:
        row = self.conn.execute(self._SELECT + " WHERE i.number = ?", (number.strip().upper(),)).fetchone()
        if row is None:
            raise NotFoundError(f"Invoice {number} not found.")
        return self._build(row)

    def list(self, status: str | None = None, search: str | None = None) -> list[Invoice]:
        sql, params = self._SELECT + " WHERE 1=1", []
        if status:
            sql += " AND i.status = ?"
            params.append(status)
        if search:
            sql += " AND (i.number LIKE ? OR s.name LIKE ? OR po.number LIKE ? OR i.supplier_invoice_no LIKE ?)"
            params += [f"%{search}%"] * 4
        sql += " ORDER BY i.invoice_date DESC, i.id DESC"
        return [self._build(r) for r in self.conn.execute(sql, params)]

    def for_po(self, po_number: str, exclude_number: str = "") -> list[Invoice]:
        rows = self.conn.execute(self._SELECT + " WHERE po.number = ? AND i.number != ? ORDER BY i.id",
                                 (po_number.upper(), exclude_number)).fetchall()
        return [self._build(r) for r in rows]

    def open_for_supplier(self, supplier_code: str) -> list[Invoice]:
        """Unpaid, not rejected invoices of a supplier (the ones a risk change can affect)."""
        rows = self.conn.execute(self._SELECT + " WHERE s.code = ? AND i.status NOT IN ('PAID', 'REJECTED')",
                                 (supplier_code,)).fetchall()
        return [self._build(r) for r in rows]

    def find_supplier_number(self, supplier_code: str, supplier_invoice_no: str) -> list[Invoice]:
        """Invoices of this supplier whose number is the same after normalising ('AP-1' == 'ap 1')."""
        wanted = Invoice.normalize_number(supplier_invoice_no)
        return [i for i in self.for_supplier(supplier_code, "") if Invoice.normalize_number(i.supplier_invoice_no) == wanted]

    def for_supplier(self, supplier_code: str, exclude_number: str) -> list[Invoice]:
        rows = self.conn.execute(self._SELECT + " WHERE s.code = ? AND i.number != ?",
                                 (supplier_code, exclude_number)).fetchall()
        return [self._build(r) for r in rows]

    def update(self, inv: Invoice) -> None:
        """Save status and lines (lines are replaced, inside the caller's transaction)."""
        self.conn.execute("UPDATE invoices SET status = ? WHERE id = ?", (inv.status.value, inv.id))
        self.conn.execute("DELETE FROM invoice_lines WHERE invoice_id = ?", (inv.id,))
        self._write_lines(inv)

    def next_number(self) -> str:
        row = self.conn.execute(
            "SELECT MAX(CAST(substr(number, 5) AS INTEGER)) FROM invoices WHERE number LIKE 'INV-%'").fetchone()
        return f"INV-{(row[0] or 3000) + 1}"

    # ------------------------------------------------------------ history
    def update_status(self, inv: Invoice) -> None:
        self.conn.execute("UPDATE invoices SET status = ? WHERE id = ?", (inv.status.value, inv.id))

    def save_match(self, inv: Invoice, result: MatchResult, triggered_by: str = "manual", checked_by: str = "") -> int:
        cur = self.conn.execute(
            """INSERT INTO match_results (invoice_id, decision, total_kurus, reason, next_step, triggered_by,
                                          checked_by, approved_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (inv.id, result.decision.value, inv.total.kurus, result.main_reason, result.next_step, triggered_by,
             checked_by, result.approved_by or ""))
        match_id = int(cur.lastrowid)
        self.conn.executemany(
            "INSERT INTO check_results (match_id, check_name, decision, reason, code, impact_kurus) VALUES (?, ?, ?, ?, ?, ?)",
            [(match_id, r.check_name, r.decision.value, r.reason, r.code, r.impact.kurus) for r in result.results])
        return match_id

    def match_history(self, invoice_id: int) -> list[dict]:
        matches = [dict(r) for r in self.conn.execute(
            "SELECT * FROM match_results WHERE invoice_id = ? ORDER BY id DESC", (invoice_id,))]
        for m in matches:
            m["checks"] = [dict(r) for r in self.conn.execute(
                "SELECT check_name, decision, reason, code, impact_kurus FROM check_results WHERE match_id = ? ORDER BY id",
            (m["id"],))]
        return matches

    def totals_by_status(self) -> dict[str, dict]:
        """{status: {"count": n, "total_kurus": sum}} computed in SQL (no double counting)."""
        rows = self.conn.execute(
            """SELECT i.status, COUNT(*) AS n,
                      COALESCE(SUM((SELECT SUM(quantity * unit_price_kurus) FROM invoice_lines l WHERE l.invoice_id = i.id)), 0) AS total
               FROM invoices i GROUP BY i.status""").fetchall()
        return {r["status"]: {"count": r["n"], "total_kurus": r["total"]} for r in rows}
