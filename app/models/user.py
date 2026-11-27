"""Users, roles and permissions (role-based access control)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.exceptions import PermissionDeniedError


class Permission(str, Enum):
    MANAGE_SUPPLIERS = "manage_suppliers"
    CREATE_DOCUMENTS = "create_documents"      # purchase orders, receipts, invoices
    RUN_CHECKS = "run_checks"
    CORRECT_PRICES = "correct_prices"
    RECORD_PAYMENTS = "record_payments"
    APPROVE_INVOICES = "approve_invoices"      # approve / reject / reopen
    AMEND_ORDERS = "amend_orders"              # authorised purchase-order amendment
    AUTHORISE_SHARED_IBAN = "authorise_shared_iban"
    MANAGE_USERS = "manage_users"
    MANAGE_SETTINGS = "manage_settings"       # notification settings (Telegram, email)


class Role(str, Enum):
    STAFF = "STAFF"
    MANAGER = "MANAGER"

    @property
    def permissions(self) -> frozenset[Permission]:
        return _ROLE_PERMISSIONS[self]

    @property
    def label(self) -> str:
        return {"STAFF": "Finance staff", "MANAGER": "Manager"}[self.value]


_STAFF = frozenset({Permission.MANAGE_SUPPLIERS, Permission.CREATE_DOCUMENTS, Permission.RUN_CHECKS,
                    Permission.CORRECT_PRICES, Permission.RECORD_PAYMENTS})
# class-level table: which role may do what
_ROLE_PERMISSIONS = {
    Role.STAFF: _STAFF,
    Role.MANAGER: _STAFF | {Permission.APPROVE_INVOICES, Permission.AMEND_ORDERS,
                            Permission.AUTHORISE_SHARED_IBAN, Permission.MANAGE_USERS,
                            Permission.MANAGE_SETTINGS},
}


@dataclass(frozen=True)
class User:
    """An authenticated person. The role comes from the database, never from a form."""

    username: str
    display_name: str
    role: Role
    id: int | None = None

    def can(self, permission: Permission) -> bool:
        return permission in self.role.permissions

    def require(self, permission: Permission) -> None:
        """Raise PermissionDeniedError unless this user's role allows the action."""
        if not self.can(permission):
            raise PermissionDeniedError(
                f"{self.display_name} ({self.role.label}) is not allowed to {permission.value.replace('_', ' ')}.")

    @property
    def is_manager(self) -> bool:
        return self.role is Role.MANAGER


# Used only by the seed script and database migrations (never by a login).
SYSTEM_USER = User("system", "System", Role.MANAGER, id=None)
