# Requirements traceability matrix

Sources: **W11** = professor's Week 11 slide · **Board** = professor's whiteboard (bonus) · **Group** = our own team requirements · **V2** = the improvement prompt after manual testing (section numbers in brackets).

| Requirement | Source | Implementation | Verification | Status |
|---|---|---|---|---|
| Argument-based CLI (not an `input()` menu) | W11 | `app/cli/main.py` `build_parser()`, `run()` | `tests/test_cli.py` | Implemented and verified |
| Persistent data | W11 | `app/database/`, `app/repositories/` | CLI tests (each command is a new run), migration test | Implemented and verified |
| Name the engine + workload | W11 | `README.md`, `docs/database.md` | presentation | Implemented (oral) |
| Follow a link between two records | W11 | `invoice show`, `invoice_details()` | `test_cli.py`, web detail tests | Implemented and verified |
| A business rule / an input that changes the decision | W11 | 6 `MatchCheck` rules; `change_invoice_price` | `test_price_tolerance_boundaries`, `test_check_and_price_change_flow` | Implemented and verified |
| An alert + the user's next step | W11 | `AlertService`, `AlertMessage` | `test_repeated_check_does_not_duplicate_alerts` | Implemented and verified |
| Cumulative three-way quantity check, over-billing, impact | V2 (2) | `QuantityCheck`, `MatchContext.already_billed` | `test_quantity_table` + 6 more | Implemented and verified |
| Receipt form: ordered / received / remaining / excess / projected, warnings, no autofill | V2 (3) | `PurchaseOrders.jsx`, `add_receipt`, `po_summary` | service + web tests; browser check | Implemented and verified |
| Automatic re-validation, RECHECK state, pay re-verifies | V2 (4) | `revalidate`, `require_recheck`, `pay` | `test_payment_rechecks_data_first`, receipt/price/bank tests | Implemented and verified |
| Login, password hashing, sessions, logout, roles enforced in backend, reasons, audit | V2 (5) | `auth_service.py`, `user.py`, `web/__init__.py`, CLI `login` | `test_auth.py`, `test_staff_gets_403…`, `test_commands_need_login` | Implemented and verified |
| Approval persistence, invalidation on change, persistent rejection, reopen, approval ≠ paid | V2 (6) | `approvals` table, `fingerprint`, `approve/reject/reopen` | 4 approval tests | Implemented and verified |
| Bank change: immediate hold, old/new IBAN, user, days left, no bypass, paid untouched, boundaries | V2 (7) | `change_supplier_bank`, `supplier_bank_changes`, `BankChangeCheck` | 13/14/15-day tests + 4 more | Implemented and verified |
| Automatic supplier IDs | V2 (8) | `SupplierRepository.next_code` | `test_supplier_codes_are_generated` | Implemented and verified |
| Duplicate supplier detection with normalisation | V2 (9) | `normalize_name`, `find_similar_suppliers` | 4 tests | Implemented and verified |
| Duplicate IBAN + manager exception; IBAN checksum | V2 (10) | `validators.iban`, `_check_iban_free`, `SharedBankAccountCheck` | 3 tests | Implemented and verified |
| Existing-invoices preview, no autofill | V2 (11) | `NewInvoice.jsx`, PO summary API | browser check | Implemented and verified (manual) |
| Early duplicate invoice-number warning + backend block | V2 (12) | `/api/invoices/check-number`, `add_invoice` | 3 tests | Implemented and verified |
| Price change: reason, document ref, old/new, user, revalidation, approval invalidation | V2 (13) | `change_invoice_price` | 3 tests | Implemented and verified |
| Lifecycle states; secure, concurrency-safe payment with history | V2 (14) | `InvoiceStatus`, `pay` (`BEGIN IMMEDIATE`), `payments` | 4-thread test + 5 more | Implemented and verified |
| PO-dependent item autocomplete with keyboard; backend check | V2 (15) | `ItemPicker`, `add_receipt`/`add_invoice` checks | backend tests; browser check | Implemented and verified |
| Clickable dashboard cards → filtered lists | V2 (16) | `Dashboard.jsx`, `Invoices.jsx`, hash query router | `test_dashboard_counts_and_filtered_list`; browser | Implemented and verified |
| Alert de-duplication, open/resolved | V2 (17) | `risk_key`, partial unique index, `resolve_others` | 2 tests | Implemented and verified |
| Risk alerts with type, severity, impact, next step, status | V2 (18) | `alerts` table, `Alerts.jsx` | service tests; browser | Implemented and verified |
| Notification states PENDING/SENT/FAILED/NOT_CONFIGURED, never claim delivery | V2 (19) | `AlertService.notify`, channels | 3 tests | Implemented and verified |
| Turn notifications on in the app (no `.env` editing): Telegram wizard (token check, one-time connect link, test), email with Gmail preset and test, manager only, secrets write-only, no restart | Group | `NotificationSettingsService`, `TelegramBotApi`, `save_env` / `LiveSettings`, `Settings.jsx`, `/api/settings/notifications/*` | `tests/test_notification_settings.py` (16 tests); by hand with a real bot + Gmail | **Verified live on 2026-11-27** (private chat connect, INV-3301 → Telegram + Email `SENT`, no restart) |
| Show the message text when a channel is not set up | Group | `AlertService.message_for`, `serializers.alert` (`preview`), `Alerts.jsx` | `test_alert_shows_the_message_text_when_no_channel_is_set_up`; browser | Implemented and verified |
| Real external notification delivery | Group | `TelegramChannel`, `EmailChannel` | `notify-test` + INV-3301 alert with the team's `.env` | **Verified live on 2026-11-27** (Telegram group + Gmail, both `SENT`) |
| Audit trail | V2 (20) | `audit_log`, `AuditRepository` | `test_every_action_is_audited_with_user` | Implemented and verified |
| Backend validation, atomic multi-line saves | V2 (21) | services + transactions | `…nothing_is_half_saved`, 403 test | Implemented and verified |
| Keep OOP and the argparse CLI | V2 (22–23) | see `docs/oop.md` | `test_models.py`, `test_cli.py` | Implemented and verified |
| Each person creates their own account and password; manager approves sign-ups; change / reset password | Team feedback | `AuthService.create_first_manager / register / approve_account`, `Login.jsx`, `Users.jsx`, `Account.jsx` | 5 web tests, 2 auth tests, browser check | Implemented and verified |
| Double-click start | Team feedback | `start.bat`, `start.command` | `start.command` on a clean copy; `start.bat` not run (no Windows here) | Implemented; Windows file needs a check by the team |
| Automated tests for all of the above | V2 (24) | `tests/` (137 tests) | `python -m pytest -q` → 137 passed | Implemented and verified |
| Migration keeps data, flags duplicates; seed/reset separate | V2 (28) | `migrations.py`, `init-db` | `test_migration.py`, seed refusal test | Implemented and verified |
| React frontend (bonus), light/dark mode | Board / Group | `frontend/src/`, build in `app/web/static/` | browser check, screenshots | Implemented and verified (manual) |
| SQL injection / CSRF / XSS protections | Group | `?` params, CSRF check, React escaping | CSRF tests | Implemented and verified |
| No secrets in the repo | Group / V2 | `.gitignore`, `.env.example` (values empty), random demo passwords; Settings API never returns a secret | manual review; `test_secrets_are_write_only_and_audit_has_no_values` | Implemented and verified |
| Contribution files and genuine commits by each member | Professor | `contributions/`, team commit plan | n/a | **Requires each member's own action** |
