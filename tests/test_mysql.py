"""Opt in with SIH_TEST_MYSQL=1. Only a new, randomly named schema is used."""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from streamlit.testing.v1 import AppTest

from database import hosted
from database.connection import ROOT, mysql, transaction
from database.demo import sample
from database.import_data import audit, load
from database.setup import grant, install
from database.store import (
    QUESTIONS,
    REPORTS,
    Filters,
    add_sale,
    authenticate,
    fetch,
    pay,
)
from modules.formatting import export

pytestmark = pytest.mark.skipif(
    os.getenv("SIH_TEST_MYSQL") != "1", reason="MySQL suite needs explicit opt-in"
)
ALL = Filters()
TODAY = date.today()


@pytest.fixture(scope="module")
def accounts():
    load_dotenv(ROOT / ".env.setup", interpolate=False)
    name = "sales_intelligence_hub_test_" + uuid4().hex[:12]
    with pytest.MonkeyPatch.context() as env:
        env.setenv("DB_NAME", name)
        # CREATE without IF NOT EXISTS proves ownership before cleanup is allowed.
        with transaction(owner=True, server=True) as cur:
            cur.execute(f"CREATE DATABASE `{name}`")
        try:
            install()
            grant()
            super_pw, admin_pw = secrets.token_urlsafe(), secrets.token_urlsafe()
            data = sample(super_pw, admin_pw)
            rows = audit(data)
            load(data, rows)
            assert "No changes" in load(data, rows)
            director = authenticate("director", super_pw)
            manager = authenticate("manager", admin_pw)
            assert director.role == "Super Admin" and manager.branch_id == 1
            yield director, manager, admin_pw
        finally:
            with transaction(owner=True, server=True) as cur:
                cur.execute(f"DROP DATABASE `{name}`")


def new_sale(user, gross="10000", branch=1):
    return add_sale(
        user,
        branch,
        TODAY,
        "Test buyer",
        str(9100000000 + secrets.randbelow(100000000)),
        "DS",
        gross,
    )


def get(user, sid):
    return fetch(user, ALL, "Search", sale_id=sid)[0]


def record(user, sid, amount, token=None):
    return pay(user, sid, amount, "UPI", TODAY, token or str(uuid4()))


def test_hosted_restart_preserves_demo(accounts, monkeypatch):
    # Exercise the real startup path against the disposable local test database.
    monkeypatch.setattr(hosted, "DEMO_DB", os.environ["DB_NAME"])
    monkeypatch.setenv("DEMO_SUPER_PASSWORD", secrets.token_urlsafe())
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", secrets.token_urlsafe())
    sid = new_sale(accounts[0], "12.50", branch=2)
    hosted.provision()
    hosted.check_demo()
    assert get(accounts[0], sid)["pending_amount"] == Decimal("12.50")
    assert authenticate("manager", accounts[2]) == accounts[1]


def test_login_and_access(accounts):
    director, manager, _ = accounts
    assert authenticate("director", secrets.token_urlsafe()) is None
    assert authenticate("' OR 1=1", secrets.token_urlsafe()) is None
    sid = new_sale(director, branch=2)
    record(director, sid, "1")
    with pytest.raises(PermissionError):
        new_sale(manager, branch=2)
    with pytest.raises(PermissionError):
        record(manager, sid, "1")
    assert not fetch(manager, ALL, "History", sale_id=sid)
    assert not fetch(manager, ALL, "Search", sale_id=sid)
    for key in [*QUESTIONS, *REPORTS]:
        with pytest.raises(PermissionError):
            fetch(manager, Filters(2), key)
    assert all(r["sale_id"] != sid for r in fetch(manager, ALL, "Payment summary"))


