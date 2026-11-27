# Database design

**Engine: SQLite** (`data/threeway.db`, schema in `app/database/schema.sql`, version 2).

**Workload detail that explains the choice:** one or two accountants use the app on one office computer and enter a few hundred invoices a month. What matters is that a decision, the new invoice status, the audit entry and the alert are saved **together or not at all** (ACID transactions), and that the data survives restarts. SQLite does this in one file with no server. Payments use `BEGIN IMMEDIATE` (a write lock), so two payment requests for the same invoice can't both succeed. Many users writing at the same time all day would be a reason for PostgreSQL. That is not this workload.

## ER diagram (17 tables)

```mermaid
erDiagram
    users ||--o{ cli_sessions : "logged in as"
    suppliers ||--o{ supplier_bank_changes : "IBAN history"
    suppliers ||--o{ purchase_orders : "receives"
    suppliers ||--o{ invoices : "sends"
    purchase_orders ||--|{ po_lines : "has"
    purchase_orders ||--o{ goods_receipts : "delivered by"
    goods_receipts ||--|{ receipt_lines : "has"
    purchase_orders ||--o{ invoices : "billed by"
    invoices ||--|{ invoice_lines : "has"
    invoices ||--o{ match_results : "checked in"
    match_results ||--|{ check_results : "has 6"
    invoices ||--o{ approvals : "manager decisions"
    invoices ||--o| payments : "paid once"
    invoices ||--o{ alerts : "raises"
    suppliers ||--o{ alerts : "raises"
    purchase_orders ||--o{ alerts : "raises"
    alerts ||--o{ alert_deliveries : "sent via"

    users { int id PK
        text username UK
        text password_hash
        text role "STAFF or MANAGER"
        int failed_attempts
        text locked_until }
    suppliers { int id PK
        text code UK "S-n, automatic"
        text name
        text email
        text iban
        text bank_changed_on
        text shared_iban_reason }
    invoices { int id PK
        text number UK
        text supplier_invoice_no
        int supplier_id FK
        int po_id FK
        text status "7 states"
        text created_by }
    approvals { int id PK
        int invoice_id FK
        text decision "APPROVED / REJECTED / REOPENED"
        text manager_name
        text reason
        text fingerprint
        text invalidated_at }
    payments { int id PK
        int invoice_id FK "UNIQUE"
        int amount_kurus
        text reference
        text paid_by }
    alerts { int id PK
        text risk_key "one OPEN alert per key"
        text risk_type
        text severity
        text level
        int impact_kurus
        text status "OPEN / RESOLVED" }
```

`audit_log` is not linked by foreign key on purpose: it stores `entity_type` + `entity_ref` (e.g. `invoice`, `INV-3301`) so the history stays even if a record is renamed, and it is **append-only** (the app never updates or deletes it).

## Tables

| Table | Purpose | Key constraints |
|-------|---------|-----------------|
| `users` | login accounts | `username` UNIQUE, `role` CHECK, password **hash** only |
| `cli_sessions` | CLI logins (8 hours) | only a SHA-256 **hash** of the token is stored |
| `suppliers` | who we buy from | `code` UNIQUE (S-n, never reused) |
| `supplier_bank_changes` | old IBAN, new IBAN, who, why, when | FK → suppliers |
| `purchase_orders`, `po_lines` | what we ordered | `quantity > 0`, price ≥ 0, one line per item |
| `goods_receipts`, `receipt_lines` | what arrived | `quantity > 0`, `created_by` |
| `invoices`, `invoice_lines` | what we are billed | `status` CHECK (7 states), `created_by` |
| `match_results`, `check_results` | every check, with each rule's code, reason and money at risk | `triggered_by` (manual or what changed), `checked_by`, `approved_by` |
| `approvals` | manager decisions with reason and data fingerprint | invalidated with a reason when data changes |
| `payments` | payment record | `invoice_id` **UNIQUE**: an invoice can't be paid twice |
| `audit_log` | who did what, old → new value, reason, resulting status | append-only |
| `alerts` | one alert per risk | partial unique index: **one OPEN alert per `risk_key`** |
| `alert_deliveries` | delivery per channel | `PENDING` / `SENT` / `FAILED` / `NOT_CONFIGURED` |

Money is stored as **INTEGER kuruş** (1 TL = 100 kuruş) so there are no rounding errors.

## Following a link between records (W11 requirement)

`python main.py invoice show INV-3301` follows `invoices.po_id → purchase_orders`, `invoices.supplier_id → suppliers`, and `goods_receipts.po_id` back to the same order, and prints each link.

## Migration from version 1

`app/database/migrations.py` reads `PRAGMA user_version`:

1. **v0/v1 → v2:** adds the new tables and columns; rebuilds `invoices` and `alerts` (SQLite can't change a CHECK constraint in place) by copying every row.
2. Old `invoice_events` are copied into `audit_log`, then the old table is dropped.
3. Every `PAID` invoice gets a `payments` row (amount = invoice total) so paid history is kept.
4. Checked, unpaid invoices are set to `RECHECK`, then checked again with the new rules.
5. Duplicate suppliers (same normalised name, email or IBAN) get an alert. **Nothing is merged or deleted.**
6. Old alerts are kept as `RESOLVED` with a `legacy:` key.

Tested by `tests/test_migration.py` with the real v1 schema (`tests/fixtures/schema_v1.sql`).

## Seed and reset (kept separate)

- `python main.py init-db` → creates the schema, or upgrades an old one. **Never deletes data.**
- `python main.py init-db --seed` → only on an empty database; refuses if data exists.
- `python main.py init-db --reset --seed` → the only command that deletes the file, and it says so.
