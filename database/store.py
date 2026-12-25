"""One authorization boundary for every page, report and predefined question."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from database.connection import ROOT, transaction
from modules.validation import METHODS, check_date, check_sale, money


@dataclass(frozen=True)
class User:
    user_id: int
    username: str
    role: str
    branch_id: int | None


@dataclass(frozen=True)
class Filters:
    branch: int | None = None
    start: date = date(1000, 1, 1)
    end: date = date.max
    status: str | None = None


def authenticate(username, password):
    with transaction() as cur:
        cur.execute(
            "SELECT user_id,username,password,role,branch_id FROM users WHERE username=%s",
            (username.strip(),),
        )
        row = cur.fetchone()
    if row:
        try:
            PasswordHasher().verify(row.pop("password"), password)
            return User(**row)
        except (VerificationError, InvalidHashError):
            return None
    return None


def current_user(user_id):
    with transaction() as cur:
        cur.execute(
            "SELECT user_id,username,role,branch_id FROM users WHERE user_id=%s",
            (user_id,),
        )
        row = cur.fetchone()
        if not row:
            raise PermissionError
        return User(**row)


def scope(user, branch):
    if not isinstance(user, User):
        raise PermissionError
    if user.role == "Super Admin" and user.branch_id is None:
        return branch
    if user.role == "Admin" and user.branch_id and branch in (None, user.branch_id):
        return user.branch_id
    raise PermissionError


SCOPE = """WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
"""
QUESTIONS = {}
for entry in (
    (ROOT / "database/analytics.sql").read_text(encoding="utf8").strip().split(";")
):
    if entry.strip():
        title, sql = entry.strip().split("\n", 1)
        QUESTIONS[len(QUESTIONS) + 1] = (title[3:], sql)

REPORTS = {
    "Sales summary": 11,
    "Payment summary": 3,
    "Payment methods": 20,
    "Monthly sales": 19,
    "Pending collections": """SELECT s.sale_id,s.name,b.branch_name,s.date,s.gross_sales,
        s.status,s.received_amount,s.pending_amount,DATEDIFF(CURRENT_DATE,s.date) AS days_open,
        CASE WHEN DATEDIFF(CURRENT_DATE,s.date)<=30 THEN '0–30'
             WHEN DATEDIFF(CURRENT_DATE,s.date)<=60 THEN '31–60'
             WHEN DATEDIFF(CURRENT_DATE,s.date)<=90 THEN '61–90'
             ELSE 'Above 90' END AS age_band
        FROM sales s JOIN offices b USING (branch_id)
        WHERE s.status='Open' ORDER BY pending_amount DESC,s.sale_id""",
    "Branch performance": """SELECT DENSE_RANK() OVER(ORDER BY SUM(gross_sales) DESC) AS ranking,
        b.branch_name, SUM(gross_sales) AS gross_sales, SUM(received_amount) AS received_amount,
        SUM(pending_amount) AS pending_amount, COUNT(*) AS transactions,
        ROUND(AVG(gross_sales),2) AS average_sale,
        ROUND(100*SUM(received_amount)/NULLIF(SUM(gross_sales),0),2) AS collection_pct,
        ROUND(100*AVG(status='Open'),2) AS open_pct,
        ROUND(100*SUM(gross_sales)/NULLIF(SUM(SUM(gross_sales)) OVER(),0),2) AS share_pct
        FROM sales s JOIN offices b USING (branch_id)
        GROUP BY b.branch_name ORDER BY ranking,b.branch_name""",
    "Branch trend": """SELECT DATE_FORMAT(date,'%Y-%m') AS month,branch_name,
        SUM(gross_sales) AS gross_sales, SUM(received_amount) AS received_amount
        FROM sales JOIN offices USING (branch_id)
        GROUP BY month,branch_name ORDER BY month,branch_name""",
    "Range": "SELECT MIN(date) AS earliest, MAX(date) AS latest FROM sales",
    "Totals": """SELECT COUNT(*) AS transactions, SUM(status='Open') AS opened,
        SUM(gross_sales) AS gross_sales,SUM(received_amount) AS received_amount,
        SUM(pending_amount) AS pending_amount FROM sales""",
    "Recent": """SELECT sale_id,date,name,branch_name,product_name,gross_sales,pending_amount,status
        FROM sales JOIN offices USING (branch_id) ORDER BY date DESC,sale_id DESC LIMIT 8""",
}


def fetch(user, filters, key, search="", sale_id=None):
    """Only trusted SQL bodies can enter this function. All values are bound."""
    branch = scope(user, filters.branch)
    params = [
        branch,
        branch,
        filters.start,
        filters.end,
        filters.status,
        filters.status,
    ]
    if isinstance(REPORTS.get(key), int):
        key = REPORTS[key]
    if key == "History":
        sql = "SELECT * FROM payments WHERE sale_id=%s ORDER BY payment_date,payment_id"
        params.append(sale_id)
    elif key == "Search":
        sql = """SELECT s.*,b.branch_name FROM sales s JOIN offices b USING (branch_id)
            WHERE (CAST(s.sale_id AS CHAR)=%s OR LOCATE(%s,s.name)>0 OR
                LOCATE(%s,s.mobile_number)>0 OR LOCATE(%s,s.product_name)>0)
            ORDER BY s.sale_id DESC"""
        params.extend([search.strip()] * 4)
        if sale_id is not None:
            sql = "SELECT * FROM sales WHERE sale_id=%s"
            params = params[:6] + [sale_id]
    else:
        sql = QUESTIONS[key][1] if isinstance(key, int) else REPORTS[key]
    with transaction() as cur:
        cur.execute(SCOPE + sql, tuple(params))
        return cur.fetchall()


def add_sale(user, branch, booked, name, mobile, product, gross):
    scope(user, branch)
    name, mobile = name.strip(), mobile.strip()
    check_sale(name, mobile, product, booked)
    with transaction() as cur:
        cur.execute(
            """INSERT INTO customer_sales (branch_id,date,name,mobile_number,product_name,gross_sales)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
            (branch, booked, name, mobile, product, money(gross)),
        )
        return cur.lastrowid


def pay(user, sale_id, amount, method, paid_on, token):
    branch = scope(user, None)
    check_date(paid_on)
    amount = money(amount)
    if method not in METHODS:
        raise ValueError("Choose a supported payment method.")
    with transaction() as cur:
        cur.execute(
            """SELECT date,pending_amount FROM customer_sales
                       WHERE sale_id=%s AND (%s IS NULL OR branch_id=%s)""",
            (sale_id, branch, branch),
        )
        sale = cur.fetchone()
        if not sale:
            raise PermissionError
        if amount > sale["pending_amount"] or paid_on < sale["date"]:
            raise ValueError("Check the remaining balance and payment date.")
        # The trigger rechecks the current balance under an exclusive row lock.
        cur.execute(
            """INSERT INTO payment_splits (sale_id,amount_paid,payment_method,payment_date,request_id)
                       VALUES (%s,%s,%s,%s,%s)""",
            (sale_id, amount, method, paid_on, str(UUID(token))),
        )
        return cur.lastrowid
