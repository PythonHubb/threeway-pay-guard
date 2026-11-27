# 👨‍💻 Mohamed A Khalifa Omar

- **Student ID:** 2509115214
- **GitHub:** [mohamedelmismary](https://github.com/mohamedelmismary)
- **Project:** [ThreeWay Pay Guard README](../README.md)

> ℹ️ One team member pushed the whole project to GitHub at once, so the commit history does not show who wrote what. **This file is the record of the code I wrote.**

---

## 📋 My files

| Part | File | What it does |
|------|------|--------------|
| Models | [`app/exceptions.py`](../app/exceptions.py) | the expected error types |
| Models | [`app/validators.py`](../app/validators.py) | turns user text into safe, typed values (IBAN checksum, reasons, dates) |
| Database | [`app/database/schema.sql`](../app/database/schema.sql) | all 17 tables, constraints and indexes |
| Rules | [`app/rules/__init__.py`](../app/rules/__init__.py) | exports the rule classes and the engine |
| Repositories | [`app/repositories/order_repository.py`](../app/repositories/order_repository.py) | purchase orders and goods receipts ↔ database |
| Repositories | [`app/repositories/approval_repository.py`](../app/repositories/approval_repository.py) | manager decisions and payment records |
| Notifications | [`app/notifications/email_channel.py`](../app/notifications/email_channel.py) | sends alerts by email (SMTP + STARTTLS) |
| Notifications | [`.env.example`](../.env.example) | settings template with empty values |
| Services | [`app/services/auth_service.py`](../app/services/auth_service.py) | login, password hashing, lock-out, accounts, CLI sessions |
| CLI | [`app/cli/main.py`](../app/cli/main.py) | all argparse commands |
| CLI | [`app/cli/__init__.py`](../app/cli/__init__.py) | empty file that makes `cli` a package |
| CLI | [`main.py`](../main.py) | CLI entry point |
| Web UI | [`frontend/src/pages/Login.jsx`](../frontend/src/pages/Login.jsx) | first start, log in, create an account |
| Web UI | [`frontend/src/pages/Users.jsx`](../frontend/src/pages/Users.jsx) | manager: approve accounts, roles, reset password |
| Web UI | [`frontend/src/pages/Account.jsx`](../frontend/src/pages/Account.jsx) | change my own password |
| Web UI | [`frontend/src/pages/Settings.jsx`](../frontend/src/pages/Settings.jsx) | manager: connect Telegram and email |
| Tests | [`tests/test_cli.py`](../tests/test_cli.py) | the argparse CLI, run in-process |
| Tests | [`tests/test_auth.py`](../tests/test_auth.py) | passwords, lock-out, roles, CLI sessions |
| Tests | [`tests/test_migration.py`](../tests/test_migration.py) | version-1 database is upgraded without losing data |
| Tests | [`tests/fixtures/schema_v1.sql`](../tests/fixtures/schema_v1.sql) | the old version-1 schema for the upgrade test |
| Docs | [`docs/database.md`](../docs/database.md) | ER diagram, tables, migration |
| Docs | [`docs/features.md`](../docs/features.md) | the in-app notification setup |
| Docs | [`contributions/MOHAMED_A_KHALIFA_OMAR_2509115214_mohamedelmismary.md`](MOHAMED_A_KHALIFA_OMAR_2509115214_mohamedelmismary.md) | this file: the record of what I wrote |

---

## 🔍 What I wrote, file by file

### ⚠️ `app/exceptions.py`

- [`PayGuardError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L4-L5) · lines 4–5: the base class
- [`ValidationError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L8-L9) · 8–9, [`NotFoundError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L12-L13) · 12–13, [`DuplicateRecordError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L16-L17) · 16–17, [`InvalidStateError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L20-L21) · 20–21
- [`AuthenticationError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L24-L25) · 24–25, [`PermissionDeniedError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L28-L29) · 28–29, [`NotificationError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L32-L33) · 32–33

**How it works:** all expected errors inherit `PayGuardError`. So the CLI can catch one class and print a short `Error: ...` message with exit code 1, and the Flask app can map each subclass to an HTTP code: 401 for `AuthenticationError`, 403 for `PermissionDeniedError`, 404 for `NotFoundError`, 409 for `DuplicateRecordError` / `InvalidStateError`, 400 for the rest. The user never sees a traceback for an expected problem.

**Used by:** almost every module: models, validators, repositories, services, `cli/main.py` (`main()`), `web/__init__.py` (`expected_error()`), `run_web.py`.

**Tests:** `test_web.py`: `test_api_needs_login` (401), `test_staff_gets_403_on_approve_even_through_api` (403), `test_unknown_invoice_is_404_and_frontend_served` (404), `test_pay_twice` (409). `test_cli.py`: `test_commands_need_login`.

### 🧹 `app/validators.py`

- [`code()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L20-L25) · 20–25, [`text()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L28-L34) · 28–34, [`positive_int()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L37-L46) · 37–46, [`iso_date()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L49-L55) · 49–55
- [`normalize_iban()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L58-L60) · 58–60, [`_iban_mod97()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L63-L66) · 63–66, [`iban()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L69-L80) · 69–80, [`iban_with_checksum()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L83-L86) · 83–86
- [`reason()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L89-L96) · 89–96, [`email()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L99-L103) · 99–103
- [`priced_line()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L106-L111) · 106–111 (`"BOX-A:100:50.00"`) and [`receipt_line()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/validators.py#L114-L119) · 114–119 (`"BOX-A:100"`)

**How it works:** every value from the CLI or a web form goes through one of these functions before it reaches a service. They raise a `ValidationError` with a clear message (for example *"Use YYYY-MM-DD, e.g. 2026-12-01"*). `iban()` checks the format, the official length per country (table at lines 13–15) and the ISO 13616 **mod-97 checksum**, so a typo in a bank account is caught. `reason()` requires 5 to 300 characters, because every financial change needs a reason in the audit log. `positive_int()` has an upper limit of 1,000,000, so a huge number can't crash a request.

**Used by:** `PayGuardService`, `AuthService`, `NotificationSettingsService`, `cli/main.py`, `web/api.py` and `seed.py` (`iban_with_checksum()` makes valid fictional IBANs).

**Tests:** `test_models.py`: `test_iban_checksum`, `test_generated_demo_ibans_are_valid`, `test_quantity_has_an_upper_limit`, `test_reason_must_be_meaningful`. `test_services.py`: `test_invalid_iban_is_refused`, `test_bank_change_needs_reason_and_valid_iban`.

### 🗄️ `app/database/schema.sql`

| Group | Tables (lines) |
|-------|----------------|
| People | [`users`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L8-L18) 8–18 · [`cli_sessions`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L21-L27) 21–27 · [`suppliers`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L29-L38) 29–38 · [`supplier_bank_changes`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L40-L48) 40–48 |
| Documents | [`purchase_orders`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L51-L56) 51–56 · [`po_lines`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L58-L66) 58–66 · [`goods_receipts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L68-L74) 68–74 · [`receipt_lines`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L76-L82) 76–82 · [`invoices`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L84-L95) 84–95 · [`invoice_lines`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L97-L105) 97–105 |
| Decisions | [`match_results`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L109-L120) 109–120 · [`check_results`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L122-L130) 122–130 · [`approvals`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L133-L144) 133–144 · [`payments`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L147-L154) 147–154 |
| History & alerts | [`audit_log`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L158-L170) 158–170 · [`alerts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L174-L193) 174–193 · [`alert_deliveries`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L196-L203) 196–203 |
| Indexes | [12 indexes](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/schema.sql#L205-L216) 205–216, including the unique `ux_alerts_open_risk` |

**How it works:** money is stored as `INTEGER` kuruş. Every table has `CHECK` rules (for example `quantity > 0` and a fixed list of statuses), `UNIQUE` keys and foreign keys (`ON DELETE RESTRICT` for documents, so an order with invoices can't be deleted). `payments.invoice_id` is `UNIQUE`, so one invoice can never have two payments. `ux_alerts_open_risk` is a partial unique index (`WHERE status = 'OPEN'`): only one open alert per risk. Every statement uses `IF NOT EXISTS`, so running the file again never deletes data.

**Used by:** `migrations.migrate()` runs it on every start (`Database.init_schema()`). All repositories query these tables.

**Tests:** every test runs on this schema (the `db_path` fixture). `test_services.py`: `test_payment_is_recorded_once`, `test_repeated_check_does_not_duplicate_alerts`. `test_migration.py` upgrades into it.

### 📦 `app/rules/__init__.py`

Lines 1–6. It re-exports the 6 rule classes, `CheckResult`, `MatchCheck`, `MatchContext`, `default_checks`, `MatchEngine` and `MatchResult`, so other code can write `from app.rules import MatchEngine, default_checks`.

### 📦 `app/repositories/order_repository.py`

- [`PurchaseOrderRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L11-L45) · lines 11–45: [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L12-L18) 12–18, [`_build()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L20-L23) 20–23, [`get()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L28-L32) 28–32, [`list_all()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L34-L35) 34–35, [`next_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L37-L40) 37–40, [`set_line_quantity()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L42-L45) 42–45
- [`GoodsReceiptRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L48-L71) · lines 48–71: [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L49-L54) 49–54, [`for_po()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L56-L66) 56–66, [`next_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/order_repository.py#L68-L71) 68–71

**How it works:** `add()` saves the header row and all lines with `executemany`, inside the caller's transaction, so an order is never half saved. `_build()` reads a row and its lines back into a `PurchaseOrder` object with `Money` prices. `next_number()` gives the next free `PO-…` / `GR-…` number. `set_line_quantity()` is only used by the authorised, manager-only order amendment.

**Used by:** `PayGuardService` (`create_purchase_order()`, `po_summary()`, `amend_purchase_order()`, `add_receipt()`, `build_context()`) and `api.list_pos()`.

**Tests:** `test_services.py`: `test_po_amendment_is_the_authorised_way`, `test_over_delivery_is_recorded_flagged_and_order_unchanged`, `test_receipt_item_must_be_on_the_order`, `test_new_receipt_rechecks_waiting_invoices`. `test_web.py`: `test_po_summary_and_receipt_warning`.

### ✅ `app/repositories/approval_repository.py`

- [`ApprovalRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L8-L40) · lines 8–40
- [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L9-L14) · 9–14, [`valid_approval()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L16-L20) · 16–20, [`invalidate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L22-L25) · 22–25, [`history()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L27-L30) · 27–30
- [`add_payment()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L33-L36) · 33–36, [`payment()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/approval_repository.py#L38-L40) · 38–40

**How it works:** a manager decision is saved with the manager's id and name, the reason and a **fingerprint** (a hash of the data the manager saw). `valid_approval()` returns the newest approval that was not cancelled. Approvals are never deleted: `invalidate()` only sets `invalidated_at` and a reason, so the history stays. `add_payment()` relies on `UNIQUE(invoice_id)` in the schema, so a second payment for the same invoice is impossible.

**Used by:** `PayGuardService` (`_decide()`, `match_invoice()`, `approve()`, `reject()`, `reopen()`, `pay()`, `invoice_details()`).

**Tests:** `test_services.py`: `test_approval_needs_a_reason_and_records_the_manager`, `test_approval_survives_a_repeated_check`, `test_price_change_invalidates_approval`, `test_payment_is_recorded_once`.

### 📧 `app/notifications/email_channel.py`

- [`EmailChannel(NotificationChannel)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L11-L33) · lines 11–33
- [`__init__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L14-L18) · 14–18, [`is_configured()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L20-L21) · 20–21, [`_send()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L23-L33) · 23–33

**How it works:** `_send()` builds an `EmailMessage` with the subject `[ThreeWay Pay Guard] <title>`, connects with `smtplib`, starts TLS (`starttls` with a default SSL context), logs in and sends. It works with Gmail and an App Password. The password is kept in a private attribute and is never shown. The timeout is 3 seconds. Errors are not caught here: the parent's `deliver()` turns them into `FAILED`.

**Used by:** `channels_from_settings()` and `NotificationSettingsService.send_email_test()`.

**Tests:** `test_notification_settings.py`: `test_email_settings_save_keep_password_and_send_test` (with `FakeSMTP`). `test_services.py`: `test_no_channel_configured_never_claims_sent`, `test_notification_timeouts_are_short`.

### 🔑 `.env.example`

A settings template with **empty** values: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_HOST` (`smtp.gmail.com`), `SMTP_PORT` (`587`), `SMTP_USER`, `SMTP_PASSWORD`, `ALERT_EMAIL_TO`, and the optional `TWPG_DB` and `FLASK_SECRET_KEY`. You copy it to `.env`. It has no real secrets.

### 🔐 `app/services/auth_service.py`

- [constants and helpers](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L16-L27) · lines 16–27: `MAX_FAILED_LOGINS = 5`, `LOCK_MINUTES = 15`, `CLI_SESSION_HOURS = 8`, `_DUMMY_HASH`, `_now()`, `_token_hash()`
- [`AuthService`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L30-L203) · lines 30–203
- [`check_password_rules()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L39-L43) · 39–43, [`create_user()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L45-L59) · 45–59, [`_check_new_account()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L62-L67) · 62–67
- [`needs_setup()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L69-L71) · 69–71, [`create_first_manager()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L73-L82) · 73–82, [`register()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L84-L92) · 84–92
- [`list_accounts()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L94-L96) · 94–96, [`approve_account()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L98-L106) · 98–106, [`set_role()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L108-L117) · 108–117, [`deactivate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L119-L129) · 119–129
- [`change_own_password()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L131-L141) · 131–141, [`reset_password()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L143-L152) · 143–152, [`change_password()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L181-L188) · 181–188
- [`authenticate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L154-L179) · lines 154–179
- [`start_cli_session()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L191-L196) · 191–196, [`user_for_cli_token()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L198-L199) · 198–199, [`end_cli_session()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L201-L203) · 201–203

**How it works:** passwords are saved only as a salted hash (werkzeug `generate_password_hash`, scrypt). `authenticate()` gives the **same** message for an unknown user and a wrong password, and even checks a dummy hash for unknown users, so the time is the same and usernames can't be guessed. After 5 wrong passwords the account is locked for 15 minutes; when the lock ends, the person gets 5 fresh tries. "Not active" is only told **after** the right password, so it tells a stranger nothing. `create_first_manager()` runs in a `BEGIN IMMEDIATE` transaction, so two people can't both become the first manager. `register()` makes an **inactive** staff account, so signing up alone gives no access. The last active manager can't be turned off or made staff. CLI logins get a random token; only its SHA-256 hash is in the database.

**Used by:** `cli/main.py` (login, logout, `user` commands, `current_user()`), the account routes in `web/api.py`, `web/__init__.py` (finds the logged-in user each request) and `seed.seed_users()`.

**Tests:** all of `test_auth.py`; `test_web.py`: `test_first_start_creates_manager_once`, `test_sign_up_waits_for_manager_approval`, `test_change_own_password`, `test_last_manager_cannot_be_removed_and_reset_password`; `test_cli.py`: `test_cli_account_approval`.

### ⌨️ `app/cli/main.py`

- [`build_parser()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L32-L154) · lines 32–154: all commands and sub-commands
- [`_session_file()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L158-L159) · 158–159, [`_password()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L162-L164) · 162–164, [`current_user()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L167-L173) · 167–173
- [`cmd_init_db()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L176-L210) · lines 176–210
- [`print_outcome()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L213-L230) · 213–230 and [`cmd_invoice_show()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L233-L269) · 233–269
- [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L272-L458) · lines 272–458: runs the chosen command
- [`main()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/main.py#L461-L471) · lines 461–471

**How it works:** `build_parser()` uses `argparse` sub-parsers: `init-db`, `login`, `logout`, `whoami`, `user`, `supplier`, `po`, `receipt`, `invoice`, `alerts`, `audit`, `report`, `notify-test`. Required options like `--reason` are enforced by argparse (exit code 2). Every command except `init-db`, `login`, `logout` and the very first `user add` needs a login: `current_user()` reads the token from `data/.cli_session`. Passwords are typed with `getpass` (invisible); for scripts and tests they can come from `TWPG_PASSWORD` / `TWPG_NEW_PASSWORD`. `run()` calls the **same** `PayGuardService` as the web app. `main()` turns a `PayGuardError` into `Error: ...` with exit code 1 and Ctrl+C into exit code 130. `init-db --seed` refuses to seed a database that already has data.

**Used by:** `main.py`.

**Tests:** all of `test_cli.py`.

### 📦 `app/cli/__init__.py`

An empty file. It only makes `app/cli` a Python package.

### ▶️ `main.py`

Lines 1–7. It imports `main()` from `app/cli/main.py` and exits with its return code (`sys.exit(main())`), so `python main.py ...` runs the CLI.

### 🔑 `frontend/src/pages/Login.jsx`

- [`RULES`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Login.jsx#L5) · line 5: the password rule text
- [`Login()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Login.jsx#L8-L68) · lines 8–68, with [`submit`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Login.jsx#L22-L40) at 22–40

**API routes:** `GET /api/setup-status`, `POST /api/setup`, `POST /api/login`, `POST /api/register`.

**What the user can do:** three screens in one. If there are no accounts yet, **"Welcome! Create the manager account"** (placeholders *e.g. Yiğit Bekir Kaya* and *e.g. ybkaya*). Otherwise **Log in**, with a link to **Create an account** (the account then waits for a manager). The page checks that the two passwords are the same before it sends anything, and shows the server's error text (for example a weak password). After login it stores the new CSRF token.

### 👥 `frontend/src/pages/Users.jsx`

- [`LABEL`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Users.jsx#L5) · line 5
- [`Users()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Users.jsx#L8-L67) · lines 8–67, with [`act`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Users.jsx#L12-L15) at 12–15, [the waiting table](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Users.jsx#L32-L44) at 32–44 and [the active accounts table](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Users.jsx#L46-L64) at 46–64

**API routes:** `GET /api/users`, `POST /api/users/<username>/approve`, `/role`, `/reset-password`, `/deactivate`.

**What the user can do (manager only):** approve a waiting account as **Finance staff** or **Manager**; change a role; **Reset password** (the temporary password is shown once, with *"Done, hide it"*); **Turn off** an account. The manager can't reset or turn off their own row. Locked accounts show *"locked 15 min"*.

### 🙋 `frontend/src/pages/Account.jsx`

[`Account()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Account.jsx#L4-L29) · lines 4–29, with [`submit`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Account.jsx#L7-L16) at 7–16.

**API routes:** `POST /api/me/password`.

**What the user can do:** change their own password. The current password is required, and the new one must be typed twice.

### ⚙️ `frontend/src/pages/Settings.jsx`

- [`Settings()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L9-L29) · lines 9–29
- [`TelegramCard()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L32-L88) · lines 32–88: the 3 steps
- [`Ready`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L90) · line 90, [`bot`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L92) · line 92, [`Step()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L94-L101) · lines 94–101
- [`TokenForm()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L103-L129) · lines 103–129
- [`ConnectFlow()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L131-L210) · lines 131–210, with the [2-second polling](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L148-L169) at 148–169
- [`CopyField()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L212-L227) · 212–227, [`TestButton()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L229-L250) · 229–250
- [`EmailCard()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Settings.jsx#L253-L297) · lines 253–297

**API routes:** `GET /api/settings/notifications`, `GET .../telegram/details`, `POST .../telegram/token`, `.../telegram/connect`, `.../telegram/poll`, `.../telegram/test`, `.../email`, `.../email/test`.

**What the user can do (manager only):** paste a bot token (**Check and save**), connect a private chat or a group with a one-time link (**Open in Telegram**, **Add to a group** or copy the link) and see a countdown, then **Send test message**. For email: click **Gmail** to fill in the server and port, type the account, App Password and receiver, **Save email settings** and **Send test email**. The status of Telegram is loaded in a separate request, so the page opens at once even without internet. The password field is empty after saving and shows *"saved. Leave empty to keep it"*.

### 🧪 `tests/test_cli.py`

Fixture: [`cli`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L11-L34) · lines 11–34. It creates a temporary database, seeds it, creates a manager and a staff user with their own passwords, and returns a `run(...)` function that calls `main()` in-process.

| Test | Lines | Checks |
|------|-------|--------|
| [`test_seed_creates_no_shared_accounts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L37-L42) | 37–42 | seeding makes no accounts |
| [`test_demo_users_get_different_passwords`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L45-L48) | 45–48 | `--demo-users` |
| [`test_commands_need_login`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L51-L53) | 51–53 | login required |
| [`test_login_whoami_logout`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L56-L60) | 56–60 | session flow |
| [`test_wrong_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L63-L66) | 63–66 | wrong password |
| [`test_check_and_price_change_flow`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L69-L77) | 69–77 | INV-3301: PAY, then HOLD at 53.50 |
| [`test_price_change_without_reason_is_refused_by_argparse`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L80-L84) | 80–84 | `--reason` required (exit 2) |
| [`test_staff_cannot_approve_manager_can`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L87-L93) | 87–93 | roles |
| [`test_over_delivery_warning_in_cli`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L96-L99) | 96–99 | over-delivery |
| [`test_supplier_add_gets_code_and_duplicate_blocked`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L102-L107) | 102–107 | supplier codes |
| [`test_pay_and_double_pay`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L110-L114) | 110–114 | pay once |
| [`test_report_json_and_alerts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L117-L122) | 117–122 | report + alerts |
| [`test_notify_test_without_settings_does_not_claim_sent`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L125-L128) | 125–128 | honest delivery status |
| [`test_cli_account_approval`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_cli.py#L131-L142) | 131–142 | `user approve` |

### 🧪 `tests/test_auth.py`

| Test | Lines | Checks |
|------|-------|--------|
| [`test_password_is_hashed_never_stored_plain`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L9-L11) | 9–11 | hash only |
| [`test_login_ok_and_wrong_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L14-L19) | 14–19 | login |
| [`test_same_message_for_unknown_user_and_wrong_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L22-L28) | 22–28 | no username guessing |
| [`test_account_locks_after_repeated_failures`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L31-L36) | 31–36 | lock after 5 |
| [`test_five_fresh_tries_after_the_lock_ends`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L39-L53) | 39–53 | lock end |
| [`test_weak_password_is_refused`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L56-L58) | 56–58 | password rule |
| [`test_only_manager_creates_users`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L61-L63) | 61–63 | roles |
| [`test_first_user_needs_no_login_but_second_does`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L66-L68) | 66–68 | bootstrap |
| [`test_cli_session_token`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L71-L78) | 71–78 | CLI session |
| [`test_each_demo_user_gets_own_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L81-L88) | 81–88 | demo accounts |
| [`test_turned_off_account_cannot_log_in`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_auth.py#L91-L96) | 91–96 | turned-off account |

### 🧪 `tests/test_migration.py`

- [`make_v1()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_migration.py#L14-L29) · lines 14–29: builds a real version-1 database from `fixtures/schema_v1.sql` with a paid and an unpaid invoice that share a supplier number
- [`test_v1_database_is_upgraded_without_losing_data`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_migration.py#L32-L46) · lines 32–46: the version becomes 2, both invoices are still there, the paid one gets a payment row, and the duplicate is flagged ON_HOLD, not deleted
- [`test_upgrade_twice_does_nothing`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_migration.py#L49-L53) · lines 49–53

### 🗂️ `tests/fixtures/schema_v1.sql`

The schema of the first version of the app, kept as test data so the upgrade test runs on a real old database. It is SQL data, not app code.

### 📚 Docs

- **`docs/database.md`:** the ER diagram (17 tables), every table, how to follow a link between records, the migration from version 1, and why seed and reset are separate.
- **`docs/features.md`:** the in-app notification setup (Settings → Notifications): how it works and how secrets are kept safe.
- **This contribution file:** the record of which files I wrote and how they work.

---

## 🧠 OOP in my files

| Concept | Where |
|---------|-------|
| **Inheritance (exception hierarchy)** | 7 error classes extend `PayGuardError(Exception)` ([exceptions.py:4](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/exceptions.py#L4-L33)) |
| **Inheritance + polymorphism** | `EmailChannel(NotificationChannel)` overrides `is_configured()` and `_send()` ([email_channel.py:11](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L11-L33)); `PurchaseOrderRepository`, `GoodsReceiptRepository` and `ApprovalRepository` extend `Repository` |
| **Encapsulation** | the private `_password`, `_user`, `_host` in `EmailChannel` ([email_channel.py:15](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/email_channel.py#L15-L18)); `AuthService` is the only class that reads password hashes (`login_row()`) |
| **Composition** | `AuthService` has a `UserRepository` and an `AuditRepository` ([auth_service.py:33](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L33-L36)) |
| **Enums** | `Role(args.role.upper())` and `Role` checks in `AuthService` (`create_first_manager()` always uses `Role.MANAGER`, `register()` always `Role.STAFF`) |
| **Static method** | `AuthService.check_password_rules()` ([auth_service.py:38](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/auth_service.py#L38-L43)) |

---

## 🎤 What I can explain in the defense

- How login is protected: scrypt hashes, the same message and the same time for an unknown user, lock-out after 5 tries, and CLI tokens stored only as a hash.
- How the database schema protects the data by itself: `CHECK`, `UNIQUE`, foreign keys, `UNIQUE(invoice_id)` on payments, and the partial unique index for open alerts.
- How the argparse CLI is built (sub-parsers, required `--reason`, exit codes 0 / 1 / 2 / 130) and why it calls the same service as the web app.
- How `iban()` checks the mod-97 checksum and why every financial change needs a `reason()`.
- How the Settings page connects Telegram without editing a file, and why the password field is write-only.
