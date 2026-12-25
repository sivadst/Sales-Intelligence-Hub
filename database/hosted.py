"""Railway entry point for the fictional demo only. Local startup stays unchanged."""

import os
import sys
import time

from database.connection import ConfigurationError, mysql, settings, transaction
from database.demo import sample
from database.import_data import audit, load
from database.setup import grant, install

DEMO_DB = "sales_intelligence_hub_demo"
DEMO_LOGINS = {"director": "Super Admin", "manager": "Admin"}


def validate_target(config):
    """Reject missing configuration or accidental use of a live dataset."""
    if (
        config["database"] != DEMO_DB
        or not config["host"].endswith(".railway.internal")
        or config["user"] != "sih_demo_app"
        or len(config["password"]) < 20
    ):
        raise ConfigurationError


def check_demo():
    """Ensure this database contains the two demo accounts before serving traffic."""
    with transaction() as cur:
        cur.execute("SELECT username,role FROM users")
        if {r["username"]: r["role"] for r in cur.fetchall()} != DEMO_LOGINS:
            raise ConfigurationError
        cur.execute("SELECT COUNT(*) AS n FROM customer_sales")
        if cur.fetchone()["n"] < 480:
            raise ConfigurationError


def provision():
    """Create a fresh demo once. Never clear a schema or replay over new bookings."""
    passwords = [
        os.getenv(k, "") for k in ("DEMO_SUPER_PASSWORD", "DEMO_ADMIN_PASSWORD")
    ]
    owner = os.getenv("DB_OWNER_PASSWORD", "")
    if (
        not owner
        or min(map(len, passwords)) < 16
        or len(set([*passwords, owner, settings()["password"]])) != 4
    ):
        raise ConfigurationError
    with transaction(owner=True, server=True) as cur:
        cur.execute(
            "SELECT COUNT(*) AS n FROM information_schema.tables WHERE table_schema=%s",
            (DEMO_DB,),
        )
        if cur.fetchone()["n"]:
            check_demo()
            return
    data = sample(*passwords)
    balances = audit(data)
    install()
    load(data, balances)
    grant(private_network=True)


def start():
    config = settings()
    validate_target(config)
    port = int(os.environ["PORT"])
    if not 1 <= port <= 65535:
        raise ConfigurationError
    bootstrap = os.getenv("SIH_BOOTSTRAP") == "1"
    # A sleeping MySQL service may need a few seconds to accept connections.
    for attempt in range(12):
        try:
            with transaction(owner=bootstrap, server=True) as cur:
                cur.execute("SELECT 1")
            break
        except mysql.Error as exc:
            if exc.errno not in (2002, 2003, 2005, 2013, 2055) or attempt == 11:
                raise
            time.sleep(3)
    if bootstrap:
        provision()
    check_demo()
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("DB_OWNER", "DEMO_", "MYSQL", "SIH_BOOTSTRAP"))
    }
    os.execve(
        sys.executable,
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address=0.0.0.0",
            f"--server.port={port}",
            "--server.fileWatcherType=none",
            "--server.headless=true",
        ],
        env,
    )


if __name__ == "__main__":
    try:
        start()
    except mysql.Error as exc:
        raise SystemExit(
            f"MySQL error {exc.errno}. Check private host, database and grants."
        ) from None
    except (ConfigurationError, KeyError, ValueError):
        raise SystemExit(
            "Check Railway demo settings and database initialization."
        ) from None
