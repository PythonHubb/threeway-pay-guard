# Roadmap: from a course project to a real product

This is a plan, not a promise: **nothing here is built yet.** Each item names the problem, a proposed design, the existing code it builds on, the main risks, and a rough size:

- **S** is a few days for one person.
- **M** is one to two weeks.
- **L** is a month or more, and needs real infrastructure.

---

## a. Configurable business rules per company · size M

**Problem.** The limits are fixed defaults in the frozen `Settings` dataclass (`app/config.py`):

| Rule | Default | Settings field |
|---|---|---|
| Price within this % of the PO price → PAY | 2 % | `price_ok_percent` |
| Above that, up to this % → ASK_MANAGER | 5 % | `price_approval_percent` |
| Total above this needs a manager | 100,000 TL | `large_payment_limit_kurus` |
| Hold after a supplier's bank change | 14 days | `bank_change_days` |
| Same total within this many days → possible duplicate | 7 days | `duplicate_window_days` |

A company with other policies can't change them without editing code. Changing a money-control limit is itself risky, so it needs stronger controls than an ordinary setting.

**Proposed design.**
- **Storage: the database, not `.env`.** Rules are business data. They must be versioned, audited and backed up with the invoices they decided.
  - New table `rule_sets`: id, version, the five values, status (`PROPOSED` / `ACTIVE` / `REJECTED`), proposed_by, approved_by, reason, created_at.
  - Schema v3 through `app/database/migrations.py`, which already upgrades with `PRAGMA user_version`. The migration seeds version 1 from today's defaults.
- **Four-eyes (maker-checker).**
  - One manager proposes a change with a reason. A *different* manager must approve it, the same way `AuthService` already uses `UserRepository.count_active_managers()` to protect the last manager.
  - With only one manager, a change can't be activated. The page says so instead of letting them approve their own change.
- **Validation** in a `RuleSet` model with a `validate()` method, in the same style as `app/validators.py`:
  - `price_ok_percent ≤ price_approval_percent`.
  - No negative values.
  - Sane maximums: e.g. at most 50 %, a bank hold of 1–90 days, a duplicate window of 1–60 days.
- **No effect on past decisions.**
  - `match_results` gets a `rule_version` column, so each saved check shows which rules it used.
  - The rule version is added to `PayGuardService.fingerprint()`. Today the fingerprint covers the invoice, PO, receipts and bank data, but **not** the limits, so without this an approval would wrongly survive a limit change.
- **Open invoices are re-checked** when a new version becomes active. This uses the existing `PayGuardService.revalidate()` and `recheck_all()`, the same path a bank change or PO amendment already takes. PAID invoices are never touched.
- **One place to read from.** The rules already read their limits only from `Settings`, through `default_checks(settings)` in `app/rules/checks.py` and `PayGuardService.settings`. So the change is to build that `Settings` from the active rule set: `LiveSettings.update(...)` from the notifications work already swaps settings without a restart. The six `MatchCheck` classes don't change.
- **Audit:** every proposal, approval and rejection goes through `AuditRepository.add()` with the old value, new value, user and reason.
- **UI:** a manager-only "Settings → Business rules" page, next to the Notifications page. It shows the active version, a "Propose change" form, and a list of proposals waiting for a second manager.

**Builds on:** `Settings`, `LiveSettings`, `default_checks`, `PayGuardService.revalidate` / `recheck_all` / `fingerprint`, `AuditRepository`, `Permission` (a new `PROPOSE_RULES` / `APPROVE_RULES`), `migrations.py`, `NotificationSettingsService` (as a pattern for a settings service).

**Risks.**
- A loosened limit silently approves more invoices. That is why four-eyes and the audit are part of the core design.
- A re-check of many open invoices runs inside one request. It is fine for hundreds of invoices, but would need a background job at a larger scale.
- The new rule version must be in the fingerprint, or old approvals stay valid.
- Tests: every boundary test in `tests/test_services.py` must also run with a non-default rule set.

---

## b. Per-user notifications · size M

**Problem.** Today there is one bot chat and one email address for the whole company (`TELEGRAM_CHAT_ID`, `ALERT_EMAIL_TO`). Everybody sees every alert, and staff get "manager approval needed" alerts they can't act on.

**Proposed design.**
- A `notification_prefs` table: user_id, telegram_chat_id, email, channels (`telegram` / `email` / `both` / `none`).
- **My account → Notifications** reuses the existing connect flow: `NotificationSettingsService.start_connect` / `poll_connect`, with the one-time code and the `t.me/<bot>?start=<code>` link. The chat is saved for *the logged-in user* instead of the company.
- **Routing in `AlertService.notify()`:**
  - Recipients are chosen from the alert's `level`. `ASK_MANAGER` goes only to users whose role has `APPROVE_INVOICES`; `HOLD` goes to everyone who opted in.
  - Each recipient gets its own `alert_deliveries` row, so the honest PENDING / SENT / FAILED status stays per person.
- The company channel stays as an optional extra ("also send to the team group").

