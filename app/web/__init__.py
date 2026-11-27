"""Flask application: serves the JSON API and the built React app."""
from __future__ import annotations

import secrets
from pathlib import Path

from flask import Flask, abort, g, jsonify, request, send_from_directory, session

from app.config import ENV_PATH, LiveSettings, Settings, get_settings
from app.database.connection import Database
from app.exceptions import (AuthenticationError, DuplicateRecordError, InvalidStateError, NotFoundError,
                            PayGuardError, PermissionDeniedError)
from app.models.user import SYSTEM_USER
from app.services import AuthService, NotificationSettingsService, PayGuardService, open_service as _open_service

STATIC_DIR = Path(__file__).with_name("static")  # React build output (npm run build)


def _secret_key(settings: Settings) -> str:
    """Use FLASK_SECRET_KEY if set; otherwise create a random key once and keep it next to the database."""
    if settings.secret_key:
        return settings.secret_key
    key_file = settings.db_path.parent / ".secret_key"
    if key_file.is_file():
        return key_file.read_text().strip()
    key = secrets.token_hex(32)
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key_file.write_text(key)
    return key


def create_app(db_path: str | Path | None = None, settings: Settings | None = None, channels=None,
               env_path: Path = ENV_PATH) -> Flask:
    """`channels` fixes the alert channels (tests); by default they are built from the live settings."""
    settings = settings or get_settings(db_path)
    if not Database(settings.db_path).has_schema():
        raise PayGuardError(f"Database {settings.db_path} is not set up. Run: python main.py init-db --seed")

    # Upgrade an old database safely and re-check unpaid invoices once at start-up
    # (so a 14-day bank hold that ended while the app was off is picked up).
    startup = _open_service(settings=settings, channels=[])
    startup.refresh_changed(SYSTEM_USER)
    startup.db.close()

    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=_secret_key(settings), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict", JSON_SORT_KEYS=False,
                      PERMANENT_SESSION_LIFETIME=8 * 3600)
    live = LiveSettings(settings)   # the Notifications page swaps in new values here
    pending_codes: dict[str, float] = {}   # Telegram connect codes, shared by all requests
    public = {"/api/health", "/api/csrf", "/api/login", "/api/setup-status", "/api/setup", "/api/register"}

    @app.before_request
    def open_service():
        # One connection per request: safe with Flask's threaded server.
        g.db = Database(settings.db_path)
        g.service = PayGuardService(g.db, live.current, channels=channels)
        g.auth = AuthService(g.db)
        g.notify_settings = NotificationSettingsService(g.db, live, pending_codes, env_path)
        g.user = None
        uid = session.get("user_id")
        if uid is not None:
            g.user = g.auth.users.get_by_id(uid)
            if g.user is None:  # user was removed
                session.clear()

    @app.before_request
    def require_login():
        # Every API route except health/csrf/login needs a logged-in user. Roles are checked in the service.
        if request.path.startswith("/api/") and request.path not in public and g.user is None:
            return jsonify(error="Please log in first."), 401
        return None

    @app.before_request
    def csrf_protect():
        # State-changing requests must send back the token we gave this browser session.
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.path.startswith("/api/"):
            sent = request.headers.get("X-CSRF-Token", "")
            if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
                return jsonify(error="Security token missing or wrong. Reload the page and try again."), 403
        return None

    @app.teardown_request
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    from app.web.api import api
    app.register_blueprint(api)

    @app.get("/api/csrf")
    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return {"token": session["csrf"]}

    @app.errorhandler(PayGuardError)
    def expected_error(exc):
        if isinstance(exc, AuthenticationError):
            return jsonify(error=str(exc)), 401
        if isinstance(exc, PermissionDeniedError):
            return jsonify(error=str(exc)), 403
        code = 404 if isinstance(exc, NotFoundError) else 409 if isinstance(
            exc, (DuplicateRecordError, InvalidStateError)) else 400
        return jsonify(error=str(exc)), code

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        if hasattr(exc, "code") and hasattr(exc, "description"):  # normal HTTP errors (404, 405...)
            if request.path.startswith("/api/"):
                return jsonify(error=exc.description), exc.code
            return exc
        app.logger.exception("Unexpected error")
        return jsonify(error="Something went wrong on the server. Please try again."), 500

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path: str):
        if path.startswith("api/"):
            abort(404)
        target = STATIC_DIR / path
        if path and target.is_file() and STATIC_DIR in target.resolve().parents:
            return send_from_directory(STATIC_DIR, path)
        if (STATIC_DIR / "index.html").is_file():
            return send_from_directory(STATIC_DIR, "index.html")
        return ("Web UI not built. Run: cd frontend && npm install && npm run build", 503)

    return app
