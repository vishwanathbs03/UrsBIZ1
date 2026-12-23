# UrsBiz Independent Engineering Verification Report (R01–R60 · R36/R37 Final Pass)

**Verification Date:** 2026-12-19  
**Workspace:** `D:\UrsBIZ2-dev` · **Branch:** `dev/r02-isolated` · **HEAD:** `71b5c8ed6bd75f2f8e6f16263fc86e7023f79d20`  
**Original Repo `D:\UrsBIZ2`:** Untouched (`git -C D:\UrsBIZ2 diff --stat` empty; Wave 2 policy docs untouched)  
**Wave 2 Holds:** Preserved unchanged (`D-05`, `D-10`, `BHS-4/6` composite totals, `TC-18`, `D-22`; `D-11` vs `D-14` discrepancy documented read-only in [R58_WAVE2_POLICY_REGISTER_READONLY.md](R58_WAVE2_POLICY_REGISTER_READONLY.md))  
**Scope Boundary:** Disposable local PostgreSQL 18 (`127.0.0.1:5439`, zero contact with `5432`/staging/production), isolated temp `REPORTS_STORAGE_DIR` (zero writes to `backend/storage/reports/`), offline `AI_PROVIDER=placeholder` default, synthetic data only. No remote AI, real payments, customer messages, commits, pushes, paid services, or deployments. Stopped before `R43`.

---

## Source-Only Manifest Progression

Excludes `.git`, `node_modules`, `.venv`, caches, `.next`, build outputs, `docs/pilot/`, `backend/storage/reports/`, secrets/`.env*`, databases, logs, and `frontend/tsconfig.tsbuildinfo` / `*.tsbuildinfo` (runtime PDFs and build products excluded).

| Snapshot | Files | Manifest SHA-256 |
|---|---:|---|
| Prompt 3A Post (`manifest_3a_post.json`) | `1,500` | `7b97658f1835f28264e1a544de6002d727c83ecaaa648b761dd669145a6de3d5` |
| Prompt 3B Final (`manifest_3b_final.json`) | `1,504` | `d3b58fae829803ae86d385925627a4af1d8628c0c81d13a6f704e509421aa1f5` |
| PDF Completion Final (`manifest_pdf_final.json`) | `1,506` | `1138f0b562ec2b3ae599dc35f24ba7156e8bbdba410dd3593dcfeeab1ed8b10e` |
| Block 1 Final (`manifest_block1_final.json`) | `1,508` | `e0694e37c3129dd2e0a670caa33f63cbd6f4121272307c90e75162104922e2ce` |
| **R36/R37 Final (`manifest_r36_r37_suite_pre/post.json`)** | **`1,509`** | **`5faf294fb33652f1db65fe09ca1466c334566b46af3f2879f023ac86a2dc9f03`** (`MATCH_PRE=True`) |

**Key Changes Added Since PDF Completion Pass (Block 1 + Block 2 + R36/R37/UI Pass):**
- **Block 1 (earlier in session):** Active-business cache isolation (`query-keys.ts`, `DashboardView`, `WeeklyCashReviewCard`), `ANALYST` RBAC alignment across 10 read-only endpoints + `chat.py`, `S10`/`S8`/cash sign precision, `AI_PROVIDER=placeholder` default alignment, and `test_phase5_resilience.py` dual-route `503` contract (`15/15`).
- **Block 2 (earlier in session):** Independently bootstrapped PG18 Wave 1.1 audit audit (`28` honest pass, `1` vacuous pass, `10` fail = `11` blocked; `20/20` checkpoint barrier rounds), reviewable 4-row decision spec [WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md](WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md).
- **R36 — Weekly Cash Handover Report:**
  - `backend/app/schemas/business_report.py` — added `ReportType.WEEKLY_CASH_HANDOVER`.
  - `backend/app/services/finance/weekly_cash_review.py` — added `compute_handover_report(...)` comparing two compatible dated snapshots (or honest single-period view with zero invented comparison), tracking `changed_obligations`, `corrected_prior_entries`, `receipt_impact_comparison` (`A-101` `₹24,000.00 -> ₹14,000.00`, Friday gap `₹22,000.00 -> ₹12,000.00`), `newly_overdue_invoices`, `resolved_holds`, `already_in_opening_receipts` (`R-01` excluded), active holds, sources, and exclusions.
  - `backend/app/api/v1/endpoints/weekly_cash_review.py` — delegated `GET /api/v1/finance/weekly-review/handover` to `compute_handover_report(...)`; enriched CSV export with `RECEIPT_IMPACT` rows.
  - `backend/app/services/report_export_service.py` — added `weekly_cash_handover` to `CATALOG` (now 10 reports), Kannada Unicode headings (`NotoSansKannada-Regular.ttf`), `role_name` visibility, `parameters` forwarding, and fixed XLSX serialization for list/dict summary values.
  - `backend/app/api/v1/endpoints/reports.py` — passed `role_name=ctx.role.value`.
  - `frontend/services/reports-service.ts`, `ReportExportCentreView.tsx`, `ReportConfigModal.tsx`, `ReportPreviewModal.tsx`, `ReportHistoryTable.tsx`, `ReportCatalogue.tsx` — fixed cross-origin download URL (`env.apiBaseUrl`), fixed `start_date`/`end_date`/`format`/`parameters` payload keys, fixed React rules-of-hooks violations in both modals, fixed negative/string INR `₹` formatting & `break-words`, added `ursbiz:business-changed` reset, optional handover snapshot inputs, exact `report_id` labels/aria-labels, removed misleading benchmark claim, and cleaned category underscore formatting.
