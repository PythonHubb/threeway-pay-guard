"""Login, password hashing, account lock-out and CLI sessions."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

from app import validators as v
from app.database.connection import Database
from app.exceptions import AuthenticationError, ValidationError
from app.models.user import Permission, Role, User
from app.repositories import AuditRepository, UserRepository

MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15
CLI_SESSION_HOURS = 8
_DUMMY_HASH = generate_password_hash("timing-equaliser")


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    """Passwords are stored only as salted hashes (werkzeug: scrypt). Roles come from the database."""

    def __init__(self, db: Database):
        self.db = db
        self.users = UserRepository(db)
        self.audit = AuditRepository(db)

    @staticmethod
    def check_password_rules(password: str) -> None:
        if len(password or "") < 8:
            raise ValidationError("Password must have at least 8 characters.")
        if password.isdigit() or password.isalpha():
            raise ValidationError("Password must mix letters and numbers.")

    def create_user(self, actor: User | None, username: str, display_name: str, role: Role, password: str) -> User:
        """The very first user can be created without a login (bootstrap). After that only managers can."""
        if self.users.count() > 0:
            if actor is None:
                raise AuthenticationError("Log in as a manager to create users.")
            actor.require(Permission.MANAGE_USERS)
        username = (username or "").strip().lower()
        if not username.isidentifier() or len(username) > 30:
            raise ValidationError("Username: letters, digits and _ only (max 30), e.g. ayse or can_yilmaz.")
        self.check_password_rules(password)
        with self.db.transaction():
            user = self.users.add(username, v.text(display_name, "Display name", max_len=60), role,
                                  generate_password_hash(password))
            self.audit.add("user", username, "USER_CREATED", actor, new=role.value)
        return user

    # ------------------------------------------------------------ accounts
    def _check_new_account(self, username: str, display_name: str, password: str) -> tuple[str, str]:
        username = (username or "").strip().lower()
        if not username.isidentifier() or len(username) > 30:
            raise ValidationError("Username: letters, digits and _ only (max 30), e.g. ayse or can_yilmaz.")
        self.check_password_rules(password)
        return username, v.text(display_name, "Full name", max_len=60)

    def needs_setup(self) -> bool:
        """True while there is no account at all: the app then asks for the first manager."""
        return self.users.count() == 0

    def create_first_manager(self, username: str, display_name: str, password: str) -> User:
        """First start: the person setting up the app creates their own manager account and password.
        Only possible while there are no accounts (checked inside a write-locked transaction)."""
        username, display_name = self._check_new_account(username, display_name, password)
        with self.db.transaction(immediate=True):
            if self.users.count() > 0:
                raise AuthenticationError("The app is already set up. Log in, or create an account.")
            user = self.users.add(username, display_name, Role.MANAGER, generate_password_hash(password))
            self.audit.add("user", username, "FIRST_MANAGER_CREATED", user, new=Role.MANAGER.value)
        return user

    def register(self, username: str, display_name: str, password: str) -> None:
        """Anyone can ask for an account with their OWN password. It is a Staff account and stays
        inactive until a manager approves it, so signing up never gives access by itself."""
        if self.needs_setup():
            raise ValidationError("The app has no manager yet. Create the first manager account instead.")
        username, display_name = self._check_new_account(username, display_name, password)
        with self.db.transaction():
            self.users.add(username, display_name, Role.STAFF, generate_password_hash(password), active=False)
            self.audit.add("user", username, "ACCOUNT_REQUESTED", None, new="waiting for approval")

    def list_accounts(self, actor: User) -> list[dict]:
        actor.require(Permission.MANAGE_USERS)
        return self.users.all_accounts()

    def approve_account(self, actor: User, username: str, role: Role) -> None:
        actor.require(Permission.MANAGE_USERS)
        with self.db.transaction():
            row = self.users.any_row((username or "").strip().lower())
            if row["active"]:
                raise ValidationError(f"{row['username']} is already active.")
            self.users.set_role(row["id"], role)
            self.users.set_active(row["id"], True)
            self.audit.add("user", row["username"], "ACCOUNT_APPROVED", actor, new=role.value)

    def set_role(self, actor: User, username: str, role: Role) -> None:
        actor.require(Permission.MANAGE_USERS)
        with self.db.transaction():
            row = self.users.any_row((username or "").strip().lower())
            if row["role"] == role.value:
                return
            if row["role"] == "MANAGER" and row["active"] and self.users.count_active_managers() <= 1:
                raise ValidationError("This is the last manager. Make someone else a manager first.")
            self.users.set_role(row["id"], role)
            self.audit.add("user", row["username"], "ROLE_CHANGED", actor, old=row["role"], new=role.value)

    def deactivate(self, actor: User, username: str) -> None:
        """Turn an account off (or refuse a sign-up). History stays: users are never deleted."""
        actor.require(Permission.MANAGE_USERS)
        with self.db.transaction():
            row = self.users.any_row((username or "").strip().lower())
            if row["username"] == actor.username:
                raise ValidationError("You can't turn off your own account.")
            if row["role"] == "MANAGER" and row["active"] and self.users.count_active_managers() <= 1:
                raise ValidationError("This is the last manager. Make someone else a manager first.")
            self.users.set_active(row["id"], False)
            self.audit.add("user", row["username"], "ACCOUNT_DEACTIVATED", actor)

    def change_own_password(self, actor: User, current_password: str, new_password: str) -> None:
        """Everyone can change their own password; the current one is required."""
        row = self.users.login_row(actor.username)
        if row is None or not check_password_hash(row["password_hash"], current_password or ""):
            raise ValidationError("Your current password is wrong.")
        if current_password == new_password:
            raise ValidationError("The new password must be different.")
        self.check_password_rules(new_password)
        with self.db.transaction():
            self.users.set_password(row["id"], generate_password_hash(new_password))
            self.audit.add("user", actor.username, "PASSWORD_CHANGED", actor)

    def reset_password(self, actor: User, username: str) -> str:
        """Manager: someone forgot their password. Returns a one-time temporary password, shown once;
        the person should change it after logging in."""
        actor.require(Permission.MANAGE_USERS)
        temp = secrets.token_urlsafe(6) + "7a"
        with self.db.transaction():
            row = self.users.any_row((username or "").strip().lower())
            self.users.set_password(row["id"], generate_password_hash(temp))
            self.audit.add("user", row["username"], "PASSWORD_RESET", actor)
        return temp

    def authenticate(self, username: str, password: str) -> User:
        """Check a password. After 5 wrong tries the account is locked for 15 minutes."""
        row = self.users.login_row((username or "").strip().lower())
        if row is None:
            check_password_hash(_DUMMY_HASH, password or "")  # same time cost, so usernames can't be guessed
            raise AuthenticationError("Wrong username or password.")
        if row["locked_until"] and row["locked_until"] > _now():
            raise AuthenticationError(f"Too many wrong passwords. Account locked until {row['locked_until']}.")
        attempts = row["failed_attempts"]
        if row["locked_until"]:  # the lock has ended: give 5 fresh tries
            with self.db.transaction():
                self.users.reset_failed_logins(row["id"])
            attempts = 0
        if not check_password_hash(row["password_hash"], password or ""):
            lock = None
            if attempts + 1 >= MAX_FAILED_LOGINS:
                lock = (datetime.now() + timedelta(minutes=LOCK_MINUTES)).strftime("%Y-%m-%d %H:%M:%S")
            with self.db.transaction():
                self.users.record_failed_login(row["id"], lock)
                self.audit.add("user", row["username"], "LOGIN_FAILED", status="LOCKED" if lock else "")
            raise AuthenticationError("Wrong username or password.")
        if not row["active"]:   # told only AFTER the right password, so it reveals nothing to a stranger
            raise AuthenticationError("Your account is not active. A manager must approve it first.")
        with self.db.transaction():
            self.users.reset_failed_logins(row["id"])
        return self.users.get_by_id(row["id"])  # type: ignore[return-value]

    def change_password(self, actor: User, username: str, new_password: str) -> None:
        if actor.username != username:
            actor.require(Permission.MANAGE_USERS)
        self.check_password_rules(new_password)
        target = self.users.get(username)
        with self.db.transaction():
            self.users.set_password(target.id, generate_password_hash(new_password))  # type: ignore[arg-type]
            self.audit.add("user", username, "PASSWORD_CHANGED", actor)

    # ------------------------------------------------------------ CLI sessions
    def start_cli_session(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        expires = (datetime.now() + timedelta(hours=CLI_SESSION_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
        with self.db.transaction():
            self.users.add_session(_token_hash(token), user.id, expires)  # type: ignore[arg-type]
        return token

    def user_for_cli_token(self, token: str) -> User | None:
        return self.users.session_user(_token_hash(token), _now()) if token else None

    def end_cli_session(self, token: str) -> None:
        with self.db.transaction():
            self.users.delete_session(_token_hash(token))
