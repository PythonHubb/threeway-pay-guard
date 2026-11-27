# Seyedfarnam Niroomand

- **Student ID:** 2509015231
- **GitHub:** [Farnam-N](https://github.com/Farnam-N)

## My files

| Layer | File(s) | What it does |
|---|---|---|
| Models | `app/models/documents.py`, `app/models/__init__.py` | Document → PurchaseOrder / GoodsReceipt / Invoice, 7 invoice states, name normalisation |
| Database | `app/database/migrations.py` | upgrades an old database without losing data |
| Rules | `app/rules/checks.py` | the 6 business rules |
| Repositories | `app/repositories/alert_repository.py`, `app/repositories/audit_repository.py` | alerts + delivery status, audit log ↔ database |
| Notifications | `app/notifications/telegram.py` | sends Telegram messages |
| Web API | `app/web/serializers.py`, `run_web.py` | objects → JSON, starts the server |
| Tests | `tests/test_models.py`, `tests/test_migration.py`, `tests/fixtures/schema_v1.sql` | model tests, v1 → v2 upgrade test |
| Docs | `docs/oop.md` |  |

## What I did

<!-- Fill this in yourself before the deadline. Write only what you really did, in your own words.
     Example: "Wrote the PriceToleranceCheck rule and its boundary tests (2% / 5%)."
     My commits: https://github.com/PythonHubb/threeway-pay-guard/commits?author=Farnam-N -->

- 

## What I can explain in the presentation

<!-- e.g. "How the price rule decides PAY / ASK MANAGER / HOLD" -->

- 
