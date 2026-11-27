"""Sends alerts by email over SMTP with STARTTLS (works with Gmail + an App Password)."""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

from app.notifications.base import AlertMessage, NotificationChannel


class EmailChannel(NotificationChannel):
    name = "email"

    def __init__(self, host: str, port: int, user: str, password: str, to_address: str, timeout: float = 3.0):
        self._host, self._port = host, port
        self._user, self._password = user, password  # private: never shown
        self._to = to_address
        self._timeout = timeout

    def is_configured(self) -> bool:
        return all([self._host, self._user, self._password, self._to])

    def _send(self, message: AlertMessage) -> str:
        mail = EmailMessage()
        mail["Subject"] = f"[ThreeWay Pay Guard] {message.title}"
        mail["From"] = self._user
        mail["To"] = self._to
        mail.set_content(message.as_text())
        with smtplib.SMTP(self._host, self._port, timeout=self._timeout) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(self._user, self._password)
            smtp.send_message(mail)
        return f"Email accepted by {self._host} for {self._to}"
