# Bug-fix report (version 2)

The team tested version 1 by hand and found the problems below. For each one: what was wrong, why, which files changed, what we did, what should happen now, and the test that proves it. All tests listed were **run and passed** (`121 passed` after fix 26; `137 passed` after the notification-settings feature, see [features.md](features.md)).

---

## 1. Quantity check was not a real three-way check

- **Problem:** 100 ordered, 250 received, 250 billed → the app said **PAY**. A second invoice for the same goods was also PAY.
- **Root cause:** `QuantityCheck` only compared *billed ≤ received* for this one invoice. It ignored the ordered quantity and quantities already billed on other invoices of the same order.
- **Files:** `app/rules/checks.py` (`QuantityCheck`, `MatchContext.po_invoices`, `already_billed()`), `app/services/payguard.py` (`build_context`).
- **Fix:** per item, *payable = min(ordered, received) − already billed* on earlier or paid (not rejected) invoices of the same PO. Anything above it is HOLD, with the number of units and the **money at risk**. Partial invoices are allowed. Over-delivery is mentioned in the reason. A manager approval can't override it; the only authorised way is a **PO amendment** by a manager (`po amend`, with a reason).
- **Expected:** 100/250/250 → HOLD, "250 unit(s) not authorised… 1,500.00 TL at risk". 60 + 40 → both PAY, then +1 → HOLD.
- **Tests:** `test_quantity_table` (7 cases), `test_quantity_is_cumulative_across_invoices`, `test_the_reported_bug_250_received_twice_billed`, `test_over_billing_reports_money_at_risk`, `test_rejected_invoice_does_not_count_as_billed`, `test_manager_cannot_approve_away_a_quantity_hold`, `test_po_amendment_is_the_authorised_way` → **passed**.

## 2. Receipt form allowed silent over-delivery and pre-filled the ordered quantity

- **Problem:** choosing a PO filled in the ordered quantity, so staff could save it without counting. Receiving more than ordered gave no warning.
- **Root cause:** the React form copied PO lines into the receipt; the backend had no over-delivery check.
- **Files:** `frontend/src/pages/PurchaseOrders.jsx` (`ReceiptPreview`), `frontend/src/components/ui.jsx` (`ItemPicker`, `LinesEditor`), `app/services/payguard.py` (`add_receipt`, `po_summary`), `app/web/api.py` (`/purchase-orders/<n>/summary`), `app/cli/main.py`.
- **Fix:** nothing is pre-filled. A live table shows ordered / received before / still expected / this receipt / after saving, red when above the order, with a plain warning. The backend checks every item is on the PO, records the real quantity, returns a warning, raises an OVERDELIVERY alert (with the value of the extra goods), keeps the ordered quantity unchanged, and re-checks the PO's open invoices.
- **Expected:** `receipt add --po PO-118 --line BOX-A:150` → saved + `WARNING … over-delivery of 150`.
- **Tests:** `test_over_delivery_is_recorded_flagged_and_order_unchanged`, `test_receipt_item_must_be_on_the_order`, `test_new_receipt_rechecks_waiting_invoices`, `test_over_delivery_warning_in_cli`, `test_po_summary_and_receipt_warning` → **passed**. UI checked in the browser.

## 3. Decisions went stale after changes (no automatic re-validation)

- **Problem:** after a price change, a new receipt or a bank change, the old status (e.g. READY_TO_PAY) stayed until someone pressed *check* again. The invoice could be paid with old data.
- **Root cause:** changes only updated data; the status was only computed by a manual `match`. `pay()` trusted the stored status.
- **Files:** `app/models/documents.py` (new `RECHECK` status, `require_recheck()`), `app/services/payguard.py` (`revalidate`, `recheck_all`, `refresh_changed`, `pay`), `app/web/__init__.py` (start-up check).
- **Fix:** every change marks affected open invoices `RECHECK` in the same transaction, then re-checks them and saves why (`triggered_by`). If a re-check fails, the invoice stays RECHECK (not payable). `pay()` runs the rules again inside a locked transaction and refuses if anything changed.
- **Expected:** set-price → the new decision is printed at once. Changing receipt data behind the app's back → `Payment refused: the data changed …`.
- **Tests:** `test_price_change_needs_reason_and_is_audited`, `test_new_receipt_rechecks_waiting_invoices`, `test_bank_change_holds_open_invoices_at_once`, `test_payment_rechecks_data_first` → **passed**.

## 4. No login and no roles; anyone could type any manager name

