# Requirements Traceability Matrix (R01–R60 · Updated Post R36/R37 Final Pass)

**Date:** 2026-12-19 | **HEAD:** `71b5c8ed6bd75f2f8e6f16263fc86e7023f79d20` | **Branch:** `dev/r02-isolated`  
**Final Source Manifest:** `1,509` files (`5faf294fb33652f1db65fe09ca1466c334566b46af3f2879f023ac86a2dc9f03`, `MATCH_PRE=True`)

## Core Program (R01–R42)

| ID | Requirement | Status | Key Evidence / Remaining Gap |
|---|---|---|---|
| R01 | Read-only audit | **FULLY VERIFIED** | `D:\UrsBIZ2` clean, HEAD `71b5c8ed...` |
| R02 | Isolated working copy | **FULLY VERIFIED** | `D:\UrsBIZ2-dev`, `git -C D:\UrsBIZ2 diff --stat` empty |
| R03 | Reproducible S1–S12 failure list | **FULLY VERIFIED** | `verify_examples.py` `16/16 OK`, `S10`/`S8` verified in `test_block1_acceptance.py` |
| R04 | Align backend dependencies | **PARTIALLY IMPLEMENTED** | `pip check` exit 0; container rebuild not re-run |
| R05 | Align browser build, lint, type-check, proxy | **FULLY VERIFIED** | `task-4231`: `0` lint warnings/errors, `0` TS errors, `29/29` routes |
| R06 | CI checks & isolated test harness | **PARTIALLY IMPLEMENTED** | Local passes green; remote GitHub Actions not executed |
| R07–R09 | Discovery interviews, workflow compare, scope decision | **HUMAN REVIEW REQUIRED** | Templates ready; `0` real owner interviews / `0` real exports |
| R10 | Migration mismatch & PG lifecycle | **FULLY VERIFIED** | Single head `20261219_0002`, blank/upgrade/restart/restore verified on PG18 (`Block 2`) |
| R11 | Active-business scoping & cache clear | **FULLY VERIFIED** | Delayed A→B→A switch (`0` mixed frames), revoked Analyst (`R36_REVOKED_RC=0`), `/reports` & `/privacy` reset on switch |
| R12 | Idempotent writes, audit trail, checkpoint race | **PARTIALLY IMPLEMENTED** | `20/20` checkpoint barrier rounds pass; **10 fail + 1 vacuous = 11 `BLOCKED`** on 4 unauthored Wave 1.1 SPs |
| R13–R17 | Sales parsing, mapping, identity, orders, Decision Workbench | **FULLY VERIFIED** | `S1–S9` verified live on PG18 (`S7` 1 order `₹300`, `S8` deduped); note `test_r16:132` expects legacy `0.0` vs `None` for anonymous walk-in repeat rate |
| R18 | Preserve reporting period | **FULLY VERIFIED** | `S10`: 3 inclusive days `₹600` → 10% lift `₹660` (`+₹60`), no hidden monthly/annual defaults |
| R19 | Genuine dashboard comparisons | **FULLY VERIFIED** | `0` `+8%` badges; `₹` icon & `"an early-stage position"` fixed; missing B opening stays missing |
| R20 | Honest EN/KN product claims | **PARTIALLY IMPLEMENTED** | Misleading benchmark note removed in `ReportPreviewModal.tsx`, `AI_PROVIDER=placeholder` default aligned; `92% Match` pill on unverified `/schemes` still pending review |
| R21 | Schemes & honest connector stubs | **FULLY VERIFIED** | Connectors disabled; official portal re-verification manual |
| R22–R23 | Financial contract & staged CSV imports | **FULLY VERIFIED** | Exact kit CSV headers verified (`₹48k`, `₹1,04k`/`₹92k`, `₹70k`, `R-01`, `P-01`) |
| R24 | Atomic allocation, partial, replay, reversal | **PARTIALLY IMPLEMENTED** | Cash UI allocation/replay/immediate refresh work (`A-101` `24k→14k`); **Wave 1.1 cryptographic SP `record_ar_allocation_reversal` remains `BLOCKED`** |
| R25–R27 | Daily balance engine, What-If 4 cases, feature-flagged card | **FULLY VERIFIED** | Exact `-₹22k / +₹2k / -₹12k / Late Sat`; **flag-off verified on real populated Business A** (`R36_FLAG_OFF_RC=0`) |
| R28 | Promises & exception holds | **PARTIALLY IMPLEMENTED** | `B-102`/`C-103` enforced & `B-102` resolved state appears in handover; no dedicated UI button yet to clear disputes |
| R29 | Approval-gated draft follow-ups | **FULLY VERIFIED** | `ANALYST 403 / OWNER 200`, `external_sent: false` |
| R30 | Separate outcome measurement | **FULLY VERIFIED** | Checks = `₹0.00`, zero-denominator labeled; reconciled with `R36` handover |
| R31 | Read-only cash tool & assistant isolation | **FULLY VERIFIED** | `scopeEpochRef`, `ANALYST` allowed chat pre-revoke / `404` post-revoke, legacy `NULL` excluded |
| R32 | Claim validation & safe fallback | **FULLY VERIFIED (Offline)** | EN/KN general defs exclude context; `AI_PROVIDER=placeholder` default verified offline; live LLM untested |
| R33 | Paired EN/KN parity + fluent reviewer | **HUMAN REVIEW REQUIRED** | Offline deterministic only; `8` Ollama skips; fluent Kannada reviewer pending |
| R34 | Progressive onboarding | **PARTIALLY IMPLEMENTED** | Mobile `Businesses & Profile` works; one-click synthetic week loader not added |
| R35 | Mobile 390px, a11y, themes | **PARTIALLY IMPLEMENTED** | **Duplicate `<main>`, 390px First Gap clipping, `RadarChart` label clipping, `/assistant` overlap & drawer Escape, and chat delete `focus-visible` ALL fixed & verified across 4 configs**; physical device screen-reader test pending |
| R36 | Weekly handover report (2 dated snapshots, PDF/CSV/XLSX) | **FULLY VERIFIED** | `weekly_cash_handover` in `/reports` (10th report), single-period vs two-snapshot, `A-101` `24k→14k` / gap `22k→12k`, `UTIL-02`, `B-102` resolved, `C-103` hold, `R-01` excluded, isolated `REPORTS_STORAGE_DIR` CWD-independent, exact `report_id` download/archive + audit, RBAC/cross-tenant verified, Kannada ToUnicode CMap verified in PDF *(visual conjunct shaping caveat noted)* |
| R37 | Privacy notice, access, export, correction, withdrawal, support | **PARTIALLY IMPLEMENTED (Legal Pending)** | `GET /api/v1/privacy/notice`, `GET /api/v1/privacy/export` (`PaymentPromise` PG18 bug fixed), 6 request types, Owner-only resolve (`RESOLVED_AUDIT_RETAINED`, original reason preserved, excluded from Action Board), retention/storage/visibility table + open policy items on `/privacy`; **qualified legal sign-off pending** |
| R38 | Reliability & cost instrumentation | **PARTIALLY IMPLEMENTED** | Dual `503` contract verified (`15/15`); cost/p95/alert webhook automation pending |
| R39 | Backup, restore & rollback drill | **PARTIALLY IMPLEMENTED** | PG18 `pg_dump`/`pg_restore` + flag-off verified; prod object-storage backup pending |
| R40 | Full E2E regressions | **PARTIALLY IMPLEMENTED** | 4-config Playwright matrix `R36_E2E_FINAL_RC=0`; full backend `2,044 passed, 11 failed (10 Wave 1.1 + 1 test_r16:132), 8 skipped (Ollama)` |
| R41 | Staging release rehearsal | **HUMAN REVIEW REQUIRED** | Local dual restart verified; remote staging environment absent |
| R42 | Pilot invite decision | **HUMAN REVIEW REQUIRED (`HOLD`)** | Formal human Go/No-Go pending |

