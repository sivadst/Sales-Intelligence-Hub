# Reading the 20 GUVI queries

The PDF asks for four basic, four aggregate, four join and three financial queries. The studio offers five in each category. Each listing below is the full statement sent through MySQL Connector/Python. The short bodies live in [analytics.sql](../database/analytics.sql). The common prefix comes from [store.py](../database/store.py).

## Read the scope first

1. **offices** filters branches using the authorized branch ID. A Super Admin may request every branch. An Admin always gets their own ID.
2. **sales** joins only those offices, applies both booking-date endpoints and optionally checks status.
3. **payments** joins to the selected sale IDs. It includes later receipts on those bookings. Internal submission tokens stay private.

The six `%s` placeholders take branch, branch, start, end, status, status in that order. Python binds them as data. To study one query in Workbench on a fictional schema, replace them in order with `1`, `1`, `'2025-01-01'`, `'2025-12-31'`, `NULL`, `NULL`. This models all Chennai bookings for 2025 in the demo. The application handles authorization before binding. Never let an end user supply SQL.

## Concepts to explain aloud

| Term | Example in this system |
|---|---|
| Primary key | A stable row identity. Two identical-looking payments still have distinct payment IDs. |
| Foreign key | A payment's sale ID must exist in customer_sales. |
| Normalization | Branch facts live once. Repeating payments become separate rows. The trigger-maintained receipt total is a deliberate summary. |
| JOIN | Combine matching keys. INNER JOIN requires a match. LEFT JOIN keeps the left record even if the other side is absent. |
| GROUP BY | Create one group per branch, sale or month before summarizing. |
| Aggregate | SUM totals values, COUNT counts records and AVG computes their mean. NULL values are ignored by these column aggregates. |
| HAVING | Filter groups after aggregation, as in Q18. WHERE filters rows before grouping. |
| Subquery | A query inside another query. Q12 builds one receipt subtotal per sale first. |
| CTE | A named query valid for one statement. The prefix defines the authorized records once. |
| Window function | DENSE_RANK labels each grouped branch while retaining tied winners. |
| Trigger | MySQL code that runs on an event. AFTER INSERT applies one new payment to the running sum. |
| Generated column | MySQL derives pending from gross and received every time they change. |
| Index | A lookup structure. The sale and payment-date index helps fetch one sale's history in order. |
| Transaction | One unit of work. The insert and trigger effects succeed or fail together. |
| COMMIT | Make successful changes durable and release locks. |
| ROLLBACK | Undo uncommitted work, including an import that fails reconciliation. |
| Row locking | SELECT FOR UPDATE makes competing payments on one sale wait for the latest balance. |

## Basic queries

### 1. Retrieve all records from the customer_sales table.

Inspect the sales ledger.

**Source tables** — branches, customer_sales. **Concepts** — SELECT, ORDER BY.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM sales ORDER BY sale_id;
```

1. Read each scoped booking once.
2. Sort by its primary key.

**Output** — One row per sale with all financial fields. One row means one booking. Use the sale ID to locate receipts. The display masks mobile numbers.

**Viva follow-up** — Why can one mobile appear only once?

### 2. Retrieve all records from the branches table.

Check accessible branches.

**Source tables** — branches. **Concepts** — Projection and ordering.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM offices ORDER BY branch_id;
```

1. Read the authorized branch list.
2. Sort it by ID independently of sales dates.

**Output** — Branch ID, city and administrator. A missing office may be outside your login scope. No booking is required to appear here.

**Viva follow-up** — Why keep a branch without sales?

### 3. Retrieve all records from the payment_splits table.

Trace individual receipts.

**Source tables** — branches, customer_sales, payment_splits. **Concepts** — CTE join, ordering.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM payments ORDER BY payment_id;
```

1. Join receipts to scoped bookings in the CTE.
2. Order by payment ID.

**Output** — One payment ID, sale ID, date, amount and method per split. Several rows for the same sale represent several payments. Sum amount_paid to measure collections.

**Viva follow-up** — Does the largest ID imply the latest payment date?

### 4. Display all sales with status = 'Open'.

Build a collection queue.

**Source tables** — branches, customer_sales. **Concepts** — WHERE, ENUM, DESC.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM sales WHERE status = 'Open' ORDER BY pending_amount DESC;
```

1. Filter on the status enum.
2. Sort the biggest balances first.

**Output** — Open sale details. Start with the largest balance. An open sale may have zero or several receipts.

**Viva follow-up** — Who changes status?

### 5. Retrieve all sales belonging to the Chennai branch.

Review Chennai bookings.

