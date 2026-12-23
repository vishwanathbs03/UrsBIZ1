# PostgreSQL audit results and revision fix

**20 December 2026 • R42 on hold • Formal approvals 0 of 8**

## What the review found

A passing test wrote the old revision 20261116_0003 to the database's migration record. The database had been created from the current head 20261219_0003. This changed what Alembic believed had run. There is no evidence here that the underlying schema was downgraded or that a Windows database was affected. The test was reproduced only in fresh, temporary Linux PostgreSQL instances.

The isolated case was test_migration_atomicity_and_revision_integrity. It committed an old revision before checking whether a refused downgrade left that old revision unchanged. The assertion passed even though the test itself had already changed the starting value. Two other cases set the same old revision inside transactions that later rolled back.

All three cases now read the original value and compare it with the single head derived from the migration files. Shared audit fixtures also check the committed revision before and after their work, including on a failing exit. A mismatch raises an error. The helpers never stamp or repair a database.

| Check | Existing review | Test patch |
| --- | --- | --- |
| Starting revision | 20261219_0003 | 20261219_0003 |
| Isolated case | Passed, left 20261116_0003 | Passed, kept 20261219_0003 |
| Six modules | 61 passed, 33 failed | 61 passed, 33 failed |
| Final revision after all 94 cases | 20261116_0003 | 20261219_0003 |
| Skipped tests / test errors | 0 / 0 | 0 / 0 |
| Pytest process exit | 1 | 1 |

## What is still blocking the audit path

Each failure explicitly reported at least one missing routine. The initial database catalog also confirmed all four were absent. This describes the first observable blockers. Further permission, balance, concurrency or retry failures may appear once the real functions exist. The count below assigns each case to one row only.

| First visible blocker | Cases |
| --- | ---: |
| Customer reversal only, record_ar_allocation_reversal | 17 |
| Supplier reversal only, record_ap_allocation_reversal | 8 |
| Both reversals, F30 | 1 |
| Key rotation, rotate_audit_public_key | 4 |
| Key revocation, revoke_audit_public_key | 3 |
| Total | 33 |

F04 recorded missing customer reversal calls for the competing attempts. F11 reached the customer reversal path. F30 identified both absent routines. F32 and F33 reached the checks for the same request, two attempts, a stable nonce, and unchanged balances and reversal counts before the missing routine caused failure. These tests deliberately interrupt the first attempt before signing. The second attempt uses the normal method. There was no successful audited posting.

| Suite | Passed | Failed |
| --- | ---: | ---: |
| Financial audit security | 28 | 11 |
| Separated audit checks | 1 | 18 |
| D2 and D7 diagnostics | 5 | 2 |
| Retry and lifecycle | 10 | 2 |
| Matrix runner unit checks | 5 | 0 |
| Claim fencing | 12 | 0 |
| Total | 61 | 33 |

## Scope and limits

The six modules ran directly with pytest on Linux, Python 3.12 and PostgreSQL 18.6. Each run started with a new loopback-only cluster, temporary role credentials, an empty test database and two executions of the project's upgrade-to-head command. A separate isolated run on each version reproduced the single-test behavior. An independent fifth cluster exercised the queue isolation helper with separate connections and a controlled selection query. All eight lock checks passed, including normal release, release on exception, a pre-existing conflicting lock and equality of the stored rows before and after the exercise. This check did not run the background service.

The six-module runs exercised application worker methods directly. Some tests use simulations or test doubles. No background worker process, deployment, production service or user database was used. The fixtures leave synthetic business rows in the disposable database. All five temporary clusters were stopped and removed. Four deprecation warnings per six-module run came from passlib's use of crypt and the application's use of datetime.utcnow. The Windows matrix, upgrade-from-older-version modes, dump/restore, full backend suite and browser journeys were outside these runs.

The candidate changes tests and their support code only, along with this note and file manifests. They preserve the original test IDs. No migration, routine, permission, application logic or live correction behavior changed. The accompanying ZIP contains redacted JUnit reports, a 94-row comparison and the machine-readable run summary. The redacted copies retain case identity, duration and outcome. They omit raw tracebacks, SQL and credentials.

## Next decision

The next work is a joint review of D1–D3 with the named technical, finance, product, security and risk owners. Resolve one posting path, how the owner and an independent reviewer are recognized and whether every amount requires that reviewer. Review D4–D8 before implementing privileged audit routines. The proposed behavior and the example amounts are not approvals. Keep R42 on hold until the required work and release checks are complete.
