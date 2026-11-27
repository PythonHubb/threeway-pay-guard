"""Purchase orders and goods receipts."""
from __future__ import annotations

from datetime import date

from app.exceptions import NotFoundError
from app.models import DocumentLine, GoodsReceipt, Money, PricedLine, PurchaseOrder
from app.repositories.base import Repository


class PurchaseOrderRepository(Repository):
    def add(self, po: PurchaseOrder, supplier_id: int) -> PurchaseOrder:
        po.id = self._insert("INSERT INTO purchase_orders (number, supplier_id, order_date) VALUES (?, ?, ?)",
                             (po.number, supplier_id, po.doc_date.isoformat()), f"Purchase order {po.number}")
        self.conn.executemany(
            "INSERT INTO po_lines (po_id, item_code, description, quantity, unit_price_kurus) VALUES (?, ?, ?, ?, ?)",
            [(po.id, l.item_code, l.description, l.quantity, l.unit_price.kurus) for l in po.lines])
        return po

    def _build(self, row) -> PurchaseOrder:
        lines = [PricedLine(r["item_code"], r["quantity"], Money(r["unit_price_kurus"]), r["description"])
                 for r in self.conn.execute("SELECT * FROM po_lines WHERE po_id = ? ORDER BY id", (row["id"],))]
        return PurchaseOrder(row["number"], row["supplier_code"], date.fromisoformat(row["order_date"]), lines, row["id"])

    _SELECT = """SELECT po.*, s.code AS supplier_code FROM purchase_orders po
                 JOIN suppliers s ON s.id = po.supplier_id"""

    def get(self, number: str) -> PurchaseOrder:
        row = self.conn.execute(self._SELECT + " WHERE po.number = ?", (number.upper(),)).fetchone()
        if row is None:
            raise NotFoundError(f"Purchase order {number} not found.")
        return self._build(row)

    def list_all(self) -> list[PurchaseOrder]:
        return [self._build(r) for r in self.conn.execute(self._SELECT + " ORDER BY po.order_date DESC, po.id DESC")]

    def next_number(self) -> str:
        row = self.conn.execute(
            "SELECT MAX(CAST(substr(number, 4) AS INTEGER)) FROM purchase_orders WHERE number LIKE 'PO-%'").fetchone()
        return f"PO-{(row[0] or 100) + 1}"

    def set_line_quantity(self, po_id: int, item_code: str, quantity: int) -> None:
        """Only used by an authorised purchase-order amendment."""
        self.conn.execute("UPDATE po_lines SET quantity = ? WHERE po_id = ? AND item_code = ?",
                          (quantity, po_id, item_code))


class GoodsReceiptRepository(Repository):
    def add(self, gr: GoodsReceipt, po_id: int, created_by: str = "") -> GoodsReceipt:
        gr.id = self._insert("INSERT INTO goods_receipts (number, po_id, received_date, created_by) VALUES (?, ?, ?, ?)",
                             (gr.number, po_id, gr.doc_date.isoformat(), created_by), f"Goods receipt {gr.number}")
        self.conn.executemany("INSERT INTO receipt_lines (receipt_id, item_code, quantity) VALUES (?, ?, ?)",
                              [(gr.id, l.item_code, l.quantity) for l in gr.lines])
        return gr

    def for_po(self, po_number: str) -> list[GoodsReceipt]:
        rows = self.conn.execute(
            """SELECT gr.* FROM goods_receipts gr JOIN purchase_orders po ON po.id = gr.po_id
               WHERE po.number = ? ORDER BY gr.received_date, gr.id""", (po_number.upper(),)).fetchall()
        receipts = []
        for row in rows:
            lines = [DocumentLine(r["item_code"], r["quantity"]) for r in
                     self.conn.execute("SELECT * FROM receipt_lines WHERE receipt_id = ? ORDER BY id", (row["id"],))]
            receipts.append(GoodsReceipt(row["number"], po_number.upper(), date.fromisoformat(row["received_date"]),
                                         lines, row["id"]))
        return receipts

    def next_number(self) -> str:
        row = self.conn.execute(
            "SELECT MAX(CAST(substr(number, 4) AS INTEGER)) FROM goods_receipts WHERE number LIKE 'GR-%'").fetchone()
        return f"GR-{(row[0] or 500) + 1}"
