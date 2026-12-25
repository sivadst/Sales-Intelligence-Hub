# Presenting Sales Intelligence Hub

Use the fictional database. Keep the two local passwords private and the terminal closed during screen sharing. Prepare a unique ten-digit test mobile starting with 9. Never send a message to the number. Use Chennai so the second account can see the same sale.

## 60-second introduction

“Imagine that a customer books a ₹10,000 course and pays in two instalments. The branch has one sale and two receipts. If I counted the sale once for each receipt, my revenue would double. I built Sales Intelligence Hub to keep those records separate.

A manager signs in, books the course and adds payments. MySQL checks the balance, updates the amount received and calculates the amount left. The branch manager sees their own office. A Super Admin can compare all branches.

I also checked the supplied payment history against every booking. All 1,000 sales started with zero received, so I replayed the 2,011 recorded receipts once. The independent totals matched. I’ll show the same process with a small fictional sale and then prove the result with SQL.”

## Five-minute live demonstration

| Time | Action and suggested wording |
|---|---|
| 0:00 | “One booking can have many receipts. I want to know how much business we booked and how much cash we actually collected.” |
| 0:15 | Sign in as director. “I’m the Super Admin, so I can compare every office.” |
| 0:30 | “These six cards show bookings, collections, balances, collection rate, transaction count and open sales. The line uses sales while the ring uses payments.” |
| 0:55 | Select Chennai and a 2025 range. “The reporting period selects booking dates. Receipts can arrive later.” |
| 1:15 | Sales → Add new sale. “I’ll book a fictional DS course for ₹10,000 in Chennai today.” Enter a new test mobile. Create the sale and note its ID. |
| 1:50 | “I’ll confirm ₹4,000 in cash.” Enter 4000, tick confirmation and submit. |
| 2:10 | “We collected 40%. ₹6,000 remains and the sale is Open.” Point to history. |
| 2:25 | “I’ll collect the remaining ₹6,000 using UPI.” Confirm and submit. |
| 2:45 | “The balance is zero. The sale is marked Close and there’s no further payment form.” |
| 3:00 | “The first trigger locks and checks the booking. The second updates received. MySQL generates pending from the difference.” |
| 3:25 | SQL Analytics → Joins → Q12 → Run query. “This independently groups all payments by sale. We can check the mismatch count here.” |
| 3:55 | Reports → Payment methods → Download Excel. “The export uses the same authorized filters.” |
| 4:15 | Logout and sign in as manager. “Now I am the Chennai Admin.” |
| 4:30 | Show the fixed branch and find the new ID in Payments. “I can see our booking. Another branch's sales are excluded in SQL.” |
| 4:50 | “The ledger and the dashboard agree. My next improvement would be an approved reversal workflow.” |

## Ten-minute technical demonstration

| Time | Demonstration and spoken explanation |
|---|---|
| 0:00–0:45 | Open the ER diagram. “The business problem starts with the unit of counting. One customer booking is one sale. A receipt is a separate event.” |
| 0:45–1:15 | Sign in as director. “The password is verified against Argon2id. The session holds my user ID. Each run checks my role again.” |
| 1:15–2:00 | “Gross minus received is pending. Collection rate divides total receipts by total bookings in rupees. Averaging branch percentages could distort the result.” |
| 2:00–2:35 | Filter to Chennai and a date range with sales. “The branch and date conditions are bound values. This period includes every receipt for the selected bookings.” |
| 2:35–3:20 | Create a ₹10,000 Chennai sale. “The mobile is unique. The application inserts booking facts only. The page now selects the sale ID MySQL returned.” |
| 3:20–3:55 | Submit ₹4,000 Cash. “Each form submission has a unique key. This helps reject an accidental repeat.” |
| 3:55–4:25 | Inspect the ₹6,000 remaining. “The amount is generated from the two stored values, so I do not maintain a second subtraction in Streamlit.” |
| 4:25–4:55 | Add ₹6,000 UPI. “Both receipts remain in chronological order under one sale.” |
| 4:55–5:20 | “The booking now shows Close. A direct extra insert would also fail the balance check.” |
| 5:20–6:35 | Show triggers.sql. “FOR UPDATE serializes competing payments. AFTER INSERT adds the receipt once and assigns status. The insert and update commit together. If the transaction fails, both roll back.” |
| 6:35–7:40 | Run Q12 and Q18. “This subquery gives one receipt subtotal per sale. A left join keeps unpaid bookings. Dense rank allows all tied offices to win.” |
| 7:40–8:15 | Open Collections and Reports. “Age counts days from the booking. I cannot call these debts overdue without due dates. My report masks mobile numbers.” Download CSV. |
| 8:15–8:45 | Sign out and sign in as manager. “Logout cleared my previous session and filters.” |
| 8:45–9:30 | Show Branch Analytics and the branch selector. “The backend checks the branch before queries, payments and reports. Automated tests also try to request a different branch directly.” |
| 9:30–10:00 | “The supplied ledger reconciles after a controlled replay. I would add audited corrections and a separate customer identity for repeat purchases. Net sales and revenue sharing need approved formulas first.” |

## Evaluation-day checklist

- Start MySQL and activate the virtual environment. Confirm the fictional schema and both logins before sharing the screen.
- Open the README diagram, trigger source and SQL guide. Close the private report, environment files and real CSVs.
- Run the tests beforehand. Keep a unique fictional mobile and a second one for a retry. Use today's booking date and today's payment date.
- Check the selected branch, dates and status if a chart is empty. Start on all branches. Use 2025 for the seeded data.
- Confirm downloads work and close Excel before replacing a file. Remember the new sale ID.
- Keep the screenshots available if the projector cannot show the live app. Describe them as recorded examples.

## Recovery

| Symptom | Action |
|---|---|
| Cannot connect | Check server, host, port, configured DB_NAME, runtime login and grants. Restart Streamlit after changing .env. |
| Login rejected | Match director or manager to the demo schema. Replaying the seed does not change stored hashes. |
| Duplicate mobile | Use another unused fictional mobile. Do not edit the earlier booking. |
| Payment rejected | Reload history and check date, balance, method and whether the receipt already committed. |
| No sales | Clear status, restore the full date range and check the login's branch. |
| Occupied port | Run `streamlit run app.py --server.port 8502`. |

## Clean rehearsal without deleting data

Open a new PowerShell session in the repository. Use a new suffix each time. This procedure preserves earlier rehearsals. Stop Streamlit and close the terminal to return to the default schema.

```powershell
.\.venv\Scripts\Activate.ps1
$env:DB_NAME = 'sales_intelligence_hub_rehearsal_' + (Get-Date -Format 'yyyyMMddHHmmss')
python -m database.setup init
python -m database.setup grant
python -m database.setup demo
streamlit run app.py
```
