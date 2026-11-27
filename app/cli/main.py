"""Argument-based command line interface (argparse).

Examples:
    python main.py init-db --seed
    python main.py login --username staff
    python main.py invoice show INV-3301
    python main.py invoice match INV-3301
    python main.py invoice set-price INV-3301 --item BOX-A --price 53.50 --reason "Revised supplier bill"
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys

from app import validators as v
from app.cli import output as out
from app.config import Settings, get_settings
from app.database.connection import Database
from app.exceptions import AuthenticationError, PayGuardError
from app.models import Money
from app.models.user import Role, User
from app.services import AuthService, MatchOutcome, PayGuardService, open_service

EXIT_OK, EXIT_ERROR, EXIT_INTERRUPTED = 0, 1, 130
STATUSES = ["RECEIVED", "RECHECK", "READY_TO_PAY", "NEEDS_APPROVAL", "ON_HOLD", "REJECTED", "PAID"]


# ------------------------------------------------------------------ parser
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="main.py",
        description="ThreeWay Pay Guard: check supplier invoices against the order and the delivery before paying.",
        epilog="Start with: python main.py init-db --seed, then python main.py login --username staff")
    p.add_argument("--db", metavar="PATH", help="database file (default: data/threeway.db or $TWPG_DB)")
    sub = p.add_subparsers(dest="group", metavar="COMMAND", required=True)

    init = sub.add_parser("init-db", help="create the database, or safely upgrade an old one")
    init.add_argument("--seed", action="store_true", help="also load fictional demo data (suppliers, orders, invoices)")
    init.add_argument("--demo-users", action="store_true",
                      help="also create 2 demo accounts, each with its own random password (shown once)")
    init.add_argument("--reset", action="store_true", help="delete the existing database file first")

    lg = sub.add_parser("login", help="log in (the CLI remembers you for 8 hours)")
    lg.add_argument("--username", required=True)
    sub.add_parser("logout", help="log out")
    sub.add_parser("whoami", help="show who is logged in")

    u = sub.add_parser("user", help="user accounts").add_subparsers(dest="action", metavar="ACTION", required=True)
    ua = u.add_parser("add", help="create a user (managers only; the very first user needs no login)")
    ua.add_argument("--username", required=True)
    ua.add_argument("--name", required=True, help="display name, e.g. \"Ayşe Demir\"")
    ua.add_argument("--role", choices=["staff", "manager"], required=True)
    u.add_parser("list", help="list all accounts, including ones waiting for approval")
    uap = u.add_parser("approve", help="manager: activate an account someone created")
    uap.add_argument("--username", required=True)
    uap.add_argument("--role", choices=["staff", "manager"], default="staff")
    udis = u.add_parser("disable", help="manager: turn an account off")
    udis.add_argument("--username", required=True)
    up = u.add_parser("password", help="change a password")
    up.add_argument("--username", required=True)

    # suppliers
    s = sub.add_parser("supplier", help="manage suppliers").add_subparsers(dest="action", metavar="ACTION", required=True)
    sa = s.add_parser("add", help="add a supplier (its code S-n is generated)")
    sa.add_argument("--name", required=True)
    sa.add_argument("--email", default="")
    sa.add_argument("--iban", default="")
    sa.add_argument("--shared-iban-reason", default="", help="manager only: allow an IBAN that another supplier uses")
    s.add_parser("list", help="list suppliers")
    sc = s.add_parser("check", help="look for possible duplicates before adding a supplier")
    sc.add_argument("--name", default="")
    sc.add_argument("--email", default="")
    sc.add_argument("--iban", default="")
    sb = s.add_parser("set-bank", help="change a supplier's bank account (starts a 14-day security hold)")
    sb.add_argument("code")
    sb.add_argument("--iban", required=True)
    sb.add_argument("--reason", required=True)
    sb.add_argument("--shared-iban-reason", default="")

    # purchase orders
    po = sub.add_parser("po", help="purchase orders").add_subparsers(dest="action", metavar="ACTION", required=True)
    pc = po.add_parser("create", help="create a purchase order")
    pc.add_argument("--supplier", required=True, help="supplier code, e.g. S-1")
    pc.add_argument("--line", action="append", required=True, metavar="ITEM:QTY:PRICE",
                    help="repeat for each item, e.g. --line BOX-A:100:50.00")
    pc.add_argument("--number", help="optional, e.g. PO-200 (default: next free number)")
    pc.add_argument("--date", help="YYYY-MM-DD (default: today)")
    po.add_parser("list", help="list purchase orders")
    ps = po.add_parser("show", help="ordered / received / billed per item")
    ps.add_argument("number")
    pa = po.add_parser("amend", help="manager only: change an ordered quantity (authorised amendment)")
    pa.add_argument("number")
    pa.add_argument("--item", required=True)
    pa.add_argument("--qty", required=True)
    pa.add_argument("--reason", required=True)

    # receipts
    r = sub.add_parser("receipt", help="goods receipts").add_subparsers(dest="action", metavar="ACTION", required=True)
    ra = r.add_parser("add", help="record goods that arrived (more than ordered is allowed, and flagged)")
    ra.add_argument("--po", required=True)
    ra.add_argument("--line", action="append", required=True, metavar="ITEM:QTY", help="e.g. --line BOX-A:100")
    ra.add_argument("--number")
    ra.add_argument("--date")

    # invoices
    i = sub.add_parser("invoice", help="supplier invoices").add_subparsers(dest="action", metavar="ACTION", required=True)
    ia = i.add_parser("add", help="enter a supplier invoice")
    ia.add_argument("--po", required=True)
    ia.add_argument("--supplier-no", required=True, help="the number printed on the supplier's invoice")
    ia.add_argument("--line", action="append", required=True, metavar="ITEM:QTY:PRICE")
    ia.add_argument("--number")
    ia.add_argument("--date")
    ia.add_argument("--duplicate-reason", default="",
                    help="record a bill whose number already exists (for the audit trail; it is held at once)")
    il = i.add_parser("list", help="list invoices")
    il.add_argument("--status", choices=STATUSES)
    il.add_argument("--search", help="text to look for in numbers and supplier names")
    ish = i.add_parser("show", help="invoice with its order, receipts, supplier, history and approvals")
    ish.add_argument("number")
    im = i.add_parser("match", help="run the checks and decide: PAY / ASK MANAGER / HOLD")
    im.add_argument("number")
    ip = i.add_parser("set-price", help="correct a billed unit price (the invoice is re-checked at once)")
    ip.add_argument("number")
    ip.add_argument("--item", required=True)
    ip.add_argument("--price", required=True)
    ip.add_argument("--reason", required=True)
    ip.add_argument("--doc-ref", default="", help="corrected invoice / document number")
    for name, text in (("approve", "manager: approve the higher price / large amount"),
                       ("reject", "manager: reject; the invoice can't be paid"),
                       ("reopen", "manager: reopen a rejected invoice")):
        x = i.add_parser(name, help=text)
        x.add_argument("number")
        x.add_argument("--reason", required=True)
    pay = i.add_parser("pay", help="record that a READY_TO_PAY invoice was paid (checks again first)")
    pay.add_argument("number")
    pay.add_argument("--reference", default="", help="bank transfer reference")
    i.add_parser("recheck", help="re-check all unpaid invoices (e.g. after a 14-day bank hold ended)")

    al = sub.add_parser("alerts", help="alerts and whether they were delivered")
    al.add_argument("--invoice")
    al.add_argument("--all", action="store_true", help="include resolved alerts")

    au = sub.add_parser("audit", help="recent audit history")
    au.add_argument("--limit", type=int, default=30)

    rep = sub.add_parser("report", help="summary of all invoices")
    rep.add_argument("--format", choices=["table", "json"], default="table")

    nt = sub.add_parser("notify-test", help="send a test message to check Telegram/email settings")
    nt.add_argument("--channel", choices=["telegram", "email", "all"], default="all")
    return p


# ---------------------------------------------------------------- login
def _session_file(settings: Settings):
    return settings.db_path.parent / ".cli_session"


def _password(prompt: str, env: str = "TWPG_PASSWORD") -> str:
    """Hidden password prompt. For scripts/tests, the password can come from an environment variable."""
    return os.environ.get(env) or getpass.getpass(prompt)


def current_user(auth: AuthService, settings: Settings) -> User:
    f = _session_file(settings)
    token = f.read_text().strip() if f.is_file() else ""
    user = auth.user_for_cli_token(token)
    if user is None:
        raise AuthenticationError("Please log in first: python main.py login --username <name>")
    return user


def cmd_init_db(args, settings) -> int:
    path = settings.db_path
    if args.reset and path.exists():
        path.unlink()
        _session_file(settings).unlink(missing_ok=True)
        print(f"Deleted old database {path}")
    db = Database(path)
    existed = db.has_schema()
    if existed and args.seed:
        print("Database already has data. Use --reset --seed to start fresh with demo data "
              "(this deletes ALL data), or run init-db without --seed to upgrade it safely.")
        return EXIT_ERROR
    upgraded = db.init_schema()
    if upgraded:
        open_service(settings=settings, channels=[])  # flags duplicates and re-checks invoices
        print(f"Database upgraded to the current version: {path}. No data was deleted.")
    else:
        print(f"Database ready: {path}")
    from app.database.seed import seed, seed_users
    if args.seed:
        seed(PayGuardService(db, settings, channels=[]))  # seeding never sends real messages
        print("Demo data loaded (fictional suppliers, orders, receipts and invoices).")
    if args.demo_users:
        if AuthService(db).users.count():
            print("There are already accounts; no demo accounts were added.")
        else:
            users = seed_users(AuthService(db))
            print("\nDemo accounts. Each has its OWN password, shown only once:")
            for username, name, password in users:
                print(f"  {username:<8} {name:<12} password: {password}")
    if AuthService(db).users.count() == 0:
        print("\nNo accounts yet. Start the app (python run_web.py or start.bat) and open it in the browser:")
        print("it asks you to create the first manager account with your own password.")
        print("(Terminal only: python main.py user add --username <name> --name \"Full Name\" --role manager)")
    return EXIT_OK


def print_outcome(o: MatchOutcome) -> None:
    out.title(f"Checking {o.invoice.number}  ({o.supplier.name}, {o.invoice.total})")
    for r in o.result.results:
        print(f"  {out.badge(r.decision.value):<22} {r.check_name:<13} {r.reason}")
    if o.approval_invalidated:
        print("\n  ! The earlier manager approval is no longer valid: the data changed after it was given.")
    approved = f"  (approved by {o.result.approved_by})" if o.result.approved_by else ""
    print(f"\nDECISION: {out.badge(o.result.decision.value)}   ->  status {out.badge(o.invoice.status.value)}{approved}")
    if o.alert:
        print(f"\n!! ALERT: {o.alert.title}")
        print(f"   Why:       {o.alert.reason}")
        print(f"   Next step: {o.alert.next_step}")
        if not o.new_alert:
            print("   (this alert was already open, so it was updated and NOT sent again)")
        for d in o.deliveries:
            print(f"   {d.channel:<9} {out.badge(d.status)}  {d.detail}")
    else:
        print(f"Next step: {o.result.next_step}  (pay with: python main.py invoice pay {o.invoice.number})")


def cmd_invoice_show(svc: PayGuardService, number: str) -> None:
    d = svc.invoice_details(number)
    inv, po, sup = d["invoice"], d["purchase_order"], d["supplier"]
    out.title(f"Invoice {inv.number}   status: {out.badge(inv.status.value)}")
    print(f"Supplier invoice no.: {inv.supplier_invoice_no}    date: {inv.doc_date}    total: {inv.total}")
    print("\nLinked records (foreign keys):")
    print(f"  invoice {inv.number} -> purchase order {po.number} ({po.doc_date}, total {po.total})")
    hold = f"  [bank changed {sup.bank_changed_on}, hold {d['bank_hold_days_left']} day(s) left]" if d["bank_hold_days_left"] else ""
    print(f"  invoice {inv.number} -> supplier {sup.code} {sup.name}{hold}")
    for gr in d["receipts"]:
        print(f"  purchase order {po.number} -> receipt {gr.number} ({gr.doc_date})")
    print()
    out.table(["Item", "Ordered", "PO price", "Received", "Billed before", "Billed now", "Billed price", "Diff"],
              [[r["item_code"], r["ordered_qty"], r["po_price"] or "-", r["received_qty"], r["billed_before"],
                r["billed_qty"], r["billed_price"] or "-",
                f"{r['price_diff_pct']}%" if r["price_diff_pct"] is not None else "-"]
               for r in d["comparison"]], right={1, 2, 3, 4, 5, 6, 7})
    print("\nCheck history (newest first):")
    if not d["history"]:
        print("  not checked yet -> run: python main.py invoice match " + inv.number)
    for h in d["history"]:
        print(f"  {h['checked_at']}  {out.badge(h['decision'])}  {Money(h['total_kurus'])}  {h['reason']}"
              + (f"  [{h['triggered_by']}]" if h["triggered_by"] != "manual" else ""))
    if d["approvals"]:
        print("\nManager decisions:")
        for a in d["approvals"]:
            state = f"  (no longer valid: {a['invalidated_reason']})" if a["invalidated_at"] else ""
            print(f"  {a['created_at']}  {a['decision']:<9} by {a['manager_name']}: {a['reason']}{state}")
    if d["payment"]:
        p = d["payment"]
        print(f"\nPayment: {Money(p['amount_kurus'])} on {p['paid_at']} by {p['paid_by']}  {p['reference']}")
    if d["events"]:
        print("\nActivity:")
        for e in d["events"]:
            extra = " ".join(x for x in (f"{e['old_value']} -> {e['new_value']}" if e["old_value"] else e["new_value"],
                                         f"({e['reason']})" if e["reason"] else "") if x)
            print(f"  {e['created_at']}  {e['event']:<22} by {e['username']:<8} {extra}")


def run(args) -> int:
    settings = get_settings(args.db)
    if args.group == "init-db":
        return cmd_init_db(args, settings)
    svc = open_service(settings=settings)
    auth = AuthService(svc.db)
    g, a = args.group, getattr(args, "action", None)

    if g == "login":
        user = auth.authenticate(args.username, _password("Password: "))
        f = _session_file(settings)
        f.write_text(auth.start_cli_session(user))
        try:
            os.chmod(f, 0o600)
        except OSError:
            pass
        print(f"Logged in as {user.display_name} ({user.role.label}). The CLI remembers you for 8 hours.")
        return EXIT_OK
    if g == "logout":
        f = _session_file(settings)
        if f.is_file():
            auth.end_cli_session(f.read_text().strip())
            f.unlink()
        print("Logged out.")
        return EXIT_OK
    if g == "user" and a == "add" and auth.users.count() == 0:
        u = auth.create_user(None, args.username, args.name, Role(args.role.upper()),
                             _password("New password: ", "TWPG_NEW_PASSWORD"))
        print(f"Created first user {u.username} ({u.role.label}). Now: python main.py login --username {u.username}")
        return EXIT_OK

    me = current_user(auth, settings)
    if g == "whoami":
        print(f"{me.display_name} ({me.username}) · {me.role.label}")
    elif g == "user":
        if a == "add":
            u = auth.create_user(me, args.username, args.name, Role(args.role.upper()),
                                 _password("New password: ", "TWPG_NEW_PASSWORD"))
            print(f"Created user {u.username} ({u.role.label}).")
        elif a == "list":
            out.table(["Username", "Name", "Role", "Status"],
                      [[r["username"], r["display_name"], Role(r["role"]).label,
                        "active" if r["active"] else "waiting / off"] for r in auth.list_accounts(me)])
        elif a == "approve":
            auth.approve_account(me, args.username, Role(args.role.upper()))
            print(f"{args.username} can now log in as {Role(args.role.upper()).label}.")
        elif a == "disable":
            auth.deactivate(me, args.username)
            print(f"{args.username} can no longer log in.")
        elif a == "password" and args.username == me.username:
            auth.change_own_password(me, _password("Current password: "), _password("New password: ", "TWPG_NEW_PASSWORD"))
            print("Password changed.")
        elif a == "password":
            auth.change_password(me, args.username, _password("New password: ", "TWPG_NEW_PASSWORD"))
            print("Password changed.")
    elif g == "supplier":
        if a == "add":
            s = svc.add_supplier(me, args.name, args.email, args.iban, args.shared_iban_reason)
            print(f"Added supplier {s.code} {s.name}")
        elif a == "list":
            out.table(["Code", "Name", "Email", "IBAN", "Bank changed"],
                      [[s.code, s.name, s.email, s.iban, s.bank_changed_on or "-"] for s in svc.suppliers.list_all()])
        elif a == "check":
            found = svc.find_similar_suppliers(args.name, args.email, args.iban)
            if not found:
                print("No similar supplier found.")
            for f in found:
                print(f"{'BLOCKED ' if f['exact'] else 'warning '} {f['code']} {f['name']}: {', '.join(f['reasons'])}")
        elif a == "set-bank":
            s, outcomes = svc.change_supplier_bank(me, args.code, args.iban, args.reason, args.shared_iban_reason)
            print(f"Bank account of {s.code} {s.name} changed on {s.bank_changed_on}.")
            print(f"Security hold: invoices from {s.name} are HELD for {settings.bank_change_days} days.")
            for o in outcomes:
                print(f"  re-checked {o.invoice.number}: {out.badge(o.invoice.status.value)}")
    elif g == "po":
        if a == "create":
            p = svc.create_purchase_order(me, v.code(args.supplier), [v.priced_line(x) for x in args.line],
                                          v.code(args.number) if args.number else None, v.iso_date(args.date))
            print(f"Created {p.summary()}")
        elif a == "list":
            out.table(["PO", "Supplier", "Date", "Items", "Total"],
                      [[p.number, p.supplier_code, p.doc_date, len(p.lines), p.total] for p in svc.orders.list_all()],
                      right={4})
        elif a == "show":
            sm = svc.po_summary(args.number)
            p = sm["purchase_order"]
            out.title(f"{p.number}  {sm['supplier'].name}  {p.doc_date}  total {p.total}")
            out.table(["Item", "Ordered", "Unit price", "Received", "Remaining", "Over-delivered", "Billed", "Can still bill"],
                      [[i["item_code"], i["ordered"], i["unit_price"], i["received"], i["remaining_to_receive"],
                        i["over_delivered"], i["billed"], i["billable_remaining"]] for i in sm["items"]],
                      right={1, 2, 3, 4, 5, 6, 7})
            for gr in sm["receipts"]:
                print(f"  receipt {gr.summary()}")
            for inv in sm["invoices"]:
                print(f"  invoice {inv.number} ({inv.supplier_invoice_no}) {inv.total} {out.badge(inv.status.value)}")
        elif a == "amend":
            p, outcomes = svc.amend_purchase_order(me, args.number, v.code(args.item, "Item code"), args.qty, args.reason)
            print(f"{p.number} amended: {args.item.upper()} now {p.quantity_of(args.item.upper())}.")
            for o in outcomes:
                print(f"  re-checked {o.invoice.number}: {out.badge(o.invoice.status.value)}")
    elif g == "receipt":
        res = svc.add_receipt(me, v.code(args.po), [v.receipt_line(x) for x in args.line],
                              v.code(args.number) if args.number else None, v.iso_date(args.date))
        print(f"Recorded {res.receipt.summary()}")
        for w in res.warnings:
            print(f"  ! WARNING: {w}")
        for o in res.rechecked:
            print(f"  re-checked {o.invoice.number}: {out.badge(o.invoice.status.value)}")
    elif g == "invoice":
        if a == "add":
            inv = svc.add_invoice(me, v.code(args.po), v.text(args.supplier_no, "Supplier invoice number", max_len=40),
                                  [v.priced_line(x) for x in args.line], v.code(args.number) if args.number else None,
                                  v.iso_date(args.date), args.duplicate_reason)
            print(f"Entered {inv.summary()}")
            if inv.status.value == "RECEIVED":
                print(f"Next: python main.py invoice match {inv.number}")
        elif a == "list":
            invs = svc.invoices.list(args.status, args.search)
            out.table(["Invoice", "Supplier", "PO", "Date", "Total", "Status"],
                      [[i.number, i.supplier_code, i.po_number, i.doc_date, i.total, out.badge(i.status.value)]
                       for i in invs], right={4})
        elif a == "show":
            cmd_invoice_show(svc, args.number)
        elif a == "match":
            print_outcome(svc.match_invoice(me, args.number))
        elif a == "set-price":
            price = Money.parse(args.price)
            print(f"{args.number.upper()}: {args.item.upper()} price set to {price}. Checking again automatically...")
            print_outcome(svc.change_invoice_price(me, args.number, v.code(args.item, "Item code"), price,
                                                   args.reason, args.doc_ref))
        elif a == "approve":
            print_outcome(svc.approve(me, args.number, args.reason))
        elif a == "reject":
            inv = svc.reject(me, args.number, args.reason)
            print(f"{inv.number} rejected by {me.display_name}. Status: {out.badge(inv.status.value)} (cannot be paid).")
        elif a == "reopen":
            inv = svc.reopen(me, args.number, args.reason)
            print(f"{inv.number} reopened. Status: {out.badge(inv.status.value)}. Run: python main.py invoice match {inv.number}")
        elif a == "pay":
            inv = svc.pay(me, args.number, args.reference)
            print(f"{inv.number} recorded as {out.badge(inv.status.value)} ({inv.total}) by {me.display_name}.")
            print("Note: this records the payment; it does not send money (no bank connection).")
        elif a == "recheck":
            outcomes = svc.recheck_all(me)
            for o in outcomes:
                print(f"  {o.invoice.number}: {out.badge(o.invoice.status.value)}")
            print(f"{len(outcomes)} invoice(s) checked again.")
    elif g == "alerts":
        alerts = svc.alerts.repo.list(args.invoice, None if args.all else "OPEN")
        if not alerts:
            print("No open alerts." if not args.all else "No alerts yet.")
        for al in alerts:
            about = al["invoice_number"] or al["po_number"] or al["supplier_code"] or "-"
            print(f"\n#{al['id']} {out.badge(al['level'])} {al['severity']:<6} {al['status']:<8} {al['risk_type']:<18} "
                  f"{about} ({al['supplier_name'] or ''})  updated {al['updated_at']}")
            print(f"   {al['message']}" + (f"  [{Money(al['impact_kurus'])} at risk]" if al["impact_kurus"] else ""))
            print(f"   Next step: {al['next_step']}")
            if al["status"] == "RESOLVED":
                print(f"   Resolved: {al['resolution']}")
            for dl in al["deliveries"] or [{"channel": "-", "status": "not sent", "detail": "(no external message for this alert)"}]:
                print(f"   {dl['channel']:<9} {out.badge(dl['status'])}  {dl['detail']}")
    elif g == "audit":
        for e in svc.audit.recent(args.limit):
            print(f"{e['created_at']}  {e['entity_ref']:<10} {e['event']:<24} {e['username']:<8} "
                  f"{e['old_value']}{' -> ' if e['old_value'] else ''}{e['new_value']} {e['reason']}")
    elif g == "report":
        dash = svc.dashboard()
        if args.format == "json":
            print(json.dumps({"by_status": {k: {"count": x["count"], "total_tl": str(x["total"].to_decimal())}
                                            for k, x in dash["by_status"].items()},
                              "total_invoices": dash["total_invoices"], "open_alerts": dash["open_alerts"],
                              "by_month": dash["by_month"]}, indent=2))
        else:
            out.title("Invoice report")
            out.table(["Status", "Invoices", "Total"], [[out.badge(k), x["count"], x["total"]]
                                                        for k, x in dash["by_status"].items()], right={1, 2})
            print(f"\nOpen alerts: {dash['open_alerts']}")
    elif g == "notify-test":
        from app.services.notification_settings import TEST_MESSAGE as msg  # same text as the web page's test
        sent_any = False
        for ch in svc.channels:
            if args.channel in ("all", ch.name):
                res = ch.deliver(msg)
                sent_any = sent_any or res.delivered
                print(f"{ch.name:<9} {out.badge(res.status)}  {res.detail}")
        return EXIT_OK if sent_any else EXIT_ERROR
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)  # argparse exits with code 2 and a help message on bad arguments
    try:
        return run(args)
    except PayGuardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\nStopped by user (Ctrl+C). Nothing half-saved: each action is one transaction.", file=sys.stderr)
        return EXIT_INTERRUPTED
