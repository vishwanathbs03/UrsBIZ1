# Wave 1.1 Diagnostic Review Note — D2 (Owner Identity) & D7 (Replacement Worker)

> **Status:** Diagnostic findings ONLY (test-only, disposable PostgreSQL 18, zero permissions/migrations/grants/queue logic changed). `D1`–`D8` remain **PENDING** maintainer review. Do NOT equate `Administrator` with `FINANCE_ADMIN`.

Source test file (strictly separate from original 39, separated 19, retry/lifecycle 12, and runner 5):
- `backend/tests/test_wave11_d2_d7_diagnostics.py` (Prompt E updated run on disposable PG18: **`2 passed, 5 failed`**, `25 warnings`, `9.50s`, exit `1`, zero fixture errors — expanded from Prompt D's `5` tests by adding `Manager`/`Analyst`/`Viewer`/unrelated-business D2 comparison and isolated `AP_REVERSAL` D7 probe).

---

## 1. D2 — Primary Owner Identity vs Worker Check, All App Roles & Reversal Actor FKs

**Tests:**
- `TestD2OwnerIdentityDiagnostics::test_d2_normal_business_creation_owner_vs_worker_and_fks` (**PASS** — observed facts asserted; zero permissions altered).
- `TestD2OwnerIdentityDiagnostics::test_d2_remaining_app_roles_and_unrelated_business_comparison` (**PASS** — Prompt E addition; observed facts asserted; zero permissions altered).

**Setup:** Created synthetic users (`owner`, `admin_user`, `revoked_user`, plus `mgr`, `analyst`, `viewer`, `other_owner`) and businesses via the normal local application path `BusinessService.create_minimal(...)` **before** inserting any artificial `business_members` row for the primary owner.

| Check | Actual Observed Result | Conflict / Finding |
| --- | --- | --- |
| `businesses.owner_id` after normal setup | `1` (set) | Primary owner is stored on `businesses.owner_id`. |
| `business_members` rows after normal setup | **`0` rows** (`[]`) | Normal business creation does **not** insert an explicit `OWNER` membership row. |
| `RBACService.get_user_business_role(db, owner_id, biz)` | `BusinessRole.OWNER` (`"Owner"`) | App RBAC resolves ownership implicitly via `businesses.owner_id == user_id` (`rbac_service.py:168-169`). |
| `AuditWorkerService.verify_actor_and_bind(owner_tok, biz_id, kms)` | **`SecurityViolation: "User 1 is not a member of business 1"`** | **Conflict:** Worker checks `public.business_members` only (`audit_worker_service.py:283-295`). Earlier audit fixtures masked this by manually inserting explicit `('OWNER', 'ACTIVE')` rows. |
| `BusinessRole` enum values (`collaboration.py`) | `["Owner", "Administrator", "Manager", "Analyst", "Viewer"]` | Title-case enum values vs uppercase tuple `("OWNER", "FINANCE_ADMIN", "SYSTEM_SERVICE")` in `audit_worker_service.py:215`. |
| Invited `Administrator` (`role="Administrator"`, `status="ACTIVE"`) | RBAC: `"Administrator"`; Worker: **`SecurityViolation: "User 2 has role Administrator for business 1; requires one of ('OWNER', 'FINANCE_ADMIN', 'SYSTEM_SERVICE')"`** | **Conflict:** Exact-case string mismatch AND `Administrator` is NOT equivalent to `FINANCE_ADMIN` (separate decision required in D2). |
| Revoked member (`role="OWNER"`, `status="REVOKED"`) | RBAC: `None`; Worker: **`SecurityViolation: "User 3 membership in business 1 is REVOKED (requires ACTIVE)"`** | Consistent denial on both paths. |
| `Manager` (`role="Manager"`, `status="ACTIVE"`) *(Prompt E)* | RBAC: `"Manager"`, `FINANCIAL_APPROVE = true`; Worker: **`SecurityViolation: "User 5 has role Manager for business 2; requires one of ('OWNER', 'FINANCE_ADMIN', 'SYSTEM_SERVICE')"`** | **App vs worker mismatch:** RBAC grants `FINANCIAL_APPROVE` to `Manager`, worker rejects. |
| `Analyst` (`role="Analyst"`, `status="ACTIVE"`) *(Prompt E)* | RBAC: `"Analyst"`, `FINANCIAL_APPROVE = false`; Worker: **`SecurityViolation: "User 6 has role Analyst for business 2; requires one of ('OWNER', 'FINANCE_ADMIN', 'SYSTEM_SERVICE')"`** | Consistent denial on both paths. |
| `Viewer` (`role="Viewer"`, `status="ACTIVE"`) *(Prompt E)* | RBAC: `"Viewer"`, `FINANCIAL_APPROVE = false`; Worker: **`SecurityViolation: "User 7 has role Viewer for business 2; requires one of ('OWNER', 'FINANCE_ADMIN', 'SYSTEM_SERVICE')"`** | Consistent denial on both paths. |
| `UnrelatedBusinessOwner` (owner of Biz B checking Biz A) *(Prompt E)* | RBAC: `None`, `FINANCIAL_APPROVE = false`; Worker: **`SecurityViolation: "User 8 is not a member of business 2"`** | Consistent cross-tenant denial on both paths. |
| `fk_reversal_actor_tenant` (`ar_allocation_reversals`) | `FOREIGN KEY (business_id, actor_user_id) REFERENCES business_members(business_id, user_id) ON DELETE RESTRICT` | **Conflict:** Fails for any implicit primary owner lacking a `business_members` row. |
| `fk_ap_reversal_actor_tenant` (`vendor_allocation_reversals`) | `FOREIGN KEY (business_id, actor_user_id) REFERENCES business_members(business_id, user_id) ON DELETE RESTRICT` | **Conflict:** Fails for any implicit primary owner lacking a `business_members` row. |

**Required decision (stays PENDING):** Before installing Wave 1.1 routines, maintainers must explicitly decide whether normal business creation/backfill inserts an explicit `business_members` row for `businesses.owner_id`, how `BusinessRole` values map to audit-worker roles (without equating `Administrator` with `FINANCE_ADMIN`), and whether `fk_reversal_actor_tenant` / `fk_ap_reversal_actor_tenant` remain scoped to `business_members`.

---

## 2. D7 — Replacement Worker Completion Path & Missing-Procedure Stop Point

### Classification of Existing vs New Tests
- **Existing copied-SQL reproduction (NOT real worker call):** `test_real_pg_stale_worker_ack_must_not_overwrite_replacement_claim` in `backend/tests/test_wave11_retry_and_lifecycle.py:381-405` executes a **copied copy** of the `UPDATE public.audit_worker_jobs` statement rather than calling `AuditWorkerService.claim_and_process_job`.
- **New real worker-path diagnostic tests (`test_wave11_d2_d7_diagnostics.py`):** Invoke the **actual** `AuditWorkerService.claim_and_process_job` method on disposable PostgreSQL 18. A thread barrier patches `execute_transition_checkpoint` solely to pause Worker 1 after claiming so replacement Worker 2 genuinely claims the expired lease through `claim_and_process_job` and commits the real PostgreSQL `record_transition_checkpoint` procedure.

### Observed Results (Real PG18, Zero Queue Code Changed)

| Diagnostic Test | Type | Observed Result |
| --- | --- | --- |
| `test_d7_real_claim_and_process_job_late_success_overwrites_replacement_claim` | **Actual PG + real worker path** | **FAILED (DEFECT CONFIRMED):** Replacement Worker 2 committed checkpoint `id=1` (`status='COMPLETED'`, `lease_owner='worker-2'`, `attempts=2`, `result={'status':'COMMITTED', ...}`). Stale Worker 1 then ran `audit_worker_service.py:769-778` and **overwrote `result_json`** with `{'status':'STALE_W1_RETURN','writer':'stale-worker-1'}` while `lease_owner='worker-2'` and `attempts=2` stayed intact (corrupt mixed row). |
| `test_d7_real_claim_and_process_job_late_failure_overwrites_replacement_claim` | **Actual PG + real worker path** | **FAILED (DEFECT CONFIRMED):** Replacement Worker 2 finished `status='COMPLETED'`, `error_message=None`. Stale Worker 1 raised and ran `audit_worker_service.py:787-796`, **reverting `status` from `COMPLETED` to `PENDING`** and writing `error_message='stale-worker-1 late failure'` onto Worker 2's row. |
| `test_d7_real_claim_and_process_job_reused_worker_name_overwrites_replacement_claim` | **Actual PG + real worker path** | **FAILED (DEFECT CONFIRMED):** Attempt-1 stale worker (`lease_owner='worker-1'`, `attempts=1`) failed late after attempt-2 replacement **reusing the exact same `lease_owner='worker-1'`** (`attempts=2`) committed `COMPLETED`. Status reverted to `PENDING` with `error_message='stale-worker-attempt-1-same-name'`. Proves `lease_owner` string alone is NOT a fencing token; `attempts` / fencing generation must be checked. |
| `test_d7_ar_ap_reversal_worker_path_blocked_by_missing_procedures` | **Actual PG + BLOCKED** | **FAILED (BLOCKED):** First claim of `AR_REVERSAL` reached `SELECT public.record_ar_allocation_reversal(...)` and failed with `psycopg2.errors.UndefinedFunction` (12 args). Worker returned `ar_job` to `PENDING`, so the second claim popped `ar_job` again instead of `ap_job`, hitting `UndefinedFunction` again with a **different random nonce** (Prompt E run: `a2d5b3f356f54d2ea71e8245bd14fa94` → `0d32a1925c5043699ecc327deedb07cc`; Prompt D run: `fea45b1f9af54477b7a23dc7114ce183` → `ffdf8aa1290d41c49d8556373006c1f6`). |
| `test_d7_ap_reversal_isolated_worker_path_blocked_by_missing_procedure` *(Prompt E)* | **Actual PG + BLOCKED** | **FAILED (BLOCKED):** Isolated `AP_REVERSAL` (`job_95b5fd01d6ed4abe9f49b267eaf297ed`, `₹3,000.00` / `300000` paise) popped cleanly by `worker-d7-ap-1` and `worker-d7-ap-2` without masking behind `AR_REVERSAL`. Both attempts reached `SELECT public.record_ap_allocation_reversal(...)` (12 args) and failed with `psycopg2.errors.UndefinedFunction`, reverting `status` to `PENDING` with **different random nonces** (`0fac8c4affc44d918879297a11661908` → `76fd9f991b4e4bbca7c62cdb351d8700`). |

> **Important distinction:** A changed random nonce across retry attempts does **not** by itself establish duplicate financial posting. Because `record_ar_allocation_reversal` and `record_ap_allocation_reversal` are missing from PostgreSQL, financial double-posting on retry cannot be exercised end-to-end until reviewed procedures are installed.

### Separation of Evidence
- **Actual DB + real worker path:** The 3 `TRANSITION_CHECKPOINT` stale-worker tests above, the `AR_REVERSAL` `UndefinedFunction` stop point, and the isolated `AP_REVERSAL` `UndefinedFunction` stop point.
- **Actual DB, copied SQL reproduction:** `test_real_pg_stale_worker_ack_must_not_overwrite_replacement_claim` (`test_wave11_retry_and_lifecycle.py`).
- **Simulated (in-memory only):** The 8 simulated tests in `TestSimulatedWorkerRetryContract` (`test_wave11_retry_and_lifecycle.py`).
- **Blocked (missing routines):** Full AR/AP reversal execution, duplicate-posting verification, and balance/audit-chain confirmation via worker queue.
