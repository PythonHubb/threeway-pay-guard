from __future__ import annotations

from app.exceptions import NotFoundError
from app.models.user import Role, User
from app.repositories.base import Repository


class UserRepository(Repository):
    def _from_row(self, row) -> User:
        return User(row["username"], row["display_name"], Role(row["role"]), row["id"])

    def add(self, username: str, display_name: str, role: Role, password_hash: str, active: bool = True) -> User:
        uid = self._insert(
            "INSERT INTO users (username, display_name, role, password_hash, active) VALUES (?, ?, ?, ?, ?)",
            (username, display_name, role.value, password_hash, int(active)), f"User '{username}'")
        return User(username, display_name, role, uid)

    def get(self, username: str) -> User:
        row = self.conn.execute("SELECT * FROM users WHERE username = ? AND active = 1", (username,)).fetchone()
        if row is None:
            raise NotFoundError(f"User '{username}' not found.")
        return self._from_row(row)

    def get_by_id(self, user_id: int) -> User | None:
        row = self.conn.execute("SELECT * FROM users WHERE id = ? AND active = 1", (user_id,)).fetchone()
        return self._from_row(row) if row else None

    def login_row(self, username: str):
        """Raw row with hash, lock info and active flag (only used by AuthService)."""
        return self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

    def any_row(self, username: str):
        row = self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row is None:
            raise NotFoundError(f"User '{username}' not found.")
        return row

    def set_active(self, user_id: int, active: bool) -> None:
        self.conn.execute("UPDATE users SET active = ? WHERE id = ?", (int(active), user_id))
        if not active:
            self.conn.execute("DELETE FROM cli_sessions WHERE user_id = ?", (user_id,))

    def set_role(self, user_id: int, role: Role) -> None:
        self.conn.execute("UPDATE users SET role = ? WHERE id = ?", (role.value, user_id))

    def all_accounts(self) -> list[dict]:
        """Every account, active or not (for the manager's Users page). Never returns the hash."""
        return [dict(r) for r in self.conn.execute(
            """SELECT username, display_name, role, active, created_at,
                      (locked_until IS NOT NULL AND locked_until > datetime('now', 'localtime')) AS locked
               FROM users ORDER BY active, id""")]

    def count_active_managers(self) -> int:
        return int(self.conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'MANAGER' AND active = 1").fetchone()[0])

    def record_failed_login(self, user_id: int, lock_until: str | None) -> None:
        self.conn.execute("UPDATE users SET failed_attempts = failed_attempts + 1, locked_until = ? WHERE id = ?",
                          (lock_until, user_id))

    def reset_failed_logins(self, user_id: int) -> None:
        self.conn.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user_id,))

    def set_password(self, user_id: int, password_hash: str) -> None:
        self.conn.execute("UPDATE users SET password_hash = ?, failed_attempts = 0, locked_until = NULL WHERE id = ?",
                          (password_hash, user_id))

    def list_all(self) -> list[User]:
        return [self._from_row(r) for r in self.conn.execute("SELECT * FROM users WHERE active = 1 ORDER BY id")]

    def count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])

    # CLI sessions (token hashes only)
    def add_session(self, token_hash: str, user_id: int, expires_at: str) -> None:
        self.conn.execute("INSERT INTO cli_sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                          (token_hash, user_id, expires_at))

    def session_user(self, token_hash: str, now: str) -> User | None:
        row = self.conn.execute(
            """SELECT u.* FROM cli_sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = ? AND s.expires_at > ? AND u.active = 1""", (token_hash, now)).fetchone()
        return self._from_row(row) if row else None

    def delete_session(self, token_hash: str) -> None:
        self.conn.execute("DELETE FROM cli_sessions WHERE token_hash = ?", (token_hash,))
