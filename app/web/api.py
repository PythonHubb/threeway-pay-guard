"""JSON API used by the React frontend.

Every route calls the SAME PayGuardService as the CLI, passing the logged-in user (g.user).
The service checks the role, so a Staff user can't approve even by calling the API directly.
"""
from __future__ import annotations

import secrets

from flask import Blueprint, g, jsonify, request, session

from app import validators as v
from app.models import Money
from app.models.user import Role
from app.services import PayGuardService
from app.web import serializers as ser

api = Blueprint("api", __name__, url_prefix="/api")


def svc() -> PayGuardService:
    return g.service  # one service (and DB connection) per request, set up in app/web/__init__.py


def body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _lines(raw, priced: bool) -> list:
    if not isinstance(raw, list) or not raw:
        raise v.ValidationError("Add at least one line.")
    if len(raw) > 50:
        raise v.ValidationError("At most 50 lines per document.")
    result = []
    for row in raw:
        if not isinstance(row, dict):
            raise v.ValidationError("Each line must have item_code and quantity.")
        spec = f"{row.get('item_code', '')}:{row.get('quantity', '')}"
        result.append(v.priced_line(f"{spec}:{row.get('unit_price', '')}") if priced else v.receipt_line(spec))
    return result


def _names() -> dict:
    return {s.code: s.name for s in svc().suppliers.list_all()}


# ------------------------------------------------------------------ login
@api.get("/health")
def health():
    return {"ok": True}


def _start_session(user):
    session.clear()  # new session on login (stops session fixation)
    session.permanent = True
    session["user_id"] = user.id
    session["csrf"] = secrets.token_urlsafe(32)  # new security token after login
    return {"user": ser.user(user), "csrf": session["csrf"]}


def _role(value) -> Role:
    try:
        return Role(str(value or "").upper())
    except ValueError:
        raise v.ValidationError("Role must be STAFF or MANAGER.") from None


@api.post("/login")
def login():
    b = body()
    return _start_session(g.auth.authenticate(str(b.get("username", ""))[:40], str(b.get("password", ""))[:200]))


@api.get("/setup-status")
def setup_status():
    """The login page asks this first: with no accounts yet, it shows 'create the first manager'."""
    return {"needs_setup": g.auth.needs_setup()}


@api.post("/setup")
def setup():
    b = body()
    user = g.auth.create_first_manager(str(b.get("username", ""))[:40], str(b.get("display_name", ""))[:80],
                                       str(b.get("password", ""))[:200])
    return _start_session(user), 201


@api.post("/register")
def register():
    b = body()
    g.auth.register(str(b.get("username", ""))[:40], str(b.get("display_name", ""))[:80],
                    str(b.get("password", ""))[:200])
    return {"ok": True, "message": "Account created. A manager must approve it before you can log in."}, 201


@api.post("/me/password")
def change_my_password():
    b = body()
    g.auth.change_own_password(g.user, str(b.get("current_password", ""))[:200], str(b.get("new_password", ""))[:200])
    return {"ok": True}


# ---------------------------------------------------------------- users (manager)
@api.get("/users")
def users():
    return jsonify(g.auth.list_accounts(g.user))


@api.post("/users/<username>/approve")
def approve_user(username):
    g.auth.approve_account(g.user, username, _role(body().get("role", "STAFF")))
    return {"ok": True}


@api.post("/users/<username>/role")
def change_role(username):
    g.auth.set_role(g.user, username, _role(body().get("role")))
    return {"ok": True}


@api.post("/users/<username>/deactivate")
def deactivate_user(username):
    g.auth.deactivate(g.user, username)
    return {"ok": True}


@api.post("/users/<username>/reset-password")
def reset_password(username):
    return {"temporary_password": g.auth.reset_password(g.user, username)}


@api.post("/logout")
def logout():
    session.clear()
    return {"ok": True}


@api.get("/me")
def me():
    return {"user": ser.user(g.user)}


# ---------------------------------------------------------------- dashboard
@api.get("/dashboard")
def dashboard():
    d = svc().dashboard()
    names = _names()
    return {"by_status": {k: {"count": x["count"], "total": ser.money(x["total"])} for k, x in d["by_status"].items()},
            "total_invoices": d["total_invoices"], "by_month": d["by_month"], "open_alerts": d["open_alerts"],
            "queue": [ser.invoice(i, names.get(i.supplier_code)) for i in d["queue"]],
            "recent_alerts": [ser.alert(a) for a in d["recent_alerts"]]}


