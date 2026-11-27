"""Fictional demo data (no real companies or people). Dates are relative to today, so the demo works
on any day. Seeding never sends real notifications. All IBANs are fictional but have valid check digits."""
from __future__ import annotations

import secrets
from datetime import timedelta

from app.models import DocumentLine, Money, PricedLine
from app.models.user import SYSTEM_USER, Role
from app.services.auth_service import AuthService
from app.services.payguard import PayGuardService
from app.validators import iban_with_checksum


def _p(item: str, qty: int, price: str, desc: str = "") -> PricedLine:
    return PricedLine(item, qty, Money.parse(price), desc)


def demo_iban(n: int) -> str:
    """Fictional Turkish IBAN with a correct checksum (bank code 00099 is not a real bank)."""
    return iban_with_checksum("TR", f"000990{n:016d}")


def seed_users(auth: AuthService) -> list[tuple[str, str, str]]:
    """Optional quick demo accounts (`init-db --seed --demo-users`). Each account gets its OWN random
    password, printed once. Normal use: people create their own accounts in the web app."""
    created = []
    for username, name, role in (("manager", "Ayşe Demir", Role.MANAGER), ("staff", "Can Yılmaz", Role.STAFF)):
        password = secrets.token_urlsafe(8) + "7a"
        auth.create_user(SYSTEM_USER if auth.users.count() else None, username, name, role, password)
        created.append((username, name, password))
    return created