- **Problem:** the approve form had a free "manager name" field. Anyone could approve.
- **Root cause:** there was no user concept at all.
- **Files:** `app/models/user.py` (new: `Role`, `Permission`, `User`), `app/services/auth_service.py` (new), `app/repositories/user_repository.py` (new), `app/database/schema.sql` (`users`, `cli_sessions`), `app/web/__init__.py`, `app/web/api.py`, `app/cli/main.py`, `frontend/src/pages/Login.jsx`, `App.jsx`, `InvoiceDetail.jsx`, `app/database/seed.py`.
- **Fix:** login page (web) and `login` / `logout` / `whoami` (CLI). Passwords hashed with werkzeug scrypt; 5 wrong tries → 15-minute lock; same message for unknown user and wrong password. Web: new session + new CSRF token at login, `HttpOnly` + `SameSite=Strict` cookie. CLI: random token, only its hash in the DB, file in git-ignored `data/`. **Every service method checks the permission**, so the API refuses staff with `403` even without the UI. The manager name comes from the logged-in user. Every manager action needs a reason and is audited. **No shared or default passwords:** on first start the app asks the person setting it up to create the first manager account with their own password; everyone else signs up with their own password and waits until a manager approves them (Users page). Managers can change roles, turn accounts off and reset a forgotten password (one-time temporary password). Everyone can change their own password. The last manager can't be removed. `start.bat` / `start.command` start the app with a double-click.
- **Expected:** staff → `not allowed to approve invoices`; manager → approved, with their name.
- **Tests:** all of `test_auth.py` (10), `test_first_start_creates_manager_once`, `test_sign_up_waits_for_manager_approval`, `test_staff_cannot_manage_users`, `test_change_own_password`, `test_last_manager_cannot_be_removed_and_reset_password`, `test_staff_cannot_approve`, `test_staff_cannot_approve_manager_can`, `test_commands_need_login`, `test_api_needs_login`, `test_staff_gets_403_on_approve_even_through_api`, `test_csrf_token_changes_after_login` → **passed**.

## 5. Approvals were not persistent and were not tied to the data

- **Problem:** re-checking an approved invoice put it back to NEEDS_APPROVAL; or the reverse, an approval stayed valid after the price changed. Rejected invoices could be checked back to PAY.
- **Root cause:** the approval was only a status change; nothing remembered what was approved.
- **Files:** `app/repositories/approval_repository.py` (new), `schema.sql` (`approvals`), `app/services/payguard.py` (`fingerprint`, `_decide`, `approve`, `reject`, `reopen`), `app/rules/engine.py` (`with_manager_approval`).
- **Fix:** an approval is saved with a **fingerprint** (hash of invoice lines, PO lines, receipts, earlier billing, bank data and the "ask manager" reasons). A re-check with the same fingerprint keeps it (READY_TO_PAY, "approved by …"). Different fingerprint → approval invalidated with a reason, shown in the UI. Approval only covers ASK MANAGER points, never a HOLD. Rejection is a final state until a manager **reopens** with a reason. Approval ≠ payment.
- **Tests:** `test_approval_survives_a_repeated_check`, `test_price_change_invalidates_approval`, `test_rejection_is_persistent_and_reopen_needs_manager`, `test_approval_needs_a_reason_and_records_the_manager` → **passed**.

## 6. Bank account change did not affect invoices that were already checked

- **Problem:** after changing S-4's IBAN, INV-3297 stayed READY_TO_PAY and could be paid to the new account at once.
- **Root cause:** the bank rule only ran when someone re-checked; and the hold was only enforced in that rule.
- **Files:** `app/services/payguard.py` (`change_supplier_bank`), `app/repositories/supplier_repository.py` (`supplier_bank_changes`), `app/rules/checks.py` (`BankChangeCheck`), `app/models/documents.py` (`bank_hold_days_left`), UI pages.
- **Fix:** changing the IBAN (needs a reason + valid checksum) records old IBAN, new IBAN, user and time, raises a supplier alert, and **immediately re-checks every unpaid invoice** of that supplier → ON_HOLD. The hold can't be approved away, and `pay()` re-checks too. Days left are shown. Paid invoices are untouched. When 14 days pass, the start-up check / `invoice recheck` moves them on.
- **Tests:** `test_bank_change_holds_open_invoices_at_once`, `test_bank_hold_ends_after_14_days` (13 / 14 / 15 days), `test_payment_is_refused_while_bank_hold`, `test_bank_change_needs_reason_and_valid_iban`, `test_bank_hold_boundaries`, `test_bank_change_holds_invoices` (web) → **passed**.

