"""Alert life cycle (open -> updated -> resolved) and external notification delivery."""
from __future__ import annotations

from dataclasses import dataclass

from app.database.connection import Database
from app.models import Money
from app.notifications import AlertMessage, DeliveryResult, NotificationChannel
from app.repositories import AlertData, AlertRepository


@dataclass
class NewAlert:
    """An alert that was just created (not an update of an open one), so it should be sent out."""

    alert_id: int
    message: AlertMessage


class AlertService:
    """Keeps exactly ONE open alert per risk, and sends external messages only for NEW alerts.

    Running the same check ten times updates the open alert ten times but sends one message.
    When the risk disappears the alert is resolved; if it comes back later, a new alert is sent.
    """

    def __init__(self, db: Database, channels: list[NotificationChannel]):
        self.db = db
        self.repo = AlertRepository(db)
        self.channels = channels

    def raise_alert(self, data: AlertData, subject: str, supplier_name: str) -> NewAlert | None:
        """Call inside the caller's transaction. Returns a NewAlert only when the alert is new."""
        alert_id, is_new = self.repo.raise_or_update(data)
        if not is_new:
            return None
        return NewAlert(alert_id, _message(data.title, subject, supplier_name, data.message, data.impact_kurus,
                                           data.next_step, data.level))

    @staticmethod
    def message_for(row: dict) -> AlertMessage:
        """The message a saved alert sends (used for the preview when a channel is not set up)."""
        subject = row.get("invoice_number") or row.get("po_number") or row.get("supplier_code") or ""
        return _message(row["title"], subject, row.get("supplier_name") or "", row["message"],
                        row.get("impact_kurus") or 0, row["next_step"], row["level"])

    def resolve_others(self, prefix: str, keep: set[str], resolution: str) -> int:
        """Resolve every open alert under `prefix` whose risk is no longer present."""
        n = 0
        for key in self.repo.open_keys(prefix):
            if key not in keep and self.repo.resolve(key, resolution):
                n += 1
        return n

    def notify(self, new_alerts: list[NewAlert]) -> dict[int, list[DeliveryResult]]:
        """Send each new alert on every channel, OUTSIDE the business transaction.

        Each delivery is saved as PENDING first, then updated to SENT / FAILED / NOT_CONFIGURED.
        A failed message never changes or rolls back the invoice decision.
        """
        out: dict[int, list[DeliveryResult]] = {}
        for item in new_alerts:
            results = []
            for channel in self.channels:  # polymorphism: same call for Telegram and email
                with self.db.transaction():
                    delivery_id = self.repo.add_delivery(item.alert_id, channel.name, "PENDING")
                result = channel.deliver(item.message)
                with self.db.transaction():
                    self.repo.update_delivery(delivery_id, result.status, result.detail)
                results.append(result)
            out[item.alert_id] = results
        return out


def _message(title: str, subject: str, supplier_name: str, message: str, impact_kurus: int,
             next_step: str, level: str) -> AlertMessage:
    impact = f" ({Money(impact_kurus)} at risk)" if impact_kurus else ""
    return AlertMessage(title, subject, supplier_name, message + impact, next_step, level)
