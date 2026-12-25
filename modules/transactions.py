"""Entry workflows keep financial writes separate from presentation."""

from datetime import date
from uuid import uuid4

import streamlit as st

from database.store import Filters, add_sale, fetch, pay
from modules.charts import chart
from modules.formatting import rupees
from modules.ui import balance, downloads, table, tiles
from modules.validation import METHODS, PRODUCTS


def details(user, sale_id):
    st.subheader("Payment history")
    history = fetch(user, Filters(), "History", sale_id=sale_id)
    if history:
        table(history, "Payment history")
    else:
        st.caption("No payments recorded.")


def choose(rows, key):
    options = {s["sale_id"]: s for s in rows}
    selected = st.selectbox(
        "Sale",
        list(options),
        required=True,
        format_func=lambda i: (
            f"#{i} · {options[i]['name']} · {options[i]['branch_name']} · {options[i]['product_name']}"
        ),
        key=key,
    )
    return options[selected]


def go_to_payment(row):
    if st.button("Record payment", type="primary", icon=":material/arrow_forward:"):
        st.session_state.target = row["sale_id"]
        st.session_state.view = "Payments"
        st.rerun()


def sales(user, filters, offices):
    if st.toggle("Add new sale"):
        with st.form("sale", border=True):
            a, b = st.columns(2)
            branch = a.selectbox(
                "Selling branch",
                list(offices),
                required=True,
                index=list(offices).index(filters.branch) if filters.branch else 0,
                format_func=offices.get,
                disabled=user.role == "Admin",
            )
            booked = b.date_input("Sale date", max_value=date.today())
            name = a.text_input("Customer name", max_chars=100)
            mobile = b.text_input("Mobile number", max_chars=10)
            product = a.selectbox("Product", PRODUCTS, required=True)
            amount = b.text_input("Gross sales (₹)", placeholder="10000.00")
            if st.form_submit_button("Create sale", type="primary"):
                sid = add_sale(user, branch, booked, name, mobile, product, amount)
                st.session_state.target = sid
                st.session_state.reset_filters = True
                st.session_state.flash = f"Sale #{sid} created. Filters reset to include it. Record the first payment below."
                st.session_state.view = "Payments"
                st.rerun()
    search = st.text_input(
        "Find sales",
        placeholder="Customer, mobile number, product or sale ID",
        icon=":material/search:",
    )
    rows = fetch(user, filters, "Search", search)
    table(rows, "Sales")
    if rows:
        downloads(rows, "Sales", False)
        st.subheader("Sale details")
        row = choose(rows, "sale_detail")
        balance(row)
        if row["pending_amount"]:
            go_to_payment(row)
        details(user, row["sale_id"])


def payments(user):
    state = st.session_state
    if "target" in state:
        state.payment_search = str(state.pop("target"))
        state.pop("payment_choice", None)
    search = st.text_input(
        "Find a sale",
        key="payment_search",
        placeholder="Sale ID or customer name",
        icon=":material/search:",
    )
    rows = fetch(user, Filters(), "Search", search)
    if not rows:
        st.info("No matching sales in your branches.")
        return
    if search.isdigit():
        rows.sort(key=lambda r: str(r["sale_id"]) != search)
    row = choose(rows, "payment_choice")
    sid = row["sale_id"]
    balance(row)
    if row["pending_amount"]:
        token = state.setdefault("token", str(uuid4()))
        with st.form(f"payment_{sid}_{token}", clear_on_submit=True):
            a, b, c = st.columns(3)
            amount = a.text_input("Payment amount (₹)", placeholder="0.00")
            method = b.selectbox("Payment method", METHODS, required=True)
            paid_on = c.date_input(
                "Payment date", min_value=row["date"], max_value=date.today()
            )
            confirm = st.checkbox(f"I confirm this payment for sale #{sid}.")
            if st.form_submit_button("Confirm payment", type="primary"):
                if not confirm:
                    st.warning("Check the confirmation box to continue.")
                else:
                    pid = pay(user, sid, amount, method, paid_on, token)
                    state.pop("token")
                    state.flash = f"Payment #{pid} recorded for sale #{sid}."
                    st.rerun()
    else:
        st.success("Settled in full. This sale is closed.")
    details(user, sid)


def collections(user, filters):
    rows = fetch(user, filters, "Pending collections")
    if not rows:
        st.info("No outstanding balances match the filters.")
        return
    unpaid = sum(r["received_amount"] == 0 for r in rows)
    tiles(
        [
            ("Outstanding", rupees(sum(r["pending_amount"] for r in rows)), "due"),
            ("Unpaid sales", unpaid, ""),
            ("Partially paid", len(rows) - unpaid, ""),
        ]
    )
    st.caption(
        "Age is measured from the booking date. The dataset contains no contractual due dates."
    )
    by_branch = {}
    for r in rows:
        by_branch[r["branch_name"]] = (
            by_branch.get(r["branch_name"], 0) + r["pending_amount"]
        )
    chart(
        "Outstanding by branch",
        [{"branch": k, "amount": v} for k, v in by_branch.items()],
        "branch",
        "amount",
    )
    table(rows, "Open balances")
    choices = {r["sale_id"]: r for r in rows}
    selected = st.selectbox(
        "Review sale",
        list(choices),
        required=True,
        format_func=lambda i: f"#{i} · {choices[i]['name']}",
    )
    row = choices[selected]
    balance(row)
    go_to_payment(row)
    details(user, selected)
