"""Application services: the ONE place the CLI and the web API both call.

Services check the user's permission, load objects through repositories, ask the rules to decide,
save everything in one transaction, keep alerts in sync and send notifications. No SQL, no printing.
"""
from __future__ import annotations

import hashlib
from difflib import SequenceMatcher
import json
from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from app import validators as v
from app.config import Settings
from app.database.connection import Database
from app.exceptions import DuplicateRecordError, InvalidStateError, ValidationError
from app.models import (Decision, DocumentLine, GoodsReceipt, Invoice, InvoiceStatus, Money, PricedLine,
                        PurchaseOrder, Supplier)
from app.models.user import Permission, User
from app.notifications import AlertMessage, DeliveryResult, NotificationChannel, channels_from_settings
from app.repositories import (AlertData, ApprovalRepository, AuditRepository, GoodsReceiptRepository,
                              InvoiceRepository, PurchaseOrderRepository, SupplierRepository)
from app.rules import MatchContext, MatchEngine, MatchResult, default_checks
from app.services.alert_service import AlertService, NewAlert

_SEVERITY = {Decision.HOLD: "HIGH", Decision.ASK_MANAGER: "MEDIUM"}


@dataclass
class MatchOutcome:
    """What `match_invoice` returns to the CLI or the web page."""

    invoice: Invoice
    supplier: Supplier
    result: MatchResult
    alert: AlertMessage | None = None             # the main problem (shown even if the alert already existed)
    new_alert: bool = False                       # False = an open alert for this risk already existed
    deliveries: list[DeliveryResult] = field(default_factory=list)
    approval_invalidated: bool = False


@dataclass
class ReceiptOutcome:
    receipt: GoodsReceipt
    warnings: list[str]
    rechecked: list[MatchOutcome]


