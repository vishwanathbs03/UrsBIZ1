> **Historical packaging report**  
> This report describes the input archive. See [the current results](docs/pilot/STABILITY.md) for the subsequent update. The original 33 failures remain unverified as a group.

# UrsBiz Development Status Report (Latest Merged Source)

- **Generated:** 2026-12-20 (packaging pass; application docs dated 2026-12-19)
- **Source Working Copy:** `D:\work\UrsBiz-trust-review` (packaged read-only; unmodified)
- **Archive Name:** `UrsBiz_Latest_Merged_Source.zip`
- **Release Gate Posture:** **`R42 HOLD`** — Local synthetic review build only. **Do not deploy to production or upload real business/customer records yet.**
- **Reference Application Version:** `v1.0.0` (`VERSION`)
- **Packaging Scope Note:** No application code, tests, migrations, or original project directories were modified during packaging. No tests, deployments, Git pushes, or live AI/network calls were executed during packaging.

---

## 1. Implemented Features

### 1.1 Trust Centre Integration (`docs/pilot/TRUST_UPDATE.md`, 2026-12-19)

Integrated into **Dashboard → Weekly Cash Review → Open Cash Workspace → Trust Centre**, backed by `/api/v1/finance/trust` (`backend/app/api/v1/endpoints/cash_trust.py`, `backend/app/services/finance/cash_trust.py`, `backend/app/services/finance/cash_safeguards.py`, `backend/app/services/finance/cash_files.py`), frontend `frontend/features/dashboard/CashTrustCentre.tsx` & `frontend/services/cash-trust-service.ts`, and Alembic revision `20261219_0003`:

| Phase | Implemented Capability | Key Scope / Limits |
|---|---|---|
| **1. Cash Integrity** | Changed opening cash references are blocked at preview and rechecked under the business lock at confirmation; repeated identical openings return `NO_CHANGE`; reasoned opening amount correction requests with independent two-person decision (`APPROVED` / `DECLINED` / `WITHDRAWN`); period close/reopen (`through_date` or explicit JSON `null`, primary owner only); invoice buyer ID mappings (`cash_buyer_links`) preventing silent buyer ID overwrite or cross-buyer receipt splits; length/date/basis validations. | Two-person rule covers opening amount corrections only. Does not redesign all imports, customer credit, refunds, or the separate signed audit ledger. |
| **2. Review & Recovery** | Dashboard shows up to 30 most recent cash activities, opening changes, decisions, duplicate reference checks, and accounting differences; privacy/business export includes permitted decision metadata without private correction notes; local SQLite backup/restore verification script (`backend/scripts/cash_snapshot.py`). | Activity log is application-level. `cash_snapshot.py` copies the entire SQLite DB in plaintext and excludes uploaded files. Production recovery remains unverified. |
| **3. Cash Explanation** | Deterministic EN/KN assistant grounding via *"Explain the cash calculation"* / *"ನಗದು ಲೆಕ್ಕ ಹೇಗೆ?"* (`backend/app/services/ai/reasoning/weekly_cash_assistant.py`) using recorded base-week amounts and references; promises stay outside cash. | Deterministic only. Shifted/hypothetical periods without a complete calculation return insufficient evidence. Kannada copy needs fluent-reader review. |
| **4. Owner Review** | English and Kannada summaries flag missing/stale opening balances, accounting issues, first projected cash gap, or held invoices; expandable calculation view lists daily movements, included receipt references, and excluded promises. | Dates start at the latest recorded opening; 7-day projection covers listed bills only. No live bank feed, auto-reminders, or background notifications. |
| **5. Receipt Comparison** | Compare CSV or single value-only XLSX worksheet (`receipt_ref`, `received_date`, `amount_inr`; max 5 MB, 10,000 rows, 1–366 day range) against settled receipts by reference, amount, and date; export comparison results to CSV without posting entries. | Requires a normalized receipt list with matching reference IDs. Cannot verify full bank statements or reconcile vendor payments. |

#### Trust Centre API Contract (`/api/v1/finance/trust`)
- `GET /api/v1/finance/trust?business_id=<id>` — Overview (projection, checks, capabilities, review version, closed date, pending requests, permitted activity).
- `POST /api/v1/finance/trust/corrections` — Request opening amount correction (`business_id`, `version`, `reason`, `opening_id`, `previous_inr`, `amount_inr`).
- `POST /api/v1/finance/trust/corrections/{request_id}/decision` — Decide request (`APPROVED` / `DECLINED` / `WITHDRAWN`; requester alone may withdraw; approval/decline requires a different authorized user).
- `POST /api/v1/finance/trust/period` — Close through completed India calendar day or reopen with explicit `through_date: null` (primary owner only).
- `POST /api/v1/finance/trust/compare` — Multipart receipt comparison upload (`business_id`, `start`, `end`, `file`).
- Role enforcement (local pilot): `Owner`, `Administrator`, `Manager` may approve/decline opening corrections; `Analyst` may request; `Viewer` is denied write actions and review history. Every write enforces active business membership and optimistic `version`.

