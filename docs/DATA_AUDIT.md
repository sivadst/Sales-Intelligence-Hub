# Import and reconciliation record

The four CSVs were inspected locally. Run `python -m database.setup audit "folder"` for the validation and per-sale report. The command needs no database connection.

| File | Rows | Findings |
|---|---:|---|
| branches | 8 | Eight unique IDs and names. Every branch has sales and an assigned Admin. |
| users | 9 | Eight Admins mapped to eight branches. The one blank branch belongs to the Super Admin. Usernames and emails are unique. The plaintext passwords have only two distinct values. |
| customer_sales | 1,000 | Unique IDs and ten-digit mobile strings. Dates span 1 Jan through 30 Dec 2024. Every received value is zero and every status is Open. |
| payment_splits | 2,011 | Unique IDs, 1,000 referenced sales and no missing parents. Dates span 3 Jan 2024 through 8 Jan 2025. |

No repeated rows or primary keys, surrounding whitespace, unexplained blanks, invalid dates, negative amounts, zero payments, payments before booking, overpayments or invalid method labels were found. There were no repeated combinations of sale, date, method and amount. All eight branch usernames match their city. Dates use ISO year-month-day. Products include DS, DA, BA and FSD plus BI, AI, ML and SQL in the source. The application accepts those eight codes.

## Why every sale differed

343 sales have one receipt, 303 have two and 354 have three. Each sum is positive and below the booking amount. A zero starting value is consistent with a pre-trigger snapshot. The files alone cannot establish whether there were other receipts outside this extract.

1. Validate every row and parent ID. Convert the Super Admin's blank branch to SQL NULL. Keep mobile values as text. Hash passwords with independent Argon2id salts.
2. Group by sale ID using exact arithmetic. Write ID, source received, split total and pending to the ignored `private/reconciliation.csv`. Invalid structural rows stop the batch before reconciliation. Review the reported table and line numbers privately.
3. A conflicting nonzero receipt total or an overpayment blocks import. Zero mismatches require the deliberate `--replay-zero` choice. Resolve incomplete histories with the source owner before replay.
4. Insert branches, accounts, sales without receipt fields, and splits in one transaction. Preserve IDs. A matching nonzero source total also starts at zero and is rebuilt by the trigger.
5. Compare every stored receipt, pending balance and status with the independent totals. A discrepancy rolls back the batch. Repeat runs check source records and financial state while leaving passwords unchanged. Additional live data or conflicting IDs require a separate schema.

All 1,000 zero baselines were replayed. Gross ₹3,67,68,000 less receipts ₹1,90,28,113 equals pending ₹1,77,39,887. Pending share is 48.25%. All statuses remained Open. Question 12 returned zero differences. A second import reported unchanged records. All nine original accounts authenticated locally. There were no discarded or invented payments.

| Method | Payments | Received |
|---|---:|---:|
| Card | 695 | ₹66,08,008 |
| Cash | 669 | ₹63,87,006 |
| UPI | 647 | ₹60,33,099 |

Keep the report, names, phones, emails and credentials private. Hashing cannot make reused source passwords strong. Use the fictional accounts for demonstrations and rotate reused passwords before broader access.
