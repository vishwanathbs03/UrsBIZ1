# R42 Release Decision & 30-Day Operating Plan

- **Date:** 2026-12-22
- **Candidate:** `UrsBiz-wholesaler-ux-review` (packaged as `UrsBiz_R42_Candidate_Consolidation_v3.zip`, keeping `audit/` separate from `UrsBiz/`)
- **Base verified manifest:** `SOURCE_SHA256_MANIFEST.txt` (`1,642` entries, SHA-256 `d2825ee73e6f3dc24c5004f12658736f2f615cbd1ec4e6f6365a78d22b7b8001` from `UrsBiz_Consolidated_Worker_Fix.zip`) + `28` changed/added files listed below (including this document).
- **Decisions D1–D8:** **ALL PENDING** — zero maintainer approvals recorded in this session.
- **Real pilot / payment evidence:** **NONE SUPPLIED** (`0` interviews, `0` accepted offers, `0` real receipts, `0` attributable cloud/AI invoices). All pilot and economics figures in checks are fictional test inputs only.

---

## 1. Release Verdicts (Four Separate Lanes)

| Lane | Verdict | Safe to Offer / Run Today? |
|---|---|---|
| **Fictional demonstration** | **READY** *(local, synthetic data only)* | Yes — run `scripts/demo/local_cash.py` with [WHOLESALER_DEMO_SCRIPT.md](WHOLESALER_DEMO_SCRIPT.md). No customer data, external messaging, or live posting. |
| **Read-only pilot** | **HOLD** | Not yet — requires native-speaker Kannada review, physical phone check, real consent + privacy/retention sign-off, hosted staging/HTTPS/alerting, and Node 24 CI run. |
| **Financial posting** | **HOLD** | No — D1–D8 remain pending; `30` old-test vs policy mismatches unresolved on PG 18.6; Linux `audit/run_lab.py` replay unrun; live posting stays disabled. |
| **Paid production** | **HOLD** | No — `0` real interviews, `0` real receipts / willingness-to-pay evidence, unselected price, no tax invoicing / gateway / refund lifecycle, no managed cloud PITR/load test. |

---

## 2. Blockers, Owners & Acceptance Tests (Every HOLD)

| Lane | Blocker | Owner | Acceptance Test |
|---|---|---|---|
| Read-only pilot | Kannada copy review across card, workspace tabs, inner forms & 15-min script (`WeeklyCashWorkspace.tsx`, `CashTrustCentre.tsx` & `CashReviewActions.tsx` inner labels are now bilingual EN/KN; dynamic server messages remain English in places) | Native Kannada reviewer + Founder | Written sign-off on every term in `WHOLESALER_15MIN_SESSION_GUIDE_EN_KN.md`; no confusing financial term flagged. |
| Read-only pilot | Physical Android/iOS usability pass + 5 real discovery sessions | Founder | `wholesaler_observations_empty.csv` filled for `P001`–`P005` with observed behavior, quotes & interpretations separated. |
| Read-only pilot | Hosted staging, HTTPS/cookies, live alert routing, log retention & privacy notice | Ops / Maintainer | Hosted staging smoke test + triggered synthetic alert delivered + signed retention policy. |
| Read-only pilot | Node `24` CI confirmation (Node `v22.23.2` + `tsx@4.20.6` incompatibility now **fixed** in `frontend/scripts/test-correction-inbox.mjs`) | Maintainer / CI | Clean green `verify_candidate.py` / GitHub CI run on Node `24`. |
| Financial posting | Official Linux `audit/run_lab.py --profile isolated` unrun (WSL `Ubuntu` lacks PG `18.6` + `pgcrypto` + Python `3.12` + passwordless `sudo`; Docker stopped) | Maintainer / Infra | Non-root Linux run produces fresh JSON matching/improving on Windows PG `18.6` diagnostic (`64/30`, `0` new failures). |
| Financial posting | D1–D8 decisions pending (`19` tests need independent approval/solo-owner policy; `5` need operator-only key role; `1` blocks legacy `CashReviewService` writer; `5` historical `0001` downgrade triggers) | Designated Maintainers | Signed decision log for D1–D8; approved role/policy tests pass without granting broader roles to turn old tests green. |
| Paid production | No real demand or willingness-to-pay evidence; no founder-selected price | Founder | Completed `WEEKLY_FOUNDER_REPORT_EMPTY.md` with real `P001`–`P005` receipts, support minutes & actual cloud/AI invoices. |
| Paid production | Tax invoices, payment gateway settlement, refunds, hosted subscription lifecycle & terms | Founder + Legal/Accounting | End-to-end sandbox + manual reconciliation test matching external bank settlement to the paisa. |
| Paid production | Managed cloud backup restore (PITR/RTO/RPO) & load/concurrency testing | Ops / Infra | Timed restore of a staging-sized managed PG database with row-hash match and documented RTO/RPO. |