### 1.2 Weekly Cash Review & Pilot Hardening Features (Pre-Trust Merge, Retained)
- Browser-only **Example Cash Week** simulator (`ExampleCashWeek.tsx`) — no DB writes.
- Staged CSV and single-worksheet value-only XLSX imports across 5 cash import kinds (`OPENING_CASH`, `OPEN_BILLS`, `OBLIGATIONS`, `CLEARED_ALLOCATIONS`, `PROMISES`) with formula/error/duplicate-header/size rejection, control-total checking, and blank downloadable templates under `frontend/public/templates/cash/`.
- Multi-invoice **split receipt allocation** (2–20 distinct open bills, same identified buyer key, paise-exact total, atomic rollback, idempotent retry).
- **Dispute / contact-hold workflow** (`OPEN`, `DISPUTED`, `PAID_CLAIM_UNMATCHED`, `RECENTLY_CORRECTED`, `RESOLVED`) with optimistic version conflict handling; external buyer messaging remains disabled (`PILOT_EXTERNAL_SENDING_ENABLED = False`).
- **Operational allocation reversal** (`CashReviewService.reverse_allocation`) restoring invoice credit as unallocated receipt credit without issuing refunds or altering cleared cash.
- **What-If timing panel** (`WeeklyCashTimingPanel.tsx`) using calendar dates (Friday/Saturday checks).
- **PDF & CSV export improvements** (`report_export_service.py`): tables continue beyond 25 rows with repeating headers; Kannada rendering via ReportLab + `uharfbuzz` + embedded `NotoSansKannada-Regular.ttf`.
- **Audit worker claim fencing** (`audit_worker_service.py`, `audit_worker.py`): monotonic attempt bump under row lock, conditional `UPDATE ... RETURNING` checking `(id, job_id, status='CLAIMED', lease_owner, attempts)`, `STALE_CLAIM` handling without unconditional overwrite, exit code `2` on exhausted reconciliation notice, sanitized error categories, and stable fallback nonce matching existing test contract.
- **Offline HTTP test guard** (`backend/tests/conftest.py`, `test_offline_http_policy.py`) and local **Prometheus metrics & alert rules** (`backend/app/monitoring/metrics.py`, `deployment/prometheus/cash.rules.yml`).
- **Windows-safe local synthetic launcher** (`scripts/demo/local_cash.py`) spinning up FastAPI (`127.0.0.1:8001`), Next.js (`127.0.0.1:3000`), and a disposable SQLite database.

### 1.3 Core Business Intelligence & Platform Features (Retained)
- **Digital Twin & Scoring:** 8-dimension Business Health / Readiness Score (0–100), Business DNA archetype classifier, peer benchmarks, resilience/SWOT engines, goals, alerts, risks, opportunities, and dynamic executive command center.
- **Grounded AI Copilot (EN / KN / Kanglish):** 10-step pipeline (`question_understanding`, `tool_selector`, deterministic engines, `evidence_graph`, LLM synthesis via `openai_compatible` or local `ollama`, structured parsing, `NumericConsistencyChecker` / `ClaimValidator` / `ContradictionDetector`, bounded single-turn repair, `DeterministicFallbackProvider`, `trust_summary`, `visualization_planner`).
- **Curated Government Schemes Advisory:** Central/state MSME scheme catalog (`schemes.json`, `schemes_sprint16.py`, `SchemesView.tsx`) with verification badges and official authority links.
- **Roadmap, Action Board & Decision Workbench:** 12-month phased execution roadmap, prioritized smart recommendations, Decision Workbench with soft-delete/audit history, What-If scenario simulator.
- **Sales Intelligence, Subledgers & OCR:** Sales CSV/XLSX ingestion & customer insights, AR/AP subledger tables, OCR upload/review/apply flow, data confidence/provenance tracking.
- **Reports, RBAC, Collaboration & Connectors:** Executive diagnostic PDF/CSV/XLSX export centre with preview modal, multi-business RBAC (`Owner`, `Administrator`, `Manager`, `Analyst`, `Viewer`), approvals, privacy exports (`privacy.py`), connector vault/test harness, audit chain & transition checkpoint worker infrastructure.
- **Scale Snapshot of Included Codebase:**
  - `32` SQLAlchemy model modules (`backend/app/models/*.py`)
  - `52` API endpoint files (`backend/app/api/v1/endpoints/*.py`, incl. `__init__.py`)
  - `35` Alembic migrations (`backend/migrations/versions/*.py`)
  - `189` backend pytest modules (`backend/tests/test_*.py`)
  - `19` Playwright E2E spec files (`frontend/e2e/*.spec.ts`)
  - `556` Python source files parsed via `ast.parse` with `0` syntax errors (`backend/app`, `backend/migrations`, `backend/scripts`, `scripts/demo`)

---

## 2. Remaining Errors and Limitations

