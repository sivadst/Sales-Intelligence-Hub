# Sales Intelligence Hub

**Multi-Branch Sales & Payment Intelligence Platform**

A GUVI Data Science capstone by [Selvasiva S](https://github.com/sivadst). A manager can book a sale, accept several payments and explain the balance down to each receipt. A Super Admin can compare branches using the same ledger.

![Overview of 480 fictional bookings, balances and payment mix](docs/screenshots/overview.png)

[Sign in](docs/screenshots/login.png) · [Mobile view](docs/screenshots/mobile.png) · [Payment workflow](docs/screenshots/payment.png) · [Evaluation checklist](docs/REQUIREMENTS_CHECKLIST.md)

## Business problem

A ₹10,000 order with two payments is still one sale. Repeating its value beside each receipt can double reported revenue. This project separates bookings from cash movements, validates every receipt and gives managers a consistent view of their branches.

| Workspace | What you can do |
|---|---|
| Overview | Compare gross, received, pending, collection rate, sale count and open sales. Review trends and recent business. |
| Sales | Search customer, mobile, product or ID, book a sale and review its payments. |
| Payments | Confirm Cash, UPI or Card receipts. See balances, progress and chronological history. |
| Collections | Review unpaid and partially paid sales, inspect large balances and jump to payment entry. |
| Branch Analytics | Rank branches by gross, compare monthly trends, share, average sale, open ratio and collection efficiency. |
| SQL Analytics | Inspect and run all 20 GUVI questions with predefined SQL and explanations. |
| Reports | Download sales, payments, pending collections, branch performance, monthly sales and method totals as CSV or Excel. |

Filters select **booking dates** inclusively. Figures include all receipts on those sales, even later payments. Status means current status. The branch directory is independent of dates. Payment entry searches every sale allowed by the login. A new booking resets filters so it is visible.

## How it works

```mermaid
flowchart LR
  Browser --> Streamlit["Streamlit session and forms"]
  Streamlit --> Store["Python validation and role checks"]
  Store -->|Bound SQL| DB[("MySQL 8.4 / InnoDB")]
  DB -->|Scoped rows and totals| Views["Plotly charts and tables"]
  DB -->|Scoped rows| Export["Pandas and openpyxl"]
  CSV["Private CSVs or fictional seed"] --> Audit["Audit and reconcile"]
  Audit -->|Single transaction| DB
```

```mermaid
erDiagram
    branches ||--o{ customer_sales : books
    branches o|--o{ users : assigns
    customer_sales ||--o{ payment_splits : receives
    branches {
        int branch_id PK
        varchar branch_name UK
        varchar branch_admin_name
    }
    users {
        int user_id PK
        varchar username UK
        varchar password
        int branch_id FK
        enum role
        varchar email UK
    }
    customer_sales {
        int sale_id PK
        int branch_id FK
        date date
        varchar name
        varchar mobile_number UK
        varchar product_name
        decimal gross_sales
        decimal received_amount
        decimal pending_amount
        enum status
    }
    payment_splits {
        int payment_id PK
        int sale_id FK
        date payment_date
        decimal amount_paid
        varchar payment_method
        char request_id UK
    }
```

Argon2id verifies the password. Streamlit retains the user ID and reloads the account on each run. Super Admin can read and write across all branches. Admin has the same workflows for one branch. Python checks that scope before reads, writes and exports. Keep the shared MySQL runtime login private. It has no UPDATE or DELETE grant.

A BEFORE INSERT trigger locks the sale and validates date and balance. AFTER INSERT adds the payment to the running total and sets Open or Close. A stored generated column computes gross minus received. See [database notes](docs/DATABASE.md) and [the triggers](database/triggers.sql).

![A fictional booking after its first ₹4,000 payment](docs/screenshots/payment.png)

Collection rate is 100 × received / gross. Pending percentage is 100 × pending / gross. Average transaction value is gross / number of bookings. An undefined ratio has no numeric value. Money uses MySQL DECIMAL and Python Decimal. The brief provides no net-sales, deduction or payout formula, so those values remain undefined.

## Hosted demo

The [Railway setup guide](docs/HOSTING.md) covers a private MySQL service and a separate fictional dataset. The cloud launcher rejects the local GUVI schema.

## Setup on Windows

Use Python 3.11 and a running local MySQL Community Server 8.4 with a setup account allowed to create databases, triggers and users and issue grants. Verification used 8.4.11. From the repository in PowerShell, on a **fresh checkout** run the following.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set DB_PASSWORD to a strong local password for a dedicated runtime user. Keep DB_HOST at 127.0.0.1 and adjust DB_PORT if needed. Use a fresh schema named sales_intelligence_hub or append an underscore and a lowercase suffix. The default owner is root. To use another setup account set `$env:DB_OWNER` in PowerShell.

```powershell
python -m database.setup init
python -m database.setup grant
python -m database.setup demo
streamlit run app.py
```

The first command creates the database, tables and both triggers. It refuses populated schemas. The second creates the local runtime login if needed and applies grants. An existing login must already have the configured password. The third builds 480 fictional bookings across eight branches with 568 payments. Supply two distinct demo passwords when prompted, each at least 12 characters. Use **director** for Super Admin and **manager** for Chennai Admin. Open [the local app](http://127.0.0.1:8501). Stop it with Ctrl+C.

For repeated setup, an ignored `.env.setup` can supply DB_OWNER and DB_OWNER_PASSWORD. The ignored `.env.demo` can supply DEMO_SUPER_PASSWORD and DEMO_ADMIN_PASSWORD. Keep these files private. Replaying a seed never resets passwords. Normal app runs need only `.env` and the running database.

### Import the GUVI files privately

Keep the original CSVs outside Git. Use a separate schema in a fresh PowerShell session with the virtual environment activated. Review the local reconciliation report before authorizing replay.

```powershell
$folder = Read-Host 'Folder containing the four original CSVs'
python -m database.setup audit "$folder"
Invoke-Item .\private\reconciliation.csv
```

Close the report before import so Excel releases the file. For an already initialized schema skip init and grant.

```powershell
$env:DB_NAME = 'sales_intelligence_hub_guvi'
python -m database.setup init
python -m database.setup grant
python -m database.setup import "$folder" --replay-zero
streamlit run app.py
```

Use the supplied local accounts. Stop Streamlit and close this terminal to return to the default schema in a new session. See [data audit](docs/DATA_AUDIT.md).

## Findings from the supplied files

The original data has **8 branches, 9 accounts, 1,000 sales and 2,011 receipts**. These aggregates were verified after replay in a separate MySQL schema. Screenshots use fictional data.

| Measure | Verified result |
|---|---:|
| Booked gross | ₹3,67,68,000 |
| Collected | ₹1,90,28,113 |
| Outstanding | ₹1,77,39,887 |
| Collection rate | 51.75% |
| Average sale | ₹36,768 |

Kolkata led gross sales at ₹51,01,000. Card led both volume and value with 695 payments worth ₹66,08,008. All 1,000 bookings had an open balance. Question 12 independently summed receipts and found zero differences after replay.

## Tests

```powershell
python -m pytest -q
# With a private .env.setup containing DB_OWNER_PASSWORD
$env:SIH_TEST_MYSQL = '1'
python -m pytest -q
```

The first run skips integration tests by default. The second creates a unique test schema, loads fictional data twice, checks both roles, races two payments, runs the 20 questions and drives Streamlit. It removes only the schema it created. [Verification record](docs/REQUIREMENTS_CHECKLIST.md)

## Code and study guide

| Location | Purpose |
|---|---|
| [app.py](app.py), [.streamlit](.streamlit), [assets](assets) | Session gate, navigation and design |
| [database](database) | Schema, triggers, connector, import, demo and query library |
| [modules](modules) | Forms, dashboard, analytics, validation and downloads |
| [tests](tests) | Unit, MySQL and Streamlit tests |
| [Project walkthrough](docs/PROJECT_EXPLANATION.md) | File-by-file guide |
| [SQL walkthrough](docs/SQL_EXPLANATION.md) | All 20 questions and complete queries |
| [Viva practice](docs/VIVA_PREPARATION.md) · [Demo script](docs/DEMO_SCRIPT.md) | Evaluation preparation |

## Boundaries and next steps

The assignment requires a unique mobile per sale, which prevents repeat purchases on the same number. Age starts at booking because no due date exists. Reports reflect the current ledger. A historical as-of balance would require a separate payment cutoff. There is no reversal workflow. For a larger deployment, introduce customer identities, approved reversals, login throttling, stronger database isolation and server-side pagination. Confirm net revenue and sharing rules with the business before adding those metrics.

Earlier Git history contains published demonstration credentials and sample contact fields. Treat reused credentials as exposed and rotate them. This replacement preserves that history.
