"""Teaching notes double as the source for the SQL study guide."""

from datetime import date

import streamlit as st

from database.store import QUESTIONS, SCOPE, fetch
from modules.charts import chart
from modules.formatting import CURRENCY, rupees
from modules.ui import downloads, table

# Purpose, reading guide, output, viva follow-up.
NOTES = {
    1: (
        "Inspect the sales ledger.",
        "Read each scoped booking once. Sort by its primary key.",
        "One row per sale with all financial fields",
        "Why can one mobile appear only once?",
    ),
    2: (
        "Check accessible branches.",
        "Read the authorized branch list. Sort it by ID independently of sales dates.",
        "Branch ID, city and administrator",
        "Why keep a branch without sales?",
    ),
    3: (
        "Trace individual receipts.",
        "Join receipts to scoped bookings in the CTE. Order by payment ID.",
        "One payment ID, sale ID, date, amount and method per split",
        "Does the largest ID imply the latest payment date?",
    ),
    4: (
        "Build a collection queue.",
        "Filter on the status enum. Sort the biggest balances first.",
        "Open sale details",
        "Who changes status?",
    ),
    5: (
        "Review Chennai bookings.",
        "Join using branch ID. Match the city in the branch table.",
        "Chennai sale details",
        "What happens for a Pune Admin?",
    ),
    6: (
        "Measure booked business.",
        "Sum the gross column once per sale. Return zero for an empty set.",
        "One gross total",
        "Why avoid joining raw splits?",
    ),
    7: (
        "Measure receipts against bookings.",
        "Sum the trigger-maintained balances. Replace a missing sum with zero.",
        "One received total",
        "How would you check it independently?",
    ),
    8: (
        "Measure remaining collections.",
        "Sum generated balances. Use zero when there are no bookings.",
        "One pending total",
        "How does this relate to Q6 and Q7?",
    ),
    9: (
        "Compare sales volume.",
        "Start with offices. Left join sales and count only non-null sale IDs per branch.",
        "Branch and transaction count, largest first",
        "Why would COUNT(*) miscount an empty branch?",
    ),
    10: (
        "Estimate typical booking size.",
        "Average gross over sale rows. Round to paise only at the end.",
        "Average sale or NULL with no bookings",
        "Why is an average of branch averages risky?",
    ),
    11: (
        "Make the sales ledger readable.",
        "Match the foreign key to the office primary key. Include the city beside each sale.",
        "Sale details and branch name",
        "Can this join multiply a sale?",
    ),
    12: (
        "Independently reconcile receipts.",
        "Group payments by sale first. Left join the subtotals and use zero for missing payments.",
        "Sale details and split total",
        "How would you find mismatches?",
    ),
    13: (
        "Compare branch revenue.",
        "Join each sale to its office. Group by unique branch name and sum gross.",
        "Branch and gross total, largest first",
        "Why is grouping by name safe here?",
    ),
    14: (
        "Find payment channels used per booking.",
        "Keep unpaid sales with a left join. Combine distinct methods in alphabetical order per sale.",
        "Sale details plus methods, NULL for unpaid",
        "Why use DISTINCT?",
    ),
    15: (
        "Identify the branch contact.",
        "Join each sale to its branch. Project the administrator name without joining user accounts.",
        "Sale details and branch administrator",
        "Why avoid the users table?",
    ),
    16: (
        "Prioritize larger balances.",
        "Compare the generated balance to a strict threshold. Order outstanding amounts high to low.",
        "Sales with more than ₹5,000 pending",
        "Does exactly ₹5,000 qualify?",
    ),
    17: (
        "Inspect the largest bookings.",
        "Sort by gross descending. Break ties by ID before limiting the result.",
        "Up to three sale records",
        "What if fourth place ties for third?",
    ),
    18: (
        "Recognize every leading office.",
        "Group by branch, retain positive totals and rank by gross. Select every row with rank one.",
        "All winning branches and their gross totals",
        "Why would LIMIT 1 lose information?",
    ),
    19: (
        "Track monthly bookings.",
        "Build a year-month key. Group by that key and total each financial column in date order.",
        "Month, sale count, gross, received and pending",
        "Why include the year?",
    ),
    20: (
        "Compare payment channels.",
        "Group scoped payment rows by method. Count and total the splits for each method.",
        "Method, split count and amount collected",
        "Must the most frequent method lead by value?",
    ),
}


