"""Business rules, tested through the same service the CLI and the web app use."""
from __future__ import annotations

import threading
from datetime import date

import pytest

from app.database.connection import Database
from app.database.seed import demo_iban
from app.exceptions import (DuplicateRecordError, InvalidStateError, PermissionDeniedError, ValidationError)
from app.models import InvoiceStatus, Money
from app.services import PayGuardService
from tests.conftest import FakeChannel, gr, line

S = InvoiceStatus


def status(svc, number):
    return svc.invoices.get(number).status


def new_order(svc, user, ordered, received, po="PO-1", price="10.00"):
    if not svc.suppliers.list_all():
        svc.add_supplier(user, "Test Supplier", "t@example.com", demo_iban(9))
    svc.create_purchase_order(user, "S-1", [line("ITEM", ordered, price)], po, date(2026, 11, 1))
    if received:
        svc.add_receipt(user, po, [gr("ITEM", received)], None, date(2026, 11, 2))


def bill(svc, user, qty, number, po="PO-1", price="10.00", supplier_no=None):
    svc.add_invoice(user, po, supplier_no or f"SUP-{number}", [line("ITEM", qty, price)], number, date(2026, 11, 3))
    return svc.match_invoice(user, number)


# ============================================================ 1. cumulative quantity
@pytest.mark.parametrize("ordered,received,billed,expected", [
    (100, 100, 100, S.READY_TO_PAY),
    (100, 100, 60, S.READY_TO_PAY),      # partial invoice is fine
    (100, 250, 250, S.ON_HOLD),          # the reported bug: over-delivery billed in full
    (100, 250, 100, S.READY_TO_PAY),     # extra goods arrived, but only the ordered amount is billed
    (100, 50, 100, S.ON_HOLD),           # billed more than arrived
    (100, 0, 10, S.ON_HOLD),             # nothing arrived yet
    (100, 100, 101, S.ON_HOLD),          # one unit too many
])
def test_quantity_table(svc, staff, ordered, received, billed, expected):
    new_order(svc, staff, ordered, received)
    o = bill(svc, staff, billed, "INV-A")
    assert o.invoice.status is expected


def test_over_billing_reports_money_at_risk(svc, staff):
    new_order(svc, staff, 100, 250)
    o = bill(svc, staff, 250, "INV-A")
    qty = next(r for r in o.result.results if r.code == "QUANTITY")
    assert qty.impact == Money.parse("1500.00")     # 150 extra units × 10.00 TL
    assert "over-delivery" in qty.reason


def test_quantity_is_cumulative_across_invoices(svc, staff):
    new_order(svc, staff, 100, 100)
    assert bill(svc, staff, 60, "INV-A").invoice.status is S.READY_TO_PAY
    assert bill(svc, staff, 40, "INV-B").invoice.status is S.READY_TO_PAY
    third = bill(svc, staff, 1, "INV-C")
    assert third.invoice.status is S.ON_HOLD
    assert "already billed 100" in third.result.main_reason


def test_the_reported_bug_250_received_twice_billed(svc, staff):
    """100 ordered, 250 received: first bill of 100 is fine, a second bill of 250 must be held."""
    new_order(svc, staff, 100, 250)
    assert bill(svc, staff, 100, "INV-A").invoice.status is S.READY_TO_PAY
    assert bill(svc, staff, 250, "INV-B").invoice.status is S.ON_HOLD