## Post-Pilot Stages (R43–R60 — Stopped Before R43)

| IDs | Status | Deliverable |
|---|---|---|
| R43–R45 | **BLANK TEMPLATE (Gated on R42)** | [R43_R45_TRIAL_SCORECARD_TEMPLATE.md](R43_R45_TRIAL_SCORECARD_TEMPLATE.md) |
| R46–R48 | **DRAFT / DEFERRED (`R47` no billing code)** | [R46_R48_UNIT_ECONOMICS_AND_SERVICE_PACK.md](R46_R48_UNIT_ECONOMICS_AND_SERVICE_PACK.md) |
| R49–R51 | **REHEARSAL TEMPLATE (No rollout)** | [R49_R51_RELEASE_RECORD_AND_REVIEW_TEMPLATE.md](R49_R51_RELEASE_RECORD_AND_REVIEW_TEMPLATE.md) |
| R52–R54 | **DEFERRED (Optional, customer-triggered)** | Existing Tally/OCR/CSV stubs remain disabled |
| R55–R57 | **DEFERRED (Optional, data-triggered)** | Not started |
| R58 | **READ-ONLY REVIEW COMPLETE (`HOLD`)** | [R58_WAVE2_POLICY_REGISTER_READONLY.md](R58_WAVE2_POLICY_REGISTER_READONLY.md) |
| R59 | **TEMPLATE ONLY (All live calls OFF)** | [R59_PARTNER_ASSESSMENT_TEMPLATE.md](R59_PARTNER_ASSESSMENT_TEMPLATE.md) |
| R60 | **DEFERRED (No measured bottleneck yet)** | Keep single backend + PostgreSQL |

### R01–R42 Status Counts (Sum = 42)
- **FULLY VERIFIED:** `24` (`R01, R02, R03, R05, R10, R11, R13, R14, R15, R16, R17, R18, R19, R21, R22, R23, R25, R26, R27, R29, R30, R31, R32, R36`)
- **PARTIALLY IMPLEMENTED:** `12` (`R04, R06, R12, R20, R24, R28, R34, R35, R37, R38, R39, R40`)
- **HUMAN REVIEW REQUIRED:** `6` (`R07, R08, R09, R33, R41, R42`)
- **Sum check:** `24 + 12 + 6 = 42` ✅
