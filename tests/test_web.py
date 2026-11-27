"""Flask JSON API: login, CSRF, roles and the main flows."""
import pytest

from app.config import Settings
from app.database.connection import Database
from app.database.seed import seed
from app.models.user import Role
from app.services import AuthService, PayGuardService
from app.web import create_app

PW = "Demo-pass-123"           # test-only; every account below has its own password
PASSWORDS = {"manager": PW, "staff": "Staff-pass-456"}


def make_app(tmp_path, with_users=True):
    path = tmp_path / "web.db"
    db = Database(path)
    db.init_schema()
    if with_users:
        auth = AuthService(db)
        boss = auth.create_user(None, "manager", "Ayşe Demir", Role.MANAGER, PASSWORDS["manager"])
        auth.create_user(boss, "staff", "Can Yılmaz", Role.STAFF, PASSWORDS["staff"])
    seed(PayGuardService(db, Settings(db_path=path), channels=[]))
    db.close()
    app = create_app(path, channels=[])
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def client(tmp_path):
    return make_app(tmp_path)


def csrf(c):
    return {"X-CSRF-Token": c.get("/api/csrf").json["token"]}


def login(c, username, password=None):
    token = c.get("/api/csrf").json["token"]
    r = c.post("/api/login", json={"username": username, "password": password or PASSWORDS[username]},
               headers={"X-CSRF-Token": token})
    assert r.status_code == 200, r.json
    return {"X-CSRF-Token": r.json["csrf"]}


def test_api_needs_login(client):
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/health").status_code == 200


def test_wrong_password_is_401(client):
    token = client.get("/api/csrf").json["token"]
    r = client.post("/api/login", json={"username": "staff", "password": "nope-nope-1"}, headers={"X-CSRF-Token": token})
    assert r.status_code == 401


def test_post_without_csrf_is_refused(client):
    h = login(client, "staff")
    assert client.post("/api/invoices/INV-3301/match").status_code == 403
    assert client.post("/api/invoices/INV-3301/match", headers=h).status_code == 200


def test_csrf_token_changes_after_login(client):
    before = client.get("/api/csrf").json["token"]
    h = login(client, "staff")
    assert h["X-CSRF-Token"] != before
    assert client.post("/api/invoices/INV-3301/match", headers={"X-CSRF-Token": before}).status_code == 403


def test_me_and_logout(client):
    h = login(client, "manager")
    assert client.get("/api/me").json["user"]["role"] == "MANAGER"
    client.post("/api/logout", headers=h)
    assert client.get("/api/me").status_code == 401


def test_staff_gets_403_on_approve_even_through_api(client):
    h = login(client, "staff")
    r = client.post("/api/invoices/INV-3298/approve", json={"reason": "I approve it"}, headers=h)
    assert r.status_code == 403
    assert client.get("/api/invoices/INV-3298").json["invoice"]["status"] == "NEEDS_APPROVAL"


def test_manager_approves_with_reason(client):
    h = login(client, "manager")
    assert client.post("/api/invoices/INV-3298/approve", json={}, headers=h).status_code == 400
    r = client.post("/api/invoices/INV-3298/approve", json={"reason": "Price agreed by phone"}, headers=h)
    assert r.status_code == 200 and r.json["invoice"]["status"] == "READY_TO_PAY"
    assert r.json["approved_by"] == "Ayşe Demir"


def test_dashboard_counts_and_filtered_list(client):
    login(client, "staff")
    d = client.get("/api/dashboard").json
    held = client.get("/api/invoices?status=ON_HOLD").json
    assert d["by_status"]["ON_HOLD"]["count"] == len(held) > 0
    assert all(i["status"] == "ON_HOLD" for i in held)


def test_po_summary_and_receipt_warning(client):
    h = login(client, "staff")
    s = client.get("/api/purchase-orders/PO-118/summary").json
    assert s["items"][0]["ordered"] == 100
    r = client.post("/api/receipts", json={"po_number": "PO-118", "lines": [{"item_code": "BOX-A", "quantity": 150}]}, headers=h)
    assert r.status_code == 201 and r.json["warnings"]
    r = client.post("/api/receipts", json={"po_number": "PO-118", "lines": [{"item_code": "NOPE", "quantity": 1}]}, headers=h)
    assert r.status_code == 400


