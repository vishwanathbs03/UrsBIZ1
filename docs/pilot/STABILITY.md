# UrsBiz stability update

**20 December 2026 · Local review with synthetic records · R42 HOLD**

The starting point was UrsBiz_Latest_Merged_Source.zip. Its SHA-256 was 087ea8db192186443628853dcbd07891a258aa0b4f7803b2211fb938d5dbe493. All 1,558 original manifest entries matched. The 1,557 project files were identical to the merged source folder in work.zip. The original files are untouched. This update keeps the frontend, backend, navigation, theme and migration head 20261219_0003. It adds no database migration.

The assistant, reports and schemes views and local demo launcher retain the four exact local edits. The weekly cash service changed further and retains the original SQLite guards on invoice review, receipt splitting and allocation. Do not replace it with the earlier backup. The root development status report and earlier dated reports describe prior builds.

## 20 December · Full allocation confirmation

This follow-up applies to the verified stability build after the worker fix. Keep the original project separate. No authorization, signing, migration, approval threshold or database function has been introduced. Use synthetic data only.

**Observed before the change.** In an isolated API check an unsupported amount_inr of 2500.00 on a single ₹10,000 allocation was ignored. The API returned 200 and reversed ₹10,000. This was a direct API case. The existing browser interface only offered whole-line reversals.

**New behavior.** Review the original receipt, invoice, amount and reason. Cancel or press Escape to leave the records alone. Confirming reverses the entire selected application of the receipt. Other split lines stay applied. The corrected amount remains customer credit. No refund is issued. A repeated successful request returns the current state without a second reversal event.

- POST /api/v1/finance/receipts/reverse retains its existing full-allocation request fields. Unknown JSON fields and query parameters return 422. Allocation IDs must be positive integers.
- The updated browser sends business_id and expected_allocated_inr. A different active business or an amount mismatch returns 409. The latter is checked inside the existing serialized reversal path. Existing clients can still send just an allocation ID and reason. Review all integrations before rollout.
- The amount is a check on the full allocation. The endpoint has no partial amount instruction. Text in a reason is explanatory only. For a ₹2,500 correction within one ₹10,000 line, cancel. Do not confirm the ₹10,000 reversal.
- The person confirming here is the same person who initiated the review. There is no new second-person authorization. The future partial correction and the integration of operational and audited records remain subject to the decision sheet.

### Local results for this change

The Linux verification used Python 3.12, the existing dependency lock, Node 24, synthetic data and fresh local databases. The prior Windows result of 114 application checks and one SQLite browser journey predates this change. Repeat Windows verification before accepting the review copy.

| Run | Result |
| --- | --- |
| Focused application runner | 124 passed, 13 warnings. Includes ten new cases covering invalid payloads, business scope, permissions, stale amounts and repeated requests. |
| Frontend | Type checking, lint and production build passed. |
| Cash workspace | Four PostgreSQL desktop/mobile light/dark journeys and one SQLite desktop journey passed. Browser checks cover cancelling, pressing Escape, reviewing the specific split line and confirming. |
| Six audit test files | 61 passed and 33 failed. The failing IDs are identical to the previous list. |
| Wider checks | The broader prompt3b scenario was updated to use the confirmation step. It and the complete repository suite were not run. No Docker, cloud, live provider or customer verification was performed. |

Keep R42 on hold. Record D1–D8 only after the designated reviewers have actually decided. The first engineering question is how to make both corrections and audit history succeed or fail together for one operation ID.

## Previous update · Worker audience check

The original stability build rejected the test token for another service but returned different library wording. The worker now translates that specific error into the existing "Invalid audience" message. The JWT validation options and existing audit test assertions are unchanged. The added test checks that a rejected token triggers no database connection and is absent from the error text.

The updated local runner passed 114 checks in Linux with frontend dependencies installed. The SQLite browser journey also passed using the same frontend build. The previous Windows report covers the earlier 113 checks and one browser test. Windows has yet to verify this correction.

The same six audit modules ran on two separate disposable PostgreSQL 18.6 databases at schema 20261219_0003 with synthetic data. The original stability source yielded 60 passes and 34 failures. The corrected build yielded 61 passes and 33 failures. Both audit runs exited with code 1.

| PostgreSQL test file | Passed after fix | Failed after fix |
| --- | ---: | ---: |
| test_financial_audit_security.py | 28 | 11 |
| test_wave11_audit_separated.py | 1 | 18 |
| test_wave11_d2_d7_diagnostics.py | 5 | 2 |
| test_wave11_retry_and_lifecycle.py | 10 | 2 |
| test_wave11_matrix_runner.py | 5 | 0 |
| test_claim_fencing.py | 12 | 0 |
| **Total** | **61** | **33** |

