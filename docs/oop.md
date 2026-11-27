# OOP design

## UML class diagram

```mermaid
classDiagram
    class Money {
        <<frozen dataclass>>
        +int kurus
        +parse(text) Money$
        +times(qty) Money
        +percent_above(ref) Decimal
    }
    class Supplier {
        +code, name, iban
        +bank_changed_on
        +shared_iban_reason
        +bank_changed_within(days, today) bool
        +bank_hold_days_left(days, today) int
        +normalize_name(name)$ str
    }
    class User {
        <<frozen dataclass>>
        +username, display_name
        +role: Role
        +can(permission) bool
        +require(permission)
        +is_manager
    }
    class Role {
        <<enum>>
        STAFF
        MANAGER
        +permissions: frozenset
    }
    User --> Role
    class DocumentLine {
        +item_code
        +quantity
    }
    class PricedLine {
        +unit_price: Money
        +amount: Money
    }
    DocumentLine <|-- PricedLine

    class Document {
        <<abstract>>
        +kind: str
        +number, doc_date
        -_lines: list
        +lines: tuple
        +line_for(item)
        +quantity_of(item)
        +summary()* str
    }
    class PricedDocument {
        +total: Money
    }
    class PurchaseOrder {
        +supplier_code
        +price_of(item)
    }
    class GoodsReceipt {
        +po_number
    }
    class Invoice {
        -_status: InvoiceStatus
        +status
        +apply_decision(d)
        +require_recheck()
        +mark_rejected()
        +reopen()
        +mark_paid()
        +change_price(item, money) Money
        +normalize_number(text)$ str
    }
    Document <|-- PricedDocument
    Document <|-- GoodsReceipt
    PricedDocument <|-- PurchaseOrder
    PricedDocument <|-- Invoice
    Document o-- DocumentLine

    class MatchCheck {
        <<abstract>>
        +name
        +run(ctx)* CheckResult
    }
    MatchCheck <|-- QuantityCheck
    MatchCheck <|-- PriceToleranceCheck
    MatchCheck <|-- DuplicateCheck
    MatchCheck <|-- BankChangeCheck
    MatchCheck <|-- SharedBankAccountCheck
    MatchCheck <|-- LargePaymentCheck
    class MatchEngine {
        -_checks: list~MatchCheck~
        +evaluate(ctx) MatchResult
    }
    MatchEngine o-- MatchCheck
    class MatchContext {
        invoice
        purchase_order
        receipts
        supplier
        other_invoices
        po_invoices
        suppliers_with_same_iban
        today
        +already_billed(item) int
    }

    class NotificationChannel {
        <<abstract>>
        +is_configured()* bool
        #_send(msg)* str
        +deliver(msg) DeliveryResult
    }
    NotificationChannel <|-- TelegramChannel
    NotificationChannel <|-- EmailChannel
    class TelegramBotApi {
        -_token
        +get_me() dict
        +get_updates(offset) list
        +get_chat(chat_id) dict
        +send_text(chat_id, text) dict
    }
    TelegramChannel *-- TelegramBotApi
    class LiveSettings {
        +current Settings
        +update(**changes) Settings
    }
    class NotificationSettingsService {
        +status(user) dict
        +telegram_details(user) dict
        +save_telegram_token(user, token)
        +start_connect(user) dict
        +poll_connect(user, code) dict
        +save_email(user, ...) dict
        +send_telegram_test(user) / send_email_test(user)
    }
    NotificationSettingsService o-- LiveSettings
    NotificationSettingsService ..> TelegramBotApi
    NotificationSettingsService ..> NotificationChannel : test message

    class PayGuardService {
        +match_invoice(user, number) MatchOutcome
        +add_receipt(user, ...) ReceiptOutcome
        +change_invoice_price(user, ..., reason)
        +change_supplier_bank(user, ..., reason)
        +approve() reject() reopen() pay()
        +revalidate(user, invoices, why)
    }
    class AlertService {
        +raise_alert(data) NewAlert
        +resolve_others(prefix, keep)
        +notify(new_alerts)
    }
    class AuthService {
        +authenticate(username, password) User
        +create_user(actor, ...) User
        +start_cli_session(user) str
    }
    PayGuardService *-- MatchEngine
    PayGuardService *-- InvoiceRepository
    PayGuardService *-- AlertService
    AlertService o-- NotificationChannel
    PayGuardService ..> User : checks permission
```

## The four pillars, and why each is there

