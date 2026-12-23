# Phase 3 · Suppliers and expenses

In the local review build choose a business and open Dashboard → Weekly Cash Review → Open Cash Workspace → Suppliers & Expenses. The original cash card must be enabled. The new tab is read-only. Tagged descriptions are optional. No payment instruction, approval, notification or change to a due date is created.

## Try the scenario

Use the fictional offline HTML included with the kit for a quick example without importing data. The shop starts with ₹50,000, pays ₹20,000 rent on Monday and owes a supplier ₹35,000 on Tuesday. The recorded plan first falls short by ₹5,000 on Tuesday. A ₹15,000 example receipt clears on Thursday and utilities of ₹10,000 fall due on Saturday. Trying Friday for the supplier payment removes the temporary shortfall. Both plans end on Sunday at ₹0. No supplier agreement is implied.

The dashboard works on actual saved review records. Choose **Try another date** on one confirmed payment due this week or overdue. Select any of the seven dates. Compare daily closing balances and the first negative day. **Reset trial** clears the comparison. There is one trial at a time. Filters change the list only. The base schedule always covers all confirmed items in the window. A changed schedule or obligation list invalidates the trial. Closing the tab discards it.

## What counts

- Dates follow India time. The window covers today and six more days. Each overdue payment counts once today. Later records remain searchable. Only positive confirmed cash obligations enter the list. Forecasts use the existing weekly engine with today's start, including its treatment of cleared receipts. An unpaid invoice or promise contributes no cash.
- The latest confirmed opening must be dated today or within the preceding seven days. Missing, older or future openings leave the forecast blank. Dates and daily closing figures are estimates based on recorded data. They do not establish bank balances or track timing within a day.
- A vendor bill links only by the saved bill ID within one business. A linked obligation uses its recorded cash amount once. The planner withholds the forecast if an in-window obligation has a settlement date or a missing, inconsistent or unexpected bill record. Check the source records. A conflicting obligation can still appear in the confirmed totals.
- Open balances on issued supplier bills without an active cash link appear in **Unlinked supplier bills**. These records never increase the forecast expense total automatically. Check them separately for missing obligations. Search includes those bills. Date and category filters apply to the confirmed list. The current cash CSV import does not create bill links.
- Repeated links or matching descriptions, due dates and paise amounts produce a warning. Text matching ignores case, repeated spacing and Unicode compatibility differences. On unlinked bills, matching an obligation reference or repeating a supplier and bill number also raises a warning. These are possible matches only. No record is merged or deleted. Suspected duplicate obligations remain in totals and cannot be selected for a trial. Both false matches and missed matches are possible.

## Categories in the existing obligations template

Use a separate fictional review business. An example CSV for a specific date follows. Choose dates within the desired week and use the normal Preview and Confirm flow only for intentional imports.

~~~csv
id,description,due_date,amount_inr,state
E-001,[rent] Shop,2026-12-14,20000,CONFIRMED
E-002,[supplier] Example Paper Co,2026-12-15,35000,CONFIRMED
E-003,[utilities] Electricity,2026-12-19,10000,CONFIRMED
~~~

Optional leading tags are [rent], [tax], [utilities], [supplier], [other] and [payroll]. They control the planner display and leave stored categories unchanged. Payroll takes priority when the importer marks a total as payroll. Use aggregate payroll amounts only. Never put staff details in a file. Payroll descriptions are suppressed by this view. Untagged non-payroll imports normally use the existing supplier default. Check tags before relying on category totals.

## Technical scope

GET /api/v1/finance/expense-plan requires the active business_id and DATA_VIEW. The response is private and no-store. The browser uses integer paise and refreshes every minute while active. The server checks the schedule against the obligation list, but several queries are involved. Refresh after concurrent edits. Large datasets and translations need separate review. No schema, role, approval, dependency, authentication, worker, posting or theme changes are included. D1–D8 stay pending and R42 stays on hold.
