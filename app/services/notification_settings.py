"""In-app notification setup (manager only): Telegram bot + chat, and email over SMTP.

Settings are saved into .env on this machine and swapped into the running app at once (no restart).
Secrets are write-only: no method returns the bot token or the SMTP password, and the audit trail
only records WHICH settings changed, never their values.
"""
from __future__ import annotations

import re
import secrets
import time
from pathlib import Path
from typing import Callable

from app import validators as v
from app.config import ENV_PATH, LiveSettings, save_env
from app.database.connection import Database
from app.exceptions import ValidationError
from app.models.user import Permission, User
from app.notifications import AlertMessage, EmailChannel, TelegramBotApi, TelegramChannel, TelegramError
from app.repositories import AuditRepository

TEST_MESSAGE = AlertMessage("Test message", "TEST", "ThreeWay Pay Guard", "This is a settings test.",
                            "Nothing to do.", "ASK_MANAGER")
WELCOME = ("✅ ThreeWay Pay Guard is connected.\n"
           "Payment alerts (invoices on HOLD or waiting for a manager) will be sent to this chat.")
_TOKEN = re.compile(r"^\d{5,15}:[A-Za-z0-9_-]{30,50}$")
CODE_SECONDS = 10 * 60


class NotificationSettingsService:
    """One per request. `pending` (one-time connect codes) is shared by the whole app process."""

    def __init__(self, db: Database, live: LiveSettings, pending: dict[str, float],
                 env_path: Path = ENV_PATH, now: Callable[[], float] = time.time):
        self.audit = AuditRepository(db)
        self.db = db
        self.live = live
        self.pending = pending   # shortcut: codes live in memory, so a restart drops unused ones; fine for a 10-min code
        self.env_path = env_path
        self.now = now

    # ------------------------------------------------------------ status
    def status(self, actor: User) -> dict:
        """Saved status only, no network: the page opens at once, even offline."""
        actor.require(Permission.MANAGE_SETTINGS)
        s = self.live.current
        return {"telegram": {"token_set": bool(s.telegram_bot_token), "chat_set": bool(s.telegram_chat_id)},
                "email": {"host": s.smtp_host, "port": s.smtp_port, "user": s.smtp_user, "to": s.alert_email_to,
                          "password_set": bool(s.smtp_password),
                          "configured": all([s.smtp_host, s.smtp_user, s.smtp_password, s.alert_email_to])}}

    def telegram_details(self, actor: User) -> dict:
        """Bot @username and chat title, asked from Telegram live. A network problem is shown, never raised."""
        actor.require(Permission.MANAGE_SETTINGS)
        s = self.live.current
        out = {"bot_username": None, "chat_title": None, "error": None}
        if not s.telegram_bot_token:
            return out
        api = TelegramBotApi(s.telegram_bot_token)
        try:
            out["bot_username"] = api.get_me().get("username")
            if s.telegram_chat_id:
                out["chat_title"] = _chat_title(api.get_chat(s.telegram_chat_id))
        except TelegramError as exc:
            out["error"] = str(exc)
        return out

    # ----------------------------------------------------------- telegram
    def save_telegram_token(self, actor: User, token: str) -> dict:
        actor.require(Permission.MANAGE_SETTINGS)
        token = (token or "").strip()
        if not _TOKEN.match(token):
            raise ValidationError("This does not look like a bot token. It looks like 123456789:AAE... "
                                  "(copy it from @BotFather).")
        me = TelegramBotApi(token).get_me()   # proves the token works before we save it
        had_chat = bool(self.live.current.telegram_chat_id)
        # A chat id belongs to the old bot, so a new token always needs "Connect" again.
        self._save({"TELEGRAM_BOT_TOKEN": token, "TELEGRAM_CHAT_ID": ""},
                   telegram_bot_token=token, telegram_chat_id="")
        self.pending.clear()
        self._audit(actor, "Telegram bot token" + (", Telegram chat cleared" if had_chat else ""),
                    f"bot @{me.get('username')}")
        return {"bot_username": me.get("username"), "chat_cleared": had_chat}

    def start_connect(self, actor: User) -> dict:
        actor.require(Permission.MANAGE_SETTINGS)
        token = self.live.current.telegram_bot_token
        if not token:
            raise ValidationError("Save a bot token first.")
        username = TelegramBotApi(token).get_me()["username"]
        now = self.now()
        for old in [c for c, exp in self.pending.items() if exp <= now]:
            self.pending.pop(old, None)
        code = secrets.token_hex(8)   # 16 characters; Telegram allows A-Z a-z 0-9 _ - in start links
        self.pending[code] = now + CODE_SECONDS
        return {"code": code, "expires_in": CODE_SECONDS, "bot_username": username,
                "link": f"https://t.me/{username}?start={code}",
                "group_link": f"https://t.me/{username}?startgroup={code}"}

    def poll_connect(self, actor: User, code: str) -> dict:
        """Look for "/start <code>" in the bot's new messages. Found: save that chat and say hello there."""
        actor.require(Permission.MANAGE_SETTINGS)
        code = str(code or "")
        expires = self.pending.get(code)
        if expires is None or expires <= self.now():
            self.pending.pop(code, None)
            raise ValidationError("This connect code has expired. Click Connect again.")
        token = self.live.current.telegram_bot_token
        api = TelegramBotApi(token)
        updates = api.get_updates()
        wanted = re.compile(r"^/start(@\w+)?\s+" + re.escape(code) + r"\s*$")
        for upd in updates:
            msg = upd.get("message") or upd.get("channel_post") or {}
            if wanted.match(msg.get("text") or ""):
                chat = msg["chat"]
                chat_id = str(chat["id"])
                api.send_text(chat_id, WELCOME)
                api.get_updates(offset=max(u["update_id"] for u in updates) + 1)  # mark them as read
                self._save({"TELEGRAM_CHAT_ID": chat_id}, telegram_chat_id=chat_id)
                self.pending.pop(code, None)
                title = _chat_title(chat)
                self._audit(actor, "Telegram chat", f"{chat.get('type', 'chat')} '{title}'")
                return {"connected": True, "chat_title": title, "chat_type": chat.get("type")}
        return {"connected": False}

    def send_telegram_test(self, actor: User) -> dict:
        actor.require(Permission.MANAGE_SETTINGS)
        s = self.live.current
        r = TelegramChannel(s.telegram_bot_token, s.telegram_chat_id).deliver(TEST_MESSAGE)
        return {"channel": r.channel, "status": r.status, "detail": r.detail}

    # -------------------------------------------------------------- email
    def save_email(self, actor: User, host: str, port, user: str, password: str, to: str) -> dict:
        actor.require(Permission.MANAGE_SETTINGS)
        host = v.text(host, "SMTP server", max_len=100)
        if not re.match(r"^[A-Za-z0-9.-]+$", host):
            raise ValidationError(f"SMTP server '{host}' is not valid, e.g. smtp.gmail.com.")
        port_no = v.positive_int(port, "Port")
        if port_no > 65535:
            raise ValidationError("Port must be between 1 and 65535 (Gmail: 587).")
        user = v.text(v.email(user), "Email account", max_len=120)
        to = v.text(v.email(to), "Send alerts to", max_len=120)
        password = (password or "").strip()
        if host.lower() == "smtp.gmail.com":
            password = "".join(password.split())   # Google shows App Passwords as "abcd efgh ijkl mnop"
        if "\n" in password or len(password) > 200:
            raise ValidationError("The password is not valid.")
        if not password and not self.live.current.smtp_password:
            raise ValidationError("Enter the password (for Gmail: an App Password).")
        values = {"SMTP_HOST": host, "SMTP_PORT": str(port_no), "SMTP_USER": user, "ALERT_EMAIL_TO": to}
        changes = {"smtp_host": host, "smtp_port": port_no, "smtp_user": user, "alert_email_to": to}
        if password:  # empty = keep the saved password
            values["SMTP_PASSWORD"] = password
            changes["smtp_password"] = password
        self._save(values, **changes)
        self._audit(actor, "Email settings" + (" incl. password" if password else ""), f"{user} -> {to} via {host}")
        return self.status(actor)["email"]

    def send_email_test(self, actor: User) -> dict:
        actor.require(Permission.MANAGE_SETTINGS)
        s = self.live.current
        r = EmailChannel(s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password, s.alert_email_to).deliver(TEST_MESSAGE)
        detail = r.detail
        if r.status == "FAILED":
            if detail.startswith("SMTPAuthenticationError"):
                detail = ("The mail server refused the login. For Gmail, use a 16-character App Password "
                          "(not your normal password) and make sure 2-Step Verification is on.")
            elif detail.startswith(("gaierror", "TimeoutError", "timeout", "ConnectionRefusedError", "OSError")):
                detail = f"Cannot reach {s.smtp_host}:{s.smtp_port}. Check the internet connection and the server name."
        return {"channel": r.channel, "status": r.status, "detail": detail}

    # ------------------------------------------------------------ helpers
    def _save(self, env_values: dict[str, str], **settings_changes) -> None:
        save_env(env_values, self.env_path)
        self.live.update(**settings_changes)

    def _audit(self, actor: User, what: str, note: str) -> None:
        with self.db.transaction():
            self.audit.add("settings", "notifications", "NOTIFICATION_SETTINGS_CHANGED", actor, new=what, reason=note)


def _chat_title(chat: dict) -> str:
    return chat.get("title") or " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")])) \
        or chat.get("username") or str(chat.get("id"))
