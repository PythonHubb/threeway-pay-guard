# Architecture

A layered **modular monolith**: one Python app, clear layers, no microservices.

```mermaid
flowchart TD
    UI["React web UI<br/>(frontend/ → app/web/static)"] -- "HTTP JSON + session cookie + CSRF token" --> API["Flask API<br/>app/web/api.py<br/>login required on every route"]
    CLI["argparse CLI<br/>app/cli/main.py<br/>login session token"] --> SVC
    API --> SVC["PayGuardService · AuthService · AlertService<br/>NotificationSettingsService<br/>app/services<br/>role check + transactions"]
    SVC --> RULES["MatchEngine + 6 MatchCheck rules<br/>app/rules"]
    RULES --> MODELS["Domain models<br/>Money, Document, Invoice, User/Role…<br/>app/models"]
    SVC --> REPO["Repositories (all SQL)<br/>app/repositories"]
    REPO --> DB[("SQLite v2<br/>data/threeway.db")]
    SVC --> NOTIF["NotificationChannel<br/>Telegram · Email"]
    NOTIF --> EXT["Telegram Bot API / SMTP server"]
    SVC --> ENV[".env on this computer<br/>save_env + LiveSettings"]
```

## Who does what

| Layer | Folder | Job | Knows about |
|-------|--------|-----|-------------|
| Presentation | `frontend/`, `app/cli/` | read user input, show results, hide buttons the user can't use | the service only |
| Web routing | `app/web/` | login session, CSRF, JSON in/out, error → HTTP code (401/403/404/409/400) | the service only |
| Application services | `app/services/` | one method per user action; **checks the user's permission**; transactions; automatic re-checks; alerts; audit | repositories, rules, channels |
| Business rules | `app/rules/` | decide PAY / ASK MANAGER / HOLD and the money at risk | models only |
| Domain models | `app/models/` | data + behaviour (state machine, money maths, roles) | nothing else |
| Repositories | `app/repositories/` | SQL, rows ↔ objects | database |
| Notifications | `app/notifications/` | deliver an alert, report SENT / FAILED / NOT_CONFIGURED | external APIs |

The rules never touch SQL, the CLI never touches SQL, and the web routes contain no business logic. **Security rules live in the service**, so they hold for the CLI, the web UI and any hand-made API request.

## The core action: `match_invoice`

```mermaid
sequenceDiagram
    actor User
    participant UI as CLI / Web
    participant S as PayGuardService
    participant R as Repositories
    participant E as MatchEngine
    participant N as Telegram / Email
    User->>UI: run check on INV-3301
    UI->>S: match_invoice(user, "INV-3301")
    S->>S: user.require(RUN_CHECKS)
    S->>R: load invoice, PO, receipts, supplier, earlier invoices of the PO, suppliers with same IBAN
    S->>E: evaluate(context)
    E-->>S: 6 CheckResults → worst decision
    S->>R: valid manager approval? same data fingerprint?
    Note over S,R: ONE transaction: status + match result + audit + alerts (open / update / resolve)
    S->>R: save
    S->>N: deliver() only for NEW alerts (after commit)
    N-->>S: SENT / FAILED / NOT_CONFIGURED (row first saved as PENDING)
    S-->>UI: MatchOutcome
```

## Automatic re-validation

Every change that can affect a decision marks the open invoices it touches as **RECHECK** (in the same transaction) and then re-checks them:

| Change | Invoices re-checked |
|--------|---------------------|
| price correction | that invoice |
| new goods receipt | open invoices of that PO |
| PO amendment (manager) | open invoices of that PO |
| bank account change | every unpaid invoice of that supplier |
| manager approval / reopen | that invoice |
| start of the web app / `invoice recheck` | invoices whose decision would now differ (e.g. a 14-day hold ended) |

If a re-check fails, the invoice **stays RECHECK**, and RECHECK can't be paid.

## Payment

`pay()` opens a `BEGIN IMMEDIATE` transaction (write lock), loads the invoice, refuses anything not READY_TO_PAY, **runs the rules again**, and only then writes `PAID` + a `payments` row + an audit entry. A second request waits for the lock and then sees PAID. If the data changed, the payment is refused and the new decision is saved.

## Web request

`Browser → GET /api/me (401 → login page) → GET /api/csrf → POST /api/login (new session, new CSRF token) → POST /api/invoices/INV-3301/match with X-CSRF-Token → Flask opens a new DB connection for this request and loads g.user → PayGuardService.match_invoice(g.user, …) → JSON → React shows the decision panel`.

## Notification settings (Settings page)

```mermaid
sequenceDiagram
    actor M as Manager
    participant P as Settings page
    participant S as NotificationSettingsService
    participant T as Telegram Bot API
    participant E as .env + LiveSettings
    M->>P: paste bot token
    P->>S: POST /telegram/token
    S->>T: getMe (3 s timeout)
    T-->>S: @username
    S->>E: save token, clear old chat id
    M->>P: Connect
    P->>S: POST /telegram/connect
    S-->>P: one-time code + t.me links (10 min)
    M->>T: presses Start in Telegram ("/start <code>")
    loop every 2 s until found or expired
        P->>S: POST /telegram/poll
        S->>T: getUpdates
    end
    S->>T: sendMessage (welcome) + getUpdates(offset) to mark read
    S->>E: save chat id
    Note over S,E: the next request builds its channels from LiveSettings: no restart
```

- **Two status requests:** `GET /settings/notifications` only reads saved values (instant, works offline). `GET …/telegram/details` asks Telegram for the bot name and chat title, and shows "Cannot reach Telegram" instead of blocking the page.
- **Secrets are write-only:** saved into `.env`, never sent back. The audit log records `NOTIFICATION_SETTINGS_CHANGED` with the setting's name only.
- **Connect codes** live in a dict owned by the Flask app (shared by all requests, lost on restart: fine for a 10-minute code).
- Details: [features.md](features.md).

## Technology choices

| Choice | Why |
|--------|-----|
| Python 3.10+ standard library first | easy to install and explain. Only Flask is extra (werkzeug comes with it and hashes passwords). |
| SQLite | one office computer, a few hundred invoices/month, needs ACID transactions, zero setup |
| argparse | built-in, gives `--help`, validation and exit code 2 for wrong arguments |
| Flask | small, easy to explain, serves both the API and the React build |
| React + Vite | bonus requirement. The build is committed, so running it needs no Node.js |
| `urllib` + `smtplib` | Telegram and email without extra packages |