---

## 3. Evidence Review (Origin Explicitly Separated)

### Ran on This Revision
- **Application stability suite (`scripts/verification/check_stability.py`):** exit `0`, **`241 passed, 0 failed, 0 skipped, 8 warnings`** (`175.99s`; down from `16` — `0` UrsBiz-owned deprecation warnings remain; all `8` are upstream FastAPI/Starlette `testclient` warnings).
- **R10–R39 & edited backend modules (`25` suites):** `178/178` passed on all other suites; `test_r10_single_source_of_truth_for_head_and_tables` initially failed because `test_r10_migrations_and_bootstrap.py` still expected `20261219_0002` and `EXPECTED_TABLES_AT_HEAD` in `backend/app/utils/database.py` lacked `cash_control_events` and `cash_buyer_links` (from `20261219_0003`). After fixing both, re-running `test_r10_migrations_and_bootstrap.py`, `test_phase8_health.py`, `test_cash_trust.py`, `test_audit_harness_guards.py`, `test_conftest_isolation.py`, and `test_offline_http_policy.py` passed **`62/62` (`5` subtests, `1` upstream warning, exit `0`)**.
- **Core domain backend suites (`32` suites: dashboard, goals, DNA, alerts, collaboration RBAC, connectors, analytics, hybrid cash, insights, notifications, reports, workbench, data confidence, KPI/risk/SWOT/growth/benchmark/health/readiness/recommendation, metrics dictionary, trust labels, continuity, schemes, profile, outbound privacy, prompt A, phases 2–4):** exit `0`, **`313 passed, 0 failed, 0 skipped`** (`147.96s`; `116` upstream FastAPI/Starlette `testclient` warnings).
- **Inbox amount checks (`frontend/scripts/test-correction-inbox.mjs`):** exit `0`, **`17/17` passed** both WITH `--import tsx` (`0` warnings) AND without `--import tsx` (`MODULE_TYPELESS_PACKAGE_JSON` warning) on Node `v22.23.2` + `tsx@4.20.6`.
- **Formatter & cash model checks:** `node --import tsx scripts/test_formatters.ts` exit `0` (`ALL_FORMATTER_RUNTIME_CHECKS_PASSED`); `cashSimulation.test.ts` + `cashQuality.test.ts` exit `0`, **`47/47` passed**.
- **Standalone Windows script suites (`9/9` passed, exit `0`):** `grouped_history_test.py` (`8/8`), `verify_receipt_test.py` (`5/5`), `model.test.cjs` (`26/26`), `test_reconcile_finance.py` (`8/8`), `test_worker_amounts.py` (`8/8`), `check_reliability.py` (`22/22`), `test_pilot_tools.py` (`3/3`), `test_pilot_operations.py` (`5/5`), `test_founder_report.py` (`2/2`).
- **WSL `Ubuntu` Linux checks (`uid=1000(vishuubuntu)`, `Python 3.14.4`):** **11/13 passed** — `audit/verify_kit.py` (37 files), `audit/compare.py`, `audit/verify_source.py` (1,642 entries on unchanged Worker Fix base), `audit/test_regression_result.py` (`6/6`), `test_pilot_tools.py` (`3/3`), `test_pilot_operations.py` (`5/5`), `test_founder_report.py` (`2/2`), `test_reconcile_finance.py` (`8/8`), `test_worker_amounts.py` (`8/8`), `check_reliability.py` (`22/22`), `bash -n deployment/scripts/*.sh` (`7/7` + `audit/rebuild.sh`); `grouped_history_test.py` (`7/8`, 1 error) & `verify_receipt_test.py` (`1/5`, 4 errors) require native Linux `node` (not installed in WSL `Ubuntu`).
- **Frontend build chain:** `npm run type-check` (`0`), `npm run lint` (`0`, 0 warnings/errors), `npm run build` (`0`, `29/29` static pages).
- **Playwright E2E (re-run AFTER final frontend & backend edits):**
  - `wholesaler-journey.spec.ts` — **`4/4` passed** (`desktop-light` `34.2s`, `desktop-dark` `33.9s`, `mobile-light` `31.2s`, `mobile-dark` `29.6s`; `0` fail / `0` skip); verified ₹48k/₹45k/₹25k → ₹22k shortfall, ₹2k simulation, `REC-OLD`, same-name buyers (`BUYER-NORTH`/`BUYER-SOUTH`), rose `DISPUTED` pill, business-switch `409` guard + zero leak, EN/KN card/tabs/insights & downloaded `.txt` reports, zero horizontal overflow on `390×844`.
  - `cash-workspace-local.spec.ts` (`desktop-light`) — exit `0`, **`1/1` passed** (`1.2m`).
  - `correction-pilot.spec.ts` (`desktop-light` & `mobile-light`, offline) — exit `0`, **`12/12` passed** (`27.3s`).
