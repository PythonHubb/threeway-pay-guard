"""The argparse command line, run in-process with a temporary database."""
import pytest

from app.cli.main import main

PW = "Demo-pass-123"        # test-only passwords, each account has its own
STAFF_PW = "Staff-pass-456"


@pytest.fixture
def cli(tmp_path, monkeypatch, capsys):
    db = str(tmp_path / "cli.db")
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("TWPG_PASSWORD", PW)
    for var in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_EMAIL_TO"):
        monkeypatch.delenv(var, raising=False)

    def run(*args):
        code = main(["--db", db, *args])
        out = capsys.readouterr()
        return code, out.out + out.err

    def login(username):
        monkeypatch.setenv("TWPG_PASSWORD", STAFF_PW if username == "staff" else PW)
        return run("login", "--username", username)
    run.login = login
    assert run("init-db", "--seed")[0] == 0
    monkeypatch.setenv("TWPG_NEW_PASSWORD", PW)       # first account: no login needed
    assert run("user", "add", "--username", "manager", "--name", "Ayşe Demir", "--role", "manager")[0] == 0
    login("manager")
    monkeypatch.setenv("TWPG_NEW_PASSWORD", STAFF_PW)
    assert run("user", "add", "--username", "staff", "--name", "Can Yılmaz", "--role", "staff")[0] == 0
    run("logout")
    return run


def test_seed_creates_no_shared_accounts(tmp_path, capsys):
    db = str(tmp_path / "x.db")
    assert main(["--db", db, "init-db", "--seed"]) == 0
    out = capsys.readouterr().out
    assert "create the first manager account" in out and "password:" not in out
    assert main(["--db", db, "init-db", "--seed"]) == 1   # refuses to overwrite data


def test_demo_users_get_different_passwords(tmp_path, capsys):
    assert main(["--db", str(tmp_path / "y.db"), "init-db", "--seed", "--demo-users"]) == 0
    pws = [line.split("password: ")[1] for line in capsys.readouterr().out.splitlines() if "password: " in line]
    assert len(pws) == 2 and pws[0] != pws[1]


def test_commands_need_login(cli):
    code, out = cli("invoice", "list")
    assert code == 1 and "log in" in out.lower()


def test_login_whoami_logout(cli):
    assert cli.login("staff")[0] == 0
    assert "Finance staff" in cli("whoami")[1]
    cli("logout")
    assert cli("whoami")[0] == 1


def test_wrong_password(cli, monkeypatch):
    monkeypatch.setenv("TWPG_PASSWORD", "Wrong-pass-1")
    code, out = cli("login", "--username", "staff")
    assert code == 1 and "Wrong username or password" in out


def test_check_and_price_change_flow(cli):
    cli.login("staff")
    code, out = cli("invoice", "match", "INV-3301")
    assert code == 0 and "DECISION: PAY" in out
    code, out = cli("invoice", "set-price", "INV-3301", "--item", "BOX-A", "--price", "53.50",
                    "--reason", "Supplier sent revised bill")
    assert code == 0 and "DECISION: HOLD" in out
    code, out = cli("invoice", "match", "INV-3301")
    assert "NOT sent again" in out


def test_price_change_without_reason_is_refused_by_argparse(cli):
    cli.login("staff")
    with pytest.raises(SystemExit) as e:
        cli("invoice", "set-price", "INV-3301", "--item", "BOX-A", "--price", "53.50")
    assert e.value.code == 2


def test_staff_cannot_approve_manager_can(cli):
    cli.login("staff")
    code, out = cli("invoice", "approve", "INV-3298", "--reason", "Looks fine")
    assert code == 1 and "not allowed" in out
    cli.login("manager")
    code, out = cli("invoice", "approve", "INV-3298", "--reason", "Price agreed by phone")
    assert code == 0 and "READY TO PAY" in out and "Ayşe Demir" in out


def test_over_delivery_warning_in_cli(cli):
    cli.login("staff")
    code, out = cli("receipt", "add", "--po", "PO-118", "--line", "BOX-A:150")
    assert code == 0 and "WARNING" in out and "over-delivery" in out


def test_supplier_add_gets_code_and_duplicate_blocked(cli):
    cli.login("staff")
    code, out = cli("supplier", "add", "--name", "Brand New Co")
    assert code == 0 and "S-6" in out
    code, out = cli("supplier", "add", "--name", "anadolu packaging ltd")
    assert code == 1 and "already exists" in out


def test_pay_and_double_pay(cli):
    cli.login("staff")
    assert cli("invoice", "pay", "INV-3289", "--reference", "EFT-1")[0] == 0
    code, out = cli("invoice", "pay", "INV-3289")
    assert code == 1 and "already paid" in out


def test_report_json_and_alerts(cli):
    cli.login("staff")
    code, out = cli("report", "--format", "json")
    assert code == 0 and '"by_status"' in out
    code, out = cli("alerts")
    assert code == 0 and "Next step" in out


def test_notify_test_without_settings_does_not_claim_sent(cli):
    cli.login("staff")
    code, out = cli("notify-test")
    assert code == 1 and "NOT CONFIGURED" in out and "SENT" not in out.replace("NOT CONFIGURED", "")


def test_cli_account_approval(cli, monkeypatch, tmp_path):
    from app.config import Settings
    from app.database.connection import Database
    from app.services import AuthService
    cli.login("manager")
    db = Database(next(tmp_path.glob("cli.db")))
    AuthService(db).register("newbie", "New Person", "Newbie-pass-1")
    db.close()
    assert "waiting" in cli("user", "list")[1]
    assert cli("user", "approve", "--username", "newbie", "--role", "staff")[0] == 0
    monkeypatch.setenv("TWPG_PASSWORD", "Newbie-pass-1")
    assert cli("login", "--username", "newbie")[0] == 0
