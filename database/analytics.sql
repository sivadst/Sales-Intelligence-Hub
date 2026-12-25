-- 1. Retrieve all records from the customer_sales table.
SELECT * FROM sales ORDER BY sale_id;

-- 2. Retrieve all records from the branches table.
SELECT * FROM offices ORDER BY branch_id;

-- 3. Retrieve all records from the payment_splits table.
SELECT * FROM payments ORDER BY payment_id;

-- 4. Display all sales with status = 'Open'.
SELECT * FROM sales WHERE status = 'Open' ORDER BY pending_amount DESC;

-- 5. Retrieve all sales belonging to the Chennai branch.
SELECT s.* FROM sales s
JOIN offices b USING (branch_id)
WHERE b.branch_name = 'Chennai';

-- 6. Calculate the total gross sales across all branches.
SELECT COALESCE(SUM(gross_sales),0) AS gross_sales FROM sales;

-- 7. Calculate the total received amount across all sales.
SELECT COALESCE(SUM(received_amount),0) AS received_amount FROM sales;

-- 8. Calculate the total pending amount across all sales.
SELECT COALESCE(SUM(pending_amount),0) AS pending_amount FROM sales;

-- 9. Count the total number of sales per branch.
SELECT b.branch_name, COUNT(s.sale_id) AS transactions
FROM offices b LEFT JOIN sales s USING (branch_id)
GROUP BY b.branch_id, b.branch_name ORDER BY transactions DESC;

-- 10. Find the average gross sales amount.
SELECT ROUND(AVG(gross_sales),2) AS average_sale FROM sales;

-- 11. Retrieve sales details along with the branch name.
SELECT s.*, b.branch_name FROM sales s
INNER JOIN offices b USING (branch_id) ORDER BY sale_id;

-- 12. Retrieve sales details along with total payment received (using payment_splits).
SELECT s.*, COALESCE(p.split_total,0) AS split_total
FROM sales s LEFT JOIN (
    SELECT sale_id, SUM(amount_paid) AS split_total
    FROM payments GROUP BY sale_id
) p USING (sale_id) ORDER BY sale_id;

-- 13. Show branch-wise total gross sales (using JOIN & GROUP BY).
SELECT b.branch_name, SUM(s.gross_sales) AS gross_sales
FROM sales s JOIN offices b USING (branch_id)
GROUP BY b.branch_name ORDER BY gross_sales DESC;

-- 14. Display sales along with payment method used.
SELECT s.*, GROUP_CONCAT(DISTINCT p.payment_method ORDER BY p.payment_method) AS methods
FROM sales s LEFT JOIN payments p USING (sale_id)
GROUP BY s.sale_id ORDER BY s.sale_id;

-- 15. Retrieve sales along with branch admin name.
SELECT s.*, b.branch_admin_name FROM sales s
JOIN offices b USING (branch_id) ORDER BY sale_id;

-- 16. Find sales where the pending amount is greater than 5000.
SELECT * FROM sales WHERE pending_amount > 5000 ORDER BY pending_amount DESC;

-- 17. Retrieve top 3 highest gross sales.
SELECT * FROM sales ORDER BY gross_sales DESC, sale_id LIMIT 3;

-- 18. Find the branch with highest total gross sales.
SELECT branch_name, gross_sales FROM (
    SELECT b.branch_name, SUM(s.gross_sales) AS gross_sales,
           DENSE_RANK() OVER (ORDER BY SUM(s.gross_sales) DESC) AS position_no
    FROM sales s JOIN offices b USING (branch_id)
    GROUP BY b.branch_name HAVING SUM(s.gross_sales) > 0
) ranked WHERE position_no = 1 ORDER BY branch_name;

-- 19. Retrieve monthly sales summary (group by month & year).
SELECT DATE_FORMAT(date,'%Y-%m') AS month, COUNT(*) AS transactions,
       SUM(gross_sales) AS gross_sales, SUM(received_amount) AS received_amount,
       SUM(pending_amount) AS pending_amount
FROM sales GROUP BY month ORDER BY month;

-- 20. Calculate payment method-wise total collection (Cash / UPI / Card).
SELECT payment_method, COUNT(*) AS payments_count, SUM(amount_paid) AS collected
FROM payments GROUP BY payment_method ORDER BY collected DESC;
