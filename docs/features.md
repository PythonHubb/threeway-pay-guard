# Features added after the bug-fix round

## In-app notification setup (Settings → Notifications)

**Problem.** Turning on Telegram and email alerts meant editing `.env` by hand and copying a chat id out of a raw `getUpdates` JSON page. Someone running the app on their own laptop (e.g. the professor) would get stuck there.

**What it does now.** A manager opens **Settings** in the left menu (staff never see it):

| Telegram, step by step | Email |
|---|---|
| 1. Paste the bot token from @BotFather. The server checks it with `getMe` and shows the bot's `@username`. A wrong token or no network gives a clear message and nothing is saved. | **Gmail** button fills in `smtp.gmail.com:587`; link to Google's App Password help. |
| 2. **Connect** makes a one-time code (10 minutes) and two links: `https://t.me/<bot>?start=<code>` (private chat) and `?startgroup=<code>` (group). The page asks the server every 2 s; the server reads `getUpdates`, finds `/start <code>` (or `/start@bot <code>` in a group), saves that chat id and says hello with `sendMessage`. The code works once; after 10 minutes the page offers a new link. | The password is shown only as `••••••••` "saved"; leaving the box empty keeps it. Spaces in a Gmail App Password are removed. |
| 3. **Send test message**: bot `@username` and chat title are shown. | **Send test email**; a refused login explains "use an App Password". |

- Saving a **new bot token clears the chat** (the old chat belonged to the old bot) and the page says "connect again".
- The page opens **at once, even offline**: the first request only reads the saved status (set / not set); the bot name and chat title come in a second request, which shows "Cannot reach Telegram" instead of waiting.
- On the **Alerts** page, an alert whose delivery was `NOT_CONFIGURED` has a box **Show the message that would have been sent** with the exact text (built by the same `AlertService` code that sends it).

**Design.**

```
Settings.jsx ─▶ /api/settings/notifications/* ─▶ NotificationSettingsService ─▶ TelegramBotApi (getMe, getUpdates, getChat, sendMessage)
   (React)          (Flask, CSRF, login)          user.require(MANAGE_SETTINGS)   EmailChannel / TelegramChannel (.deliver for the tests)
                                                   save_env(...) ─▶ .env (atomic)
                                                   LiveSettings.update(...) ─▶ next request builds its channels from the new values
                                                   AuditRepository ─▶ "NOTIFICATION_SETTINGS_CHANGED" (names only, no values)
```

| Rule | How |
|---|---|
| Saved on this machine, no restart | `save_env()` writes `.env` (keeps every other line and comment, creates the file if missing); `LiveSettings` swaps the settings the running app uses. `.env.example` stays empty. |
| Atomic write | new text goes to a temp file in the same folder, then `os.replace()`; a crash never leaves half a file. The temp file is made by `tempfile.mkstemp`, so `.env` is owner-only (0600) on macOS/Linux. A value with a line break is refused (it could add its own `KEY=` line). |
| Secrets are write-only | no endpoint returns the token or the password, only `token_set` / `password_set`. Telegram error texts are cleaned of the token. The audit row says e.g. "Telegram bot token", never the value. |
| Manager only | new `Permission.MANAGE_SETTINGS` (manager role), checked in the service, so a hand-made API call by staff gets `403`. Every POST needs the CSRF token. |
| Short timeouts | the same 3 s as the alert channels. |
| No new dependency | `urllib` for Telegram, `smtplib` for email. No QR code (it would need a library). |

**Endpoints** (all under `/api/settings/notifications`): `GET` status · `GET /telegram/details` · `POST /telegram/token` · `POST /telegram/connect` · `POST /telegram/poll` · `POST /telegram/test` · `POST /email` · `POST /email/test`.

**Files.** New: `app/services/notification_settings.py`, `frontend/src/pages/Settings.jsx`, `tests/test_notification_settings.py`, this file. Changed: `app/config.py` (`ENV_PATH`, `save_env`, `LiveSettings`), `app/notifications/telegram.py` (`TelegramBotApi`, `TelegramError`), `app/notifications/__init__.py`, `app/models/user.py`, `app/services/alert_service.py` (`message_for`), `app/services/__init__.py`, `app/web/__init__.py`, `app/web/api.py`, `app/web/serializers.py` (`preview`), `app/cli/main.py` (`notify-test` uses the same `TEST_MESSAGE`), `frontend/src/App.jsx`, `frontend/src/pages/Alerts.jsx`, `frontend/src/components/ui.jsx`, `frontend/src/app.css`, `app/web/static/`.

**Tests.** 16 new tests in `tests/test_notification_settings.py` (no network, temporary `.env`); see [testing.md](testing.md). Checked by hand on 2026-11-27 with a real bot and Gmail.

**Known limits.** An unused connect code is kept in memory, so a restart drops it (click Connect again). A value set as a real system environment variable wins over `.env` at the next start (the page says so).
