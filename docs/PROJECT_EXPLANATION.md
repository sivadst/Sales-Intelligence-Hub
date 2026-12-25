# Explain the project in your own words

A customer buys a ₹10,000 course and pays in two parts. The branch manager needs to know how much was booked, how much actually came in and what is left to collect. The head office needs the same answers across branches. One order and two receipts have different meanings. That distinction drives the design.

## Follow a request

1. A browser opens Streamlit. Without a user ID the only workflow is the sign-in form. A bound lookup reads the user record. Argon2 verifies the salted hash. A failed login gives the same message for an unknown name and a wrong password.
2. A successful login stores the ID. Each rerun retrieves the current role and assignment. A Super Admin chooses any branch. An Admin sees only the assigned branch. Logout clears session state.
3. The date range and current status select sales. A common SQL prefix first creates authorized offices, then matching sales, then their payments. This means a January receipt for a December sale contributes to December's booking cohort.
4. The Overview queries totals and groups separately. The chart for sales uses sale rows. The chart for payment methods uses split rows. The two charts answer different questions.
5. The Sales form validates a name, ten digits, product, branch, booking date and exact positive amount. A new booking starts at zero received. Its ID leads directly to the payment screen.
6. The cashier confirms a method, amount and date. The service checks branch ownership again. The database lock, triggers and generated balance do the accounting. The screen reloads with the new totals. See [a worked example](DATABASE.md).
7. Collections lists open balances in descending order. Unpaid means zero received. Partial means positive received and positive pending. Age bands count calendar days since booking. A user can open payment entry directly from the selected sale.
8. Branch Analytics compares totals, rank and percentages. SQL Analytics displays the exact parameterized question before execution. Reports export only scoped rows, mask phones, omit authentication fields and protect spreadsheet cells.
9. On a failed write the database transaction rolls back. An invalid amount produces a field-level explanation. A connection failure prompts the user to check local setup. Reload the ledger after an uncertain connection failure before retrying.

## File-by-file walkthrough

| File | Input and work | Output and design reason |
|---|---|---|
| [app.py](../app.py) | main checks configuration and refreshes the account. login, sidebar and toolbar take form values and build a Filters record. | Only the selected authorized view runs. All seven workflows share one gate. |
| [connection.py](../database/connection.py) | settings reads dotenv and validates identifiers. transaction opens a connector session and dictionary cursor. | Named columns make results readable. It commits on success, rolls back errors and closes resources. Owner access is reserved for setup and tests. |
| [setup.py](../database/setup.py) | main selects audit, init, grant, import or demo. install reads SQL files. grant creates the local application account. | A repeatable Windows command separates schema creation from loading. It never clears an existing dataset. |
| [import_data.py](../database/import_data.py) | read_files checks headers. audit checks types, relationships, dates, money and totals. load inserts validated rows in dependency order. | Private reconciliation file, hashed accounts and verified ledger. Failures identify rows without printing their contents. |
| [demo.py](../database/demo.py) | sample uses two local passwords and a fixed random seed. | Fictional rows in the same shape as the CSVs, including unpaid, partial and closed examples. No dependency on private files. |
| [store.py](../database/store.py) | authenticate and current_user read accounts. scope restricts branch selection. fetch binds filters and a known question or report. add_sale and pay validate and insert. | A User, lists of dictionaries, or a new ID. All screens share the same authorization decisions. No free-form SQL. |
| [schema.sql](../database/schema.sql) | Defines four tables, constraints, indexes and generated pending. | MySQL enforces the basic bookkeeping rules even when a caller makes a mistake. |
| [triggers.sql](../database/triggers.sql) | Each insert locks its sale and applies one amount. | Current totals and status without a second application write. |
| [analytics.sql](../database/analytics.sql) | Twenty numbered read-only query bodies reference the common scope. | Exact GUVI outputs, with a grouped subtotal for Q12 and tied winners for Q18. |
| [validation.py](../modules/validation.py) | money parses fixed-point text. check_date and check_sale validate the same rules for forms and imports. | Decimal or a safe validation message. Excess precision is rejected before MySQL could round it. |
| [transactions.py](../modules/transactions.py) | sales, payments and collections take an authenticated account and selected sale. choose and details share lookup and history. | Forms, confirmation, ageing and progress. Each payment form carries a unique submission ID. |
| [overview.py](../modules/overview.py) | overview and branches combine database aggregates. leaders preserves ties. monthly_change checks consecutive months and the denominator. | Financial cards, comparisons and rule-based observations. No predictive model. |
| [analytics.py](../modules/analytics.py) | studio accepts a question number. interpret summarizes returned rows. reports selects a predefined dataset. | SQL, results, contextual explanation and authorized downloads. The session stores which question ran, then queries again on rerun. |
| [charts.py](../modules/charts.py) | chart takes labels and a measure, optionally grouping by branch. | Consistent Plotly lines, horizontal bars and rings. Hover labels show exact amounts. |
| [ui.py](../modules/ui.py) | tiles, balance, table and downloads turn scoped rows into display elements. | Escaped text, aligned money, 50-row pages and named downloads. Pagination here limits display size. |
| [formatting.py](../modules/formatting.py) | percent checks zero denominators. rupees groups Indian digits. public_rows masks fields. export passes a Pandas frame to CSV or openpyxl. | Download bytes remain in memory. A dangerous leading spreadsheet operator is prefixed with an apostrophe. |
| [test_core.py](../tests/test_core.py) | Malformed inputs, decimals, growth and spreadsheet samples. | Fast tests without MySQL. |
| [test_mysql.py](../tests/test_mysql.py) | A new isolated schema, two roles, deliberately conflicting payments and Streamlit AppTest. | Verifies invariants through real SQL, including permissions, rollback and the session gate. |

The theme and server binding live in `.streamlit/config.toml`. Centralized CSS styles custom tables, cards and the sidebar. `requirements.txt` pins the tested dependencies. `.env.example` lists runtime settings. The private CSVs and local credentials are ignored.

## Calculations you can demonstrate

For gross ₹10,000 and receipts ₹4,000, pending is ₹6,000. Collection rate is 4,000 ÷ 10,000 × 100 = 40%. Pending percentage is 60%. For two bookings of ₹10,000 and ₹20,000 the average sale is ₹15,000 regardless of the number of receipts. Calculate the overall collection rate from sums. Averaging branch percentages would give a tiny branch the same weight as a large one.

Branch share divides a branch's gross by selected gross. Open ratio divides open bookings by all bookings. A rank of one includes all branches tied for the largest gross. The method with the most receipts may differ from the method with the largest amount. For no sales, there is no meaningful average or rate. The assignment gives no formula for net sales, deductions or sharing.

## Why this stack

Python keeps validation and workflow code readable. MySQL combines exact money, constraints, transactions and triggers in the same engine. Direct Connector/Python statements make SQL visible during evaluation. Streamlit handles inputs, reruns and session state. Plotly supplies interactive charts. Pandas and openpyxl build small reports. Pytest captures business rules as repeatable examples. Short-lived database reads avoid sharing another user's cached financial data. A larger installation would need connection pooling, server-side pagination and consistent snapshots across dashboard panels.
