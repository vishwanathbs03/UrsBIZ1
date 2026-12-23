# Hybrid Phase 7 · Cash data quality

Select Data Quality in the cash workspace. The report combines the existing Trust Centre, seven-day expense plan and follow-up queue through three business-scoped GET requests. It adds no financial write, role or schema. The existing import preview still stages files on the server. Confirmation remains a separate user action.

## How to read the results

Each category contributes 25 points if present. An opening of zero counts. Invoice and receipt counts cover saved records in the Trust Centre, including historical records. The obligation count covers confirmed positive obligations returned by the plan, including future dates. These counts do not measure the percentage of transactions imported, sales completeness, the latest bank balance or accuracy. A shop with no credit sales might reasonably have no invoices. Never add artificial entries to raise coverage.

| Display | Meaning |
| --- | --- |
| Resolve before forecasting | The plan lacks seven usable closing figures, total unused credit is negative or a Trust Centre discrepancy exists. This warning does not lock other workspace tabs. |
| Review the evidence | Some categories are empty, bills need review, payment claims are unmatched, customer credit is unused or buyer codes are missing. Some are normal business conditions. |
| No flags in these checks | No listed condition triggered. Reconcile external records separately. |
| Checks unavailable | A read failed, business or calendar dates differ, or the responses failed basic consistency checks. Refresh before interpreting. |

The opening date uses the plan's Indian calendar date. Age 0–7 days is current, 8 or more is stale. Only the opening has an age check. A future opening also blocks forecast readiness. Dates and counts come from separate reads. They are not a single database snapshot. Refresh after edits. Active reports refetch every minute.

## A short review routine

1. Compare the confirmed opening with the dated source. Use Trust Centre for opening conflicts and pending corrections.
2. Review invoice arithmetic and receipt allocation differences. A payment claim with no matched receipt requires evidence. An overdue invoice alone does not establish that money is missing.
3. Review potential duplicate or conflicting confirmed expenses due through the seventh date, including overdue amounts. Matching descriptions, amounts and dates are clues. Check supplier bills that were excluded because they have no obligation link. Follow the expense plan for details.
4. Use the Trust Centre receipt comparison with an appropriate statement file. Do not allocate unused credit until the matching invoice and buyer are verified.

The report displays at most five sample references for each short list. Trust Centre sends up to 50 detailed arithmetic issues and a total count. A held invoice is excluded from the non-held overdue count. Outstanding promises or reviews can still appear in that count. The status does not certify bank reconciliation, collection permission or release readiness.

## Correcting blocked previews

All returned issues remain searchable. Enter a data row number or part of the original error. The number follows the backend parser's data-row sequence. Headers are excluded and blank lines may change the correspondence with spreadsheet line numbers. Row 0 applies to the batch. Show more issues adds 20 at a time. English server messages are retained with English or Kannada guidance. Guidance uses the opening conflict code first and text patterns for the remaining cases. Unknown messages receive general template guidance. Errors rejected before a preview batch is created use the existing feedback banner.

Edit a copy of the original file, reselect it and preview again. Searching never enables confirmation of a blocked batch. Clear selection resets the local file, control total and preview only. It does not delete server-side staging or posted history. Data Quality shortcuts preserve unfinished imports by refusing to switch templates until cleared.

D1–D8 pending. R42 on hold. No posting changes.
