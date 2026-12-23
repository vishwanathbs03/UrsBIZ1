# UrsBiz audit test guard

**20 December 2026 • Test-only candidate • R42 HOLD • D1–D8 pending**

The offline correction pilot is unchanged. This patch affects verification code only. The application, financial routines, account permissions, worker, migration chain, interface and formal approvals remain as they were. Keep the 33 historical PostgreSQL failures open until a new authorized database run is available.

## What changed

The earlier focused matrix listed four suites. It left the D2/D7 diagnostics and claim fencing cases out of those focused runs. Each child step relied on the pytest exit status alone. Pytest can return zero when every selected case is skipped. Replaying a real offline pytest result with all 39 original checks skipped gave PASS in the old runner and FAIL in the revised runner. Both retained the child exit code of 0. The aggregate exit changed from 0 to 1.

The six tracked suites now use unique JUnit filenames. A targeted suite must cover every recorded ID from its module, with no missing results, skips, errors, repeated IDs or contradictory summary counts. Newly added passing tests are allowed. The runner checks the five existing runner tests once for the focused modes. The general backend suite can contain unrelated optional cases and has its own summary check. Its broad result cannot substitute for the focused tests. The runner rejects an empty or unknown mode, a repeated mode, a protected port and a database name collision instead of dropping an existing database.

The 94 IDs in backend/tests/wave11_recorded_cases.json come from saved PostgreSQL results. The historical counts are 61 passed and 33 failed. The file does not grant exceptions to failed cases. The 26 new harness checks are a separate suite outside that historical inventory.

## Why some financial tests were misleading

| Historical ID | Change to the test |
| --- | --- |
| F04 | Five ₹3,000 operations compete against ₹5,000. Count successes after commit, surface thread exceptions, bound the barrier wait, and report error categories. A result of zero successes alone cannot prove a race. The test still requires one success, four excess-amount refusals and a ₹3,000 total. |
| F11, F28, F29 | Reserve the test job and verify the returned job ID. Keep completion and stored-result checks. |
| F30 | Isolate the customer and supplier jobs separately. A pending customer retry must not consume the supplier check. Report both missing functions if both claims reach those failures. |
| F31 | Require an actual successful supplier result, then check the completed job cannot run twice. Verify the original ID, one attempt, the saved result and one reversal. A separate reconciliation notice for another exhausted job is allowed. |
| F32, F33 | Inject a first-attempt timeout before signing. Retry the same job through its normal path. Check both IDs, two attempts, the saved operation key and the expected stable nonce. Missing routines must leave unchanged balances and zero reversal rows and still fail. A successful retry must match the stored result, the exact original allocation, one reversal and the proposed corrected balances. |

The timeout is a test double for an interruption. No financial success is stubbed. The balance examples are proposed acceptance criteria for D1. They neither authorize those outcomes nor show a completed implementation. Page 5 of the earlier review incorrectly described F04 as two attempts. The revised historical PDF in the kit reflects all five. The two-request scenario in the browser pilot is a different example.

## What is still unproven

The previous fixture temporarily marked other pending or claimed jobs failed, then restored them to pending even if they had been claimed. The new helper requests row locks on competing jobs in a separate transaction. An existing conflicting lock stops the test. The production claim query already uses SKIP LOCKED. The fixture never changes other rows' status or error text to isolate a job. It assumes an isolated database, serial execution and no outside producers. An unrelated job arriving after lock acquisition is still possible on a shared queue. The new lock behavior has been checked with test doubles only. Job interference is a possible cause of the historical zero attempts, not a proven cause.

Four audit fixture modules no longer probe localhost on import. No URLs means the database cases are skipped, which fails a required matrix step. Partial or mismatched configuration stops collection. The expected variables are TEST_ADMIN_DB_URL, TEST_APP_DB_URL and TEST_KMS_DB_URL. They must name the matching postgres, ursbiz_app and ursbiz_kms_worker roles, one loopback address, one non-default port and one UrsBiz test database. Names and URLs alone cannot prove a database is disposable. Other project test suites are outside this guard. Do not run the database matrix on a working machine or working database.

## Safe checks

From the project root, run the following commands with Python 3.12. They do not start the application, a worker, migrations or a database. Leave the --dry-run-plan switch in place.

```powershell
python -B backend/tests/test_audit_harness_guards.py
python -B backend/tests/run_wave11_matrix.py --dry-run-plan --modes fresh
python -B scripts/verification/verify_source.py
```

The plan lists six suites. Viewing it executes no database tests. The historical results and the simulated results must remain separate.

## Next engineering review

1. Compare the fixture and assertion changes with the previous versions, particularly the deliberate timeout and the proposed customer and supplier balance expectations.
2. For a separately authorized integration run, the database maintainer should use a new disposable environment and synthetic records only. Verify unrelated job status, error text, lease and attempts before and after isolation, including exception cleanup, a pre-existing lock and a completed job. Keep post-commit acknowledgement loss separate from the pre-signing timeout.
3. Keep all 94 test identities visible. Record fresh XML, actual exit codes, skipped and missing IDs and before/after financial snapshots. Preserve negative authorization and no-write checks. Report any remaining failures by ID.
4. The four absent routines still require reviewed implementation. No role grant, key change or production decision follows from running these tests.