# ------------------------------------------------------------------ invoices
@api.get("/invoices")
def list_invoices():
    status = request.args.get("status") or None
    names = _names()
    invs = svc().invoices.list(status, (request.args.get("q") or "").strip()[:60] or None)
    return jsonify([ser.invoice(i, names.get(i.supplier_code)) for i in invs])


@api.get("/invoices/check-number")
def check_invoice_number():
    """Early warning while typing: is this supplier invoice number already used for this PO's supplier?"""
    found = svc().check_supplier_invoice_number(request.args.get("po", ""), request.args.get("number", "")[:40])
    names = _names()
    return jsonify([ser.invoice(i, names.get(i.supplier_code)) for i in found])


@api.post("/invoices")
def create_invoice():
    b = body()
    inv = svc().add_invoice(g.user, v.code(b.get("po_number", ""), "PO number"),
                            v.text(b.get("supplier_invoice_no"), "Supplier invoice number", max_len=40),
                            _lines(b.get("lines"), priced=True), None, v.iso_date(b.get("date")),
                            str(b.get("duplicate_reason") or ""))
    return ser.invoice(inv), 201


@api.get("/invoices/<number>")
def invoice_detail(number):
    d = svc().invoice_details(number)
    return {"invoice": ser.invoice(d["invoice"], d["supplier"].name),
            "purchase_order": ser.purchase_order(d["purchase_order"]),
            "supplier": ser.supplier(d["supplier"], d["bank_hold_days_left"]),
            "receipts": [ser.receipt(r) for r in d["receipts"]],
            "comparison": [{**r, "po_price": ser.money(r["po_price"]), "billed_price": ser.money(r["billed_price"]),
                            "price_diff_pct": None if r["price_diff_pct"] is None else float(r["price_diff_pct"])}
                           for r in d["comparison"]],
            "history": [ser.history(h) for h in d["history"]], "events": d["events"],
            "alerts": [ser.alert(a) for a in d["alerts"]], "approvals": d["approvals"],
            "valid_approval": d["valid_approval"] is not None,
            "payment": None if not d["payment"] else {**d["payment"], "amount": ser.kurus(d["payment"]["amount_kurus"])},
            "bank_hold_days_left": d["bank_hold_days_left"]}


@api.post("/invoices/<number>/match")
def match(number):
    return ser.outcome(svc().match_invoice(g.user, number))


@api.post("/invoices/<number>/price")
def set_price(number):
    b = body()
    o = svc().change_invoice_price(g.user, number, v.code(b.get("item_code", ""), "Item code"),
                                   Money.parse(b.get("unit_price", "")), str(b.get("reason") or ""),
                                   str(b.get("document_ref") or ""))
    return ser.outcome(o)


@api.post("/invoices/<number>/approve")
def approve(number):
    return ser.outcome(svc().approve(g.user, number, str(body().get("reason") or "")))


@api.post("/invoices/<number>/reject")
def reject(number):
    return ser.invoice(svc().reject(g.user, number, str(body().get("reason") or "")))


@api.post("/invoices/<number>/reopen")
def reopen(number):
    return ser.invoice(svc().reopen(g.user, number, str(body().get("reason") or "")))


@api.post("/invoices/<number>/pay")
def pay(number):
    return ser.invoice(svc().pay(g.user, number, str(body().get("reference") or "")[:60]))


@api.post("/invoices/recheck")
def recheck_all():
    return jsonify([ser.outcome(o) for o in svc().recheck_all(g.user)])


# ---------------------------------------------------------- orders, receipts
@api.get("/purchase-orders")
def list_pos():
    names = _names()
    return jsonify([{**ser.purchase_order(p), "supplier_name": names.get(p.supplier_code),
                     "receipts": [ser.receipt(r) for r in svc().receipts.for_po(p.number)]}
                    for p in svc().orders.list_all()])


@api.get("/purchase-orders/<number>/summary")
def po_summary(number):
    """Per item: ordered / received / remaining / over-delivered / billed. Feeds the item autocomplete."""
    sm = svc().po_summary(number)
    return {"purchase_order": ser.purchase_order(sm["purchase_order"]), "supplier": ser.supplier(sm["supplier"]),
            "items": [{**i, "unit_price": ser.money(i["unit_price"])} for i in sm["items"]],
            "invoices": [ser.invoice(i, sm["supplier"].name) for i in sm["invoices"]],
            "receipts": [ser.receipt(r) for r in sm["receipts"]]}