def test_rejected_invoice_does_not_count_as_billed(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")         # +3% -> needs approval
    svc.reject(manager, "INV-A", "Wrong price, supplier will re-bill")
    assert bill(svc, staff, 100, "INV-B").invoice.status is S.READY_TO_PAY


def test_manager_cannot_approve_away_a_quantity_hold(svc, staff, manager):
    new_order(svc, staff, 100, 250)
    bill(svc, staff, 250, "INV-A")
    with pytest.raises(InvalidStateError):
        svc.approve(manager, "INV-A", "Looks fine to me")
    assert status(svc, "INV-A") is S.ON_HOLD


def test_po_amendment_is_the_authorised_way(svc, staff, manager):
    new_order(svc, staff, 100, 250)
    bill(svc, staff, 250, "INV-A")
    with pytest.raises(PermissionDeniedError):
        svc.amend_purchase_order(staff, "PO-1", "ITEM", 250, "We decided to keep them")
    po, rechecked = svc.amend_purchase_order(manager, "PO-1", "ITEM", 250, "Extra boxes accepted by email")
    assert po.quantity_of("ITEM") == 250
    assert [o.invoice.status for o in rechecked] == [S.READY_TO_PAY]
    assert svc.audit.for_entity("purchase_order", "PO-1")[0]["event"] == "PO_AMENDED"


# =================================================================== 2. receipts
def test_over_delivery_is_recorded_flagged_and_order_unchanged(svc, staff):
    new_order(svc, staff, 100, 100)
    res = svc.add_receipt(staff, "PO-1", [gr("ITEM", 150)])
    assert res.warnings and "over-delivery of 150" in res.warnings[0]
    assert svc.orders.get("PO-1").quantity_of("ITEM") == 100
    assert svc.po_summary("PO-1")["items"][0]["over_delivered"] == 150
    assert any(a["risk_type"] == "OVERDELIVERY" for a in svc.alerts.repo.list(status="OPEN"))


def test_receipt_item_must_be_on_the_order(svc, staff):
    new_order(svc, staff, 100, 0)
    with pytest.raises(ValidationError):
        svc.add_receipt(staff, "PO-1", [gr("OTHER", 5)])
    assert svc.receipts.for_po("PO-1") == []


def test_new_receipt_rechecks_waiting_invoices(svc, staff):
    new_order(svc, staff, 100, 50)
    assert bill(svc, staff, 100, "INV-A").invoice.status is S.ON_HOLD
    res = svc.add_receipt(staff, "PO-1", [gr("ITEM", 50)])
    assert [o.invoice.number for o in res.rechecked] == ["INV-A"]
    assert status(svc, "INV-A") is S.READY_TO_PAY


def test_extra_receipt_holds_ready_invoice_if_now_wrong(svc, staff):
    """A receipt can also make things worse: re-check keeps the stored status honest."""
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A")
    bill(svc, staff, 100, "INV-B")                     # second full bill -> HOLD
    assert status(svc, "INV-B") is S.ON_HOLD
    svc.add_receipt(staff, "PO-1", [gr("ITEM", 100)])  # more goods arrive, still only 100 ordered
    assert status(svc, "INV-B") is S.ON_HOLD


# ======================================================== 3. price and approvals
@pytest.mark.parametrize("price,expected", [("10.20", S.READY_TO_PAY),   # +2.0% is still fine
                                            ("10.21", S.NEEDS_APPROVAL),
                                            ("10.50", S.NEEDS_APPROVAL),  # +5.0%
                                            ("10.51", S.ON_HOLD)])
def test_price_tolerance_boundaries(svc, staff, price, expected):
    new_order(svc, staff, 100, 100)
    assert bill(svc, staff, 100, "INV-A", price=price).invoice.status is expected


@pytest.mark.parametrize("price,expected", [("1020.05", S.NEEDS_APPROVAL),  # +2.005%: over 2%, not rounded down
                                            ("1050.04", S.ON_HOLD)])        # +5.004%: over 5%
def test_price_limits_use_the_unrounded_percent(svc, staff, price, expected):
    new_order(svc, staff, 1, 1, price="1000.00")
    assert bill(svc, staff, 1, "INV-A", price=price).invoice.status is expected


def test_staff_cannot_approve(svc, staff):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    with pytest.raises(PermissionDeniedError):
        svc.approve(staff, "INV-A", "I approve it myself")


def test_approval_needs_a_reason_and_records_the_manager(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    with pytest.raises(ValidationError):
        svc.approve(manager, "INV-A", "")
    o = svc.approve(manager, "INV-A", "Price rise agreed on the phone")
    assert o.invoice.status is S.READY_TO_PAY and o.result.approved_by == "Ayşe Demir"
    events = [e["event"] for e in svc.audit.for_entity("invoice", "INV-A")]
    assert "APPROVED" in events


def test_approval_survives_a_repeated_check(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    svc.approve(manager, "INV-A", "Price rise agreed on the phone")
    again = svc.match_invoice(staff, "INV-A")
    assert again.invoice.status is S.READY_TO_PAY and not again.approval_invalidated
    with pytest.raises(InvalidStateError):     # can't approve twice
        svc.approve(manager, "INV-A", "Second approval attempt")


def test_price_change_invalidates_approval(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    svc.approve(manager, "INV-A", "Price rise agreed on the phone")
    o = svc.change_invoice_price(staff, "INV-A", "ITEM", Money.parse("10.40"), "Supplier sent new bill", "SUP-A-R1")
    assert o.approval_invalidated
    assert o.invoice.status is S.NEEDS_APPROVAL
    hist = svc.approvals.history(svc.invoices.get("INV-A").id)
    assert hist[0]["invalidated_at"] is not None


def test_price_change_needs_reason_and_is_audited(svc, staff):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A")
    with pytest.raises(ValidationError):
        svc.change_invoice_price(staff, "INV-A", "ITEM", Money.parse("11.00"), "")
    o = svc.change_invoice_price(staff, "INV-A", "ITEM", Money.parse("11.00"), "Corrected bill received", "R-2")
    assert o.invoice.status is S.ON_HOLD                 # +10% -> re-checked at once
    ev = svc.audit.for_entity("invoice", "INV-A")
    price_ev = next(e for e in ev if e["event"] == "PRICE_CHANGED")
    assert "10.00" in price_ev["old_value"] and "11.00" in price_ev["new_value"]
    assert "R-2" in price_ev["reason"] and price_ev["username"] == "staff"


def test_rejection_is_persistent_and_reopen_needs_manager(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    svc.reject(manager, "INV-A", "Not agreed with supplier")
    with pytest.raises(InvalidStateError):
        svc.match_invoice(staff, "INV-A")
    with pytest.raises(InvalidStateError):
        svc.pay(staff, "INV-A")
    with pytest.raises(PermissionDeniedError):
        svc.reopen(staff, "INV-A", "Please reopen")
    assert svc.reopen(manager, "INV-A", "Supplier explained the price").status is S.RECEIVED
    assert svc.match_invoice(staff, "INV-A").invoice.status is S.NEEDS_APPROVAL


# ================================================================ 4. bank change
def test_bank_change_holds_open_invoices_at_once(svc, staff, manager, clock):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 50, "INV-A")
    bill(svc, staff, 50, "INV-B")
    svc.pay(staff, "INV-A", "EFT-1")
    _, outcomes = svc.change_supplier_bank(staff, "S-1", demo_iban(77), "Supplier letter, confirmed by phone")
    assert [o.invoice.number for o in outcomes] == ["INV-B"]
    assert status(svc, "INV-B") is S.ON_HOLD
    assert status(svc, "INV-A") is S.PAID                   # paid history is untouched
    with pytest.raises(InvalidStateError):
        svc.approve(manager, "INV-B", "Manager overrides hold")
    change = svc.suppliers.bank_changes(svc.suppliers.get("S-1").id)[0]
    assert change["old_iban"] == demo_iban(9) and change["new_iban"] == demo_iban(77)


@pytest.mark.parametrize("days,expected", [(13, S.ON_HOLD), (14, S.READY_TO_PAY), (15, S.READY_TO_PAY)])
def test_bank_hold_ends_after_14_days(svc, staff, clock, days, expected):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A")
    svc.change_supplier_bank(staff, "S-1", demo_iban(77), "Supplier letter, confirmed by phone")
    clock.advance(days)
    svc.recheck_all(staff)
    assert status(svc, "INV-A") is expected


def test_payment_is_refused_while_bank_hold(svc, staff):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A")
    svc.change_supplier_bank(staff, "S-1", demo_iban(77), "Supplier letter, confirmed by phone")
    with pytest.raises(InvalidStateError):
        svc.pay(staff, "INV-A")


def test_bank_change_needs_reason_and_valid_iban(svc, staff):
    new_order(svc, staff, 100, 100)
    with pytest.raises(ValidationError):
        svc.change_supplier_bank(staff, "S-1", demo_iban(77), "")
    with pytest.raises(ValidationError):
        svc.change_supplier_bank(staff, "S-1", "TR110006400000999888777666", "Supplier letter")


# ==================================================================== 5. suppliers
def test_supplier_codes_are_generated(svc, staff):
    a = svc.add_supplier(staff, "First Co", "", demo_iban(1))
    b = svc.add_supplier(staff, "Second Co", "", demo_iban(2))
    assert (a.code, b.code) == ("S-1", "S-2")


@pytest.mark.parametrize("name,email,iban", [
    ("anadolu  PACKAGING ltd. şti.", "", ""),        # same name, different spelling
    ("Brand New Name", "A@Example.com", ""),         # same email
])
def test_duplicate_supplier_is_blocked(svc, staff, name, email, iban):
    svc.add_supplier(staff, "Anadolu Packaging", "a@example.com", demo_iban(1))
    with pytest.raises(DuplicateRecordError):
        svc.add_supplier(staff, name, email, iban)


def test_similar_supplier_gives_warning(svc, staff):
    svc.add_supplier(staff, "Anadolu Packaging", "a@example.com", demo_iban(1))
    found = svc.find_similar_suppliers("Anadolu Packing")
    assert found and not found[0]["exact"]


def test_shared_iban_needs_manager_and_reason(svc, staff, manager):
    svc.add_supplier(staff, "First Co", "", demo_iban(1))
    with pytest.raises(DuplicateRecordError):
        svc.add_supplier(staff, "Second Co", "", demo_iban(1))
    with pytest.raises(PermissionDeniedError):
        svc.add_supplier(staff, "Second Co", "", demo_iban(1), "Same group company")
    s = svc.add_supplier(manager, "Second Co", "", demo_iban(1), "Same group company, one account")
    assert s.shared_iban_reason


def test_invalid_iban_is_refused(svc, staff):
    with pytest.raises(ValidationError):
        svc.add_supplier(staff, "Bad Bank Co", "", "TR110006400000999888777666")


# ============================================================== 6. duplicates
def test_duplicate_supplier_invoice_number_is_blocked(svc, staff):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 50, "INV-A", supplier_no="AP-0042")
    assert svc.check_supplier_invoice_number("PO-1", "ap 0042")     # early warning, normalised
    with pytest.raises(DuplicateRecordError):
        svc.add_invoice(staff, "PO-1", "AP-0042", [line("ITEM", 50, "10.00")], "INV-B")
    assert len(svc.invoices.list()) == 1


def test_duplicate_with_reason_is_saved_on_hold(svc, staff):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 50, "INV-A", supplier_no="AP-0042")
    inv = svc.add_invoice(staff, "PO-1", "AP-0042", [line("ITEM", 50, "10.00")], "INV-B",
                          duplicate_reason="Supplier re-sent with new date")
    assert inv.status is S.ON_HOLD
    assert status(svc, "INV-A") is S.READY_TO_PAY      # only the later copy is flagged


def test_same_amount_is_flagged_even_when_the_earlier_invoice_is_on_hold(svc, staff):
    new_order(svc, staff, 10, 0, po="PO-1")                 # nothing received yet -> INV-A is held
    new_order(svc, staff, 10, 10, po="PO-2")
    assert bill(svc, staff, 10, "INV-A", po="PO-1").invoice.status is S.ON_HOLD
    b = bill(svc, staff, 10, "INV-B", po="PO-2")            # same supplier, same total, other number
    assert b.invoice.status is S.ON_HOLD
    assert "DUPLICATE_AMOUNT" in {r.code for r in b.result.problems}
    svc.add_receipt(staff, "PO-1", [gr("ITEM", 10)])        # INV-A's goods arrive
    assert status(svc, "INV-A") is S.READY_TO_PAY           # the original stays payable
    assert status(svc, "INV-B") is S.ON_HOLD                # the later copy is still held


def test_invoice_item_must_be_on_order_and_nothing_is_half_saved(svc, staff):
    new_order(svc, staff, 100, 100)
    with pytest.raises(ValidationError):
        svc.add_invoice(staff, "PO-1", "X-1", [line("ITEM", 10, "10.00"), line("GHOST", 1, "1.00")], "INV-A")
    assert svc.invoices.list() == []


# =================================================================== 7. payment
def test_payment_is_recorded_once(ready_invoice, staff):
    svc = ready_invoice
    svc.pay(staff, "INV-1", "EFT-55")
    p = svc.approvals.payment(svc.invoices.get("INV-1").id)
    assert p["amount_kurus"] == 500000 and p["reference"] == "EFT-55" and p["paid_by"] == "Can Yılmaz"
    with pytest.raises(InvalidStateError):
        svc.pay(staff, "INV-1")


def test_payment_rechecks_data_first(ready_invoice, staff):
    svc = ready_invoice
    # simulate data changing behind the app's back (e.g. a receipt corrected directly in the DB)
    with svc.db.transaction():
        svc.db.conn.execute("UPDATE receipt_lines SET quantity = 40")
    with pytest.raises(InvalidStateError, match="Payment refused"):
        svc.pay(staff, "INV-1")
    assert status(svc, "INV-1") is S.ON_HOLD


def test_two_payments_at_the_same_time_only_one_wins(ready_invoice, settings, staff):
    errors, wins = [], []

    def worker():
        s = PayGuardService(Database(settings.db_path), settings, channels=[], today=ready_invoice.today)
        try:
            s.pay(staff, "INV-1")
            wins.append(1)
        except InvalidStateError as exc:
            errors.append(str(exc))
        finally:
            s.db.close()

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(wins) == 1 and len(errors) == 3
    rows = ready_invoice.db.conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0]
    assert rows == 1


def test_not_checked_invoice_cannot_be_paid(box_order, staff):
    box_order.add_invoice(staff, "PO-118", "AP-9", [line("BOX-A", 10, "50.00")], "INV-9")
    with pytest.raises(InvalidStateError):
        box_order.pay(staff, "INV-9")


# ===================================================================== 8. alerts
def test_repeated_check_does_not_duplicate_alerts(svc, staff, channel):
    new_order(svc, staff, 100, 50)
    first = bill(svc, staff, 100, "INV-A")
    second = svc.match_invoice(staff, "INV-A")
    assert first.new_alert and not second.new_alert
    assert len(channel.sent) == 1
    assert len(svc.alerts.repo.list("INV-A", "OPEN")) == 1


def test_alert_is_resolved_when_problem_is_fixed(svc, staff):
    new_order(svc, staff, 100, 50)
    bill(svc, staff, 100, "INV-A")
    svc.add_receipt(staff, "PO-1", [gr("ITEM", 50)])
    assert svc.alerts.repo.list("INV-A", "OPEN") == []
    assert svc.alerts.repo.list("INV-A", "RESOLVED")[0]["resolution"]


def test_failed_delivery_is_recorded_as_failed(settings, clock, staff):
    svc = PayGuardService(Database(settings.db_path), settings, channels=[FakeChannel(fail=True)], today=clock)
    new_order(svc, staff, 100, 50)
    o = bill(svc, staff, 100, "INV-A")
    assert [d.status for d in o.deliveries] == ["FAILED"]
    stored = svc.alerts.repo.list("INV-A")[0]["deliveries"]
    assert stored[0]["status"] == "FAILED"
    svc.db.close()


def test_no_channel_configured_never_claims_sent(settings, clock, staff):
    from app.notifications import EmailChannel, TelegramChannel
    svc = PayGuardService(Database(settings.db_path), settings,
                          channels=[TelegramChannel("", ""), EmailChannel("", 587, "", "", "")], today=clock)
    new_order(svc, staff, 100, 50)
    o = bill(svc, staff, 100, "INV-A")
    assert {d.status for d in o.deliveries} == {"NOT_CONFIGURED"}
    svc.db.close()


def test_notification_timeouts_are_short():
    from app.notifications import EmailChannel, TelegramChannel
    assert TelegramChannel("t", "c")._timeout == 3.0      # a click never waits long for a slow network
    assert EmailChannel("h", 587, "u", "p", "to")._timeout == 3.0


# ======================================================================= 9. audit
def test_every_action_is_audited_with_user(svc, staff, manager):
    new_order(svc, staff, 100, 100)
    bill(svc, staff, 100, "INV-A", price="10.30")
    svc.approve(manager, "INV-A", "Price rise agreed on the phone")
    svc.pay(staff, "INV-A", "EFT-9")
    events = {(e["event"], e["username"]) for e in svc.audit.for_entity("invoice", "INV-A")}
    assert {("INVOICE_CREATED", "staff"), ("APPROVED", "manager"), ("PAID", "staff")} <= events
