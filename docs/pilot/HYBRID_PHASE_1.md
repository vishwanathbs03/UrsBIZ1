# Hybrid phase 1 · Daily cash review and a correction experiment

20 December 2026 · Review build · D1–D8 pending · R42 on hold

## Using the brief

Choose a business, open Dashboard → Weekly Cash Review and expand **Today's cash brief**. The same control is available in Kannada. Refresh it to read the latest saved records. It requests updates every minute while open in the foreground. Changing the business closes the panel. No reminder, settlement or approval action is available from the brief.

| Question | What the brief shows |
| --- | --- |
| What needs paying? | Confirmed obligations due today or earlier with a positive amount. |
| Which invoices should I check? | Outstanding invoices due by today with an unpaid or partially paid status, no active promise and an open, resolved or absent review state. Check the records before contacting a customer. |
| What needs internal review? | Other due invoices with a positive balance, including disputes, payment claims, active promises and unfamiliar states. A promise contributes no cash. |
| Could cash run short? | Today's estimated close and the first projected shortfall over seven days, using the existing cash projection from today in India. The weekly card may use a different start date. |

Counts and totals include all matching records. The list shows at most three references per group, earliest due first. Dates follow India Standard Time. Totals use integer paise and are returned as two-decimal strings. If the latest confirmed opening is missing, in the future or more than seven calendar days old, the panel withholds the forecast. It still shows the lists. A projection depends on recorded data and cannot confirm a bank balance. The endpoint reads several queries, so refresh after simultaneous edits. Large-business performance has not been measured.

The GET endpoint `/api/v1/finance/daily-brief?business_id=<active id>` requires DATA_VIEW in the active business. A mismatched business returns 409. The response specifies private, no-store. It omits phone, email, buyer name and free-text memo fields. References are user data and should stay private.

## What the isolated SQLite test demonstrated

The customer example uses fictional records and the current cash service. Only the test supplies an outer transaction around two existing methods. Each method ordinarily commits independently. Never imitate this as two live requests.

| Checkpoint | Cash received | Applied across invoices | Unused credit |
| --- | ---: | ---: | ---: |
| Original allocation | ₹10,000 | ₹10,000 | ₹0 |
| After an interruption at either intermediate step and rollback | ₹10,000 | ₹10,000 | ₹0 |
| After replacing the original allocation | ₹10,000 | ₹7,500 | ₹2,500 |
| After assigning the credit to a second invoice for the same buyer | ₹10,000 | ₹10,000 | ₹0 |

The test checked saved events, invoice and receipt results, reconciliation, Trust Centre issues and the unchanged projected close. No refund occurred. After replacement, history records ₹17,500 of gross applications and ₹10,000 of reversals. The net ₹7,500 is correct. A business user still needs one clear correction entry for ₹2,500, linked to all underlying events.

## Next engineering decision

Prototype a shared correction ID and a grouped history view in the isolated workflow. Preserve each underlying event, reconcile both gross and net amounts and check retries against the same request. Verify customer and supplier cases separately, including concurrent changes, permissions, period locks and interruptions on disposable PostgreSQL. The SQLite experiment does not cover those guarantees. The earlier independent rehearsal uses its own records.

No production partial reversal, second approver, solo exception, role mapping, grants, worker changes or migrations are included. Keep the existing whole-line guard. D1–D8 still need the recorded decisions in WAVE_1_1_DECISION_SHEET.md. Keep R42 on hold pending resolution of the audit failures and the other release requirements.
