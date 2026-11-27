"""Sends alerts with the Telegram Bot API (https://core.telegram.org/bots/api)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from app.exceptions import NotificationError
from app.notifications.base import AlertMessage, NotificationChannel


class TelegramError(NotificationError):
    """A Telegram call failed. The text is safe to show: it never contains the bot token."""


class TelegramBotApi:
    """The few Bot API methods we use: getMe, getUpdates, getChat and sendMessage."""

    API_URL = "https://api.telegram.org/bot{token}/{method}"

    def __init__(self, bot_token: str, timeout: float = 3.0):
        self._token = bot_token      # kept private: never printed or logged
        self._timeout = timeout

    def call(self, method: str, **params) -> dict | list:
        data = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}).encode()
        req = urllib.request.Request(self.API_URL.format(token=self._token, method=method), data=data, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:  # noqa: S310 (fixed https URL)
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 404):
                raise TelegramError("Telegram says this bot token is wrong. Copy it again from @BotFather.") from None
            if exc.code == 409:
                raise TelegramError("This bot has a webhook set, so it cannot read messages here. "
                                    "Remove the webhook (deleteWebhook) or use another bot.") from None
            try:
                text = json.loads(exc.read().decode("utf-8")).get("description", "")
            except Exception:  # noqa: BLE001 (any unreadable body)
                text = ""
            raise TelegramError(self._safe(f"Telegram refused the request ({exc.code}): {text}".strip())) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise TelegramError("Cannot reach Telegram. Check the internet connection and try again.") from None
        if not body.get("ok"):
            raise TelegramError(self._safe(body.get("description", "Telegram refused the request.")))
        return body["result"]

    def _safe(self, text: str) -> str:
        return text.replace(self._token, "***") if self._token else text

    def get_me(self) -> dict:
        return self.call("getMe")

    def get_updates(self, offset: int | None = None) -> list[dict]:
        return self.call("getUpdates", offset=offset, timeout=0)

    def get_chat(self, chat_id: str) -> dict:
        return self.call("getChat", chat_id=chat_id)

    def send_text(self, chat_id: str, text: str) -> dict:
        return self.call("sendMessage", chat_id=chat_id, text=text)


class TelegramChannel(NotificationChannel):
    name = "telegram"

    def __init__(self, bot_token: str, chat_id: str, timeout: float = 3.0):
        self._token = bot_token      # kept private: never printed or logged
        self._chat_id = chat_id
        self._timeout = timeout
        self._api = TelegramBotApi(bot_token, timeout)

    def is_configured(self) -> bool:
        return bool(self._token and self._chat_id)

    def _send(self, message: AlertMessage) -> str:
        icon = "⛔" if message.level == "HOLD" else "⚠️"
        result = self._api.send_text(self._chat_id, f"{icon} {message.as_text()}")
        return f"Telegram message id {result['message_id']}"
