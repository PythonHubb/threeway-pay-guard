"""Turn raw user text (from the CLI or the web forms) into safe, typed values."""
from __future__ import annotations

import re
from datetime import date

from app.exceptions import ValidationError
from app.models import DocumentLine, Money, PricedLine

_CODE = re.compile(r"^[A-Z0-9][A-Z0-9\-_]{0,29}$")
_IBAN = re.compile(r"^[A-Z]{2}[0-9]{2}[0-9A-Z]{10,30}$")
# Official IBAN lengths for common countries (ISO 13616). Other countries: 15-34 characters.
IBAN_LENGTHS = {"TR": 26, "DE": 22, "GB": 22, "FR": 27, "NL": 18, "IT": 27, "ES": 24, "BE": 16, "AT": 20,
                "CH": 21, "SE": 24, "NO": 15, "DK": 18, "PL": 28, "GR": 27, "IE": 22, "PT": 25, "AE": 23,
                "SA": 24, "AZ": 28, "GE": 22, "IR": 26}
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_QUANTITY = 1_000_000  # units per line: far above any real order, far below SQLite's limit


def code(value: str, what: str = "Code") -> str:
    """Item / supplier / document codes: letters, digits, - and _, max 30 characters."""
    text = (value or "").strip().upper()
    if not _CODE.match(text):
        raise ValidationError(f"{what} '{value}' is not valid. Use letters, digits, - or _ (max 30).")
    return text


def text(value: str | None, what: str, required: bool = True, max_len: int = 120) -> str:
    result = (value or "").strip()
    if required and not result:
        raise ValidationError(f"{what} cannot be empty.")
    if len(result) > max_len:
        raise ValidationError(f"{what} is too long (max {max_len} characters).")
    return result


def positive_int(value, what: str) -> int:
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{what} must be a whole number, not '{value}'.") from None
    if number <= 0:
        raise ValidationError(f"{what} must be above 0.")
    if number > MAX_QUANTITY:
        raise ValidationError(f"{what} is too large (max {MAX_QUANTITY:,}).")
    return number


def iso_date(value: str | None, what: str = "Date") -> date:
    if value in (None, ""):
        return date.today()
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise ValidationError(f"{what} '{value}' is not a real date. Use YYYY-MM-DD, e.g. 2026-12-01.") from None


def normalize_iban(value: str) -> str:
    """Remove spaces and use capital letters: 'tr33 0006 ...' -> 'TR330006...'."""
    return "".join((value or "").split()).upper()


def _iban_mod97(text: str) -> int:
    rearranged = text[4:] + text[:4]
    digits = "".join(str(int(ch, 36)) for ch in rearranged)  # A=10, B=11, ... Z=35
    return int(digits) % 97


def iban(value: str) -> str:
    """Check format, country length and the mod-97 checksum (ISO 13616)."""
    cleaned = normalize_iban(value)
    example = "example: TR33 0006 1005 1978 6457 8413 26"
    if not _IBAN.match(cleaned):
        raise ValidationError(f"IBAN '{value}' is not valid ({example}).")
    expected = IBAN_LENGTHS.get(cleaned[:2])
    if expected and len(cleaned) != expected:
        raise ValidationError(f"A {cleaned[:2]} IBAN must have {expected} characters, '{value}' has {len(cleaned)}.")
    if _iban_mod97(cleaned) != 1:
        raise ValidationError(f"IBAN '{value}' has a wrong check number (typo?). Please check it again.")
    return cleaned


def iban_with_checksum(country: str, bban: str) -> str:
    """Build a valid IBAN from a country code and the bank account part (used for fictional demo data)."""
    check = 98 - _iban_mod97(f"{country}00{bban}")
    return f"{country}{check:02d}{bban}"


def reason(value: str | None, what: str = "Reason") -> str:
    """Decisions and corrections need a short written reason for the audit history."""
    text_value = (value or "").strip()
    if len(text_value) < 5:
        raise ValidationError(f"{what} is required (at least 5 characters).")
    if len(text_value) > 300:
        raise ValidationError(f"{what} is too long (max 300 characters).")
    return text_value


def email(value: str | None) -> str:
    result = (value or "").strip()
    if result and not _EMAIL.match(result):
        raise ValidationError(f"Email '{value}' is not valid.")
    return result


def priced_line(spec: str) -> PricedLine:
    """Parse "ITEM:QTY:PRICE", e.g. "BOX-A:100:50.00"."""
    parts = (spec or "").split(":")
    if len(parts) != 3:
        raise ValidationError(f"Line '{spec}' must look like ITEM:QTY:PRICE, e.g. BOX-A:100:50.00")
    return PricedLine(code(parts[0], "Item code"), positive_int(parts[1], "Quantity"), Money.parse(parts[2]))


def receipt_line(spec: str) -> DocumentLine:
    """Parse "ITEM:QTY", e.g. "BOX-A:100"."""
    parts = (spec or "").split(":")
    if len(parts) != 2:
        raise ValidationError(f"Line '{spec}' must look like ITEM:QTY, e.g. BOX-A:100")
    return DocumentLine(code(parts[0], "Item code"), positive_int(parts[1], "Quantity"))