1. **Disconnected Financial Audit Boundary:** Operational cash reversal (`CashReviewService.reverse_allocation`) updates AR operational balances and `receipt_allocation_events` under the app role. The separate privileged signed ledger (`AuditWorkerService` / `ursbiz_kms_worker`) expects 4 missing PostgreSQL stored procedures (`record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key`, `revoke_audit_public_key`).
2. **33 Failing PostgreSQL Audit/Worker Tests:** Latest documented PG18 run of the 6 audit/worker test files exited `1` with `61 passed, 33 failed` (details in Section 3 and full list below). Many failures share the same root cause (missing procedures and unresolved owner/worker role contract).
3. **Owner Identity & Role Mapping Mismatch (`D2`):** `BusinessService.create_minimal(...)` inserts `0` `business_members` rows while `RBACService` treats `businesses.owner_id` implicitly as `"Owner"`. `AuditWorkerService` queries `business_members` only and checks hardcoded uppercase `("OWNER", "FINANCE_ADMIN", "SYSTEM_SERVICE")`, rejecting implicit owners, `Administrator`, `Manager`, `Analyst`, and `Viewer`.
4. **No Complete All-Green Full-Suite Offline Run:** The full repository pytest suite has not been rerun to completion after the Trust Centre merge. Two earlier broader runs were halted by automated review due to potential external AI endpoint egress risk.
5. **Unverified Windows & Physical Mobile Behaviour:** Trust Centre Playwright verification ran on Linux (Python 3.12, Node 24, PostgreSQL 18.6) with browser-emulated phone viewports. Native Windows end-to-end verification and physical mobile device checks remain outstanding.
6. **Kannada Text & PDF Verification Limits:** HarfBuzz shaping is wired for Kannada PDFs, but complex ligatures/copy-paste behaviour in target PDF viewers needs fluent-reader review (`R36`). One secondary PDF extractor repeated adjacent English text on a mixed-language line. Kannada assistant text also needs fluent-reader review.
7. **Buyer Identity Scope:** New invoices support optional case-sensitive `buyer_id` codes stored in `cash_buyer_links`. Legacy invoices without `buyer_id` still fall back to buyer name matching and require manual identity confirmation before splitting receipts.
8. **Wave 2 Register Discrepancy (`R58`):** In `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md`, the final summary list conflicts with the canonical table and introduction for `D-11` (canonical: partial) and `D-14` (canonical: resolved). Preserved read-only pending owner review.
9. **Deployment Config Template Gap:** `deployment/docker-compose.production.yml` (line 31) and `docker-compose.yml` (line 13) reference `./deployment/env/.env.production.example`, and `backend/.env.example` (lines 10–11) references `deployment/env/.env.production.example` and `.env.staging.example`. The `deployment/env/` directory is **not present** in this working copy.
10. **Local Dev Fallback DB URLs in Source:** `backend/app/workers/audit_worker.py:73` and several PostgreSQL test modules contain hardcoded disposable localhost fallback URLs (e.g., `postgresql://ursbiz_kms_worker:kms_worker_pass@localhost:5432/ursbiz_staging_disposable` and `postgresql://postgres:root@localhost:5432/...`). These are local dev/test defaults only (not production credentials) and were left untouched per packaging requirement 9 (no code edits). Replace via environment variables/secret manager in any shared or deployed environment.
11. **Operational & Monitoring Gaps:**
    - `backend/scripts/cash_snapshot.py` creates plaintext SQLite backups and excludes uploaded files.
    - Prometheus alert rules (`deployment/prometheus/cash.rules.yml`) parsed as YAML locally, but `promtool` validation, Alertmanager routing, cost-per-weekly-review telemetry, remote CI execution, and staging backup/restore drills are unverified.
    - No live bank feed, automatic payment reminders, WhatsApp/SMS sending, billing/entitlement code (`R47`), or point-in-time historical ledger reconstruction.
12. **Minor Test, UI & Deprecation Debt:**
    - `test_r16_r17_r18_analytics_workbench_period.py:132` expects `0.0` vs `None` (`repeat_rate_pct` honest-unknown fix) — reconcile expected contract.
    - Residual UI/copy polish tracked in `docs/pilot/REMAINING_DEVELOPMENT_BACKLOG.md` (e.g., `92% Match` pill on unverified `/schemes` cards in prior notes, `"CALCULATED BY URSBIZ 100/100"` badge on deterministic fallback, `Comparison Mode` underscore/wrap formatting in `ReportPreviewModal.tsx`, `Quality Score 33.3%` on deduped re-uploads, empty left chat rail until reload on first chat).
    - Known deprecation warnings: Next.js legacy `next lint` CLI warning (ahead of Next.js 16), `datetime.utcnow()` warnings (`jose/jwt.py`, `app/schemas/business.py:478`), and Starlette `BlockingPortal` / per-request cookie deprecation warnings.
    - Notice `docs/pilot/source.sha256` inside the repo reflects an **earlier** pre-merge candidate manifest (`1,328` lines); use `SOURCE_SHA256_MANIFEST.txt` at the archive root for this packaged snapshot.

---

## 3. Latest Test Results

> **Important:** Packaging did **not** re-run the test suite. All results below are transcribed verbatim from the repository's own verification reports inside `docs/pilot/`.

### 3.1 Trust Centre Integration Verification (`docs/pilot/TRUST_UPDATE.md`, 2026-12-19)
Environment: Linux, Python 3.12, Node 24, PostgreSQL 18.6, synthetic accounts only.

| Check | Result |
|---|---|
| Selected backend pytest suite (network sockets restricted; `test_cash_trust.py`, `test_r31_to_r39_ai_ux_ops.py`, `test_cash_extensions.py`, `test_r22_to_r30_cash_review_suite.py`, `test_r36_r37_acceptance.py`, `test_phase6_29_accessibility_localization.py`, `test_offline_http_policy.py`) | **47 passed** (existing dependency warnings remain) |
| TypeScript (`type-check`), ESLint (`lint`), Next.js production build (`build`), Python `pip check` | **Passed** (`29` static pages generated; legacy `next lint` deprecation notice) |
| Playwright Chromium — PostgreSQL cash journey (desktop & emulated phone, light & dark) | **Passed** |
| Playwright Chromium — temporary SQLite launcher (`desktop-light`) | **Passed** |
| PostgreSQL migration check (`20261219_0002` → `20261219_0003` → empty downgrade → re-upgrade) | **Passed** |
| Concurrent approval check (2 simultaneous approvals of 1 synthetic request) | **Passed** (1 stored decision; privileged disposable DB connection — re-verify with deployment role) |
| Full repository test suite | **Not rerun** |

### 3.2 Pre-Trust Candidate & Audit Worker Verification (`docs/pilot/UrsBiz_Change_Report.md`, `docs/pilot/worker-review/README.md`)

