"""Upgrading a database made by the first version keeps all data (never a silent reset)."""
import sqlite3
from pathlib import Path

from app.database.connection import Database
from app.database.migrations import CURRENT_VERSION
from app.models.user import SYSTEM_USER
from app.services import open_service
from app.config import Settings

V1 = Path(__file__).with_name("fixtures") / "schema_v1.sql"


def make_v1(path: Path) -> None:
    con = sqlite3.connect(path)
    con.executescript(V1.read_text())
    con.executescript("""
        INSERT INTO suppliers (code, name, email, iban) VALUES ('S-1', 'Old Co', 'o@example.com', 'TR330006100519786457841326');
        INSERT INTO purchase_orders (number, supplier_id, order_date) VALUES ('PO-1', 1, '2026-10-01');
        INSERT INTO po_lines (po_id, item_code, description, quantity, unit_price_kurus) VALUES (1, 'ITEM', '', 10, 1000);
        INSERT INTO goods_receipts (number, po_id, received_date) VALUES ('GR-1', 1, '2026-10-02');
        INSERT INTO receipt_lines (receipt_id, item_code, quantity) VALUES (1, 'ITEM', 10);
        INSERT INTO invoices (number, supplier_invoice_no, supplier_id, po_id, invoice_date, status)
               VALUES ('INV-1', 'A-1', 1, 1, '2026-10-03', 'PAID'),
                      ('INV-2', 'A-1', 1, 1, '2026-10-04', 'READY_TO_PAY');
        INSERT INTO invoice_lines (invoice_id, item_code, quantity, unit_price_kurus) VALUES (1, 'ITEM', 10, 1000), (2, 'ITEM', 10, 1000);
    """)
    con.commit()
    con.close()


def test_v1_database_is_upgraded_without_losing_data(tmp_path):
    path = tmp_path / "old.db"
    make_v1(path)
    db = Database(path)
    assert db.init_schema() is True                        # it says it upgraded
    assert db.conn.execute("PRAGMA user_version").fetchone()[0] == CURRENT_VERSION
    assert db.conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 2
    assert db.conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 1   # paid history kept
    db.close()

    svc = open_service(settings=Settings(db_path=path), channels=[])
    # the second invoice reuses the supplier's number A-1 -> flagged, not deleted
    assert svc.invoices.get("INV-1").status.value == "PAID"
    assert svc.invoices.get("INV-2").status.value == "ON_HOLD"
    svc.db.close()


def test_upgrade_twice_does_nothing(tmp_path):
    path = tmp_path / "old.db"
    make_v1(path)
    Database(path).init_schema()
    assert Database(path).init_schema() is False