def test_scope_and_totals(accounts):
    director, manager, _ = accounts
    assert len(QUESTIONS) == 20
    for q in [*QUESTIONS, *REPORTS]:
        own = fetch(manager, ALL, q)
        assert own == fetch(director, Filters(1), q)
        assert all(r.get("branch_id", 1) == 1 for r in own)
        if q in REPORTS and own:
            assert export(own) == export(fetch(director, Filters(1), q))
    scope = Filters(1, date(2025, 1, 1), date(2025, 6, 30), "Open")
    sales = fetch(manager, scope, "Sales summary")
    assert sales and all(
        s["status"] == "Open" and scope.start <= s["date"] <= scope.end for s in sales
    )
    totals = fetch(manager, scope, "Totals")[0]
    for key in ("gross_sales", "pending_amount", "received_amount"):
        assert sum(r[key] for r in sales) == totals[key]
    assert (
        sum(r["collected"] for r in fetch(manager, scope, 20))
        == totals["received_amount"]
    )
    assert (
        sum(r["amount_paid"] for r in fetch(manager, scope, 3))
        == totals["received_amount"]
    )
    assert len(fetch(manager, scope, 14)) == len(sales)
    assert all(
        r["received_amount"] == r["split_total"] for r in fetch(manager, scope, 12)
    )
    empty = Filters(start=date(2000, 1, 1), end=date(2000, 1, 1))
    assert (
        fetch(manager, empty, 6)[0]["gross_sales"] == 0
        and fetch(manager, empty, 10)[0]["average_sale"] is None
    )


def test_guvi_demo(accounts):
    _, user, _ = accounts
    sid = new_sale(user)
    record(user, sid, "4000")
    row = get(user, sid)
    assert (row["received_amount"], row["pending_amount"], row["status"]) == (
        4000,
        6000,
        "Open",
    )
    record(user, sid, "6000")
    row = get(user, sid)
    assert (row["received_amount"], row["pending_amount"], row["status"]) == (
        10000,
        0,
        "Close",
    )
    with pytest.raises(ValueError):
        record(user, sid, "0.01")


def test_duplicate_and_precision(accounts):
    user = accounts[0]
    sid = new_sale(user, "0.30")
    token = str(uuid4())
    record(user, sid, "0.10", token)
    with pytest.raises(mysql.IntegrityError):
        record(user, sid, "0.10", token)
    assert get(user, sid)["pending_amount"] == Decimal("0.20")
    record(user, sid, "0.20")
    assert get(user, sid)["status"] == "Close"
    with pytest.raises(mysql.IntegrityError):
        add_sale(
            user, 1, TODAY, "Duplicate", get(user, sid)["mobile_number"], "DS", "100"
        )


def raw_payment(sid, amount):
    with transaction() as cur:
        cur.execute(
            "INSERT INTO payment_splits(sale_id,amount_paid,payment_method,payment_date) VALUES (%s,%s,'Cash',CURRENT_DATE)",
            (sid, amount),
        )


def test_guards_and_permissions(accounts):
    user = accounts[0]
    sid = new_sale(user, "100")
    for invalid in ("-1", "0", "101"):
        with pytest.raises(mysql.Error):
            raw_payment(sid, invalid)
    with pytest.raises(mysql.Error):
        raw_payment(2147483647, "1")
    with pytest.raises(mysql.IntegrityError):
        new_sale(user, branch=2147483647)
    raw_payment(sid, "100")
    with pytest.raises(mysql.Error):
        raw_payment(sid, "1")
    assert get(user, sid)["pending_amount"] == 0
    with pytest.raises(mysql.Error), transaction() as cur:
        cur.execute("DELETE FROM payment_splits WHERE sale_id=%s", (sid,))
    with transaction(owner=True) as cur:
        cur.execute("SELECT COUNT(*) AS n FROM users WHERE password LIKE '$argon2id$%'")
        assert cur.fetchone()["n"] == 2


def test_concurrent(accounts):
    user = accounts[0]
    sid = new_sale(user, "100")
    barrier = Barrier(2)

    def compete(_):
        barrier.wait(timeout=10)
        try:
            raw_payment(sid, "70")
        except mysql.Error as exc:
            assert exc.errno in (1644, 1213)
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(compete, range(2))) == 1
    assert get(user, sid)["pending_amount"] == 30


def test_streamlit(accounts):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
    assert [b.label for b in app.button] == ["Sign in"]
    app.text_input[0].input("manager")
    app.text_input[1].input(accounts[2])
    app.button[0].click().run()
    app.date_input[0].set_value((date(2001, 1, 1), date(2001, 1, 31))).run()
    assert "No sales" in app.info[0].value
    app.date_input[0].set_value((date(2025, 1, 1), TODAY)).run()
    assert not app.info
    for label in [
        "Overview",
        "Sales",
        "Payments",
        "Collections",
        "Branch Analytics",
        "SQL Analytics",
        "Run query",
        "Reports",
        "Logout",
    ]:
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception and not app.error
    assert "user_id" not in app.session_state and [b.label for b in app.button] == [
        "Sign in"
    ]