- **Pilot CLI lifecycle demo:** exit `0` (`enroll` → `interested` → `start` → `issue` → partial `collect` → duplicate replay → conflict rejected → final `collect` → `cancel` → future `issue` rejected → `founder_report.py`).
- **Windows PG `18.6` `pg_dump`/`pg_restore` rehearsal (two disposable clusters, carried forward):** exit `0` — custom `-Fc` backup **`385,974` bytes** (`sha256: 12c4d2f64fa6fec70f607519d4301a7490f88b16faf182fe479a792ab94e705d`), **backup `0.531s`**, **restore `2.593s`**, **`11/11` tables & `12/12` rows matched bit-for-bit** (`ar_invoices`, `customer_payments`, `ar_payment_allocations`, `ar_allocation_reversals`, `vendor_bills`, `vendor_payments`, `vendor_payment_allocations`, `vendor_allocation_reversals`, `business_audit_chains`, `lab_reversal_evidence`, `cash_control_events`); `lab_ar_check` and `lab_ap_check` passed on restored DB; AR `(7500.00 paid, 2500.00 due, 2500.00 credit)` and AP `(5000.00 paid, 3000.00 due, 3000.00 credit)`.
- **Windows PG `18.6` diagnostic (scratch, carried forward, NOT Linux `audit/run_lab.py`):** `64 passed / 30 failed / 0 errors / 0 skipped` (`clones=94`, `pytest` exit `1`; `test_migration_0001_downgrade_refusal_when_public_keys_inhabited` newly passed vs archived `63/31`; `0` newly failing; `30` policy-vs-old-test mismatches); `audit/strict_checks.py` **`125/125`** passed; AR/AP E2E credit flow passed (admin SQL used for applying freed credit to `INV-B`/`BILL-B`).
- **Worker Fix local suite (`verify_candidate.py` + `resume_ursbiz.py` on unchanged base):** `15/15` pre-inbox checks passed (`fresh audit result checks` `6/6`, `worker amount checks` `8/8`, `recovery checks` `22/22`, `audit harness` `34/34`, `model.test.cjs` `26/26`); `inbox amount checks` failed unmodified under Node `v22.23.2` + `tsx@4.20.6` (`17/17` via temp wrapper); `cash models` `47/47`.

### Archived Evidence (Read Only — Not Re-run)
- `audit/evidence/`: Baseline `61/94`, Compatibility `94/94`, Shared DB `40/94`, Isolation control `64/94` (`30` fail), Guarded `63/94` (`31` fail), Historical `6/6`, Strict `125/125`, Workflow `22` API/DB + `4` browser, Restore `10` tables / `47` rows.

### Could Not Verify
- Official non-root Linux `audit/run_lab.py --profile isolated` replay, Node `24` unmodified `verify_candidate.py`, hosted CI / GitHub dependency advisory review, Docker deployment, managed cloud PITR restore, live alert delivery/paging, load testing, physical mobile testing, native Kannada review, real customer interviews, real payments, and actual serving costs.

### Monitoring & Known Limitations
- Local health/readiness endpoints and structured JSON access logging passed within `check_stability.py` (`test_phase8_health.py`) and `check_reliability.py` (`22/22`); external alerting/uptime paging and cloud logs are unverified.
- `WeeklyCashWorkspace.tsx`, `CashTrustCentre.tsx`, and `CashReviewActions.tsx` inner UI labels now support Kannada; some dynamic server-generated `runAction` feedback strings remain English pending native Kannada review.
- The isolated lab checks reversals and `lab_{side}_check` reconciliation; production credit-reallocation posting still awaits D1–D8 and approved writer integration.
- Windows `pg_dump`/`pg_restore` time (`2.593s` on `12` synthetic rows) verifies logical integrity only — not production dataset RTO.
- Zero `datetime.utcnow()` calls and zero deprecated `HTTP_413_REQUEST_ENTITY_TOO_LARGE` / `HTTP_422_UNPROCESSABLE_ENTITY` constants remain in the repository. Remaining pytest warnings (`8` in `check_stability.py`, `116` in the 32-suite domain batch) are upstream FastAPI/Starlette `TestClient` deprecations (`httpx2` and per-request `cookies=<...>`).