def test_duplicate_number_check(client):
    h = login(client, "staff")
    existing = client.get("/api/invoices/INV-3301").json["invoice"]["supplier_invoice_no"]
    assert client.get(f"/api/invoices/check-number?po=PO-118&number={existing.lower()}").json
    r = client.post("/api/invoices", json={"po_number": "PO-118", "supplier_invoice_no": existing,
                                           "lines": [{"item_code": "BOX-A", "quantity": 1, "unit_price": "50"}]}, headers=h)
    assert r.status_code == 409


def test_pay_twice(client):
    h = login(client, "staff")
    assert client.post("/api/invoices/INV-3289/pay", json={"reference": "EFT-1"}, headers=h).status_code == 200
    assert client.post("/api/invoices/INV-3289/pay", json={}, headers=h).status_code == 409


def test_bank_change_holds_invoices(client):
    h = login(client, "staff")
    from app.database.seed import demo_iban
    r = client.post("/api/suppliers/S-4/bank", json={"iban": demo_iban(44), "reason": "Supplier letter, phoned"}, headers=h)
    assert r.status_code == 200
    assert client.get("/api/invoices/INV-3297").json["invoice"]["status"] == "ON_HOLD"


def test_unknown_invoice_is_404_and_frontend_served(client):
    login(client, "staff")
    assert client.get("/api/invoices/INV-0000").status_code == 404
    assert client.get("/").status_code in (200, 503)


# ------------------------------------------------------------- accounts
def test_first_start_creates_manager_once(tmp_path):
    c = make_app(tmp_path, with_users=False)
    assert c.get("/api/setup-status").json["needs_setup"] is True
    r = c.post("/api/setup", json={"display_name": "Rosha V", "username": "rosha", "password": "My-own-pass-1"}, headers=csrf(c))
    assert r.status_code == 201 and r.json["user"]["role"] == "MANAGER"
    assert c.get("/api/setup-status").json["needs_setup"] is False
    r = c.post("/api/setup", json={"display_name": "Evil", "username": "evil", "password": "Evil-pass-11"}, headers=csrf(c))
    assert r.status_code == 401        # can't create a second "first manager"


def test_sign_up_waits_for_manager_approval(client):
    r = client.post("/api/register", json={"display_name": "Farnam N", "username": "farnam", "password": "Farnam-pass-1"},
                    headers=csrf(client))
    assert r.status_code == 201
    token = client.get("/api/csrf").json["token"]
    r = client.post("/api/login", json={"username": "farnam", "password": "Farnam-pass-1"}, headers={"X-CSRF-Token": token})
    assert r.status_code == 401 and "approve" in r.json["error"]
    h = login(client, "manager")
    assert any(u["username"] == "farnam" and not u["active"] for u in client.get("/api/users").json)
    assert client.post("/api/users/farnam/approve", json={"role": "STAFF"}, headers=h).status_code == 200
    client.post("/api/logout", headers=h)
    login(client, "farnam", "Farnam-pass-1")
    assert client.get("/api/me").json["user"]["role"] == "STAFF"


def test_staff_cannot_manage_users(client):
    h = login(client, "staff")
    assert client.get("/api/users").status_code == 403
    assert client.post("/api/users/staff/role", json={"role": "MANAGER"}, headers=h).status_code == 403


def test_change_own_password(client):
    h = login(client, "staff")
    bad = client.post("/api/me/password", json={"current_password": "wrong-1", "new_password": "New-pass-789"}, headers=h)
    assert bad.status_code == 400
    ok = client.post("/api/me/password", json={"current_password": PASSWORDS["staff"], "new_password": "New-pass-789"}, headers=h)
    assert ok.status_code == 200
    client.post("/api/logout", headers=h)
    login(client, "staff", "New-pass-789")


def test_last_manager_cannot_be_removed_and_reset_password(client):
    h = login(client, "manager")
    assert client.post("/api/users/manager/role", json={"role": "STAFF"}, headers=h).status_code == 400
    assert client.post("/api/users/manager/deactivate", headers=h).status_code == 400
    temp = client.post("/api/users/staff/reset-password", headers=h).json["temporary_password"]
    client.post("/api/logout", headers=h)
    login(client, "staff", temp)
