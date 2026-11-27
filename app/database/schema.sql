-- ThreeWay Pay Guard schema, version 2 (SQLite).
-- Money is stored as INTEGER kuruş (1 TL = 100 kuruş) to avoid rounding errors.
-- Every statement uses IF NOT EXISTS, so running this file again never deletes data.

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------------ people
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT    NOT NULL UNIQUE,
    display_name    TEXT    NOT NULL,
    role            TEXT    NOT NULL CHECK (role IN ('STAFF','MANAGER')),
    password_hash   TEXT    NOT NULL,              -- salted hash (werkzeug scrypt/pbkdf2), never the password
    active          INTEGER NOT NULL DEFAULT 1,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT,                          -- after 5 wrong passwords: locked for 15 minutes
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- CLI logins (the web uses a signed session cookie instead). Only a hash of the token is stored.
CREATE TABLE IF NOT EXISTS cli_sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash TEXT    NOT NULL UNIQUE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS suppliers (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    code               TEXT    NOT NULL UNIQUE,      -- generated: S-1, S-2, ...
    name               TEXT    NOT NULL CHECK (length(trim(name)) > 0),
    email              TEXT    NOT NULL DEFAULT '',
    iban               TEXT    NOT NULL DEFAULT '',
    bank_changed_on    TEXT,                          -- ISO date of the last bank change, or NULL
    shared_iban_reason TEXT    NOT NULL DEFAULT '',   -- manager's documented exception for a shared IBAN
    created_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS supplier_bank_changes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    old_iban    TEXT    NOT NULL,
    new_iban    TEXT    NOT NULL,
    changed_by  TEXT    NOT NULL,
    reason      TEXT    NOT NULL DEFAULT '',
    changed_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- --------------------------------------------------------------- documents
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
    received_date TEXT    NOT NULL,
    created_by    TEXT    NOT NULL DEFAULT ''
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
                        CHECK (status IN ('RECEIVED','RECHECK','READY_TO_PAY','NEEDS_APPROVAL','ON_HOLD','REJECTED','PAID')),
    created_by          TEXT    NOT NULL DEFAULT '',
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

-- ------------------------------------------------------- checks & decisions
-- Every time an invoice is checked, the result is saved (history).
CREATE TABLE IF NOT EXISTS match_results (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id   INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    decision     TEXT    NOT NULL CHECK (decision IN ('PAY','ASK_MANAGER','HOLD')),
    total_kurus  INTEGER NOT NULL,
    reason       TEXT    NOT NULL,
    next_step    TEXT    NOT NULL,
    triggered_by TEXT    NOT NULL DEFAULT 'manual',   -- manual check, or what changed (automatic re-check)
    checked_by   TEXT    NOT NULL DEFAULT '',
    approved_by  TEXT    NOT NULL DEFAULT '',
    checked_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS check_results (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id     INTEGER NOT NULL REFERENCES match_results(id) ON DELETE CASCADE,
    check_name   TEXT    NOT NULL,
    decision     TEXT    NOT NULL CHECK (decision IN ('PAY','ASK_MANAGER','HOLD')),
    reason       TEXT    NOT NULL,
    code         TEXT    NOT NULL DEFAULT '',
    impact_kurus INTEGER NOT NULL DEFAULT 0
);

-- Manager decisions. Never updated except to mark them invalid (history is kept).
CREATE TABLE IF NOT EXISTS approvals (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id         INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    decision           TEXT    NOT NULL CHECK (decision IN ('APPROVED','REJECTED','REOPENED')),
    manager_id         INTEGER REFERENCES users(id),
    manager_name       TEXT    NOT NULL,
    reason             TEXT    NOT NULL,
    fingerprint        TEXT    NOT NULL DEFAULT '',   -- hash of the data the manager saw
    created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    invalidated_at     TEXT,
    invalidated_reason TEXT    NOT NULL DEFAULT ''
);

-- One payment per invoice (UNIQUE): two clicks at the same time cannot pay twice.
CREATE TABLE IF NOT EXISTS payments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id   INTEGER NOT NULL UNIQUE REFERENCES invoices(id) ON DELETE RESTRICT,
    amount_kurus INTEGER NOT NULL CHECK (amount_kurus >= 0),
    reference    TEXT    NOT NULL DEFAULT '',
    paid_by      TEXT    NOT NULL,
    paid_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ------------------------------------------------------------ audit history
-- Append-only: the app never updates or deletes rows here.
CREATE TABLE IF NOT EXISTS audit_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type   TEXT    NOT NULL,   -- invoice, supplier, purchase_order, receipt, alert, user, system
    entity_ref    TEXT    NOT NULL,   -- e.g. INV-3301, S-4, PO-118
    event         TEXT    NOT NULL,
    username      TEXT    NOT NULL DEFAULT 'system',
    role          TEXT    NOT NULL DEFAULT '',
    old_value     TEXT    NOT NULL DEFAULT '',
    new_value     TEXT    NOT NULL DEFAULT '',
    reason        TEXT    NOT NULL DEFAULT '',
    result_status TEXT    NOT NULL DEFAULT '',
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ------------------------------------------------------------------ alerts
-- One OPEN alert per risk (risk_key). Re-running a check updates it instead of creating a copy.
CREATE TABLE IF NOT EXISTS alerts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    risk_key     TEXT    NOT NULL,                  -- e.g. invoice:12:PRICE, supplier:4:BANK_CHANGE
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

-- One row per channel per alert: was it really delivered?
CREATE TABLE IF NOT EXISTS alert_deliveries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id     INTEGER NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    channel      TEXT    NOT NULL,
    status       TEXT    NOT NULL CHECK (status IN ('PENDING','SENT','FAILED','NOT_CONFIGURED')),
    detail       TEXT    NOT NULL DEFAULT '',
    attempted_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_po_supplier        ON purchase_orders(supplier_id);
CREATE INDEX IF NOT EXISTS idx_receipts_po        ON goods_receipts(po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_po        ON invoices(po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_supplier  ON invoices(supplier_id, supplier_invoice_no);
CREATE INDEX IF NOT EXISTS idx_invoices_status    ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_matches_invoice    ON match_results(invoice_id);
CREATE INDEX IF NOT EXISTS idx_approvals_invoice  ON approvals(invoice_id);
CREATE INDEX IF NOT EXISTS idx_alerts_invoice     ON alerts(invoice_id);
CREATE INDEX IF NOT EXISTS idx_alerts_status      ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_audit_entity       ON audit_log(entity_type, entity_ref);
CREATE INDEX IF NOT EXISTS idx_suppliers_iban     ON suppliers(iban);
CREATE UNIQUE INDEX IF NOT EXISTS ux_alerts_open_risk ON alerts(risk_key) WHERE status = 'OPEN';
