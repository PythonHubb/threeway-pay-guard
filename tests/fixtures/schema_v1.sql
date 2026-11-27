-- ThreeWay Pay Guard schema (SQLite).
-- Money is stored as INTEGER kuruş (1 TL = 100 kuruş) to avoid rounding errors.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS suppliers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    code            TEXT    NOT NULL UNIQUE,
    name            TEXT    NOT NULL CHECK (length(trim(name)) > 0),
    email           TEXT    NOT NULL DEFAULT '',
    iban            TEXT    NOT NULL DEFAULT '',
    bank_changed_on TEXT,                                   -- ISO date or NULL
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    number      TEXT    NOT NULL UNIQUE,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE RESTRICT,
    order_date  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS po_lines (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    po_id            INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
    item_code        TEXT    NOT NULL,
    description      TEXT    NOT NULL DEFAULT '',
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_kurus INTEGER NOT NULL CHECK (unit_price_kurus >= 0),
    UNIQUE (po_id, item_code)
);

CREATE TABLE IF NOT EXISTS goods_receipts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    number        TEXT    NOT NULL UNIQUE,
    po_id         INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE RESTRICT,
    received_date TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS receipt_lines (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    receipt_id INTEGER NOT NULL REFERENCES goods_receipts(id) ON DELETE CASCADE,
    item_code  TEXT    NOT NULL,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (receipt_id, item_code)
);

CREATE TABLE IF NOT EXISTS invoices (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    number              TEXT    NOT NULL UNIQUE,
    supplier_invoice_no TEXT    NOT NULL,
    supplier_id         INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE RESTRICT,
    po_id               INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE RESTRICT,
    invoice_date        TEXT    NOT NULL,
    status              TEXT    NOT NULL DEFAULT 'RECEIVED'
                        CHECK (status IN ('RECEIVED','READY_TO_PAY','NEEDS_APPROVAL','ON_HOLD','PAID')),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS invoice_lines (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id       INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    item_code        TEXT    NOT NULL,
    description      TEXT    NOT NULL DEFAULT '',
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_kurus INTEGER NOT NULL CHECK (unit_price_kurus >= 0),
    UNIQUE (invoice_id, item_code)
);

-- Every time an invoice is checked, the result is saved (history).
CREATE TABLE IF NOT EXISTS match_results (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id  INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    decision    TEXT    NOT NULL CHECK (decision IN ('PAY','ASK_MANAGER','HOLD')),
    total_kurus INTEGER NOT NULL,
    reason      TEXT    NOT NULL,
    next_step   TEXT    NOT NULL,
    checked_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS check_results (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id   INTEGER NOT NULL REFERENCES match_results(id) ON DELETE CASCADE,
    check_name TEXT    NOT NULL,
    decision   TEXT    NOT NULL CHECK (decision IN ('PAY','ASK_MANAGER','HOLD')),
    reason     TEXT    NOT NULL
);

-- Manager actions and payments, for the audit trail.
CREATE TABLE IF NOT EXISTS invoice_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    event      TEXT    NOT NULL,
    actor      TEXT    NOT NULL DEFAULT 'system',
    note       TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS alerts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    match_id   INTEGER NOT NULL REFERENCES match_results(id) ON DELETE CASCADE,
    level      TEXT    NOT NULL CHECK (level IN ('ASK_MANAGER','HOLD')),
    title      TEXT    NOT NULL,
    message    TEXT    NOT NULL,
    next_step  TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- One row per channel per alert: was it really delivered?
CREATE TABLE IF NOT EXISTS alert_deliveries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id     INTEGER NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    channel      TEXT    NOT NULL,
    status       TEXT    NOT NULL CHECK (status IN ('SENT','FAILED','NOT_CONFIGURED')),
    detail       TEXT    NOT NULL DEFAULT '',
    attempted_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_po_supplier        ON purchase_orders(supplier_id);
CREATE INDEX IF NOT EXISTS idx_receipts_po        ON goods_receipts(po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_po        ON invoices(po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_supplier  ON invoices(supplier_id, supplier_invoice_no);
CREATE INDEX IF NOT EXISTS idx_invoices_status    ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_matches_invoice    ON match_results(invoice_id);
CREATE INDEX IF NOT EXISTS idx_alerts_invoice     ON alerts(invoice_id);
