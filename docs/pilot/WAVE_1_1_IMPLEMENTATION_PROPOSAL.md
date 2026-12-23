# Wave 1.1 Cryptographic Audit Procedures — Implementation Proposal & Maintainer Decision Sheet (Draft)

**Status:** `PROPOSAL ONLY — NO PRIVILEGED DDL INSTALLED`  
**Prepared:** 2026-12-19 (Prompt B, Step 4)  
**Scope:** Design-level proposal derived from `docs/pilot/WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md`, `backend/migrations/versions/20261115_0003`, `20261116_0001`, `20261116_0003`, `20261219_0002`, `backend/app/services/audit_signing_service.py`, `backend/app/services/audit_worker_service.py`, `backend/app/services/rbac_service.py`, and `backend/tests/test_financial_audit_security.py`.  
**Governance:** Pilot access remains closed. No unreviewed `SECURITY DEFINER` routines were authored or installed. No required controls were retired.

---

## 1. Classification Key

- **SOURCE-PROVEN**: Explicitly established by existing committed code, migrations, constraints, or tests.
- **PROPOSED**: Recommended target behavior where source is silent, incomplete, or ambiguous; requires maintainer sign-off before authoring a forward migration.
- **DECISION REQUIRED**: Policy/architecture choice with competing valid options that only a maintainer/owner/security reviewer can approve.

---

## 2. Authoritative Design Answers

### 2.1 Which Record Is Authoritative for Balance Changes?

- **SOURCE-PROVEN:**
  - Operational subledger tables (`ar_payment_allocations`, `ar_invoices`, `customer_payments`, `vendor_payment_allocations`, `vendor_bills`, `vendor_payments`) exist separately from cryptographic audit tables (`ar_allocation_reversals`, `vendor_allocation_reversals`, `audit_reversal_nonces`, `business_audit_chains`).
  - `test_financial_audit_security.py` asserts inserts into `ar_allocation_reversals` / `vendor_allocation_reversals`, `audit_reversal_nonces`, and `business_audit_chains`, and checks `SUM(reversed_amount)` against original `allocated_amount` under `FOR UPDATE`; it **never** asserts operational balance mutations inside the SP.
  - Meanwhile, the cash review UI (`CashReviewService.reverse_allocation`) is AR-only, full-allocation-only, updates `ar_invoices`/`customer_payments`/`ar_payment_allocations`, and writes `receipt_allocation_events` under `ursbiz_app` — it does **not** touch `ar_allocation_reversals` or `business_audit_chains`.
- **PROPOSED (Recommended Option A — Separate Audit Event Ledger + Single Atomic Coordinator, or Outbox):**
  - Keep **the immutable allocation & reversal event ledger** (`ar_payment_allocations` + `ar_allocation_reversals` / `vendor_payment_allocations` + `vendor_allocation_reversals`) as the **authoritative source of truth for reversal amounts and audit balance**, with cached operational balances (`ar_invoices.outstanding_balance`, `customer_payments.unallocated_balance`, `vendor_bills.outstanding_balance`, `vendor_payments.unallocated_balance`) derived deterministically from committed ledger events.
  - Inside `record_ar_allocation_reversal` / `record_ap_allocation_reversal`: lock the parent allocation row `FOR UPDATE`, compute `already_reversed = COALESCE(SUM(amount_paise), 0)` from the authoritative reversal table, enforce `already_reversed + p_amount_paise <= allocated_amount_paise` (integer paise exact arithmetic), append the reversal row, record the nonce, and advance `business_audit_chains`.
  - Do **NOT** let `record_*_allocation_reversal` silently mutate UI cash-review tables without explicit maintainer approval; instead, trigger operational balance projection in the same **application/outbox transaction boundary** (or explicitly grant least-privilege column updates ONLY if maintainers choose DB-coupled projection).