### Encapsulation
- **`Invoice._status`** is private. The public `status` is a read-only `@property`. Status changes only through `apply_decision()`, `require_recheck()`, `mark_rejected()`, `reopen()` and `mark_paid()`, which check the allowed steps in `_ALLOWED` (built once by `_build_transitions()`). PAID is final; REJECTED can only go back to RECEIVED through `reopen()`. **Why:** a held invoice must never become PAID by mistake. `inv.status = PAID` raises `AttributeError`.
- **`Document._lines`** is a private list. Outside code gets a `tuple` (read-only). Each object gets its own list in `__init__`. That avoids the shared class-attribute list bug from Week 10.
- **`Money`** is a frozen dataclass: immutable, so it is safe to share.
- `User.require(permission)` hides the role table: the service only says *what* it needs (`APPROVE_INVOICES`), never *which roles* have it.
- Passwords live only as hashes inside `AuthService`/`UserRepository`; a `User` object never carries a password.
- Channel tokens/passwords are private attributes (`_token`, `_password`) and never printed.

### Inheritance
- `Document` → `PricedDocument` → `PurchaseOrder`, `Invoice`. `Document` → `GoodsReceipt`. **Why:** all three share a number, a date, lines, `line_for()` and `quantity_of()`. Only orders and invoices have prices, so `total` lives in `PricedDocument`, not in `Document`.
- `DocumentLine` → `PricedLine` (receipt lines have no price).
- Every repository inherits `Repository` (shared connection handling).
- Subclasses call `super().__init__(...)`.

### Polymorphism
- `MatchEngine.evaluate()` does `check.run(ctx)` for 6 different classes. Each class answers in its own way. **Why:** when we added the 6th rule (`SharedBankAccountCheck`) in version 2, the engine did not change at all (open/closed principle).
- `PayGuardService` calls `channel.deliver(message)` for Telegram and email the same way. The Settings page's two **Send test** buttons and `notify-test` use the very same `deliver()` with one shared `TEST_MESSAGE`.
- `summary()` is overridden by each document type. The `kind` class attribute is overridden too.

### Abstraction
- `MatchCheck`, `NotificationChannel` and `Document` are `ABC`s with `@abstractmethod`. You cannot create `MatchCheck()` directly.
- `NotificationChannel.deliver()` is a **template method**: the same steps for every channel (is it configured? → `_send()` → SENT/FAILED). It hides the details of HTTP and SMTP.
- Repositories hide SQL. The service asks for an `Invoice`, not for rows.
- `TelegramBotApi` hides HTTP: callers say `api.get_me()`, not "POST to this URL and parse JSON". It turns every failure into one `TelegramError` with a sentence a user can act on (wrong token / cannot reach Telegram / webhook set), and removes the token from any error text.

### Notification settings (version 3)
- **`TelegramBotApi`** (encapsulation + abstraction): the token is private (`_token`) and never printed; only four Bot API methods are offered. `TelegramChannel` now **has** a `TelegramBotApi` (composition) instead of building its own HTTP request, so there is one HTTP code path.
- **`NotificationSettingsService`** (one class, one job): everything the Settings page can do, each method starting with `user.require(Permission.MANAGE_SETTINGS)`, just like `PayGuardService`. It never returns a secret, only "set / not set".
- **`LiveSettings`** (encapsulation of change): `Settings` stays a frozen dataclass. `LiveSettings` holds the current one and swaps it with `dataclasses.replace()`, so a saved token is used by the next request without a restart, and nothing else can change settings behind its back.

## Other concepts used

| Concept | Where |
|---------|-------|
| `__init__`, `self`, instance attributes | every class |
| Class attributes | `Document.kind`, `MatchCheck.name` / `code`, `Invoice._ALLOWED` |
| `super()` | all document subclasses |
| Composition | `MatchEngine` has checks. `PayGuardService` has repositories, an engine and channels. `Document` has lines |
| Dataclasses | `Settings` (frozen; swapped by `LiveSettings`), `Money`, `Supplier`, `User`, lines, `CheckResult`, `MatchContext`, `AlertMessage`, `AlertData`, `MatchOutcome` |
| Static methods | `Supplier.normalize_name`, `Invoice.normalize_number` |
| Enums | `InvoiceStatus` (7 states, `is_open`), `Decision`, `Role`, `Permission` |
| Dunder methods | `Money.__add__`, `__sub__`, `__str__`. `order=True` gives `<` and `>` |
| Mutable vs immutable | `Money`/lines frozen. `Invoice` status mutable only through methods |
| list / dict / set / tuple | lines list → tuple view. `_ALLOWED` dict of sets. Duplicate-item check uses a `set` |
| Type hints | everywhere |
