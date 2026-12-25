"""Small reusable display components. HTML text is always escaped."""

from datetime import date
from html import escape

import streamlit as st

from modules.formatting import CURRENCY, export, public_rows, rupees


def brand():
    st.html(
        '<div class="brand"><div class="mark"><i></i><i></i><i></i></div>Sales Intelligence<br>Hub</div>'
    )


def tiles(items):
    cells = "".join(
        f'<div class="tile"><span>{escape(label)}</span><strong class="{style}">{escape(str(value))}</strong></div>'
        for label, value, style in items
    )
    st.html(f'<div class="tiles">{cells}</div>')


def cell(key, value):
    if key in CURRENCY:
        return rupees(value)
    if value is None:
        return "—"
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    if key.endswith("_pct"):
        return f"{value}%"
    if key == "status" and value in ("Open", "Close"):
        return f'<span class="{value}">{value}</span>'
    return escape(str(value))


def table(rows, label):
    if not rows:
        st.info("No records match this selection.")
        return
    if len(rows) > 50:
        pages = (len(rows) + 49) // 50
        page = st.number_input(
            f"{label} · Page of {pages}", 1, pages, step=1, key="page_" + label
        )
        page = max(1, min(page or 1, pages))
        rows = rows[(page - 1) * 50 : page * 50]
    data = public_rows(rows)

    def field(tag, key, text):
        style = (
            "number"
            if key in CURRENCY
            or key.endswith("_pct")
            or key in ("transactions", "days_open", "payments_count")
            else ""
        )
        return f'<{tag} class="{style}">{text}</{tag}>'

    header = "".join(
        field("th", k, escape(k.replace("_", " ").capitalize().replace(" pct", " %")))
        for k in data[0]
    )
    body = "".join(
        "<tr>" + "".join(field("td", k, cell(k, v)) for k, v in row.items()) + "</tr>"
        for row in data
    )
    st.html(
        f'<div class="ledger" tabindex="0"><table aria-label="{escape(label)}"><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def downloads(rows, title, excel=True):
    if not rows:
        return
    filename = title.lower().replace(" ", "_") + "_" + date.today().isoformat()
    with st.container(horizontal=True):
        for ext in ["csv", "xlsx"] if excel else ["csv"]:
            st.download_button(
                "Download " + ("Excel" if ext == "xlsx" else "CSV"),
                export(rows, ext == "xlsx"),
                file_name=filename + "." + ext,
                icon=":material/download:",
                on_click="ignore",
                mime="text/csv"
                if ext == "csv"
                else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )


def balance(row):
    tiles(
        [
            ("Gross sales", rupees(row["gross_sales"]), ""),
            ("Received", rupees(row["received_amount"]), "good"),
            ("Remaining", rupees(row["pending_amount"]), "due"),
        ]
    )
    rate = row["received_amount"] * 100 / row["gross_sales"]
    st.progress(int(rate), text=f"{rate:.2f}% collected · {row['status']}")
