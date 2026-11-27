"""Safe database upgrades. Existing data is kept: nothing is deleted or merged.

The schema version is stored in SQLite's `PRAGMA user_version`:
    0 = empty file or a version-1 database (first release)
    2 = current schema (schema.sql)
"""
from __future__ import annotations

from app.database.connection import SCHEMA_FILE, Database

CURRENT_VERSION = 2

# Version 1 -> 2. Tables whose CHECK constraints changed are rebuilt (SQLite cannot ALTER a CHECK).
_V1_TO_V2 = """
ALTER TABLE suppliers ADD COLUMN shared_iban_reason TEXT NOT NULL DEFAULT '';
ALTER TABLE goods_receipts ADD COLUMN created_by TEXT NOT NULL DEFAULT '';
ALTER TABLE match_results ADD COLUMN triggered_by TEXT NOT NULL DEFAULT 'manual';
ALTER TABLE match_results ADD COLUMN checked_by TEXT NOT NULL DEFAULT '';
ALTER TABLE match_results ADD COLUMN approved_by TEXT NOT NULL DEFAULT '';
ALTER TABLE check_results ADD COLUMN code TEXT NOT NULL DEFAULT '';
ALTER TABLE check_results ADD COLUMN impact_kurus INTEGER NOT NULL DEFAULT 0;

CREATE TABLE invoices_v2 (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    number              TEXT    NOT NULL UNIQUE,
    supplier_invoice_no TEXT    NOT NULL,
    supplier_id         INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE RESTRICT,
    po_id               INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE RESTRICT,
    invoice_date        TEXT    NOT NULL,
    status              TEXT    NOT NULL DEFAULT 'RECEIVED'
                        CHECK (status IN ('RECEIVED','RECHECK','READY_TO_PAY','NEEDS_APPROVAL','ON_HOLD','REJECTED','PAID')),
    created_by          TEXT    NOT NULL DEFAULT '',
    created_at          TEXT    NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO invoices_v2 (id, number, supplier_invoice_no, supplier_id, po_id, invoice_date, status, created_at)
    SELECT id, number, supplier_invoice_no, supplier_id, po_id, invoice_date, status, created_at FROM invoices;
DROP TABLE invoices;
ALTER TABLE invoices_v2 RENAME TO invoices;

CREATE TABLE alerts_v2 (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    risk_key     TEXT    NOT NULL,
    risk_type    TEXT    NOT NULL,
    severity     TEXT    NOT NULL CHECK (severity IN ('HIGH','MEDIUM','LOW')),
    level        TEXT    NOT NULL CHECK (level IN ('ASK_MANAGER','HOLD','INFO')),
    title        TEXT    NOT NULL,
    message      TEXT    NOT NULL,
    next_step    TEXT    NOT NULL,
    impact_kurus INTEGER NOT NULL DEFAULT 0,
    invoice_id   INTEGER REFERENCES invoices(id) ON DELETE CASCADE,
    supplier_id  INTEGER REFERENCES suppliers(id) ON DELETE CASCADE,
    po_id        INTEGER REFERENCES purchase_orders(id) ON DELETE CASCADE,
    match_id     INTEGER REFERENCES match_results(id) ON DELETE SET NULL,
    status       TEXT    NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','RESOLVED')),
    resolution   TEXT    NOT NULL DEFAULT '',
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    resolved_at  TEXT
);
-- Old alerts are kept as history (RESOLVED). The re-check after the upgrade creates current ones.
INSERT INTO alerts_v2 (id, risk_key, risk_type, severity, level, title, message, next_step, invoice_id, match_id,
                       status, resolution, created_at, updated_at, resolved_at)
    SELECT id, 'legacy:' || id, 'LEGACY', CASE level WHEN 'HOLD' THEN 'HIGH' ELSE 'MEDIUM' END, level, title,
           message, next_step, invoice_id, match_id, 'RESOLVED', 'Kept as history during the version 2 upgrade',
           created_at, created_at, datetime('now')
    FROM alerts;
DROP TABLE alerts;
ALTER TABLE alerts_v2 RENAME TO alerts;

CREATE TABLE alert_deliveries_v2 (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id     INTEGER NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    channel      TEXT    NOT NULL,
    status       TEXT    NOT NULL CHECK (status IN ('PENDING','SENT','FAILED','NOT_CONFIGURED')),
    detail       TEXT    NOT NULL DEFAULT '',
    attempted_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO alert_deliveries_v2 SELECT id, alert_id, channel, status, detail, attempted_at FROM alert_deliveries;
DROP TABLE alert_deliveries;
ALTER TABLE alert_deliveries_v2 RENAME TO alert_deliveries;
"""

_V1_DATA = """
-- Old per-invoice events move into the general audit log.
INSERT INTO audit_log (entity_type, entity_ref, event, username, reason, created_at)
    SELECT 'invoice', i.number, e.event, e.actor, e.note, e.created_at
    FROM invoice_events e JOIN invoices i ON i.id = e.invoice_id ORDER BY e.id;
DROP TABLE invoice_events;

-- Invoices that were already paid get their payment record (history is never rewritten).
INSERT INTO payments (invoice_id, amount_kurus, reference, paid_by, paid_at)
    SELECT i.id,
           (SELECT COALESCE(SUM(quantity * unit_price_kurus), 0) FROM invoice_lines WHERE invoice_id = i.id),
           'recorded before version 2',
           COALESCE((SELECT username FROM audit_log WHERE entity_ref = i.number AND event = 'PAID' ORDER BY id DESC LIMIT 1), 'legacy'),
           COALESCE((SELECT created_at FROM audit_log WHERE entity_ref = i.number AND event = 'PAID' ORDER BY id DESC LIMIT 1), i.created_at)
    FROM invoices i WHERE i.status = 'PAID';

-- Old manager approvals had no fingerprint, so they cannot be trusted: approved invoices must be checked again.
UPDATE invoices SET status = 'RECHECK' WHERE status IN ('READY_TO_PAY', 'NEEDS_APPROVAL', 'ON_HOLD');

INSERT INTO audit_log (entity_type, entity_ref, event, reason)
    VALUES ('system', 'database', 'UPGRADED_TO_V2',
            'Schema upgraded; checked invoices marked RECHECK so the corrected rules run before any payment.');
"""


def schema_version(db: Database) -> int:
    return int(db.conn.execute("PRAGMA user_version").fetchone()[0])


def migrate(db: Database) -> bool:
    """Bring the database to the current version. Returns True if an old database was upgraded."""
    version = schema_version(db)
    if version >= CURRENT_VERSION:
        return False
    is_v1 = db.has_schema()  # tables exist but no version number -> first release
    db.conn.execute("PRAGMA foreign_keys = OFF")
    try:
        if is_v1:
            db.conn.executescript("BEGIN;" + _V1_TO_V2 + "COMMIT;")
        db.conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))  # creates every missing table/index
        if is_v1:
            db.conn.executescript("BEGIN;" + _V1_DATA + "COMMIT;")
        problems = db.conn.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            raise RuntimeError(f"Foreign key problems after upgrade: {problems[:3]}")
        db.conn.execute(f"PRAGMA user_version = {CURRENT_VERSION}")
        db.conn.commit()
    except Exception:
        db.conn.rollback()
        raise
    finally:
        db.conn.execute("PRAGMA foreign_keys = ON")
    return is_v1
