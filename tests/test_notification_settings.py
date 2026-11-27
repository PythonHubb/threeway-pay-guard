"""In-app notification setup. No test touches the network or the real .env:
Telegram calls and SMTP are faked, and every test uses a .env in a temporary folder."""
import os
import smtplib
import urllib.error

import pytest

from app.config import LiveSettings, Settings, save_env
from app.database.connection import Database
from app.database.seed import seed
from app.exceptions import PermissionDeniedError, ValidationError
from app.models.user import Role
from app.notifications import TelegramBotApi, TelegramError
from app.services import AuthService, NotificationSettingsService, PayGuardService
from app.web import create_app
from tests.test_web import PASSWORDS, login

TOKEN = "123456789:AAEfakeTokenForTestsOnly_abcdefghijk"   # fake, matches the real format only
NEW_TOKEN = "987654321:AAEanotherFakeTokenForTests_abcdefgh"
APP_PW = "abcd efgh ijkl mnop"                                # fake App Password


class FakeTelegram:
    """Stands in for TelegramBotApi.call: records every call, answers like the Bot API."""

    def __init__(self):
        self.calls, self.sent, self.updates = [], [], []
        self.offline = False

    def __call__(self, api, method, **params):
        self.calls.append((method, params))
        if self.offline:
            raise TelegramError("Cannot reach Telegram. Check the internet connection and try again.")
        if method == "getMe":
            if api._token.startswith("111"):
                raise TelegramError("Telegram says this bot token is wrong. Copy it again from @BotFather.")
            return {"username": "demo_bot" if api._token == TOKEN else "other_bot"}
        if method == "getUpdates":
            return [] if params.get("offset") else self.updates
        if method == "getChat":
            return {"id": int(params["chat_id"]), "title": "PayGuard Alerts", "type": "group"}
        if method == "sendMessage":
            self.sent.append((params["chat_id"], params["text"]))
            return {"message_id": len(self.sent)}
        raise AssertionError(method)

    def user_sends(self, text, chat_id=-500, title="PayGuard Alerts"):
        self.updates.append({"update_id": 100 + len(self.updates),
                             "message": {"text": text, "chat": {"id": chat_id, "title": title, "type": "group"}}})


class FakeSMTP:
    sent: list = []
    refuse_login = False

    def __init__(self, host, port, timeout):
        self.host = host

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        pass

    def login(self, user, password):
        if FakeSMTP.refuse_login:
            raise smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        FakeSMTP.sent.append(("login", user, password))

    def send_message(self, mail):
        FakeSMTP.sent.append(("mail", mail["To"], mail["Subject"]))


@pytest.fixture
def tg(monkeypatch):
    fake = FakeTelegram()
    monkeypatch.setattr(TelegramBotApi, "call", lambda self, method, **p: fake(self, method, **p))
    return fake


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.sent, FakeSMTP.refuse_login = [], False
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    return FakeSMTP


@pytest.fixture
def env(tmp_path):
    return tmp_path / ".env"


@pytest.fixture
def web(tmp_path, env, tg, smtp):
    """The real Flask app with channels built from live settings (no fixed test channels)."""
    path = tmp_path / "web.db"
    db = Database(path)
    db.init_schema()
    auth = AuthService(db)
    boss = auth.create_user(None, "manager", "Ayşe Demir", Role.MANAGER, PASSWORDS["manager"])
    auth.create_user(boss, "staff", "Can Yılmaz", Role.STAFF, PASSWORDS["staff"])
    seed(PayGuardService(db, Settings(db_path=path), channels=[]))
    db.close()
    app = create_app(path, env_path=env)
    app.config["TESTING"] = True
    return app.test_client()


def connect(c, h, tg):
    assert c.post("/api/settings/notifications/telegram/token", json={"token": TOKEN}, headers=h).status_code == 200
    code = c.post("/api/settings/notifications/telegram/connect", headers=h).json["code"]
    tg.user_sends(f"/start@demo_bot {code}")
    r = c.post("/api/settings/notifications/telegram/poll", json={"code": code}, headers=h)
    assert r.json["connected"], r.json
    return code