- **R37 — Privacy & Data Rights:**
  - `backend/app/repositories/action_item_repository.py` — excluded `task_scope == "privacy_request"` from operational Action Board.
  - `backend/app/api/v1/endpoints/privacy.py` — added `GET /api/v1/privacy/notice`, `POST /api/v1/privacy/withdrawal-requests/{request_id}/resolve`, all 6 request types (`data_access`, `data_export`, `correction`, `data_withdrawal`, `account_deletion`, `support`), fixed `can_resolve` to use `Permission.BUSINESS_DELETE in ROLE_PERMISSIONS[ctx.role]`, and fixed real PG18 bug `PaymentPromise.invoice_ref` → `inv_ref_by_id.get(p.ar_invoice_id)`.
  - `frontend/components/privacy/PrivacyDataControls.tsx` & `frontend/app/privacy/page.tsx` — switched to `env.apiBaseUrl`/`apiClient`, added 6-row Retention/Storage/Visibility table, Open Policy Decisions, pending grievance contact placeholder, request history, and Owner-only `"Resolve (Keep Audit)"` action retaining original reason.
- **UI / A11y Fixes:**
  - `frontend/features/dashboard/DashboardView.tsx` — replaced duplicate nested `<main>` with `<div>` (single `<main>` per page verified across all routes).
  - `frontend/features/dashboard/WeeklyCashReviewCard.tsx` — prevented 390px `"First Projected Shortfall"` clipping (`min-w-0 break-words sm:text-lg`).
  - `frontend/components/dashboard/RadarChart.tsx` — expanded viewBox + angle-aware `textAnchor` so full axis labels never clip on desktop or 390px mobile.
  - `frontend/features/assistant/AssistantHeader.tsx`, `AssistantView.tsx`, `ChatSessionsList.tsx` — prevented mobile/desktop button overlap (`flex-wrap`, `min-w-0`), added mobile drawer backdrop, close button, and `Escape` dismissal, made chat delete button keyboard-accessible (`focus-visible:opacity-100`).
- **Tests Added:** `backend/tests/test_r36_r37_acceptance.py`, `frontend/e2e/r36-r37-final-matrix.spec.ts`.

---

## Separate Test Results (Never Combined)

### 1. Frontend Build & Static Checks (`task-4231`)
- `npm run lint` (`next lint`): **Exit 0**, `0` ESLint warnings/errors *(deprecation notice for Next.js 16 ESLint CLI migration)*.
- `npx tsc --noEmit`: **Exit 0**, `0` TypeScript errors.
- `npm run build` (`NEXT_PUBLIC_API_URL=http://127.0.0.1:8009`, `NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD=true`): **Exit 0**, `29/29` routes built.

