# UrsBiz Trust Centre

**19 December 2026 · Local review build · R42 remains on hold**

Open **Dashboard → Weekly Cash Review → Open Cash Workspace → Trust Centre**. This update keeps the Next.js dashboard, FastAPI routes, SQLAlchemy data layer, original themes and Digital Twin. It changes the weekly cash workspace and adds two tables. Use synthetic records for evaluation.

Start with [local setup and commands](LOCAL_REVIEW.md). The [merge instructions](UrsBiz_Merge_Prompt.md) cover an existing checkout. If you opened the complete source bundle, the changes are already present.

## What shipped

| Phase | Available now | Limits |
| --- | --- | --- |
| 1. Cash integrity | Changed opening references are blocked during preview and rechecked at confirmation. Repeated openings return NO_CHANGE. The current opening can be corrected through a reasoned request and an independent decision. Period controls, reference checks and invoice buyer IDs protect the cash workflow. | The two-person rule applies to opening amount corrections. It does not redesign all imports, customer credit, refunds or the separate signed ledger. |
| 2. Review and recovery | The dashboard lists the 30 most recent cash activities, opening changes, decisions, and checks for duplicate references and accounting differences. A business export includes permitted decision metadata without private correction notes. A local SQLite backup utility verifies a separate restore. | Activity history is application-level. The SQLite utility copies the entire test database in plaintext and excludes uploaded files. Production recovery remains unverified. |
| 3. Cash explanation | Ask the existing assistant “Explain the cash calculation” or “ನಗದು ಲೆಕ್ಕ ಹೇಗೆ?” The same recorded base week supplies the amounts and references. Promises stay outside cash. | The explanation is deterministic. A shifted or hypothetical period without a complete calculation shows insufficient evidence. A fluent reader should review the Kannada. |
| 4. Owner review | English and Kannada summaries identify a missing or old opening, accounting issues, the first projected gap or held invoices. Expand the calculation to see daily movements, included receipt references and excluded promises. | The dates start at the latest recorded opening. A seven-day projection covers listed bills only. No live bank feed, automatic reminder or background notification is enabled. |
| 5. Receipt comparison | Compare CSV or a single value-only XLSX worksheet against settled receipts by reference, amount and date. Export all results to CSV. No statement entries are posted. | This requires a normalized receipt list with the same reference IDs. It cannot verify an entire bank statement or reconcile vendor payments. |

## Try the high-risk cases

Use a fresh local demo with the five cash fixtures in the order in [the walkthrough](LOCAL_REVIEW.md). Start these checks **before** adding any new receipts. The sample opening is 14 December 2026. Bills are ₹45,000 and ₹25,000. The ₹12,000 receipt is already in the opening. The ₹24,000 promise contributes no cash.

1. **Changed amount.** Preview [opening_conflict.csv](examples/opening_conflict.csv) as Opening Cash Balance. OPEN-01 changes from ₹48,000 to ₹50,000. The preview must block confirmation and keep the ₹22,000 gap. Repeating the original file must report no change. A second reference on the same date also triggers review.
2. **Approval.** In Trust Centre request ₹50,000 with a short explanation. The requester can withdraw. A different authorized reviewer can decline or approve. Until approval the balance stays ₹48,000. After approval the calculation becomes ₹50,000 + ₹0 − ₹70,000 = −₹20,000. Activity shows the before and after amounts. A single test account can withdraw but cannot approve its own request. The automated tests exercise both roles without invitations or email.
3. **Compare.** Choose 10–14 December 2026 and [check_receipts.csv](examples/check_receipts.csv). R-01 should show a ₹0.01 difference. Change the file amount to 12000.00 and compare again for an exact match. A receipt included in opening cash is still a settled receipt on its actual date. The check never adds it to the projection again.
4. **Buyer identity.** Import [buyer_codes.csv](examples/buyer_codes.csv) as Open Customer Bills. BR-1 and BR-2 share a name but have different buyer IDs. They cannot share a split. BR-1 and BR-3 have the same ID and can share a receipt. Use a stable, case-sensitive external code for new invoices. Existing invoices without IDs still use names and require manual identity checks. The importer refuses to silently change an existing buyer ID.
5. **Close and reopen.** After resolving pending requests, the primary owner may close through a completed India calendar day. On the sample business, close through 11 December 2026 if that day has passed. Reversing R-01 must be blocked. Explicitly reopen with a reason to release all closed dates. The check covers opening date, bill invoice date, obligation due date, receipt date and reversal date in the weekly cash workflow. It does not freeze every ERP entry, promise, review note or external integration.
6. **Recovery.** The local demo deletes its database on exit. For a separate, stopped, synthetic SQLite database, run the following from the project root. Choose an unused output path. A backup contains private data if the database does. Keep it outside the repository.