## 7. Supplier codes were typed by hand

- **Problem:** users had to invent codes; typos and clashes were possible.
- **Fix (files: `supplier_repository.py`, `payguard.py`, CLI, `Suppliers.jsx`):** codes are generated (S-1, S-2, …), never reused, with a retry if two are created at once. The form has no code field.
- **Tests:** `test_supplier_codes_are_generated`, `test_supplier_add_gets_code_and_duplicate_blocked` → **passed**.

## 8. Duplicate suppliers could be created

- **Problem:** "Anadolu Packaging" and "ANADOLU PACKAGING LTD. ŞTİ." were two suppliers.
- **Root cause:** only the code was unique.
- **Fix (files: `documents.py` `normalize_name`, `payguard.py` `find_similar_suppliers`, `/api/suppliers/similar`, `Suppliers.jsx`, CLI `supplier check`):** names are compared without case, punctuation or company words (Ltd, Şti, A.Ş., Inc…). Same name or same email → blocked. A similar name (e.g. "Packing" vs "Packaging") → warning while typing. Existing duplicates from v1 are **flagged by an alert**, never merged or deleted.
- **Tests:** `test_duplicate_supplier_is_blocked` (2 cases), `test_similar_supplier_gives_warning`, `test_supplier_name_normalisation`, `test_v1_database_is_upgraded_without_losing_data` → **passed**.

## 9. Same IBAN for two suppliers, and IBANs were not validated

- **Fix (files: `validators.py`, `payguard.py`, `checks.py` `SharedBankAccountCheck`):** IBANs are checked for country length and the **mod-97 checksum**. A second supplier with the same IBAN is refused unless a **manager** gives a reason; the reason is saved on both suppliers and in the audit log. Without that reason, the new `Shared IBAN` rule holds their invoices.
- **Tests:** `test_iban_checksum`, `test_invalid_iban_is_refused`, `test_shared_iban_needs_manager_and_reason` → **passed**.

## 10. New-invoice form autofilled fields and showed no context

- **Problem:** choosing a PO copied the order lines into the invoice, and nothing showed what was already billed.
- **Fix (files: `NewInvoice.jsx`, `/purchase-orders/<n>/summary`):** no autofill of supplier invoice number, date or quantities. The side panel shows ordered / received / billed / left to bill per item and the invoices already entered for the PO. Item codes use the searchable PO item list (keyboard ↑ ↓ Enter); the backend refuses items not on the PO.
- **Tests:** `test_invoice_item_must_be_on_order_and_nothing_is_half_saved`, `test_po_summary_and_receipt_warning` → **passed**. UI checked in the browser.

## 11. Duplicate supplier invoice number only found after saving

- **Fix (files: `Invoice.normalize_number`, `invoice_repository.find_supplier_number`, `/api/invoices/check-number`, `NewInvoice.jsx`, `add_invoice`):** a red warning appears **while typing**. The backend refuses the same number (ignoring spaces, dashes and case) for the same supplier. If the user really must record it, they give a reason; it is saved, audited, and **held at once**. Only the later copy is flagged.
- **Tests:** `test_duplicate_supplier_invoice_number_is_blocked`, `test_duplicate_with_reason_is_saved_on_hold`, `test_duplicate_number_check` (web 409) → **passed**.

## 12. Price change had no reason or trace

- **Fix (files: `payguard.change_invoice_price`, `Invoice.change_price`, CLI `--reason --doc-ref`, `InvoiceDetail.jsx`):** reason required, optional corrected-document number, old and new price, user and resulting status are audited; the invoice is re-checked at once and any approval is invalidated. An unchanged price is refused.
- **Tests:** `test_price_change_needs_reason_and_is_audited`, `test_price_change_invalidates_approval`, `test_price_change_without_reason_is_refused_by_argparse` → **passed**.

## 13. Status names were unclear; payment was not safe

- **Fix (files: `InvoiceStatus`, `_build_transitions`, `payguard.pay`, `approval_repository` payments, `schema.sql` `payments UNIQUE(invoice_id)`):** 7 states with clear labels (Not checked, Requires recheck, On hold, Needs approval, Ready to pay, Paid, Rejected). Payment: only READY_TO_PAY, re-check inside `BEGIN IMMEDIATE`, one row in `payments` with amount, reference, user and time; the UNIQUE constraint is a second safety net.
- **Tests:** `test_payment_is_recorded_once`, `test_two_payments_at_the_same_time_only_one_wins` (4 threads → 1 payment), `test_not_checked_invoice_cannot_be_paid`, `test_only_ready_invoice_can_be_paid`, `test_paid_invoice_is_final`, `test_pay_twice` (web) → **passed**.