- **DECISION REQUIRED (D1):** Audit-only SP + reconciled projection worker (recommended) vs. SP directly updating `ar_invoices`/`customer_payments`/`vendor_bills`/`vendor_payments` inside the same `SECURITY DEFINER` transaction.

### 2.2 How Duplicate Requests and Partial Failures Affect Balances?

- **SOURCE-PROVEN:**
  - `audit_reversal_nonces(nonce PK, business_id, used_at, expires_at)` enforces unique nonce replay rejection (`replay detected`).
  - `audit_worker_jobs(idempotency_key UNIQUE)` guarantees a single enqueued job per idempotency key.
  - `record_transition_checkpoint` (`20261116_0003`) uses `ON CONFLICT (business_id) DO NOTHING` + `SELECT ... FOR UPDATE` on `business_audit_chains` and raises `IDEMPOTENCY CONFLICT` when the same `transition_id` carries a different digest.
  - `audit_worker_service.py:782` catches exceptions, increments `attempts`, returns job to `PENDING` until `attempts >= max_attempts` (`3`), then marks `FAILED`.
- **PROPOSED:**
  - **Duplicate request (same `idempotency_key`):** Return the original job/result (`0` additional balance change).
  - **Nonce replay (same `nonce`):** Reject inside the DB transaction with deterministic error matching `replay detected`; **zero** rows inserted in reversal/chain tables and **zero** balance change.
  - **Partial failure (error after provisional insert, before commit):** Single PostgreSQL transaction rolls back **all** writes (`ar_allocation_reversals` / `vendor_allocation_reversals`, `audit_reversal_nonces`, `business_audit_chains`, and any paired balance projection). Zero orphan nonces, zero chain drift, zero partial balance change.
  - **Worker queue terminal failure:** Non-retryable errors (`replay detected`, `Excess Reversal`, `lacks authorization`, `INVALID_KEY_STATUS`, `UndefinedFunction`? — see D7!) must **not** burn 3 silent retries returning `PENDING`; mark `FAILED` immediately with redacted `error_message` (keeping retry strictly for transient DB deadlocks / connection resets).
  - **Nonce retention:** Never purge nonces younger than the signed-timestamp skew window (recommend retaining nonces permanently or minimum 90 days + rejecting timestamps older than `±120s` from `NOW()`).

### 2.3 Which Actors May Approve a Reversal (and Role Mapping)?

- **SOURCE-PROVEN:**
  - `test_financial_audit_security.py` expects `OWNER` and `FINANCE_ADMIN` (`ACTIVE` status in `business_members`) to execute reversals, and `EMPLOYEE` to be rejected (`lacks authorization to reverse allocations` / `Requires OWNER or FINANCE_ADMIN role`).
  - `AuditWorkerService.verify_actor_and_bind:215` permits `("OWNER", "FINANCE_ADMIN", "SYSTEM_SERVICE")`.
  - Application RBAC (`rbac_service.py`) defines 5 roles: `OWNER`, `ADMINISTRATOR`, `MANAGER`, `ANALYST`, `VIEWER` — with `Permission.FINANCIAL_APPROVE` held by `OWNER`, `ADMINISTRATOR`, `MANAGER` (NOT `ANALYST` or `VIEWER`).
- **PROPOSED:**
  - Reconcile explicitly via a canonical role mapping table reviewed by maintainers:
    - Map DB-authorized reversal actors to `OWNER` and `FINANCE_ADMIN` (with `ADMINISTRATOR` mapped ONLY by explicit decision — do **not** implicitly map `MANAGER` or `SYSTEM_SERVICE` to unreviewed financial reversals!).
    - Keep `ANALYST`, `VIEWER`, and `EMPLOYEE` strictly denied.
    - Require `business_members.status = 'ACTIVE'` checked **inside** the locked transaction (preventing stale revoked tokens from reversing).
  - **Maker-checker / dual control:** Recommended for reversals above a configurable threshold (e.g., `> ₹10,000` or full reversals) — one user requests (`FINANCIAL_REQUEST`), a different `OWNER`/`FINANCE_ADMIN` approves (`FINANCIAL_APPROVE`), and the worker verifies both distinct IDs before signing. For small/pilot single-owner MSMEs, allow single-owner self-approval only when explicitly flagged `single_owner_mode` and recorded in the audit entry.

