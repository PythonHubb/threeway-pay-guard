"""Domain objects: suppliers and the three documents of a three-way match.

Inheritance: PurchaseOrder, GoodsReceipt and Invoice all extend Document.
Encapsulation: an Invoice keeps its status private and only changes it through
methods that check the allowed steps (a small state machine).
"""
from __future__ import annotations

import re

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from app.exceptions import InvalidStateError, ValidationError
from app.models.money import Money


# ----------------------------------------------------------------- supplier
_COMPANY_WORDS = {"ltd", "limited", "sti", "şti", "a", "ş", "as", "aş", "inc", "llc", "co",
                  "company", "corp", "gmbh", "san", "tic", "ve", "and"}


@dataclass
class Supplier:
    code: str
    name: str
    email: str = ""
    iban: str = ""
    bank_changed_on: date | None = None
    shared_iban_reason: str = ""   # set only when a manager authorised a shared bank account
    id: int | None = None

    def bank_changed_within(self, days: int, today: date) -> bool:
        """True if the bank account was changed less than `days` days ago (day `days` is free again)."""
        if self.bank_changed_on is None:
            return False
        return 0 <= (today - self.bank_changed_on).days < days

    def bank_hold_days_left(self, days: int, today: date) -> int:
        if not self.bank_changed_within(days, today):
            return 0
        return days - (today - self.bank_changed_on).days  # type: ignore[operator]

    @staticmethod
    def normalize_name(name: str) -> str:
        """'  Anadolu   PACKAGING Ltd. Şti.' -> 'anadolu packaging' (for duplicate checks).
        Removes punctuation and common company-type words so small differences don't hide a duplicate."""
        text = re.sub(r"[^\w\s]", " ", (name or "").casefold())
        words = [w for w in text.split() if w not in _COMPANY_WORDS]
        return " ".join(words)

    @staticmethod
    def normalize_email(email: str) -> str:
        return (email or "").strip().lower()


# -------------------------------------------------------------------- lines
@dataclass(frozen=True)
class DocumentLine:
    """One row of a document: which item and how many."""

    item_code: str
    quantity: int

    def __post_init__(self) -> None:
        if not self.item_code or not self.item_code.strip():
            raise ValidationError("Item code cannot be empty.")
        if not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValidationError(f"Quantity for {self.item_code} must be a whole number above 0.")


@dataclass(frozen=True)
class PricedLine(DocumentLine):
    """A line that also has a unit price (used by orders and invoices, not receipts)."""

    unit_price: Money = field(default_factory=Money.zero)
    description: str = ""

    @property
    def amount(self) -> Money:
        return self.unit_price.times(self.quantity)


# ---------------------------------------------------------------- documents
class Document(ABC):
    """Shared behaviour of every business document (abstract: never created directly)."""

    kind: str = "Document"  # class attribute, overridden by each subclass

    def __init__(self, number: str, doc_date: date, lines: list[DocumentLine], id: int | None = None):
        if not number or not number.strip():
            raise ValidationError(f"{self.kind} number cannot be empty.")
        if not lines:
            raise ValidationError(f"{self.kind} {number} needs at least one line.")
        codes = [line.item_code for line in lines]
        if len(codes) != len(set(codes)):
            raise ValidationError(f"{self.kind} {number} lists the same item twice.")
        self.number = number.strip().upper()
        self.doc_date = doc_date
        self._lines = list(lines)  # a fresh list per object (no shared class-level list)
        self.id = id

    @property
    def lines(self) -> tuple[DocumentLine, ...]:
        """Read-only view of the lines (a tuple cannot be changed from outside)."""
        return tuple(self._lines)

    def line_for(self, item_code: str) -> DocumentLine | None:
        return next((line for line in self._lines if line.item_code == item_code), None)

    def quantity_of(self, item_code: str) -> int:
        line = self.line_for(item_code)
        return line.quantity if line else 0

    @abstractmethod
    def summary(self) -> str:
        """One-line description; each document type writes its own (polymorphism)."""

    def __repr__(self) -> str:
        return f"<{self.kind} {self.number}>"


class PricedDocument(Document):
    """A document whose lines have prices, so it has a total."""

    @property
    def total(self) -> Money:
        total = Money.zero()
        for line in self._lines:
            total = total + line.amount  # type: ignore[attr-defined]
        return total


class PurchaseOrder(PricedDocument):
    kind = "Purchase order"

    def __init__(self, number: str, supplier_code: str, doc_date: date, lines: list[PricedLine], id: int | None = None):
        super().__init__(number, doc_date, lines, id)
        self.supplier_code = supplier_code

    def price_of(self, item_code: str) -> Money | None:
        line = self.line_for(item_code)
        return line.unit_price if isinstance(line, PricedLine) else None

    def summary(self) -> str:
        return f"{self.number}: {len(self._lines)} item(s) ordered for {self.total}"


class GoodsReceipt(Document):
    kind = "Goods receipt"

    def __init__(self, number: str, po_number: str, doc_date: date, lines: list[DocumentLine], id: int | None = None):
        super().__init__(number, doc_date, lines, id)
        self.po_number = po_number

    def summary(self) -> str:
        units = sum(line.quantity for line in self._lines)
        return f"{self.number}: {units} unit(s) received for {self.po_number}"