| Check | Result |
|---|---|
| Focused offline cash/permissions/reports/localization/offline-guard tests | **31 passed** |
| Deterministic assistant, local restore & 4 mocked provider/config cases (sockets disabled) | **9 passed** |
| Original 7 PG diagnostics (before vs after worker claim-fencing patch) | Before: 2 passed, 5 failed → After: **5 passed, 2 failed** (3 stale-worker regressions now pass; AR/AP reversals still fail) |
| Focused worker claim-fencing check on clean second disposable copy (`test_wave11_d2_d7_diagnostics.py` + `test_claim_fencing.py`) | **15 passed, 4 deselected** (exit `0`) |
| 6 PostgreSQL financial audit & worker test files | **61 passed, 33 failed** (exit `1`) — list below |
| Earlier Wave 1.1 PG18 check (`test_financial_audit_security.py`, 39 tests) | **28 honest pass, 1 vacuous pass** (`test_rollback_atomicity_after_partial_failure`), **10 fail**; `20/20` 5-worker concurrency rounds passed on `record_transition_checkpoint` |
| Earlier intermediate broad backend run (pre-Trust) | `2,069 passed, 38 failed, 8 skipped, 1 collection error` (4 HTTPX SOCKS proxy + 1 formatter runner passed on isolated rerun; 2 subsequent broader runs stopped due to egress guard concern) |

#### Local Synthetic Timing Baseline (from 4 PG browser journeys, `UrsBiz_Change_Report.md`)
| Operation | Calls | Median (ms) | p95 (ms) |
|---|---:|---:|---:|
| `imports/preview` | 8 | 64.2 | 90.5 |
| `weekly-review` | 88 | 92.0 | 182.6 |
| `receipts/split` | 4 | 122.9 | 229.4 |
| `invoices/review` | 8 | 64.0 | 85.1 |

#### Complete List of the 33 Failing PostgreSQL Audit/Worker Tests (`docs/pilot/worker-review/failures.txt`)
1. `tests/test_financial_audit_security.py::test_app_denial_of_reversal_procedure_and_direct_dml`
2. `tests/test_financial_audit_security.py::test_unauthorized_actor_rejection`
3. `tests/test_financial_audit_security.py::test_symmetrical_ar_and_ap_reversals`
4. `tests/test_financial_audit_security.py::test_concurrent_competing_reversal_race_condition_protection`
5. `tests/test_financial_audit_security.py::test_nonce_replay_protection`
6. `tests/test_financial_audit_security.py::test_hostile_search_path_resilience`
7. `tests/test_financial_audit_security.py::test_public_key_lifecycle_and_24h_grace`
8. `tests/test_financial_audit_security.py::test_unicode_and_backslash_canonicalization`
9. `tests/test_financial_audit_security.py::test_rollback_atomicity_after_partial_failure`
10. `tests/test_financial_audit_security.py::test_audit_worker_execute_reversal_end_to_end`
11. `tests/test_financial_audit_security.py::test_audit_worker_job_queue_and_envelope_encryption`
12. `tests/test_wave11_audit_separated.py::test_ar_reversal_positive_kms_worker`
13. `tests/test_wave11_audit_separated.py::test_ar_reversal_denies_app_role`
14. `tests/test_wave11_audit_separated.py::test_ar_reversal_denies_employee_actor`
15. `tests/test_wave11_audit_separated.py::test_ar_reversal_denies_cross_tenant_fk`
16. `tests/test_wave11_audit_separated.py::test_ar_reversal_denies_over_reversal`
17. `tests/test_wave11_audit_separated.py::test_ap_reversal_positive_kms_worker`
18. `tests/test_wave11_audit_separated.py::test_ap_reversal_denies_app_role`
19. `tests/test_wave11_audit_separated.py::test_ap_reversal_denies_employee_actor`
20. `tests/test_wave11_audit_separated.py::test_ap_reversal_denies_over_reversal`
21. `tests/test_wave11_audit_separated.py::test_ap_reversal_denies_nonce_replay`
22. `tests/test_wave11_audit_separated.py::test_key_rotation_positive_kms_worker`
23. `tests/test_wave11_audit_separated.py::test_key_rotation_denies_app_role`
24. `tests/test_wave11_audit_separated.py::test_key_rotation_denies_excess_grace_and_duplicate`
25. `tests/test_wave11_audit_separated.py::test_key_revocation_positive_kms_worker`
26. `tests/test_wave11_audit_separated.py::test_key_revocation_denies_app_role`
27. `tests/test_wave11_audit_separated.py::test_key_revocation_denies_unknown_and_blank_reason`
28. `tests/test_wave11_audit_separated.py::test_worker_queue_final_state_reversals[AR_REVERSAL-ar_alloc_id]`
29. `tests/test_wave11_audit_separated.py::test_worker_queue_final_state_reversals[AP_REVERSAL-ap_alloc_id]`
30. `tests/test_wave11_d2_d7_diagnostics.py::TestD7RealWorkerCompletionPathDiagnostics::test_d7_ar_ap_reversal_worker_path_blocked_by_missing_procedures`
31. `tests/test_wave11_d2_d7_diagnostics.py::TestD7RealWorkerCompletionPathDiagnostics::test_d7_ap_reversal_isolated_worker_path_blocked_by_missing_procedure`
32. `tests/test_wave11_retry_and_lifecycle.py::TestRealPostgresReversalBoundaryAndQueue::test_real_pg_ar_10000_receipt_2500_correction_traces_missing_nonce_and_blocked_sp`
33. `tests/test_wave11_retry_and_lifecycle.py::TestRealPostgresReversalBoundaryAndQueue::test_real_pg_ap_8000_payment_3000_correction_traces_missing_nonce_and_blocked_sp`

*(Note: `test-results/e2e/.last-run.json` on disk recorded `{"status":"passed","failedTests":[]}`; `test-results/` is excluded from this source archive as a generated test artifact.)*

