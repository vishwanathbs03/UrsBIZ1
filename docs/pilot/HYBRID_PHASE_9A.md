# Phase 9A · Business Action Centre

The dashboard requests eight tasks per page. Each tab count covers the whole invoice or buyer-code search. Today excludes Done and Upcoming. Progress and the last 30 history events still describe the business, independent of filters. The existing follow-up screen remains unchanged.

The read-only GET /api/v1/finance/business-actions requires the active business_id and existing view permission. Request page=1&page_size=8&tab=today to opt in. The response adds page, page_size, total for the selected tab and counts for all tabs. Page starts at 1, size ranges from 1 to 50, and search accepts up to 100 characters. Tabs are all, today, hold, verify, pending, check, done and wait. Legacy callers with business_id alone still receive the full list. Deploy the backend before switching clients in any future approved rollout.

Search uses literal substring matching, including percent, underscore and slash. Case conversion depends on database locale for non-ASCII letters. Search terms are sent as GET parameters. Restrict input to invoice references or buyer codes and redact query strings from access logs before any real-data rollout. No customer contact is initiated.

The SQL query aggregates each related table per invoice, classifies queues, counts matches and orders by priority, promise or due date, descending balance and invoice ID. Counts and page rows share one statement. Offset pages can shift across requests after concurrent edits. Refresh from page one when reconciling changes. A stale page offers a return to page one. This is a browsing view, never a reconciliation export. Search waits 300 ms and cancels superseded requests. Browser controls remain in English and Kannada.

Only page rows are transferred to the client. Database counts still examine matching rows. The existing rolling activity calculation still reads events in the 14-day window. Benchmark high-event accounts and deep offsets before claiming capacity. No write path, key, approval, schema or dependency changed.

Run scripts/verification/check_stability.py and scripts/demo/local_cash.py --check after a clean frontend build. The browser fixture uses one row per page for navigation and checks the normal eight-row setting after refresh. Use synthetic local data only. D1–D8 remain pending. R42 remains on hold.