def interpret(number, rows):
    if not rows:
        return "No matching records in this scope."
    first = rows[0]
    if number in (6, 7, 8, 10):
        key, value = next(iter(first.items()))
        return (
            f"{key.replace('_', ' ').capitalize()} · {rupees(value)}"
            if value is not None
            else "No bookings to average."
        )
    if number == 12:
        return f"{sum(r['received_amount'] != r['split_total'] for r in rows)} of {len(rows)} sales differ from the payment ledger."
    if number == 14:
        return f"{sum(bool(r['methods']) for r in rows)} of {len(rows)} sales have a recorded method."
    if number == 18:
        return (
            ", ".join(r["branch_name"] for r in rows)
            + " lead at "
            + rupees(first["gross_sales"])
            + "."
        )
    if number == 2:
        return f"{len(rows)} accessible branches, regardless of booking period."
    key = {
        3: "amount_paid",
        4: "pending_amount",
        9: "transactions",
        16: "pending_amount",
        20: "collected",
    }.get(number, "gross_sales")
    total = sum(r[key] for r in rows)
    return (
        f"{len(rows):,} rows · {key.replace('_', ' ').capitalize()} across these rows · "
        + (rupees(total) if key in CURRENCY else str(total))
    )


def studio(user, filters):
    groups = {"Basic": 1, "Aggregation": 6, "Joins": 11, "Financial tracking": 16}
    group = st.selectbox("Category", groups.keys(), required=True)
    start = groups[group]
    n = st.selectbox(
        "Business question",
        range(start, start + 5),
        required=True,
        format_func=lambda i: QUESTIONS[i][0],
    )
    _title, sql = QUESTIONS[n]
    st.write(" ".join(NOTES[n][:2]))
    with st.expander("Read SQL and scope parameters"):
        st.caption(
            "Parameters in order · branch twice, sale dates, status twice. NULL allows all permitted values."
        )
        st.code(SCOPE + sql + ";", language="sql")
    if st.button("Run query", icon=":material/play_arrow:", type="primary"):
        st.session_state.executed = (n, filters)
    if st.session_state.get("executed") != (n, filters):
        return
    rows = fetch(user, filters, n)
    st.write(interpret(n, rows))
    if rows:
        visuals = {
            9: ("branch_name", "transactions"),
            13: ("branch_name", "gross_sales"),
            17: ("sale_id", "gross_sales"),
            19: ("month", "gross_sales"),
            20: ("payment_method", "collected"),
        }
        if n in visuals:
            chart(
                NOTES[n][0],
                rows,
                *visuals[n],
                "line" if n == 19 else "bar",
                currency=n != 9,
            )
        table(rows, f"Question {n}")
        downloads(rows, f"Question {n}")


def reports(user, filters):
    title = st.selectbox(
        "Report",
        [
            "Sales summary",
            "Payment summary",
            "Pending collections",
            "Branch performance",
            "Monthly sales",
            "Payment methods",
        ],
        required=True,
    )
    rows = fetch(user, filters, title)
    st.caption(
        f"Generated {date.today():%d %b %Y} · {len(rows):,} rows · Mobile numbers masked"
    )
    if rows:
        totals = [
            (key, sum(row[key] for row in rows))
            for key in rows[0]
            if key in CURRENCY - {"average_sale"}
        ]
        st.write(
            "  ·  ".join(
                f"{key.replace('_', ' ').capitalize()} {rupees(total)}"
                for key, total in totals
            )
        )
        downloads(rows, title)
    table(rows, title)
