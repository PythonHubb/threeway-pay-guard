"""Notification channels. One abstract class, one subclass per real channel."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class AlertMessage:
    """What we tell the person: what happened, which invoice, why it matters, what to do next."""

    title: str
    invoice_number: str
    supplier_name: str
    reason: str
    next_step: str
    level: str  # HOLD or ASK_MANAGER

    def as_text(self) -> str:
        return (f"{self.title}\n"
                f"Invoice: {self.invoice_number} ({self.supplier_name})\n"
                f"Why: {self.reason}\n"
                f"Next step: {self.next_step}")


@dataclass(frozen=True)
class DeliveryResult:
    channel: str
    status: str  # SENT, FAILED or NOT_CONFIGURED
    detail: str = ""

    @property
    def delivered(self) -> bool:
        return self.status == "SENT"


class NotificationChannel(ABC):
    """Every channel can say if it is set up, and can send an alert.

    Callers only use `deliver()`. They never need to know HOW Telegram or email works.
    """

    name: str = "channel"

    @abstractmethod
    def is_configured(self) -> bool:
        """True when all needed settings (token, address, ...) are present."""

    @abstractmethod
    def _send(self, message: AlertMessage) -> str:
        """Really send the message. Return a short detail text. Raise an exception on failure."""

    def deliver(self, message: AlertMessage) -> DeliveryResult:
        """Template method: same steps for every channel, only `_send` differs."""
        if not self.is_configured():
            return DeliveryResult(self.name, "NOT_CONFIGURED", "Settings missing in .env; nothing was sent.")
        try:
            detail = self._send(message)
            return DeliveryResult(self.name, "SENT", detail)
        except Exception as exc:  # network errors, bad credentials, timeouts...
            return DeliveryResult(self.name, "FAILED", f"{type(exc).__name__}: {exc}")
