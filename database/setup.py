"""Run from the repository root with python -m database.setup."""

import argparse
import os
from getpass import getpass

from dotenv import load_dotenv

from database.connection import ROOT, ConfigurationError, mysql, settings, transaction
from database.demo import sample
from database.import_data import audit, load, read_files


def install():
    """Install into a fresh database only. Leave existing objects untouched."""
    name = settings()["database"]
    with transaction(owner=True, server=True) as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
        cur.execute(f"USE `{name}`")
        cur.execute("SHOW TABLES")
        if cur.fetchall():
            raise ValueError("Schema is populated. Use a new DB_NAME or skip init.")
        for file, delimiter in [("schema.sql", ";"), ("triggers.sql", "//")]:
            sql = (ROOT / "database" / file).read_text(encoding="utf8")
            sql = "\n".join(
                line for line in sql.splitlines() if not line.startswith("DELIMITER")
            )
            for statement in sql.split(delimiter):
                if statement.strip():
                    cur.execute(statement)


def grant(*, private_network=False):
    """Create the runtime login. Local setup never grants remote access."""
    cfg = settings()
    name = cfg["database"]
    host = "localhost"
    if private_network:
        if (
            not cfg["host"].endswith(".railway.internal")
            or cfg["database"] != "sales_intelligence_hub_demo"
        ):
            raise ConfigurationError
        host = "%"
    account = "'" + cfg["user"] + "'@'" + host + "'"
    with transaction(owner=True, server=True) as cur:
        cur.execute(
            f"CREATE USER IF NOT EXISTS {account} IDENTIFIED BY %s", (cfg["password"],)
        )
        # Confirm the configured login before granting access to an existing account.
        with transaction(server=True) as runtime:
            runtime.execute("SELECT CURRENT_USER() AS account")
            if runtime.fetchone()["account"] != cfg["user"] + "@" + host:
                raise ValueError("Use a dedicated runtime account.")
        for table, privileges in {
            "users": "SELECT (user_id,username,password,branch_id,role)",
            "branches": "SELECT",
            "customer_sales": "SELECT, INSERT (branch_id,date,name,mobile_number,product_name,gross_sales)",
            "payment_splits": "SELECT, INSERT (sale_id,payment_date,amount_paid,payment_method,request_id)",
        }.items():
            cur.execute(f"GRANT {privileges} ON `{name}`.{table} TO {account}")
    with transaction() as cur:
        cur.execute("SELECT branch_id FROM branches LIMIT 1")


def secret(key):
    return os.getenv(key) or getpass(key + " (hidden) ")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["audit", "init", "grant", "demo", "import"])
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--replay-zero", action="store_true")
    args = parser.parse_args()
    if args.action in ("audit", "import"):
        if not args.folder:
            parser.error("Supply the folder containing all four CSVs.")
        data = read_files(args.folder)
        balances = audit(data, ROOT / "private/reconciliation.csv")
        print({key: len(rows) for key, rows in data.items()})
        diff = sum(r != t for _, r, t, _ in balances)
        print(f"{diff} zero baselines differ. See private/reconciliation.csv.")
        if args.action == "audit":
            return
        if diff and not args.replay_zero:
            raise ValueError("Review the report before choosing --replay-zero.")
    if args.action == "demo":
        load_dotenv(ROOT / ".env.demo", interpolate=False)
        passwords = [secret(k) for k in ("DEMO_SUPER_PASSWORD", "DEMO_ADMIN_PASSWORD")]
        if min(map(len, passwords)) < 12 or passwords[0] == passwords[1]:
            raise ValueError("Use different demo passwords of 12 or more characters.")
        data = sample(*passwords)
        balances = audit(data)
    load_dotenv(ROOT / ".env.setup", interpolate=False)
    os.environ["DB_OWNER_PASSWORD"] = secret("DB_OWNER_PASSWORD")
    if args.action == "init":
        install()
        print("Tables and triggers installed.")
    elif args.action == "grant":
        grant()
        print("Local runtime access checked.")
    else:
        print(load(data, balances))


if __name__ == "__main__":
    try:
        main()
    except mysql.Error as exc:
        raise SystemExit(
            f"MySQL error {exc.errno}. Check service, settings, grants and schema."
        ) from None
    except ConfigurationError:
        raise SystemExit("Review .env and the setup guide.") from None
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