def env_values(env):
    return dict(line.split("=", 1) for line in env.read_text(encoding="utf-8").splitlines()
                if "=" in line and not line.startswith("#"))


# ------------------------------------------------------------- save_env
def test_save_env_keeps_comments_and_other_lines(env):
    env.write_text("# my comment\nTWPG_DB=data/x.db\n\nTELEGRAM_BOT_TOKEN=\n# SMTP_USER=commented\nSMTP_USER=old\n",
                   encoding="utf-8")
    save_env({"TELEGRAM_BOT_TOKEN": "t", "SMTP_USER": "new", "ALERT_EMAIL_TO": "a@b.co"}, env)
    assert env.read_text(encoding="utf-8") == ("# my comment\nTWPG_DB=data/x.db\n\nTELEGRAM_BOT_TOKEN=t\n"
                                               "# SMTP_USER=commented\nSMTP_USER=new\nALERT_EMAIL_TO=a@b.co\n")
    assert [p.name for p in env.parent.iterdir()] == [".env"]      # no temporary file left behind


def test_save_env_creates_missing_env_file_owner_only(env):
    assert not env.exists()                    # fresh install: only .env.example exists
    save_env({"TELEGRAM_CHAT_ID": "-5"}, env)
    assert env.read_text(encoding="utf-8") == "TELEGRAM_CHAT_ID=-5\n"
    if os.name != "nt":                        # Windows has no Unix file modes
        assert env.stat().st_mode & 0o777 == 0o600


def test_save_env_refuses_a_value_with_a_newline(env):
    with pytest.raises(ValueError):
        save_env({"SMTP_USER": "a\nTELEGRAM_CHAT_ID=evil"}, env)
    assert not env.exists()


# -------------------------------------------------------- Telegram API errors
def test_bot_api_errors_are_clear_and_never_show_the_token(monkeypatch):
    def offline(*a, **k):
        raise urllib.error.URLError("no route")
    monkeypatch.setattr("urllib.request.urlopen", offline)
    with pytest.raises(TelegramError, match="Cannot reach Telegram"):
        TelegramBotApi(TOKEN).get_me()

    def unauthorized(req, timeout):
        assert timeout == 3.0                  # the existing short timeout
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)
    monkeypatch.setattr("urllib.request.urlopen", unauthorized)
    with pytest.raises(TelegramError, match="token is wrong") as exc:
        TelegramBotApi(TOKEN).get_me()
    assert TOKEN not in str(exc.value)


# ------------------------------------------------------------- Telegram flow
def test_wrong_token_is_refused_and_nothing_is_saved(web, env, tg):
    h = login(web, "manager")
    bad = web.post("/api/settings/notifications/telegram/token", json={"token": "hello"}, headers=h)
    assert bad.status_code == 400 and "BotFather" in bad.json["error"]
    wrong = web.post("/api/settings/notifications/telegram/token",
                     json={"token": "111111111:AAEwrongButWellFormedToken_abcdefgh"}, headers=h)
    assert wrong.status_code == 400 and "token is wrong" in wrong.json["error"]
    tg.offline = True
    offline = web.post("/api/settings/notifications/telegram/token", json={"token": TOKEN}, headers=h)
    assert offline.status_code == 400 and "Cannot reach Telegram" in offline.json["error"]
    assert not env.exists()