---

## 4. Readable Change Summary (28 Files vs Worker Fix `d2825ee7...`)

- **Backend code (9 modified):**
  - `backend/app/api/v1/endpoints/weekly_cash_review.py` — optional `business_id` check (`409` on mismatch), echoed `business_id`, `Cache-Control: private, no-store` on `GET /api/v1/finance/weekly-review`; replaced deprecated `HTTP_422_UNPROCESSABLE_ENTITY` and `HTTP_413_REQUEST_ENTITY_TOO_LARGE`.
  - `backend/app/api/v1/endpoints/action_board.py` — replaced deprecated `HTTP_422_UNPROCESSABLE_ENTITY`.
  - `backend/app/api/v1/endpoints/ocr.py`, `sales.py`, `scenario.py`, `what_if_scenario.py` — replaced all deprecated `HTTP_422_UNPROCESSABLE_ENTITY` and `HTTP_413_REQUEST_ENTITY_TOO_LARGE`.
  - `backend/app/schemas/business.py` — replaced `datetime.utcnow().year` with `datetime.now(timezone.utc).year`.
  - `backend/app/services/knowledge/base.py` — replaced `datetime.utcnow().date().isoformat()` with `datetime.now(timezone.utc).date().isoformat()`.
  - `backend/app/utils/database.py` — added missing `cash_control_events` and `cash_buyer_links` (from migration `20261219_0003`) to `EXPECTED_TABLES_AT_HEAD` so readiness/missing-table probes validate all 66 tables.
- **Frontend code (7 modified):**
  - `frontend/services/weekly-cash-service.ts` — optional `business_id` on `WeeklyCashReviewResponse` & `getWeeklyReview`.
  - `frontend/components/ui/badge.tsx` — visible rose light/dark styling for `destructive` variant (token missing in `tailwind.config.ts`).
  - `frontend/features/dashboard/ExampleCashWeek.tsx` — Kannada translation.
  - `frontend/features/dashboard/WeeklyCashReviewCard.tsx` — Kannada labels, stale `business_id` drop, `removeQueries` (avoids transient `409`), exact `BigInt` paise formatting in `formatShortInr` and KPI tiles, human-friendly daily schedule with movement refs/amounts fitting `390px` mobile, direct `Simulate a payment →` shortcut.
  - `frontend/features/dashboard/WeeklyCashWorkspace.tsx` — shows `customer_name · buyer_code` in `Invoices & Receipts`, mobile-safe columns, exact `isPositiveInr` check, full Kannada coverage across tabs and inner `Imports`/`Invoices & Receipts`/`Follow-Ups & Approvals`/`Outcomes` sections, `tabRequest` support.
  - `frontend/features/dashboard/CashTrustCentre.tsx` — keyed `ReceiptCheck` by `forecast_start` (fixes stale empty dates after importing an opening balance) and added Kannada translations across `Brief`, `Pending`, `ReviewControls`, `ReceiptCheck`, and outer controls.
  - `frontend/features/dashboard/CashReviewActions.tsx` — upgraded `paise()` to exact `BigInt` arithmetic and added Kannada translations for `ReviewForm` and `SplitForm`.
- **Pilot & commercial tooling (2 added):**
  - `scripts/pilot/founder_report.py`, `scripts/pilot/test_founder_report.py`.
- **Tests & documentation (10 added/modified):**
  - `backend/tests/test_r10_migrations_and_bootstrap.py` (modified) — updated expected single Alembic head check from stale `"20261219_0002"` to `"20261219_0003"`.
  - `frontend/scripts/test-correction-inbox.mjs` (modified) — namespace default-fallback import so `node --import tsx --test` passes on Node `v22.23.2` + `tsx@4.20.6` as well as native strip-types.
  - `frontend/e2e/wholesaler-journey.spec.ts`
  - `docs/pilot/WHOLESALER_DEMO_SCRIPT.md`
  - `docs/pilot/WHOLESALER_15MIN_SESSION_GUIDE_EN_KN.md`
  - `docs/pilot/WHOLESALER_OBSERVATION_SHEET_EMPTY.md`
  - `docs/pilot/wholesaler_observations_empty.csv`
  - `docs/pilot/FOUR_WEEK_PAID_PILOT_OFFER.md`
  - `docs/pilot/WEEKLY_FOUNDER_REPORT_EMPTY.md`
  - `docs/pilot/R42_RELEASE_DECISION.md`