The 33 failing test IDs match [the historical list](worker-review/failures.txt) exactly. The text of 29 failures directly identifies an unavailable database function. The four other assertions concern a concurrent reversal, a pending job and two correction attempts. Rerun all six files after implementing the reviewed database work before attributing every failure to the same cause. No business rule or D1–D8 decision was changed. R42 remains on hold.

The two earlier individual worker tests overlap this suite. Do not add them to the suite total. The previously reported four PostgreSQL browser journeys cover the initial stability build. This follow-up repeated the desktop SQLite journey only.

## Try the changes

Follow [Windows setup and local checks](LOCAL_REVIEW.md). Continue with the [Trust Centre walkthrough](TRUST_UPDATE.md). Use the fixed fictional week in backend/tests/fixtures/cash.

1. Register a fictional business and open Dashboard → Weekly Cash Review → Cash Workspace → Imports. The five tiles show posted batches across all weeks for this business. Pick opening cash and preview ₹48,000. Verify the posted count stays unchanged until confirmation. Confirm the same opening a second time. Its count should stay at one. A correction uses Trust Centre and a different authorized approver.
2. Import bills, obligations, cleared allocations and promises using the fixture order. A payment already included in opening cash must stay counted once. A promise cannot close the ₹22,000 gap. The guide has English and Kannada labels. Historical counts do not prove this week is complete.
3. Try an INR field with three decimal places or a date with trailing text. Fix the source and preview again. For CSV, quote grouped values such as "1,20,000.01". Dates use YYYY-MM-DD or a complete local ISO timestamp.
4. Ask whether R-01 was included, then ask about R-010. The assistant checks complete references. Use ₹ or INR before an amount. If several receipts have the same amount, provide a receipt reference. The evidence is internal bookkeeping and does not establish that a bank settled a transaction.
5. In Trust Centre compare a receipt file for the matching dates. Change a fictional amount by one paisa. An authorized reviewer can download all checks or just differences. The comparison does not post changes. The file limit is 5 MB for comparisons and 10 MB for previews.
6. Review a blocked reversal. An inconsistent invoice or credit must be investigated before retrying. A business switch resets the form. A stale business ID on a preview or history query returns a conflict.

## Development stages

| Stage | Included here | Remaining before release |
| --- | --- | --- |
| 6 — Dependencies | Updated the npm lockfile, Python pins and test constraints. Replaced python-jose with PyJWT. Kept Next.js 15. | Recheck the actual Windows, CI and deployment environments. Validate existing sessions with synthetic users during staging. |
| 7 — Worker | Requires an explicit role-specific URL and an explicit mode. Checks login and reversal routine availability before claiming work. | Four SQL procedures and the eight maintainer decisions below remain outstanding. |
| 8 — Financial records | Strict user input, active-business checks and refreshed ledger rows. Extended the SQLite guard to imports, promises and reversals. Added checks for negative balances and invalid allocation links. | Exercise multiple processes and real role permissions on disposable PostgreSQL. Reconcile the operational and audit flows. |
| 9 — Assistant | Exact opening-receipt evidence, amount checks and ambiguous-match handling. | Test real user wording with fictional data and obtain Kannada review. No live provider was tested. |
| 10 — Performance | Import checks select the references in the upload. Summary counts use a business-scoped group query. | Measure latency and memory with representative volumes and concurrent sessions. No speedup is claimed. |
| 11 — Recovery | Tested clean migration round trip, downgrade refusal with existing controls, and SQLite recovery coverage. Source backup and restore tools are in the kit. | Rehearse PostgreSQL backup, restore and post-restore reconciliation in staging. A ZIP is not a database backup. |
| 12 — UX | Five import tiles, file and total reset on selection or posting, and a differences-only export. | Observe independent task completion and keyboard use. |
| 13 — Readiness | Blank deployment template, corrected Compose paths, startup checks, regression runner and manifests. | Validate containers, secrets, monitoring, alert routing, rollback and the full isolated test suite. |
| 14 — Pilot | Local walkthrough and success measures below. | Record permission to start a pilot. No pilot or deployment was performed. |

## Earlier stability verification record

The local review used Linux, Python 3.12, Node 24 and disposable data. Test counts below cover separate runs. They do not represent the full repository.

