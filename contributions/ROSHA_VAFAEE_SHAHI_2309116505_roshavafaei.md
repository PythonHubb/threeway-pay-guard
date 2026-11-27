# 👩‍💻 Rosha Vafaee Shahi

- **Student ID:** 2309116505
- **GitHub:** [roshavafaei](https://github.com/roshavafaei)
- **Project:** [ThreeWay Pay Guard README](../README.md)

> ℹ️ One team member pushed the whole project to GitHub at once, so the commit history does not show who wrote what. **This file is the record of the code I wrote.**

---

## 📋 My files

| Part | File | What it does |
|------|------|--------------|
| Models | [`app/models/money.py`](../app/models/money.py) | `Money`: an exact TL amount, stored as whole kuruş (`int`) |
| Database | [`app/database/connection.py`](../app/database/connection.py) | opens SQLite, runs work in transactions (`BEGIN IMMEDIATE` for payments) |
| Database | [`app/database/__init__.py`](../app/database/__init__.py) | empty file that makes `database` a Python package |
| Rules | [`app/rules/engine.py`](../app/rules/engine.py) | `MatchEngine` runs all rules; `MatchResult` picks the final decision |
| Repositories | [`app/repositories/supplier_repository.py`](../app/repositories/supplier_repository.py) | suppliers ↔ database, automatic codes S-1, S-2, … |
| Notifications | [`app/notifications/base.py`](../app/notifications/base.py) | abstract `NotificationChannel` with the `deliver()` template method |
| Notifications | [`app/notifications/__init__.py`](../app/notifications/__init__.py) | builds the Telegram + email channels from the settings |
| Services | [`app/services/alert_service.py`](../app/services/alert_service.py) | one open alert per risk; sends only new alerts |
| CLI | [`app/cli/output.py`](../app/cli/output.py) | coloured status labels and aligned tables in the terminal |
| Web API | [`app/web/api.py`](../app/web/api.py) | all JSON routes the React app calls |
| Web UI | [`frontend/src/App.jsx`](../frontend/src/App.jsx) | app shell: login check, menu, hash router, dark/light theme |
| Web UI | [`frontend/src/main.jsx`](../frontend/src/main.jsx) | React entry point, loads fonts and CSS |
| Web UI | [`frontend/src/components/ui.jsx`](../frontend/src/components/ui.jsx) | shared components: icons, pills, `useApi`, item picker, line editor |
| Web UI | [`frontend/src/app.css`](../frontend/src/app.css) | layout and component styles |
| Web UI | [`frontend/src/theme.css`](../frontend/src/theme.css) | colour tokens for dark and light mode |
| Web UI | [`frontend/index.html`](../frontend/index.html) | the HTML page Vite builds from |
| Web UI | [`frontend/package.json`](../frontend/package.json) | npm scripts and dependencies |
| Web UI | [`frontend/package-lock.json`](../frontend/package-lock.json) | exact dependency versions |
| Web UI | [`frontend/vite.config.js`](../frontend/vite.config.js) | build into `app/web/static`, proxy `/api` in dev mode |
| Web UI | [`app/web/static/`](../app/web/static/) | the built React app that Flask serves |
| Tests | [`tests/test_web.py`](../tests/test_web.py) | Flask API: login, CSRF, roles, main flows |
| Tests | [`tests/test_services.py`](../tests/test_services.py) | business rules through the service layer |
| Docs | [`README.md`](../README.md) | how to run the app, step by step |
| Docs | [`docs/architecture.md`](../docs/architecture.md) | layers and request flow |
| Docs | [`docs/bug-fix-report.md`](../docs/bug-fix-report.md) | the bugs we fixed in version 2 |
| Docs | [`docs/screenshots/`](../docs/screenshots/) | screenshots of the web UI |
| Docs | [`docs/media/thumbnail.png`](../docs/media/thumbnail.png) | the video thumbnail in the README |
| Docs | [`contributions/ROSHA_VAFAEE_SHAHI_2309116505_roshavafaei.md`](ROSHA_VAFAEE_SHAHI_2309116505_roshavafaei.md) | this file: the record of what I wrote |

---

## 🔍 What I wrote, file by file

### 💰 `app/models/money.py`

- [`Money` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L12-L79) · lines 12–79
- [`Money.__post_init__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L22-L24) · lines 22–24: refuses anything that is not an `int` (also `bool`)
- [`Money.parse()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L27-L41) · lines 27–41: text like `"53.50"` → `Money(5350)`
- [`Money.zero()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L44-L45) · lines 44–45
- [`Money.__add__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L47-L50) · lines 47–50 and [`Money.__sub__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L52-L55) · lines 52–55
- [`Money.times()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L57-L59) · lines 57–59: price × quantity
- [`Money.percent_above()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L61-L71) · lines 61–71
- [`Money.to_decimal()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L73-L74) · lines 73–74 and [`Money.__str__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L76-L79) · lines 76–79: `5,350.00 TL`

**How it works:** `Money` stores whole kuruş as an `int`, so money never has float rounding errors. `frozen=True` makes it immutable: `+`, `-` and `times()` return a new object. `Decimal` is used only in `parse()` (to read the input and refuse more than 2 decimals, negatives and amounts above 1 trillion TL) and in `percent_above()`. `percent_above(exact=True)` gives the exact percent for comparing with the 2% / 5% limits. Without it, the percent is rounded up for display, so 2.004% shows as 2.01% and never looks equal to the limit.

**Used by:** `PricedLine` and `PricedDocument.total` in `documents.py`, all rules in `checks.py`, `validators.priced_line()`, the repositories (they save `.kurus`), `serializers.money()`, `AlertService` and the CLI.

**Tests:** `test_models.py`: `test_money_is_exact_in_kurus`, `test_money_rejects_bad_text`, `test_money_rejects_huge_amounts`. `test_services.py`: `test_price_tolerance_boundaries`, `test_price_limits_use_the_unrounded_percent`.

### 🗄️ `app/database/connection.py`

- [`DatabaseError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L14-L15) · lines 14–15
- [`Database`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L18-L66) · lines 18–66
- [`Database.__init__()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L27-L37) · lines 27–37: creates the folder, opens SQLite, turns on `foreign_keys` and a 5-second `busy_timeout`
- [`Database.init_schema()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L39-L42) · lines 39–42 and [`Database.has_schema()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L44-L47) · lines 44–47
- [`Database.transaction()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L50-L63) · lines 50–63
- [`Database.close()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L65-L66) · lines 65–66

**How it works:** `transaction()` is a context manager (`@contextmanager`). Everything inside the `with` block is committed together, or rolled back on any error, so a decision, a status change, an audit row and an alert are saved together or not at all. With `immediate=True` it runs `BEGIN IMMEDIATE` first, which takes the write lock at the start. Payments use it, so two payments never run at the same time: the second request waits and then sees the invoice is already `PAID`. Rows come back as `sqlite3.Row`, so code can read `row["number"]`.

**Used by:** every repository (through `Repository` in `base.py`), all services, `migrations.py`, `open_service()`, the Flask app (one `Database` per request) and `cmd_init_db()` in the CLI.

**Tests:** `test_services.py`: `test_two_payments_at_the_same_time_only_one_wins` (4 threads), `test_invoice_item_must_be_on_order_and_nothing_is_half_saved`. Every test uses it through the `db_path` fixture in `conftest.py`.

### 📦 `app/database/__init__.py`

An empty file. It only makes `app/database` a Python package.

### ⚖️ `app/rules/engine.py`

- [`MatchResult` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L10-L43) · lines 10–43
- [`MatchResult.problems`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L17-L18) · lines 17–18: every rule result that is not PAY
- [`MatchResult.raw_decision`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L21-L23) · lines 21–23: the rules' decision before any approval
- [`MatchResult.main_reason`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L26-L30) · lines 26–30 and [`MatchResult.next_step`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L33-L37) · lines 33–37
- [`MatchResult.with_manager_approval()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L39-L43) · lines 39–43
- [`MatchEngine`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L46-L55) · lines 46–55, [`MatchEngine.evaluate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L52-L55) · lines 52–55

**How it works:** `evaluate()` calls `check.run(ctx)` on every rule in its list (polymorphism: it does not know which rule it is). Then it takes the decision with the highest `severity` (PAY 0, ASK MANAGER 1, HOLD 2), so **the most serious result wins**. `with_manager_approval()` can only turn an ASK MANAGER result into PAY; for HOLD it returns the result unchanged, so a manager can never approve a HOLD away. The engine *has* a list of rules (composition), so a new rule needs no change here.

**Used by:** `PayGuardService.__init__()` builds `MatchEngine(default_checks(settings))`; `_decide()` calls `evaluate()`. `InvoiceRepository.save_match()` saves a `MatchResult`.

**Tests:** `test_services.py`: `test_quantity_table`, `test_price_tolerance_boundaries`, `test_manager_cannot_approve_away_a_quantity_hold`, `test_approval_survives_a_repeated_check`, `test_bank_change_holds_open_invoices_at_once`.

### 🏢 `app/repositories/supplier_repository.py`

- [`SupplierRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L11-L74) · lines 11–74
- [`_from_row()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L12-L15) · lines 12–15: database row → `Supplier` object
- [`next_code()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L17-L21) · lines 17–21
- [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L23-L39) · lines 23–39
- [`get()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L41-L45) · lines 41–45, [`list_all()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L47-L49) · lines 47–49, [`with_iban()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L51-L54) · lines 51–54
- [`update_bank()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L56-L61) · lines 56–61, [`set_shared_iban_reason()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L63-L64) · lines 63–64
- [`add_bank_change()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L66-L69) · lines 66–69, [`bank_changes()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L71-L74) · lines 71–74

**How it works:** suppliers get automatic codes. `next_code()` takes the highest number ever used (`MAX(...)`), so a number is never reused. `add()` tries up to 5 times: if two users save at the same moment, the `UNIQUE` constraint makes the second insert fail and it simply takes the next number. Every bank change is kept as a history row in `supplier_bank_changes`. All queries use `?` placeholders.

**Used by:** `PayGuardService` (`add_supplier()`, `change_supplier_bank()`, `build_context()`, `po_summary()`, `recheck_all()`) and `api.list_suppliers()`.

**Tests:** `test_services.py`: `test_supplier_codes_are_generated`, `test_duplicate_supplier_is_blocked`, `test_shared_iban_needs_manager_and_reason`, `test_bank_change_holds_open_invoices_at_once`. `test_web.py`: `test_bank_change_holds_invoices`.

### 🔔 `app/notifications/base.py`

- [`AlertMessage` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L8-L23) · lines 8–23, [`as_text()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L19-L23) · lines 19–23
- [`DeliveryResult` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L26-L34) · lines 26–34, [`delivered`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L33-L34) · lines 33–34
- [`NotificationChannel` (abstract)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L37-L61) · lines 37–61
- [`is_configured()` (abstract)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L46-L47) · lines 46–47 and [`_send()` (abstract)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L50-L51) · lines 50–51
- [`deliver()` (template method)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L53-L61) · lines 53–61

**How it works:** `deliver()` is the same for every channel: if the channel is not configured it returns `NOT_CONFIGURED` and sends nothing; otherwise it calls `_send()` and returns `SENT`, or `FAILED` with the error if anything goes wrong. Only `_send()` is different in Telegram and email. So the app can never say a message was sent when it was not. `as_text()` builds the 4-line message: title, invoice, *Why*, *Next step*.

**Used by:** `TelegramChannel` and `EmailChannel` (subclasses), `AlertService.notify()`, `NotificationSettingsService` (test messages), the CLI `notify-test` command and `FakeChannel` in `tests/conftest.py`.

**Tests:** `test_services.py`: `test_failed_delivery_is_recorded_as_failed`, `test_no_channel_configured_never_claims_sent`. `test_cli.py`: `test_notify_test_without_settings_does_not_claim_sent`.

### 🔌 `app/notifications/__init__.py`

- [`channels_from_settings()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/__init__.py#L7-L13) · lines 7–13

**How it works:** it always returns both real channels, built from the current `Settings`. A channel with missing settings is still in the list and reports `NOT_CONFIGURED` instead of being hidden. The file also re-exports the notification classes, so other code can write `from app.notifications import ...`.

**Used by:** `PayGuardService.__init__()` when no channels are given (CLI and web).

**Tests:** `test_notification_settings.py`: `test_saved_settings_are_used_at_once_without_restart` (the web app builds its channels from the live settings).

### 🚨 `app/services/alert_service.py`

- [`NewAlert` (dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L12-L17) · lines 12–17
- [`AlertService`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L20-L72) · lines 20–72
- [`raise_alert()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L32-L38) · lines 32–38
- [`message_for()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L41-L45) · lines 41–45
- [`resolve_others()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L47-L53) · lines 47–53
- [`notify()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L55-L72) · lines 55–72
- [`_message()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L75-L78) · lines 75–78

**How it works:** each risk has a stable key, for example `invoice:12:PRICE`. `raise_alert()` updates the open alert for that key, or creates a new one; only a **new** alert is returned for sending. So running the same check 10 times sends 1 message. `resolve_others()` closes alerts whose problem is gone. `notify()` runs **outside** the business transaction: it saves each delivery as `PENDING`, calls `channel.deliver()`, then saves `SENT`, `FAILED` or `NOT_CONFIGURED`. A failed message never rolls back the invoice decision. `message_for()` rebuilds the exact text for the "Show the message that would have been sent" preview.

**Used by:** `PayGuardService` (`match_invoice()`, `change_supplier_bank()`, `add_receipt()`, `reject()`, `review_existing_data()`) and `serializers.alert()`.

**Tests:** `test_services.py`: `test_repeated_check_does_not_duplicate_alerts`, `test_alert_is_resolved_when_problem_is_fixed`, `test_failed_delivery_is_recorded_as_failed`, `test_no_channel_configured_never_claims_sent`. `test_notification_settings.py`: `test_alert_shows_the_message_text_when_no_channel_is_set_up`.

### 🖨️ `app/cli/output.py`

- [`_use_color()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/output.py#L13-L14) · lines 13–14
- [`badge()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/output.py#L17-L20) · lines 17–20
- [`title()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/output.py#L23-L24) · lines 23–24
- [`table()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/output.py#L27-L45) · lines 27–45, with the inner `fmt()` at lines 33–38
- [`_plain()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/cli/output.py#L48-L50) · lines 48–50

**How it works:** `badge()` turns `READY_TO_PAY` into a green `READY TO PAY` (red for HOLD, yellow for ASK MANAGER). Colours are used only when the output is a real terminal and `NO_COLOR` is not set, so tests and pipes get plain text. `table()` measures each column without the colour codes (`_plain()`), so coloured cells still line up. Numbers can be right-aligned.

**Used by:** `app/cli/main.py` (`print_outcome()`, `cmd_invoice_show()` and most commands).

**Tests:** all of `test_cli.py` reads this output (the `cli` fixture sets `NO_COLOR=1`), for example `test_check_and_price_change_flow`, `test_report_json_and_alerts`.

### 🌐 `app/web/api.py`

Helpers:
- [`svc()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L21-L22) · lines 21–22, [`body()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L25-L27) · lines 25–27, [`_lines()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L30-L41) · lines 30–41, [`_names()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L44-L45) · lines 44–45
- [`_start_session()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L54-L59) · lines 54–59, [`_role()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L62-L66) · lines 62–66

Routes (all under `/api`):

| Area | Routes (function · lines) |
|------|---------------------------|
| Login & accounts | [`health`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L50-L51) 50–51 · [`login`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L70-L72) 70–72 · [`setup_status`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L76-L78) 76–78 · [`setup`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L82-L86) 82–86 · [`register`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L90-L94) 90–94 · [`change_my_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L98-L101) 98–101 · [`logout`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L134-L136) 134–136 · [`me`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L140-L141) 140–141 |
| Users (manager) | [`users`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L106-L107) 106–107 · [`approve_user`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L111-L113) 111–113 · [`change_role`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L117-L119) 117–119 · [`deactivate_user`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L123-L125) 123–125 · [`reset_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L129-L130) 129–130 |
| Dashboard | [`dashboard`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L146-L152) 146–152 |
| Invoices | [`list_invoices`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L157-L161) 157–161 · [`check_invoice_number`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L165-L169) 165–169 · [`create_invoice`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L173-L179) 173–179 · [`invoice_detail`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L183-L196) 183–196 · [`match`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L200-L201) 200–201 · [`set_price`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L205-L210) 205–210 · [`approve`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L214-L215) 214–215 · [`reject`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L219-L220) 219–220 · [`reopen`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L224-L225) 224–225 · [`pay`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L229-L230) 229–230 · [`recheck_all`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L234-L235) 234–235 |
| Orders & receipts | [`list_pos`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L240-L244) 240–244 · [`po_summary`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L248-L254) 248–254 · [`create_po`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L258-L262) 258–262 · [`amend_po`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L266-L270) 266–270 · [`create_receipt`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L274-L279) 274–279 |
| Suppliers | [`list_suppliers`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L284-L287) 284–287 · [`similar_suppliers`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L291-L293) 291–293 · [`create_supplier`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L297-L301) 297–301 · [`change_bank`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L305-L310) 305–310 |
| Alerts & audit | [`alerts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L315-L317) 315–317 · [`audit`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L321-L322) 321–322 |
| Notification settings | [`notification_status`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L328-L329) 328–329 · [`telegram_details`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L333-L334) 333–334 · [`save_telegram_token`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L338-L339) 338–339 · [`telegram_connect`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L343-L344) 343–344 · [`telegram_poll`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L348-L349) 348–349 · [`telegram_test`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L353-L354) 353–354 · [`save_email`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L358-L361) 358–361 · [`email_test`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/api.py#L365-L366) 365–366 |

**How it works:** it is a Flask `Blueprint`. Every route is thin: it reads the JSON body, cleans the input with `validators`, calls the **same** `PayGuardService` / `AuthService` / `NotificationSettingsService` as the CLI with the logged-in `g.user`, and turns the result into JSON with `serializers`. Roles are not checked here; the service checks them, so a staff user gets `403` even with a hand-made request. `_start_session()` clears the old session and makes a new CSRF token at login (stops session fixation). Text inputs are cut to a maximum length before they reach the service.

**Used by:** registered in `create_app()` (`app/web/__init__.py`); called by every React page through `frontend/src/api.js`.

**Tests:** all of `test_web.py`, and `test_notification_settings.py` for the settings routes.

### ⚛️ `frontend/src/App.jsx`

- [`readRoute()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/App.jsx#L17-L20) · lines 17–20 and [`useRoute()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/App.jsx#L21-L29) · lines 21–29: a very small hash router (`#/invoices/INV-3301`)
- [`loadTheme()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/App.jsx#L31-L33) · lines 31–33
- [`NAV`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/App.jsx#L35-L41) · lines 35–41: the menu items
- [`App()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/App.jsx#L43-L112) · lines 43–112

**How it works:** on load, `App` calls `GET /api/me`. If that fails it shows the `Login` page. When the user is logged in it shows the sidebar and picks the page from the URL hash. **Users** and **Settings** are only in the menu and only routed for managers (`user.is_manager`). A `401` from any request sends the user back to the login page (`onUnauthorized`). The sun/moon button switches `data-theme` and remembers it in `localStorage`. **API routes:** `GET /api/me`, `POST /api/logout`.

### 🚪 `frontend/src/main.jsx`

The React entry point (lines 1–15). It loads the three font families, `theme.css` and `app.css`, and renders `<App />` inside `React.StrictMode`.

### 🧱 `frontend/src/components/ui.jsx`

- [`paths`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L3-L26) · lines 3–26 and [`Icon()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L28-L33) · lines 28–33: inline SVG icons
- [`LABELS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L35-L42) · lines 35–42, [`label`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L43) · line 43, [`Pill()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L45-L47) · lines 45–47: `READY_TO_PAY` → "Ready to pay"
- [`Toast()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L49-L57) · lines 49–57, [`Empty()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L59-L61) · lines 59–61, [`Loading()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L63-L65) · lines 63–65
- [`useApi()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L68-L79) · lines 68–79: a hook that loads data and returns `[data, error, reload]`
- [`ItemPicker()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L83-L116) · lines 83–116: searchable item list (↑ ↓ Enter Esc)
- [`LinesEditor()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L120-L141) · lines 120–141
- [`ReasonField()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/components/ui.jsx#L144-L147) · lines 144–147: 5–300 characters

**How it works:** these are shared building blocks, so every page looks and behaves the same. `ItemPicker` only offers items that are on the chosen purchase order and has ARIA `combobox` roles for keyboard and screen-reader users. `LinesEditor` never pre-fills quantities: the user must type what really arrived or what the bill says. `useApi` ignores a late answer when the page has already changed (`alive` flag).

**Used by:** every page in `frontend/src/pages/` and `App.jsx`.

### 🎨 `frontend/src/app.css`

Layout and component styles, in sections: layout (line 17), controls (line 43), cards and tables (line 63), pills and alerts (line 83), the three-way compare (line 106), tabs (line 117), chart (line 124), the login / combo box / clickable KPI cards (line 162) and the Settings step rail (line 212). It has `@media` rules for small screens and `prefers-reduced-motion`.

### 🌗 `frontend/src/theme.css`

Colour tokens only. [Dark theme](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/theme.css#L3-L33) · lines 3–33 and [light theme](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/theme.css#L34-L62) · lines 34–62. Components use only these variables (for example `--hold`, `--pay`), so the theme switch changes every colour at once.

### 📄 `frontend/index.html`

The HTML page Vite builds from: page title, `color-scheme`, an inline SVG shield icon and the `#root` div.

### 📦 `frontend/package.json`

npm scripts (`dev`, `build`) and the dependencies: React 18, Vite 5 and the 3 font packages.

### 🔒 `frontend/package-lock.json`

Generated by npm. It pins the exact versions of all dependencies so every build is the same. No hand-written code.

### ⚙️ `frontend/vite.config.js`

Lines 5–9: `build.outDir` is `../app/web/static`, so `npm run build` writes straight into Flask's static folder. In dev mode, `/api` is proxied to `http://127.0.0.1:5000`.

### 🏗️ `app/web/static/`

The built React app (`index.html`, one JS bundle, one CSS file and the font files), made by `npm run build`. It is committed so nobody needs Node.js to run the app. No hand-written code.

### 🧪 `tests/test_web.py`

Helpers: [`make_app()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L15-L27) · lines 15–27 (a seeded temporary database + Flask test client), [`client`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L31-L32) · lines 31–32, [`csrf()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L35-L36) · lines 35–36, [`login()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L39-L44) · lines 39–44.

| Test | Lines | Checks |
|------|-------|--------|
| [`test_api_needs_login`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L47-L49) | 47–49 | 401 without login |
| [`test_wrong_password_is_401`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L52-L55) | 52–55 | wrong password |
| [`test_post_without_csrf_is_refused`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L58-L61) | 58–61 | POST needs the CSRF token |
| [`test_csrf_token_changes_after_login`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L64-L68) | 64–68 | new token at login |
| [`test_me_and_logout`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L71-L75) | 71–75 | `/me` and logout |
| [`test_staff_gets_403_on_approve_even_through_api`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L78-L82) | 78–82 | role check in the backend |
| [`test_manager_approves_with_reason`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L85-L90) | 85–90 | approval flow |
| [`test_dashboard_counts_and_filtered_list`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L93-L98) | 93–98 | card counts = filtered list |
| [`test_po_summary_and_receipt_warning`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L101-L108) | 101–108 | over-delivery warning |
| [`test_duplicate_number_check`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L111-L117) | 111–117 | duplicate supplier number → 409 |
| [`test_pay_twice`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L120-L123) | 120–123 | second payment → 409 |
| [`test_bank_change_holds_invoices`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L126-L131) | 126–131 | bank change → HOLD |
| [`test_unknown_invoice_is_404_and_frontend_served`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L134-L137) | 134–137 | 404 + React page served |
| [`test_first_start_creates_manager_once`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L141-L148) | 141–148 | first-start setup only once |
| [`test_sign_up_waits_for_manager_approval`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L151-L163) | 151–163 | sign-up is inactive until approved |
| [`test_staff_cannot_manage_users`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L166-L169) | 166–169 | Users routes are manager-only |
| [`test_change_own_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L172-L179) | 172–179 | My account password change |
| [`test_last_manager_cannot_be_removed_and_reset_password`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_web.py#L182-L188) | 182–188 | last manager protected, reset password |

### 🧪 `tests/test_services.py`

Helpers: [`status()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L19-L20) · lines 19–20, [`new_order()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L23-L28) · lines 23–28, [`bill()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L31-L33) · lines 31–33. The file has 42 test functions in 9 groups (some are parametrized, so they run more than once):

| Group | Tests (lines) |
|-------|---------------|
| Cumulative quantity | [`test_quantity_table`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L46-L49) 46–49 (7 cases) · [`test_over_billing_reports_money_at_risk`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L52-L57) 52–57 · [`test_quantity_is_cumulative_across_invoices`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L60-L66) 60–66 · [`test_the_reported_bug_250_received_twice_billed`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L69-L73) 69–73 · [`test_rejected_invoice_does_not_count_as_billed`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L76-L80) 76–80 · [`test_manager_cannot_approve_away_a_quantity_hold`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L83-L88) 83–88 · [`test_po_amendment_is_the_authorised_way`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L91-L99) 91–99 |
| Receipts | [`test_over_delivery_is_recorded_flagged_and_order_unchanged`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L103-L109) 103–109 · [`test_receipt_item_must_be_on_the_order`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L112-L116) 112–116 · [`test_new_receipt_rechecks_waiting_invoices`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L119-L124) 119–124 · [`test_extra_receipt_holds_ready_invoice_if_now_wrong`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L127-L134) 127–134 |
| Price | [`test_price_tolerance_boundaries`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L142-L144) 142–144 · [`test_price_limits_use_the_unrounded_percent`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L149-L151) 149–151 |
| Approvals | [`test_staff_cannot_approve`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L154-L158) 154–158 · [`test_approval_needs_a_reason_and_records_the_manager`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L161-L169) 161–169 · [`test_approval_survives_a_repeated_check`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L172-L179) 172–179 · [`test_price_change_invalidates_approval`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L182-L190) 182–190 · [`test_price_change_needs_reason_and_is_audited`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L193-L203) 193–203 · [`test_rejection_is_persistent_and_reopen_needs_manager`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L206-L217) 206–217 |
| Bank account | [`test_bank_change_holds_open_invoices_at_once`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L221-L233) 221–233 · [`test_bank_hold_ends_after_14_days`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L237-L243) 237–243 · [`test_payment_is_refused_while_bank_hold`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L246-L251) 246–251 · [`test_bank_change_needs_reason_and_valid_iban`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L254-L259) 254–259 |
| Suppliers | [`test_supplier_codes_are_generated`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L263-L266) 263–266 · [`test_duplicate_supplier_is_blocked`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L273-L276) 273–276 · [`test_similar_supplier_gives_warning`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L279-L282) 279–282 · [`test_shared_iban_needs_manager_and_reason`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L285-L292) 285–292 · [`test_invalid_iban_is_refused`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L295-L297) 295–297 |
| Duplicate invoices | [`test_duplicate_supplier_invoice_number_is_blocked`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L301-L307) 301–307 · [`test_duplicate_with_reason_is_saved_on_hold`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L310-L316) 310–316 · [`test_same_amount_is_flagged_even_when_the_earlier_invoice_is_on_hold`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L319-L328) 319–328 · [`test_invoice_item_must_be_on_order_and_nothing_is_half_saved`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L331-L335) 331–335 |
| Payment | [`test_payment_is_recorded_once`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L339-L345) 339–345 · [`test_payment_rechecks_data_first`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L348-L355) 348–355 · [`test_two_payments_at_the_same_time_only_one_wins`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L358-L378) 358–378 · [`test_not_checked_invoice_cannot_be_paid`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L381-L384) 381–384 |
| Alerts & audit | [`test_repeated_check_does_not_duplicate_alerts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L388-L394) 388–394 · [`test_alert_is_resolved_when_problem_is_fixed`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L397-L402) 397–402 · [`test_failed_delivery_is_recorded_as_failed`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L405-L412) 405–412 · [`test_no_channel_configured_never_claims_sent`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L415-L422) 415–422 · [`test_notification_timeouts_are_short`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L425-L428) 425–428 · [`test_every_action_is_audited_with_user`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_services.py#L432-L438) 432–438 |

The payment test starts 4 threads that pay the same invoice at once and checks that exactly one wins. This proves the `BEGIN IMMEDIATE` lock in my `connection.py`.

### 📚 Docs

- **`README.md`:** how to run the app step by step, with "what you will see" after each step, plus rules, design, tests and security.
- **`docs/architecture.md`:** the layers, the core `match_invoice` action, automatic re-validation, payment and the web request flow.
- **`docs/bug-fix-report.md`:** the 26 problems fixed in version 2, each with the cause and the fix.
- **`docs/screenshots/`:** 14 PNG screenshots of the web UI. They are images, not code.
- **`docs/media/thumbnail.png`:** the thumbnail image for the video in the README. It is an image, not code.
- **This contribution file:** the record of which files I wrote and how they work.

---

## 🧠 OOP in my files

| Concept | Where |
|---------|-------|
| **Encapsulation + immutability** | `Money` is `@dataclass(frozen=True, order=True)` ([money.py:12](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L12)); its value can't change after creation, and `__post_init__()` refuses non-`int` values |
| **Operator overloading** | `Money.__add__()` / `__sub__()` ([money.py:47](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/money.py#L47-L55)) and `__str__()` |
| **Abstraction** | `NotificationChannel(ABC)` with 2 `@abstractmethod`s ([base.py:37](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L37-L51)) |
| **Polymorphism / template method** | `NotificationChannel.deliver()` ([base.py:53](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/base.py#L53-L61)) calls the subclass's `_send()`; `MatchEngine.evaluate()` calls `check.run(ctx)` on 6 different classes ([engine.py:53](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L53)); `AlertService.notify()` calls `channel.deliver()` for Telegram and email the same way ([alert_service.py:64](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L64-L67)) |
| **Inheritance** | `SupplierRepository(Repository)` ([supplier_repository.py:11](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/supplier_repository.py#L11)); `DatabaseError(PayGuardError)` ([connection.py:14](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L14)) |
| **Composition** | `MatchEngine` has a list of rules ([engine.py:49](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/engine.py#L49-L50)); `AlertService` has an `AlertRepository` and a list of channels ([alert_service.py:27](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/alert_service.py#L27-L30)) |
| **Dataclasses** | `Money`, `MatchResult`, `AlertMessage`, `DeliveryResult` (all frozen) and `NewAlert` |
| **Context manager** | `Database.transaction()` with `@contextmanager` ([connection.py:49](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/connection.py#L49-L63)) |

---

## 🎤 What I can explain in the defense

- Why `Money` stores whole kuruş as an `int`, why it is frozen, and where `Decimal` is still used (parsing input and exact percentages).
- How `Database.transaction()` saves everything together or nothing, and how `BEGIN IMMEDIATE` stops two payments of the same invoice (the 4-thread test).
- How `MatchEngine` uses polymorphism and why a manager approval can't remove a HOLD (`with_manager_approval()`).
- How `AlertService` keeps one open alert per risk, sends only new alerts, and saves `PENDING` → `SENT` / `FAILED` / `NOT_CONFIGURED` per channel.
- How a click in the React UI travels: `api.js` → my `api.py` route → the service → the repository → SQLite, and back as JSON.