### 3.3 Packaging Verification Performed (This Pass)
- Static Python AST syntax parse: `556 / 556` files under `backend/app`, `backend/migrations`, `backend/scripts`, and `scripts/demo` passed (`0` syntax errors).
- JSON syntax check: `frontend/package.json`, `frontend/package-lock.json`, `backend/app/data/knowledge_catalog.json`, `vercel.json` valid.
- CSV PII check: `0` non-example emails or 10-digit phone hits across all `.csv` files.
- Secret/token regex scan (JWT, AWS, PEM, GitHub, OpenAI, Google, Slack, Groq, HF): `0` hits.
- Archive CRC check (`testzip()`), full extraction test, exclusion audit, and SHA-256 verification against `SOURCE_SHA256_MANIFEST.txt` (verified at archive build time).

---

## 4. Dependency Vulnerability Details

- **No existing SCA / CVE vulnerability scan output is present** in `D:\work\UrsBiz-trust-review` or `D:\work\UrsBiz-Trust-Update-Kit` (no `pip-audit`, `npm audit`, `osv-scanner`, `safety`, `trivy`, `snyk`, or `dependabot` report exists).
- No online vulnerability scan was executed during this offline packaging pass.
- Prior repository security notes found:
  - `RELEASE_NOTES.md:108` (`## Security advisories`): `"None for this RC."` — applies to the historical v1.0.0 RC, **not** a current dependency CVE audit.
  - `docs/phase6/PRE_WAVE_3_VERIFICATION_GATE_REPORT.md` (lines 19, 93, 180): documents a patched application-level ReDoS vulnerability verified by a 5-test regression suite.
- **Recommended next step:** Run `pip-audit -r backend/requirements.txt` and `npm audit` (inside `frontend/`) before staging/production release. Key pinned runtime versions in this archive:
  - **Backend (`backend/requirements.txt`):** `fastapi==0.115.5`, `uvicorn[standard]==0.32.1`, `gunicorn==23.0.0`, `pydantic==2.10.3`, `pydantic-settings==2.6.1`, `SQLAlchemy==2.0.36`, `psycopg2-binary==2.9.11`, `alembic==1.14.0`, `httpx==0.28.1`, `passlib[bcrypt]==1.7.4`, `bcrypt==4.0.1`, `python-jose[cryptography]==3.3.0`, `python-multipart==0.0.20`, `cryptography==43.0.3`, `reportlab==4.4.10`, `uharfbuzz==0.55.0`, `Pillow==10.4.0`, `numpy==2.4.4`, `pandas==2.3.3`, `openpyxl==3.1.5`, `prometheus_client==0.21.1`.
  - **Backend Dev (`backend/requirements-dev.txt`):** `pytest==8.3.5`, `pytest-socket==0.7.0`, `socksio==1.0.0`.
  - **Frontend (`frontend/package.json`):** `next==15.5.20`, `react==19.2.7`, `react-dom==19.2.7`, `@tanstack/react-query==^5.59.0`, `zod==3.23.8`, `react-hook-form==7.53.2`, `@playwright/test==^1.62.1`, `typescript==5.6.3`, `eslint==9.14.0`, `tailwindcss==3.4.14` (overrides: `postcss==8.4.49`, `sharp==^0.33.5`).

---

## 5. Missing PostgreSQL Procedures

Per `docs/pilot/WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md`, **no reviewed or approved SQL DDL exists** in the repository or git history (0 `.sql` files exist). Legacy HMAC `record_allocation_reversal` was explicitly dropped in `20261116_0002`. Only `record_transition_checkpoint` (`SECURITY DEFINER`, owned by `ursbiz_audit_admin`) plus 4 immutability trigger functions exist at head.

| Procedure | Status / Impact | Callers Found | Key Unresolved Contract Items |
|---|---|---|---|
| `public.record_ar_allocation_reversal` | **MISSING** — first failing traceback (`UndefinedFunction`) for 8 direct + 1 indirect queue failure + 1 vacuously swallowed failure in `test_financial_audit_security.py` | `audit_worker_service.py:374`; `test_financial_audit_security.py` (11 sites); `test_wave11_*` | Exact 12-arg types (`INT` vs `BIGINT`, `TEXT` vs `VARCHAR`), `audit_digest_sha256` formula, whether SP updates operational subledger balances (`D1`), RBAC role mapping (`D2`), maker-checker rule (`D3`), nonce retention & append-only trigger (`D6`), worker retry/fencing (`D7`), SQL-side checks (`D8`), `ursbiz_audit_admin` ownership/grants. |
| `public.record_ap_allocation_reversal` | **MISSING** — masked behind AR failures (symmetrical AP path) | `audit_worker_service.py:376`; `test_financial_audit_security.py:495`; `test_wave11_*` | Same gaps as AR, plus absence of dedicated AP RBAC/over-reversal/concurrency/replay/Unicode tests. |
| `public.rotate_audit_public_key` | **MISSING** — direct failure at `test_financial_audit_security.py:838` | **0 app callers**; `test_financial_audit_security.py:838`; `test_wave11_audit_separated.py` | Return type, semantics of 4th arg `3600`, duplicate `key_id` handling, caller identity (`ursbiz_kms_worker` vs `ursbiz_key_admin`, `D4`), last-key & grace rules (`D5`), key-lifecycle audit table (`D8`), keep-vs-retire decision. |
| `public.revoke_audit_public_key` | **MISSING** — masked behind `rotate_audit_public_key` at `test_financial_audit_security.py:842` | **0 app callers**; `test_financial_audit_security.py:842`; `test_wave11_audit_separated.py` | Return type, missing actor/approval args, emergency override for revoking last `ACTIVE` key (`D5`), already-`REVOKED`/`EXPIRED` handling, caller role (`D4`), key-lifecycle audit table (`D8`), keep-vs-retire decision. |