**Source tables** — branches, customer_sales. **Concepts** — INNER JOIN, equality.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT s.* FROM sales s
JOIN offices b USING (branch_id)
WHERE b.branch_name = 'Chennai';
```

1. Join using branch ID.
2. Match the city in the branch table.

**Output** — Chennai sale details. An empty result may mean the branch is outside scope or has no matching sales.

**Viva follow-up** — What happens for a Pune Admin?

## Aggregation queries

### 6. Calculate the total gross sales across all branches.

Measure booked business.

**Source tables** — branches, customer_sales. **Concepts** — SUM, COALESCE.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT COALESCE(SUM(gross_sales),0) AS gross_sales FROM sales;
```

1. Sum the gross column once per sale.
2. Return zero for an empty set.

**Output** — One gross total. Compare this total with received plus pending. It measures booked value.

**Viva follow-up** — Why avoid joining raw splits?

### 7. Calculate the total received amount across all sales.

Measure receipts against bookings.

**Source tables** — branches, customer_sales. **Concepts** — SUM, NULL handling.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT COALESCE(SUM(received_amount),0) AS received_amount FROM sales;
```

1. Sum the trigger-maintained balances.
2. Replace a missing sum with zero.

**Output** — One received total. Compare this total with the sum of Q20. It includes partial payments.

**Viva follow-up** — How would you check it independently?

### 8. Calculate the total pending amount across all sales.

Measure remaining collections.

**Source tables** — branches, customer_sales. **Concepts** — SUM, generated column.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT COALESCE(SUM(pending_amount),0) AS pending_amount FROM sales;
```

1. Sum generated balances.
2. Use zero when there are no bookings.

**Output** — One pending total. This is the amount still uncollected. A balance alone cannot establish lateness.

**Viva follow-up** — How does this relate to Q6 and Q7?

### 9. Count the total number of sales per branch.

Compare sales volume.

**Source tables** — branches, customer_sales. **Concepts** — LEFT JOIN, COUNT, GROUP BY.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT b.branch_name, COUNT(s.sale_id) AS transactions
FROM offices b LEFT JOIN sales s USING (branch_id)
GROUP BY b.branch_id, b.branch_name ORDER BY transactions DESC;
```

1. Start with offices.
2. Left join sales and count only non-null sale IDs per branch.

**Output** — Branch and transaction count, largest first. A zero count is a visible office without matching sales. Higher count measures volume, not value.

**Viva follow-up** — Why would COUNT(*) miscount an empty branch?

### 10. Find the average gross sales amount.

Estimate typical booking size.

**Source tables** — branches, customer_sales. **Concepts** — AVG, ROUND.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT ROUND(AVG(gross_sales),2) AS average_sale FROM sales;
```

1. Average gross over sale rows.
2. Round to paise only at the end.

**Output** — Average sale or NULL with no bookings. The mean can be pulled up by large bookings. A missing average signals an empty set.

**Viva follow-up** — Why is an average of branch averages risky?

## Join-based queries

### 11. Retrieve sales details along with the branch name.

Make the sales ledger readable.

**Source tables** — branches, customer_sales. **Concepts** — INNER JOIN, projection.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT s.*, b.branch_name FROM sales s
INNER JOIN offices b USING (branch_id) ORDER BY sale_id;
```

1. Match the foreign key to the office primary key.
2. Include the city beside each sale.

**Output** — Sale details and branch name. Each booking carries its branch name. Its gross should still sum to Q6.

**Viva follow-up** — Can this join multiply a sale?

### 12. Retrieve sales details along with total payment received (using payment_splits).

Independently reconcile receipts.

**Source tables** — branches, customer_sales, payment_splits. **Concepts** — Grouped subquery, SUM, LEFT JOIN, COALESCE.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT s.*, COALESCE(p.split_total,0) AS split_total
FROM sales s LEFT JOIN (
    SELECT sale_id, SUM(amount_paid) AS split_total
    FROM payments GROUP BY sale_id
) p USING (sale_id) ORDER BY sale_id;
```

1. Group payments by sale first.
2. Left join the subtotals and use zero for missing payments.

**Output** — Sale details and split total. Compare split_total with received_amount on each row. Any difference needs investigation.

**Viva follow-up** — How would you find mismatches?

### 13. Show branch-wise total gross sales (using JOIN & GROUP BY).

Compare branch revenue.

**Source tables** — branches, customer_sales. **Concepts** — JOIN, SUM, GROUP BY.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT b.branch_name, SUM(s.gross_sales) AS gross_sales
FROM sales s JOIN offices b USING (branch_id)
GROUP BY b.branch_name ORDER BY gross_sales DESC;
```

1. Join each sale to its office.
2. Group by unique branch name and sum gross.

**Output** — Branch and gross total, largest first. Read the first value for the leading gross total. A branch can have high volume and low gross.

**Viva follow-up** — Why is grouping by name safe here?

### 14. Display sales along with payment method used.

Find payment channels used per booking.

**Source tables** — branches, customer_sales, payment_splits. **Concepts** — LEFT JOIN, GROUP_CONCAT, DISTINCT, functional dependency on primary key.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT s.*, GROUP_CONCAT(DISTINCT p.payment_method ORDER BY p.payment_method) AS methods
FROM sales s LEFT JOIN payments p USING (sale_id)
GROUP BY s.sale_id ORDER BY s.sale_id;
```

