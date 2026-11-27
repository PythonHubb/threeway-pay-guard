"""Errors the application expects and shows to users as clear messages (never as tracebacks)."""


class PayGuardError(Exception):
    """Base class for every expected application error."""


class ValidationError(PayGuardError):
    """User input is missing, has the wrong type, or breaks a simple rule (e.g. a negative quantity)."""


class NotFoundError(PayGuardError):
    """A record with the given number or code does not exist."""


class DuplicateRecordError(PayGuardError):
    """A record with the same unique number or code already exists."""


class InvalidStateError(PayGuardError):
    """The action is not allowed in the record's current status (e.g. paying a held invoice)."""


class AuthenticationError(PayGuardError):
    """Login failed, or the user is not logged in."""


class PermissionDeniedError(PayGuardError):
    """The logged-in user's role does not allow this action."""


class NotificationError(PayGuardError):
    """A notification channel could not deliver a message."""