### 2. Browser / Full-Stack Playwright E2E (`task-4248`, Disposable PG18 `127.0.0.1:5439`, Isolated `REPORTS_STORAGE_DIR`)
- **`main` (4 browser configs on identical final build):** **4 passed, 0 failed, 0 skipped** (`desktop-light` 55.0s, `desktop-dark` 29.8s, `mobile-light` 390px 24.9s, `mobile-dark` 390px 25.8s) — `R36_MAIN_RC=0`.
- **`revoked` (revoked Analyst membership):** **1 passed, 0 failed** (`6.7s`) — zero Business A leakage — `R36_REVOKED_RC=0`.
- **`post-restart` (real FastAPI + Next.js restart):** **2 passed, 0 failed** (`desktop-light` 14.2s, `mobile-dark` 10.4s) — cash card, handover history, and `RESOLVED_AUDIT_RETAINED` privacy ticket persisted — `R36_RESTART_RC=0`.
- **`flag-off` (`NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD=false` on real populated Business A):** **1 passed, 0 failed** (`12.1s`), default enabled build restored (`RESTORED_DEFAULT_BUILD_RC=0`) — `R36_FLAG_OFF_RC=0`.

### 3. Backend Test Suite (`task-4253`, Final Snapshot `5faf294f...`, Offline Default, Isolated PG18 + Temp `REPORTS_STORAGE_DIR`)
- Command: `backend\.venv\Scripts\python.exe -m pytest backend/tests -v --tb=line -r fsxE` (CWD `D:\UrsBIZ2-dev`)
- Duration: `497.17s` (`0:08:17`), pytest exit code `1`.
- Totals: **`2,044 passed, 11 failed, 8 skipped, 1,124 warnings`**.
  - **10 failures (`test_financial_audit_security.py`):** Wave 1.1 unauthored cryptographic audit stored procedures (`record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key`, `revoke_audit_public_key`). Plus 1 vacuous pass (`test_rollback_atomicity_after_partial_failure`) = `11` blocked paths.
  - **1 failure (`test_r16_r17_r18_analytics_workbench_period.py:132`):** Pre-Block-1 test expectation `assert ins_walk.repeat_rate_pct == 0.0` for **unknown/anonymous walk-in buyers (`total_customers == 0`)**; Block 1 changed zero-denominator repeat rate to `None` (unknown) rather than fabricating `0.0`. Left untouched to preserve the verified final snapshot manifest and avoid modifying assertions silently.
  - **8 skipped:** Live-model Ollama checks (`test_h8_11_real_llm_timeout_fix.py:374`).
- Prior separate targeted run (`task-4178` + `task-4233`, NOT added to full-suite total): `test_r36_r37_acceptance.py` (`2/2`), `test_report_export_centre.py` (`22/22`).

### 4. Live-Model Checks
- **PENDING / NOT EXECUTED.** `8` Ollama integration tests skipped (`http://127.0.0.1:11434` / `llama3.2:3b` absent). No remote AI API keys called. Fluent Kannada live-LLM review remains open.

---

## Verdicts by Dimension

| Dimension | Verdict | Basis |
|---|---|---|
| **Local Demo** | **PASS (Synthetic Data Only)** | Clean Next.js 15.5.20 build (`0` lint/TS errors), single `<main>`, light/dark desktop + 390px mobile, zero RadarChart/First Gap/header clipping, `R36` PDF/CSV/XLSX handover (`A-101` `₹24k -> ₹14k`, gap `₹22k -> ₹12k`), `R37` privacy notice + export + request/resolve lifecycle. |
| **Clean Database Install** | **PASS** | Blank PG18 migrates cleanly to `20261219_0002` with distinct roles, repeat startup, upgrade, and backup/restore verified (`Block 2`). |
| **Financial Audit** | **BLOCKED** | `test_financial_audit_security.py`: `28` honest pass, `1` vacuous pass, `10` fail (`11` blocked) pending Wave 1.1 authoritative DDL ([WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md](WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md)). |
| **Browser Workflow** | **PASS (4/4 Configs + Revoked + Restart + Flag-Off)** | All 4 configs green on identical build `5faf294f...`; `PaymentPromise` privacy export 500 bug discovered and fixed during E2E. |
| **Pilot Readiness (`R42`)** | **HOLD** | Blocked on Wave 1.1 audit DDL, `test_r16:132` repeat-rate contract confirmation, real customer discovery (`R07–R09`), live LLM + Kannada review (`R33`), qualified legal sign-off (`R37`), physical screen-reader test (`R35`), and remote staging rehearsal (`R41`). |

*Evidence Archive (new file; prior two ZIPs untouched):* `docs/pilot/ursbiz_r36_r37_redacted_evidence.zip`  
*No customer trials, legal approval, live AI quality, staging verification, or deployments are claimed.*