### 2.4 How Key Lifecycle Operations Are Authorised and Recorded?

- **SOURCE-PROVEN:**
  - `audit_signing_public_keys` is a **global** table (no `business_id`), with `chk_pubkey_status` (`ACTIVE`, `RETIRING`, `EXPIRED`, `REVOKED`), `chk_pubkey_retirement_grace` (`RETIRING` requires `retires_at > retirement_started_at` AND `retires_at <= retirement_started_at + INTERVAL '24 hours'`), and `chk_pubkey_revoked_state` (`REVOKED` requires `revoked_at IS NOT NULL`).
  - `rotate_audit_public_key(p_key_id, p_public_key, 'ED25519', 3600)` and `revoke_audit_public_key(p_key_id, p_reason)` have **zero** application callers and **only** test callers (`test_financial_audit_security.py:838, 842`).
  - No immutable key-lifecycle audit event table exists in the schema yet.
- **PROPOSED:**
  - **Do NOT retire** either operation silently.
  - **Custody separation:** Move key rotation and revocation execution out of `ursbiz_kms_worker` (the runtime reversal signer) to a dedicated break-glass/operator role (`ursbiz_key_admin` — **NOT** `ursbiz_app`, **NOT** `ursbiz_kms_worker`), **OR** if maintainers require worker-invoked rotation/revocation for automation, bind it to signed operator approval tokens.
  - **Rotation semantics (`p_grace_seconds` = `3600`):**
    - Validate `p_algorithm = 'ED25519'`, `p_public_key` matches `^[0-9a-f]{64}$`, `p_grace_seconds BETWEEN 1 AND 86400`, reject duplicate `p_key_id` (conflict error, never silent overwrite).
    - Atomically transition existing `ACTIVE` key(s) to `RETIRING` (`retirement_started_at = NOW()`, `retires_at = NOW() + make_interval(secs => p_grace_seconds)`) and insert the new `ACTIVE` key.
  - **Revocation semantics:**
    - Require non-empty `p_reason` (min 5 chars), reject unknown `key_id`, reject revoking an `EXPIRED` key (or allow idempotent no-op for already-`REVOKED` with unchanged `revoked_at` — needs decision D5), guard against revoking the **last** `ACTIVE` key unless `p_emergency_override` is explicitly signed.
    - Immediately set `status = 'REVOKED'`, `revoked_at = NOW()`, `revocation_reason = p_reason`.
  - **Immutable audit log:** Add an append-only table `audit_key_lifecycle_events` (`id`, `key_id`, `action` [`ROTATED`/`RETIRING`/`REVOKED`/`EXPIRED`], `previous_status`, `new_status`, `actor_ref`, `approval_ref`, `reason`, `occurred_at`, `event_digest_sha256`) protected by a `BEFORE UPDATE OR DELETE` trigger blocking mutation.

### 2.5 Digest Formula, Triggers, Ownership & SQL Signature Verification

- **SOURCE-PROVEN:**
  - `extensions.digest(convert_to(..., 'UTF8'), 'sha256')` is already installed in `extensions` schema and used by `record_transition_checkpoint` (`20261116_0003:201, 232`).
  - `record_transition_checkpoint` locks `SET search_path = pg_catalog, extensions, public` (note: **no** `pg_temp` before `public`, and `pg_catalog` first — completely defeating `pg_temp.business_members` decoys!).
  - `ar_allocation_reversals` and `vendor_allocation_reversals` currently have **no** `BEFORE UPDATE OR DELETE` immutability triggers.
  - `ursbiz_audit_admin` lacks ownership/grants on `ar_allocation_reversals`, `vendor_allocation_reversals`, `audit_reversal_nonces`, `ar_payment_allocations`, `vendor_payment_allocations`, and `business_members`.
