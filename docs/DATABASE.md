# Database walkthrough

Start with the [relationship diagram](../README.md#how-it-works), [schema](../database/schema.sql) and [triggers](../database/triggers.sql). The setup command selects the configured schema before running the files. Use InnoDB for transactions and row locks. The tested server was MySQL 8.4.11 with strict SQL mode.

## Why four tables

- A branch owns many bookings and can have several administrators. Its name and contact person belong in one row.
- A user has a unique username and email. An Admin needs a valid branch. A Super Admin has NULL branch. The role check prevents a missing assignment from becoming global access.
- A sale contains the customer and product specified by GUVI. Mobile is a unique string. The rule permits only one booking per number, so this design would need a separate customer table for repeat purchases.
- Each split references a single sale. Its branch follows from the sale. A nullable unique request_id is the sole extra column. It identifies a submitted form. Historical receipts use their supplied payment IDs and NULL request IDs.

Amounts are DECIMAL(12,2), with up to ten digits before the decimal point. CHECK constraints reject nonpositive amounts and contradictory statuses. Indexes support branch and date ranges, all-branch date ranges and chronological payment retrieval. Use EXPLAIN on a query with realistic parameters to see which index MySQL chooses.

## A payment inside one transaction

| Event | Gross | Received | Pending | Status |
|---|---:|---:|---:|---|
| Booking | ₹10,000 | ₹0 | ₹10,000 | Open |
| Cash ₹4,000 | ₹10,000 | ₹4,000 | ₹6,000 | Open |
| UPI ₹6,000 | ₹10,000 | ₹10,000 | ₹0 | Close |

1. Python checks role, sale ID, amount, date and method. It inserts a payment with a fresh submission key.
2. **check_payment**, before insert, reads the parent using FOR UPDATE. It rejects a missing sale, nonpositive payment, excess payment, a date before booking or a future date. A competing insert must obtain the same lock. It will see the committed balance or fail and roll back.
3. **apply_payment**, after insert, uses a running sum. For an empty ledger the total is zero. If the previous total equals the sum of earlier rows, adding the new row once gives the new sum. Status is assigned first using the previous amount plus the new payment. This ordering matters in a MySQL single-table UPDATE. The second assignment increments received.
4. MySQL regenerates pending as gross minus received. The application commits and then rereads the sale. If a constraint fails, the transaction rolls back and there is no partial receipt.

Q12 independently groups the full payment history and compares it with the running sum. This design depends on append-only payments and trusted setup. There are no edit or delete triggers. The runtime account can insert only named input columns, read branches and financial data, and read the user fields needed for login. Never give the owner credential to a dashboard user. Manual changes by the database owner can invalidate a running total.

## Independent check

For an authorized database owner on a local test schema, this should return no rows.

```sql
SELECT s.sale_id, s.received_amount, COALESCE(SUM(p.amount_paid),0) AS ledger_total
FROM customer_sales s
LEFT JOIN payment_splits p USING (sale_id)
GROUP BY s.sale_id, s.received_amount
HAVING s.received_amount <> ledger_total;
```

The app provides the same comparison in the authorized scope through question 12. Check `SHOW TRIGGERS` and `SHOW CREATE TABLE customer_sales` if the result differs. Pause writes and investigate the source ledger before any correction.
