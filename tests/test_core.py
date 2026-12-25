import secrets
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from database.demo import sample
from database.import_data import audit
from database.store import Filters, User, scope
from modules.formatting import export, percent, rupees
from modules.overview import leaders, monthly_change
from modules.validation import check_sale, money


@pytest.mark.parametrize(
    "bad", ["0", "-1", "NaN", "Infinity", "1.999", "1e2", "10000000000", ""]
)
def test_invalid_amount(bad):
    with pytest.raises(ValueError):
        money(bad)


def test_precision_and_format():
    assert money("0.10") + money("0.20") == Decimal("0.30")
    assert percent(0, 0) == "—"
    assert percent(2, 3) == "66.67%"
    assert rupees(money("12345678.99")) == "₹1,23,45,678.99"


def test_scope_fails_closed():
    for user in (None, User(1, "x", "Admin", None), User(1, "x", "unknown", 1)):
        with pytest.raises(PermissionError):
            scope(user, None)


def test_no_false_growth():
    rows = [
        {"month": "2024-12", "gross_sales": 100},
        {"month": "2025-01", "gross_sales": 110},
    ]
    assert "10.00%" in monthly_change(rows)
    assert monthly_change(rows, Filters(end=date(2025, 1, 15))) is None
    rows[0]["month"] = "2024-11"
    assert monthly_change(rows) is None
    assert leaders([{"a": "X", "b": 1}, {"a": "Y", "b": 1}], "b", "a") == "X, Y"


@pytest.mark.parametrize("bad", ["", "1234567890", "mobile", "90000000000"])
def test_mobile(bad):
    with pytest.raises(ValueError):
        check_sale("Customer", bad, "DS", date.today())


@pytest.mark.parametrize("text", ["=1+1", " +1", "-3", "@SUM(A1)", "\t=3"])
def test_download(text):
    rows = [dict(name=text, mobile_number="9" * 10, gross_sales=Decimal("1.25"))]
    csv = export(rows).decode("utf-8-sig")
    assert "'" + text in csv and "9" * 10 not in csv
    sheet = load_workbook(BytesIO(export(rows, True))).active
    assert sheet["A2"].value == "'" + text
    assert sheet["C2"].data_type == "n" and sheet["C2"].value == 1.25


@pytest.mark.parametrize(
    "field,value",
    [
        ("sale_id", "999999"),
        ("amount_paid", "0"),
        ("amount_paid", "999999"),
        ("payment_method", "Other"),
        ("payment_date", "2024/01/01"),
    ],
)
def test_bad_batch(field, value):
    data = sample(secrets.token_hex(), secrets.token_hex())
    data["payment_splits"][0][field] = value
    with pytest.raises(ValueError):
        audit(data)


def test_conflict(tmp_path):
    data = sample(secrets.token_hex(), secrets.token_hex())
    data["customer_sales"][0]["received_amount"] = "1"
    with pytest.raises(ValueError):
        audit(data, tmp_path / "report.csv")
    assert (tmp_path / "report.csv").exists()
