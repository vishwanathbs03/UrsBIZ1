# Audit worker review · 19 December 2026

**Verdict**  The stale-acknowledgement regression passes locally. R42 stays on hold. This is an independent candidate based on the uploaded source. The earlier E1 result was supplied as text. Its separate patch archive was absent. The included `worker.patch` already matches the running source in this delivery.

## What changed

The worker increments the attempt number under the same row lock used to claim the job. Both completion paths require the same database ID, job ID, claimed status, worker name and attempt number. The database returns the updated row ID. If nothing matched, the caller receives STALE_CLAIM with acknowledged set to false. A lease that expires before a replacement arrives can still finish. An acknowledgement failure cannot enter a second unconditional write.

The configured maximum number of attempts is unchanged. Exhausted abandoned jobs remain intact for manual reconciliation. Other eligible work can proceed. A one-shot worker reports exit 2 for a reconciliation notice. No operator should reset the attempts counter on the same job to replay it. The guarantee depends on the claim generation remaining monotonic. This is not a guarantee of exactly-once financial posting.

The current patch includes two additions beyond a minimal acknowledgement fix. A missing reversal nonce now gets the stable fallback specified by the repository's retry tests. The worker stores a sanitized error category instead of raw SQL parameters. Neither of these changes supplies a missing database routine or approves a retry policy. Review them before release.

## Evidence

| Diagnostic | Original upload | Candidate |
| --- | --- | --- |
| Normal business owner and foreign keys | Observation passes | Observation passes |
| App roles and unrelated business | Observation passes | Observation passes |
| Late success | Fails | Passes |
| Late failure | Fails | Passes |
| Worker name reused | Fails | Passes |
| Customer reversal | Fails | Fails |
| Supplier reversal | Fails | Fails |

The two original owner tests record the mismatch between the app and the worker. They do not prove every normal owner can execute privileged actions. The original seven diagnostics file is unchanged. A separate lifecycle test now invokes the production conditional update instead of running an obsolete copy of the broken SQL. The expected stale write count is still zero.

The added 12 cases use PostgreSQL for claim and acknowledgement state with a controlled checkpoint substitute. They cover success and failure around a replacement, the same or another worker name, claimed or completed state, expiry without replacement, valid retries, the final failed attempt, and exhausted work followed by healthy work. The three original stale-claim checks plus those 12 cases passed on a second disposable copy after `git apply --check` and `git apply`. All four files matched byte for byte. The patch should only be applied to the original matching source, never to this updated tree.

The four old fixture errors in the Prompt D report were about a missing signing_scheme column in the fixture. Those errors belong to an earlier run. They are separate from the failures observed here. The synthetic receipt R-02 was effective on 17 December. The 14 December timestamp is an opening reference. The event recording time is assigned at insertion. A true historical view would need a separate recording-time filter and retention decisions.

## Exact local PostgreSQL checks

Use a new disposable PostgreSQL 18 cluster only. A database administrator must provide the isolated owner and application roles already expected by this project. TEST_ADMIN_DB_URL, TEST_APP_DB_URL and TEST_KMS_DB_URL must refer to that same empty local database with their respective roles. DATABASE_URL must refer to the disposable migration account. Clear DATABASE_URL_UNPOOLED and keep secrets out of logs. Do not aim the audit tests at an existing business database. The fixtures alter job states and create synthetic users and financial rows.

From the backend directory, after setting up the dependencies and disposable cluster, run each command separately and keep failures visible.

```text
python -m alembic -c migrations.ini upgrade head
python -m alembic -c migrations.ini upgrade head
python -m pytest -q --disable-socket --allow-unix-socket --disable-warnings --tb=short tests/test_financial_audit_security.py tests/test_wave11_audit_separated.py tests/test_wave11_d2_d7_diagnostics.py tests/test_wave11_retry_and_lifecycle.py tests/test_wave11_matrix_runner.py tests/test_claim_fencing.py
```

PostgreSQL uses its native local client connection. The socket restriction covers Python sockets. The two migration commands completed. The audit run exited 1 with 61 passing and 33 failing tests. See `failures.txt` for the test names without any database parameters. A separate focused check on the patched second copy selected the following cases.

```text
python -m pytest -q --tb=short --allow-hosts=127.0.0.1,localhost,::1 --allow-unix-socket --disable-warnings tests/test_wave11_d2_d7_diagnostics.py tests/test_claim_fencing.py -k "real_claim_and_process_job or test_claim_fencing"
```

The focused run exited 0 with 15 passes and four deselections. The remaining full audit failures include missing routine calls, assertions about authorization and transaction behavior that cannot run as intended, and queued jobs that remain pending. These are overlapping failures. They do not establish 33 independent defects or any duplicate money movement.

Four PostgreSQL routines remain absent. They are `record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key` and `revoke_audit_public_key`. Review the existing decision sheet, diagnostic note and missing-procedures specification one folder up. No changes were made to migrations, database grants, the decision sheet, or the signed financial ledger. The dashboard's allocation correction uses the separate existing cash-review service. It cannot serve as evidence that the signed worker path works.
