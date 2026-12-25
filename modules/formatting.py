"""Rupees, percentages and safe, typed reports."""

from decimal import Decimal
from io import BytesIO

import pandas as pd

CURRENCY = {
    "gross_sales",
    "received_amount",
    "pending_amount",
    "amount_paid",
    "average_sale",
    "split_total",
    "collected",
}


def rupees(amount):
    if amount is None:
        return "—"
    whole, cents = f"{abs(amount):.2f}".split(".")
    tail = whole[-3:]
    head = whole[:-3]
    while head:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    return (
        ("−" if amount < 0 else "")
        + "₹"
        + tail
        + ("." + cents if cents != "00" else "")
    )


def percent(part, total):
    return f"{Decimal(part) * 100 / total:.2f}%" if total else "—"


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def public_rows(rows):
    result = []
    for row in rows:
        clean = {
            k: safe(v)
            for k, v in row.items()
            if k not in ("password", "email", "request_id")
        }
        if "mobile_number" in clean:
            clean["mobile_number"] = "******" + str(row["mobile_number"])[-4:]
        result.append(clean)
    return result


def export(rows, excel=False):
    frame = pd.DataFrame(public_rows(rows))
    if not excel:
        return frame.to_csv(index=False).encode("utf-8-sig")
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Sales Intelligence")
        sheet = writer.sheets["Sales Intelligence"]
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            name = column[0].value
            sheet.column_dimensions[column[0].column_letter].width = max(
                19, len(name) + 4
            )
            if name in CURRENCY or name.endswith("_pct"):
                for cell in column[1:]:
                    if cell.value is not None:
                        cell.value = Decimal(str(cell.value))
                        cell.number_format = (
                            '"₹"#,##0.00' if name in CURRENCY else '0.00"%"'
                        )
    return output.getvalue()
