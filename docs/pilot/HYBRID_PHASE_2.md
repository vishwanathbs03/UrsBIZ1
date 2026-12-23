# Phase 2 · Customer follow-ups and correction history

Open **Dashboard → Weekly Cash Review → Open Cash Workspace → Follow-Ups & Approvals** with an active business. The existing weekly cash card must be enabled. Use fictional records for local review.

## One question for the morning

Which overdue invoices need an internal check? Select **Due for check**. Search by invoice reference or buyer code. The matching outstanding balance covers every match, including rows behind Show more. Search uses part of a code, so confirm the full code before interpreting a total. No records are combined by customer name.

| List | What the owner can check |
| --- | --- |
| On hold | Resolve disputes, payment claims and other restricted or unfamiliar states internally. |
| Promises | Verify the earliest open or renewed promise, including promises past their date. A promise adds no cash. |
| In review | Find the latest pending draft number for that invoice in the existing approval queue. |
| Upcoming | Wait until the invoice falls due. |
| Due for check | Review receipts on an invoice due today or earlier. **Use invoice** fills only the invoice reference in the existing form. |

This order is intentional. If an invoice has both a hold and a draft, the hold wins and the draft number remains visible. An open promise wins over a pending draft. The categories are mutually exclusive. Today's cash brief uses fewer categories and excludes upcoming items. Neither screen confirms that a buyer owes money independently of the records.

Selecting an invoice makes no request to post a task. Finish or clear draft wording and notes before switching via the list. The original form still allows manual entry. It retains its existing server permissions and checks. The list helps spot overlapping drafts and does not guarantee duplicate prevention. Only explicitly submitting a draft or a completed check changes internal records. Logging a check records zero new cash. External messaging stays disabled.

The read-only GET endpoint /api/v1/finance/follow-ups/centre requires business_id, DATA_VIEW and an active business match. Dates follow India time and last check uses the saved check date. The service aggregates active promises, completed checks and pending approvals by invoice before joining. It displays pending action items linked by the original assignment event. Orphaned or legacy approvals without that event require manual inspection in the original queue. No customer names, contact fields, draft wording, reasons or notes are returned by this endpoint. Invoice and buyer codes are still business data. The list refreshes after workspace actions and every minute while active. Refresh after concurrent changes. The browser filters the full open list locally, with six rows shown initially. Large datasets have not been benchmarked.

## Reading a correction

Open Open_Correction_History.html from the extracted kit. Select REQ-100. The fictional customer receipt remains ₹10,000. One ₹2,500 correction leaves ₹7,500 applied. Expand the arithmetic to see how a replacement design could show ₹17,500 of gross applications and ₹10,000 reversed. No new money came in. A supplier example shows ₹3,000 of supplier credit. Case 3 retains two separate corrections of ₹2,500 each. Case 4 shows a whole reversal.

The page groups by verified fictional request identity within each independent example. Each amount is an integer number of paise. The replacement entries are derived examples, not stored financial postings. Real allocation events currently lack a shared correction ID. Do not infer one from dates or equal amounts. No production history is rewritten. The demo verifier checks structure and arithmetic only. It cannot authenticate a real receipt.

To inspect another fictional export, use the existing offline correction pilot, export a demo JSON and run the following in the project root with Python 3.12. Choose a new destination outside the project. Existing output files are protected.

~~~powershell
& .\backend\.venv\Scripts\python.exe -B scripts\demo\correction_pilot\grouped_history.py --receipt "$env:TEMP\sample.json" --write "$env:TEMP\sample-history.html"
~~~

Keep D1–D8 pending and R42 on hold. Neither the original approval process nor the demo authorizes a new live correction path. No schema, posting service, audit worker, role policy, dependencies or theme changed.
