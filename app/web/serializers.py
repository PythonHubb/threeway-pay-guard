"""Turn domain objects into plain JSON-friendly dicts for the React frontend."""
from __future__ import annotations

from app.models import GoodsReceipt, Invoice, Money, PurchaseOrder, Supplier
from app.models.user import User
from app.services import MatchOutcome
from app.services.alert_service import AlertService


def money(m: Money | None) -> dict | None:
    return None if m is None else {"kurus": m.kurus, "text": str(m)}


def kurus(value: int | None) -> dict | None:
    return None if value is None else money(Money(value))


def user(u: User) -> dict:
    return {"username": u.username, "display_name": u.display_name, "role": u.role.value, "role_label": u.role.label,
            "is_manager": u.is_manager, "permissions": sorted(p.value for p in u.role.permissions)}


def supplier(s: Supplier, hold_days_left: int | None = None) -> dict:
    return {"code": s.code, "name": s.name, "email": s.email, "iban": s.iban,
            "bank_changed_on": s.bank_changed_on.isoformat() if s.bank_changed_on else None,
            "bank_hold_days_left": hold_days_left, "shared_iban_reason": s.shared_iban_reason or None}


def purchase_order(p: PurchaseOrder) -> dict:
    return {"number": p.number, "supplier_code": p.supplier_code, "date": p.doc_date.isoformat(),
            "total": money(p.total),
            "lines": [{"item_code": l.item_code, "description": l.description, "quantity": l.quantity,
                       "unit_price": money(l.unit_price), "amount": money(l.amount)} for l in p.lines]}


def receipt(g: GoodsReceipt) -> dict:
    return {"number": g.number, "po_number": g.po_number, "date": g.doc_date.isoformat(),
            "lines": [{"item_code": l.item_code, "quantity": l.quantity} for l in g.lines]}


def invoice(i: Invoice, supplier_name: str | None = None) -> dict:
    return {"number": i.number, "supplier_invoice_no": i.supplier_invoice_no, "supplier_code": i.supplier_code,
            "supplier_name": supplier_name, "po_number": i.po_number, "date": i.doc_date.isoformat(),
            "status": i.status.value, "total": money(i.total),
            "lines": [{"item_code": l.item_code, "quantity": l.quantity, "unit_price": money(l.unit_price),
                       "amount": money(l.amount)} for l in i.lines]}


def history(h: dict) -> dict:
    out = {k: v for k, v in h.items() if k not in ("total_kurus", "fingerprint")}
    out["total"] = kurus(h.get("total_kurus"))
    out["checks"] = [{**{k: v for k, v in c.items() if k != "impact_kurus"}, "impact": kurus(c.get("impact_kurus") or 0)}
                     for c in h.get("checks", [])]
    return out


def alert(a: dict) -> dict:
    """`preview` is the exact text a channel would have sent, shown when a channel is NOT_CONFIGURED."""
    unsent = any(d["status"] == "NOT_CONFIGURED" for d in a.get("deliveries", []))
    return {**{k: v for k, v in a.items() if k != "impact_kurus"}, "impact": kurus(a.get("impact_kurus") or 0),
            "preview": AlertService.message_for(a).as_text() if unsent else None}


def outcome(o: MatchOutcome) -> dict:
    return {"invoice": invoice(o.invoice, o.supplier.name), "decision": o.result.decision.value,
            "reason": o.result.main_reason, "next_step": o.result.next_step, "approved_by": o.result.approved_by,
            "approval_invalidated": o.approval_invalidated,
            "checks": [{"check_name": r.check_name, "code": r.code, "decision": r.decision.value, "reason": r.reason,
                        "next_step": r.next_step, "impact": money(r.impact)} for r in o.result.results],
            "alert": None if o.alert is None else {"title": o.alert.title, "reason": o.alert.reason,
                                                   "next_step": o.alert.next_step, "level": o.alert.level,
                                                   "new": o.new_alert},
            "deliveries": [{"channel": d.channel, "status": d.status, "detail": d.detail} for d in o.deliveries]}
