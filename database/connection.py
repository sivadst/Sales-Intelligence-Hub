"""Open a short-lived MySQL transaction. Only setup uses the owner login."""

import os
import re
from contextlib import contextmanager
from pathlib import Path

import mysql.connector as mysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", interpolate=False)


class ConfigurationError(Exception):
    """Missing or unsafe local settings."""


def settings():
    name = os.getenv("DB_NAME", "sales_intelligence_hub")
    user = os.getenv("DB_USER", "")
    port = os.getenv("DB_PORT", "3306")
    if not (
        re.fullmatch(r"sales_intelligence_hub(?:_[a-z0-9_]+)?", name)
        and len(name) <= 64
        and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", user)
        and user.lower() != "root"
        and port.isdigit()
        and os.getenv("DB_PASSWORD")
    ):
        raise ConfigurationError
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(port),
        "database": name,
        "user": user,
        "password": os.environ["DB_PASSWORD"],
        "connection_timeout": 5,
        "charset": "utf8mb4",
        "time_zone": "+05:30",
    }


@contextmanager
def transaction(owner=False, server=False):
    config = settings()
    if owner:
        config.update(
            user=os.getenv("DB_OWNER", "root"), password=os.environ["DB_OWNER_PASSWORD"]
        )
    if server:
        config.pop("database")
    with mysql.connect(**config) as db:
        with db.cursor(dictionary=True, buffered=True) as cur:
            try:
                yield cur
                db.commit()
            except Exception:
                db.rollback()
                raise