---

## 5. Reproducible Verification Commands

```powershell
# 1. Verify original Worker Fix base bundle (use Node 24 for unmodified inbox check)
Set-Location 'D:\UrsBiz_Consolidated_Worker_Fix\UrsBiz-Release'
$Py = 'D:\work\UrsBiz-stability-review\backend\.venv\Scripts\python.exe'
& $Py -B verify_candidate.py --target 'D:\work\UrsBiz-consolidated-review' --stage 'D:\work\UrsBiz-new-retry' --report 'D:\work\UrsBiz-new-results.json'

# 2. Frontend checks & build (from extracted UrsBiz/frontend)
npm ci --offline --include=dev --no-audit
npm run type-check; npm run lint; npm run build

# 3. Backend stability (241 tests) & pilot tests (from extracted UrsBiz)
& $Py -B scripts/verification/check_stability.py
& $Py -B scripts/pilot/test_pilot_tools.py
& $Py -B scripts/pilot/test_pilot_operations.py
& $Py -B scripts/pilot/test_founder_report.py

# 4. Desktop + mobile + dark Playwright journeys (disposable SQLite stack)
# Boot scripts/demo/local_cash.py (or set CASH_LOCAL_E2E=1 against disposable 127.0.0.1 stack), then:
node node_modules/@playwright/test/cli.js test wholesaler-journey.spec.ts cash-workspace-local.spec.ts

# 5. Official non-root Linux PostgreSQL 18.6 replay (required before lifting financial posting hold)
python3.12 -B audit/verify_source.py --target UrsBiz
python3.12 -B audit/test_regression_result.py
python3.12 -B audit/run_lab.py --target UrsBiz --pg-bin "$PG_BIN" --profile isolated --output /tmp/ursbiz-fresh-guarded.json
```

---

## 6. Rollback Instructions

1. This candidate is source-only and was never deployed or pushed. **Original `D:\UrsBIZ2` and baseline `D:\work\UrsBiz-worker-retry-review` (`d2825ee7...`) are completely untouched.**
2. To revert to the Worker Fix baseline, point reviews directly at `D:\work\UrsBiz-worker-retry-review` (or re-extract `UrsBiz_Consolidated_Worker_Fix.zip`).
3. No database schema migration was added in this consolidation (all 35 existing migrations unchanged; head remains `20261219_0003`). Discard any disposable review SQLite/PostgreSQL database when finished.

---

## 7. 30-Day Operating Plan (No Auto-Launch, Auto-Reminders, or Auto-Charging)

- **Days 1–5 (Prepare & unblock verification):** Native Kannada speaker reviews `WHOLESALER_15MIN_SESSION_GUIDE_EN_KN.md` and new card/tab strings; provision Linux PostgreSQL `18.6` + Python `3.12` (or CI Node `24`) and run official `audit/run_lab.py --profile isolated` + unmodified `verify_candidate.py`.
- **Days 6–12 (Discovery fieldwork — 5 shops):** Run five 15-minute uncoached sessions (`P001`–`P005`) using fictional data on participants' own phones/laptops. Record facts, quotes, and interpretations separately in `wholesaler_observations_empty.csv`.
- **Days 13–15 (Synthesize & decide):** Rank problems by frequency/consequence/evidence, implement at most **2** justified fixes, check segment-reconsideration triggers, and review `D1–D8` with designated maintainers.
- **Days 16–22 (Ops hardening before any real data):** Stand up isolated staging (HTTPS, secure cookies, alerts, log retention), rehearse managed PostgreSQL restore with timed RTO/RPO, and obtain written consent + privacy acknowledgement if proceeding to a read-only pilot.
- **Days 23–30 (Founder commercial gate):** Only after real read-only value is observed, decide whether to send a **manual** paid-pilot offer (`FOUR_WEEK_PAID_PILOT_OFFER.md`) with a founder-selected price, tax-compliant invoicing, and manual receipt tracking via `trial_register.py` / `subscriptions.py` / `founder_report.py`. Re-evaluate R42 using actual receipts and attributable costs — **zero automatic billing, reminders, or posting**.
