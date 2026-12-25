"""Reproducible fictional transactions. Never copy customer data into a demo."""

from datetime import date, timedelta
from random import Random

from database.import_data import FIELDS
from modules.validation import METHODS, PRODUCTS


def sample(super_password, admin_password):
    rng = Random(17)
    data = {key: [] for key in FIELDS}

    def add(table, *values):
        data[table].append(dict(zip(FIELDS[table].split(), values, strict=True)))

    for i, city in enumerate(
        (
            "Chennai",
            "Mumbai",
            "Delhi",
            "Pune",
            "Hyderabad",
            "Kolkata",
            "Bengaluru",
            "Ahmedabad",
        ),
        1,
    ):
        add("branches", i, city, f"Manager {i}")
    add(
        "users",
        1,
        "director",
        super_password,
        "",
        "Super Admin",
        "director@example.invalid",
    )
    add("users", 2, "manager", admin_password, 1, "Admin", "manager@example.invalid")
    for i in range(1, 481):
        booked = date(2025, 1, 1) + timedelta(days=rng.randrange(350))
        gross = rng.randrange(8, 55) * 1000
        add(
            "customer_sales",
            i,
            rng.randrange(1, 9),
            booked,
            f"Demo customer {i:03}",
            f"900000{i:04}",
            rng.choice(PRODUCTS),
            gross,
            0,
            "Open",
        )
        parts = rng.choice(
            [
                [],
                [gross // 2],
                [gross // 4, gross // 2],
                [gross],
                [gross // 2, gross // 2],
            ]
        )
        for j, amount in enumerate(parts):
            add(
                "payment_splits",
                len(data["payment_splits"]) + 1,
                i,
                booked + timedelta(days=j * 5),
                amount,
                rng.choice(METHODS),
            )
    return data