class InvoiceStatus(str, Enum):
    RECEIVED = "RECEIVED"            # entered, not checked yet ("Not checked")
    RECHECK = "RECHECK"              # data changed after the last check; must be checked again
    READY_TO_PAY = "READY_TO_PAY"    # all checks passed (or a valid manager approval covers it)
    NEEDS_APPROVAL = "NEEDS_APPROVAL"
    ON_HOLD = "ON_HOLD"
    REJECTED = "REJECTED"            # a manager rejected it; can only be reopened by a manager
    PAID = "PAID"

    @property
    def is_open(self) -> bool:
        """Open = can still be checked, changed or paid."""
        return self not in (InvoiceStatus.PAID, InvoiceStatus.REJECTED)


class Decision(str, Enum):
    """Result of a check. Each has a severity: the worst one wins."""

    PAY = "PAY"
    ASK_MANAGER = "ASK_MANAGER"
    HOLD = "HOLD"

    @property
    def severity(self) -> int:
        return {"PAY": 0, "ASK_MANAGER": 1, "HOLD": 2}[self.value]

    @property
    def label(self) -> str:
        return {"PAY": "PAY", "ASK_MANAGER": "ASK MANAGER", "HOLD": "HOLD"}[self.value]

    def status(self) -> InvoiceStatus:
        return {Decision.PAY: InvoiceStatus.READY_TO_PAY,
                Decision.ASK_MANAGER: InvoiceStatus.NEEDS_APPROVAL,
                Decision.HOLD: InvoiceStatus.ON_HOLD}[self]


def _build_transitions() -> dict:
    open_states = {s for s in InvoiceStatus if s.is_open}
    table = {s: open_states | {InvoiceStatus.REJECTED} for s in open_states}
    table[InvoiceStatus.READY_TO_PAY] = table[InvoiceStatus.READY_TO_PAY] | {InvoiceStatus.PAID}
    table[InvoiceStatus.REJECTED] = {InvoiceStatus.RECEIVED}  # only through reopen()
    table[InvoiceStatus.PAID] = set()                         # final
    return table


class Invoice(PricedDocument):
    kind = "Invoice"

    # Which status can move to which (the state machine). Class attribute shared by all invoices.
    _ALLOWED = _build_transitions()

    def __init__(self, number: str, supplier_invoice_no: str, supplier_code: str, po_number: str,
                 doc_date: date, lines: list[PricedLine], status: InvoiceStatus = InvoiceStatus.RECEIVED,
                 id: int | None = None):
        super().__init__(number, doc_date, lines, id)
        if not supplier_invoice_no or not supplier_invoice_no.strip():
            raise ValidationError("The supplier's own invoice number cannot be empty.")
        self.supplier_invoice_no = supplier_invoice_no.strip()
        self.supplier_code = supplier_code
        self.po_number = po_number
        self._status = InvoiceStatus(status)

    @staticmethod
    def normalize_number(number: str) -> str:
        """'ap-3301 ' and 'AP 3301' both become 'AP3301', so small typing differences can't hide a duplicate."""
        return "".join(ch for ch in (number or "").upper() if ch.isalnum())

    @property
    def status(self) -> InvoiceStatus:
        return self._status

    def _move_to(self, new_status: InvoiceStatus) -> None:
        if new_status not in self._ALLOWED[self._status]:
            raise InvalidStateError(
                f"Invoice {self.number} is {self._status.value}; it cannot become {new_status.value}.")
        self._status = new_status

    def _require_open(self, action: str) -> None:
        if self._status is InvoiceStatus.PAID:
            raise InvalidStateError(f"Invoice {self.number} is already paid; it cannot be {action}.")
        if self._status is InvoiceStatus.REJECTED:
            raise InvalidStateError(
                f"Invoice {self.number} was rejected by a manager; a manager must reopen it before it can be {action}.")

    def apply_decision(self, decision: Decision) -> None:
        """Set the status from a fresh check result (only while the invoice is open)."""
        self._require_open("checked")
        self._move_to(decision.status())

    def require_recheck(self) -> None:
        """Data behind the last decision changed: block payment until it is checked again."""
        if self._status.is_open:
            self._move_to(InvoiceStatus.RECHECK)

    def mark_rejected(self) -> None:
        self._require_open("rejected")
        self._move_to(InvoiceStatus.REJECTED)

    def reopen(self) -> None:
        if self._status is not InvoiceStatus.REJECTED:
            raise InvalidStateError(f"Only rejected invoices can be reopened ({self.number} is {self._status.value}).")
        self._move_to(InvoiceStatus.RECEIVED)

    def mark_paid(self) -> None:
        if self._status is not InvoiceStatus.READY_TO_PAY:
            raise InvalidStateError(
                f"Invoice {self.number} is {self._status.value}; only READY_TO_PAY invoices can be paid.")
        self._move_to(InvoiceStatus.PAID)

    def change_price(self, item_code: str, new_price: Money) -> Money:
        """Correct a unit price (the supplier sent a corrected bill). Returns the old price.

        Not allowed after payment or rejection. The invoice must be checked again afterwards.
        """
        self._require_open("changed")
        for i, line in enumerate(self._lines):
            if line.item_code == item_code:
                old = line.unit_price  # type: ignore[attr-defined]
                if old == new_price:
                    raise ValidationError(f"{item_code} already costs {new_price} on {self.number}.")
                self._lines[i] = PricedLine(line.item_code, line.quantity, new_price, line.description)  # type: ignore[attr-defined]
                self.require_recheck()
                return old
        raise ValidationError(f"Invoice {self.number} has no item {item_code}.")

    def summary(self) -> str:
        return f"{self.number} (supplier no. {self.supplier_invoice_no}): {self.total}, {self._status.value}"
