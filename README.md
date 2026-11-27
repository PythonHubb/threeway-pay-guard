# 🛡️ ThreeWay Pay Guard

💸 **Stop paying wrong supplier bills.**

Before a company pays a supplier, ThreeWay Pay Guard compares three documents: the **purchase order** (what we ordered), the **goods receipt** (what arrived) and the **invoice** (what they bill). It runs 6 business rules and gives one decision: ✅ **PAY**, 🟡 **ASK MANAGER** or ⛔ **HOLD**. It saves everything in SQLite (decision, history, audit trail) and sends an alert with the next step.

> 🎓 COE203 Advanced Python · PythonHub Team · Python OOP + SQLite · argparse CLI · Flask API + React web UI (bonus) · Telegram + email alerts

---

## 🎬 Video walkthrough

⏱️ **Short on time?** This video shows the whole app step by step, with voice-over: how to start it, create the first account, check an invoice, approve and pay, and turn on Telegram and email alerts. The written steps below show the same things as text.

[![ThreeWay Pay Guard: full walkthrough, 13 minutes (click to watch on YouTube)](docs/media/thumbnail.png)](https://youtu.be/phBH5DRvUVY)

▶️ **Full walkthrough (13 minutes, 1080p, voice-over):** [watch on YouTube](https://youtu.be/phBH5DRvUVY)

📱 **90-second preview:** the 3-way check and a live Telegram alert.

https://github.com/user-attachments/assets/ddf2ea78-aaea-4f3a-8b04-29731549942f


**Chapters**

| Time | Chapter |
|------|---------|
| 0:00 | The problem |
| 0:48 | Getting started |
| 1:52 | The dashboard |
| 2:41 | The three-way check |
| 4:42 | Team and roles |
| 5:56 | Manager approval and payment |
| 7:19 | Fraud protections |
| 9:25 | Turn on notifications |
| 11:32 | The alerts page |
| 12:06 | Quality and security |
| 12:47 | What comes next |

🔐 The Telegram and email parts of the video were recorded with a test bot and a test email account. No real tokens or passwords are shown.

---

## 🚀 How to run it, step by step

Each step says what to do, what you will see 👀, and what to do next ➡️.

### Step 1 · 🧰 Requirements

- **Python 3.10 or newer** from [python.org](https://www.python.org). On Windows, tick **"Add python.exe to PATH"** during the installation.
- An internet connection the **first** time only (to install the 2 packages: Flask and pytest).
- You do **not** need Node.js, a database server or any online account. The React web UI is already built into `app/web/static/`. You need Node.js only if you want to change the UI (see [Changing the web UI](#-changing-the-web-ui)).

➡️ **Next:** start the app.

### Step 2 · ⚡ The easy way: double-click

1. Unzip the project and open the folder that has `main.py` and `start.bat` in it.
2. 🪟 **Windows:** double-click **`start.bat`**. 🍎 **macOS:** double-click **`start.command`** (the first time: right-click → **Open**).

👀 **What you will see:** a black terminal window. On the **first start only** it prints `First start: preparing the app. This takes about 1 minute...`. Then it:

- creates a virtual environment (`.venv/`),
- installs the packages from `requirements.txt`,
- creates the database `data/threeway.db` with **fictional demo data** (5 suppliers, orders, receipts and invoices). It creates **no accounts**.

Then it prints:

```text
Open the link below in your browser. Each person logs in there with their own account.
ThreeWay Pay Guard running at http://127.0.0.1:5000  (Ctrl+C to stop)
```

About 3 seconds later your browser opens **http://127.0.0.1:5000**.

⚠️ Keep the black window open while you use the app. Close it (or press **Ctrl+C**) to stop the app. The next time, the same double-click starts the app in a few seconds.

➡️ **Next:** create the first account in the browser.

### Step 3 · 👤 First start: create the manager account

👀 **What you will see:** a page titled **"Welcome! Create the manager account"**. It says the account you create now is the **manager**, and that you choose your own password.

![First start page](docs/screenshots/13-first-start.png)

Fill in the fields:

| Field | What to type | Example (the placeholder in the form) |
|-------|--------------|---------------------------------------|
| **Full name** | your real name | `e.g. Yiğit Bekir Kaya` |
| **Username** | letters, numbers and `_` only (max 30) | `e.g. ybkaya` |
| **Password** | your own password | rule: **at least 8 characters, letters and numbers** |
| **Repeat password** | the same password again | |

Click **Create manager account**.

👀 **What you will see:** you are logged in at once. A small message says **"Welcome, Yiğit Bekir Kaya"** and the **Dashboard** opens. The left menu shows **Dashboard, Invoices, Orders & receipts, Suppliers, Alerts**, and (because you are a manager) **Users** and **Settings**. Your name, your role (**Manager**), **My account** and **Log out** are at the bottom left.

- ❌ A short password gives: `Password must have at least 8 characters.`
- 🔒 This page appears only while there are **no accounts**. After the first manager exists, everyone else uses **Create an account** on the login page (step 6).

➡️ **Next:** look at the dashboard.

### Step 4 · 📊 Log in and the Dashboard

Later, you log in on the **Log in** page with your username and password.

![Dashboard](docs/screenshots/02-dashboard.png)

👀 **What you will see** (title **"Accounts payable"**). With fresh demo data the numbers are:

| Card | Fresh demo data | Meaning |
|------|-----------------|---------|
| ⛔ **On hold** | 3 · 81,550.00 TL | blocked: fix the problem first |
| 🟡 **Needs approval** | 2 · 188,980.00 TL | waiting for a manager |
| ✅ **Ready to pay** | 2 · 20,440.00 TL | all checks passed |
| 💰 **Paid** | 10 · 68,445.00 TL | payment recorded |

(The screenshot above was taken after INV-3301 was checked, so it shows 3 under Ready to pay.)

- 🖱️ **Click a card** to open the invoice list, already filtered by that status.
- 🏷️ Below the cards: small chips such as **"1 not checked yet"** (that is INV-3301) and **"8 open alert(s)"**.
- 📋 **Work queue:** every invoice that waits for a check, a fix or a decision (8 with fresh data). Click a row to open the invoice.
- 🔔 **Latest open alert:** with fresh data it is INV-3298: *"Manager approval needed. Amount: Total 124,080.00 TL is above the 100,000.00 TL limit."* with its **Next step**.
- 📈 **Invoices per month:** a bar chart of the last 6 months. Red = invoices held now.
- 🌙☀️ The **sun/moon button** (top right) switches dark and light mode.

➡️ **Next:** check your first invoice.

### Step 5 · 🧾 Guided demo: check INV-3301

**📏 The rule (price):** the billed unit price is compared with the purchase order price.

| Billed price vs PO price | Decision |
|--------------------------|----------|
| up to **2%** above | ✅ **PAY** |
| more than 2%, up to **5%** above | 🟡 **ASK MANAGER** |
| more than **5%** above | ⛔ **HOLD** |

**📦 The example:** INV-3301 bills **BOX-A at 51.00 TL**. PO-118 ordered it at **50.00 TL**. 100 were ordered, 100 arrived and 100 are billed. That is **+2%**, so ✅ **PAY**.

1. Click **INV-3301** in the work queue (or open **Invoices**).

   👀 The status is **Not checked** and the page says *"Not checked yet. Press “Run 3-way check”."* The **three documents** table shows: Ordered **100** · PO price **50.00 TL** · Received **100** · Billed before **0** · Billed now **100** · Billed price **51.00 TL** · Difference **+2.00%**.

2. Click **▶ Run 3-way check**.

   👀 A big **PAY** banner: *"All checks passed."* · *"Next step: Invoice is ready to pay."* Below it, the 6 rules each show **Pay**. The status becomes **Ready to pay** and a **Record the payment** card appears.

**✏️ The change:** the supplier sends a new bill with a higher price.

3. In **Correct a billed price**: Item **BOX-A (now 51.00 TL)**, New unit price **`53.50`**, a reason (at least 5 characters, for example *Supplier sent a new bill*). Click **Save price and re-check**.

   👀 The invoice is checked again at once. That is **+7%**, so ⛔ **HOLD**:
   - banner **HOLD**: *"Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%)."*
   - **Next step:** *"Ask the supplier for a corrected invoice before paying."*
   - the Difference column turns red (**+7.00%**),
   - an **alert opens** (*Invoice ON HOLD*, severity High, *350.00 TL at risk*),
   - **Alert delivery:** `telegram` **Not configured**, `email` **Not configured** (nothing was sent, because notifications are not set up yet; see step 7).

**💾 Where it is saved:** reload the page (**F5**). Nothing is lost:

- **Check history** (*saved in the database*): **Hold** (*price change of BOX-A*) on top, then the earlier **Pay**.
- **Audit trail:** *checked*, *price changed* (`BOX-A: 51.00 TL → BOX-A: 53.50 TL` with your reason and your username), *checked*, *invoice created*.
- The open alert is also on the **Alerts** page.
- ⛔ The **Mark as paid** button is gone. Even a direct API call to pay is refused: `Invoice INV-3301 is ON_HOLD; only READY_TO_PAY invoices can be paid.`

🧪 **More demo invoices to try:**

| Open | You will see | Why |
|------|--------------|-----|
| **INV-3298** | 🟡 Needs approval | +3.4% price **and** above 100,000 TL |
| **INV-3295** | ⛔ On hold, *"8 day(s) left"* | Ege Logistics changed its bank account 6 days ago |
| **INV-3290** | ⛔ On hold | the same 500 tape rolls were already billed and paid on INV-3288 |
| **INV-3285** | ⛔ On hold, no Approve button even for a manager | 40 chairs billed, only 30 received |
| **INV-3289** / **INV-3297** | ✅ Ready to pay → **Mark as paid** | everything matches |
| **Orders & receipts** → PO-118 → BOX-A `150` | red *"(+150 extra)"* warning | more arrived than ordered |

➡️ **Next:** add a staff user.

### Step 6 · 👥 Staff sign-up and manager approval

1. **The new person** opens the app. On the **Log in** page they click **Create an account**, then type their full name, username and their **own** password.

   👀 *"Account created. A manager must approve it before you can log in."* If they try to log in now: *"Your account is not active. A manager must approve it first."*

2. **The manager** opens **Users** (left menu).

   👀 The new account is in **Waiting for approval / turned off**. Click **Finance staff** (or **Manager**) to let them in. In **Active accounts** the manager can also change a role, **Reset password** (a temporary password is shown once) or **Turn off** an account.

3. **The staff user** logs in.

| Role | Can do | Can't do |
|------|--------|----------|
| 👩‍💼 **Finance staff** | add suppliers, orders, receipts and invoices · run checks · correct prices (with a reason) · record payments | approve / reject / reopen invoices · amend orders · allow a shared IBAN · Users page · Settings page |
| 🧑‍⚖️ **Manager** | everything staff can do, **plus** the things in the right column | |

👀 A staff user does not see **Users** or **Settings** in the menu. On INV-3298 they see *"A manager must log in and approve or reject this invoice. Finance staff can't approve."* The role is checked in the backend too: a hand-made API call gets `403` with *"Can Yilmaz (Finance staff) is not allowed to approve invoices."*

4. **The manager** opens INV-3298, writes a reason in **Manager decision** and clicks **Approve**. 👀 The banner becomes **PAY** with *"Approved by …"*. Status: **Ready to pay**.

🔑 Anyone can change their own password under **My account** (bottom left). 5 wrong passwords lock an account for 15 minutes.

➡️ **Next:** turn on alerts.

### Step 7 · 🔔 Turn on notifications (manager only)

Open **Settings** in the left menu (page title **Notifications**). There is nothing to edit by hand and no restart.

✈️ **Telegram (3 steps on the page)**

1. **Create a bot and paste its token.** In Telegram, open **@BotFather**, send `/newbot`, choose a name and a username that ends in `bot` (for example `@payguard_demo_bot`). BotFather replies with a token like `123456789:AAE-demo...`. Paste it and click **Check and save**. 👀 The app asks Telegram if the token works, then shows *"Bot @payguard_demo_bot saved."*
2. **Connect the chat that gets the alerts.** Click **Connect**, then **Open in Telegram** (private chat) or **Add to a group**, and press **Start** in Telegram. 👀 The page shows *"Waiting for Start in Telegram… code expires in 10:00"* and counts down. It checks every 2 seconds. When it finds your **Start**, it saves the chat and the bot sends a welcome message there. The link works once and for 10 minutes.
3. **Check it works.** Click **Send test message**. 👀 A **Sent** label, and the test message arrives in Telegram.

📧 **Email (Gmail)**

1. Click **Gmail**. It fills in `smtp.gmail.com` and port `587`.
2. **Send from (email account):** for example `payguard.demo@gmail.com`. **App Password:** a 16-letter Google App Password (not your normal password; 2-Step Verification must be on; Google Account → Security → App passwords). **Send alerts to:** the address that gets the alerts. Click **Save email settings**.
3. Click **Send test email**.

👀 When both cards say **Ready**, the next new alert is sent to Telegram and email, and its delivery status shows **Sent**.

🚫 **If notifications are not set up:** nothing is sent and the app never pretends it was. Each alert saves the status **NOT CONFIGURED** per channel. On the **Alerts** page, open **"Show the message that would have been sent"** to read the exact text:

```text
Invoice ON HOLD
Invoice: INV-3301 (Anadolu Packaging)
Why: Price: Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%). (350.00 TL at risk)
Next step: Ask the supplier for a corrected invoice before paying.
```

🔒 **Where the settings go:** into a `.env` file **on this computer only** (created if it is missing). `.env` is in `.gitignore`, so it is **never committed**. The bot token and the password are **write-only**: after saving, the page only shows that they are saved (••••), never the value. The audit log records *which* setting changed, never the value.

🛠️ **By hand instead:** copy `.env.example` to `.env` and fill in `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_USER`, `SMTP_PASSWORD` and `ALERT_EMAIL_TO`. Then check with `python main.py notify-test`. More details: [docs/features.md](docs/features.md).

➡️ **Next (optional):** the terminal way.

### Step 8 · ⌨️ The terminal way (CLI)

Use this if you prefer typing, or to show the **argparse CLI**. Type the commands **one at a time** in the project folder.

**8.1 Create and turn on a virtual environment**

🪟 Windows (PowerShell):

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell says scripts are disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` and activate again. 🍎🐧 macOS / Linux: `python3 -m venv .venv`, then `source .venv/bin/activate`.

**8.2 Install the packages**

```powershell
pip install -r requirements.txt
```

**8.3 Create the database with demo data**

```powershell
python main.py init-db --seed
```

👀

```text
Database ready: ...\data\threeway.db
Demo data loaded (fictional suppliers, orders, receipts and invoices).

No accounts yet. Start the app (python run_web.py or start.bat) and open it in the browser:
it asks you to create the first manager account with your own password.
(Terminal only: python main.py user add --username <name> --name "Full Name" --role manager)
```

**8.4 Create the first manager** (only possible while there are no accounts; it asks for a new password, which stays invisible while you type). If you already made your account in the browser, skip this.

```powershell
python main.py user add --username ybkaya --name "Yigit Bekir Kaya" --role manager
```

👀 `Created first user ybkaya (Manager). Now: python main.py login --username ybkaya`

**8.5 Log in** (asks for your password)

```powershell
python main.py login --username ybkaya
```

👀 `Logged in as Yigit Bekir Kaya (Manager). The CLI remembers you for 8 hours.`

**8.6 Show the invoice and its linked records**

```powershell
python main.py invoice show INV-3301
```

👀 (shortened)

```text
Invoice INV-3301   status: RECEIVED
Supplier invoice no.: AP-3301    date: 2026-11-26    total: 5,100.00 TL

Linked records (foreign keys):
  invoice INV-3301 -> purchase order PO-118 (2026-11-20, total 5,000.00 TL)
  invoice INV-3301 -> supplier S-1 Anadolu Packaging
  purchase order PO-118 -> receipt GR-601 (2026-11-25)

Item   Ordered  PO price  Received  Billed before  Billed now  Billed price   Diff
BOX-A      100  50.00 TL       100              0         100      51.00 TL  2.00%

Check history (newest first):
  not checked yet -> run: python main.py invoice match INV-3301
```

(The dates depend on the day you seed: the demo data is always relative to today.)

**8.7 Run the 3-way check**

```powershell
python main.py invoice match INV-3301
```

👀

```text
Checking INV-3301  (Anadolu Packaging, 5,100.00 TL)
───────────────────────────────────────────────────
  PAY                    Quantity      Ordered, received and billed quantities match.
  PAY                    Price         Prices are within 2.0% of the order (BOX-A: 2.00%).
  PAY                    Duplicate     No earlier invoice looks like this one.
  PAY                    Bank account  Bank account has not changed in the last 14 days.
  PAY                    Shared IBAN   No other supplier uses this bank account.
  PAY                    Amount        Total is under the 100,000.00 TL limit.

DECISION: PAY   ->  status READY TO PAY
Next step: Invoice is ready to pay.  (pay with: python main.py invoice pay INV-3301)
```

**8.8 Change the price (+7%)**

```powershell
python main.py invoice set-price INV-3301 --item BOX-A --price 53.50 --reason "Supplier sent a new bill"
```

👀 It checks again by itself:

```text
INV-3301: BOX-A price set to 53.50 TL. Checking again automatically...

Checking INV-3301  (Anadolu Packaging, 5,350.00 TL)
───────────────────────────────────────────────────
  PAY                    Quantity      Ordered, received and billed quantities match.
  HOLD                   Price         Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%).
  ...  (the other 4 rules: PAY)

DECISION: HOLD   ->  status ON HOLD

!! ALERT: Invoice ON HOLD
   Why:       Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%).
   Next step: Ask the supplier for a corrected invoice before paying.
   telegram  NOT CONFIGURED  Settings missing in .env; nothing was sent.
   email     NOT CONFIGURED  Settings missing in .env; nothing was sent.
```

Run `invoice match INV-3301` again and it says `(this alert was already open, so it was updated and NOT sent again)`.

**8.9 Alerts**

```powershell
python main.py alerts
```

👀 All open alerts. The one for INV-3301 (shortened):

```text
#9 HOLD HIGH   OPEN     PRICE              INV-3301 (Anadolu Packaging)  updated 2026-11-27 17:21:25
   Price: Price of BOX-A is 7.00% above PO-118, 350.00 TL extra (limit 5.0%).  [350.00 TL at risk]
   Next step: Ask the supplier for a corrected invoice before paying.
   telegram  NOT CONFIGURED  Settings missing in .env; nothing was sent.
   email     NOT CONFIGURED  Settings missing in .env; nothing was sent.
```

**8.10 Audit history**

```powershell
python main.py audit
```

👀 Newest first (shortened):

```text
2026-11-27 17:21:25  INV-3301   CHECKED                  ybkaya   HOLD manual
2026-11-27 17:21:24  INV-3301   CHECKED                  ybkaya   HOLD price change of BOX-A
2026-11-27 17:21:24  INV-3301   PRICE_CHANGED            ybkaya   BOX-A: 51.00 TL -> BOX-A: 53.50 TL Supplier sent a new bill
```

**8.11 Report**

```powershell
python main.py report
```

👀

```text
Invoice report
Status          Invoices          Total
RECEIVED               0        0.00 TL
RECHECK                0        0.00 TL
READY TO PAY           2   20,440.00 TL
NEEDS APPROVAL         2  188,980.00 TL
ON HOLD                4   86,900.00 TL
REJECTED               0        0.00 TL
PAID                  10   68,445.00 TL

Open alerts: 9
```

Add `--format json` for JSON output. To start the web app from the terminal: `python run_web.py`, then open **http://127.0.0.1:5000** (stop with **Ctrl+C**). The CLI and the web app use the **same database**.

### Step 9 · 🔄 Start again from zero

```powershell
python main.py init-db --reset --seed
```

⚠️ **Warning:** this **deletes the whole database: all data and all accounts**. You must create the first manager again.

👀 `Deleted old database ...` · `Database ready: ...` · `Demo data loaded ...` · `No accounts yet. ...`

(`init-db --seed` alone on a database that already has data refuses with `Database already has data. Use --reset --seed to start fresh ...`, so you can't delete data by accident. `init-db` without `--seed` only upgrades an old database safely.)

---

## 🤔 The problem

Companies lose money when they pay:

- for goods that never arrived, or more than they ordered,
- a higher price than agreed,
- the same bill twice,
- or to a fake bank account ("we changed our bank, please pay here").

Large companies use a **three-way match** to stop this. Small companies usually check by eye. This app does the check automatically, explains every decision and records who did what.

**Target users:** accountants and finance managers in small and medium companies.

## ⚖️ Business rules

All 6 rules are in [`app/rules/checks.py`](app/rules/checks.py). The limits are in `Settings` ([`app/config.py`](app/config.py)).

| # | Rule | ✅ PAY | 🟡 ASK MANAGER | ⛔ HOLD |
|---|------|-------|----------------|--------|
| 1 | **Quantity (cumulative):** for each item, *billed now + billed before on the same PO* ≤ ordered **and** ≤ received | yes | | over-billing, billing goods that didn't arrive, item not on the order |
| 2 | **Price:** billed unit price vs PO price | ≤ 2% above | > 2% and ≤ 5% | > 5% above |
| 3 | **Duplicate:** same supplier invoice number (ignoring spaces, dashes and case), or the same total within 7 days | | | the later copy is held |
| 4 | **Bank account:** the supplier changed its IBAN less than 14 days ago | | | security hold (can't be approved away) |
| 5 | **Shared IBAN:** another supplier uses the same IBAN without a manager's written reason | | | fraud risk |
| 6 | **Amount:** total above 100,000.00 TL | | needs a manager | |

The **most serious result wins**. Every result also shows the **money at risk**. A manager approval can only turn 🟡 ASK MANAGER into ✅ PAY. It can never remove a ⛔ HOLD.

📦 **Example of the cumulative rule:** 100 ordered, 250 received (150 too many).

| Invoice | Billed | Billed before | Decision | Why |
|---------|--------|---------------|----------|-----|
| INV-A | 100 | 0 | ✅ PAY | within what was ordered and received |
| INV-B | 250 | 100 | ⛔ HOLD | 250 units not authorised (only 100 were ordered, and they are already billed) |

The extra 150 boxes can only be paid if a **manager amends the purchase order** (with a reason). Partial invoices are fine: 60 + 40 = 100 are both PAY. A third invoice for even 1 more unit is HOLD. Rejected invoices don't count as billed.

## 🔄 Invoice life cycle

```text
            run check
RECEIVED ─────────────► READY_TO_PAY ──pay (checks again first)──► PAID (final)
(Not checked)      ├──► NEEDS_APPROVAL ──manager approves──► READY_TO_PAY
                   └──► ON_HOLD (fix the problem, then it is checked again)

any change to price / receipt / bank / order ──► RECHECK ──► checked again automatically
manager rejects ──► REJECTED (can't be checked or paid) ──manager reopens──► RECEIVED
```

- **Approved ≠ paid.** Approval moves the invoice to Ready to pay. Paying is a separate step, saved in the `payments` table with amount, reference, user and time. It only **records** the payment: there is no bank connection.
- **Pay always checks again.** Inside a locked transaction the rules run again. If anything changed, the payment is refused and the invoice gets its new status.
- **A repeated check keeps a valid approval.** The approval is tied to a fingerprint (hash) of the data. It is cancelled only when the data really changes.

## 🗄️ Why SQLite

- **Workload:** 1 to 2 accountants on one office computer, a few hundred invoices a month.
- **Transactions:** a decision, the new status, the audit entry and the alert are saved **together or not at all**. SQLite gives full ACID transactions in one file, with no server to install, so anyone can clone the repo and run it.
- **Payments use `BEGIN IMMEDIATE`** (a write lock at the start), so two payments of the same invoice never run at the same time. A `UNIQUE(invoice_id)` on `payments` is a second safety net. This is tested with 4 threads paying at once.
- A big team entering invoices all day would need a server database like PostgreSQL. This app doesn't.

🔁 **Upgrading:** a database from the first version is upgraded automatically (`PRAGMA user_version`). **No data is deleted.** Details: [docs/database.md](docs/database.md).

## 🏗️ How it is built

```text
React web UI ──HTTP/JSON──> Flask API (app/web) ─┐   login + CSRF on every request
                                                  ├──> PayGuardService / AuthService (app/services) ──> rules (app/rules)
argparse CLI (app/cli) ───────────────────────────┘           │                                       models (app/models)
                                                              ├──> repositories (app/repositories) ──> SQLite
                                                              └──> AlertService ──> notifications ──> Telegram / SMTP
```

**One service, two front ends.** The CLI and the web API call the **same** `PayGuardService`. The service checks the user's role, so a staff user can't approve even by calling the API directly. All SQL is in the repositories. See [docs/architecture.md](docs/architecture.md).

### 🧩 OOP in one table

Details and a UML diagram: [docs/oop.md](docs/oop.md).

| Concept | Where |
|---------|-------|
| 🧱 **Abstraction + 🎭 polymorphism** | `MatchCheck` is an abstract class (`ABC`, `@abstractmethod run()`). 6 subclasses: `QuantityCheck`, `PriceToleranceCheck`, `DuplicateCheck`, `BankChangeCheck`, `SharedBankAccountCheck`, `LargePaymentCheck`. `MatchEngine.evaluate()` calls `check.run(ctx)` on each one without knowing which rule it is. |
| 🌳 **Inheritance** | `Document` (abstract) → `PricedDocument` → `PurchaseOrder` / `Invoice`; `Document` → `GoodsReceipt`; `DocumentLine` → `PricedLine`. |
| 📐 **Template method** | `NotificationChannel.deliver()` does the same steps for every channel (configured? → send → SENT / FAILED). Only `_send()` differs in `TelegramChannel` and `EmailChannel`. |
| 🔐 **Encapsulation + immutability** | `Money` is a **frozen dataclass** that stores whole **kuruş as `int`**, so money never has float rounding errors. `Decimal` is only used to parse input and to compute exact percentages. `Invoice` keeps `_status` private and changes it only through methods that block wrong steps. |
| 🗃️ **Base class for data access** | `Repository` holds the connection and a safe `_insert()`. All 8 repository classes inherit it. |
| 🏷️ **Enums** | `InvoiceStatus`, `Decision` (with `severity`), `Role` and `Permission`. `user.require(Permission.X)` hides who may do what. |
| 🧩 **Composition** | `MatchEngine` has a list of rules. `PayGuardService` has repositories, an engine and an `AlertService`. |

---

## ⌨️ CLI commands

Run `python main.py --help` or `python main.py invoice --help` for all options. 🔑 = manager only.

| Command | What it does |
|---------|--------------|
| `python main.py init-db [--seed] [--demo-users] [--reset]` | create the database (and demo data). On an old database, `init-db` upgrades it safely |
| `python main.py login --username <you>` / `logout` / `whoami` | log in (8 hours) / log out / show who you are |
| `python main.py user add --username ali --name "Ali Kaya" --role staff` 🔑 | create an account (the very first one needs no login) |
| `python main.py user list` 🔑 | all accounts, including ones waiting for approval |
| `python main.py user approve --username ali --role staff` / `user disable --username ali` 🔑 | let someone in / turn an account off |
| `python main.py user password --username <you>` | change your own password |
| `python main.py supplier add --name "Name" [--email ..] [--iban ..]` | add a supplier (code S-n is automatic) |
| `python main.py supplier list` / `supplier check --name "Name"` | list suppliers / look for possible duplicates first |
| `python main.py supplier set-bank S-1 --iban TR... --reason "..."` | change the bank account → 14-day hold, invoices re-checked |
| `python main.py po create --supplier S-1 --line BOX-A:100:50.00` | create a purchase order (repeat `--line`) |
| `python main.py po list` / `po show PO-118` | list orders / ordered, received and billed per item |
| `python main.py po amend PO-118 --item BOX-A --qty 250 --reason "..."` 🔑 | authorised change of an ordered quantity |
| `python main.py receipt add --po PO-118 --line BOX-A:100` | record goods that arrived (warns about over-delivery) |
| `python main.py invoice add --po PO-118 --supplier-no AP-1 --line BOX-A:100:51.00` | enter a supplier invoice |
| `python main.py invoice list [--status ON_HOLD] [--search text]` | list invoices |
| `python main.py invoice show INV-3301` | invoice + linked order, receipts, supplier, history, approvals, payment, activity |
| **`python main.py invoice match INV-3301`** | **run the 6 rules → PAY / ASK MANAGER / HOLD (+ alert)** |
| `python main.py invoice set-price INV-3301 --item BOX-A --price 53.50 --reason "..." [--doc-ref R-1]` | correct a billed price (checked again at once) |
| `python main.py invoice approve` / `reject` / `reopen INV-3298 --reason "..."` 🔑 | manager decisions |
| `python main.py invoice pay INV-3289 [--reference EFT-1]` | record payment of a READY_TO_PAY invoice (checks again first) |
| `python main.py invoice recheck` | re-check all unpaid invoices (for example after a 14-day hold ended) |
| `python main.py alerts [--invoice INV-3301] [--all]` | open alerts (or all) and their delivery status |
| `python main.py audit [--limit 30]` | recent audit history |
| `python main.py report [--format json]` | summary by status |
| `python main.py notify-test [--channel telegram]` | send a test message to check your settings |

Exit codes: `0` success · `1` expected error (a clear message, no traceback) · `2` wrong arguments · `130` Ctrl+C.

## ✅ Tests

```bash
python -m pytest -q
```

👀 Result of our last run: **`137 passed`** (about 2.5 minutes).

All tests use a temporary database, fake notification channels and a temporary `.env`. No real message is ever sent and the real `.env` is never touched.

| File | What it covers |
|------|----------------|
| [`test_models.py`](tests/test_models.py) | Money, invoice state machine, roles, IBAN checksum, name normalisation, 14-day boundaries |
| [`test_services.py`](tests/test_services.py) | cumulative quantity table, partial invoices, over-delivery, PO amendment, price boundaries (2.00 / 2.01 / 5.00 / 5.01 %), approvals kept / cancelled, rejection + reopen, bank change (13 / 14 / 15 days), duplicate suppliers / IBANs / invoice numbers, atomic saves, payment once, stale-data payment refused, **4 threads paying at once**, alert de-duplication, FAILED / NOT_CONFIGURED delivery, audit |
| [`test_auth.py`](tests/test_auth.py) | password hashing, wrong password, same message for unknown user, lock-out after 5 tries, roles, CLI session tokens, turned-off accounts, demo accounts get different passwords |
| [`test_migration.py`](tests/test_migration.py) | a real version-1 database is upgraded without losing data; upgrading twice does nothing |
| [`test_cli.py`](tests/test_cli.py) | login required, login / logout, staff vs manager, price change, over-delivery warning, double pay, `notify-test` never claims "sent" |
| [`test_notification_settings.py`](tests/test_notification_settings.py) | Settings page backend: `.env` written safely, comments kept, created if missing; wrong token / no network give clear errors; connect code expires after 10 minutes; new token clears the chat; settings used without restart; Gmail App Password; secrets never in responses or audit; staff 403; CSRF; alert preview |
| [`test_web.py`](tests/test_web.py) | first-start manager (only once), sign-up waits for approval, staff can't manage users, change own password, last manager protected, password reset, 401 without login, CSRF, 403 for staff approval through the API, dashboard counts, PO summary, duplicate number 409, pay twice 409, bank change hold |

More: [docs/testing.md](docs/testing.md) and the manual click-through checklist [docs/manual-testing.md](docs/manual-testing.md).

## 🔒 Security

- 🔑 **Login** for the CLI and the web. Everyone creates their **own** account and password; there are no default or shared passwords. Sign-ups stay inactive until a manager approves them. Passwords are saved only as a hash (werkzeug `scrypt`). 5 wrong passwords lock the account for 15 minutes. Unknown user and wrong password give the same message. The last manager can't be removed.
- 🧑‍⚖️ **Roles are checked in the backend** (service layer), not only by hiding buttons. A staff user gets `403` from the API even with a hand-made request.
- 🍪 The web session cookie is `HttpOnly` and `SameSite=Strict`. A new session and a new CSRF token are made at login, and every POST needs the CSRF token.
- 🧾 Every financial change needs a **reason** (5 to 300 characters) and is written to an append-only **audit log** with user, role, old value and new value.
- 🏦 The IBAN checksum (mod 97) is checked. A shared IBAN needs a manager and a reason. A bank change starts a 14-day hold that no approval can bypass.
- 🛡️ All SQL uses `?` placeholders (no SQL injection). No `eval`, `exec` or shell commands. React escapes all text it shows.
- 🤫 Secrets only come from `.env` (git-ignored). No password is in the code. The Settings page writes them there but never sends them back. The CLI session token file `data/.cli_session` is git-ignored, and only a hash of the token is in the database.
- Expected errors show a short message. Unexpected server errors return a general message without a traceback.

## 📁 Repository structure

```text
start.bat / start.command   double-click to start (Windows / macOS)
main.py                     CLI entry point
run_web.py                  web entry point (Flask serves the API + the React build)
requirements.txt            Flask, pytest
.env.example                settings template (no real secrets)
app/
  config.py                 settings from environment / .env
  exceptions.py             expected error types
  validators.py             turns user text into safe values (IBAN checksum, reasons, dates)
  models/                   Money, Supplier, Document hierarchy, Invoice state machine, User / Role / Permission
  rules/                    6 MatchCheck rules + MatchEngine
  database/                 schema.sql, migrations.py, connection + transactions, demo seed data
  repositories/             all SQL lives here
  services/                 PayGuardService, AuthService, AlertService, NotificationSettingsService
  notifications/            NotificationChannel, TelegramChannel (+ TelegramBotApi), EmailChannel
  cli/                      argparse commands and terminal output
  web/                      Flask app (login, CSRF), JSON API, serializers, static/ (React build)
frontend/                   React source (Vite). Only needed to change the UI
tests/                      pytest suite (+ fixtures/schema_v1.sql for the upgrade test)
docs/                       architecture, database, OOP, testing, manual testing, bug-fix report,
                            features, roadmap, traceability, screenshots/, media/thumbnail.png
contributions/              one file per team member: who wrote what
```

### 🎨 Changing the web UI

You need Node.js for this. Then:

```bash
cd frontend
```

```bash
npm install
```

```bash
npm run build
```

`npm run build` writes the new build into `app/web/static`. For live editing, use `npm run dev` (port 5173) while `python run_web.py` runs.

## 📚 More documentation

| Document | What is in it |
|----------|---------------|
| [docs/architecture.md](docs/architecture.md) | layers, the core `match_invoice` action, payment, web request flow |
| [docs/database.md](docs/database.md) | ER diagram, all tables, foreign keys, migration |
| [docs/oop.md](docs/oop.md) | UML class diagram and the OOP pillars |
| [docs/testing.md](docs/testing.md) | test results and notification tests |
| [docs/manual-testing.md](docs/manual-testing.md) | a click-through of every page with expected results |
| [docs/bug-fix-report.md](docs/bug-fix-report.md) | the bugs we fixed in version 2 |
| [docs/features.md](docs/features.md) | the in-app notification setup |
| [docs/requirements-traceability.md](docs/requirements-traceability.md) | each course requirement → where it is in the code |
| [docs/roadmap.md](docs/roadmap.md) | future work in detail |

## 🔭 Future work

Planned, **not built yet**. Problem, design, risks and size per item: [docs/roadmap.md](docs/roadmap.md).

- ⚖️ **Configurable rules per company** (price limits, 100,000 TL limit, 14-day bank hold, 7-day duplicate window), changed with **four-eyes** (one manager proposes, another approves) and fully audited.
- 👤 **Per-user notifications:** everyone links their own Telegram and picks Telegram, email or both. Approval alerts go only to managers.
- 🧾 **Digest:** one action that raises several alerts (for example a bank change that holds 5 invoices) sends one combined message.
- ☁️ **Hosted (SaaS) version:** one shared bot with a "Connect Telegram" button, email from our own domain, encrypted secrets, separated company data, KVKK / GDPR.
- 🔧 **Small items:** a QR code for the connect link, a Disconnect button, "Open invoice" buttons in Telegram.

## 🚧 Known limitations

- One currency (TL). Payments are **recorded**, not sent: there is no bank connection.
- Telegram and email need your own bot and email account (set them up on the **Settings** page). Without them, alerts are saved as `NOT_CONFIGURED` and the Alerts page shows the text that would have been sent.
- An unused Telegram connect link is lost if the app restarts (the code is kept in memory). Just click **Connect** again. A value set as a real system environment variable wins over `.env` at the next start.
- The 14-day hold ends by date. The web app re-checks changed invoices when it starts. In the CLI, run `python main.py invoice recheck` (or `invoice match`) after the hold ends.
- SQLite fits one office. Many users writing at the same time would need PostgreSQL.

## 🛠️ Troubleshooting

| Problem | Fix |
|---------|-----|
| `start.bat` says Python was not found | install Python from python.org and tick "Add python.exe to PATH" |
| `Please log in first` | `python main.py login --username <your username>` |
| Forgot your password | ask a manager: **Users → Reset password** |
| `Your account is not active` | a manager must approve it on the **Users** page |
| `Too many wrong passwords. Account locked until ...` | wait 15 minutes |
| `Database ... is not set up yet` | `python main.py init-db --seed` |
| `Database already has data` | `init-db` alone upgrades safely; `init-db --reset --seed` starts from zero (deletes everything) |
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `No such file: requirements.txt` | you are in the wrong folder: `cd` into the folder that has `main.py` |
| The page says "Web UI not built" | `app/web/static` is missing. Run `cd frontend`, `npm install`, `npm run build` |
| "Security token missing or wrong" | reload the page (the token changes when you log in) |
| Telegram status `FAILED` | **Settings → Send test message** shows the reason. Wrong token: paste it again from @BotFather. Bot removed from the group: **Connect another chat** |
| Gmail test says "refused the login" | use an App Password (16 letters), not your normal password; 2-Step Verification must be on |
| "This bot has a webhook set" | another program uses this bot. Make a new bot with @BotFather |
| The bank-change demo (INV-3295) stops holding | the seed sets the change to 6 days ago. Re-seed within a week of the demo |

---

## 👥 Team and contributions

Every member owns files in every part of the project (Python backend, web UI, tests and docs). The details, file by file, are in each person's contribution file. One member pushed the whole project to GitHub at once, so the commit history does not show who wrote what. The contribution files are that record.

| Name | Student ID | GitHub | Main parts | 📄 Contribution |
|------|-----------|--------|------------|-----------------|
| Rosha Vafaee Shahi | 2309116505 | [roshavafaei](https://github.com/roshavafaei) | Money model, DB connection & transactions, MatchEngine, alert service, notification base class, web API, React app shell & styles, README | [Rosha's file](contributions/ROSHA_VAFAEE_SHAHI_2309116505_roshavafaei.md) |
| Seyedfarnam Niroomand | 2509015231 | [Farnam-N](https://github.com/Farnam-N) | The 6 business rules, documents model, migrations, Telegram, Settings service, serializers, Dashboard & invoice pages | [Farnam's file](contributions/SEYEDFARNAM_NIROOMAND_2509015231_Farnam-N.md) |
| Mohamed A Khalifa Omar | 2509115214 | [mohamedelmismary](https://github.com/mohamedelmismary) | Validators & errors, database schema, login & roles, email channel, argparse CLI, Login / Users / Account / Settings pages | [Mohamed's file](contributions/MOHAMED_A_KHALIFA_OMAR_2509115214_mohamedelmismary.md) |
| Borna Anlar | 2509115360 | [borna111184-creator](https://github.com/borna111184-creator) | Setup & start scripts, config, PayGuardService, repositories, seed data, Flask app, invoice / order / supplier / alert pages | [Borna's file](contributions/BORNA_ANLAR_2509115360_borna111184-creator.md) |
