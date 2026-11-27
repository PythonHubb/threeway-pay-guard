from __future__ import annotations

from pathlib import Path

from app.config import Settings, get_settings
from app.database.connection import Database
from app.exceptions import PayGuardError
from app.models.user import SYSTEM_USER
from app.services.auth_service import AuthService
from app.services.notification_settings import NotificationSettingsService
from app.services.payguard import MatchOutcome, PayGuardService, ReceiptOutcome


def open_service(db_path: str | Path | None = None, settings: Settings | None = None, **kwargs) -> PayGuardService:
    """Open the database (upgrading an old one safely) and build the service. Shared by the CLI and the web app."""
    settings = settings or get_settings(db_path)
    db = Database(settings.db_path)
    if not db.has_schema():
        raise PayGuardError(f"Database {settings.db_path} is not set up yet. Run: python main.py init-db --seed")
    upgraded = db.init_schema()
    service = PayGuardService(db, settings, **kwargs)
    # After an upgrade (now or by an earlier `init-db`), old data is kept; duplicates are flagged and
    # invoices waiting in RECHECK are checked with the new rules. Safe to repeat: alerts are de-duplicated.
    if upgraded or service.invoices.list("RECHECK"):
        quiet = PayGuardService(db, settings, channels=[], today=service.today)
        quiet.review_existing_data(SYSTEM_USER)
    return service


__all__ = ["AuthService", "MatchOutcome", "NotificationSettingsService", "PayGuardService", "ReceiptOutcome", "open_service"]
