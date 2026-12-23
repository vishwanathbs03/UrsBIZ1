# Weekly Insights · Phase 4

Choose an active business and open Dashboard → Weekly Cash Review → Open Cash Workspace → Weekly Insights. The original cash card must be enabled. Switch the existing application language to English or Kannada. Expand **See evidence** to inspect dates, amounts and source IDs. **Save report** creates a private UTF-8 text snapshot of the displayed review, including the evidence even when its panels are collapsed. No email, external messaging or model calls are made by this feature.

## Reading a report

Each morning in India the two rolling comparison windows move forward by one day. Today is excluded from both periods. For example, on 20 December the review covers 13–19 December and compares it with 6–12 December. The forecast and open balances are current. A refreshed report reflects the latest saved data, including later corrections. It is not an immutable historical statement.

| Section | Calculation and limits |
| --- | --- |
| Next seven days | Uses the Phase 3 cash schedule. At the first projected shortfall, or the final day if none, the first amount is reconstructed as projected closing cash plus the confirmed obligations through that day. The equation subtracts the same obligations. It is an explanation of the forecast, not an independent reconciliation. Opening balances and cleared receipts follow the weekly cash engine. Overdue confirmed payments count once today. Duplicate candidates are still included. Unlinked supplier bills remain outside the estimate. |
| Overdue now | All positive outstanding invoices past the due date from the Phase 2 centre. Only the due-for-check subset enters the internal check figure. Holds, pending drafts and promises remain separate. An invoice is never treated as cash. |
| Payment timing | Over the previous 28 complete days, counts positive active allocations on settled receipts paid after the invoice due date. Uses the actual payment date, excludes reversed allocations and counts split payments once per active invoice allocation. It does not score customers. |
| Recorded sales | Sales line totals rounded to two decimals per line. Includes processed and confirmed uploads and accepted rows of partial uploads. Flagged duplicate lines are excluded. If either window contains a partial upload, the amount change and largest share are withheld. An empty period displays no records. Even a fully processed file cannot prove every sale was uploaded. |
| Largest customer share | Group by trimmed, case-sensitive customer ID in the latest period. No matching by name. The largest subtotal divided by total sales gives the share. Suppress it when an ID is missing or a line is zero or negative. A share at or above 50% prompts a check. This is a pilot threshold and can reflect a small sample. The customer ID itself is omitted. |
| Supplier bills issued | Positive gross vendor bills by issue date in UNPAID, PARTIALLY_PAID or PAID state. These figures exclude other expenses such as payroll that exist only in the cash plan. They do not measure paid expenses or profit. |
| Large supplier bills | Count recent eligible bills strictly above twice the median gross amount of the previous period. At least three previous bills and one recent bill are required. All suppliers and bill types are pooled. This is a review prompt, never a fraud finding. |

The action list follows a fixed order. Cash and data checks come first, then overdue invoices, sales coverage, concentration and large bills. Actions navigate to existing workspace tabs where available. They do not change data. A record with no ID or missing link may need reconciliation elsewhere.

## Source and deployment notes

GET /api/v1/finance/weekly-insights requires DATA_VIEW and a matching positive business_id. Supported language values are en and kn. Responses use private, no-store. Queries are scoped to the active business. Evidence identifies database rows by numeric ID, with up to five examples per group plus counts of further rows. The export excludes customer names, contact fields, raw buyer codes, uploaded filenames and notes. Treat IDs, amounts and dates as confidential.

The business revenue currency labels sales. Cash and vendor bills are in INR. No currency conversion or profit calculation is attempted. Date-only sales imported at midnight UTC retain the same Indian date. Naive stored sales timestamps are interpreted as UTC. The sales store uses floating point, so per-line rounding cannot recover source precision that was already lost. The view reads several tables. Refresh after concurrent edits. The view polls once per minute while active. Data volume and access policies should be tested in staging before real use.

No changes to dependencies, theme, schemas, posting functions, audit worker, financial permissions or D1–D8 approvals. R42 stays on hold.
