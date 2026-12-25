"""Sales booked in the selected period, including their lifetime collections."""

from calendar import monthrange
from datetime import date

import streamlit as st

from database.store import fetch
from modules.charts import chart
from modules.formatting import percent, rupees
from modules.ui import table, tiles


def leaders(rows, key, label):
    best = max(r[key] for r in rows)
    return ", ".join(r[label] for r in rows if r[key] == best)


def overview(user, filters):
    totals = fetch(user, filters, "Totals")[0]
    count = totals["transactions"]
    if not count:
        st.info("No sales in this period. Change the filters or add a sale.")
        return
    gross, paid, pending = (
        totals["gross_sales"],
        totals["received_amount"],
        totals["pending_amount"],
    )
    opened = int(totals["opened"])
    tiles(
        [
            ("Total sales", rupees(gross), ""),
            ("Total received", rupees(paid), "good"),
            ("Outstanding balance", rupees(pending), "due"),
            ("Collection rate", percent(paid, gross), ""),
            ("Total transactions", f"{count:,}", ""),
            ("Open sales", f"{opened:,}", ""),
        ]
    )
    methods = fetch(user, filters, 20)
    branches = fetch(user, filters, "Branch performance")
    monthly = fetch(user, filters, 19)
    left, right = st.columns([1.55, 1])
    with left:
        chart("Monthly gross sales", monthly, "month", "gross_sales", "line")
    with right:
        chart("Collections by method", methods, "payment_method", "collected", "ring")
    left, right = st.columns([1.55, 1])
    with left:
        chart("Sales by branch", branches, "branch_name", "gross_sales")
    with right:
        chart(
            "Collection progress",
            [
                {"balance": "Received", "amount": paid},
                {"balance": "Pending", "amount": pending},
            ],
            "balance",
            "amount",
            "ring",
        )
    with st.container(key="panel"):
        st.subheader("Collection insights")
        st.progress(
            (count - opened) * 100 // count,
            text="Closed sales as a share of transactions",
        )
        st.write(
            f"{count - opened} closed · {opened} open · {percent(count - opened, count)} fully settled · {percent(pending, gross)} of gross still pending"
        )
        st.write(
            "Highest gross sales · "
            + leaders(branches, "gross_sales", "branch_name")
            + " · "
            + rupees(branches[0]["gross_sales"])
        )
        if pending:
            st.write(
                "Largest outstanding balance by branch · "
                + leaders(branches, "pending_amount", "branch_name")
            )
        if methods:
            st.write(
                "Most frequent payment method · "
                + leaders(methods, "payments_count", "payment_method")
            )
        growth = monthly_change(monthly, filters)
        if growth:
            st.write(growth)
    st.subheader("Recent sales")
    table(fetch(user, filters, "Recent"), "Recent sales")


def monthly_change(rows, filters=None):
    """Compare only months fully covered by the date filter, excluding the current month."""
    if filters:
        complete = []
        for row in rows:
            year, month = map(int, row["month"].split("-"))
            first = date(year, month, 1)
            last = date(year, month, monthrange(year, month)[1])
            if filters.start <= first and last <= filters.end and last < date.today():
                complete.append(row)
        rows = complete
    if len(rows) < 2:
        return None
    prev, last = rows[-2:]

    def month_number(row):
        year, month = map(int, row["month"].split("-"))
        return year * 12 + month

    if month_number(last) - month_number(prev) != 1 or not prev["gross_sales"]:
        return None
    return f"Selected sales · {last['month']} vs {prev['month']} · " + percent(
        last["gross_sales"] - prev["gross_sales"], prev["gross_sales"]
    )


def branches(user, filters):
    rows = fetch(user, filters, "Branch performance")
    if not rows:
        st.info("No matching sales.")
        return
    st.caption(
        "Ranked by booked sales. Contribution is the share of the selected total."
    )
    table(rows, "Branch rankings")
    chart(
        "Monthly gross sales by branch",
        fetch(user, filters, "Branch trend"),
        "month",
        "gross_sales",
        "line",
        group="branch_name",
    )
    chart(
        "Collection efficiency (%)",
        rows,
        "branch_name",
        "collection_pct",
        currency=False,
    )
