"""Shared test setup: every test gets its own temporary database (never the real one).
No real Telegram/email message is ever sent: tests use FakeChannel."""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Settings  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.database.seed import demo_iban  # noqa: E402
from app.models import DocumentLine, Money, PricedLine  # noqa: E402
from app.models.user import Role  # noqa: E402
from app.notifications import AlertMessage, NotificationChannel  # noqa: E402
from app.services import AuthService, PayGuardService  # noqa: E402

TODAY = date(2026, 12, 1)
PASSWORD = "Test-pass-123"   # test-only password, never used outside the temporary test database


class FakeChannel(NotificationChannel):
    """Test double: records messages instead of sending them."""

    name = "fake"

    def __init__(self, fail: bool = False):
        self.sent: list[AlertMessage] = []
        self.fail = fail

    def is_configured(self) -> bool:
        return True

    def _send(self, message: AlertMessage) -> str:
        if self.fail:
            raise ConnectionError("network down")
        self.sent.append(message)
        return "recorded"


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch):
    """Tests never read the real .env or shell settings, so they can never send a real message."""
    monkeypatch.setattr("app.config.load_dotenv", lambda *a, **k: None)
    for var in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
                "ALERT_EMAIL_TO", "FLASK_SECRET_KEY", "TWPG_DB"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def db_path(tmp_path) -> Path:
    path = tmp_path / "test.db"
    db = Database(path)
    db.init_schema()
    db.close()
    return path


@pytest.fixture
def settings(db_path) -> Settings:
    return Settings(db_path=db_path)


@pytest.fixture
def channel() -> FakeChannel:
    return FakeChannel()


class Clock:
    """A date the test can move forward (for the 14-day hold)."""

    def __init__(self, today: date):
        self.today = today

    def __call__(self) -> date:
        return self.today

    def advance(self, days: int) -> None:
        self.today += timedelta(days=days)


@pytest.fixture
def clock() -> Clock:
    return Clock(TODAY)


@pytest.fixture
def svc(settings, channel, clock) -> PayGuardService:
    service = PayGuardService(Database(settings.db_path), settings, channels=[channel], today=clock)
    yield service
    service.db.close()


@pytest.fixture
def auth(svc) -> AuthService:
    return AuthService(svc.db)


@pytest.fixture
def manager(auth):
    return auth.create_user(None, "manager", "Ayşe Demir", Role.MANAGER, PASSWORD)


@pytest.fixture
def staff(auth, manager):
    return auth.create_user(manager, "staff", "Can Yılmaz", Role.STAFF, PASSWORD)


def line(item: str, qty: int, price: str) -> PricedLine:
    return PricedLine(item, qty, Money.parse(price))


def gr(item: str, qty: int) -> DocumentLine:
    return DocumentLine(item, qty)


@pytest.fixture
def box_order(svc, staff):
    """100 boxes ordered at 50.00 TL and all 100 received (the demo scenario)."""
    svc.add_supplier(staff, "Anadolu Packaging", "a@example.com", demo_iban(1))
    svc.create_purchase_order(staff, "S-1", [line("BOX-A", 100, "50.00")], "PO-118", date(2026, 11, 20))
    svc.add_receipt(staff, "PO-118", [gr("BOX-A", 100)], "GR-601", date(2026, 11, 25))
    return svc


@pytest.fixture
def ready_invoice(box_order, staff):
    """A correct invoice that passed every check (READY_TO_PAY)."""
    box_order.add_invoice(staff, "PO-118", "AP-1", [line("BOX-A", 100, "50.00")], "INV-1", date(2026, 11, 26))
    box_order.match_invoice(staff, "INV-1")
    return box_order
