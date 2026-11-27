"""Application settings, read from environment variables (and an optional .env file).

No secret is stored in the code. Copy .env.example to .env and fill in your own values.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "threeway.db"
ENV_PATH = PROJECT_ROOT / ".env"


def load_dotenv(path: Path = ENV_PATH) -> None:
    """Load KEY=VALUE lines from a .env file into os.environ (existing variables win).

    A tiny parser is used instead of an extra dependency. Lines starting with # are ignored.
    """
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def save_env(updates: dict[str, str], path: Path = ENV_PATH) -> None:
    """Set KEY=VALUE lines in .env, keeping every other line and comment. Creates .env if missing.

    Atomic: the new text goes to a temporary file next to .env, then replaces it in one step,
    so a crash never leaves a half-written file. Values are never printed or logged.
    """
    for key, value in updates.items():
        if "\n" in value or "\r" in value:   # a newline would let a value add its own KEY= line
            raise ValueError(f"{key} must be a single line.")
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    todo = dict(updates)
    for i, raw in enumerate(lines):
        key = raw.split("=", 1)[0].strip()
        if "=" in raw and not raw.lstrip().startswith("#") and key in todo:
            lines[i] = f"{key}={todo.pop(key)}"
    lines += [f"{key}={value}" for key, value in todo.items()]
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".env.", suffix=".tmp")  # mkstemp: owner-only (0600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


@dataclass(frozen=True)
class Settings:
    """All tunable values in one immutable object."""

    db_path: Path
    # Business rule limits
    price_ok_percent: float = 2.0          # up to this % above the PO price -> PAY
    price_approval_percent: float = 5.0    # up to this % -> ASK MANAGER, above -> HOLD
    large_payment_limit_kurus: int = 100_000_00  # invoices above 100,000.00 TL need a manager
    bank_change_days: int = 14             # bank account changed within this many days -> HOLD
    duplicate_window_days: int = 7         # same supplier + same total within this window -> HOLD
    # Notifications (empty = channel not configured)
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    alert_email_to: str = ""
    # Web
    secret_key: str = ""


def get_settings(db_path: str | Path | None = None) -> Settings:
    """Build Settings from the environment. An explicit db_path (e.g. from --db) wins."""
    load_dotenv()
    env = os.environ
    path = Path(db_path or env.get("TWPG_DB") or DEFAULT_DB_PATH)
    return Settings(
        db_path=path,
        telegram_bot_token=env.get("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=env.get("TELEGRAM_CHAT_ID", ""),
        smtp_host=env.get("SMTP_HOST", ""),
        smtp_port=int(env.get("SMTP_PORT", "587") or 587),
        smtp_user=env.get("SMTP_USER", ""),
        smtp_password=env.get("SMTP_PASSWORD", ""),
        alert_email_to=env.get("ALERT_EMAIL_TO", ""),
        secret_key=env.get("FLASK_SECRET_KEY", ""),
    )


class LiveSettings:
    """Holds the settings the running web app uses. Saving notification settings swaps them, no restart needed."""

    def __init__(self, settings: Settings):
        self.current = settings

    def update(self, **changes) -> Settings:
        self.current = replace(self.current, **changes)
        return self.current