**Why `CashReviewService.reverse_allocation` cannot substitute:** It is operational, AR-only, full-allocation only, and runs under the normal app role. It does not support partial reversals, AP vendor allocations, `audit_reversal_nonces`, `ar_allocation_reversals` / `vendor_allocation_reversals`, `business_audit_chains`, Ed25519 signatures, or the `ursbiz_kms_worker` / `SECURITY DEFINER` boundary.

**Role/Grant Gap:** On a clean install (`20261219_0002`), `ursbiz_audit_admin` lacks ownership/grants on `ar_allocation_reversals`, `vendor_allocation_reversals`, `audit_reversal_nonces`, `ar_payment_allocations`, `vendor_payment_allocations`, and `business_members` (holds only `SELECT` on `audit_signing_public_keys` and `SELECT/INSERT/UPDATE` on `business_audit_chains`).

---

## 6. All Eight Pending Maintainer Decisions (`D1`–`D8`)

Source: `docs/pilot/WAVE_1_1_DECISION_SHEET.md`. **Recorded Approvals: `0 / 8` — ALL PENDING (no approval inferred).**

| ID | Topic | Current Behaviour | Proposed Rule (NOT Approved) | Reviewer(s) | Status |
|---|---|---|---|---|---|
| **D1** | Balance ownership & single boundary (AR & AP) | `CashReviewService.reverse_allocation` mutates operational AR tables + `receipt_allocation_events` under app role; `AuditWorkerService` expects missing SPs writing reversal ledger only. | Keep immutable reversal ledger + single authoritative transaction/outbox projecting cached balances and `ReceiptAllocationEvent` from one `source_event_id`; disable dual writes. | Tech Lead + Finance Domain Owner | **PENDING** |
| **D2** | Human role mapping & primary owner storage | `BusinessService.create_minimal(...)` inserts `0` `business_members` rows; `RBACService` resolves `businesses.owner_id` implicitly to `"Owner"`; `audit_worker_service.py` checks `business_members` only with hardcoded uppercase `("OWNER", "FINANCE_ADMIN", "SYSTEM_SERVICE")`. | Backfill/insert explicit `('OWNER','ACTIVE')` row; canonicalize case-insensitive mapping; explicitly decide `Administrator` & `Manager` (do not equate `Administrator` with `FINANCE_ADMIN`); deny `Analyst`, `Viewer`, `REVOKED`, unrelated owners, `EMPLOYEE`, and unattributed `SYSTEM_SERVICE`. | Security Lead + Product Owner | **PENDING** |
| **D3** | Dual-control threshold & solo-owner exception | Single RS256 token executes reversal; no maker-checker threshold or `single_owner_mode` exists in worker/SQL tests. | Founder-chosen threshold (do **not** assume `₹10,000`) requiring `requester_user_id != approver_user_id` above threshold; explicit opt-in `single_owner_mode=true` stamped in audit row for solo shops. | Product Owner + Risk/Compliance Reviewer | **PENDING** |
| **D4** | Key lifecycle caller: worker vs operator role | Tests call `rotate_audit_public_key` & `revoke_audit_public_key` as `ursbiz_kms_worker`; 0 app callers. | Move both routines to dedicated break-glass operator role `ursbiz_key_admin`; deny both `ursbiz_app` and `ursbiz_kms_worker`. Update `test_public_key_lifecycle_and_24h_grace:834–844` only after approval. | Security Lead + Infrastructure Maintainer | **PENDING** |
| **D5** | Last-key recovery, `3600`s grace & rotate-then-revoke | Table CHECKs enforce `<= 24h` grace and `revoked_at IS NOT NULL`, but no SP guards duplicate `key_id`, `EXPIRED` revocation, or revoking last `ACTIVE` key (existing test revokes the key it just rotated!). | `p_grace_seconds` (`1..86400`) applies to prior `ACTIVE` key moving to `RETIRING`; reject duplicate `key_id`; block revoking last `ACTIVE` key unless signed `emergency_override` + recovery runbook. | Security Lead + Ops Lead | **PENDING** |
| **D6** | Digest compatibility, nonce retention & immutability triggers | `ar_allocation_reversals` & `vendor_allocation_reversals` have no `BEFORE UPDATE OR DELETE` triggers; `20261115_0003` docstring mentions 120s nonce TTL with no purge job. | Length-prefixed UTF-8 SHA-256 (`URSBIZ_REV_V2`) matching `AuditSigningService.build_canonical_payload`; `±120s` signed-timestamp skew; retain nonces permanently (or `>= 90 days`); install append-only triggers on reversal and key-event tables. | Security Lead + Data/Compliance Reviewer | **PENDING** |
| **D7** | Worker retry classification, deterministic nonce & lease fencing | Stale-claim fencing patch is now applied locally (`audit_worker_service.py`, `audit_worker.py`); policy sign-off on retry classification (non-retryable vs transient), persisted `idempotency_key`-derived `op_nonce`, and exhausted-job handling remains pending. | Derive deterministic `op_nonce` from persisted `idempotency_key`; mark deterministic/non-retryable errors `FAILED` immediately; fence ACK/fail updates with status + `lease_owner` + `attempts`/fencing token. | Backend Lead + SRE | **PENDING** |
| **D8** | Verification boundary & key-lifecycle audit log | Ed25519 verification runs in Python; no `audit_key_lifecycle_events` table; `record_transition_checkpoint` does not check `retires_at > NOW()` for `RETIRING` keys. | Keep Ed25519 verification in isolated Python worker; enforce key expiry (`retires_at > NOW()`), hex length `128`, and `amount_paise` check in SQL; add append-only `audit_key_lifecycle_events` table. | Security Lead + DBA | **PENDING** |

