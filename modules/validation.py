"""Shared validation for interactive forms and file import."""

import re
from datetime import date
from decimal import Decimal

METHODS = ("Cash", "UPI", "Card")
PRODUCTS = ("DS", "DA", "BA", "FSD", "BI", "AI", "ML", "SQL")


def money(value, allow_zero=False):
    raw = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,10}(\.[0-9]{1,2})?", raw):
        raise ValueError("Enter a positive rupee amount with up to two decimal places.")
    amount = Decimal(raw)
    if not allow_zero and not amount:
        raise ValueError("The amount must be greater than zero.")
    return amount


def check_date(value):
    if type(value) is not date or value > date.today() or value.year < 1000:
        raise ValueError("Choose a valid date up to today.")


def check_sale(name, mobile, product, booked):
    check_date(booked)
    if not 1 <= len(name.strip()) <= 100 or not name.isprintable():
        raise ValueError("Enter a customer name of up to 100 characters.")
    if not re.fullmatch("[6-9][0-9]{9}", mobile):
        raise ValueError("Enter a ten-digit Indian mobile number starting with 6–9.")
    if product not in PRODUCTS:
        raise ValueError("Choose a listed product.")
