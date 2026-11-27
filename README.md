# 🛡️ ThreeWay Pay Guard

💸 **Stop paying wrong supplier bills.** Before a company pays a supplier, ThreeWay Pay Guard compares three documents:

1. 📝 **Purchase order:** what we ordered and the agreed price
2. 📦 **Goods receipt:** what really arrived
3. 🧾 **Invoice:** what the supplier is asking us to pay

It runs six business rules and gives one decision: ✅ **PAY**, 🟡 **ASK MANAGER** or ⛔ **HOLD**. It explains why, saves everything in a database, keeps an audit trail of who did what, and sends an alert (Telegram and/or email) with the next step.

> 🎓 COE203 Advanced Python · Week 11 database application · PythonHub Team
> 🐍 Python backend (OOP + SQLite) · argparse CLI · Flask API + React web UI (bonus) · login with Staff / Manager roles · Telegram + email alerts

---

## 🚀 How to run it

You need **Python 3.10 or newer** ([python.org](https://www.python.org); on Windows tick **"Add python.exe to PATH"** while installing). You do **not** need Node.js, a database server or any online account.

### ⚡ The easy way: double-click

1. Unzip the project. Open the folder that has `main.py` and `start.bat` in it.
2. 🪟 **Windows:** double-click **`start.bat`**. 🍎 **macOS:** double-click **`start.command`** (the first time: right-click → Open).
3. The first time it prepares everything by itself (about 1 minute): virtual environment, packages, database with fictional demo data.
4. Your browser opens **http://127.0.0.1:5000**. Keep the black window open while you use the app; close it to stop the app.

Next time, the same double-click starts the app in a few seconds.

### 👤 Accounts: everyone has their own password

Nobody gets a shared or ready-made password.

1. **First start:** the app shows **"Welcome! Create the manager account"**. The person setting up the app types their name, a username and **their own password**. This first account is a **Manager**.
2. **Everyone else:** on the login page, click **"Create an account"** and choose their own username and password. The account is **locked until a manager approves it**, so signing up alone gives no access.
3. **The manager** opens **Users** (left menu), sees the waiting account, and clicks **Finance staff** or **Manager** to let them in. The manager can also change a role, turn an account off, or reset a forgotten password (the app shows a one-time temporary password).
4. **Anyone** can change their own password under **My account** (bottom left).

| Role | Can do |
|------|--------|
| 👩‍💼 **Finance staff** | add suppliers, orders, receipts and invoices · run checks · correct prices (with a reason) · record payments |
| 🧑‍⚖️ **Manager** | everything staff can do, **plus** approve / reject / reopen invoices, amend purchase orders, allow a shared IBAN, manage accounts, set up notifications |

🔒 Passwords are saved only as a secure hash, never as text. 5 wrong passwords lock the account for 15 minutes.

### 🖱️ The pages

- 📊 **Dashboard:** four cards (**On hold · Needs approval · Ready to pay · Paid**). Click a card to open the invoice list filtered by that status. Below: the work queue, the latest open alert and a chart.
- 🧾 **Invoices → one invoice:** the three documents side by side, every rule's result, money at risk, the alert, the check history and the audit trail. Buttons: **Run 3-way check**, **Correct a billed price** (with reason), **Mark as paid** (only when Ready to pay). Managers also see **Approve / Reject / Reopen** with a reason box.
- ➕ **New invoice:** choose the PO, then type the item code (a searchable list of the PO's items appears; ↑ ↓ Enter). On the right: what can still be billed, and the invoices already entered. A used supplier invoice number turns red **while you type**.
- 📦 **Orders & receipts:** record goods that arrived. A live table shows *ordered / received before / still expected / this receipt / after saving*. More than ordered turns red. Nothing is pre-filled. Managers can also **amend an order**.
- 🏢 **Suppliers:** codes are automatic (S-1, S-2, …). Similar names, the same email or the same IBAN show a warning while you type. A bank change needs a reason and starts the 14-day hold.
- 🔔 **Alerts:** open / resolved, severity, type, money at risk, next step, delivery status per channel. If a channel is not set up, **Show the message that would have been sent** shows the exact text.
- ⚙️ **Settings → Notifications** (managers only): connect Telegram and email from the browser, no file editing. See [Turn on notifications in 1 minute](#-turn-on-notifications-in-1-minute).
- 👥 **Users** (managers only) and 🔑 **My account**.
- 🌙☀️ The **sun/moon button** (top right) switches dark / light mode.

👉 A full click-through with expected results is in [docs/manual-testing.md](docs/manual-testing.md).

### 🧪 Try these in the web app (demo data)

| Open | You should see | Why |
|------|----------------|-----|
| **INV-3301** → Run 3-way check | ✅ PAY | 100 ordered, 100 received, 100 billed at +2.00% |
| same invoice → Correct a billed price → `53.50` + a reason | ⛔ HOLD at once + alert | +7% is above the 5% limit |
| **INV-3298** as staff / as manager | 🟡 Needs approval; only the manager sees Approve | +3.4% price and above 100,000 TL |
| **INV-3295** | ⛔ HOLD, "8 day(s) left" | Ege Logistics changed its bank account 6 days ago |
| **INV-3290** | ⛔ HOLD | the 500 tapes were already billed and paid on INV-3288 |
| **INV-3285** | ⛔ HOLD, no Approve button even for a manager | 40 chairs billed, only 30 received |
| Orders & receipts → PO-118 → BOX-A `150` | red "+150 extra" warning | more arrived than ordered |

---

## ⌨️ The manual way (terminal), and the CLI

Use this if you prefer typing, or to show the **argparse CLI** to the professor. Commands go **one at a time**.

**1️⃣ Go into the project folder** (the one with `main.py` and `requirements.txt`):

```powershell
cd threeway-pay-guard
```

**2️⃣ Create and turn on a virtual environment.** 🪟 Windows:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

(If PowerShell says scripts are disabled: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.)
🍎🐧 macOS / Linux: `python3 -m venv .venv` then `source .venv/bin/activate`.

**3️⃣ Install the packages:**

```powershell
pip install -r requirements.txt
```

**4️⃣ Create the database with demo data:**

```powershell
python main.py init-db --seed
```

👀 `Database ready …` · `Demo data loaded …` · `No accounts yet. Start the app … it asks you to create the first manager account`.

**5️⃣ Start the web app** and create your account in the browser:

```powershell
python run_web.py
```

Open **http://127.0.0.1:5000**. Stop it with **Ctrl+C**.

**6️⃣ Use the CLI** (in a second terminal, with the virtual environment on). Log in with **the same account you made in the browser**:

```powershell
python main.py login --username rosha
```

Type your password (it stays invisible while typing; that's normal). Then:

```powershell
python main.py invoice show INV-3301
```

👀 The invoice with its linked records (foreign keys) and a table: *Ordered 100 · Received 100 · Billed before 0 · Billed now 100 · +2.00%*.

```powershell
python main.py invoice match INV-3301
```

👀 Six rule lines, then `DECISION: PAY   ->  status READY TO PAY`.

```powershell
python main.py invoice set-price INV-3301 --item BOX-A --price 53.50 --reason "Supplier sent a new bill"
```

👀 It checks again by itself: `HOLD  Price  Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%)` → `DECISION: HOLD`, then the alert with **Why** and **Next step**, and `telegram NOT CONFIGURED` / `email NOT CONFIGURED` (honest: nothing was sent without settings). Check again and it says the alert was already open and was **not sent again**.

💡 **Terminal-only setup:** if you never open the browser, create the first manager with `python main.py user add --username rosha --name "Rosha Vafaee" --role manager` (asks for your password; only possible while there are no accounts). For a very quick throw-away demo, `python main.py init-db --reset --seed --demo-users` makes `manager` and `staff`, **each with its own random password**, printed once.

**7️⃣ (optional) Run the automated tests:**

```powershell
python -m pytest -q
```

👀 `137 passed`.

**8️⃣ (optional) Real Telegram / email alerts:** easiest in the web app (**Settings**, see [below](#-turn-on-notifications-in-1-minute)). Or fill in `.env` by hand, then run `python main.py notify-test`.

To start again from zero: `python main.py init-db --reset --seed` (⚠️ deletes all data and all accounts).


---

## 🤔 The problem

Companies lose money when they pay:

- for goods that never arrived, or more than they ordered,
- a higher price than agreed,
- the same bill twice,
- or to a fake bank account ("we changed our bank, please pay here").

Large companies use a **three-way match** to stop this. Small companies usually check by eye. This app does the check automatically, explains every decision, and records who did what.

**Target users:** accountants and finance managers in small and medium companies.

## ⚖️ Business rules (in `app/rules/checks.py`)

| # | Rule | ✅ PAY | 🟡 ASK MANAGER | ⛔ HOLD |
|---|------|-----|-------------|------|
| 1 | **Quantity (cumulative)**: for each item, *billed now + billed before on the same PO* ≤ ordered **and** ≤ received | yes | | over-billing, billing goods that didn't arrive, item not on the order |
| 2 | **Price**: billed unit price vs order price | ≤ 2% above | > 2% and ≤ 5% | > 5% above |
| 3 | **Duplicate**: same supplier invoice number (ignoring spaces, dashes, case), or same total within 7 days | | | the later copy is held |
| 4 | **Bank account**: supplier changed its IBAN less than 14 days ago | | | security hold (can't be approved away) |
| 5 | **Shared IBAN**: another supplier uses the same IBAN without a manager's documented reason | | | fraud risk |
| 6 | **Amount**: total above 100,000.00 TL | | needs a manager | |

The **most serious result wins**. Every result also shows the **money at risk**.

📦 **Example of the cumulative rule:** 100 ordered, 250 received (150 too many).

| Invoice | Billed | Billed before | Decision | Why |
|---------|--------|---------------|----------|-----|
| INV-A | 100 | 0 | ✅ PAY | within what was ordered and received |
| INV-B | 250 | 100 | ⛔ HOLD | 250 units not authorised (only 100 were ordered and they are already billed) |

The extra 150 boxes can only be paid if a **manager amends the purchase order** (with a reason). Partial invoices are fine: 60 + 40 = 100 are both PAY; a third invoice for even 1 more unit is HOLD. Rejected invoices don't count as billed.

## 🔄 Invoice life cycle

```
            run check
RECEIVED ─────────────► READY_TO_PAY ──pay (checks again first)──► PAID (final)
(Not checked)      ├──► NEEDS_APPROVAL ──manager approves──► READY_TO_PAY
                   └──► ON_HOLD (fix the problem, then it is checked again)

any change to price / receipt / bank / order ──► RECHECK ──► checked again automatically
manager rejects ──► REJECTED (can't be checked or paid) ──manager reopens──► RECEIVED
```

- **Approved ≠ paid.** Approval moves the invoice to Ready to pay. Paying is a separate step, recorded in a `payments` table with amount, reference, user and time.
- **Pay always re-checks.** Inside a locked database transaction, the rules run again. If anything changed, the payment is refused and the invoice gets the new status. Two people pressing *Pay* at the same moment can't pay twice (tested with 4 threads).
- **A repeated check keeps a valid approval.** The approval is tied to a fingerprint of the data; it is cancelled only when the data really changes.

## 🗄️ Why SQLite

**Workload:** one or two accountants on one office computer, a few hundred invoices a month. The key need is **safe transactions**: a decision, the new status, the audit entry and the alert are saved together or not at all. SQLite gives ACID transactions in a single file, with no server to install, so anyone can clone the repo and run it. For payments we use `BEGIN IMMEDIATE` (a write lock) so two payments of the same invoice can't happen at the same time. (A big team entering invoices all day would need a server database like PostgreSQL. This app doesn't.)

🔁 **Upgrading:** a database made by the first version is upgraded automatically (`PRAGMA user_version` migration). **No data is deleted.** Old events move to the audit log, paid invoices get a payment record, duplicate suppliers are **flagged** (never merged or deleted), and checked invoices are re-checked with the new rules.

## 🏗️ How it is built

```
React web UI ──HTTP/JSON──> Flask API (app/web) ─┐   login + role check on every request
                                                  ├──> PayGuardService / AuthService (app/services) ──> rules (app/rules)
argparse CLI (app/cli) ───────────────────────────┘           │                                       models (app/models)
                                                              ├──> repositories (app/repositories) ──> SQLite
                                                              └──> AlertService ──> notifications ──> Telegram / SMTP
```

The CLI and the web call **the same service**, and the **service** checks the user's role. So a staff user can't approve even by calling the API directly. See [docs/architecture.md](docs/architecture.md).

### 🧩 OOP in one table (details in [docs/oop.md](docs/oop.md))

| Pillar | Where |
|--------|-------|
| 🔐 **Encapsulation** | `Invoice` keeps `_status` private. It changes only through `apply_decision()`, `require_recheck()`, `mark_rejected()`, `reopen()` and `mark_paid()`, which block wrong steps (e.g. paying a held invoice). `Money` is immutable. |
| 🌳 **Inheritance** | `Document` → `PricedDocument` → `PurchaseOrder`, `Invoice`; `Document` → `GoodsReceipt`. `DocumentLine` → `PricedLine`. All repositories inherit `Repository`. |
| 🎭 **Polymorphism** | `MatchEngine` calls `check.run(context)` on 6 different rule classes. `channel.deliver(message)` works the same for `TelegramChannel` and `EmailChannel`. |
| 🧱 **Abstraction** | `MatchCheck`, `NotificationChannel` and `Document` are abstract base classes (`ABC` + `@abstractmethod`). `Role` + `Permission` enums hide who-may-do-what behind `user.require(...)`. |

---

## ⌨️ CLI commands

Run `python main.py --help` or `python main.py invoice --help` for all options. 🔑 = manager only.

| Command | What it does |
|---------|--------------|
| `python main.py init-db [--seed] [--demo-users] [--reset]` | create the database (and demo data). On an old database, `init-db` upgrades it safely |
| `python main.py login --username <you>` / `logout` / `whoami` | log in (8 hours) / out / show who you are |
| `python main.py user add --username ali --name "Ali Kaya" --role staff` 🔑 | create an account (the very first one needs no login) |
| `python main.py user list` 🔑 | all accounts, incl. ones waiting for approval |
| `python main.py user approve --username ali --role staff` / `user disable --username ali` 🔑 | let someone in / turn an account off |
| `python main.py user password --username <you>` | change your own password |
| `python main.py supplier add --name "Name" [--email ..] [--iban ..]` | add a supplier (code S-n is automatic) |
| `python main.py supplier check --name "Name"` | look for possible duplicates first |
| `python main.py supplier set-bank S-1 --iban TR... --reason "..."` | change bank account → 14-day hold, invoices re-checked |
| `python main.py po create --supplier S-1 --line BOX-A:100:50.00` | create a purchase order (repeat `--line`) |
| `python main.py po list` / `po show PO-118` | list orders / ordered-received-billed per item |
| `python main.py po amend PO-118 --item BOX-A --qty 250 --reason "..."` 🔑 | authorised change of an ordered quantity |
| `python main.py receipt add --po PO-118 --line BOX-A:100` | record goods that arrived (warns about over-delivery) |
| `python main.py invoice add --po PO-118 --supplier-no AP-1 --line BOX-A:100:51.00` | enter a supplier invoice |
| `python main.py invoice list [--status ON_HOLD] [--search text]` | list invoices |
| `python main.py invoice show INV-3301` | invoice + linked order, receipts, supplier, history, approvals, payment, audit |
| **`python main.py invoice match INV-3301`** | **run the 6 rules → PAY / ASK MANAGER / HOLD (+ alert)** |
| `python main.py invoice set-price INV-3301 --item BOX-A --price 53.50 --reason "..." [--doc-ref R-1]` | correct a billed price (checked again at once) |
| `python main.py invoice approve` / `reject` / `reopen INV-3298 --reason "..."` 🔑 | manager decisions |
| `python main.py invoice pay INV-3289 [--reference EFT-1]` | record payment of a READY_TO_PAY invoice (checks again first) |
| `python main.py invoice recheck` | re-check all unpaid invoices (e.g. after a 14-day hold ended) |
| `python main.py alerts [--invoice INV-3301] [--all]` | open alerts (or all) and their delivery status |
| `python main.py audit [--limit 30]` | recent audit history |
| `python main.py report [--format json]` | summary by status |
| `python main.py notify-test [--channel telegram]` | send a test message to check your settings |

Exit codes: `0` success · `1` expected error (clear message, no traceback) · `2` wrong arguments · `130` Ctrl+C.

---

## 🔔 Turn on notifications in 1 minute

Log in as a **manager** and open **Settings** in the left menu. Nothing to edit by hand, no restart.

✈️ **Telegram** (three steps on the page)
1. In Telegram, open **@BotFather**, send `/newbot`, pick a name, and paste the token it gives you. The app checks it with Telegram and shows the bot's `@username`.
2. Click **Connect**, then **Open in Telegram** (private chat) or **Add to a group**, and press **Start**. The page notices it within 2 seconds, saves the chat and the bot sends a welcome message. The link works once and for 10 minutes.
3. Click **Send test message**.

📧 **Email (Gmail)**
1. Click **Gmail** (fills in `smtp.gmail.com`, port 587).
2. Enter your Gmail address, an **App Password** (needs 2-Step Verification; Google Account → Security → App passwords) and the address that gets the alerts. Save.
3. Click **Send test email**.

The values are saved in `.env` on this computer (created if missing, git-ignored) and used at once. The token and the password are **write-only**: the page only shows "saved" (••••), never the value. Details: [docs/features.md](docs/features.md).

🛠️ **By hand instead:** copy `.env.example` to `.env` and fill in `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_USER`, `SMTP_PASSWORD`, `ALERT_EMAIL_TO`. Check them with `python main.py notify-test` (it sends the same test message as the Settings page). Every alert saves one delivery row per channel: `PENDING` (while sending), then `SENT`, `FAILED` (with the error) or `NOT_CONFIGURED`. The app never says a message was sent unless the channel really accepted it. Only **new** alerts are sent; checking the same problem again updates the alert instead of sending it again.

---

## ✅ Tests

```bash
python -m pytest -q
```

137 tests, all run with a temporary database, fake notification channels and a temporary `.env` (no real message is ever sent, the real `.env` is never touched):

| File | What it covers |
|------|----------------|
| `test_models.py` | Money, invoice state machine, roles, IBAN checksum, name normalisation, 14-day boundaries |
| `test_services.py` | cumulative quantity table, partial invoices, over-delivery, PO amendment, price boundaries (2.00 / 2.01 / 5.00 / 5.01 %), approvals kept / invalidated, rejection + reopen, bank change (13 / 14 / 15 days), duplicate suppliers / IBANs / invoice numbers, atomic saves, payment once, stale-data payment refused, **4 threads paying at once**, alert de-duplication, FAILED / NOT_CONFIGURED delivery, audit |
| `test_auth.py` | password hashing, wrong password, same message for unknown user, lock-out after 5 tries, roles, CLI session tokens, turned-off accounts, demo accounts get different passwords |
| `test_migration.py` | a real v1 database is upgraded without losing data; duplicates flagged |
| `test_cli.py` | login required, login / logout, staff vs manager, price change, over-delivery warning, double pay, notify-test honesty |
| `test_notification_settings.py` | Settings page backend: `.env` written atomically, comments kept, created if missing (0600 on macOS/Linux); wrong token / no network give clear errors; connect code found in `/start <code>`, expires after 10 min, works once; new token clears the chat; status needs no network; settings used without restart; Gmail App Password; secrets never in responses or audit; staff 403; CSRF; alert preview |
| `test_web.py` | first-start manager setup (only once), sign-up waits for approval, staff can't manage users, change own password, last manager protected, password reset, 401 without login, CSRF (and new token after login), 403 for staff approval through the API, dashboard counts = filtered list, PO summary, duplicate number 409, pay twice 409, bank change hold |

See [docs/testing.md](docs/testing.md) and the manual checklist in [docs/manual-testing.md](docs/manual-testing.md).

## 🔒 Security

- 🔑 **Login** for CLI and web. **Every person creates their own account and password**; there are no default or shared passwords. Sign-ups stay inactive until a manager approves them. Passwords are hashed (werkzeug `scrypt`). 5 wrong passwords lock the account for 15 minutes. Unknown user and wrong password give the same message. The last manager can't be removed.
- 🧑‍⚖️ **Roles checked in the backend** (service layer), not only by hiding buttons. A staff user gets `403` from the API even with a hand-made request.
- 🍪 Web session cookie is `HttpOnly` and `SameSite=Strict`, a new session and a new CSRF token are made at login, and every POST needs the CSRF token.
- 🧾 Every financial change needs a **reason** (5–300 characters) and is written to an append-only **audit log** with user, role, old and new value.
- 🏦 IBAN checksum (mod 97) is verified. A shared IBAN needs a manager and a reason. Bank change → 14-day hold that no approval can bypass.
- 🛡️ All SQL uses `?` placeholders (no SQL injection). No `eval`, `exec` or shell commands. React escapes all text it shows.
- 🤫 Secrets only come from `.env` (git-ignored). No password is in the code. The Settings page writes them there but never sends them back: the API only says "set / not set", and the audit log records *which* setting changed, never the value. The CLI session token file `data/.cli_session` is git-ignored and only its hash is stored in the database.
- Expected errors show a short message. Unexpected server errors return a general message without a traceback.

## 📁 Repository structure

```
start.bat / start.command  double-click to start (Windows / macOS)
main.py                 CLI entry point
run_web.py              web entry point (Flask serves the API + the React build)
requirements.txt        Flask, pytest
.env.example            settings template (no real secrets)
app/
  config.py             settings from environment / .env
  exceptions.py         expected error types (incl. AuthenticationError, PermissionDeniedError)
  validators.py         turns user text into safe values (IBAN checksum, reasons, dates)
  models/               Money, Supplier, Document hierarchy, Invoice state machine, User / Role / Permission
  rules/                6 MatchCheck rules + MatchEngine
  database/             schema.sql (v2), migrations.py, connection + transactions, demo seed data
  repositories/         all SQL lives here (suppliers, orders, invoices, alerts, approvals, audit, users)
  services/             PayGuardService, AuthService, AlertService, NotificationSettingsService: shared by CLI and web
  notifications/        NotificationChannel, TelegramChannel (+ TelegramBotApi), EmailChannel
  cli/                  argparse commands and terminal output
  web/                  Flask app (login, CSRF), JSON API, serializers, static/ (React build)
frontend/               React source (Vite). Only needed to change the UI
tests/                  pytest suite (+ fixtures/schema_v1.sql for the upgrade test)
docs/                   architecture, database, OOP, testing, manual testing, bug-fix report, features, roadmap, traceability
contributions/          one file per team member
```

### 🎨 Changing the web UI

```bash
cd frontend
```

```bash
npm install
```

```bash
npm run build
```

`npm run build` writes the new build into `app/web/static`. For live editing use `npm run dev` (port 5173) while `python run_web.py` runs.

## 👥 Team

Every member owns Python files in **every layer** (models, database, rules, repositories, services, notifications, CLI, web API, tests). The exact list is in `contributions/`.

| Member | Student ID | GitHub |
|--------|-----------|--------|
| Rosha Vafaee Shahi | 2309116505 | [roshavafaei](https://github.com/roshavafaei) |
| Seyedfarnam Niroomand | 2509015231 | [Farnam-N](https://github.com/Farnam-N) |
| Mohamed A Khalifa Omar | 2509115214 | [mohamedelmismary](https://github.com/mohamedelmismary) |
| Borna Anlar | 2509115360 | [borna111184-creator](https://github.com/borna111184-creator) |

## 🔭 Future work

Planned, **not built yet**. Problem, design, code it builds on, risks and size per item: [docs/roadmap.md](docs/roadmap.md).

- ⚖️ **Configurable rules per company** (price limits, 100,000 TL limit, 14-day bank hold, 7-day duplicate window): stored in the database, changed with **four-eyes** (one manager proposes, a different one approves), fully audited, each check remembers its rule version, open invoices re-checked.
- 👤 **Per-user notifications:** everyone links their own Telegram with the same one-time link, picks Telegram / email / both; approval alerts go only to managers.
- 🧾 **Digest:** one action that raises several alerts (e.g. a bank change holding 5 invoices) sends one combined message.
- ☁️ **Hosted (SaaS) version:** one shared bot with a "Connect Telegram" button, email from our own domain, encrypted secrets, separated company data, KVKK / GDPR.
- 🔧 **Small items:** QR code for the connect link, a Disconnect button, "Open invoice" buttons in Telegram.

## 🚧 Known limitations

- One currency (TL). Payments are **recorded**, not sent: there is no bank connection.
- Telegram/email delivery needs your own bot and email account (set them up on the **Settings** page). Without them, alerts are saved with status `NOT_CONFIGURED` and the Alerts page shows the text that would have been sent. We verified real delivery live on 2026-11-27 (Telegram group + Gmail, by `.env` and again through the Settings page).
- An unused Telegram connect link is lost if the app restarts (the code is kept in memory); just click **Connect** again. A value set as a real system environment variable wins over `.env` at the next start.
- The 14-day hold ends by date. The web app re-checks changed invoices when it starts; in the CLI run `python main.py invoice recheck` (or just `invoice match`) after the hold ends.
- SQLite fits one office. Many users writing at the same time would need PostgreSQL.

## 🛠️ Troubleshooting

| Problem | Fix |
|---------|-----|
| `Please log in first` | `python main.py login --username <your username>` |
| Forgot your password | ask a manager: Users → Reset password |
| `Your account is not active` | a manager must approve it on the Users page |
| `start.bat` says Python was not found | install Python from python.org and tick "Add python.exe to PATH" |
| `Too many wrong passwords. Account locked until ...` | wait 15 minutes |
| `Database ... is not set up yet` | `python main.py init-db --seed` |
| `Database already has data` | `init-db` alone upgrades safely; `init-db --reset --seed` starts from zero |
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `No such file: requirements.txt` | you are in the wrong folder: `cd` into the folder that has `main.py` |
| Web page says "Web UI not built" | `app/web/static` is missing. Run `cd frontend`, `npm install`, `npm run build` |
| Web says "Security token missing or wrong" | reload the page (the token changes when you log in) |
| Telegram status `FAILED` | Settings → Telegram → **Send test message** shows the reason. Wrong token: paste it again from @BotFather. Bot removed from the group: **Connect another chat** |
| Gmail test says "refused the login" | use an App Password (16 letters), not your normal password; 2-Step Verification must be on |
| Settings says "This bot has a webhook set" | the bot is used by another program. Use a new bot from @BotFather |
| Bank-change demo stops holding | the seed sets the change to 6 days ago. Re-seed within a week of the demo |
