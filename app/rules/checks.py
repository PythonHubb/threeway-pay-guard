"""The business rules. Each rule is one class with the same `run()` method.

Abstraction: MatchCheck says WHAT a rule does (look at the documents, give a decision).
Polymorphism: the engine calls check.run(context) on every rule without knowing which rule it is.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from app.config import Settings
from app.models import Decision, GoodsReceipt, Invoice, InvoiceStatus, Money, PurchaseOrder, Supplier


@dataclass(frozen=True)
class CheckResult:
    """What one rule found. `code` is a stable name used to avoid duplicate alerts."""

    check_name: str
    decision: Decision
    reason: str
    next_step: str = ""
    code: str = ""
    impact: Money = Money(0)  # money at risk if this problem is ignored


@dataclass
class MatchContext:
    """Everything a rule may need to look at, loaded once from the database."""

    invoice: Invoice
    purchase_order: PurchaseOrder
    receipts: list[GoodsReceipt]
    supplier: Supplier
    other_invoices: list[Invoice] = field(default_factory=list)     # same supplier, not this one
    po_invoices: list[Invoice] = field(default_factory=list)        # same PO: entered earlier, or already paid
    suppliers_with_same_iban: list[Supplier] = field(default_factory=list)
    today: date = field(default_factory=date.today)

    def received_quantity(self, item_code: str) -> int:
        return sum(r.quantity_of(item_code) for r in self.receipts)

    def already_billed(self, item_code: str) -> int:
        """Quantity of this item on OTHER invoices of the same PO that still count (paid or open).
        Rejected invoices are ignored: a manager said they will not be paid."""
        return sum(i.quantity_of(item_code) for i in self.po_invoices if i.status is not InvoiceStatus.REJECTED)


class MatchCheck(ABC):
    """Base class (abstract) for every rule."""

    name: str = "check"
    code: str = "CHECK"

    def __init__(self, settings: Settings):
        self.settings = settings

    @abstractmethod
    def run(self, ctx: MatchContext) -> CheckResult:
        """Look at the documents and return PAY, ASK_MANAGER or HOLD with a reason."""

    def _ok(self, reason: str) -> CheckResult:
        return CheckResult(self.name, Decision.PAY, reason, code=self.code)

    def _result(self, decision: Decision, reason: str, next_step: str, impact: Money = Money(0),
                code: str | None = None) -> CheckResult:
        return CheckResult(self.name, decision, reason, next_step, code or self.code, impact)


class QuantityCheck(MatchCheck):
    """Rule 1: a real THREE-way quantity match, item by item.

    For every item the invoice may only bill what was ORDERED (purchase order) AND RECEIVED
    (goods receipts), minus what OTHER invoices of the same order already billed:

        payable quantity = min(ordered, received) - already billed on other invoices

    Billing more than that is HOLD. Partial invoices (billing less) are allowed: the rest stays open.
    Over-delivery (received > ordered) is never payable without an authorised PO amendment.
    """

    name = "Quantity"
    code = "QUANTITY"

    def run(self, ctx: MatchContext) -> CheckResult:
        problems: list[str] = []
        impact = Money.zero()
        notes: list[str] = []
        for line in ctx.invoice.lines:
            item = line.item_code
            ordered = ctx.purchase_order.quantity_of(item)
            received = ctx.received_quantity(item)
            earlier = ctx.already_billed(item)
            price = line.unit_price  # type: ignore[attr-defined]
            if ordered == 0:
                problems.append(f"{item} is not on {ctx.purchase_order.number}")
                impact = impact + price.times(line.quantity)
                continue
            if received == 0:
                problems.append(f"{item}: nothing received yet, {line.quantity} billed")
                impact = impact + price.times(line.quantity)
                continue
            total_billed = earlier + line.quantity
            payable = min(ordered, received)
            if total_billed > payable:
                extra = total_billed - payable
                parts = [f"{item}: ordered {ordered}, received {received}"]
                if earlier:
                    parts.append(f"already billed {earlier} on other invoices")
                parts.append(f"billed {line.quantity} now -> {extra} unit(s) not authorised")
                if received > ordered:
                    parts.append(f"(over-delivery of {received - ordered})")
                problems.append(", ".join(parts))
                impact = impact + price.times(min(extra, line.quantity))
            elif received > ordered:
                notes.append(f"{item}: {received - ordered} extra unit(s) delivered but not billed")
            elif total_billed < payable:
                notes.append(f"{item}: partial invoice ({total_billed} of {payable} billed so far)")
        if problems:
            return self._result(Decision.HOLD, "; ".join(problems) + f". {impact} at risk.",
                                "Do not pay. Ask the supplier for a corrected invoice, or a manager must amend "
                                "the purchase order if more goods were really ordered.", impact)
        base = "Ordered, received and billed quantities match"
        return self._ok(base + (f" ({'; '.join(notes)})." if notes else "."))


class PriceToleranceCheck(MatchCheck):
    """Rule 2: the billed unit price must be close to the agreed (PO) price.

    up to 2% above  -> PAY
    2% to 5% above  -> ASK MANAGER
    more than 5%    -> HOLD
    """

    name = "Price"
    code = "PRICE"

    def run(self, ctx: MatchContext) -> CheckResult:
        worst_pct = Decimal("-100")
        worst_item = ""
        extra = Money.zero()
        for line in ctx.invoice.lines:
            po_price = ctx.purchase_order.price_of(line.item_code)
            if po_price is None:
                continue  # QuantityCheck already reports items that are not on the PO
            if line.unit_price > po_price:  # type: ignore[attr-defined]
                extra = extra + (line.unit_price - po_price).times(line.quantity)  # type: ignore[attr-defined]
            pct = line.unit_price.percent_above(po_price, exact=True)  # type: ignore[attr-defined]
            if pct > worst_pct:
                worst_pct, worst_item = pct, line.item_code
                shown = line.unit_price.percent_above(po_price)  # type: ignore[attr-defined]  # rounded, display only
        if worst_item == "":
            return self._ok("No priced items to compare.")
        ok = Decimal(str(self.settings.price_ok_percent))
        limit = Decimal(str(self.settings.price_approval_percent))
        where = f"{worst_item} is {shown}% above {ctx.purchase_order.number}, {extra} extra"
        if worst_pct <= ok:
            return self._ok(f"Prices are within {ok}% of the order ({worst_item}: {shown}%).")
        if worst_pct <= limit:
            return self._result(Decision.ASK_MANAGER, f"Price of {where} (limit {ok}%).",
                                "A manager should approve or reject the higher price.", extra)
        return self._result(Decision.HOLD, f"Price of {where} (limit {limit}%).",
                            "Ask the supplier for a corrected invoice before paying.", extra)


class DuplicateCheck(MatchCheck):
    """Rule 3: never pay the same bill twice.

    Confirmed duplicate: same supplier + same supplier invoice number (after normalising).
    Suspicious duplicate: same supplier + same total within 7 days.
    """

    name = "Duplicate"
    code = "DUPLICATE"

    @staticmethod
    def _entered_before(other: Invoice, inv: Invoice) -> bool:
        """Only the LATER copy is flagged, so the original invoice stays payable."""
        return inv.id is None or other.id is None or other.id < inv.id

    def run(self, ctx: MatchContext) -> CheckResult:
        inv = ctx.invoice
        mine = Invoice.normalize_number(inv.supplier_invoice_no)
        for other in ctx.other_invoices:
            if other.number == inv.number or not self._entered_before(other, inv):
                continue  # never a duplicate of itself, or of a copy entered after it
            if Invoice.normalize_number(other.supplier_invoice_no) == mine:
                return self._result(Decision.HOLD,
                                    f"Confirmed duplicate: supplier invoice no. {inv.supplier_invoice_no} is "
                                    f"already entered as {other.number}.",
                                    f"Compare with {other.number}; do not pay twice.", inv.total, "DUPLICATE_NUMBER")
        for other in ctx.other_invoices:
            if (other.number == inv.number or not self._entered_before(other, inv)
                    or other.status is InvoiceStatus.REJECTED):  # a held original still counts
                continue
            close = abs((other.doc_date - inv.doc_date).days) <= self.settings.duplicate_window_days
            if other.total == inv.total and close:
                return self._result(Decision.HOLD,
                                    f"Suspicious: same amount ({inv.total}) as {other.number} within "
                                    f"{self.settings.duplicate_window_days} days.",
                                    f"Check with the supplier whether {inv.number} is a duplicate of {other.number}.",
                                    inv.total, "DUPLICATE_AMOUNT")
        return self._ok("No earlier invoice looks like this one.")


class BankChangeCheck(MatchCheck):
    """Rule 4: a recent bank account change is a common fraud trick -> 14-day security hold.
    A manager approval can NOT bypass this hold."""

    name = "Bank account"
    code = "BANK_CHANGE"

    def run(self, ctx: MatchContext) -> CheckResult:
        s = ctx.supplier
        days = self.settings.bank_change_days
        if s.bank_changed_within(days, ctx.today):
            ago = (ctx.today - s.bank_changed_on).days  # type: ignore[operator]
            left = s.bank_hold_days_left(days, ctx.today)
            return self._result(Decision.HOLD,
                                f"{s.name} changed its bank account {ago} day(s) ago. Security hold: "
                                f"{left} day(s) left (until {s.bank_changed_on + timedelta(days=days)}).",  # type: ignore[operator]
                                "Call the supplier on a known phone number to confirm the new account.",
                                ctx.invoice.total)
        return self._ok("Bank account has not changed in the last "
                        f"{days} days.")


class SharedBankAccountCheck(MatchCheck):
    """Rule 5: two different suppliers with the same IBAN is a fraud risk unless a manager documented why."""

    name = "Shared IBAN"
    code = "SHARED_IBAN"

    def run(self, ctx: MatchContext) -> CheckResult:
        others = [s for s in ctx.suppliers_with_same_iban if s.code != ctx.supplier.code]
        if not others:
            return self._ok("No other supplier uses this bank account.")
        names = ", ".join(f"{s.name} ({s.code})" for s in others)
        if ctx.supplier.shared_iban_reason:
            return self._ok(f"Shared bank account with {names} authorised: {ctx.supplier.shared_iban_reason}")
        return self._result(Decision.HOLD, f"{ctx.supplier.name} uses the same IBAN as {names}.",
                            "Verify the bank account with both suppliers. A manager can record an authorised "
                            "exception if the shared account is legitimate.", ctx.invoice.total)


class LargePaymentCheck(MatchCheck):
    """Rule 6: very large payments always need a manager."""

    name = "Amount"
    code = "LARGE_AMOUNT"

    def run(self, ctx: MatchContext) -> CheckResult:
        limit = Money(self.settings.large_payment_limit_kurus)
        if ctx.invoice.total > limit:
            return self._result(Decision.ASK_MANAGER, f"Total {ctx.invoice.total} is above the {limit} limit.",
                                "A manager must approve large payments.")
        return self._ok(f"Total is under the {limit} limit.")


def default_checks(settings: Settings) -> list[MatchCheck]:
    """The rules used by the app, in the order they are shown."""
    return [QuantityCheck(settings), PriceToleranceCheck(settings), DuplicateCheck(settings),
            BankChangeCheck(settings), SharedBankAccountCheck(settings), LargePaymentCheck(settings)]