def test_connect_saves_the_group_chat_and_says_hello(web, env, tg):
    h = login(web, "manager")
    saved = web.post("/api/settings/notifications/telegram/token", json={"token": TOKEN}, headers=h)
    assert saved.json == {"bot_username": "demo_bot", "chat_cleared": False}
    link = web.post("/api/settings/notifications/telegram/connect", headers=h).json
    assert link["link"] == f"https://t.me/demo_bot?start={link['code']}"
    assert link["group_link"] == f"https://t.me/demo_bot?startgroup={link['code']}"
    assert link["expires_in"] == 600

    poll = lambda: web.post("/api/settings/notifications/telegram/poll", json={"code": link["code"]}, headers=h)
    assert poll().json == {"connected": False}                     # nobody pressed Start yet
    tg.user_sends("/start someone-elses-code", chat_id=-999)       # another code: ignored
    assert poll().json == {"connected": False}
    tg.user_sends(f"/start@demo_bot {link['code']}")               # what Telegram sends in a group
    assert poll().json == {"connected": True, "chat_title": "PayGuard Alerts", "chat_type": "group"}

    assert env_values(env)["TELEGRAM_CHAT_ID"] == "-500"
    assert tg.sent[-1][0] == "-500" and "connected" in tg.sent[-1][1]
    assert ("getUpdates", {"offset": 102, "timeout": 0}) in tg.calls    # updates marked as read
    assert web.get("/api/settings/notifications", headers=h).json["telegram"] == {"token_set": True, "chat_set": True}
    test = web.post("/api/settings/notifications/telegram/test", headers=h).json
    assert test["status"] == "SENT" and tg.sent[-1][0] == "-500"
    used = poll()                                                   # a code works only once
    assert used.status_code == 400 and "expired" in used.json["error"]


def test_new_bot_token_clears_the_old_chat(web, env, tg):
    h = login(web, "manager")
    connect(web, h, tg)
    r = web.post("/api/settings/notifications/telegram/token", json={"token": NEW_TOKEN}, headers=h)
    assert r.json == {"bot_username": "other_bot", "chat_cleared": True}
    assert env_values(env)["TELEGRAM_CHAT_ID"] == "" and env_values(env)["TELEGRAM_BOT_TOKEN"] == NEW_TOKEN
    assert web.get("/api/settings/notifications", headers=h).json["telegram"] == {"token_set": True, "chat_set": False}


def test_connect_code_expires_after_ten_minutes(tmp_path, env, tg, svc, manager):
    clock = [1000.0]
    live = LiveSettings(Settings(db_path=tmp_path / "x.db", telegram_bot_token=TOKEN))
    ns = NotificationSettingsService(svc.db, live, {}, env, now=lambda: clock[0])
    code = ns.start_connect(manager)["code"]
    clock[0] += 599
    assert ns.poll_connect(manager, code) == {"connected": False}
    clock[0] += 2
    tg.user_sends(f"/start {code}")
    with pytest.raises(ValidationError, match="expired"):
        ns.poll_connect(manager, code)
    assert not env.exists()


def test_status_needs_no_network_and_details_report_offline(web, tg):
    h = login(web, "manager")
    connect(web, h, tg)
    tg.offline = True
    before = len(tg.calls)
    assert web.get("/api/settings/notifications", headers=h).status_code == 200
    assert len(tg.calls) == before                                  # the page opens at once, even offline
    d = web.get("/api/settings/notifications/telegram/details", headers=h).json
    assert d == {"bot_username": None, "chat_title": None, "error": d["error"]} and "Cannot reach" in d["error"]
    tg.offline = False
    d = web.get("/api/settings/notifications/telegram/details", headers=h).json
    assert d == {"bot_username": "demo_bot", "chat_title": "PayGuard Alerts", "error": None}


def test_saved_settings_are_used_at_once_without_restart(web, tg):
    h = login(web, "manager")
    connect(web, h, tg)
    r = web.post("/api/invoices/INV-3301/price", headers=h,
                 json={"item_code": "BOX-A", "unit_price": "53.50", "reason": "Supplier sent a corrected price"})
    assert r.status_code == 200, r.json
    telegram = [d for d in r.json["deliveries"] if d["channel"] == "telegram"]
    assert telegram and telegram[0]["status"] == "SENT"
    assert "INV-3301" in tg.sent[-1][1]


