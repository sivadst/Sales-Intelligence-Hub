# Viva practice

Start with the first sentence. For a follow-up, show the matching screen or SQL. The most useful example is a single ₹10,000 booking with two receipts.

## Project introduction

**1. Which business problem does this solve?**

Managers can distinguish what was sold, collected and still outstanding across branches.

**2. Who uses it?**

A Super Admin oversees all branches. An Admin runs the same workflows for one branch.

**3. What is the most important design decision?**

Give a booking and each receipt their own row. One sale may have many payments.

**4. What is your strongest verification result?**

All 1,000 imported receipt totals matched independently grouped payments after replay.

## Python fundamentals

**5. Why use functions?**

Each function handles one task, such as validating money or inserting a payment. I can test it independently.

**6. What is a dictionary cursor?**

It returns column names as keys, so I can use row['pending_amount'] instead of remembering a column position.

**7. Why use frozen dataclasses?**

User and Filters carry named values together and resist accidental changes during a run.

**8. What does a context manager do?**

It provides setup and cleanup around a block. The transaction helper commits success and rolls back failure.

## Pandas and spreadsheets

**9. Why use Pandas?**

It converts authorized dictionaries into a table that can be written to CSV or Excel.

**10. Where are sales totals calculated?**

Mostly in MySQL. The reports also sum selected Decimal fields to display a check above the download.

**11. Why use BytesIO?**

It holds the workbook in memory so no shared export file is left on disk.

**12. How do you prevent spreadsheet formulas?**

Prefix dangerous leading operators in text with an apostrophe. Keep genuine currency cells numeric.

## MySQL

**13. Why did you choose MySQL?**

InnoDB provides row locks, foreign keys, triggers and exact decimal arithmetic in a relational database.

**14. Why DECIMAL instead of FLOAT?**

Decimal stores exact base-ten currency. Binary floating point can introduce tiny errors when adding paise.

**15. What does DECIMAL(12,2) mean?**

Twelve digits in total, including two after the decimal point.

**16. What is an index?**

A lookup structure. The branch and date index can narrow a filtered sales query before reading every row.

## Database design

**17. What is a primary key?**

A unique, non-null row identifier such as sale_id.

**18. Why AUTO_INCREMENT?**

MySQL assigns new IDs. The importer preserves historical IDs so receipts still match sales.

**19. Why keep a mobile number as text?**

It is an identifier. Arithmetic has no meaning and formatting must be preserved.

**20. Why use ENUM for status?**

It limits the intended states to Open and Close. The CHECK also compares status with the balance.

## Normalization

**21. What is normalization?**

Organizing facts according to what they describe so one fact is not repeatedly edited in many places.

**22. Why store payments separately?**

The number of receipts varies. Adding payment columns would impose an artificial limit and complicate analysis.

**23. Why does payment_splits have no branch_id?**

Its sale already determines its branch. A second copy could disagree.

**24. Is received_amount redundant?**

Yes. It is a deliberate running summary required by the assignment. The trigger maintains it and Q12 verifies it.

## Foreign keys

**25. What is a one-to-many relationship?**

One parent ID may appear on many child rows. Sale 10 could have three receipts.

**26. What is a foreign key?**

A child column that references an existing parent key, such as the sale ID in a split.

**27. Can a nonexistent sale receive a payment?**

No. The trigger checks the sale and the foreign key protects the relationship.

**28. Why is a user's branch nullable?**

A Super Admin has global scope. A role constraint rejects an Admin without a branch.

## Triggers and concurrency

**29. Why did you use a trigger?**

It applies the same payment rule to the import and the Streamlit form in the same transaction.

**30. What does BEFORE INSERT do?**

It locks the parent, checks the current balance and validates the receipt date before allowing the insert.

**31. What does AFTER INSERT do?**

It adds the accepted receipt once and sets the corresponding status. The generated column then reflects the balance.

**32. What happens when a customer makes several payments?**

Every receipt remains visible in history. Each accepted amount increases the same sale's running total.

**33. How do you prevent overpayment?**

Python checks the balance for feedback. MySQL repeats the check while holding the sale lock.

**34. What if two cashiers pay ₹70 against ₹100 at once?**

Only one can commit ₹70. The other sees ₹30 remaining or loses a lock conflict and rolls back.

**35. Why set status before received in the trigger?**

MySQL single-table assignments can see earlier changes. Both expressions need the previous received total plus one new amount.

**36. How do you prevent duplicate submissions?**

A submitted form carries a unique request ID. Reusing it violates a unique key. Separate legitimate receipts may have identical amounts.

## Generated columns

**37. Why use a generated column?**

There is one formula for pending. MySQL automatically applies it after every relevant change.

**38. What is the formula?**

