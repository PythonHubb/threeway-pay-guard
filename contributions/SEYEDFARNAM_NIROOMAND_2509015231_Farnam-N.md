# 👨‍💻 Seyedfarnam Niroomand (Farnam)

- **Student ID:** 2509015231
- **GitHub:** [Farnam-N](https://github.com/Farnam-N)
- **Project:** [ThreeWay Pay Guard README](../README.md)

> ℹ️ One team member pushed the whole project to GitHub at once, so the commit history does not show who wrote what. **This file is the record of the code I wrote.**

---

## 📋 My files

| Part | File | What it does |
|------|------|--------------|
| Models | [`app/models/documents.py`](../app/models/documents.py) | Supplier, document lines, the Document hierarchy, the Invoice state machine |
| Models | [`app/models/__init__.py`](../app/models/__init__.py) | exports the model classes |
| Database | [`app/database/migrations.py`](../app/database/migrations.py) | safe upgrade of a version-1 database, no data lost |
| Rules | [`app/rules/checks.py`](../app/rules/checks.py) | the 6 business rules |
| Repositories | [`app/repositories/alert_repository.py`](../app/repositories/alert_repository.py) | alerts and their delivery rows ↔ database |
| Repositories | [`app/repositories/audit_repository.py`](../app/repositories/audit_repository.py) | append-only audit log |
| Notifications | [`app/notifications/telegram.py`](../app/notifications/telegram.py) | Telegram Bot API client and the Telegram channel |
| Services | [`app/services/notification_settings.py`](../app/services/notification_settings.py) | backend of the Settings → Notifications page |
| Web API | [`app/web/serializers.py`](../app/web/serializers.py) | domain objects → JSON for React |
| Web API | [`run_web.py`](../run_web.py) | starts the web app |
| Web UI | [`frontend/src/pages/Dashboard.jsx`](../frontend/src/pages/Dashboard.jsx) | the Dashboard page |
| Web UI | [`frontend/src/pages/InvoiceDetail.jsx`](../frontend/src/pages/InvoiceDetail.jsx) | one invoice: the 3-way check, decisions, payment, history |
| Tests | [`tests/test_models.py`](../tests/test_models.py) | unit tests for the domain objects |
| Tests | [`tests/test_notification_settings.py`](../tests/test_notification_settings.py) | Settings page backend, with fake Telegram and SMTP |
| Docs | [`docs/oop.md`](../docs/oop.md) | UML class diagram and the OOP pillars |
| Docs | [`docs/roadmap.md`](../docs/roadmap.md) | future work in detail |
| Docs | [`contributions/SEYEDFARNAM_NIROOMAND_2509015231_Farnam-N.md`](SEYEDFARNAM_NIROOMAND_2509015231_Farnam-N.md) | this file: the record of what I wrote |

---

## 🔍 What I wrote, file by file

### 📄 `app/models/documents.py`

Supplier and lines:
- [`Supplier` (dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L25-L56) · lines 25–56
- [`Supplier.bank_changed_within()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L35-L39) · lines 35–39 and [`bank_hold_days_left()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L41-L44) · lines 41–44
- [`Supplier.normalize_name()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L47-L52) · lines 47–52 and [`normalize_email()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L55-L56) · lines 55–56
- [`DocumentLine` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L60-L71) · lines 60–71, with `__post_init__()` validation at lines 67–71
- [`PricedLine(DocumentLine)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L74-L83) · lines 74–83, with the `amount` property at lines 82–83

Documents:
- [`Document` (abstract)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L87-L122) · lines 87–122: `__init__()` 92–103, `lines` 106–108, `line_for()` 110–111, `quantity_of()` 113–115, abstract `summary()` 118–119
- [`PricedDocument(Document)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L125-L133) · lines 125–133: the `total` property
- [`PurchaseOrder(PricedDocument)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L136-L148) · lines 136–148, with `price_of()` at 143–145
- [`GoodsReceipt(Document)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L151-L160) · lines 151–160

Status and the state machine:
- [`InvoiceStatus` (enum)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L163-L175) · lines 163–175, with `is_open` at 173–175
- [`Decision` (enum)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L178-L196) · lines 178–196: `severity`, `label`, `status()`
- [`_build_transitions()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L199-L205) · lines 199–205
- [`Invoice(PricedDocument)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L208-L289) · lines 208–289
- [`Invoice._move_to()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L234-L238) · lines 234–238 and [`_require_open()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L240-L245) · lines 240–245
- [`apply_decision()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L247-L250) · 247–250, [`require_recheck()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L252-L255) · 252–255, [`mark_rejected()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L257-L259) · 257–259, [`reopen()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L261-L264) · 261–264, [`mark_paid()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L266-L270) · 266–270
- [`Invoice.change_price()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L272-L286) · lines 272–286 and [`normalize_number()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L226-L228) · lines 226–228

**How it works:** an `Invoice` keeps its status in the private `_status`. It can only change through methods like `apply_decision()` or `mark_paid()`, and each one goes through `_move_to()`, which checks the `_ALLOWED` table built by `_build_transitions()`. So a held invoice can never become `PAID`, `PAID` is final, and `REJECTED` can only go back through `reopen()`. `change_price()` returns the old price and moves the invoice to `RECHECK`, so it must be checked again before payment. `Document` checks that a document has a number, at least one line, and no item twice. `normalize_name()` removes punctuation and words like "Ltd." and "Şti.", so "Anadolu Packaging Ltd." and "anadolu packaging" are seen as the same supplier.

**Used by:** the rules (`checks.py`), every repository that builds objects, `PayGuardService`, `validators.py`, `serializers.py` and the CLI.

**Tests:** `test_models.py`: `test_new_invoice_is_not_checked`, `test_decision_sets_status`, `test_only_ready_invoice_can_be_paid`, `test_paid_invoice_is_final`, `test_price_change_requires_recheck_and_returns_old_price`, `test_rejected_invoice_stays_rejected_until_reopened`, `test_status_cannot_be_set_from_outside`, `test_invoice_number_normalisation`, `test_supplier_name_normalisation`, `test_bank_hold_boundaries`.

### 📦 `app/models/__init__.py`

Re-exports `Decision`, `Document`, `DocumentLine`, `GoodsReceipt`, `Invoice`, `InvoiceStatus`, `Money`, `PricedLine`, `PurchaseOrder` and `Supplier` (lines 1–6), so the rest of the app can write `from app.models import Invoice, Money`.

### 🔁 `app/database/migrations.py`

- [`CURRENT_VERSION = 2`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/migrations.py#L11) · line 11
- [`_V1_TO_V2` (SQL)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/migrations.py#L14-L81) · lines 14–81: new columns, and rebuilt tables whose `CHECK` rules changed
- [`_V1_DATA` (SQL)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/migrations.py#L83-L105) · lines 83–105: moves old data
- [`schema_version()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/migrations.py#L108-L109) · lines 108–109
- [`migrate()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/database/migrations.py#L112-L135) · lines 112–135

**How it works:** the version number is stored in SQLite's `PRAGMA user_version`. If tables exist but the version is 0, it is a version-1 database. `migrate()` then adds columns, rebuilds tables (SQLite can't change a `CHECK` with `ALTER`), runs `schema.sql` to create any missing table, and moves old data: old events go to `audit_log`, paid invoices get a `payments` row, and checked invoices are set to `RECHECK` so the corrected rules run before any payment. It runs `PRAGMA foreign_key_check` at the end and rolls back on any problem. **Nothing is deleted.**

**Used by:** `Database.init_schema()` (so `init-db`, `open_service()` and `create_app()` all upgrade an old database).

**Tests:** `test_migration.py`: `test_v1_database_is_upgraded_without_losing_data`, `test_upgrade_twice_does_nothing`.

### ⚖️ `app/rules/checks.py`

Shared parts:
- [`CheckResult` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L17-L26) · lines 17–26
- [`MatchContext` (dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L29-L48) · lines 29–48, with [`received_quantity()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L42-L43) 42–43 and [`already_billed()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L45-L48) 45–48
- [`MatchCheck` (abstract)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L51-L69) · lines 51–69: abstract `run()` 61–62, helpers `_ok()` 64–65 and `_result()` 67–69

The 6 rules:

| # | Rule | Class · lines | `run()` · lines |
|---|------|---------------|-----------------|
| 1 | Quantity (cumulative) | [`QuantityCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L72-L126) 72–126 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L87-L126) 87–126 |
| 2 | Price 2% / 5% | [`PriceToleranceCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L129-L165) 129–165 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L140-L165) 140–165 |
| 3 | Duplicate | [`DuplicateCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L168-L205) 168–205 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L183-L205) 183–205 (+ [`_entered_before()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L179-L181) 179–181) |
| 4 | Bank account change | [`BankChangeCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L208-L227) 208–227 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L215-L227) 215–227 |
| 5 | Shared IBAN | [`SharedBankAccountCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L230-L245) 230–245 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L236-L245) 236–245 |
| 6 | Large amount | [`LargePaymentCheck`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L248-L259) 248–259 | [`run()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L254-L259) 254–259 |

- [`default_checks()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L262-L265) · lines 262–265: the 6 rules in display order

**How it works:** every rule extends `MatchCheck` and has the same `run(ctx)` method that returns a `CheckResult` (decision, reason, next step, money at risk). `QuantityCheck` is a real three-way check: for each item, *payable = min(ordered, received) − already billed on other invoices*; billing more is HOLD, billing less is a partial invoice and is fine. `PriceToleranceCheck` compares with the **exact** percent (`percent_above(exact=True)`), so 2.004% is never treated as 2%; the rounded percent is only for the text. `DuplicateCheck` only flags the **later** copy, so the original stays payable. The limits (2%, 5%, 14 days, 7 days, 100,000 TL) come from `Settings`, not from the code.

**Used by:** `MatchEngine` (`engine.py`) runs them; `PayGuardService.__init__()` calls `default_checks()`; `PayGuardService.build_context()` fills the `MatchContext`.

**Tests:** `test_services.py`: `test_quantity_table` (7 cases), `test_quantity_is_cumulative_across_invoices`, `test_price_tolerance_boundaries` (2.00 / 2.01 / 5.00 / 5.01 %), `test_price_limits_use_the_unrounded_percent`, `test_same_amount_is_flagged_even_when_the_earlier_invoice_is_on_hold`, `test_bank_hold_ends_after_14_days`, `test_shared_iban_needs_manager_and_reason`. `test_models.py`: `test_bank_hold_boundaries`.

### 🚨 `app/repositories/alert_repository.py`

- [`AlertData` (frozen dataclass)](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L9-L22) · lines 9–22
- [`AlertRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L25-L87) · lines 25–87
- [`raise_or_update()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L26-L40) · lines 26–40
- [`open_keys()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L42-L44) · 42–44, [`resolve()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L46-L50) · 46–50
- [`add_delivery()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L52-L55) · 52–55, [`update_delivery()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L57-L59) · 57–59
- [`list()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L61-L84) · lines 61–84, [`count_open()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/alert_repository.py#L86-L87) · 86–87

**How it works:** `raise_or_update()` looks for an `OPEN` alert with the same `risk_key`. If there is one, it only updates the text and returns `False` (not new); if not, it inserts a new alert and returns `True`. A unique index in the schema (`ux_alerts_open_risk`) also stops two open alerts for one risk. `list()` joins invoices, suppliers and purchase orders so each alert knows its invoice number and supplier name, and adds the delivery rows of each alert. Delivery details are cut to 500 characters.

**Used by:** `AlertService` (`raise_alert()`, `resolve_others()`, `notify()`), `PayGuardService` (`recheck_all()`, `dashboard()`, `invoice_details()`), `api.alerts()` and the CLI `alerts` command.

**Tests:** `test_services.py`: `test_repeated_check_does_not_duplicate_alerts`, `test_alert_is_resolved_when_problem_is_fixed`, `test_failed_delivery_is_recorded_as_failed`. `test_cli.py`: `test_report_json_and_alerts`.

### 📜 `app/repositories/audit_repository.py`

- [`AuditRepository`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/audit_repository.py#L8-L25) · lines 8–25
- [`add()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/audit_repository.py#L9-L15) · lines 9–15
- [`for_entity()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/audit_repository.py#L17-L21) · lines 17–21 and [`recent()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/repositories/audit_repository.py#L23-L25) · lines 23–25

**How it works:** the audit log is **append-only**: there is no update or delete method on purpose. `add()` saves the entity, the event, the user and the role (or `system`), the old and new value, the reason and the result status. Long values are cut to 300 characters. `for_entity()` gives the history of one invoice for the invoice page.

**Used by:** `PayGuardService` (every action), `AuthService` (accounts and logins), `NotificationSettingsService._audit()`, `api.audit()` and the CLI `audit` command.

**Tests:** `test_services.py`: `test_every_action_is_audited_with_user`, `test_price_change_needs_reason_and_is_audited`. `test_notification_settings.py`: `test_secrets_are_write_only_and_audit_has_no_values`.

### ✈️ `app/notifications/telegram.py`

- [`TelegramError`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L13-L14) · lines 13–14
- [`TelegramBotApi`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L17-L62) · lines 17–62
- [`TelegramBotApi.call()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L26-L47) · lines 26–47 and [`_safe()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L49-L50) · lines 49–50
- [`get_me()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L52-L53) · 52–53, [`get_updates()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L55-L56) · 55–56, [`get_chat()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L58-L59) · 58–59, [`send_text()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L61-L62) · 61–62
- [`TelegramChannel(NotificationChannel)`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L65-L80) · lines 65–80: `is_configured()` 74–75, `_send()` 77–80

**How it works:** `call()` sends one HTTPS POST to the Bot API with the standard library (`urllib`), so no extra package is needed. It turns every failure into a clear `TelegramError`: 401/404 = wrong token, 409 = the bot has a webhook, network problems = "Cannot reach Telegram". `_safe()` removes the token from any error text, so the token never shows up on screen or in the database. The timeout is 3 seconds, so a click never waits long. `TelegramChannel._send()` adds ⛔ for HOLD or ⚠️ for ASK MANAGER and returns the Telegram message id.

**Used by:** `channels_from_settings()` (`notifications/__init__.py`) and `NotificationSettingsService` (token check, connect, test message).

**Tests:** `test_notification_settings.py`: `test_bot_api_errors_are_clear_and_never_show_the_token`, `test_wrong_token_is_refused_and_nothing_is_saved`, `test_connect_saves_the_group_chat_and_says_hello`. `test_services.py`: `test_notification_timeouts_are_short`, `test_no_channel_configured_never_claims_sent`.

### ⚙️ `app/services/notification_settings.py`

- [`TEST_MESSAGE`, `WELCOME`, `_TOKEN`, `CODE_SECONDS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L23-L28) · lines 23–28
- [`NotificationSettingsService`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L31-L180) · lines 31–180
- [`status()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L44-L51) · 44–51 and [`telegram_details()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L53-L67) · 53–67
- [`save_telegram_token()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L70-L84) · lines 70–84
- [`start_connect()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L86-L99) · 86–99 and [`poll_connect()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L101-L125) · 101–125
- [`send_telegram_test()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L127-L131) · 127–131
- [`save_email()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L134-L158) · 134–158 and [`send_email_test()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L160-L171) · 160–171
- [`_save()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L174-L176) · 174–176, [`_audit()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L178-L180) · 178–180, [`_chat_title()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/services/notification_settings.py#L183-L185) · 183–185

**How it works:** every method first calls `actor.require(Permission.MANAGE_SETTINGS)`, so only managers can use it. `save_telegram_token()` checks the token format, asks Telegram `getMe` to prove it works, and only then saves it; a new token also clears the old chat. `start_connect()` makes a random one-time code that lives 10 minutes; `poll_connect()` looks for `/start <code>` in the bot's new messages, saves that chat id and sends a welcome message. `_save()` writes `.env` (with `save_env()` from `config.py`) and swaps the new values into `LiveSettings`, so no restart is needed. **Secrets are write-only:** `status()` only says *set / not set*, and `_audit()` records *which* setting changed, never the value. For Gmail, spaces in the App Password are removed.

**Used by:** the notification routes in `app/web/api.py` (one instance per request, created in `app/web/__init__.py`); the CLI `notify-test` uses its `TEST_MESSAGE`.

**Tests:** all of `test_notification_settings.py` (see below).

### 🔄 `app/web/serializers.py`

- [`money()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L10-L11) · 10–11, [`kurus()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L14-L15) · 14–15
- [`user()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L18-L20) · 18–20, [`supplier()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L23-L26) · 23–26
- [`purchase_order()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L29-L33) · 29–33, [`receipt()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L36-L38) · 36–38, [`invoice()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L41-L46) · 41–46
- [`history()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L49-L54) · 49–54, [`alert()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L57-L61) · 57–61, [`outcome()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/web/serializers.py#L64-L73) · 64–73

**How it works:** each function turns one domain object into a plain dict that `jsonify` can send. Money is always sent as `{"kurus": 5350, "text": "53.50 TL"}`, so React never does money maths with floats. `history()` drops the internal `fingerprint`. `alert()` adds `preview` (the exact message text) only when a channel was `NOT_CONFIGURED`; the Alerts page shows it as "Show the message that would have been sent".

**Used by:** every route in `app/web/api.py`.

**Tests:** `test_web.py` (every response passes through it); `test_notification_settings.py`: `test_alert_shows_the_message_text_when_no_channel_is_set_up`.

### ▶️ `run_web.py`

The `__main__` block at [lines 8–20](https://github.com/PythonHubb/threeway-pay-guard/blob/main/run_web.py#L8-L20). It reads `--db` and `--port` (default 5000) with `argparse`, calls `create_app()`, and prints the link. If the database is not set up, it prints the error and exits with code 1 instead of a traceback. It runs on `127.0.0.1` only and with `debug=False`.

**Used by:** `start.bat` and `start.command`; people can also run `python run_web.py` by hand.

### 📊 `frontend/src/pages/Dashboard.jsx`

- [`MONTHS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Dashboard.jsx#L4) · line 4
- [`MonthChart()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Dashboard.jsx#L6-L26) · lines 6–26: stacked bars (held / not held) per month
- [`CARDS`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Dashboard.jsx#L29-L34) · lines 29–34: the 4 status cards
- [`Dashboard()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/Dashboard.jsx#L36-L100) · lines 36–100

**API routes:** `GET /api/dashboard`.

**What the user can do:** see the 4 cards (On hold, Needs approval, Ready to pay, Paid) with count and total, and click a card to open the invoice list filtered by that status. See chips for *not checked*, *need a new check*, *rejected* and *open alerts*. Click a row in the **work queue** to open the invoice. Read the **latest open alert** with its next step, and the **invoices per month** chart. Buttons: **Add receipt** and **New invoice**. The chart is drawn with plain `div`s (no chart library) and has an `aria-label`.

### 🧾 `frontend/src/pages/InvoiceDetail.jsx`

- [`diffClass()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L5-L10) · lines 5–10: red above 5%, yellow above 2%
- [`DecisionPanel()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L12-L37) · lines 12–37: the PAY / ASK MANAGER / HOLD banner, the 6 rule results and alert delivery
- [`InvoiceDetail()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L39-L215) · lines 39–215, with:
  - [`act`, `runCheck`, `changePrice`, `manage`, `pay`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L47-L60) · lines 47–60
  - [the payment card](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L91-L99) · lines 91–99 and [the manager decision card](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L101-L115) · lines 101–115
  - [the three documents table](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L117-L149) · lines 117–149
  - [the price correction form](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L153-L165) · lines 153–165
  - [check history, alert, approvals, supplier and audit trail](https://github.com/PythonHubb/threeway-pay-guard/blob/main/frontend/src/pages/InvoiceDetail.jsx#L166-L210) · lines 166–210

**API routes:** `GET /api/invoices/<number>`, `POST /api/invoices/<number>/match`, `/price`, `/approve`, `/reject`, `/reopen`, `/pay`.

**What the user can do:** press **Run 3-way check**; see the three documents side by side (ordered, PO price, received, billed before, billed now, billed price, difference); **correct a billed price** with a reason; **mark as paid** (only when Ready to pay); and, as a manager, **approve / reject / reopen** with a reason. The page shows warnings for *Not checked*, *Requires recheck*, *Rejected* and the bank-change security hold. The **Approve** button only appears for `NEEDS_APPROVAL`, so a HOLD can't be approved from the UI either. After every action the page reloads its data, so the history and the audit trail are always current.

### 🧪 `tests/test_models.py`

Helper: [`make_invoice()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L12-L13) · lines 12–13. No database is used in this file.

| Test | Lines | Checks |
|------|-------|--------|
| [`test_money_is_exact_in_kurus`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L17-L20) | 17–20 | exact kuruş maths |
| [`test_money_rejects_bad_text`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L23-L25) | 23–25 | bad input |
| [`test_money_rejects_huge_amounts`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L28-L30) | 28–30 | max amount |
| [`test_new_invoice_is_not_checked`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L34-L35) | 34–35 | starts as RECEIVED |
| [`test_decision_sets_status`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L41-L44) | 41–44 | PAY / ASK / HOLD → status (parametrized) |
| [`test_only_ready_invoice_can_be_paid`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L47-L53) | 47–53 | state machine |
| [`test_paid_invoice_is_final`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L56-L65) | 56–65 | PAID is final |
| [`test_price_change_requires_recheck_and_returns_old_price`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L68-L75) | 68–75 | `change_price()` |
| [`test_rejected_invoice_stays_rejected_until_reopened`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L78-L85) | 78–85 | reject / reopen |
| [`test_status_cannot_be_set_from_outside`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L88-L91) | 88–91 | encapsulation |
| [`test_invoice_number_normalisation`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L94-L95) | 94–95 | `AP-3301` = `ap 3301` |
| [`test_staff_cannot_approve_but_manager_can`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L99-L106) | 99–106 | roles and permissions |
| [`test_iban_checksum`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L110-L115) | 110–115 | mod-97 check |
| [`test_generated_demo_ibans_are_valid`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L118-L120) | 118–120 | demo IBANs |
| [`test_quantity_has_an_upper_limit`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L123-L129) | 123–129 | max quantity |
| [`test_reason_must_be_meaningful`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L132-L135) | 132–135 | reason length |
| [`test_supplier_name_normalisation`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L140-L141) | 140–141 | "Ltd." etc. ignored (parametrized) |
| [`test_bank_hold_boundaries`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_models.py#L144-L149) | 144–149 | day 13 / 14 of the hold |

### 🧪 `tests/test_notification_settings.py`

Fakes and fixtures (no network, no real `.env`): [`FakeTelegram`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L24-L50) · lines 24–50, [`FakeSMTP`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L53-L75) · lines 53–75, the fixtures [`tg`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L78-L82) · 78–82, [`smtp`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L85-L89) · 85–89, [`env`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L92-L94) · 92–94 and [`web`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L97-L110) · 97–110, [`connect()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L113-L119) · 113–119, [`env_values()`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L122-L124) · 122–124. The token and App Password in this file are fake.

| Test | Lines | Checks |
|------|-------|--------|
| [`test_save_env_keeps_comments_and_other_lines`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L128-L134) | 128–134 | `.env` comments kept |
| [`test_save_env_creates_missing_env_file_owner_only`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L137-L142) | 137–142 | new `.env` file |
| [`test_save_env_refuses_a_value_with_a_newline`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L145-L148) | 145–148 | no injected lines |
| [`test_bot_api_errors_are_clear_and_never_show_the_token`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L152-L165) | 152–165 | `TelegramBotApi.call()` errors |
| [`test_wrong_token_is_refused_and_nothing_is_saved`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L169-L179) | 169–179 | token checked first |
| [`test_connect_saves_the_group_chat_and_says_hello`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L182-L205) | 182–205 | connect flow + welcome |
| [`test_new_bot_token_clears_the_old_chat`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L208-L214) | 208–214 | chat cleared |
| [`test_connect_code_expires_after_ten_minutes`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L217-L228) | 217–228 | 10-minute code |
| [`test_status_needs_no_network_and_details_report_offline`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L231-L242) | 231–242 | works offline |
| [`test_saved_settings_are_used_at_once_without_restart`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L245-L253) | 245–253 | `LiveSettings` |
| [`test_email_settings_save_keep_password_and_send_test`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L257-L273) | 257–273 | email save + test |
| [`test_email_settings_are_validated`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L276-L280) | 276–280 | input checks |
| [`test_secrets_are_write_only_and_audit_has_no_values`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L284-L296) | 284–296 | secrets never returned |
| [`test_only_managers_can_change_notification_settings`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L299-L305) | 299–305 | staff 403 |
| [`test_settings_writes_need_the_csrf_token`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L308-L311) | 308–311 | CSRF |
| [`test_alert_shows_the_message_text_when_no_channel_is_set_up`](https://github.com/PythonHubb/threeway-pay-guard/blob/main/tests/test_notification_settings.py#L315-L325) | 315–325 | alert preview |

### 📚 Docs

- **`docs/oop.md`:** the UML class diagram, the four OOP pillars with the reason for each, and other concepts used (dataclasses, enums, context managers).
- **`docs/roadmap.md`:** 5 future work items (configurable rules, per-user notifications, digest, SaaS, small items), each with the problem, design, the code it builds on, risks and size.
- **This contribution file:** the record of which files I wrote and how they work.

---

## 🧠 OOP in my files

| Concept | Where |
|---------|-------|
| **Abstraction** | `Document(ABC)` with abstract `summary()` ([documents.py:87](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L87-L119)); `MatchCheck(ABC)` with abstract `run()` ([checks.py:51](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/rules/checks.py#L51-L62)) |
| **Inheritance** | `Document` → `PricedDocument` → `PurchaseOrder` / `Invoice`; `Document` → `GoodsReceipt`; `DocumentLine` → `PricedLine` ([documents.py:74](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L74-L75)); 6 rule classes extend `MatchCheck`; `TelegramChannel(NotificationChannel)` ([telegram.py:65](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L65)); `AlertRepository(Repository)`, `AuditRepository(Repository)` |
| **Polymorphism** | each rule has its own `run()`; each document has its own `summary()` ([PurchaseOrder](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L147-L148), [GoodsReceipt](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L158-L160), [Invoice](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L288-L289)); `TelegramChannel._send()` overrides the abstract method |
| **Encapsulation** | `Invoice._status` + `_move_to()` + `_ALLOWED` ([documents.py:212](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L212), [234](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L234-L238)); `Document._lines` with a read-only tuple property ([documents.py:106](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L106-L108)); the private `_token` in `TelegramBotApi` and `TelegramChannel` |
| **Composition** | `TelegramChannel` has a `TelegramBotApi` ([telegram.py:72](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/notifications/telegram.py#L72)); `NotificationSettingsService` has an `AuditRepository` and `LiveSettings` |
| **Enums** | `InvoiceStatus` and `Decision` (both `str, Enum`), with properties `is_open`, `severity`, `label` ([documents.py:163](https://github.com/PythonHubb/threeway-pay-guard/blob/main/app/models/documents.py#L163-L196)) |
| **Dataclasses** | `Supplier`, `DocumentLine` / `PricedLine` (frozen), `CheckResult` (frozen), `MatchContext`, `AlertData` (frozen) |
| **Static / class-level** | `@staticmethod normalize_name()`, `normalize_number()`, `_entered_before()`; class attributes `kind`, `name`, `code` |

---

## 🎤 What I can explain in the defense

- How the cumulative `QuantityCheck` works (*payable = min(ordered, received) − already billed*) and why 250 received for 100 ordered is still HOLD.
- Why `PriceToleranceCheck` compares with the exact percent but shows a rounded one (the 2.004% case).
- How the `Invoice` state machine (`_status`, `_ALLOWED`, `_move_to()`) makes wrong steps impossible, like paying a held invoice.
- How the Telegram connect flow works: token check with `getMe`, one-time code, `/start <code>`, welcome message, and why the token never appears in errors or responses.
- How the version-1 → version-2 migration keeps all data (`PRAGMA user_version`, rebuilt tables, `RECHECK`).