**Builds on:** `AlertService.notify`, `NotificationChannel.deliver` (one channel object per recipient), `TelegramBotApi`, the connect-code logic in `NotificationSettingsService`, `Role` / `Permission`, `alert_deliveries`.

**Risks.**
- The pending connect codes are kept in memory (`pending_codes` in `app/web/__init__.py`). With many users they should move to a small table with an expiry.
- Telegram limits a bot to about 30 messages per second, which is fine for one office.
- A user who leaves must stop receiving alerts: `deactivate` has to clear their prefs.

---

## c. Digest and richer messages · size S

**Problem.** One action can raise several alerts at once. A bank change that holds 5 open invoices sends 5 separate messages, which is noisy.

**Proposed design.**
- `AlertService.notify(new_alerts)` already receives *all* new alerts of one action together. It would group them by supplier or PO into one `AlertMessage` with one line per invoice and the total money at risk. Then it sends one message, with one delivery row per alert, so the Alerts page stays correct.
- A single alert stays exactly as today.
- Telegram formatting with `parse_mode=HTML`: bold title, invoice numbers in code style. All text must be escaped with `html.escape()`, because supplier names are user input. Email gets the same content as plain text.

**Builds on:** `AlertService.notify`, `AlertMessage.as_text()`, `TelegramBotApi.send_text`, `serializers.alert` (the Alerts-page preview must show the same digest text).

**Risks.**
- Escaping mistakes make Telegram refuse the message. That turns into a FAILED delivery, not a crash, but a test is still needed.
- Telegram's 4,096-character limit: a very long digest has to be split.

---

## d. SaaS version · size L

**Problem.** Today every customer installs the app, creates their own bot and handles an App Password. A hosted product must work with one click, keep each company's data apart, and protect secrets better than a `.env` file.

**Proposed design.**
- **Hosting:** one server, PostgreSQL instead of SQLite (the `Repository` classes keep SQL in one layer, so the change stays there), HTTPS, backups.
- **One company-owned bot for all customers.**
  - The customer clicks **Connect Telegram**, and the existing one-time deep link carries the tenant id as well as the code. No customer creates a bot or shares a token.
  - Because a bot can have only one `getUpdates` reader, the hosted version uses a **webhook** (`setWebhook` to our HTTPS endpoint) instead of polling.
- **Email from our own sending domain**, with SPF, DKIM and DMARC, through a transactional email provider. Customers no longer give us a Gmail App Password.
- **Secrets encrypted at rest** with a key from a secret manager (e.g. a cloud KMS). The write-only rule of today's Settings page stays.
- **Multi-tenant separation:** a `company_id` on every table, every repository query filtered by it, and tests proving one company can never read another's invoices. The service layer already passes the `User` to every action, so the tenant can travel with it.
- **KVKK / GDPR:**
  - We would process personal data: names, emails, Telegram chat ids, and IBANs of sole traders.
  - That needs a data processing agreement, a stated purpose and retention period, export and deletion on request, and an access log.
  - Hosting location matters for KVKK transfers abroad.

**Builds on:** the layered design (`app/repositories` for SQL, `app/services` for permissions), `NotificationChannel`, `TelegramBotApi`, the connect-code flow, the audit log.

**Risks.** This is the biggest item by far:
- Legal and security work matters as much as the code.
- A tenant-filter bug would leak financial data, so isolation needs dedicated tests and a review.
- Running a shared bot means abuse handling and Telegram's rate limits.

---

## e. Smaller items · size S each

| Item | Design | Builds on |
|---|---|---|
| **QR code** for the connect link | Show the `t.me/...?start=<code>` link as a QR code, so a phone can scan it from the laptop screen. Needs a small QR library in the frontend; we skipped it to add no dependency. | `ConnectFlow` in `frontend/src/pages/Settings.jsx` |
| **Disconnect** button | `POST /settings/notifications/telegram/disconnect` clears `TELEGRAM_CHAT_ID` (and, as an option, the token) through `save_env` and `LiveSettings.update`, with an audit row. | `NotificationSettingsService`, `save_env` |
| **Telegram inline buttons**, e.g. "Open invoice" | Add `reply_markup` with a URL button to `sendMessage`, pointing to `#/invoices/<number>`. Needs a reachable app address, so it is useful once the app is hosted (item d). | `TelegramBotApi.send_text`, `TelegramChannel._send` |

---

## Suggested order

1. **e. Disconnect button (S).** It finishes the existing Settings page and is the cheapest step.
2. **c. Digest (S).** Visible value straight away (fewer, clearer messages), touches one method, and needs no new table.
3. **a. Configurable rules (M).** The most important item for real customers, because every company's policy differs. It also makes the product safer (four-eyes, audit, rule versions), and it comes before per-user routing because it changes what gets decided, not just who hears about it.
4. **b. Per-user notifications (M).** It reuses the connect flow and becomes more useful once more people use the app.
5. **e. QR code and inline buttons (S).** Nice to have. Inline buttons only make sense after hosting.
6. **d. SaaS (L).** Only after the product is proven with a few real companies. It needs infrastructure, security reviews and legal work that a course project can't cover.