- **PROPOSED:**
  - `audit_digest_sha256`: length-prefixed UTF-8 SHA-256 over `("URSBIZ_REV_V2", business_id, allocation_type, allocation_id, amount_paise, currency, actor_user_id, nonce, key_id, algorithm, normalized_reason, utc_iso_ts, previous_digest_sha256)` — computed identically via `extensions.digest(convert_to(..., 'UTF8'), 'sha256')`, completely safe for Kannada, quotes, and backslashes.
  - `chain_head_digest`: `SHA256(previous_chain_head_digest || audit_digest_sha256)` (matching `record_transition_checkpoint` line 232!).
  - `BEFORE UPDATE OR DELETE` immutability triggers on `ar_allocation_reversals`, `vendor_allocation_reversals`, and `audit_key_lifecycle_events`.
  - Least-privilege `ursbiz_audit_admin` grants (only required tables/columns; `REVOKE ALL ON FUNCTION ... FROM PUBLIC, ursbiz_app;`).
  - Signature verification: Keep cryptographic Ed25519 verification in the isolated `ursbiz_kms_worker` (PostgreSQL lacks native Ed25519 verification without untrusted extensions like `plpython3u`), AND validate inside SQL that `signing_key_id` exists in `audit_signing_public_keys`, `status IN ('ACTIVE', 'RETIRING')`, and if `RETIRING`, `retires_at > NOW()`, plus `length(signature_hex) = 128` hex regex and `amount_paise = (reversed_amount * 100)::BIGINT`.

---

## 3. Concise Maintainer Decision Sheet

| ID | Unresolved Decision | Options | Recommended Option | Consequence If Chosen / Deferred | Evidence Needed to Close |
|---|---|---|---|---|---|
| **D1** | Authoritative balance update boundary | (a) Audit-only SP + reconciled projection; (b) SP mutates `ar_invoices`/`vendor_bills` directly | **(a) Audit-only SP + single transactional projection/outbox** | Preserves minimal `SECURITY DEFINER` blast radius & matches existing tests; deferred = reversal UI & audit ledger remain unlinked | Maintainer sign-off + integration test proving `allocated + unallocated == receipt` post-reversal |
| **D2** | Reversal RBAC role mapping (`OWNER`/`FINANCE_ADMIN`/`SYSTEM_SERVICE` vs app 5 roles) | (a) `OWNER` + `FINANCE_ADMIN` (+ explicit `ADMINISTRATOR` alias); (b) Include `MANAGER`/`SYSTEM_SERVICE` | **(a) `OWNER` + `FINANCE_ADMIN` only (human-attributed); explicit alias for `ADMINISTRATOR` if unified** | Prevents unreviewed automated/manager reversals; deferred = role mismatch causes denial or unintended privilege | Written RBAC matrix approval + positive/negative tests for each role |
| **D3** | Dual-control / maker-checker policy | (a) Single-owner allowed in pilot with explicit flag; (b) Mandatory two-person approval for all reversals; (c) Thresholded (e.g. `> ₹10,000`) | **(c) Thresholded maker-checker, with explicit `single_owner_mode` audit flag for 1-person MSMEs** | Balances real-world solo-shop usability with control strength; deferred = high-value single-actor reversals possible | Policy decision recorded in `Templates/Decision_Log.md` |
| **D4** | Key lifecycle caller authority (`rotate`/`revoke`) | (a) Keep in `ursbiz_kms_worker`; (b) Separate `ursbiz_key_admin` operator role; (c) Retire routines | **(b) Separate `ursbiz_key_admin` role (break-glass/operator) with signed approval** | Limits runtime worker compromise blast radius; note: requires updating Prompt B test expectations for caller identity | Security reviewer approval + separate positive/denial tests for rotate & revoke |
| **D5** | Rotation `3600`s & duplicate/already-revoked semantics | (a) `3600`s = grace for **prior** `ACTIVE` key; reject duplicate `key_id`; idempotent no-op for already-`REVOKED`; (b) `3600`s = TTL of new key | **(a) Grace for prior `ACTIVE` key, `1..86400`s, reject duplicate `key_id`, error on revoking `EXPIRED`/last `ACTIVE`** | Aligns with `chk_pubkey_retirement_grace` (`<= 24h`) and zero-downtime key rollover | Signed spec + edge-case tests (`0`, `86401`, duplicate, last active key) |
| **D6** | Missing `audit_digest_sha256` formula, nonce TTL & append-only triggers | (a) Length-prefixed UTF-8 SHA-256 + `±120s` skew + permanent nonce retention + immutability triggers; (b) 120s nonce purge | **(a) Length-prefixed UTF-8 SHA-256 + `±120s` timestamp skew + permanent nonce retention (or >= 90d) + `BEFORE UPDATE OR DELETE` triggers** | Prevents replay after TTL expiry & protects Unicode/backslash canonicalization and row immutability | Approved DDL spec + canonical vector test + trigger update/delete denial test |
| **D7** | Worker queue retry classification | (a) Retry all exceptions 3x (current); (b) Immediate `FAILED` for deterministic/non-retryable errors | **(b) Immediate `FAILED` on non-retryable errors (`replay`, `Excess Reversal`, `auth`, `INVALID_KEY`, `UndefinedFunction`); retry transient DB errors only** | Prevents silent `PENDING` loops masking permanent failures | Updated `audit_worker_service.py` + queue state test for AR & AP |
| **D8** | Ed25519 verification boundary & key-lifecycle audit table | (a) Worker-side Ed25519 + SQL key-status check + new `audit_key_lifecycle_events` table; (b) Custom C/PLPython PG extension | **(a) Worker-side Ed25519 + SQL key-status/expiry check + append-only `audit_key_lifecycle_events` table** | Zero untrusted PG extensions; full non-repudiation audit trail for key rotations/revocations | Forward migration review + independent signature verification test |

