# 👨‍💻 Borna Anlar

- **Student ID:** 2509115360
- **GitHub:** [borna111184-creator](https://github.com/borna111184-creator)
- **Project:** [ThreeWay Pay Guard README](../README.md)

> ℹ️ One team member pushed the whole project to GitHub at once, so the commit history does not show who wrote what. **This file is the record of the code I wrote.**

---

## 📋 My files

| Part | File | What it does |
|------|------|--------------|
| Setup | [`app/__init__.py`](../app/__init__.py) | package docstring and `__version__` |
| Setup | [`app/config.py`](../app/config.py) | settings from the environment / `.env`, safe `.env` writing |
| Setup | [`requirements.txt`](../requirements.txt) | Flask and pytest |
| Setup | [`.gitignore`](../.gitignore) | keeps `.env`, `data/`, `.venv/` and `node_modules/` out of git |
| Setup | [`.gitattributes`](../.gitattributes) | line endings for `start.bat` and `start.command` |
| Setup | [`start.bat`](../start.bat) | Windows double-click start |
| Setup | [`start.command`](../start.command) | macOS double-click start |
| Models | [`app/models/user.py`](../app/models/user.py) | `User`, `Role`, `Permission` (role-based access) |
| Database | [`app/database/seed.py`](../app/database/seed.py) | fictional demo data |
| Repositories | [`app/repositories/base.py`](../app/repositories/base.py) | `Repository` base class |
| Repositories | [`app/repositories/invoice_repository.py`](../app/repositories/invoice_repository.py) | invoices and their check history ↔ database |
| Repositories | [`app/repositories/user_repository.py`](../app/repositories/user_repository.py) | users and CLI sessions ↔ database |
| Repositories | [`app/repositories/__init__.py`](../app/repositories/__init__.py) | exports the repositories |
| Services | [`app/services/payguard.py`](../app/services/payguard.py) | `PayGuardService`: the one service the CLI and the web both call |
| Services | [`app/services/__init__.py`](../app/services/__init__.py) | `open_service()` and exports |
| Web API | [`app/web/__init__.py`](../app/web/__init__.py) | `create_app()`: Flask app, login check, CSRF, errors, React files |
| Web UI | [`frontend/src/api.js`](../frontend/src/api.js) | `fetch` wrapper with the CSRF token |
| Web UI | [`frontend/src/pages/Invoices.jsx`](../frontend/src/pages/Invoices.jsx) | invoice list with status tabs and search |
| Web UI | [`frontend/src/pages/NewInvoice.jsx`](../frontend/src/pages/NewInvoice.jsx) | enter a supplier invoice |
| Web UI | [`frontend/src/pages/PurchaseOrders.jsx`](../frontend/src/pages/PurchaseOrders.jsx) | orders, goods receipts, order amendment |
| Web UI | [`frontend/src/pages/Suppliers.jsx`](../frontend/src/pages/Suppliers.jsx) | suppliers, duplicate warnings, bank change |
| Web UI | [`frontend/src/pages/Alerts.jsx`](../frontend/src/pages/Alerts.jsx) | alert list with delivery status and message preview |
| Tests | [`tests/__init__.py`](../tests/__init__.py) | makes `tests` a package |
| Tests | [`tests/conftest.py`](../tests/conftest.py) | shared fixtures: temporary database, fake channel, clock, users |
| Docs | [`docs/testing.md`](../docs/testing.md) | test results and how we tested |
| Docs | [`docs/requirements-traceability.md`](../docs/requirements-traceability.md) | course requirement → code |
| Docs | [`docs/manual-testing.md`](../docs/manual-testing.md) | click-through checklist of every page |
| Docs | [`contributions/BORNA_ANLAR_2509115360_borna111184-creator.md`](BORNA_ANLAR_2509115360_borna111184-creator.md) | this file: the record of what I wrote |

---

## 🔍 What I wrote, file by file

### 📦 `app/__init__.py`

Lines 1–3: the package docstring and `__version__ = "1.0.0"`.

### ⚙️ `app/config.py`

- [`PROJECT_ROOT`, `DEFAULT_DB_PATH`, `ENV_PATH`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L12-L14) · lines 12–14
- [`load_dotenv()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L17-L29) · lines 17–29
- [`save_env()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L32-L55) · lines 32–55
- [`Settings` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L58-L78) · lines 58–78
- [`get_settings()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L81-L96) · lines 81–96
- [`LiveSettings`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L99-L107) · lines 99–107, with `update()` at 105–107

**How it works:** no secret is in the code. `load_dotenv()` is a tiny `.env` reader (no extra package); a real environment variable always wins. `Settings` is one immutable object with the database path, the **business rule limits** (2%, 5%, 100,000.00 TL, 14 days, 7 days) and the notification settings. `save_env()` changes `KEY=VALUE` lines and keeps all other lines and comments. It is atomic: it writes a temporary file (owner-only, from `mkstemp`) and replaces `.env` in one step, so a crash never leaves a half-written file. It refuses values with a newline, so a value can't add its own `KEY=` line. `LiveSettings` lets the running web app swap in new settings without a restart.

**Used by:** `get_settings()` by the CLI, `open_service()` and `create_app()`; `Settings` by every rule and `PayGuardService`; `save_env()` and `LiveSettings` by `NotificationSettingsService`.

**Tests:** `test_notification_settings.py`: `test_save_env_keeps_comments_and_other_lines`, `test_save_env_creates_missing_env_file_owner_only`, `test_save_env_refuses_a_value_with_a_newline`, `test_saved_settings_are_used_at_once_without_restart`. The autouse fixture `no_real_settings` in my `conftest.py` makes sure tests never read the real `.env`.

### 📄 `requirements.txt`

Two packages: `Flask>=3.0,<4.0` (runtime) and `pytest>=8.0` (tests). Everything else is the standard library.

### 🙈 `.gitignore`

Keeps Python caches, `.pytest_cache/`, `.venv/`, `data/` (the database, the CLI session and the secret key), `.env` and `.env.*` (but not `.env.example`), `frontend/node_modules/` and editor files out of git.

### 📐 `.gitattributes`

Sets `text=auto`, forces Windows line endings (CRLF) for `*.bat` and Unix line endings (LF) for `start.command`, so both scripts run on their system.

### 🪟 `start.bat`

- [first start: create `.venv`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/start.bat#L5-L16) · lines 5–16 (tries `py -3`, then `python`; clear message if Python is missing)
- [install the packages](https://github.com/PythonHubb/threeway-pay-guard/blob/main/start.bat#L17-L24) · lines 17–24 (deletes `.venv` again if it fails, so the next try starts clean)
- [create the demo database if missing](https://github.com/PythonHubb/threeway-pay-guard/blob/main/start.bat#L26-L28) · lines 26–28
- [open the browser after 3 seconds and start the server](https://github.com/PythonHubb/threeway-pay-guard/blob/main/start.bat#L30-L36) · lines 30–36

### 🍎 `start.command`

[Lines 1–14](https://github.com/PythonHubb/threeway-pay-guard/blob/main/start.command#L1-L14): the same steps for macOS (and Linux): create `.venv` with `python3`, install the packages, create the demo database if it is missing, open the browser after 3 seconds (`open` or `xdg-open`) and run `run_web.py`.

### 👤 `app/models/user.py`

- [`Permission` (enum)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L10-L20) · lines 10–20: 10 permissions
- [`Role` (enum)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L23-L33) · lines 23–33, with `permissions` (28–29) and `label` (32–33)
- [`_STAFF` and `_ROLE_PERMISSIONS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L36-L44) · lines 36–44: which role may do what
- [`User` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L47-L67) · lines 47–67: `can()` 56–57, `require()` 59–63, `is_manager` 66–67
- [`SYSTEM_USER`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L71) · line 71

**How it works:** this is role-based access control. Staff have 5 permissions (suppliers, documents, checks, price corrections, payments). Managers have those **plus** approving invoices, amending orders, allowing a shared IBAN, managing users and managing settings. Services call `user.require(Permission.X)`, which raises `PermissionDeniedError` with a clear message like *"Can Yilmaz (Finance staff) is not allowed to approve invoices."* The role always comes from the database, never from a form. `SYSTEM_USER` is used only by the seed script and migrations.

**Used by:** every method of `PayGuardService`, `AuthService` and `NotificationSettingsService`; `UserRepository`; `serializers.user()`; the CLI.

**Tests:** `test_models.py`: `test_staff_cannot_approve_but_manager_can`. `test_services.py`: `test_staff_cannot_approve`. `test_web.py`: `test_staff_gets_403_on_approve_even_through_api`, `test_staff_cannot_manage_users`. `test_notification_settings.py`: `test_only_managers_can_change_notification_settings`.

### 🌱 `app/database/seed.py`

- [`_p()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/seed.py#L15-L16) · 15–16, [`demo_iban()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/seed.py#L19-L21) · 19–21
- [`seed_users()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/seed.py#L24-L32) · lines 24–32
- [`seed()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/seed.py#L35-L115) · lines 35–115

**How it works:** all demo data is **fictional** and is created through the real `PayGuardService` (not raw SQL), so it follows every rule and writes a normal audit trail. Dates are relative to today, so the demo works on any day. It makes 5 suppliers, 9 older paid invoices for the monthly chart, and one story per rule: INV-3285 (30 chairs received, 40 billed → HOLD), INV-3287 (+4.1% → ASK MANAGER), INV-3290 (tape billed twice → HOLD), INV-3295 (bank changed 6 days ago → HOLD), INV-3298 (+3.4% and above 100,000 TL → ASK MANAGER), two correct invoices, and **INV-3301** left unchecked on purpose for the live demo. IBANs use the fake bank code 00099 but have correct check digits. `seed()` creates **no accounts**; `seed_users()` (only with `--demo-users`) gives each demo account its own random password, printed once.

**Used by:** `cmd_init_db()` in the CLI (`init-db --seed`, `--demo-users`); `demo_iban()` and `seed()` by many tests.

**Tests:** `test_cli.py`: `test_seed_creates_no_shared_accounts`, `test_demo_users_get_different_passwords`. `test_auth.py`: `test_each_demo_user_gets_own_password`. `test_models.py`: `test_generated_demo_ibans_are_valid`. `test_web.py` runs on seeded data.

### 🗃️ `app/repositories/base.py`

- [`Repository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/base.py#L11-L28) · lines 11–28: `__init__()` 14–15, the `conn` property 18–19, [`_insert()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/base.py#L21-L28) 21–28
- [`to_date()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/base.py#L31-L32) · lines 31–32

**How it works:** the base class of all 8 repository classes. It keeps the `Database` and gives the connection through a property. `_insert()` runs an `INSERT` and turns a `UNIQUE` error into a friendly `DuplicateRecordError` (*"Invoice INV-1 already exists."*). Repositories hide SQL from the rest of the app: services ask for objects, not rows. Every query uses `?` placeholders, so there is no SQL injection.

**Used by:** `InvoiceRepository`, `UserRepository`, `SupplierRepository`, `PurchaseOrderRepository`, `GoodsReceiptRepository`, `ApprovalRepository`, `AlertRepository`, `AuditRepository`.

**Tests:** every service test uses it; `test_services.py`: `test_duplicate_supplier_invoice_number_is_blocked`.

### 🧾 `app/repositories/invoice_repository.py`

- [`InvoiceRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L12-L119) · lines 12–119
- [`_build()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L17-L21) · 17–21, [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L23-L31) · 23–31, [`_write_lines()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L33-L37) · 33–37, [`get()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L39-L43) · 39–43
- [`list()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L45-L54) · 45–54, [`for_po()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L56-L59) · 56–59, [`open_for_supplier()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L61-L65) · 61–65, [`find_supplier_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L67-L70) · 67–70, [`for_supplier()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L72-L75) · 72–75
- [`update()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L77-L81) · 77–81, [`next_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L83-L86) · 83–86, [`update_status()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L89-L90) · 89–90
- [`save_match()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L92-L102) · 92–102, [`match_history()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L104-L111) · 104–111, [`totals_by_status()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/invoice_repository.py#L113-L119) · 113–119

**How it works:** `_build()` turns a row and its lines into an `Invoice` with `Money` prices and the saved status. `save_match()` saves every check as history: one `match_results` row (decision, reason, who checked, what triggered it) and one `check_results` row per rule. `find_supplier_number()` compares normalised numbers, so `AP-1` and `ap 1` are the same bill. `list()` supports the status filter and the search box (invoice, supplier, PO or supplier number). `totals_by_status()` counts and sums in SQL, so the dashboard numbers are exact and match the filtered list.

**Used by:** `PayGuardService` (almost every method), `open_service()`, `api.list_invoices()` and the CLI `invoice list`.

**Tests:** `test_services.py`: `test_duplicate_supplier_invoice_number_is_blocked`, `test_quantity_is_cumulative_across_invoices`, `test_approval_survives_a_repeated_check`. `test_web.py`: `test_dashboard_counts_and_filtered_list`, `test_duplicate_number_check`.

### 👥 `app/repositories/user_repository.py`

- [`UserRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L8-L86) · lines 8–86
- [`_from_row()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L9-L10) · 9–10, [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L12-L16) · 12–16, [`get()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L18-L22) · 18–22, [`get_by_id()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L24-L26) · 24–26
- [`login_row()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L28-L30) · 28–30, [`any_row()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L32-L36) · 32–36
- [`set_active()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L38-L41) · 38–41, [`set_role()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L43-L44) · 43–44, [`all_accounts()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L46-L51) · 46–51, [`count_active_managers()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L53-L55) · 53–55
- [`record_failed_login()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L57-L59) · 57–59, [`reset_failed_logins()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L61-L62) · 61–62, [`set_password()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L64-L66) · 64–66
- [`list_all()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L68-L69) · 68–69, [`count()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L71-L72) · 71–72
- [`add_session()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L75-L77) · 75–77, [`session_user()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L79-L83) · 79–83, [`delete_session()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/user_repository.py#L85-L86) · 85–86

**How it works:** `get()` and `get_by_id()` only return **active** users, so a turned-off account can't use an old web session. `set_active(False)` also deletes the person's CLI sessions. `all_accounts()` is for the Users page and **never returns the password hash**; only `login_row()` (used only by `AuthService`) reads it. `session_user()` only accepts a token hash that has not expired and belongs to an active user.

**Used by:** `AuthService` and `create_app()` (`g.auth.users.get_by_id()` on every request).

**Tests:** `test_auth.py`: `test_account_locks_after_repeated_failures`, `test_cli_session_token`, `test_turned_off_account_cannot_log_in`. `test_web.py`: `test_sign_up_waits_for_manager_approval`, `test_last_manager_cannot_be_removed_and_reset_password`.

### 📦 `app/repositories/__init__.py`

Lines 1–10. It re-exports all repository classes and `AlertData`, so services can write `from app.repositories import InvoiceRepository, ...`.

### 🧠 `app/services/payguard.py`

Results:
- [`MatchOutcome` (dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L31-L41) · 31–41 and [`ReceiptOutcome` (dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L44-L48) · 44–48
- [`PayGuardService`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L51-L575) · lines 51–575, [`__init__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L52-L65) 52–65, the `channels` property 67–73

| Area | Methods (lines) |
|------|-----------------|
| Suppliers | [`find_similar_suppliers()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L76-L95) 76–95 · [`_check_iban_free()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L97-L106) 97–106 · [`add_supplier()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L108-L131) 108–131 · [`change_supplier_bank()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L133-L166) 133–166 |
| Orders & receipts | [`create_purchase_order()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L169-L177) 169–177 · [`po_summary()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L179-L194) 179–194 · [`amend_purchase_order()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L196-L216) 196–216 · [`add_receipt()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L218-L254) 218–254 |
| Invoices | [`check_supplier_invoice_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L257-L259) 257–259 · [`add_invoice()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L261-L289) 261–289 · [`change_invoice_price()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L291-L305) 291–305 |
| The decision | [`build_context()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L308-L316) 308–316 · [`fingerprint()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L318-L329) 318–329 · [`_decide()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L331-L340) 331–340 · [**`match_invoice()`**](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L342-L384) 342–384 |
| Re-checks | [`revalidate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L386-L396) 386–396 · [`recheck_all()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L398-L406) 398–406 · [`refresh_changed()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L408-L426) 408–426 |
| Manager | [`approve()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L429-L447) 429–447 · [`reject()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L449-L462) 449–462 · [`reopen()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L464-L473) 464–473 |
| Payment | [**`pay()`**](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L476-L502) 476–502 |
| Reading | [`invoice_details()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L505-L532) 505–532 · [`dashboard()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L534-L550) 534–550 |
| Upgrade | [`review_existing_data()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L553-L575) 553–575 · [`_mask()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L578-L580) 578–580 |

**How it works:** this is the **one** place the CLI and the web API both call. Each method checks the user's permission first, loads objects through the repositories, asks the rules to decide, and saves everything in **one transaction**. `match_invoice()` is the core action: it runs the 6 rules, applies a still-valid manager approval, saves the status, the check history and the audit row, keeps exactly one open alert per problem, and sends new alerts **after** the transaction. A manager approval is tied to a `fingerprint()` (a SHA-256 hash of the exact data the manager saw); if the data changes, the approval is cancelled. Any change to a price, receipt, bank account or order moves the open invoices to `RECHECK` and `revalidate()` checks them again at once. `pay()` runs inside `BEGIN IMMEDIATE` and runs the rules **again** before paying: if anything changed, the payment is refused and the new decision is saved. IBANs in the audit log are masked by `_mask()` (`TR33 **** **** 1326`).

**Used by:** every CLI command (`cli/main.py`), every route in `web/api.py`, `seed.py`, `open_service()`.

**Tests:** almost all of `test_services.py` (for example `test_two_payments_at_the_same_time_only_one_wins`, `test_payment_rechecks_data_first`, `test_price_change_invalidates_approval`, `test_bank_change_holds_open_invoices_at_once`, `test_new_receipt_rechecks_waiting_invoices`), plus `test_web.py` and `test_cli.py`.

### 🔧 `app/services/__init__.py`

- [`open_service()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/__init__.py#L14-L27) · lines 14–27

**How it works:** opens the database, refuses with a clear message if it is not set up (*"Run: python main.py init-db --seed"*), upgrades an old database safely, and builds the `PayGuardService`. After an upgrade, or if invoices wait in `RECHECK`, it runs `review_existing_data()` with **no channels**, so the upgrade never sends messages. It also re-exports the service classes.

**Used by:** `cli/main.py` (`run()`, `cmd_init_db()`) and `create_app()`.

**Tests:** `test_migration.py`: `test_v1_database_is_upgraded_without_losing_data`.

### 🌐 `app/web/__init__.py`

- [`_secret_key()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L19-L29) · lines 19–29
- [`create_app()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L32-L129) · lines 32–129, with the inner functions:
  - [`open_service()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L54-L65) 54–65: one database connection and service per request
  - [`require_login()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L68-L72) 68–72 and [`csrf_protect()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L75-L81) 75–81
  - [`close_db()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L84-L87) 84–87 and [`csrf_token()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L93-L96) 93–96
  - [`expected_error()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L99-L106) 99–106 and [`unexpected_error()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L109-L115) 109–115
  - [`frontend()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/__init__.py#L119-L127) 119–127

**How it works:** `create_app()` refuses to start without a database, upgrades it, and runs `refresh_changed()` once at start-up (so a 14-day bank hold that ended while the app was off is picked up). The session cookie is `HttpOnly` and `SameSite=Strict`. Before every request: every `/api/` route except the public ones needs a logged-in user (401), and every POST needs the `X-CSRF-Token` header, compared with `secrets.compare_digest`. Expected errors become 400 / 401 / 403 / 404 / 409 with a short message; unexpected errors become a general 500 message without a traceback. `frontend()` serves the built React files and checks that the path stays inside `static/`. The secret key comes from `FLASK_SECRET_KEY`, or a random key is made once and kept in `data/`.

**Used by:** `run_web.py`; all web tests.

**Tests:** `test_web.py`: `test_api_needs_login`, `test_post_without_csrf_is_refused`, `test_csrf_token_changes_after_login`, `test_unknown_invoice_is_404_and_frontend_served`. `test_notification_settings.py`: `test_settings_writes_need_the_csrf_token`.

### 🔌 `frontend/src/api.js`

- [`setCsrf()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/api.js#L6) · line 6 and [`onUnauthorized()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/api.js#L7) · line 7
- [`getToken()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/api.js#L9-L15) · lines 9–15
- [`request()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/api.js#L17-L35) · lines 17–35
- [`api`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/api.js#L37-L40) · lines 37–40: `api.get()` and `api.post()`

**How it works:** every page talks to the server through this file. For every POST it adds the CSRF token (it asks `GET /api/csrf` once if it has none). On a `401` it calls the `onUnauthorized` callback, so `App.jsx` shows the login page. On any error it throws an `Error` with the server's message and the HTTP status, so pages can show it in a toast.

### 🧾 `frontend/src/pages/Invoices.jsx`

[`FILTERS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Invoices.jsx#L5) · line 5 and [`Invoices()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Invoices.jsx#L8-L47) · lines 8–47.

**API routes:** `GET /api/invoices?status=...&q=...`.

**What the user can do:** see all invoices with supplier number, supplier, order, date, total and status. Filter with the status tabs (the filter is in the URL, so the dashboard cards can link here) and search by invoice, supplier or PO (with a 250 ms delay while typing). Click a row to open the invoice. Button: **New invoice**.

### ➕ `frontend/src/pages/NewInvoice.jsx`

[`blank`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/NewInvoice.jsx#L5) · line 5 and [`NewInvoice()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/NewInvoice.jsx#L7-L98) · lines 7–98, with [the PO summary loader](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/NewInvoice.jsx#L16-L22) at 16–22, [the early duplicate check](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/NewInvoice.jsx#L25-L33) at 25–33 and [`submit`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/NewInvoice.jsx#L35-L43) at 35–43.

**API routes:** `GET /api/purchase-orders`, `GET /api/purchase-orders/<po>/summary`, `GET /api/invoices/check-number`, `POST /api/invoices`.

**What the user can do:** choose a purchase order, type the supplier's invoice number and date (never filled in for you), and add lines with the searchable item picker. On the right: what can still be billed per item, and the invoices already entered for this PO. If the supplier number is already used, a red warning appears **while typing**; the bill can then only be saved with a reason, and it is saved ON HOLD. After saving, the invoice page opens.

### 📦 `frontend/src/pages/PurchaseOrders.jsx`

[`blank`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/PurchaseOrders.jsx#L5) · line 5, [`ReceiptPreview()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/PurchaseOrders.jsx#L8-L38) · lines 8–38 and [`PurchaseOrders()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/PurchaseOrders.jsx#L40-L124) · lines 40–124, with [`saveReceipt`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/PurchaseOrders.jsx#L61-L68) at 61–68 and [the amend form](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/PurchaseOrders.jsx#L94-L107) at 94–107.

**API routes:** `GET /api/purchase-orders`, `GET /api/suppliers`, `GET /api/purchase-orders/<po>/summary`, `POST /api/receipts`, `POST /api/purchase-orders`, `POST /api/purchase-orders/<po>/amend`.

**What the user can do:** **record goods that arrived** (nothing is pre-filled) with a live table: *ordered / received before / still expected / this receipt / after saving*. More than ordered turns red (*"+150 extra"*) with a warning, but can still be saved because it is what really arrived. **Create a purchase order.** Managers can also **amend an order** (new quantity + reason); linked invoices are re-checked. The toast says how many invoices were re-checked and which are held.

### 🏢 `frontend/src/pages/Suppliers.jsx`

[`emptyForm`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Suppliers.jsx#L5) · line 5 and [`Suppliers()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Suppliers.jsx#L7-L81) · lines 7–81, with [the duplicate warning while typing](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Suppliers.jsx#L15-L23) at 15–23, [the add form](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Suppliers.jsx#L49-L66) at 49–66 and [the bank change form](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Suppliers.jsx#L67-L77) at 67–77.

**API routes:** `GET /api/suppliers`, `GET /api/suppliers/similar`, `POST /api/suppliers`, `POST /api/suppliers/<code>/bank`.

**What the user can do:** see all suppliers with their bank-change hold (*"8 day(s) left"*). **Add a supplier** (the code S-n is automatic): a similar name, the same email or the same IBAN shows a warning while typing; an exact duplicate can't be added; a shared IBAN needs a manager and a reason. **Change a bank account** with a reason: every unpaid invoice of that supplier is held for 14 days.

### 🔔 `frontend/src/pages/Alerts.jsx`

[`TABS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Alerts.jsx#L4) · line 4, [`subject()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Alerts.jsx#L6-L10) · lines 6–10 and [`Alerts()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Alerts.jsx#L12-L52) · lines 12–52, with [the message preview](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Alerts.jsx#L42-L47) at 42–47.

**API routes:** `GET /api/alerts?status=OPEN|RESOLVED|ALL`.

**What the user can do:** switch between **Open**, **Resolved** and **All**. Each alert shows its title, invoice (a link), supplier, severity, type, first seen / updated time, money at risk, the **next step** (or how it was resolved) and the delivery status per channel. If a channel was not set up, **"Show the message that would have been sent"** shows the exact text, with a link to **Settings** for managers.

### 🧪 `tests/__init__.py`

An empty file. It makes `tests` a package, so test files can import each other (for example `from tests.conftest import FakeChannel`).

### 🧪 `tests/conftest.py`

- [`TODAY`, `PASSWORD`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L21-L22) · lines 21–22: a fixed date and a test-only password
- [`FakeChannel(NotificationChannel)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L25-L41) · lines 25–41
- [`no_real_settings`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L44-L50) · lines 44–50 (autouse)
- [`db_path`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L53-L59) · 53–59, [`settings`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L62-L64) · 62–64, [`channel`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L67-L69) · 67–69
- [`Clock`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L72-L82) · lines 72–82 and [`clock`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L85-L87) · 85–87
- [`svc`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L90-L94) · 90–94, [`auth`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L97-L99) · 97–99, [`manager`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L102-L104) · 102–104, [`staff`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L107-L109) · 107–109
- [`line()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L112-L113) · 112–113, [`gr()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L116-L117) · 116–117
- [`box_order`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L120-L126) · 120–126 and [`ready_invoice`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/conftest.py#L129-L134) · 129–134

**How it works:** every test gets its **own temporary database** (`db_path`), never the real one. `FakeChannel` is a test double: it records messages instead of sending them, or raises `ConnectionError` with `fail=True` to test a failed delivery. The autouse fixture `no_real_settings` turns off `.env` loading and removes the Telegram / SMTP environment variables, so a test can **never send a real message**. `Clock` is a date the test can move forward, used to test the 14-day bank hold. `box_order` and `ready_invoice` rebuild the INV-3301 demo story (100 boxes at 50.00 TL).

**Used by:** `test_services.py`, `test_auth.py`, `test_notification_settings.py` (and the autouse fixture runs for every test file).

### 📚 Docs

- **`docs/testing.md`:** the real test results, the notification tests, the hand test of the Settings page, and how the web UI was checked.
- **`docs/requirements-traceability.md`:** a table from each course requirement to the file and function that meets it.
- **`docs/manual-testing.md`:** a click-through of every page (accounts, dashboard, invoice, approval, orders, new invoice, suppliers, alerts, settings, theme, CLI) with the expected result and the matching screenshot.
- **This contribution file:** the record of which files I wrote and how they work.

---

## 🧠 OOP in my files

| Concept | Where |
|---------|-------|
| **Base class / inheritance** | `Repository` ([base.py:11](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/base.py#L11-L28)) is extended by all 8 repository classes; `InvoiceRepository(Repository)` and `UserRepository(Repository)` are mine; `FakeChannel(NotificationChannel)` in `conftest.py` |
| **Encapsulation** | `Repository.conn` is a read-only property ([base.py:17](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/base.py#L17-L19)); `UserRepository.all_accounts()` never returns the password hash; `_mask()` hides most of an IBAN |
| **Composition** | `PayGuardService` has 6 repositories, a `MatchEngine` and an `AlertService` ([payguard.py:52](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L52-L65)); `LiveSettings` has a `Settings` ([config.py:99](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/config.py#L99-L107)) |
| **Enums** | `Role` and `Permission` (`str, Enum`) with the `permissions` and `label` properties ([user.py:10](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/user.py#L10-L33)) |
| **Dataclasses** | `Settings` and `User` (both frozen), `MatchOutcome`, `ReceiptOutcome` |
| **Properties** | `PayGuardService.channels` getter and setter ([payguard.py:67](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/payguard.py#L67-L73)); `User.is_manager` |
| **Dependency injection** | `PayGuardService(..., channels=..., today=...)`: tests pass `FakeChannel` and `Clock` instead of real channels and `date.today` |

---

## 🎤 What I can explain in the defense

- How `match_invoice()` works from start to end: permission, context, rules, approval fingerprint, one transaction, alerts, and sending after the commit.
- Why `pay()` runs the rules again inside `BEGIN IMMEDIATE` and how a changed price or receipt makes the payment fail.
- How `create_app()` protects every request: login check, CSRF token, `HttpOnly` / `SameSite=Strict` cookie, and errors without tracebacks.
- How `save_env()` writes `.env` safely (atomic replace, comments kept, no newline injection) and how `LiveSettings` avoids a restart.
- How `conftest.py` makes the tests safe and repeatable: a temporary database, `FakeChannel`, `Clock`, and no real `.env`.