# ------------------------------------------------------------------- email
def test_email_settings_save_keep_password_and_send_test(web, env, smtp):
    h = login(web, "manager")
    form = {"host": "smtp.gmail.com", "port": 587, "user": "team@gmail.com", "to": "boss@example.com"}
    missing = web.post("/api/settings/notifications/email", json={**form, "password": ""}, headers=h)
    assert missing.status_code == 400 and "App Password" in missing.json["error"]
    saved = web.post("/api/settings/notifications/email", json={**form, "password": APP_PW}, headers=h).json
    assert saved == {**form, "password_set": True, "configured": True}
    assert env_values(env)["SMTP_PASSWORD"] == "abcdefghijklmnop"   # Gmail's spaces removed
    again = web.post("/api/settings/notifications/email", json={**form, "to": "new@example.com"}, headers=h)
    assert again.status_code == 200 and env_values(env)["SMTP_PASSWORD"] == "abcdefghijklmnop"  # empty = keep

    sent = web.post("/api/settings/notifications/email/test", headers=h).json
    assert sent["status"] == "SENT"
    assert ("login", "team@gmail.com", "abcdefghijklmnop") in smtp.sent and smtp.sent[-1][1] == "new@example.com"
    smtp.refuse_login = True
    failed = web.post("/api/settings/notifications/email/test", headers=h).json
    assert failed["status"] == "FAILED" and "App Password" in failed["detail"]


def test_email_settings_are_validated(web):
    h = login(web, "manager")
    base = {"host": "smtp.gmail.com", "port": 587, "user": "team@gmail.com", "password": "x", "to": "a@b.co"}
    for bad in ({"port": 70000}, {"port": "abc"}, {"user": "not-an-email"}, {"host": "smtp gmail"}, {"to": ""}):
        assert web.post("/api/settings/notifications/email", json={**base, **bad}, headers=h).status_code == 400


# ---------------------------------------------------- security and audit
def test_secrets_are_write_only_and_audit_has_no_values(web, tg, smtp):
    h = login(web, "manager")
    connect(web, h, tg)
    web.post("/api/settings/notifications/email", headers=h, json={
        "host": "smtp.gmail.com", "port": 587, "user": "team@gmail.com", "password": APP_PW, "to": "a@b.co"})
    web.post("/api/settings/notifications/email/test", headers=h)
    seen = "".join(web.get(url, headers=h).get_data(as_text=True) for url in (
        "/api/settings/notifications", "/api/settings/notifications/telegram/details", "/api/audit", "/api/alerts?status=ALL"))
    for secret in (TOKEN, APP_PW, "abcdefghijklmnop"):
        assert secret not in seen
    events = [e for e in web.get("/api/audit", headers=h).json if e["event"] == "NOTIFICATION_SETTINGS_CHANGED"]
    assert [e["new_value"] for e in events] == ["Email settings incl. password", "Telegram chat", "Telegram bot token"]
    assert all(e["username"] == "manager" for e in events)


def test_only_managers_can_change_notification_settings(web, svc, staff):
    h = login(web, "staff")
    assert web.get("/api/settings/notifications", headers=h).status_code == 403
    r = web.post("/api/settings/notifications/telegram/token", json={"token": TOKEN}, headers=h)
    assert r.status_code == 403
    with pytest.raises(PermissionDeniedError):
        NotificationSettingsService(svc.db, LiveSettings(svc.settings), {}).status(staff)


def test_settings_writes_need_the_csrf_token(web):
    login(web, "manager")
    assert web.post("/api/settings/notifications/telegram/token", json={"token": TOKEN}).status_code == 403
    assert web.post("/api/settings/notifications/email", json={}).status_code == 403


# ----------------------------------------------------- preview on alerts
def test_alert_shows_the_message_text_when_no_channel_is_set_up(web):
    h = login(web, "manager")
    web.post("/api/invoices/INV-3301/price", headers=h,
             json={"item_code": "BOX-A", "unit_price": "53.50", "reason": "Supplier sent a corrected price"})
    alerts = web.get("/api/alerts?status=OPEN", headers=h).json
    unsent = [a for a in alerts if any(d["status"] == "NOT_CONFIGURED" for d in a["deliveries"])]
    assert unsent, "the price change should raise a new alert"
    preview = unsent[0]["preview"]
    assert preview.startswith(unsent[0]["title"] + "\nInvoice: INV-3301 (")
    assert f"Next step: {unsent[0]['next_step']}" in preview
    assert all(a["preview"] is None for a in alerts if not a["deliveries"])   # seeded alerts: nothing was sent
