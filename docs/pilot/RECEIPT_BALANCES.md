# Receipt balances in Outcomes

20 December 2026 • Review copy only • Fictional data • R42 HOLD

## Why it changed

Opening cash already contained receipt R-01. The old Outcomes calculation omitted the original ₹12,000 allocation from its new activity but still subtracted its reversal. With no other receipts the screen showed −₹12,000 applied. The Friday forecast stayed at −₹22,000. The error was in the summary.

## Walk through it

Use a fresh fictional business and the fixture imports in LOCAL_REVIEW.md. In the weekly Cash Workspace, open Outcomes and inspect Receipt balances. Then select Invoices & Receipts. Reverse the entire R-01 allocation with a specific reason in this disposable example. Return to Outcomes.

| R-01 only | Before | After |
| --- | ---: | ---: |
| New receipt cash | ₹0.00 | ₹0.00 |
| Applied from new receipts | ₹0.00 | ₹0.00 |
| Included in opening | ₹12,000.00 | ₹12,000.00 |
| Applied from opening receipts | ₹12,000.00 | ₹0.00 |
| Customer credit from opening receipts | ₹0.00 | ₹12,000.00 |
| A-101 amount due | ₹24,000.00 | ₹36,000.00 |
| Friday shortfall | ₹22,000.00 | ₹22,000.00 |

A correction returns the allocation to unused customer credit. No money is sent. A full reversal can cover one line of a split receipt. Partial reversals of a single line remain unavailable.

## Reading the figures

Both groups cover all dates. They include settled customer payments that have allocation events for the active business. The grouping uses how the receipt was originally recorded. A later opening date does not reclassify history. This differs from the dated forecast. New receipts are payments originally entered outside opening cash. The other group is already counted in opening cash. Never add it to new receipt cash.

A receipt counts once even when split across invoices. For each receipt, applied allocations minus reversals give the amount still applied. That plus the stored unused credit must equal the receipt. Applying returned credit again can make lifetime application activity exceed the original receipt.

The report compares each event with the linked allocation's business, payment, invoice, status and amount. It checks for conflicting opening flags, unmatched reversals, duplicate events and incorrect balances. When a check fails, Outcomes hides the balances and lists up to five receipt references to inspect in Invoices & Receipts. The count covers all affected receipts in scope. Leave the original records unchanged while investigating. An arithmetically consistent receipt does not verify bank settlement. Payments with no workspace allocation history, non-settled payments, supplier transactions and the independent audit ledger are outside this view.

## API compatibility

GET /api/v1/finance/outcomes keeps its existing access checks. The new receipt_breakdown object has new and opening groups with receipt_count, received_inr, applied_inr, reversed_inr, net_applied_inr and credit_inr. Amounts are decimal strings. Inspect review_count before using any grouped totals. If it is positive, they include only receipts that passed the checks. review_refs contains the first five affected references. No repair runs.

- receipt_cash_inr and receipt_breakdown.recorded_new_cash_inr preserve the original settled receipt total for non-opening allocations, including any requiring review.
- net_applied_inr and the legacy alias net_new_cash_inr describe allocations remaining on the new group only. These two are not measures of cash movement.
- cleared_receipts_inr and reversals_inr retain their original activity scopes. The former omits opening receipts and the latter includes their reversals. Use the matched groups for subtraction. All follow-up history remains available.

Deploy both sides together in the review copy. An older API without receipt_breakdown shows an unavailable message in the updated UI. No schema, posting function, role, worker, signing rule or approval changed. D1 through D8 remain pending. The separate database audit failures still block release.

## D1 review question

If a future audited correction is accepted, should its ledger history, invoice or bill, remaining credit, and report all update in one transaction with the same operation ID? The recommended answer is yes. A replay should have no second effect and a failed step should leave all four unchanged. Review with the technical and finance owners. This example records no approval.
