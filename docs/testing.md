# Testing

Run: `python -m pytest -q`

Every test uses its **own temporary database** and **fake notification channels**, so tests never touch your real data and never send a real message. The real `.env` is never read (an autouse fixture in `conftest.py` turns `load_dotenv` off and clears the notification variables), and the Settings tests write to a `.env` in a temporary folder.

| File | Tests | Type | What it proves |
|------|------:|------|----------------|
| `tests/test_models.py` | 21 | unit | Money is exact; huge amounts and quantities refused; invoice state machine (paid is final, rejected needs reopen, a price change forces RECHECK, status can't be set from outside); staff vs manager permissions; IBAN mod-97 checksum; supplier name normalisation; 14-day hold boundaries (day 13 held, day 14 free) |
| `tests/test_services.py` | 55 | integration | **cumulative quantity table** (100/100/100 PAY, 100/250/250 HOLD, 100/50/100 HOLD, 101 HOLD…); money at risk; partial invoices 60 + 40 then +1 HOLD; the reported bug (100 ordered, 250 received, 100 + 250 billed); rejected invoices don't count; a manager can't approve away a HOLD; PO amendment by manager only; over-delivery recorded + flagged + order unchanged; receipt items must be on the PO; new receipt re-checks waiting invoices; price boundaries 2.00 / 2.01 / 5.00 / 5.01 %; limits use the unrounded percent (2.005 % → ask, 5.004 % → hold); approval needs manager + reason; approval kept on repeated check; approval invalidated by price change; rejection persistent; reopen; bank change holds open invoices at once and leaves paid ones alone; 13 / 14 / 15 days; payment refused during hold; reasons and IBAN validation; automatic supplier codes; duplicate supplier by name / email blocked; similar name warning; shared IBAN needs manager + reason; duplicate supplier invoice number (normalised) blocked; with a reason it is saved ON HOLD and only the later copy is flagged; same amount is flagged even when the earlier copy is on hold; nothing half-saved on error; payment recorded once; stale data → payment refused; **4 threads paying the same invoice → exactly 1 payment**; unchecked invoice can't be paid; repeated check → 1 alert, 1 message; alert resolved when fixed; FAILED and NOT_CONFIGURED deliveries recorded honestly; notification timeouts are 3 s; audit has user per action |
| `tests/test_auth.py` | 11 | unit / integration | password stored as scrypt hash; wrong password; same message for unknown user; lock after 5 failures; 5 fresh tries after the lock ends; weak password refused; only managers create users; first user bootstrap only once; CLI token stored as hash, logout works; turned-off account can't log in; optional demo accounts get different passwords |
| `tests/test_migration.py` | 2 | integration | a real v1 database (`tests/fixtures/schema_v1.sql`) is upgraded to v2: rows kept, PAID invoice gets a payment row, the duplicate is flagged ON_HOLD; upgrading twice does nothing |
| `tests/test_cli.py` | 14 | end-to-end | seed creates no shared accounts and refuses to overwrite; `--demo-users` gives different passwords; approve an account from the CLI; commands need login; login / whoami / logout; wrong password; check → price change (with reason) → HOLD → no second message; missing `--reason` → exit 2; staff can't approve, manager can; over-delivery warning; supplier code + duplicate blocked; pay then double pay; JSON report and alerts; `notify-test` without settings never says SENT |
| `tests/test_web.py` | 18 | end-to-end | first-start manager setup works only once; sign-up waits for manager approval; staff can't manage users; change own password (current one required); last manager can't be removed; password reset; 401 without login; wrong password 401; POST without CSRF 403; old CSRF token refused after login; `/api/me` and logout; **staff approve through the API → 403**; manager approve needs a reason; dashboard card count = filtered list length; PO summary + over-delivery warning + item not on PO → 400; duplicate supplier number check + 409; pay twice → 409; bank change holds invoices; 404 for unknown invoice |
| `tests/test_notification_settings.py` | 16 | unit / end-to-end | Settings page backend with **faked Telegram calls and a faked SMTP server**: `save_env` keeps comments and order, adds missing keys, leaves no temp file, **creates `.env` when missing** (0600 on macOS/Linux), refuses a value with a line break; Bot API errors are clear (wrong token, cannot reach Telegram) and never contain the token; 3 s timeout; wrong / badly formatted token or no network → 400 and nothing saved; connect → `t.me` links → `/start@bot <code>` in a group found → chat saved, welcome sent, updates marked read, test message SENT; another code ignored; code works once and **expires after 10 minutes**; **new token clears the chat**; status needs **no network**, details report "Cannot reach Telegram"; saved settings used **without restart** (INV-3301 alert → telegram SENT); Gmail settings saved, empty password keeps the old one, App Password spaces removed, test email SENT, refused login → App Password hint; bad port / email / server refused; **token and password never in any response or audit row**; audit says which setting changed; staff → 403; no CSRF token → 403; NOT_CONFIGURED alert gets the exact preview text |
| **Total** | **137** | | |

## Results (actually run)

```
$ python -m pytest -q
137 passed in 129.27s (0:02:09)
```

Environment of the 137-test run: Python 3.15, Flask 3.1.3, pytest 9.2.0, Windows 10 (earlier 121-test run: Python 3.13, pytest 9.1.1, Linux). The same suite was also run in a **fresh virtual environment** created from `requirements.txt` (see the fresh-install check in the bug-fix report).

## Notification tests

Real Telegram/email delivery needs real credentials, so the tests use `FakeChannel` (records messages, or raises a network error when `fail=True`) and the real `TelegramChannel` / `EmailChannel` **without** settings (→ `NOT_CONFIGURED`).

**Real delivery was verified live on 2026-11-27 with the team's own `.env`: `notify-test` → `telegram SENT` and `email SENT` (Gmail SMTP), and the INV-3301 price-change alert was accepted by Telegram (group chat) and by Gmail, both rows `SENT` in `python main.py alerts`.** The automated tests still never send a real message. To verify your own settings: fill in `.env`, run `python main.py notify-test`, and check your phone/inbox. The CLI prints `SENT` only when Telegram answers `"ok": true` or the SMTP server accepts the email.

### Settings page, by hand (2026-11-27)

With a real bot and a real Gmail account, starting from no `.env` (renamed to `.env.bak`): the token check showed the bot's `@username`, **Connect → Open in Telegram** in a private chat saved the chat and the welcome message arrived, and the INV-3301 price change gave **HOLD** with **Telegram SENT** and **Email SENT**, without restarting the app. Light and dark mode checked. Before that, every state of the page (wrong token, cannot reach Telegram, connect waiting / connected, connect again after a token change, email saved with `••••`, Alerts preview) was clicked through in a scratch copy with a faked Telegram.

## Web UI

The React UI is not covered by pytest. It was checked in a real browser (Chrome, driven by Playwright): login, each page as staff and as manager, the dashboard cards linking to filtered lists, the item autocomplete with the keyboard, the live over-delivery warning, the duplicate-number warning, and the manager approval panel. No JavaScript errors except the expected `401` from `/api/me` before login. See `docs/manual-testing.md` to repeat this by hand.
