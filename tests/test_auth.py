"""Login, password storage and roles."""
import pytest

from app.exceptions import AuthenticationError, PermissionDeniedError, ValidationError
from app.models.user import Role
from tests.conftest import PASSWORD


def test_password_is_hashed_never_stored_plain(auth, manager):
    stored = auth.db.conn.execute("SELECT password_hash FROM users WHERE username = 'manager'").fetchone()[0]
    assert PASSWORD not in stored and stored.startswith(("scrypt:", "pbkdf2:"))


def test_login_ok_and_wrong_password(auth, manager):
    assert auth.authenticate("manager", PASSWORD).role is Role.MANAGER
    with pytest.raises(AuthenticationError):
        auth.authenticate("manager", "wrong-password-1")
    with pytest.raises(AuthenticationError):
        auth.authenticate("nobody", PASSWORD)


def test_same_message_for_unknown_user_and_wrong_password(auth, manager):
    msgs = set()
    for user, pw in (("manager", "Wrong-pass-999"), ("ghost", "Wrong-pass-999")):
        with pytest.raises(AuthenticationError) as e:
            auth.authenticate(user, pw)
        msgs.add(str(e.value))
    assert len(msgs) == 1     # doesn't tell an attacker which usernames exist


def test_account_locks_after_repeated_failures(auth, manager):
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            auth.authenticate("manager", "Wrong-pass-999")
    with pytest.raises(AuthenticationError, match="locked"):
        auth.authenticate("manager", PASSWORD)   # even the right password is refused for now


def test_five_fresh_tries_after_the_lock_ends(auth, manager):
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            auth.authenticate("manager", "Wrong-pass-999")
    auth.db.conn.execute("UPDATE users SET locked_until = '2000-01-01 00:00:00' WHERE username = 'manager'")
    auth.db.conn.commit()                                   # the 15 minutes are over
    for _ in range(4):
        with pytest.raises(AuthenticationError, match="Wrong username"):
            auth.authenticate("manager", "Wrong-pass-999")  # not locked again after one typo
    assert auth.authenticate("manager", PASSWORD).username == "manager"   # 5th try still allowed
    for _ in range(5):
        with pytest.raises(AuthenticationError, match="Wrong username"):
            auth.authenticate("manager", "Wrong-pass-999")
    with pytest.raises(AuthenticationError, match="locked"):
        auth.authenticate("manager", PASSWORD)              # 5 new wrong tries lock it again


def test_weak_password_is_refused(auth, manager):
    with pytest.raises(ValidationError):
        auth.create_user(manager, "weak", "Weak User", Role.STAFF, "short")


def test_only_manager_creates_users(auth, staff):
    with pytest.raises(PermissionDeniedError):
        auth.create_user(staff, "new", "New User", Role.MANAGER, "Another-pass-1")


def test_first_user_needs_no_login_but_second_does(auth, manager):
    with pytest.raises((PermissionDeniedError, AuthenticationError)):
        auth.create_user(None, "second", "Second User", Role.MANAGER, "Another-pass-1")


def test_cli_session_token(auth, staff):
    token = auth.start_cli_session(staff)
    assert auth.user_for_cli_token(token).username == "staff"
    stored = auth.db.conn.execute("SELECT token_hash FROM cli_sessions").fetchone()[0]
    assert stored != token                       # only a hash of the token is stored
    auth.end_cli_session(token)
    assert auth.user_for_cli_token(token) is None
    assert auth.user_for_cli_token("made-up-token") is None


def test_each_demo_user_gets_own_password(tmp_path):
    from app.database.connection import Database
    from app.database.seed import seed_users
    from app.services import AuthService
    db = Database(tmp_path / "d.db")
    db.init_schema()
    users = seed_users(AuthService(db))
    assert users[0][2] != users[1][2]


def test_turned_off_account_cannot_log_in(auth, manager, staff):
    auth.deactivate(manager, "staff")
    with pytest.raises(AuthenticationError):
        auth.authenticate("staff", PASSWORD)
    with pytest.raises(ValidationError):
        auth.deactivate(manager, "manager")     # not yourself