| Check | Result |
| --- | --- |
| scripts/verification/check_stability.py | 113 passed with 12 warnings. Includes business isolation, cash, reporting, profile, assistant, accessibility, configuration and connector checks. |
| Worker configuration and actor binding | 2 passed with one warning in a separate focused run. |
| PostgreSQL 18 | Upgraded through 0002 to 0003, downgraded with empty controls and upgraded again. A populated control history blocked a downgrade as designed. |
| Simultaneous correction approval | Two competing attempts gave one decision. Opening changed from ₹48,000 to ₹50,000 once. The disposable connection had elevated test privileges. |
| Frontend | Clean npm installation with lifecycle scripts disabled, type check, lint and production build passed. |
| Browser | Four PostgreSQL journeys passed in desktop light, desktop dark, mobile light and mobile dark using Chromium. One additional SQLite desktop check passed. Mobile runs emulate viewports. |
| Dependency checks | npm audit on the lockfile went from 19 flagged packages to 0. pip-audit went from 8 flagged packages out of 60 to 0 out of 59 in the installed test environment. pip check passed. |
| Infrastructure | YAML parses and the referenced local mounts and template exist. Docker was unavailable. No image, cloud, remote CI or Windows execution was verified. |

See [dependency evidence](dependency-checks.json) for package names, prior advisory IDs, hashes and scope. Results reflect the package data available during the checks. Future advisories, untested platforms and application logic remain separate risks. Warnings included deprecated test-client and framework APIs. The existing Next lint command also reports a deprecation. npm flags the ESLint 9 line as out of support. Plan a separate lint tool migration.

On Windows use the normal requirements files. Linux Python 3.12 CI and the backend Docker build apply backend/constraints-linux-py312.txt. Recreate environments so removed packages do not remain installed. Never copy a virtual environment or node_modules from another machine.

## Operational boundaries

The local demo uses placeholder AI and temporary SQLite. Run the verification script from a fresh copy. It chooses a temporary database shared by the test threads and limits network access. Do not point tests at a working database. The follow-up above reproduces the 33 earlier audit failures. They remain open.

The production configuration now requires a PostgreSQL URL, two distinct secrets of at least 32 characters, secure HTTP-only cookies, HTTPS origins without trailing slashes, debug off, headers and rate limits on, and the configured KMS settings. It also checks the resulting schema revision. Review these stricter choices before changing an existing environment. Do not replace an existing connector encryption key without an approved data migration and recovery plan.

The template in deployment/env/.env.production.example contains blank values. An operator preparing a separate staging environment must supply private settings, backend image and Grafana credentials. Keep the API and signing worker identities separate. The root Compose file includes deployment/docker-compose.production.yml. Validate locally with **docker compose config --quiet** in an isolated staging checkout before any container test. Do not publish the rendered configuration. Confirm service credentials, persistent report storage, network routing, TLS termination, and the worker-specific Google Cloud KMS client dependency separately.

The worker uses KMS_DATABASE_URL. It no longer falls back to a test URL. Its **--test-startup** mode validates configuration only. **--check-db** runs a read-only login and catalog check for the two executable 12-argument reversal functions. It does not approve a signature, evaluate the function bodies, or test key lifecycle operations. The check correctly returned a nonzero exit locally. **--run-once** can process a job. Keep that mode off during this review.

## Release decision and pilot

R42 remains on hold. The pending database routines are public.record_ar_allocation_reversal, public.record_ap_allocation_reversal, public.rotate_audit_public_key and public.revoke_audit_public_key. The existing [D1–D8 decision sheet](WAVE_1_1_DECISION_SHEET.md) has zero approvals. Use the [procedure specification](WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md) and record genuine maintainer decisions. No special privileges, procedure implementations or approvals were added. The cash workspace reversal and the independent financial audit worker remain separate paths.

After approvals and reviewed implementation, use an isolated PostgreSQL environment to rerun the full audit suite, reconcile balances, restore a backup, and validate access with the intended roles. Run the remaining product suite and stage the deployment privately before inviting owners.

For a future supervised trial, ask three owners to complete the weekly review using two representative export formats with fictional records. Track time to first usable week, discrepancies found, duplicate postings, incorrect receipt confirmations and whether the owner can explain the next shortfall without coaching. A proposed target is a first review under 15 minutes, zero incorrect confirmations and zero duplicate postings. Stop the trial for any cross-business visibility, unexplained balance or incorrect posting. These are proposed measures. No participant results are claimed.
