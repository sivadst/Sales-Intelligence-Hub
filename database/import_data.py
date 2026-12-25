"""Audit without connecting to MySQL. Only approved, complete batches are loaded."""

import csv
import re
from collections import Counter
from datetime import date
from pathlib import Path

from argon2 import PasswordHasher

from database.connection import transaction
from modules.validation import METHODS, check_date, check_sale, money

FIELDS = {
    "branches": "branch_id branch_name branch_admin_name",
    "users": "user_id username password branch_id role email",
    "customer_sales": "sale_id branch_id date name mobile_number product_name gross_sales received_amount status",
    "payment_splits": "payment_id sale_id payment_date amount_paid payment_method",
}
HASHER = PasswordHasher()


def read_files(folder):
    data = {}
    for table, fields in FIELDS.items():
        with (Path(folder) / f"{table}.csv").open(
            encoding="utf-8-sig", newline=""
        ) as src:
            reader = csv.DictReader(src)
            if reader.fieldnames != fields.split():
                raise ValueError(f"Unexpected header in {table}.")
            data[table] = list(reader)
    return data


def audit(data, report=None):
    """Return per-sale balances or reject the batch with a non-sensitive error."""
    keys = {}
    errors = []
    for table, fields in FIELDS.items():
        primary = fields.split()[0]
        keys[table] = set()
        for line, row in enumerate(data[table], 2):
            try:
                if None in row or any(
                    v is None
                    or str(v) != str(v).strip()
                    or (v == "" and not (table == "users" and k == "branch_id"))
                    for k, v in row.items()
                ):
                    raise ValueError
                for key in fields.split():
                    v = row[key]
                    if key.endswith("_id"):
                        if key == "branch_id" and table == "users" and v == "":
                            row[key] = None
                        elif (
                            re.fullmatch("[1-9][0-9]*", str(v)) and int(v) <= 2147483647
                        ):
                            row[key] = int(v)
                        else:
                            raise ValueError
                    elif key in ("date", "payment_date"):
                        row[key] = date.fromisoformat(str(v))
                        if str(v) != row[key].isoformat():
                            raise ValueError
                        check_date(row[key])
                    elif key in ("gross_sales", "received_amount", "amount_paid"):
                        row[key] = money(v, key == "received_amount")
                if row[primary] in keys[table]:
                    raise ValueError
                keys[table].add(row[primary])
                if (
                    table == "branches"
                    and max(len(row["branch_name"]), len(row["branch_admin_name"]))
                    > 100
                ):
                    raise ValueError
                if (
                    table in ("users", "customer_sales")
                    and row["branch_id"] not in keys["branches"]
                ):
                    if table != "users" or row["branch_id"] is not None:
                        raise ValueError
                if table == "users":
                    if (
                        row["role"]
                        != ("Super Admin" if row["branch_id"] is None else "Admin")
                        or len(row["username"]) > 100
                        or len(row["email"]) > 255
                        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", row["email"])
                    ):
                        raise ValueError
                if table == "customer_sales":
                    check_sale(
                        row["name"],
                        row["mobile_number"],
                        row["product_name"],
                        row["date"],
                    )
                    if row["received_amount"] > row["gross_sales"] or row["status"] != (
                        "Close"
                        if row["received_amount"] == row["gross_sales"]
                        else "Open"
                    ):
                        raise ValueError
                if table == "payment_splits" and (
                    row["sale_id"] not in keys["customer_sales"]
                    or row["payment_method"] not in METHODS
                ):
                    raise ValueError
            except (ValueError, TypeError, KeyError):
                errors.append(f"{table} line {line}")
    for table, col in [
        ("users", "username"),
        ("users", "email"),
        ("branches", "branch_name"),
        ("customer_sales", "mobile_number"),
    ]:
        if len({str(r[col]).casefold() for r in data[table]}) != len(data[table]):
            errors.append(f"duplicate {table}.{col}")
    if errors:
        raise ValueError("Invalid data. Review " + ", ".join(errors[:12]))
    sales = {s["sale_id"]: s for s in data["customer_sales"]}
    totals = Counter()
    for p in data["payment_splits"]:
        if p["payment_date"] < sales[p["sale_id"]]["date"]:
            raise ValueError("Payment predates sale.")
        totals[p["sale_id"]] += p["amount_paid"]
    rows = [
        (i, s["received_amount"], totals[i], s["gross_sales"] - totals[i])
        for i, s in sales.items()
    ]
    if report:
        path = Path(report)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(
                ["sale_id", "source_received", "split_total", "pending_after_replay"]
            )
            writer.writerows(rows)
    if any(
        pending < 0 or received not in (0, total)
        for _, received, total, pending in rows
    ):
        raise ValueError(
            "Overpayment or conflicting nonzero receipts. Reconcile with the ledger first."
        )
    return rows


def load(data, balances):
    """Never merge into populated tables. Accept an exact replay as a no-op."""
    with transaction(owner=True) as cur:
        existing = False
        sizes = {}
        for table, fields in FIELDS.items():
            cur.execute(f"SELECT {','.join(fields.split())} FROM {table}")
            old = {r[fields.split()[0]]: r for r in cur.fetchall()}
            sizes[table] = len(old)
            if old:
                existing = True
            if existing and len(old) != len(data[table]):
                raise ValueError("Database already contains different records.")
            for row in data[table]:
                if not old:
                    break
                saved = old.get(row[fields.split()[0]])
                if not saved or any(
                    saved[k] != v
                    for k, v in row.items()
                    if k not in ("password", "received_amount", "status")
                ):
                    raise ValueError("Existing records differ. Choose an empty schema.")
        if existing and any(sizes[t] != len(data[t]) for t in FIELDS):
            raise ValueError("Incomplete existing dataset. Use an empty schema.")
        if not existing:
            for table, fields in FIELDS.items():
                cols = [
                    k for k in fields.split() if k not in ("received_amount", "status")
                ]
                sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['%s'] * len(cols))})"
                values = [
                    tuple(
                        HASHER.hash(row[k]) if k == "password" else row[k] for k in cols
                    )
                    for row in data[table]
                ]
                if values:
                    cur.executemany(sql, values)
        cur.execute(
            "SELECT sale_id,received_amount,pending_amount,status FROM customer_sales"
        )
        actual = {
            r["sale_id"]: (r["received_amount"], r["pending_amount"], r["status"])
            for r in cur.fetchall()
        }
        expected = {
            i: (total, pending, "Close" if not pending else "Open")
            for i, _, total, pending in balances
        }
        if actual != expected:
            raise ValueError("Post-import reconciliation failed.")
        return (
            "Existing financial records verified. No changes."
            if existing
            else "Imported and reconciled."
        )
