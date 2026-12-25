# GUVI requirement traceability

Verified on Windows with Python 3.11.9, MySQL 8.4.11, Streamlit 1.69.0 and Chromium. The source brief has 15 pages. Page references below refer to that brief. The original files and per-sale audit remain local.

| Requirement | Implementation | Verification | Status | Limitation |
|---|---|---|---|---|
| Branch sales and normalized relationships, pp. 1–7 | database/schema.sql | Create new schema, insert seed and reject missing parent | Implemented and verified | Four tables. Received is a maintained summary. |
| Keys, unique mobile and email, role and status enums, pp. 3–7 | schema.sql and import_data.py | Inspect DDL, test duplicate mobile, check user scope and load all supplied IDs | Implemented and verified | One sale per mobile. |
| Automatically calculate net sales and monitor revenue sharing, pp. 1–2 | Scope recorded in README and PROJECT_EXPLANATION | Review all pages and CSV columns | Blocked | No deduction, sharing base, percentage or rounding rule supplied. |
| Split payments, generated balance and AFTER INSERT total, pp. 5–8 | triggers.sql and schema.sql | ₹10,000 → ₹4,000 → ₹6,000 in Chromium and pytest. Q12 verifies each total. | Implemented and verified | Running total assumes append-only records. |
| Secure database login, session and logout, pp. 8–9 | app.py and database/store.py | Invalid username/password, both demo roles, all nine original logins, logout and login gate | Implemented and verified | Local app. No MFA or password reset UI. |
| Branch isolation, pp. 8–9 | scope, fetch, add_sale and pay | Denied cross-branch writes and reads. Compared Admin results and exports with scoped Super Admin. | Implemented and verified | Role checks run in the application. Keep SQL credentials private. |
| Sales entry, payment history and open/closed status, p. 9 | modules/transactions.py | Browser submission, chronological receipts, balance refresh, settlement and Collections link | Implemented and verified | No edits or refunds. |
| Payment methods and pending percentage, pp. 9–10 | modules/overview.py and Q20 | Compare receipt sums, pending and gross with independent groupings | Implemented and verified | Booking-date scope includes subsequent payments. |
| Financial KPIs, branch comparison and trends, pp. 9–10 | overview.py, charts.py, store.py | Browser branch/status filters, AppTest date change, isolated database totals, empty results | Implemented and verified | Growth requires consecutive fully selected finished months. |
| Predefined SQL, pp. 9–11 | database/analytics.sql and modules/analytics.py | All 20 queries ran under both roles for original and fictional schemas. Checked Q12 and Q14 row counts. | Implemented and verified | Uses the bound scope prefix shown in the study guide. |
| Basic, aggregate, join, financial question counts, pp. 10–11 | Q1–5, Q6–10, Q11–15, Q16–20 | 5 + 5 + 5 + 5 exceeds 4 + 4 + 4 + 3 | Implemented and verified | Each question uses authorized data. |
| Schema, sample insertion, connector and documentation, p. 12 | database/setup.py, demo.py, connection.py, README and docs | Created schemas, verified restricted runtime access and repeated imports | Implemented and verified | MySQL owner privileges needed during setup. |
| Dashboard usability and interpretation, p. 12 | app.py and modules | Browser navigation and screenshots with synthetic data. Query explanations match executable SQL. | Implemented and verified | No formal accessibility certification or human evaluation score. |
| SQL optimization, p. 12 | schema indexes, Q12 subtotal, SQL aggregates | Executed with 1,000 bookings and 2,011 receipts | Implemented and verified | Production-scale load testing unverified. |
| Audit and safe rerun | import_data.py, DATA_AUDIT.md | 1,000 initial mismatches, explicit zero replay, 0 remaining mismatches, repeat run made no changes | Optional enhancement verified | Cannot verify events outside the extract. |
| Payment concurrency and duplicate protection | check_payment trigger, unique request_id | Two simultaneous ₹70 inserts on ₹100, one committed. Duplicate token rejected. | Optional enhancement verified | A new independent form is a new request. |
| CSV and Excel | modules/formatting.py | Opened generated workbooks, checked masked phones and formula protection. Browser downloaded both formats. | Optional enhancement verified | Exported names remain visible to authorized users. |
| Age bands and mobile layout | store.py, styles.css, transactions.py | Viewed age table and navigated to payment. Tested all seven views at four widths. | Optional enhancement verified | Age measures days since booking. Exact boundary dates were not tested individually. |

## Verification record

- `python -m pytest -q` with SIH_TEST_MYSQL set to 1 ran 40 passing cases. Integration tests use an isolated schema and real triggers. Without the flag, eight cases are skipped.
- Hosted launch checks cover target restrictions, removal of setup secrets, the assigned port and preserving existing demo data. These local tests do not establish cloud availability.
- Browser checks used 1440 × 900, 1366 × 768, 1024 × 768 and 390 × 844. All seven pages stayed inside the viewport. Wide tables scroll within their own container. The browser checked page width and representative screenshots were inspected visually.
- All 20 statements and all six report types ran for both roles on both datasets. Nonempty query results were converted to CSV and Excel and workbook row counts checked. The UI run button was exercised on Q1.
- The setup and test commands were verified in the working Python environment. Separate machines and server versions remain unverified.
- The evaluation timetable, external reference links and submission forms on pp. 12–15 are administrative information. No external evaluation booking or course submission was made.
