# Hybrid Phase 6 · Cash Simulator

Open the cash workspace and select Cash Simulator. The simulator reads the same GET /api/v1/finance/expense-plan response as Suppliers & Expenses. It uses the seven closing balances for the current business and Indian calendar dates. It leaves the separate What-If page and single-bill rescheduling tool unchanged.

## Inputs

Use rupee amounts with at most 12 whole digits and two decimals, without currency symbols or commas. Use 0 for no change. Choose dates for one proposed purchase, one extra expense and one new collection. Enter only amounts absent from the original plan. Do not add cleared receipts or existing obligations again. Reserve is the minimum balance you want at every close. It is never debited.

Three cases keep expenses identical. The collection arrives on its selected date, arrives one to seven calendar days later, or never arrives within this window. A late arrival outside the window has the same balances as no collection. All cases are assumptions with no probability assigned.

## Reading the results

- For each date use its original closing balance. Add the collection if it has arrived. Subtract each new cost if its date has arrived. Each change affects that close and all later closes once.
- Runway counts consecutive nonnegative closes from the first day. A result of 7/7 makes no claim about day eight. First shortfall means the first strictly negative close. A positive close can still miss a reserve.
- The gap to reserve is the largest amount by which a close falls below the reserve. A later recovery cannot erase an earlier gap.
- To calculate the purchase limit, remove the proposed purchase. If any close still falls below the reserve, report a pre-existing gap. Otherwise the limit is the lowest remaining closing balance from the selected purchase day onward, less the reserve.
- Earliest date tests the entered purchase against every possible day in the week, including dates before the selected day. Every closing balance must meet the reserve. The summary uses the no-collection case.
- Break-even sales is independent. Use fixed costs for one period and the percentage of sales left after variable costs in that period. For ₹10,000 fixed costs at 25%, sales of ₹40,000 cover fixed costs. Results round up to one paise. Margin must be greater than 0 and at most 100.

## Data boundaries

Calculations use integer paise locally. No simulation endpoint, browser storage, export, posting or messaging was added. The tab requests the plan every minute while active. Leaving the tab or changing business, dates or closing figures clears trial inputs. Missing, stale, future, inconsistent or unavailable plans cannot start a trial. Potential duplicates remain in the source totals. Unlinked vendor bills remain outside them. The simulator displays counts due through the last day of the plan. Review those records before relying on a result.

The tool uses daily closes. It cannot determine whether a morning bill is covered before an afternoon receipt. It omits costs absent from the plan and trial, changes after day seven and any interest or tax effects the user has not entered. The pilot covers one receipt and two outflows at a time.

R42 remains on hold. D1–D8 are unchanged. This feature does not change audit procedures, live partial corrections, business permissions or release status.
