# Phase 5 · Business Action Centre

Open the cash workspace and choose Action Centre. The first view is a collection worklist. One open invoice appears once. No task is created simply by opening a page.

## Daily review

1. Resolve holds first. The invoice list is the place to investigate disputed or unverified records. No reminder shortcut appears for a hold.
2. Check missing, due or past promise dates against receipts. The displayed balance belongs to the invoice, and may differ from a promised amount. The earliest open promise drives the queue.
3. Review existing pending drafts in Follow-Ups & Approvals. Use the displayed approval number. Holds and due promise checks take precedence.
4. For remaining due invoices, review receipts. Preview a reminder in English or Kannada, read it, then use the review form to edit it. Verify the invoice reference and balance before proposing an internal review. A template can age after it has been copied. External sending stays disabled.
5. Use Log a check to open the existing form. Enter a note and submit there. A completed check adds no cash. Use Record promise to prefill the invoice in Invoices & Receipts, then enter a distinct promise reference, date, amount and evidence. Reusing a promise reference for that invoice updates it. Confirm actual receipts through existing reconciliation separately.
6. Checked today and Upcoming sit outside Today. A pending approval or an unresolved hold can remain even after a check. Use All to see every open row. Within a category the earliest promise or due date sorts first, then larger balance, then invoice ID.

## How to read weekly progress

Counts cover the latest seven Indian calendar dates including the current partial day and the seven dates before them. Each recorded check, assignment or promise event counts once, including repeats. The date is when the entry was created. Scheduling a promise for next week counts as work recorded today. Activity volume alone cannot establish collection success. Compare receipts in Outcomes. The history shows the newest 30 matching entries across 14 days, including settled invoices still linked to a record. Deleted or unlinked invoices are excluded. Notes, contact names, draft wording and actor IDs are omitted.

## Technical scope

GET /api/v1/finance/business-actions?business_id=… requires DATA_VIEW and the matching active business. The response is private and uncached by HTTP. The app refreshes every minute while the view is active, on manual refresh and after workspace mutations. A read can span concurrent changes. Existing write routes enforce their existing permissions. No new write endpoint, migration, role, dependency or financial posting. A check submitted without an explicit event date now defaults to the Indian calendar date. Historical dates remain unchanged.

This pilot loads all open invoices for local search and shows eight at a time. Test representative volumes before rollout. The queue covers collections only. No automated contact, scheduled notifications or guarantee of repayment. D1–D8 pending. R42 on hold.