1. Keep unpaid sales with a left join.
2. Combine distinct methods in alphabetical order per sale.

**Output** — Sale details plus methods, NULL for unpaid. Two methods on a row indicate a mixed-channel sale. A single method can cover several receipts.

**Viva follow-up** — Why use DISTINCT?

### 15. Retrieve sales along with branch admin name.

Identify the branch contact.

**Source tables** — branches, customer_sales. **Concepts** — JOIN, foreign key.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT s.*, b.branch_admin_name FROM sales s
JOIN offices b USING (branch_id) ORDER BY sale_id;
```

1. Join each sale to its branch.
2. Project the administrator name without joining user accounts.

**Output** — Sale details and branch administrator. The named person manages the branch. The data does not say who entered each sale.

**Viva follow-up** — Why avoid the users table?

## Financial tracking

### 16. Find sales where the pending amount is greater than 5000.

Prioritize larger balances.

**Source tables** — branches, customer_sales. **Concepts** — WHERE, strict inequality.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM sales WHERE pending_amount > 5000 ORDER BY pending_amount DESC;
```

1. Compare the generated balance to a strict threshold.
2. Order outstanding amounts high to low.

**Output** — Sales with more than ₹5,000 pending. The result focuses attention on larger balances. It says nothing about a contractual deadline.

**Viva follow-up** — Does exactly ₹5,000 qualify?

### 17. Retrieve top 3 highest gross sales.

Inspect the largest bookings.

**Source tables** — branches, customer_sales. **Concepts** — ORDER BY, tie breaker, LIMIT.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT * FROM sales ORDER BY gross_sales DESC, sale_id LIMIT 3;
```

1. Sort by gross descending.
2. Break ties by ID before limiting the result.

**Output** — Up to three sale records. These are the top bookings by value. Smaller IDs take precedence at a tie.

**Viva follow-up** — What if fourth place ties for third?

### 18. Find the branch with highest total gross sales.

Recognize every leading office.

**Source tables** — branches, customer_sales. **Concepts** — HAVING, DENSE_RANK, derived table.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT branch_name, gross_sales FROM (
    SELECT b.branch_name, SUM(s.gross_sales) AS gross_sales,
           DENSE_RANK() OVER (ORDER BY SUM(s.gross_sales) DESC) AS position_no
    FROM sales s JOIN offices b USING (branch_id)
    GROUP BY b.branch_name HAVING SUM(s.gross_sales) > 0
) ranked WHERE position_no = 1 ORDER BY branch_name;
```

1. Group by branch, retain positive totals and rank by gross.
2. Select every row with rank one.

**Output** — All winning branches and their gross totals. Every displayed branch shares first place. No rows means no qualifying business.

**Viva follow-up** — Why would LIMIT 1 lose information?

### 19. Retrieve monthly sales summary (group by month & year).

Track monthly bookings.

**Source tables** — branches, customer_sales. **Concepts** — DATE_FORMAT, GROUP BY, COUNT, SUM.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT DATE_FORMAT(date,'%Y-%m') AS month, COUNT(*) AS transactions,
       SUM(gross_sales) AS gross_sales, SUM(received_amount) AS received_amount,
       SUM(pending_amount) AS pending_amount
FROM sales GROUP BY month ORDER BY month;
```

1. Build a year-month key.
2. Group by that key and total each financial column in date order.

**Output** — Month, sale count, gross, received and pending. Compare adjacent complete months. Missing months are absent and partial months can make growth misleading.

**Viva follow-up** — Why include the year?

### 20. Calculate payment method-wise total collection (Cash / UPI / Card).

Compare payment channels.

**Source tables** — branches, customer_sales, payment_splits. **Concepts** — GROUP BY, COUNT, SUM.

```sql
WITH offices AS (
    SELECT * FROM branches WHERE (%s IS NULL OR branch_id = %s)
), sales AS (
    SELECT s.* FROM customer_sales s JOIN offices b USING (branch_id)
    WHERE s.date BETWEEN %s AND %s AND (%s IS NULL OR s.status = %s)
), payments AS (
    SELECT p.payment_id, p.sale_id, p.payment_date, p.amount_paid, p.payment_method
    FROM payment_splits p JOIN sales s USING (sale_id)
)
SELECT payment_method, COUNT(*) AS payments_count, SUM(amount_paid) AS collected
FROM payments GROUP BY payment_method ORDER BY collected DESC;
```

1. Group scoped payment rows by method.
2. Count and total the splits for each method.

**Output** — Method, split count and amount collected. Compare counts and amounts separately. A popular payment method may collect less value.

**Viva follow-up** — Must the most frequent method lead by value?