---

## 7. Details of the Five Preserved Local Edits

Verified directly against `D:\work\UrsBiz-local-edits-backup\` and `D:\work\UrsBiz-Trust-Update-Kit\UrsBiz-Trust-Update\payload\`:

| # | Path | Merge Status | Size (B) | SHA-256 in Working Copy / Archive | Preserved Change Details |
|---|---|---|---:|---|---|
| 1 | `backend/app/services/finance/weekly_cash_review.py` | **Manually merged** (both Trust Centre changes & local backup edits present) | 99,382 | `50017632c76920713584d98c1dd755192c3f6a43be0b79d20d845e8249cd551d` | **Local SQLite write guards preserved:** re-entrant per-DB-URL `threading.RLock` (`_SQLITE_LOCKS_GUARD`, `_SQLITE_LOCKS`, `_SQLITE_LOCK_DEPTH`) + `_sqlite_write_guard()` context manager (`expire_all()` on entry at depth 0, `rollback()` on exception at depth 0; no-op for non-SQLite) wrapping `update_invoice_review` → `_update_invoice_review_impl`, `split_receipt` → `_split_receipt_impl`, and `allocate_receipt` → `_allocate_receipt_impl`. **Trust Centre additions merged:** `cash_safeguards` imports (`buyer_key`, `inspect_rows`, `opening_conflict`, `require_open`), `CashBuyerLink` persistence, `NO_CHANGE` idempotent import status, `populate_existing=True`, field-length and ISO-date validation, `buyer_id` conflict enforcement, and period-close checks in `allocate_receipt` (L798) and `reverse_allocation` (L1002). *(Backup SHA-256 before merge: `dc6050ac707ec33bb1d535c61efc3c56ad8c25630c89de114514eff409542f95`, 95,222 B.)* |
| 2 | `frontend/features/assistant/AssistantView.tsx` | **Byte-for-byte identical** to local backup | 26,649 | `14962200000b70889097c8dae3ba9b37f8b40b2c8e7353420bea5ce6d4766056` | Adds `submittingRef` double-submit guard, `ursbiz:signed-out` scope reset listener alongside `ursbiz:business-changed`, moves `setServerLoading(true)` before `createSession`, and adds explicit HTTP `401` session-expired handling on both `createSession` and `appendMessage`. |
| 3 | `frontend/features/reports/ReportExportCentreView.tsx` | **Byte-for-byte identical** to local backup *(not in Trust payload)* | 13,035 | `e082f929d74d9790833a1cb9d7bf7cc368f712a24319403c8145071356356928` | Adds `scopeEpochRef` stale-response guard across `loadData`/`loadHistory`/scope resets, preserves `previewParameters` from preview into report generation, resets modal/preview/history state on `ursbiz:business-changed` & `ursbiz:signed-out`, and resets pagination to page 1 on reload. |
| 4 | `frontend/features/schemes/SchemesView.tsx` | **Byte-for-byte identical** to local backup | 20,900 | `b7c70b31c78d1bd72b815d2ff15cd9c6088fd6058ad3c05251aaa2707b974661` | Gates card status styling (`stale` amber vs unverified muted), tooltips, status icons, and detail panel description on `isVerified = scheme.verified_status === "verified"`, displaying explicit official-criteria verification notice when unverified. |
| 5 | `scripts/demo/local_cash.py` | **Byte-for-byte identical** to local backup | 4,505 | `ce3d45727d283f532e2ea04aecd64c6a72e29df674724df33316ee48b1b0bf61` | Replaces `tempfile.TemporaryDirectory` context manager with `tempfile.mkdtemp` plus a Windows SQLite file-handle cleanup retry loop (up to 10 × 0.5 s `shutil.rmtree` attempts, emitting a warning if still locked). |

---

## 8. Database Migration Status

- **Total Alembic Revisions:** `35` (`backend/migrations/versions/*.py`)
- **Single Root:** `20260101_0001` (`down_revision = None`)
- **Single Head:** `20261219_0003` (`down_revision = "20261219_0002"`) — **no competing heads / linear chain verified statically**
- **Latest Migration (`20261219_0003_cash_controls.py`):**
  - Creates `cash_control_events` (index `ix_cash_control_events_business_id`, self-referential unique `request_id` FK, `through_date`, `before_paise`/`after_paise`, `reason` up to 240 chars).
  - Creates `cash_buyer_links` (PK `invoice_id` FK → `ar_invoices.id ON DELETE CASCADE`, index `ix_cash_buyer_links_business_id`, `buyer_code` up to 80 chars).
  - Introduces **no SQL grants, triggers, or stored procedures**.
  - **Downgrade guard:** Refuses to drop `cash_control_events` or `cash_buyer_links` if either table contains any row (raises `RuntimeError`).
  - Verified on disposable PostgreSQL 18.6 (`20261219_0002` → `20261219_0003` → empty downgrade → re-upgrade) per `docs/pilot/TRUST_UPDATE.md`. Must be re-verified under the intended staging database role before deployment.

### Ordered Migration Chain (1–35)
1. `20260101_0001` (`create_users_table`) ← `None`
2. `20260101_0002` (`create_business_tables`) ← `20260101_0001`
3. `20260101_0003` (`add_optional_ai_fields`) ← `20260101_0002`
4. `20260101_0004` (`create_chat_tables`) ← `20260101_0003`
5. `20260101_0005` (`create_action_and_notification_items`) ← `20260101_0004`
6. `20260101_0006` (`add_chat_message_fallback_used`) ← `20260101_0005`
7. `20260101_0007` (`add_chat_message_generation_meta`) ← `20260101_0006`
8. `20260814_0001` (`add_user_active_business_id`) ← `20260101_0007`
9. `20260814_0002` (`drop_businesses_owner_id_unique`) ← `20260814_0001`
10. `20261031_0001` (`create_sales_intelligence_tables`) ← `20260814_0002`
11. `20261101_0001` (`create_recommendation_lifecycle_table`) ← `20261031_0001`
12. `20261101_0002` (`create_recommendation_feedback_table`) ← `20261101_0001`
13. `20261101_0003` (`create_data_provenance_and_audit_tables`) ← `20261101_0002`
14. `20261101_0004` (`create_idempotency_records_table`) ← `20261101_0003`
15. `20261101_0005` (`create_outcomes_and_monitoring_tables`) ← `20261101_0004`
16. `20261102_0001` (`create_decision_workbench_tables`) ← `20261101_0005`
17. `20261102_0002` (`create_what_if_scenarios_table`) ← `20261102_0001`
18. `20261102_0003` (`add_decision_soft_delete_and_audit`) ← `20261102_0002`
19. `20261103_0001` (`add_event_nature_and_status_audit`) ← `20261102_0003`
20. `20261103_0002` (`enhance_business_goals_and_audits`) ← `20261103_0001`
21. `20261105_0001` (`create_business_reports_and_audits`) ← `20261103_0002`
22. `20261105_0002` (`create_collaboration_and_rbac_tables`) ← `20261105_0001`
23. `20261106_0001` (`create_connector_and_integration_tables`) ← `20261105_0002`
24. `20261107_0001` (`create_chat_feedback_table`) ← `20261106_0001`
25. `20261115_0001` (`create_ar_subledger_tables`) ← `20261107_0001`
26. `20261115_0002` (`create_ap_subledger_tables`) ← `20261115_0001`
27. `20261115_0003` (`create_audit_reversal_tables`) ← `20261115_0002`
28. `20261115_0004` (`create_integration_device_tables`) ← `20261115_0003`
29. `20261116_0001` (`remediate_audit_security_and_ap_reversals`) ← `20261115_0004`
30. `20261116_0002` (`add_transition_checkpoints_and_cleanup_legacy`) ← `20261116_0001`
31. `20261116_0003` (`harden_trust_boundary_and_add_audit_jobs`) ← `20261116_0002`
32. `20261117_0001` (`scope_action_items_and_approval_version`) ← `20261116_0003`
33. `20261219_0001` (`add_cash_review_and_followup_tables`) ← `20261117_0001`
34. `20261219_0002` (`grant_audit_admin_checkpoint_privs`) ← `20261219_0001`
35. `20261219_0003` (`cash_controls`) ← `20261219_0002` **(HEAD)**

---

## 9. Remaining Production Blockers (`R42 HOLD`)

### P0 — External / Owner-Gated Blockers
1. **Four Missing Cryptographic Audit Procedures:** Maintainer-approved DDL (or formal retirement decision for key-lifecycle routines) required for `record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key`, and `revoke_audit_public_key`, resolving the 33 failing audit/worker tests and 1 vacuous test.
2. **Eight Pending Maintainer Decisions (`D1`–`D8`):** All `0 / 8` approved; stakeholder sign-off required before implementing or installing privileged audit DDL or updating role/worker contracts.
3. **Qualified Legal & Privacy Review (`R37`):** Counsel sign-off required on `pilot-draft-2026-12` notice wording, statutory retention schedule, designated grievance officer contact/SLA, LLM sub-processor terms, and legacy `business_id=NULL` chat retention policy.
4. **Wave 2 Register Reconciliation (`R58`):** Reconcile the swapped `D-11` vs `D-14` summary list in `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md` under owner review (keep Wave 2 holds `D-05`, `D-10`, `BHS-4/6`, `TC-18`, `D-22` unchanged).

### P1 — Pre-Release Verification & Pilot Readiness Gates
5. **Isolated Full Regression Suite:** Complete a network-isolated full-repository pytest run (excluding live-provider `integration` tests) with nonzero exits preserved, and resolve `test_r16_r17_r18_analytics_workbench_period.py:132`.
6. **Least-Privilege Staging Verification & Recovery Rehearsal (`R06`, `R41`):** Verify `20261219_0003` migrations, concurrent approvals, and role grants under the real non-superuser staging database role; add missing `deployment/env/.env.production.example` / `.env.staging.example` overlays (without real secrets); run `pip-audit` and `npm audit`; verify remote CI workflows, `promtool` alert rules, alert routing, and a full staging backup/restore (including uploaded files).
7. **Platform & Language Verification:** Confirm Trust Centre and local demo end-to-end on Windows and physical mobile devices; verify Kannada PDF rendering/copy-paste and Kannada assistant responses with a fluent reader.
8. **Customer Discovery & Pilot Gate (`R09`, `R42`):** Fieldwork numerator is currently `0 / 3` independent owners and `0 / 2` redacted accounting exports. Explicit founder release approval is required before starting a 4-week pilot or accepting real business records.

### P2 — Post-Pilot / Evidence-Gated (Do NOT Build Before `R42`)
- `R47` business-level plan/entitlement code; `R52–R54` read-only Tally import, OCR review, bank statement reconciliation; `R55–R57` missed-reorder list, demand/inventory benchmarks, margin-to-supplier tool; `R58–R60` Wave 2 policy scoring (`D-05`, `D-10`, `BHS-4/6`, `TC-18`, `D-22`), partner feasibility, and measured scaling.
