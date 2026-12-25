"""Sales Intelligence Hub · run with streamlit run app.py."""

from datetime import date
from html import escape

import streamlit as st

from database.connection import ROOT, ConfigurationError, mysql, settings
from database.store import Filters, authenticate, current_user, fetch
from modules import analytics, overview, transactions
from modules.ui import brand

st.set_page_config(page_title="Sales Intelligence Hub", layout="wide")
st.html(ROOT / "assets/styles.css")
state = st.session_state
PAGES = {
    "Overview": "space_dashboard",
    "Sales": "receipt_long",
    "Payments": "payments",
    "Collections": "account_balance_wallet",
    "Branch Analytics": "domain",
    "SQL Analytics": "database",
    "Reports": "description",
}


def login():
    with st.container(horizontal_alignment="center"):
        st.space("large")
        with st.container(width=410, key="login"):
            brand()
            st.caption("Multi-Branch Sales & Payment Intelligence Platform")
            st.subheader("Sign in")
            with st.form("signin", border=False, clear_on_submit=True):
                name = st.text_input("Username", max_chars=100)
                password = st.text_input("Password", type="password", max_chars=255)
                if st.form_submit_button("Sign in", type="primary", width="stretch"):
                    user = authenticate(name, password)
                    if not user:
                        st.error("Invalid username or password.")
                    else:
                        state.user_id = user.user_id
                        state.view = "Overview"
                        st.rerun()


def sidebar(user, offices):
    with st.sidebar, st.container(key="menu", gap="xsmall"):
        brand()
        st.divider()
        for page, icon in PAGES.items():
            active = state.view == page
            with st.container(key="active" if active else "link_" + icon):
                if st.button(
                    page,
                    icon=f":material/{icon}:",
                    type="tertiary",
                    width="stretch",
                    key="nav_" + icon,
                ):
                    state.view = page
                    state.pop("executed", None)
                    st.rerun()
        st.divider()
        st.text(user.username)
        st.caption(user.role + " · " + offices.get(user.branch_id, "All branches"))
        if st.button("Logout", icon=":material/logout:", width="stretch"):
            state.clear()
            st.rerun()


def toolbar(user, offices):
    if state.pop("reset_filters", False):
        for key in ("period", "branch", "status"):
            state.pop(key, None)
    options = list(offices)
    if user.role == "Super Admin":
        options.insert(0, 0)
    a, b, c = st.columns([1.5, 1, 0.8])
    span = fetch(user, Filters(), "Range")[0]
    first = span["earliest"] or date.today()
    dates = a.date_input(
        "Sale dates",
        (first, max(first, span["latest"] or date.today())),
        min_value=min(first, date(2000, 1, 1)),
        max_value=date.today(),
        format="DD/MM/YYYY",
        key="period",
        persist_state="session",
    )
    branch = b.selectbox(
        "Branch",
        options,
        format_func=lambda i: offices.get(i, "All branches"),
        disabled=user.role == "Admin",
        required=True,
        key="branch",
        persist_state="session",
    )
    status = c.selectbox(
        "Status",
        ["All statuses", "Open", "Close"],
        required=True,
        key="status",
        persist_state="session",
    )
    if len(dates) == 1:
        st.info("Select the end date to apply the range.")
        st.stop()
    return Filters(
        branch or None,
        *(dates or (date(1000, 1, 1), date.today())),
        None if status == "All statuses" else status,
    )


def main():
    settings()
    if "user_id" not in state:
        login()
        return
    user = current_user(state.user_id)
    offices = {r["branch_id"]: r["branch_name"] for r in fetch(user, Filters(), 2)}
    sidebar(user, offices)
    view = state.view
    context = (
        "All authorized sales"
        if view == "Payments"
        else "By sale date · Lifetime receipts"
    )
    st.html(f'<div class="heading"><h1>{escape(view)}</h1><span>{context}</span></div>')
    if "flash" in state:
        st.success(state.pop("flash"))
    if view == "Payments":
        transactions.payments(user)
        return
    filters = toolbar(user, offices)
    if view == "Sales":
        transactions.sales(user, filters, offices)
    else:
        render = {
            "Overview": overview.overview,
            "Collections": transactions.collections,
            "Branch Analytics": overview.branches,
            "SQL Analytics": analytics.studio,
            "Reports": analytics.reports,
        }
        render[view](user, filters)


try:
    main()
except ConfigurationError:
    st.error(
        "Copy .env.example to .env and configure the MySQL runtime login. See Setup in README.md."
    )
except PermissionError:
    state.clear()
    st.error("Access denied. Sign in again to refresh your permissions.")
    if st.button("Return to login"):
        st.rerun()
except ValueError as exc:
    st.error(str(exc))
except mysql.Error as exc:
    if exc.errno == 1062:
        st.error(
            "This mobile number or payment submission already exists. Refresh before retrying."
        )
    elif exc.errno in (1644, 1213, 1205):
        st.error(
            "Payment not accepted. Refresh the balance and check the date before retrying."
        )
    else:
        st.error(
            "Database unavailable. Check MySQL, .env, tables and permissions using the setup guide."
        )