@api.post("/purchase-orders")
def create_po():
    b = body()
    po = svc().create_purchase_order(g.user, v.code(b.get("supplier_code", ""), "Supplier code"),
                                     _lines(b.get("lines"), priced=True), None, v.iso_date(b.get("date")))
    return ser.purchase_order(po), 201


@api.post("/purchase-orders/<number>/amend")
def amend_po(number):
    b = body()
    po, outcomes = svc().amend_purchase_order(g.user, number, v.code(b.get("item_code", ""), "Item code"),
                                              b.get("quantity"), str(b.get("reason") or ""))
    return {"purchase_order": ser.purchase_order(po), "rechecked": [ser.outcome(o) for o in outcomes]}


@api.post("/receipts")
def create_receipt():
    b = body()
    res = svc().add_receipt(g.user, v.code(b.get("po_number", ""), "PO number"), _lines(b.get("lines"), priced=False),
                            None, v.iso_date(b.get("date")))
    return {"receipt": ser.receipt(res.receipt), "warnings": res.warnings,
            "rechecked": [ser.outcome(o) for o in res.rechecked]}, 201


# ---------------------------------------------------------------- suppliers
@api.get("/suppliers")
def list_suppliers():
    s = svc()
    return jsonify([ser.supplier(x, x.bank_hold_days_left(s.settings.bank_change_days, s.today()))
                    for x in s.suppliers.list_all()])


@api.get("/suppliers/similar")
def similar_suppliers():
    a = request.args
    return jsonify(svc().find_similar_suppliers(a.get("name", "")[:120], a.get("email", "")[:120], a.get("iban", "")[:40]))


@api.post("/suppliers")
def create_supplier():
    b = body()
    s = svc().add_supplier(g.user, str(b.get("name") or ""), str(b.get("email") or ""), str(b.get("iban") or ""),
                           str(b.get("shared_iban_reason") or ""))
    return ser.supplier(s), 201


@api.post("/suppliers/<code>/bank")
def change_bank(code):
    b = body()
    s, outcomes = svc().change_supplier_bank(g.user, v.code(code), str(b.get("iban") or ""), str(b.get("reason") or ""),
                                             str(b.get("shared_iban_reason") or ""))
    return {"supplier": ser.supplier(s, svc().settings.bank_change_days),
            "rechecked": [ser.outcome(o) for o in outcomes]}


# ------------------------------------------------------------ alerts, audit
@api.get("/alerts")
def alerts():
    status = request.args.get("status", "OPEN")
    return jsonify([ser.alert(a) for a in svc().alerts.repo.list(None, None if status == "ALL" else status)])


@api.get("/audit")
def audit():
    return jsonify(svc().audit.recent(100))


# ------------------------------------------------- notification settings (manager)
# The service checks MANAGE_SETTINGS; every POST already needs the CSRF token. Secrets are never returned.
@api.get("/settings/notifications")
def notification_status():
    return g.notify_settings.status(g.user)


@api.get("/settings/notifications/telegram/details")
def telegram_details():
    return g.notify_settings.telegram_details(g.user)


@api.post("/settings/notifications/telegram/token")
def save_telegram_token():
    return g.notify_settings.save_telegram_token(g.user, str(body().get("token", ""))[:100])


@api.post("/settings/notifications/telegram/connect")
def telegram_connect():
    return g.notify_settings.start_connect(g.user)


@api.post("/settings/notifications/telegram/poll")
def telegram_poll():
    return g.notify_settings.poll_connect(g.user, str(body().get("code", ""))[:40])


@api.post("/settings/notifications/telegram/test")
def telegram_test():
    return g.notify_settings.send_telegram_test(g.user)


@api.post("/settings/notifications/email")
def save_email():
    b = body()
    return g.notify_settings.save_email(g.user, str(b.get("host", "")), b.get("port", 587), str(b.get("user", "")),
                                        str(b.get("password", ""))[:200], str(b.get("to", "")))


@api.post("/settings/notifications/email/test")
def email_test():
    return g.notify_settings.send_email_test(g.user)