## 14. Item codes had to be typed from memory

- **Fix (files: `ui.jsx` `ItemPicker`):** for receipts and invoices, after choosing a PO, the item field searches the PO's items by code or name, with keyboard navigation (↑ ↓ Enter Esc) and screen-reader roles (`combobox`, `listbox`). Backend still checks the item is on the PO.
- **Tests:** backend: `test_receipt_item_must_be_on_the_order`, `test_invoice_item_must_be_on_order…` → **passed**. UI: checked in the browser with the keyboard.

## 15. Dashboard cards were not useful

- **Fix (files: `Dashboard.jsx`, `Invoices.jsx`, `App.jsx` router, `payguard.dashboard`):** four separate clickable cards — **On hold, Needs approval, Ready to pay, Paid** — each with count and total amount, linking to `#/invoices?status=…`. The invoice list reads the filter from the URL. Extra chips for Not checked, Requires recheck, Rejected and open alerts.
- **Tests:** `test_dashboard_counts_and_filtered_list` (card count = filtered list length) → **passed**. UI checked in the browser.

## 16. The same alert was created and sent again on every check

- **Root cause:** each check inserted a new alert row and sent it.
- **Fix (files: `alert_repository.py`, `alert_service.py`, `schema.sql` partial unique index):** each risk has a stable key (e.g. `invoice:12:PRICE`). A check updates the open alert instead of making a new one, and only **new** alerts are sent. When the problem is gone, the alert is **resolved** with a reason. Alerts now have type, severity, money at risk, next step and status.
- **Tests:** `test_repeated_check_does_not_duplicate_alerts`, `test_alert_is_resolved_when_problem_is_fixed`, `test_check_and_price_change_flow` (CLI: "NOT sent again") → **passed**.

## 17. Notification status could look like a success when nothing was sent

- **Fix (files: `alert_service.notify`, `alert_deliveries.status`):** a row is saved as `PENDING` before sending, then updated to `SENT`, `FAILED` (with the error) or `NOT_CONFIGURED`, each in its own transaction. Sending happens after the decision is committed, so a slow network can't undo a decision. The UI shows "No external message for this alert" when nothing was attempted.
- **Tests:** `test_failed_delivery_is_recorded_as_failed`, `test_no_channel_configured_never_claims_sent`, `test_notify_test_without_settings_does_not_claim_sent` → **passed**. **Real delivery was verified live on 2026-11-27** (Telegram group + Gmail, both `SENT`).

## 18. No audit trail of who changed what

- **Fix (files: `audit_repository.py`, `schema.sql` `audit_log`, every service method, `InvoiceDetail.jsx`, CLI `audit`):** append-only log with time, user, role, entity, event, old → new value, reason and resulting status. Old v1 events are migrated into it.
- **Tests:** `test_every_action_is_audited_with_user`, `test_price_change_needs_reason_and_is_audited`, `test_po_amendment_is_the_authorised_way` → **passed**.

## 19. Validation only in the frontend; multi-line saves were not atomic

- **Fix:** every rule is enforced in the service (role, items on PO, reasons, IBAN, duplicates, state machine). Each action is one transaction; a failing line means nothing is saved.
- **Tests:** `test_invoice_item_must_be_on_order_and_nothing_is_half_saved`, `test_receipt_item_must_be_on_the_order`, `test_staff_gets_403_on_approve_even_through_api` → **passed**.

## 20. Database upgrade

- **Fix (files: `app/database/migrations.py` new, `connection.init_schema`, `services.open_service`):** `PRAGMA user_version` migration from v1 to v2 that keeps all data (see `docs/database.md`). `init-db` never deletes; only `init-db --reset` does.
- **Found while testing:** if `init-db` upgraded the file first, the follow-up review (flag duplicates, re-check) was skipped. Fixed: `open_service` also runs the review while invoices are waiting in RECHECK. Safe to repeat because alerts are de-duplicated.
- **Tests:** `test_v1_database_is_upgraded_without_losing_data`, `test_upgrade_twice_does_nothing` → **passed**.

---

## 21. A duplicate bill could be paid when the first copy was on hold