def seed(svc: PayGuardService) -> None:
    today = svc.today()
    ago = lambda days: today - timedelta(days=days)  # noqa: E731
    me = SYSTEM_USER

    svc.add_supplier(me, "Anadolu Packaging", "billing@anadolu-packaging.example", demo_iban(1))       # S-1
    svc.add_supplier(me, "Marmara Steel", "ar@marmara-steel.example", demo_iban(2))                    # S-2
    svc.add_supplier(me, "Ege Logistics", "finance@ege-logistics.example", demo_iban(3))               # S-3
    svc.add_supplier(me, "Bosphorus Office Supplies", "invoices@bosphorus-office.example", demo_iban(4))  # S-4
    svc.add_supplier(me, "Trakya Foods", "accounts@trakya-foods.example", demo_iban(5))                # S-5

    # Older, already-paid history so the monthly chart has real data.
    history = [("S-4", "PAPER-A4", 150, "42.00", 170), ("S-5", "FLOUR", 200, "40.00", 160),
               ("S-4", "TONER", 12, "56.00", 140), ("S-5", "SUGAR", 90, "38.50", 125),
               ("S-4", "PAPER-A4", 180, "42.00", 110), ("S-5", "FLOUR", 240, "40.00", 95),
               ("S-4", "STAPLER", 30, "85.00", 80), ("S-5", "OIL-5L", 60, "210.00", 66),
               ("S-4", "TONER", 8, "56.00", 52)]
    for i, (sup, item, qty, price, days) in enumerate(history):
        po = svc.create_purchase_order(me, sup, [_p(item, qty, price)], f"PO-{60 + i}", ago(days + 5))
        svc.add_receipt(me, po.number, [DocumentLine(item, qty)], f"GR-{560 + i}", ago(days + 2))
        inv = svc.add_invoice(me, po.number, f"H-{1200 + i}", [_p(item, qty, price)], f"INV-{3200 + i}", ago(days))
        svc.match_invoice(me, inv.number)
        svc.pay(me, inv.number, f"BANK-{9000 + i}")

    # PO-099: only 30 of 40 chairs arrived, but 40 are billed -> HOLD (quantity rule)
    svc.create_purchase_order(me, "S-4", [_p("CHAIR-OFFICE", 40, "557.50", "Office chair")], "PO-099", ago(45))
    svc.add_receipt(me, "PO-099", [DocumentLine("CHAIR-OFFICE", 30)], "GR-590", ago(41))
    svc.add_invoice(me, "PO-099", "BO-7781", [_p("CHAIR-OFFICE", 40, "557.50")], "INV-3285", ago(40))
    svc.match_invoice(me, "INV-3285")

    # PO-101: steel plates billed 4.1% above the order -> ASK MANAGER
    svc.create_purchase_order(me, "S-2", [_p("STEEL-PLATE", 50, "1247.00", "Steel plate 2 mm")], "PO-101", ago(38))
    svc.add_receipt(me, "PO-101", [DocumentLine("STEEL-PLATE", 50)], "GR-591", ago(33))
    svc.add_invoice(me, "PO-101", "MS-90412", [_p("STEEL-PLATE", 50, "1298.00")], "INV-3287", ago(31))
    svc.match_invoice(me, "INV-3287")

    # PO-104: tape. INV-3288 paid; INV-3290 bills the same 500 rolls again 4 days later -> HOLD
    # (quantity: billed twice for the same goods, and same amount within 7 days)
    svc.create_purchase_order(me, "S-1", [_p("TAPE-48", 500, "34.50", "Packing tape 48 mm")], "PO-104", ago(30))
    svc.add_receipt(me, "PO-104", [DocumentLine("TAPE-48", 500)], "GR-592", ago(27))
    svc.add_invoice(me, "PO-104", "AP-3288", [_p("TAPE-48", 500, "34.50")], "INV-3288", ago(25))
    svc.match_invoice(me, "INV-3288")
    svc.pay(me, "INV-3288", "BANK-9101")
    svc.add_invoice(me, "PO-104", "AP-3290", [_p("TAPE-48", 500, "34.50")], "INV-3290", ago(21))
    svc.match_invoice(me, "INV-3290")

    # PO-103: flour, everything matches -> PAY (ready to pay)
    svc.create_purchase_order(me, "S-5", [_p("FLOUR", 280, "41.00", "Flour 25 kg bag")], "PO-103", ago(20))
    svc.add_receipt(me, "PO-103", [DocumentLine("FLOUR", 280)], "GR-593", ago(16))
    svc.add_invoice(me, "PO-103", "TF-5521", [_p("FLOUR", 280, "41.00")], "INV-3289", ago(14))
    svc.match_invoice(me, "INV-3289")

    # PO-109: Ege Logistics changed its bank account 6 days ago -> HOLD (bank rule)
    svc.create_purchase_order(me, "S-3", [_p("TRANSPORT", 1, "42000.00", "Truck transport Izmir-Istanbul")],
                              "PO-109", ago(15))
    svc.add_receipt(me, "PO-109", [DocumentLine("TRANSPORT", 1)], "GR-594", ago(10))
    svc.add_invoice(me, "PO-109", "EL-2026-118", [_p("TRANSPORT", 1, "42000.00")], "INV-3295", ago(5))
    svc.change_supplier_bank(me, "S-3", demo_iban(33), "Supplier letter: moved to a new bank")
    with svc.db.transaction():  # the change happened 6 days ago
        svc.db.conn.execute("UPDATE suppliers SET bank_changed_on = ? WHERE code = 'S-3'", (ago(6).isoformat(),))
    svc.match_invoice(me, "INV-3295")

    # PO-112: office supplies, all fine -> PAY (ready to pay)
    svc.create_purchase_order(me, "S-4", [_p("PAPER-A4", 200, "42.00", "A4 paper box"),
                                          _p("TONER", 10, "56.00", "Printer toner")], "PO-112", ago(12))
    svc.add_receipt(me, "PO-112", [DocumentLine("PAPER-A4", 200), DocumentLine("TONER", 10)], "GR-595", ago(8))
    svc.add_invoice(me, "PO-112", "BO-7802", [_p("PAPER-A4", 200, "42.00"), _p("TONER", 10, "56.00")],
                    "INV-3297", ago(6))
    svc.match_invoice(me, "INV-3297")

    # PO-115: steel rods 3.4% above the order AND above 100,000 TL -> ASK MANAGER
    svc.create_purchase_order(me, "S-2", [_p("STEEL-ROD", 400, "300.00", "Steel rod 12 mm")], "PO-115", ago(9))
    svc.add_receipt(me, "PO-115", [DocumentLine("STEEL-ROD", 400)], "GR-596", ago(5))
    svc.add_invoice(me, "PO-115", "MS-90530", [_p("STEEL-ROD", 400, "310.20")], "INV-3298", ago(3))
    svc.match_invoice(me, "INV-3298")

    # ---- THE DEMO INVOICE (left unchecked on purpose) ----
    # PO-118: 100 boxes at 50.00 TL, 100 received, invoice bills 51.00 TL (2% above) -> PAY when checked.
    svc.create_purchase_order(me, "S-1", [_p("BOX-A", 100, "50.00", "Cardboard box 40x30x30")], "PO-118", ago(7))
    svc.add_receipt(me, "PO-118", [DocumentLine("BOX-A", 100)], "GR-601", ago(2))
    svc.add_invoice(me, "PO-118", "AP-3301", [_p("BOX-A", 100, "51.00")], "INV-3301", ago(1))
