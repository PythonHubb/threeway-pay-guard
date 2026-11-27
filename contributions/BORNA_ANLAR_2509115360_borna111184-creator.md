# Borna Anlar

- **Student ID:** 2509115360
- **GitHub:** [borna111184-creator](https://github.com/borna111184-creator)

## My files

| Layer | File(s) | What it does |
|---|---|---|
| Setup | `app/__init__.py`, `app/config.py`, `requirements.txt`, `.gitignore`, `start.bat`, `start.command` | settings from .env, project files, double-click start |
| Models | `app/models/user.py` | User, Role (Staff/Manager), Permission |
| Repositories | `app/repositories/base.py` | shared repository code |
| Repositories | `app/repositories/invoice_repository.py`, `app/repositories/user_repository.py`, `app/repositories/__init__.py` | invoices, check history, users, sessions ↔ database |
| Service | `app/services/payguard.py`, `app/services/__init__.py` | the main actions (match, approve, pay…) |
| Service | `app/database/seed.py` | demo data + 2 demo users |
| Web API | `app/web/__init__.py` | Flask app, login check, CSRF, errors |
| Tests | `tests/__init__.py`, `tests/conftest.py`, `tests/test_services.py` | shared fixtures, 51 business-rule tests |
| Docs | `docs/testing.md`, `docs/requirements-traceability.md`, `docs/manual-testing.md` |  |

## What I did

<!-- Fill this in yourself before the deadline. Write only what you really did, in your own words.
     Example: "Wrote the PriceToleranceCheck rule and its boundary tests (2% / 5%)."
     My commits: https://github.com/PythonHubb/threeway-pay-guard/commits?author=borna111184-creator -->

- 

## What I can explain in the presentation

<!-- e.g. "How the price rule decides PAY / ASK MANAGER / HOLD" -->

- 