---

## 4. Independent Acceptance Criteria (Required Before Forward Migration Approval)

1. Maintainer records signed decisions for **D1–D8** in `Templates/Decision_Log.md`.
2. Forward Alembic migration (revising `20261219_0002`, **never** editing historical migrations) installs approved routines owned by `ursbiz_audit_admin` / `ursbiz_key_admin` with `SET search_path = pg_catalog, extensions, public`, `REVOKE ALL FROM PUBLIC, ursbiz_app`, least-privilege table grants, and `BEFORE UPDATE OR DELETE` immutability triggers.
3. Fresh blank PG18 install, upgrade from `20261219_0002` (and `20261116_0003`), repeat startup, `pg_ctl restart`, and `pg_dump -Fc` / `pg_restore` into a separate DB all match schema, counts, triggers, owners, ACLs, and balances.
4. **All 39 original tests** in `test_financial_audit_security.py` execute genuinely with zero vacuous catches (`test_rollback_atomicity_after_partial_failure` confirms Step 1 succeeds and produces provisional row before forcing `DivisionByZero` `22012`!).
5. **All new separated Prompt B cases** pass independently:
   - AR reversal positive & denial (app denied, employee denied, cross-tenant denied, over-reversal denied)
   - AP reversal positive & denial (app denied, employee denied, cross-tenant denied, over-reversal denied, AP replay denied)
   - Key rotation positive & denial (authorized caller vs app denied, grace `> 86400` rejected, duplicate `key_id` rejected)
   - Key revocation positive & denial (authorized caller vs app denied, unknown key rejected, blank reason rejected)
   - Worker queue final state verified for AR and AP (`COMPLETED` on success, `FAILED` on non-retryable failure).
6. 20/20 independent concurrent checkpoint barrier rounds still pass with 0 errors and exact chain continuity.
