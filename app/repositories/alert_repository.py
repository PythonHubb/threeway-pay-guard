"""Alerts with a life cycle: one OPEN alert per risk, updated or resolved instead of duplicated."""
from __future__ import annotations

from dataclasses import dataclass

from app.repositories.base import Repository


@dataclass(frozen=True)
class AlertData:
    risk_key: str          # stable id of the risk, e.g. "invoice:12:PRICE"
    risk_type: str         # PRICE, QUANTITY, BANK_CHANGE, ...
    severity: str          # HIGH / MEDIUM / LOW
    level: str             # HOLD / ASK_MANAGER / INFO
    title: str
    message: str
    next_step: str
    impact_kurus: int = 0
    invoice_id: int | None = None
    supplier_id: int | None = None
    po_id: int | None = None
    match_id: int | None = None


class AlertRepository(Repository):
    def raise_or_update(self, a: AlertData) -> tuple[int, bool]:
        """Return (alert id, True if NEW). An existing OPEN alert for the same risk is only updated."""
        row = self.conn.execute("SELECT id FROM alerts WHERE risk_key = ? AND status = 'OPEN'", (a.risk_key,)).fetchone()
        if row:
            self.conn.execute(
                """UPDATE alerts SET message = ?, next_step = ?, impact_kurus = ?, level = ?, severity = ?, title = ?,
                   match_id = COALESCE(?, match_id), updated_at = datetime('now') WHERE id = ?""",
                (a.message, a.next_step, a.impact_kurus, a.level, a.severity, a.title, a.match_id, row["id"]))
            return int(row["id"]), False
        cur = self.conn.execute(
            """INSERT INTO alerts (risk_key, risk_type, severity, level, title, message, next_step, impact_kurus,
                                   invoice_id, supplier_id, po_id, match_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (a.risk_key, a.risk_type, a.severity, a.level, a.title, a.message, a.next_step, a.impact_kurus,
             a.invoice_id, a.supplier_id, a.po_id, a.match_id))
        return int(cur.lastrowid), True

    def open_keys(self, prefix: str) -> list[str]:
        return [r[0] for r in self.conn.execute(
            "SELECT risk_key FROM alerts WHERE status = 'OPEN' AND risk_key LIKE ?", (prefix + "%",))]

    def resolve(self, risk_key: str, resolution: str) -> bool:
        cur = self.conn.execute(
            """UPDATE alerts SET status = 'RESOLVED', resolution = ?, resolved_at = datetime('now'),
               updated_at = datetime('now') WHERE risk_key = ? AND status = 'OPEN'""", (resolution, risk_key))
        return cur.rowcount > 0

    def add_delivery(self, alert_id: int, channel: str, status: str, detail: str = "") -> int:
        cur = self.conn.execute("INSERT INTO alert_deliveries (alert_id, channel, status, detail) VALUES (?, ?, ?, ?)",
                                (alert_id, channel, status, detail[:500]))
        return int(cur.lastrowid)

    def update_delivery(self, delivery_id: int, status: str, detail: str) -> None:
        self.conn.execute("UPDATE alert_deliveries SET status = ?, detail = ?, attempted_at = datetime('now') WHERE id = ?",
                          (status, detail[:500], delivery_id))

    def list(self, invoice_number: str | None = None, status: str | None = None, limit: int = 200) -> list[dict]:
        sql = """SELECT a.*, i.number AS invoice_number, s.code AS supplier_code,
                        COALESCE(s.name, si.name) AS supplier_name, po.number AS po_number
                 FROM alerts a
                 LEFT JOIN invoices i ON i.id = a.invoice_id
                 LEFT JOIN suppliers si ON si.id = i.supplier_id
                 LEFT JOIN suppliers s ON s.id = a.supplier_id
                 LEFT JOIN purchase_orders po ON po.id = a.po_id
                 WHERE 1 = 1"""
        params: list = []
        if invoice_number:
            sql += " AND i.number = ?"
            params.append(invoice_number.upper())
        if status:
            sql += " AND a.status = ?"
            params.append(status)
        sql += " ORDER BY a.status = 'RESOLVED', a.updated_at DESC, a.id DESC LIMIT ?"
        params.append(limit)
        alerts = [dict(r) for r in self.conn.execute(sql, params)]
        for a in alerts:
            a["deliveries"] = [dict(r) for r in self.conn.execute(
                "SELECT channel, status, detail, attempted_at FROM alert_deliveries WHERE alert_id = ? ORDER BY id",
                (a["id"],))]
        return alerts

    def count_open(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM alerts WHERE status = 'OPEN'").fetchone()[0])