- **Problem:** INV-A was on hold (goods not received yet). INV-B had the same supplier and the same total one day later, so it should have been held as a suspected duplicate. Instead it got PAY. When INV-A's goods arrived, INV-A got PAY too, so both copies could be paid.
- **Root cause:** the "same amount within 7 days" part of `DuplicateCheck` skipped earlier invoices that were ON_HOLD. Only the later copy is ever compared, so neither copy was flagged.
- **Files:** `app/rules/checks.py` (`DuplicateCheck`).
- **Fix:** only REJECTED invoices are skipped now. A held original still counts.
- **Expected:** INV-B → HOLD (`DUPLICATE_AMOUNT`). After INV-A's goods arrive, INV-A → READY_TO_PAY and INV-B stays ON_HOLD.
- **Test:** `test_same_amount_is_flagged_even_when_the_earlier_invoice_is_on_hold` → **passed**.

## 22. One wrong password after a lock ended locked the account again

- **Problem:** after the 15-minute lock ended, a single typo locked the account for another 15 minutes.
- **Root cause:** the wrong-try counter was never reset when the lock ended, so it was still 5.
- **Files:** `app/services/auth_service.py` (`authenticate`).
- **Fix:** if `locked_until` is set but already over, the counter is reset first and counting starts from 0.
- **Expected:** after the lock ends, 4 wrong tries are refused but not locked, the right password still works, and 5 new wrong tries lock the account again.
- **Test:** `test_five_fresh_tries_after_the_lock_ends` → **passed**.

## 23. A huge amount crashed the request

- **Problem:** a price like `1e30` gave "Something went wrong on the server" (HTTP 500) instead of a clear message.
- **Root cause:** `Money.parse` had no upper limit. `Decimal.quantize` raised `InvalidOperation`, which was not caught.
- **Files:** `app/models/money.py` (`Money.parse`, `MAX_AMOUNT`).
- **Fix:** amounts above 1,000,000,000,000 TL are refused with a validation message. This check runs before `quantize`.
- **Test:** `test_money_rejects_huge_amounts` → **passed**.

## 24. The price limit was checked after rounding

- **Problem:** a price 2.005% above the order (1,020.05 vs 1,000.00) was rounded to 2.00% and got PAY. A price 5.004% above got ASK MANAGER instead of HOLD.
- **Root cause:** `percent_above` rounded to 2 decimals, and the rule compared the rounded number with the limits.
- **Files:** `app/models/money.py` (`percent_above(exact=...)`), `app/rules/checks.py` (`PriceToleranceCheck`).
- **Fix:** the rule compares the exact percent. The percent is rounded only for display, away from zero, so a price over a limit never shows as equal to it (2.004% shows as 2.01%).
- **Test:** `test_price_limits_use_the_unrounded_percent` (2 cases) → **passed**. The existing boundary test `test_price_tolerance_boundaries` still passes.

## 25. A slow network could freeze a page for a long time

- **Problem:** alerts are sent while the user waits. If Telegram or the SMTP server could not be reached, each new alert could wait up to 8 s + 10 s.
- **Files:** `app/notifications/telegram.py`, `app/notifications/email_channel.py`.
- **Fix:** both timeouts are now 3 seconds. A timeout is still saved as FAILED. It never changes the decision.
- **Test:** `test_notification_timeouts_are_short` → **passed**.

## 26. A huge quantity crashed the request

- **Problem:** a quantity like `1000000000000000000000000000000` passed validation. Saving it overflowed SQLite's INTEGER and gave HTTP 500.
- **Root cause:** `positive_int` had a lower limit (above 0) but no upper limit.
- **Files:** `app/validators.py` (`positive_int`, `MAX_QUANTITY`).
- **Fix:** quantities above 1,000,000 units per line are refused with a validation message. Every quantity (receipt lines, invoice and PO lines, PO amendments) goes through `positive_int`.
- **Test:** `test_quantity_has_an_upper_limit` → **passed**.

All tests after fixes 21–26: **121 passed**.

## New feature (not a bug fix): notification setup in the app

Telegram and email can now be turned on from **Settings → Notifications** by a manager, without editing `.env`. Full description, design and files: [features.md](features.md). Tests after the feature: **137 passed**.

---

## Fresh-install check

In a new folder and a new virtual environment: `pip install -r requirements.txt` → `python main.py init-db --seed` → create accounts → the README CLI steps → `python run_web.py` (pages load, login works) → `python -m pytest -q` (**114 passed**). Also checked: `start.command` on a clean copy (creates the environment, database and starts the server), then first-start manager → sign-up → approval → login in Chrome. `start.bat` could not be run here (no Windows machine); it does the same steps.. Results are in the final report to the team.
