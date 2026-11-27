# Rosha Vafaee Shahi

- **Student ID:** 2309116505
- **GitHub:** [roshavafaei](https://github.com/roshavafaei)

## My files

| Layer | File(s) | What it does |
|---|---|---|
| Models | `app/models/money.py` | Money class (exact TL amounts) |
| Database | `app/database/connection.py`, `app/database/__init__.py` | opens SQLite, transactions, BEGIN IMMEDIATE |
| Rules | `app/rules/engine.py` | runs all rules, picks the decision |
| Repositories | `app/repositories/supplier_repository.py` | suppliers ↔ database |
| Notifications | `app/notifications/base.py` | abstract channel + AlertMessage |
| Notifications | `app/notifications/__init__.py` | creates both channels |
| Service | `app/services/alert_service.py` | open / update / resolve alerts, send new ones |
| CLI | `app/cli/output.py` | prints tables and coloured labels |
| Web API | `app/web/api.py` | API routes used by React |
| Frontend | `frontend/ (without node_modules)`, `app/web/static/` | React pages + built files |
| Tests | `tests/test_web.py` | web API tests (401/403/CSRF) |
| Docs | `docs/architecture.md`, `docs/bug-fix-report.md`, `README.md` |  |

## What I did

<!-- Fill this in yourself before the deadline. Write only what you really did, in your own words.
     Example: "Wrote the PriceToleranceCheck rule and its boundary tests (2% / 5%)."
     My commits: https://github.com/PythonHubb/threeway-pay-guard/commits?author=roshavafaei -->

- 

## What I can explain in the presentation

<!-- e.g. "How the price rule decides PAY / ASK MANAGER / HOLD" -->

- 
