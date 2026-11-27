"""Unit tests for the domain objects (no database)."""
from datetime import date

import pytest

from app import validators as v
from app.exceptions import InvalidStateError, PermissionDeniedError, ValidationError
from app.models import Decision, Invoice, InvoiceStatus, Money, PricedLine, Supplier
from app.models.user import Permission, Role, User


def make_invoice() -> Invoice:
    return Invoice("INV-1", "AP-1", "S-1", "PO-1", date(2026, 11, 1), [PricedLine("BOX-A", 10, Money.parse("5.00"))])


# ------------------------------------------------------------------ money
def test_money_is_exact_in_kurus():
    assert Money.parse("0.10") + Money.parse("0.20") == Money.parse("0.30")
    assert Money.parse("50.00").times(3) == Money.parse("150.00")
    assert str(Money.parse("1234.5")) == "1,234.50 TL"


def test_money_rejects_bad_text():
    with pytest.raises(ValidationError):
        Money.parse("abc")


def test_money_rejects_huge_amounts():
    with pytest.raises(ValidationError):
        Money.parse("1e30")          # would overflow SQLite's INTEGER and crash the request


# ------------------------------------------------------- invoice life cycle
def test_new_invoice_is_not_checked():
    assert make_invoice().status is InvoiceStatus.RECEIVED


@pytest.mark.parametrize("decision,status", [(Decision.PAY, InvoiceStatus.READY_TO_PAY),
                                             (Decision.ASK_MANAGER, InvoiceStatus.NEEDS_APPROVAL),
                                             (Decision.HOLD, InvoiceStatus.ON_HOLD)])
def test_decision_sets_status(decision, status):
    inv = make_invoice()
    inv.apply_decision(decision)
    assert inv.status is status


def test_only_ready_invoice_can_be_paid():
    inv = make_invoice()
    with pytest.raises(InvalidStateError):
        inv.mark_paid()
    inv.apply_decision(Decision.PAY)
    inv.mark_paid()
    assert inv.status is InvoiceStatus.PAID


def test_paid_invoice_is_final():
    inv = make_invoice()
    inv.apply_decision(Decision.PAY)
    inv.mark_paid()
    for action in (lambda: inv.apply_decision(Decision.PAY), inv.mark_rejected,
                   lambda: inv.change_price("BOX-A", Money.parse("6.00"))):
        with pytest.raises(InvalidStateError):
            action()
    inv.require_recheck()          # does nothing on a closed invoice
    assert inv.status is InvoiceStatus.PAID


def test_price_change_requires_recheck_and_returns_old_price():
    inv = make_invoice()
    inv.apply_decision(Decision.PAY)
    old = inv.change_price("BOX-A", Money.parse("6.00"))
    assert old == Money.parse("5.00")
    assert inv.status is InvoiceStatus.RECHECK
    with pytest.raises(InvalidStateError):
        inv.mark_paid()


def test_rejected_invoice_stays_rejected_until_reopened():
    inv = make_invoice()
    inv.apply_decision(Decision.ASK_MANAGER)
    inv.mark_rejected()
    with pytest.raises(InvalidStateError):
        inv.apply_decision(Decision.PAY)
    inv.reopen()
    assert inv.status is InvoiceStatus.RECEIVED


def test_status_cannot_be_set_from_outside():
    inv = make_invoice()
    with pytest.raises(AttributeError):
        inv.status = InvoiceStatus.PAID  # type: ignore[misc]


def test_invoice_number_normalisation():
    assert Invoice.normalize_number(" ap-0042 ") == Invoice.normalize_number("AP 0042")


# -------------------------------------------------------------------- roles
def test_staff_cannot_approve_but_manager_can():
    staff = User("s", "Staff", Role.STAFF)
    boss = User("m", "Boss", Role.MANAGER)
    assert staff.can(Permission.RUN_CHECKS) and not staff.can(Permission.APPROVE_INVOICES)
    with pytest.raises(PermissionDeniedError):
        staff.require(Permission.APPROVE_INVOICES)
    boss.require(Permission.APPROVE_INVOICES)
    assert boss.is_manager and not staff.is_manager


# ------------------------------------------------------------ validation
def test_iban_checksum():
    assert v.iban("TR33 0006 1005 1978 6457 8413 26") == "TR330006100519786457841326"
    with pytest.raises(ValidationError):
        v.iban("TR110006400000999888777666")   # right length, wrong check digits
    with pytest.raises(ValidationError):
        v.iban("TR3300061005")                 # too short


def test_generated_demo_ibans_are_valid():
    good = v.iban_with_checksum("TR", "0009900000000000000001")
    assert v.iban(good) == good


def test_quantity_has_an_upper_limit():
    assert v.receipt_line(f"BOX-A:{v.MAX_QUANTITY}").quantity == v.MAX_QUANTITY
    huge = "1" + "0" * 30            # would overflow SQLite's INTEGER and crash the request
    for parse in (lambda: v.receipt_line(f"BOX-A:{huge}"), lambda: v.priced_line(f"BOX-A:{huge}:1.00"),
                  lambda: v.receipt_line(f"BOX-A:{v.MAX_QUANTITY + 1}")):
        with pytest.raises(ValidationError):
            parse()


def test_reason_must_be_meaningful():
    with pytest.raises(ValidationError):
        v.reason("ok")
    assert v.reason("  Price agreed  ") == "Price agreed"


@pytest.mark.parametrize("a,b", [("Anadolu Packaging Ltd. Şti.", "anadolu  PACKAGING"),
                                 ("Anadolu-Packaging A.Ş.", "Anadolu Packaging")])
def test_supplier_name_normalisation(a, b):
    assert Supplier.normalize_name(a) == Supplier.normalize_name(b)


def test_bank_hold_boundaries():
    s = Supplier("S-1", "X", bank_changed_on=date(2026, 11, 1))
    assert s.bank_changed_within(14, date(2026, 11, 14))       # day 13: held
    assert s.bank_hold_days_left(14, date(2026, 11, 14)) == 1
    assert not s.bank_changed_within(14, date(2026, 11, 15))   # day 14: free
    assert not s.bank_changed_within(14, date(2026, 11, 16))   # day 15: free