class PayGuardService:
    def __init__(self, db: Database, settings: Settings,
                 channels: list[NotificationChannel] | None = None,
                 today: Callable[[], date] = date.today):
        self.db = db
        self.settings = settings
        self.suppliers = SupplierRepository(db)
        self.orders = PurchaseOrderRepository(db)
        self.receipts = GoodsReceiptRepository(db)
        self.invoices = InvoiceRepository(db)
        self.approvals = ApprovalRepository(db)
        self.audit = AuditRepository(db)
        self.engine = MatchEngine(default_checks(settings))
        self.alerts = AlertService(db, channels if channels is not None else channels_from_settings(settings))
        self.today = today

    @property
    def channels(self) -> list[NotificationChannel]:
        return self.alerts.channels

    @channels.setter
    def channels(self, value: list[NotificationChannel]) -> None:
        self.alerts.channels = value

    # =================================================================== suppliers
    def find_similar_suppliers(self, name: str = "", email: str = "", iban: str = "") -> list[dict]:
        """Possible duplicates, for warnings in the form. Exact = would be blocked; similar = only a warning."""
        n_name, n_email, n_iban = Supplier.normalize_name(name), Supplier.normalize_email(email), v.normalize_iban(iban)
        found = []
        for s in self.suppliers.list_all():
            reasons, exact = [], False
            s_name = Supplier.normalize_name(s.name)
            if n_name and s_name == n_name:
                reasons.append("same company name"); exact = True
            elif n_name and len(n_name) >= 4 and (n_name in s_name or s_name in n_name
                                                 or SequenceMatcher(None, n_name, s_name).ratio() >= 0.85):
                reasons.append("similar company name")
            if n_email and Supplier.normalize_email(s.email) == n_email:
                reasons.append("same email"); exact = True
            if n_iban and s.iban == n_iban:
                reasons.append("same IBAN")   # not blocked: a manager may allow it with a reason
            if reasons:
                found.append({"code": s.code, "name": s.name, "email": s.email, "iban": s.iban,
                              "reasons": reasons, "exact": exact})
        return found

    def _check_iban_free(self, actor: User, iban: str, own_code: str | None, shared_reason: str) -> list[Supplier]:
        others = [s for s in self.suppliers.with_iban(iban) if s.code != own_code]
        if others and not shared_reason:
            names = ", ".join(f"{s.name} ({s.code})" for s in others)
            raise DuplicateRecordError(
                f"This IBAN already belongs to {names}. Shared bank accounts are a fraud risk. "
                f"If it is really correct, a manager must authorise it with a reason.")
        if others:
            actor.require(Permission.AUTHORISE_SHARED_IBAN)
        return others

    def add_supplier(self, actor: User, name: str, email: str = "", iban: str = "",
                     shared_iban_reason: str = "") -> Supplier:
        actor.require(Permission.MANAGE_SUPPLIERS)
        name = v.text(name, "Company name")
        email = v.email(email)
        iban = v.iban(iban) if iban else ""
        shared_iban_reason = v.reason(shared_iban_reason, "Shared IBAN reason") if shared_iban_reason else ""
        for match in self.find_similar_suppliers(name, email):
            if match["exact"]:
                raise DuplicateRecordError(
                    f"Supplier already exists: {match['name']} ({match['code']}), {', '.join(match['reasons'])}. "
                    f"Use the existing supplier instead of creating a second one.")
        with self.db.transaction():
            others = self._check_iban_free(actor, iban, None, shared_iban_reason) if iban else []
            s = self.suppliers.add(Supplier("", " ".join(name.split()), email.lower(), iban,
                                            shared_iban_reason=shared_iban_reason))
            self.audit.add("supplier", s.code, "SUPPLIER_CREATED", actor, new=f"{s.name} {iban}")
            for other in others:  # the exception covers both suppliers that share the account
                self.suppliers.set_shared_iban_reason(other.code, shared_iban_reason)
                self.audit.add("supplier", other.code, "SHARED_IBAN_AUTHORISED", actor,
                               new=f"shared with {s.code}", reason=shared_iban_reason)
            if others:
                self.audit.add("supplier", s.code, "SHARED_IBAN_AUTHORISED", actor, reason=shared_iban_reason)
        return s

    def change_supplier_bank(self, actor: User, code: str, iban: str, reason: str,
                             shared_iban_reason: str = "") -> tuple[Supplier, list[MatchOutcome]]:
        """Change the IBAN, start the 14-day security hold, and re-check every unpaid invoice at once."""
        actor.require(Permission.MANAGE_SUPPLIERS)
        new_iban = v.iban(iban)
        reason = v.reason(reason)
        shared_iban_reason = v.reason(shared_iban_reason, "Shared IBAN reason") if shared_iban_reason else ""
        new_alerts: list[NewAlert] = []
        with self.db.transaction():
            s = self.suppliers.get(code)
            if new_iban == s.iban:
                raise ValidationError(f"{s.name} already uses this IBAN.")
            others = self._check_iban_free(actor, new_iban, s.code, shared_iban_reason)
            self.suppliers.update_bank(s.code, new_iban, self.today(), shared_iban_reason)
            self.suppliers.add_bank_change(s.id, s.iban, new_iban, actor.display_name, reason)  # type: ignore[arg-type]
            for other in others:
                self.suppliers.set_shared_iban_reason(other.code, shared_iban_reason)
            self.audit.add("supplier", s.code, "BANK_ACCOUNT_CHANGED", actor, old=_mask(s.iban), new=_mask(new_iban),
                           reason=reason, status=f"HOLD {self.settings.bank_change_days} days")
            s = self.suppliers.get(s.code)
            alert = self.alerts.raise_alert(AlertData(
                f"supplier:{s.id}:BANK_CHANGE", "BANK_CHANGE", "HIGH", "HOLD",
                "Supplier bank account changed",
                f"{s.name} ({s.code}) changed its IBAN from {_mask(self.suppliers.bank_changes(s.id)[0]['old_iban'])} "  # type: ignore[arg-type]
                f"to {_mask(new_iban)}. All unpaid invoices are on a {self.settings.bank_change_days}-day security hold.",
                "Call the supplier on a phone number you already know (not one from the e-mail) to confirm the change.",
                supplier_id=s.id), s.code, s.name)
            new_alerts += [alert] if alert else []
            affected = self.invoices.open_for_supplier(s.code)
            for inv in affected:
                inv.require_recheck()
                self.invoices.update_status(inv)
        self.alerts.notify(new_alerts)
        return s, self.revalidate(actor, affected, f"bank account change of {s.code}")

    # ============================================================ orders & receipts
    def create_purchase_order(self, actor: User, supplier_code: str, lines: list[PricedLine],
                              number: str | None = None, order_date: date | None = None) -> PurchaseOrder:
        actor.require(Permission.CREATE_DOCUMENTS)
        supplier = self.suppliers.get(supplier_code)
        with self.db.transaction():
            po = PurchaseOrder(number or self.orders.next_number(), supplier.code, order_date or self.today(), lines)
            self.orders.add(po, supplier.id)  # type: ignore[arg-type]
            self.audit.add("purchase_order", po.number, "PO_CREATED", actor, new=f"{supplier.code} {po.total}")
            return po

    def po_summary(self, po_number: str) -> dict:
        """Per item: ordered / received / billed / remaining / excess. Used by the receipt and invoice forms."""
        po = self.orders.get(po_number)
        receipts = self.receipts.for_po(po.number)
        invoices = [i for i in self.invoices.for_po(po.number) if i.status is not InvoiceStatus.REJECTED]
        items = []
        for line in po.lines:
            received = sum(r.quantity_of(line.item_code) for r in receipts)
            billed = sum(i.quantity_of(line.item_code) for i in invoices)
            items.append({"item_code": line.item_code, "description": line.description, "ordered": line.quantity,
                          "unit_price": line.unit_price,  # type: ignore[attr-defined]
                          "received": received, "remaining_to_receive": max(0, line.quantity - received),
                          "over_delivered": max(0, received - line.quantity), "billed": billed,
                          "billable_remaining": max(0, min(line.quantity, received) - billed)})
        return {"purchase_order": po, "supplier": self.suppliers.get(po.supplier_code), "items": items,
                "receipts": receipts, "invoices": invoices}

    def amend_purchase_order(self, actor: User, po_number: str, item_code: str, new_quantity: int,
                             reason: str) -> tuple[PurchaseOrder, list[MatchOutcome]]:
        """The authorised way to accept more goods: a manager raises the ordered quantity, with a reason."""
        actor.require(Permission.AMEND_ORDERS)
        reason = v.reason(reason)
        new_quantity = v.positive_int(new_quantity, "New quantity")
        with self.db.transaction():
            po = self.orders.get(po_number)
            old = po.quantity_of(item_code)
            if old == 0:
                raise ValidationError(f"Item {item_code} is not on {po.number}.")
            if old == new_quantity:
                raise ValidationError(f"{po.number} already orders {old} × {item_code}.")
            self.orders.set_line_quantity(po.id, item_code, new_quantity)  # type: ignore[arg-type]
            self.audit.add("purchase_order", po.number, "PO_AMENDED", actor, old=f"{item_code} × {old}",
                           new=f"{item_code} × {new_quantity}", reason=reason)
            affected = [i for i in self.invoices.for_po(po.number) if i.status.is_open]
            for inv in affected:
                inv.require_recheck()
                self.invoices.update_status(inv)
        return self.orders.get(po_number), self.revalidate(actor, affected, f"amendment of {po_number}")

    def add_receipt(self, actor: User, po_number: str, lines: list[DocumentLine], number: str | None = None,
                    received_date: date | None = None) -> ReceiptOutcome:
        """Record goods that physically arrived (even more than ordered), warn about over-delivery,
        and re-check every open invoice of this order. Recording goods never makes them payable."""
        actor.require(Permission.CREATE_DOCUMENTS)
        summary = {i["item_code"]: i for i in self.po_summary(po_number)["items"]}
        po = self.orders.get(po_number)
        for n, line in enumerate(lines, 1):
            if line.item_code not in summary:
                raise ValidationError(f"Line {n}: item {line.item_code} is not on {po.number}; it cannot be received.")
        warnings, new_alerts = [], []
        with self.db.transaction():
            gr = GoodsReceipt(number or self.receipts.next_number(), po.number, received_date or self.today(), lines)
            self.receipts.add(gr, po.id, actor.display_name)  # type: ignore[arg-type]
            self.audit.add("receipt", gr.number, "RECEIPT_CREATED", actor, new=gr.summary())
            for line in lines:
                info = summary[line.item_code]
                projected = info["received"] + line.quantity
                if projected > info["ordered"]:
                    excess = projected - info["ordered"]
                    text = (f"{line.item_code}: ordered {info['ordered']}, received {projected} in total -> "
                            f"over-delivery of {excess}. Extra units are NOT payable without a purchase-order amendment.")
                    warnings.append(text)
                    alert = self.alerts.raise_alert(AlertData(
                        f"po:{po.id}:OVERDELIVERY:{line.item_code}", "OVERDELIVERY", "MEDIUM", "INFO",
                        "Over-delivery recorded", f"{po.number}: {text}",
                        "Return the extra goods, or ask a manager to amend the purchase order.",
                        info["unit_price"].times(excess).kurus, po_id=po.id),
                        po.number, self.suppliers.get(po.supplier_code).name)
                    new_alerts += [alert] if alert else []
            affected = [i for i in self.invoices.for_po(po.number) if i.status.is_open
                        and i.status is not InvoiceStatus.RECEIVED]
            for inv in affected:
                inv.require_recheck()
                self.invoices.update_status(inv)
        self.alerts.notify(new_alerts)
        return ReceiptOutcome(gr, warnings, self.revalidate(actor, affected, f"new receipt {gr.number}"))

    # ==================================================================== invoices
    def check_supplier_invoice_number(self, po_number: str, supplier_invoice_no: str) -> list[Invoice]:
        po = self.orders.get(po_number)
        return self.invoices.find_supplier_number(po.supplier_code, supplier_invoice_no)

    def add_invoice(self, actor: User, po_number: str, supplier_invoice_no: str, lines: list[PricedLine],
                    number: str | None = None, invoice_date: date | None = None,
                    duplicate_reason: str = "") -> Invoice:
        """Enter a supplier invoice. Items must be on the order. An exact duplicate supplier number is
        refused, unless it is recorded on purpose for the audit trail (then it is checked and HELD at once)."""
        actor.require(Permission.CREATE_DOCUMENTS)
        po = self.orders.get(po_number)
        supplier = self.suppliers.get(po.supplier_code)
        for n, line in enumerate(lines, 1):
            if po.line_for(line.item_code) is None:
                raise ValidationError(f"Line {n}: item {line.item_code} is not on {po.number}.")
        existing = self.invoices.find_supplier_number(supplier.code, supplier_invoice_no)
        if existing and not duplicate_reason:
            raise DuplicateRecordError(
                f"{supplier.name} invoice no. {supplier_invoice_no} is already entered as {existing[0].number} "
                f"({existing[0].status.value}). Do not enter the same bill twice.")
        with self.db.transaction():
            inv = Invoice(number or self.invoices.next_number(), supplier_invoice_no, supplier.code, po.number,
                          invoice_date or self.today(), lines)
            self.invoices.add(inv, supplier.id, po.id, actor.display_name)  # type: ignore[arg-type]
            self.audit.add("invoice", inv.number, "INVOICE_CREATED", actor, new=f"Total {inv.total}",
                           status=inv.status.value)
            if existing:
                self.audit.add("invoice", inv.number, "RECORDED_AS_SUSPECTED_DUPLICATE", actor,
                               reason=v.reason(duplicate_reason), new=f"same number as {existing[0].number}")
        if existing:
            self.match_invoice(actor, inv.number, "recorded as suspected duplicate")
            inv = self.invoices.get(inv.number)
        return inv

    def change_invoice_price(self, actor: User, number: str, item_code: str, new_price: Money, reason: str,
                             document_ref: str = "") -> MatchOutcome:
        """Correct a billed price (corrected supplier bill). Needs a reason; the invoice is re-checked at once."""
        actor.require(Permission.CORRECT_PRICES)
        reason = v.reason(reason)
        document_ref = v.text(document_ref, "Document reference", required=False, max_len=80)
        with self.db.transaction():
            inv = self.invoices.get(number)
            old = inv.change_price(item_code, new_price)
            self.invoices.update(inv)
            self.audit.add("invoice", inv.number, "PRICE_CHANGED", actor, old=f"{item_code}: {old}",
                           new=f"{item_code}: {new_price}",
                           reason=reason + (f" (document: {document_ref})" if document_ref else ""),
                           status=inv.status.value)
        return self.match_invoice(actor, number, f"price change of {item_code}")

    # ------------------------------------------------------------- the decision
    def build_context(self, inv: Invoice) -> MatchContext:
        supplier = self.suppliers.get(inv.supplier_code)
        earlier = [i for i in self.invoices.for_po(inv.po_number, inv.number)
                   if i.status is not InvoiceStatus.REJECTED and (i.status is InvoiceStatus.PAID or (i.id or 0) < (inv.id or 0))]
        return MatchContext(invoice=inv, purchase_order=self.orders.get(inv.po_number),
                            receipts=self.receipts.for_po(inv.po_number), supplier=supplier,
                            other_invoices=self.invoices.for_supplier(inv.supplier_code, inv.number),
                            po_invoices=earlier, suppliers_with_same_iban=self.suppliers.with_iban(supplier.iban),
                            today=self.today())

    def fingerprint(self, ctx: MatchContext, result: MatchResult) -> str:
        """A hash of exactly the data a manager approved. If any of it changes, the approval is no longer valid."""
        po, inv = ctx.purchase_order, ctx.invoice
        data = {
            "invoice": [(l.item_code, l.quantity, l.unit_price.kurus) for l in inv.lines],  # type: ignore[attr-defined]
            "po": [(l.item_code, l.quantity, l.unit_price.kurus) for l in po.lines],  # type: ignore[attr-defined]
            "received": {l.item_code: ctx.received_quantity(l.item_code) for l in po.lines},
            "billed_before": {l.item_code: ctx.already_billed(l.item_code) for l in po.lines},
            "bank": [ctx.supplier.iban, str(ctx.supplier.bank_changed_on), ctx.supplier.shared_iban_reason],
            "needs_approval": sorted(r.code for r in result.results if r.decision is Decision.ASK_MANAGER),
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    def _decide(self, inv: Invoice) -> tuple[MatchContext, MatchResult, dict | None, bool]:
        """Run the rules and apply a still-valid manager approval. Returns (ctx, result, approval, stale)."""
        ctx = self.build_context(inv)
        raw = self.engine.evaluate(ctx)
        approval = self.approvals.valid_approval(inv.id)  # type: ignore[arg-type]
        if approval is None:
            return ctx, raw, None, False
        if approval["fingerprint"] != self.fingerprint(ctx, raw):
            return ctx, raw, approval, True       # data changed since the manager approved
        return ctx, raw.with_manager_approval(approval["manager_name"]), approval, False

    def match_invoice(self, actor: User, number: str, triggered_by: str = "manual") -> MatchOutcome:
        """THE core action: run all rules, save the decision, keep alerts in sync, send new alerts."""
        actor.require(Permission.RUN_CHECKS)
        new_alerts: list[NewAlert] = []
        with self.db.transaction():
            inv = self.invoices.get(number)
            if not inv.status.is_open:
                raise InvalidStateError(f"Invoice {inv.number} is {inv.status.value}; it cannot be checked again"
                                        + (" (a manager can reopen it)." if inv.status is InvoiceStatus.REJECTED else "."))
            ctx, result, approval, stale = self._decide(inv)
            if stale:
                self.approvals.invalidate(approval["id"], f"Data changed ({triggered_by})")  # type: ignore[index]
                self.audit.add("invoice", inv.number, "APPROVAL_INVALIDATED", actor,
                               old=f"approved by {approval['manager_name']}", reason=f"Data changed: {triggered_by}")  # type: ignore[index]
            inv.apply_decision(result.decision)
            self.invoices.update_status(inv)
            match_id = self.invoices.save_match(inv, result, triggered_by, actor.display_name)
            self.audit.add("invoice", inv.number, "CHECKED", actor, reason=triggered_by,
                           new=result.decision.value + (f" (approved by {result.approved_by})" if result.approved_by else ""),
                           status=inv.status.value)
            # one open alert per problem; problems covered by a valid approval are resolved
            current: set[str] = set()
            for r in result.problems:
                if result.approved_by and r.decision is Decision.ASK_MANAGER:
                    continue
                key = f"invoice:{inv.id}:{r.code}"
                current.add(key)
                title = "Invoice ON HOLD" if r.decision is Decision.HOLD else "Manager approval needed"
                alert = self.alerts.raise_alert(AlertData(
                    key, r.code, _SEVERITY[r.decision], r.decision.value, title, f"{r.check_name}: {r.reason}",
                    r.next_step, r.impact.kurus, invoice_id=inv.id, supplier_id=None, match_id=match_id),
                    inv.number, ctx.supplier.name)
                new_alerts += [alert] if alert else []
            note = f"approved by {result.approved_by}" if result.approved_by else f"no longer found in check #{match_id}"
            self.alerts.resolve_others(f"invoice:{inv.id}:", current, f"Resolved: {note}.")
        sent = self.alerts.notify(new_alerts)
        main = None
        if result.decision is not Decision.PAY:
            title = "Invoice ON HOLD" if result.decision is Decision.HOLD else "Manager approval needed"
            main = AlertMessage(title, inv.number, ctx.supplier.name, result.main_reason, result.next_step,
                                result.decision.value)
        deliveries = [d for ds in sent.values() for d in ds]
        return MatchOutcome(inv, ctx.supplier, result, main, bool(new_alerts), deliveries, stale)

    def revalidate(self, actor: User, invoices: list[Invoice], why: str) -> list[MatchOutcome]:
        """Automatic re-check after a change. If a check cannot run, the invoice stays RECHECK (not payable)."""
        outcomes = []
        for inv in invoices:
            try:
                outcomes.append(self.match_invoice(actor, inv.number, f"automatic: {why}"))
            except Exception as exc:  # stays RECHECK, which blocks payment
                with self.db.transaction():
                    self.audit.add("invoice", inv.number, "RECHECK_FAILED", actor, reason=str(exc)[:200],
                                   status=InvoiceStatus.RECHECK.value)
        return outcomes

    def recheck_all(self, actor: User) -> list[MatchOutcome]:
        """Re-check every checked, unpaid invoice (e.g. daily, or when a 14-day bank hold has expired)."""
        actor.require(Permission.RUN_CHECKS)
        with self.db.transaction():
            for s in self.suppliers.list_all():
                if not s.bank_changed_within(self.settings.bank_change_days, self.today()):
                    self.alerts.repo.resolve(f"supplier:{s.id}:BANK_CHANGE", "Security hold period ended.")
        todo = [i for i in self.invoices.list() if i.status.is_open and i.status is not InvoiceStatus.RECEIVED]
        return self.revalidate(actor, todo, "scheduled re-check")

    def refresh_changed(self, actor: User) -> list[MatchOutcome]:
        """Light start-up check: re-run only invoices whose decision would now be different
        (for example a 14-day bank hold that ended while the app was off) or that wait for a re-check.
        Unchanged invoices get no new history row."""
        actor.require(Permission.RUN_CHECKS)
        with self.db.transaction():
            for s in self.suppliers.list_all():
                if not s.bank_changed_within(self.settings.bank_change_days, self.today()):
                    self.alerts.repo.resolve(f"supplier:{s.id}:BANK_CHANGE", "Security hold period ended.")
        expected = {Decision.PAY: InvoiceStatus.READY_TO_PAY, Decision.ASK_MANAGER: InvoiceStatus.NEEDS_APPROVAL,
                    Decision.HOLD: InvoiceStatus.ON_HOLD}
        todo = []
        for inv in self.invoices.list():
            if not inv.status.is_open or inv.status is InvoiceStatus.RECEIVED:
                continue
            _ctx, result, _approval, stale = self._decide(inv)
            if inv.status is InvoiceStatus.RECHECK or stale or expected[result.decision] is not inv.status:
                todo.append(inv)
        return self.revalidate(actor, todo, "start-up check (data or dates changed)")

    # ============================================================ manager decisions
    def approve(self, manager: User, number: str, reason: str) -> MatchOutcome:
        """Approve the CURRENT data of an invoice that needs approval. Never bypasses a HOLD."""
        manager.require(Permission.APPROVE_INVOICES)
        reason = v.reason(reason, "Approval reason")
        with self.db.transaction():
            inv = self.invoices.get(number)
            if inv.status is not InvoiceStatus.NEEDS_APPROVAL:
                raise InvalidStateError(f"Invoice {inv.number} is {inv.status.value}; only invoices that need "
                                        "approval can be approved.")
            ctx, result, approval, stale = self._decide(inv)
            if result.raw_decision is not Decision.ASK_MANAGER:
                raise InvalidStateError(f"The data of {inv.number} changed: it is now {result.raw_decision.value}. "
                                        "Run the check again before deciding.")
            if approval and not stale:
                raise InvalidStateError(f"{inv.number} is already approved by {approval['manager_name']}.")
            self.approvals.add(inv.id, "APPROVED", manager, reason, self.fingerprint(ctx, result))  # type: ignore[arg-type]
            self.audit.add("invoice", inv.number, "APPROVED", manager, reason=reason,
                           new="; ".join(r.reason for r in result.problems))
        return self.match_invoice(manager, number, f"manager approval by {manager.display_name}")

    def reject(self, manager: User, number: str, reason: str) -> Invoice:
        manager.require(Permission.APPROVE_INVOICES)
        reason = v.reason(reason, "Rejection reason")
        with self.db.transaction():
            inv = self.invoices.get(number)
            inv.mark_rejected()
            self.invoices.update_status(inv)
            valid = self.approvals.valid_approval(inv.id)  # type: ignore[arg-type]
            if valid:
                self.approvals.invalidate(valid["id"], "Invoice rejected")
            self.approvals.add(inv.id, "REJECTED", manager, reason)  # type: ignore[arg-type]
            self.alerts.resolve_others(f"invoice:{inv.id}:", set(), f"Invoice rejected by {manager.display_name}.")
            self.audit.add("invoice", inv.number, "REJECTED", manager, reason=reason, status=inv.status.value)
            return inv

    def reopen(self, manager: User, number: str, reason: str) -> Invoice:
        manager.require(Permission.APPROVE_INVOICES)
        reason = v.reason(reason, "Reopen reason")
        with self.db.transaction():
            inv = self.invoices.get(number)
            inv.reopen()
            self.invoices.update_status(inv)
            self.approvals.add(inv.id, "REOPENED", manager, reason)  # type: ignore[arg-type]
            self.audit.add("invoice", inv.number, "REOPENED", manager, reason=reason, status=inv.status.value)
            return inv

    # ==================================================================== payment
    def pay(self, actor: User, number: str, reference: str = "") -> Invoice:
        """Record that an invoice was paid. The rules are run again INSIDE a locked transaction:
        a stored PAY decision or a visible button is never trusted on its own."""
        actor.require(Permission.RECORD_PAYMENTS)
        reference = v.text(reference, "Payment reference", required=False, max_len=80)
        refused = None
        with self.db.transaction(immediate=True):   # write lock: a second request waits, then sees PAID
            inv = self.invoices.get(number)
            if inv.status is InvoiceStatus.PAID:
                raise InvalidStateError(f"Invoice {inv.number} is already paid. A second payment is not allowed.")
            if inv.status is not InvoiceStatus.READY_TO_PAY:
                raise InvalidStateError(
                    f"Invoice {inv.number} is {inv.status.value}; only READY_TO_PAY invoices can be paid.")
            _, result, _, stale = self._decide(inv)
            if stale or result.decision is not Decision.PAY:
                refused = result
            else:
                inv.mark_paid()
                self.invoices.update_status(inv)
                self.approvals.add_payment(inv.id, inv.total.kurus, reference, actor)  # type: ignore[arg-type]
                self.audit.add("invoice", inv.number, "PAID", actor, new=str(inv.total), reason=reference,
                               status=inv.status.value)
        if refused is not None:   # the data changed since the last check: save the new decision, refuse
            outcome = self.match_invoice(actor, number, "payment attempt found changed data")
            raise InvalidStateError(f"Payment refused: the data changed and {number} is now "
                                    f"{outcome.invoice.status.value}. {outcome.result.main_reason}")
        return inv

    # ==================================================================== reading
    def invoice_details(self, number: str) -> dict:
        """Everything about one invoice, with the links to its PO, supplier and receipts."""
        inv = self.invoices.get(number)
        summary = self.po_summary(inv.po_number)
        po, supplier, receipts = summary["purchase_order"], summary["supplier"], summary["receipts"]
        ctx = self.build_context(inv)
        rows = []
        for item in summary["items"]:
            inv_line = inv.line_for(item["item_code"])
            billed_price = inv_line.unit_price if inv_line else None  # type: ignore[attr-defined]
            rows.append({"item_code": item["item_code"], "description": item["description"],
                         "ordered_qty": item["ordered"], "po_price": item["unit_price"],
                         "received_qty": item["received"], "billed_before": ctx.already_billed(item["item_code"]),
                         "billed_qty": inv_line.quantity if inv_line else 0, "billed_price": billed_price,
                         "price_diff_pct": billed_price.percent_above(item["unit_price"]) if billed_price else None})
        for inv_line in inv.lines:
            if po.line_for(inv_line.item_code) is None:
                rows.append({"item_code": inv_line.item_code, "description": "NOT ON ORDER", "ordered_qty": 0,
                             "po_price": None, "received_qty": 0, "billed_before": 0, "billed_qty": inv_line.quantity,
                             "billed_price": inv_line.unit_price, "price_diff_pct": None})  # type: ignore[attr-defined]
        valid = self.approvals.valid_approval(inv.id)  # type: ignore[arg-type]
        return {"invoice": inv, "purchase_order": po, "supplier": supplier, "receipts": receipts, "comparison": rows,
                "history": self.invoices.match_history(inv.id),  # type: ignore[arg-type]
                "events": self.audit.for_entity("invoice", inv.number),
                "alerts": self.alerts.repo.list(inv.number),
                "approvals": self.approvals.history(inv.id),  # type: ignore[arg-type]
                "valid_approval": valid, "payment": self.approvals.payment(inv.id),  # type: ignore[arg-type]
                "bank_hold_days_left": supplier.bank_hold_days_left(self.settings.bank_change_days, self.today())}

    def dashboard(self) -> dict:
        totals = self.invoices.totals_by_status()
        by_status = {s.value: {"count": totals.get(s.value, {}).get("count", 0),
                               "total": Money(totals.get(s.value, {}).get("total_kurus", 0))} for s in InvoiceStatus}
        rows = self.db.conn.execute(
            """SELECT substr(i.invoice_date, 1, 7) AS month, COUNT(*) AS total,
                      SUM(CASE WHEN i.status = 'ON_HOLD' THEN 1 ELSE 0 END) AS held
               FROM invoices i GROUP BY month ORDER BY month DESC LIMIT 6""").fetchall()
        waiting = (InvoiceStatus.ON_HOLD, InvoiceStatus.NEEDS_APPROVAL, InvoiceStatus.RECEIVED, InvoiceStatus.RECHECK,
                   InvoiceStatus.READY_TO_PAY)
        queue = [i for i in self.invoices.list() if i.status in waiting]
        order = {s: n for n, s in enumerate(waiting)}
        queue.sort(key=lambda i: order[i.status])
        return {"by_status": by_status, "total_invoices": sum(x["count"] for x in by_status.values()),
                "by_month": [dict(r) for r in reversed(rows)], "queue": queue,
                "open_alerts": self.alerts.repo.count_open(),
                "recent_alerts": self.alerts.repo.list(status="OPEN", limit=5)}

    # ============================================================ upgrade helpers
    def review_existing_data(self, actor: User) -> None:
        """After an upgrade: flag (never merge or delete) duplicate suppliers / shared IBANs, then re-check
        invoices marked RECHECK with the corrected rules."""
        suppliers = self.suppliers.list_all()
        with self.db.transaction():
            for i, a in enumerate(suppliers):
                for b in suppliers[i + 1:]:
                    reasons = []
                    if Supplier.normalize_name(a.name) == Supplier.normalize_name(b.name):
                        reasons.append("same name")
                    if a.email and Supplier.normalize_email(a.email) == Supplier.normalize_email(b.email):
                        reasons.append("same email")
                    if a.iban and a.iban == b.iban:
                        reasons.append("same IBAN")
                    if reasons:
                        self.alerts.raise_alert(AlertData(
                            f"supplier:{b.id}:DUPLICATE_OF:{a.id}", "DUPLICATE_SUPPLIER", "HIGH", "INFO",
                            "Possible duplicate supplier",
                            f"{b.name} ({b.code}) and {a.name} ({a.code}) have {', '.join(reasons)}.",
                            "Review both records. Do not delete them: invoices and orders refer to them.",
                            supplier_id=b.id), b.code, b.name)
        self.revalidate(actor, [i for i in self.invoices.list() if i.status is InvoiceStatus.RECHECK],
                        "database upgrade")


def _mask(iban: str) -> str:
    """TR330006100519786457841326 -> TR33 **** **** 1326 (enough to recognise, not to copy)."""
    return f"{iban[:4]} **** **** {iban[-4:]}" if len(iban) > 8 else iban
