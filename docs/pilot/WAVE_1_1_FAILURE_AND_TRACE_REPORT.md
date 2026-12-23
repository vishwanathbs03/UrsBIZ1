# Wave 1.1 Failure Mapping, Expected Signatures & End-to-End Reversal Trace

**Status:** `REVIEW ONLY — NO PRIVILEGED DDL INSTALLED / PILOT CLOSED`  
**Repository:** `D:\UrsBIZ2-dev` (baseline Prompt B fingerprint: `f99d9050f44d0c10b144d85ae17ecf26dd8a31407280f81abf4c219fa17f1444`, `1,512` files — zero diff before adding review runner/tests/docs)  
**Prior runner provenance:** The earlier `run_prompt_b_matrix.py` existed **only in external conversation scratch** (`scratch/run_prompt_b_matrix.py`) and returned wrapper exit code `0` even when child pytest runs exited `1`. It has been replaced by the reproducible repository-local runner [run_wave11_matrix.py](file:///D:/UrsBIZ2-dev/backend/tests/run_wave11_matrix.py), proved by [test_wave11_matrix_runner.py](file:///D:/UrsBIZ2-dev/backend/tests/test_wave11_matrix_runner.py). Existing failed run logs remain intact in scratch.

---

## 1. Exact Expected Function Signatures (Caller Contract)

Zero definitions exist in `D:\UrsBIZ2-dev`, git history, or PostgreSQL `pg_proc` (`20261219_0002`). Exact signatures derived strictly from current callers:

### 1.1 `public.record_ar_allocation_reversal`
- **Callers:** `backend/app/services/audit_worker_service.py:374, 383`, `test_financial_audit_security.py` (11 sites), `test_wave11_audit_separated.py` (5 sites).
- **12 positional arguments observed in SQL calls:**
  1. `p_business_id` — `INTEGER` (caller passes Python `int`)
  2. `p_allocation_id` — `INTEGER`/`BIGINT` (`ar_payment_allocations.id` is `BIGINT`; callers pass Python `int` which PG binds as `integer`!)
  3. `p_reversed_amount` — `NUMERIC` (`18,2`; e.g., `2500.00`)
  4. `p_amount_paise` — `INTEGER`/`BIGINT` (`ar_allocation_reversals.amount_paise` is `BIGINT`; callers pass Python `int`, PG binds `integer`)
  5. `p_currency` — `VARCHAR`/`TEXT` (literal `'INR'`)
  6. `p_reason` — `VARCHAR`/`TEXT` (up to 500 chars; Unicode/Kannada/quotes/backslashes)
  7. `p_actor_user_id` — `INTEGER` (`users.id`)
  8. `p_nonce` — `VARCHAR`/`TEXT` (32–64 lowercase hex chars)
  9. `p_key_id` — `VARCHAR`/`TEXT` (1–32 chars, `audit_signing_public_keys.key_id`)
  10. `p_algorithm` — `VARCHAR`/`TEXT` (literal `'ED25519'`)
  11. `p_signature_hex` — `VARCHAR`/`TEXT` (128 hex chars)
  12. `p_reversed_at` — `TIMESTAMPTZ` (Python aware UTC `datetime` or `NOW()`)
- **Return:** `BIGINT` (`ar_allocation_reversals.id > 0`).
- **Type-matching caution:** Because psycopg2 sends literal `'INR'`/`'ED25519'`/`reason` as `unknown` and Python ints as `integer`, PostgreSQL matches `(INTEGER, BIGINT, NUMERIC, BIGINT, VARCHAR, VARCHAR, INTEGER, VARCHAR, VARCHAR, VARCHAR, VARCHAR, TIMESTAMPTZ)` via implicit `integer -> bigint` / `unknown -> varchar` coercion — **only** if no ambiguous overload exists.

### 1.2 `public.record_ap_allocation_reversal`
- **Callers:** `backend/app/services/audit_worker_service.py:376, 383`, `test_financial_audit_security.py:495`, `test_wave11_audit_separated.py` (5 sites).
- **12 positional arguments:** Identical shape to `record_ar_allocation_reversal`, referencing `vendor_payment_allocations.id` (`BIGINT`) and inserting into `vendor_allocation_reversals`.
- **Return:** `BIGINT` (`vendor_allocation_reversals.id > 0`).

### 1.3 `public.rotate_audit_public_key`
- **Callers:** `test_financial_audit_security.py:838`, `test_wave11_audit_separated.py` (3 sites). **Zero** application callers in `backend/app/`.
- **4 positional arguments:**
  1. `p_key_id` — `VARCHAR(32)`/`TEXT`
  2. `p_public_key` — `VARCHAR(128)`/`TEXT` (64 lowercase hex chars for raw Ed25519 key)
  3. `p_algorithm` — `VARCHAR(32)`/`TEXT` (literal `'ED25519'`)
  4. `p_grace_seconds` — `INTEGER` (test calls pass `3600` positive, `90000` negative)
- **Return:** Unspecified (all callers ignore return value).

### 1.4 `public.revoke_audit_public_key`
- **Callers:** `test_financial_audit_security.py:842`, `test_wave11_audit_separated.py` (3 sites). **Zero** application callers in `backend/app/`.
- **2 positional arguments:**
  1. `p_key_id` — `VARCHAR(32)`/`TEXT`
  2. `p_reason` — `VARCHAR(255)`/`TEXT` (test calls pass `'Scheduled rotation'`, `''` negative)
- **Return:** Unspecified (all callers ignore return value).

---

## 2. Per-Test Failure Mapping

Counts are kept **strictly separate** across suites.

### 2.1 Original 39 (`backend/tests/test_financial_audit_security.py`) — `28 exercised-pass`, `11 failed`, `0 unproven`

| Test ID | First Failing Operation (`file:line`) | Observed Error | Next Assertion That Cannot Yet Run |
|---|---|---|---|
| `test_app_denial_of_reversal_procedure_and_direct_dml` | `SELECT public.record_ar_allocation_reversal(...)` (`L298`) | `UndefinedFunction` (`42883`) failed `assert "permission denied"` at `L309` | Direct `INSERT` DML denial check on `ar_allocation_reversals` (`L312–326`) |
| `test_unauthorized_actor_rejection` | `SELECT public.record_ar_allocation_reversal(...)` (`L358`) | `UndefinedFunction` (`42883`) failed RBAC message assert (`L375`) | `"Requires OWNER or FINANCE_ADMIN role"` (`L376`) |
| `test_symmetrical_ar_and_ap_reversals` | `SELECT public.record_ar_allocation_reversal(...)` (`L453`) | `UndefinedFunction` (`42883`) | `ar_rev_id > 0` (`L471`), entire AP call (`L495`), chain head (`L515–520`), over-reversal (`L526–544`) |
| `test_concurrent_competing_reversal_race_condition_protection` | 5-thread `SELECT public.record_ar_allocation_reversal(...)` (`L626`, caught into `errors`) | `AssertionError: assert 0 == 1` (`L656`) | `len(errors) == 4` (`L657`), `"Excess Reversal"` check (`L659`), `SUM == 3000.00` (`L667`) |
| `test_nonce_replay_protection` | First `SELECT public.record_ar_allocation_reversal(...)` (`L698`) | `UndefinedFunction` (`42883`) | Replay attempt & `"replay detected"` check (`L708–719`) |
| `test_hostile_search_path_resilience` | Employee decoy `SELECT public.record_ar_allocation_reversal(...)` (`L765`) | `UndefinedFunction` (`42883`) failed `assert "lacks authorization"` (`L774`) | Legitimate admin call succeeding despite `pg_temp.business_members` (`L777–786`) |
| `test_public_key_lifecycle_and_24h_grace` | `SELECT public.rotate_audit_public_key(...)` (`L837`) *(after `chk_pubkey_retirement_grace` passed at `L831`)* | `UndefinedFunction` (`42883`) | `SELECT public.revoke_audit_public_key(...)` (`L841–844`) |
| `test_unicode_and_backslash_canonicalization` | `SELECT public.record_ar_allocation_reversal(...)` (`L990`) | `UndefinedFunction` (`42883`) | `res.scalar_one() > 0` (`L1007`) |
| `test_rollback_atomicity_after_partial_failure` | Step 1 `SELECT public.record_ar_allocation_reversal(...)` (`L1138`) | `UndefinedFunction` (`42883`) propagates cleanly (no catch-all!) | In-tx provisional checks (`L1154–1176`), `SELECT 1 / 0` (`L1181`), `DivisionByZero` (`22012`), 11-table post-rollback snapshot equality (`L1196`) |
| `test_audit_worker_execute_reversal_end_to_end` | `AuditWorkerService.execute_reversal` → `audit_worker_service.py:381` (`L1459`) | `UndefinedFunction` (`42883`) | `ar_allocation_reversals` row assertions (`L1471–1486`) & tampering halt (`L1489–1501`) |
| `test_audit_worker_job_queue_and_envelope_encryption` | `claim_and_process_job` (`L2052`) → `execute_reversal` → `L381` caught at `L782` | `AssertionError: assert 'PENDING' == 'COMPLETED'` (`L2061`) *(underlying DB error is `UndefinedFunction` on `record_ar_allocation_reversal`)* | `reversal_id > 0` (`L2063`) & DB `COMPLETED` verification (`L2066–2075`) |

### 2.2 Separated 19 (`backend/tests/test_wave11_audit_separated.py`) — `1 passed`, `18 failed`
Passing: `test_transition_checkpoint_20_round_concurrency` (`20/20` independent 5-worker barrier rounds).

| Test ID | First Failing Operation | Observed Error | Next Assertion That Cannot Yet Run |
|---|---|---|---|
| `test_ar_reversal_positive_kms_worker` | `SELECT public.record_ar_allocation_reversal(...)` | `UndefinedFunction` (`42883`) | DB row `(250000, biz_a_id)` |
| `test_ar_reversal_denies_app_role` | `SELECT public.record_ar_allocation_reversal(...)` as `ursbiz_app` | `UndefinedFunction` (`42883`) failed `"permission denied"` | — |
| `test_ar_reversal_denies_employee_actor` | `SELECT public.record_ar_allocation_reversal(...)` as `EMPLOYEE` | `UndefinedFunction` (`42883`) failed `"lacks authorization"` | — |
| `test_ar_reversal_denies_cross_tenant_fk` | `SELECT public.record_ar_allocation_reversal(...)` with `biz_b_id` | `UndefinedFunction` (`42883`) failed FK/not-found assert | — |
| `test_ar_reversal_denies_over_reversal` | `SELECT public.record_ar_allocation_reversal(...)` (`10500.00 > 10000.00`) | `UndefinedFunction` (`42883`) failed `"excess reversal"` | — |
| `test_ap_reversal_positive_kms_worker` | `SELECT public.record_ap_allocation_reversal(...)` | `UndefinedFunction` (`42883`) | DB row `(300000, biz_a_id)` |
| `test_ap_reversal_denies_app_role` | `SELECT public.record_ap_allocation_reversal(...)` as `ursbiz_app` | `UndefinedFunction` (`42883`) failed `"permission denied"` | — |
| `test_ap_reversal_denies_employee_actor` | `SELECT public.record_ap_allocation_reversal(...)` as `EMPLOYEE` | `UndefinedFunction` (`42883`) failed `"lacks authorization"` | — |
| `test_ap_reversal_denies_over_reversal` | `SELECT public.record_ap_allocation_reversal(...)` (`9000.00 > 8000.00`) | `UndefinedFunction` (`42883`) failed `"excess reversal"` | — |
| `test_ap_reversal_denies_nonce_replay` | First `SELECT public.record_ap_allocation_reversal(...)` | `UndefinedFunction` (`42883`) | Replay attempt & `"replay detected"` |
| `test_key_rotation_positive_kms_worker` | `SELECT public.rotate_audit_public_key(...)` | `UndefinedFunction` (`42883`) | `status == 'ACTIVE'` check |
| `test_key_rotation_denies_app_role` | `SELECT public.rotate_audit_public_key(...)` as `ursbiz_app` | `UndefinedFunction` (`42883`) failed `"permission denied"` | — |
| `test_key_rotation_denies_excess_grace_and_duplicate` | `SELECT public.rotate_audit_public_key(..., 90000)` | Explicit guard rejected `UndefinedFunction` (`42883`) | Duplicate `key_id` check |
| `test_key_revocation_positive_kms_worker` | `SELECT public.revoke_audit_public_key(...)` | `UndefinedFunction` (`42883`) | `status == 'REVOKED'` & `revoked_at IS NOT NULL` |
| `test_key_revocation_denies_app_role` | `SELECT public.revoke_audit_public_key(...)` as `ursbiz_app` | `UndefinedFunction` (`42883`) failed `"permission denied"` | — |
| `test_key_revocation_denies_unknown_and_blank_reason` | `SELECT public.revoke_audit_public_key('missing_key_...', ...)` | Explicit guard rejected `UndefinedFunction` (`42883`) | Blank reason check |
| `test_worker_queue_final_state_reversals[AR_REVERSAL-ar_alloc_id]` | `claim_and_process_job` → `execute_reversal` → `L381` caught at `L782` | `status='PENDING'`, `error='...UndefinedFunction... record_ar_allocation_reversal...'` | `db_row[0] == 'COMPLETED'` & `reversal_id > 0` |
| `test_worker_queue_final_state_reversals[AP_REVERSAL-ap_alloc_id]` | `claim_and_process_job` → `execute_reversal` → `L381` caught at `L782` | `status='PENDING'`, `error='...UndefinedFunction... record_ap_allocation_reversal...'` | `db_row[0] == 'COMPLETED'` & `reversal_id > 0` |

### 2.3 Root-Cause Trace of Queue `PENDING` Status
1. `AuditWorkerService.enqueue_job` (`audit_worker_service.py:608–672`) inserts into `public.audit_worker_jobs` as `ursbiz_app` with `status='PENDING'`, `attempts=0`, `max_attempts=3`.
2. `AuditWorkerService.claim_and_process_job` (`L675–728`) claims under `FOR UPDATE SKIP LOCKED`, increments `attempts=1`, sets `status='CLAIMED'`, `lease_owner`, `lease_expires_at = NOW() + 30s`, and **commits the claim transaction**.
3. `L731–752` decrypts `encrypted_auth_context`, reads `idempotency_key` into an **unused local variable (`L710`)**, and invokes `cls.execute_reversal(...)` (`L741`).
4. `execute_reversal` (`L344`) computes `nonce = (request_nonce or uuid.uuid4().hex).strip().lower()` — **if `payload` has no `"nonce"`, every retry produces a new random nonce**.
5. `L381` executes `SELECT public.record_ar_allocation_reversal(...)` (or `record_ap_allocation_reversal(...)`) as `ursbiz_kms_worker`, raising `psycopg2.errors.UndefinedFunction` (`42883`).
6. `L782–796` catches broad `except Exception as e:`, sees `attempts (1) < max_attempts (3)`, writes `status = 'PENDING'` and `error_message = str(e)` (**without** `lease_owner` fencing!), and returns `{'status': 'PENDING', 'error': '...UndefinedFunction...'}`.
   - Therefore, `'PENDING'` alone is **not** proof of which routine failed — `error_message` on `audit_worker_jobs` (captured in `test_wave11_audit_separated.py` and `test_wave11_retry_and_lifecycle.py`) proves the exact missing routine (`record_ar_allocation_reversal` vs `record_ap_allocation_reversal`).

---

## 3. End-to-End Trace: AR Customer Reversal, AP Supplier Reversal & Boundary Comparison

### 3.1 Trace Matrix (`INR 10,000` AR Receipt / `INR 2,500` Correction; `INR 8,000` AP Payment / `INR 3,000` Correction)

| Stage | Customer Reversal (AR) — `AuditWorkerService` | Supplier Reversal (AP) — `AuditWorkerService` | Existing Cash-Review UI (`POST /api/v1/finance/receipts/reverse`) |
|---|---|---|---|
| **Entry & Role** | `enqueue_job` (`ursbiz_app`) → `claim_and_process_job` (`ursbiz_kms_worker`) | Same (`job_type='AP_REVERSAL'`) | HTTP `POST /api/v1/finance/receipts/reverse` (`Permission.DATA_WRITE`, app role) |
| **Partial Reversal?** | Intended YES (`₹2,500` of `₹10,000`) | Intended YES (`₹3,000` of `₹8,000`) | **NO** — full allocation only (`rev_p = to_paise(alloc.allocated_amount)`, `weekly_cash_review.py:715`) |
| **Idempotency / Nonce** | `audit_worker_jobs.idempotency_key` (`UNIQUE`), **unused on retry**; random UUID nonce if `payload["nonce"]` absent (`L344`) | Same | Checks `alloc.status == "REVERSED"` (`L700`); passes optional `Idempotency-Key` header into `ReceiptAllocationEvent` |
| **Authoritative Balance Record** | `ar_invoices` (`amount_paid`, `outstanding_balance`, `status`), `customer_payments` (`unallocated_balance`), `ar_payment_allocations` (`allocated_amount`, `status`) — **NOT updated** by `execute_reversal` or test assertions | `vendor_bills` (`amount_paid`, `outstanding_balance`, `status`), `vendor_payments` (`unallocated_balance`), `vendor_payment_allocations` (`allocated_amount`, `status`) — **NOT updated** by `execute_reversal` | **Directly updates** `ar_payment_allocations.status='REVERSED'`, `ar_invoices.amount_paid/outstanding_balance/status`, `customer_payments.unallocated_balance`, `invoice_review_states.version/review_state` |
| **Audit Record** | Target: `ar_allocation_reversals`, `audit_reversal_nonces`, `business_audit_chains` (**BLOCKED** — SP missing) | Target: `vendor_allocation_reversals`, `audit_reversal_nonces`, `business_audit_chains` (**BLOCKED** — SP missing) | `receipt_allocation_events` (`event_type='REVERSED'`), `follow_up_outcome_events` (`event_type='REVERSAL'`) — **zero** rows in `ar_allocation_reversals` or `business_audit_chains` |
| **Report Source** | `CashReviewService.compute_handover_report` (`weekly_cash_review.py:1591`) reads `ReceiptAllocationEvent` **only** — does **NOT** read `ar_allocation_reversals`! | No handover/AP report reads `vendor_allocation_reversals` | Reflected immediately in `compute_handover_report` via `ReceiptAllocationEvent` |
| **Job Completion** | `audit_worker_jobs.status='COMPLETED'` (**BLOCKED** at `'PENDING'`; `L771` lacks lease-owner fencing) | Same | Synchronous HTTP commit (`self.db.commit()` at `L774`) |

### 3.2 Do They Share a Boundary? How Double-Application Is Avoided?
- **No shared boundary exists today.** `CashReviewService.reverse_allocation` and `AuditWorkerService.execute_reversal` write disjoint audit tables, use different DB roles, have no shared idempotency key table, and `CashReviewService` does not consult `ar_allocation_reversals`.
- **Current double-application risk if both paths were active:** Reversing an AR allocation of `₹10,000` via `POST /api/v1/finance/receipts/reverse` sets `ar_payment_allocations.status='REVERSED'` and restores `ar_invoices.outstanding_balance=10000.00`, `customer_payments.unallocated_balance=10000.00`, while `ar_allocation_reversals` stays at `0`. A subsequent `AuditWorkerService` reversal against the same `allocation_id` (if SP checks only `SUM(ar_allocation_reversals)`) would see `0` prior reversals and apply the reversal a **second** time!
- **Required safeguard (requires D1 decision before DDL):** Both paths must converge on **one** authoritative reversal ledger (or require a shared `source_event_id` uniqueness key and check `alloc.status != 'REVERSED'` + `SUM(reversed_amount_paise)` under `FOR UPDATE` inside the same transaction boundary).
- **Live DB verification:** `test_real_pg_cash_review_reverse_is_separate_from_audit_chain_ledger` in [test_wave11_retry_and_lifecycle.py](file:///D:/UrsBIZ2-dev/backend/tests/test_wave11_retry_and_lifecycle.py) reproduces the disjoint boundary on real PostgreSQL 18; AR `₹2,500` and AP `₹3,000` worker tests remain openly **BLOCKED / FAILED** with exact `UndefinedFunction` errors and zero temporary routines.