Gross sales minus received amount.

**39. Why should received_amount never be manually updated?**

A direct change could disagree with the receipt history. Runtime grants exclude such updates.

**40. When does a sale close?**

The new total equals the gross amount and the generated balance reaches zero.

## SQL joins and aggregation

**41. What is an INNER JOIN?**

It returns matching records. Q11 looks up the branch for each booking.

**42. When do you need a LEFT JOIN?**

Q12 must retain unpaid sales. COALESCE turns a missing subtotal into zero.

**43. How do you prevent double-counting?**

Sum bookings before combining them with payment detail, or group splits into one row per sale first.

**44. What is the difference between WHERE and HAVING?**

WHERE filters input rows. HAVING filters the grouped results.

**45. Why use a CTE?**

The named office, sale and receipt sets make the authorization logic reusable and readable.

**46. Why DENSE_RANK for Q18?**

All branches with the top gross value get rank one. LIMIT 1 could omit a tied winner.

**47. Why group by year and month?**

Otherwise January from two different years would be combined.

## Financial calculations

**48. How do you calculate collection efficiency?**

Divide total receipts by total gross and multiply by 100. Use the same bookings for both totals.

**49. What if gross is zero?**

Show an undefined rate or an empty state. SQL uses NULLIF and Python checks the denominator.

**50. How do you calculate average transaction value?**

Divide gross by the number of sales. Receipt count does not enter this formula.

**51. Is received revenue the same as net sales?**

Received means cash collected. Net sales require an approved deduction rule that the PDF does not provide.

**52. Why are balances described as ageing?**

Only the sale date is known. Without an agreed due date, lateness cannot be established.

**53. Why replay a zero starting value?**

Every supplied sale had zero received and positive splits. Explicit replay reconstructs each balance once and verifies it.

## Authentication and authorization

**54. How is the password checked?**

Look up the username with a bound parameter, then verify the candidate against its Argon2id hash.

**55. Can the app recover a lost password from the hash?**

No. A trusted administrator must provision a replacement hash through a controlled process.

**56. How do you restrict branch access?**

Reload the account, validate requested scope and constrain the SQL. Payment writes also check the sale's branch.

**57. How do you prevent SQL injection?**

Bind values through the connector. SQL bodies come from a fixed library and setup identifier formats are restricted.

**58. Can users run arbitrary SQL?**

No. They select a numbered question and the server looks up the statement.

**59. What happens during logout?**

Session values are cleared and the rerun returns to the login gate.

## Streamlit

**60. Why did you use Streamlit?**

It lets me build a Python dashboard, forms and interactive filters while keeping the database code separate.

**61. What is a rerun?**

Streamlit executes the script again after an interaction. Session state retains the selected page and user ID.

**62. Why group inputs in a form?**

The user can finish entering all fields before a submission triggers the database write.

**63. How do filters work?**

The toolbar supplies branch, inclusive sale dates and status. The server checks branch access before applying them.

## Visualization

**64. Why a line chart for sales?**

It makes changes in monthly bookings visible over time.

**65. Why bars for branches?**

A common axis makes it easier to compare amounts across offices.

**66. How is the most popular method chosen?**

Count payment rows by method and retain every method tied at the maximum.

## Error handling

**67. What happens if the database connection fails?**

The app shows setup guidance. It never substitutes demonstration totals.

**68. How do you handle missing data?**

Reject invalid required fields with row references. Allow the intentional missing branch for the Super Admin.

**69. What does rollback protect?**

It undoes uncommitted changes if a row, trigger or final reconciliation fails.

## Testing

**70. How did you verify the trigger?**

I booked ₹10,000, paid ₹4,000 and checked ₹6,000 pending, then paid the rest and verified Close.

**71. How did you test role isolation?**

I compared an Admin's 20 results with a Super Admin filtered to the same branch and attempted forbidden reads and writes.

**72. How do you know a rerun is safe?**

The importer compares existing rows and verifies balances. A matching second run inserts nothing.

## Project limitations

**73. Can a customer book twice with the same phone?**

The GUVI unique constraint prevents that. A repeat-customer design needs a customer table.

**74. Does a date filter give a historical balance?**

No. It selects bookings, then includes their lifetime receipts.

**75. Can a posted receipt be deleted?**

The runtime account cannot edit or delete it. Corrections would need a controlled reversal workflow.

## Future improvements

**76. What would you improve first?**

Introduce an audited reversal process with a reason, approver and reference to the original receipt.

**77. What would change at larger scale?**

Move pagination into SQL, inspect query plans, introduce connection pooling and use consistent dashboard snapshots.

**78. How would you add revenue sharing?**

Collect the approved base, percentages, rounding and effective dates first, then implement examples agreed with finance.