```powershell
py -3.12 backend\scripts\cash_snapshot.py D:\test\local.db D:\test\review-copy.db
```

The utility opens the source read-only, makes a SQLite backup, checks database integrity and foreign keys, and compares cash table counts after a separate temporary restore. It refuses to overwrite earlier backups. Store the printed checksum with the review notes.

## Integration contract

All new routes are below /api/v1/finance/trust. The server resolves membership, checks permissions and rejects a different active business. Every control write includes business_id, the current review version, and a reason of 5–240 characters. Refetch after a conflict. A receipt comparison uses a maximum 5 MB, 10,000 records and an inclusive range of 1–366 days. Dates are YYYY-MM-DD. Monetary values are decimal rupees without grouping separators, with at most two decimal places.

| Method and suffix | Fields and result |
| --- | --- |
| GET on the base path | Supply business_id as a query parameter. The response includes the projection, recorded checks, capabilities, review version, closed date, pending requests and permitted activity. |
| POST /corrections | Include opening_id, previous_inr and amount_inr. Requires financial request rights. The reference, basis and effective date stay fixed. |
| POST /corrections/{request_id}/decision | Include action APPROVED, DECLINED or WITHDRAWN. The requester alone may withdraw. Approval or decline requires a different person with financial approval rights. |
| POST /period | Include through_date as a date. An explicit JSON null reopens all dates. Primary owner only. |
| POST /compare | Submit business_id, start, end and file as multipart fields. Use only receipt_ref, received_date and amount_inr. Requires financial request rights. |

The local pilot uses the existing approval roles of Owner, Administrator and Manager for an opening correction. An Analyst may request. A Viewer cannot decide, request, upload comparison files or see review history. The decision trail is separate from the privileged reversal and signing system. A single-user business needs a second reviewer for corrections. A later dated opening should represent a real new balance.

## Migration and rollback

The new Alembic revision 20261219_0003 follows 20261219_0002. It creates cash_control_events and cash_buyer_links. It introduces no SQL grants or signing procedures. Deploy code and schema together only after review. Check for competing heads and test database-role access with your intended staging role before use. To inspect a fresh local scratch database from backend, run the following only after setting both DATABASE_URL and DATABASE_URL_UNPOOLED to that disposable target.

```text
python -m alembic -c migrations.ini heads
python -m alembic -c migrations.ini upgrade head
python -m alembic -c migrations.ini current
```

The local launcher does this automatically. With empty new tables, a scratch rollback can target 20261219_0002. Once either table holds data, downgrade refuses to drop it. For recovery, preserve the current state, restore a verified pre-change snapshot into an isolated target, compare balances and replay any subsequently approved business changes under review. Restoring source files alone cannot restore data. Do not pair an older app with a populated close-date table because it will not enforce the new controls.

## Local verification and remaining release work

- 47 selected backend tests passed with network sockets restricted. The test list is in the local guide. It covers controls, receipt processing, export permissions, offline chat grounding, migration safeguards, accessibility and localization. Existing dependency warnings remain.
- TypeScript, lint, the Next.js production build and Python dependency checks passed. The build produced 29 static pages. The existing Next.js lint command emitted a deprecation notice.
- Chromium passed the PostgreSQL cash journey in desktop and phone-size views in light and dark modes. The desktop test also passed through the temporary SQLite launcher. Tests used synthetic accounts in Linux, Python 3.12, Node 24 and PostgreSQL 18.6. Phone-size tests use browser emulation. Windows and physical mobile devices still need confirmation.
- PostgreSQL migrated from the prior revision to the new head, rolled back with empty control tables and migrated forward again. Two simultaneous approvals of one synthetic request produced one stored decision. This local concurrency check used a privileged disposable database connection. Verify the deployment role separately.
- The full repository test suite was not rerun. The [previous report](UrsBiz_Change_Report.md) records 33 unresolved financial-audit test failures. Four missing database procedures for customer and supplier reversals and key rotation and revocation, plus the eight [pending maintainer decisions](WAVE_1_1_DECISION_SHEET.md), remain outside these cash changes.
- Before using real business records, complete the signed-audit work, role checks, isolated full regression suite, staging recovery, retention review and supervised pilot. The host, remote Git repository and existing business databases were untouched.
