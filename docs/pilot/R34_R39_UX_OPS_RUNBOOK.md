# Stages 12–13: UX, Data Controls, Reliability & Recovery Runbook (R34–R39)

**Status:** Engineering controls implemented & verified in isolated `d:\UrsBIZ2-dev` copy; live legal/field/production sign-offs remain `HUMAN REVIEW` / pending.

## R34 • Progressive Onboarding
- Initial setup requires minimal identity fields (`legal_name`, `industry`, `established_year`).
- Optional fields (annual revenue, employee count, digital presence, exports, sales uploads, opening cash) remain deferred until needed.
- Missing inputs produce explicit qualified labels (`Not set`, `MISSING_OPENING_BALANCE`, `NO_SALES_DATA`) instead of fabricated defaults.

## R35 • Accessibility, Mobile (390px) & Language Parity
- EN/KN UI switcher verified in Playwright synthetic smoke (`frontend/e2e/ci-synthetic-smoke.spec.ts`).
- Dashboard dark/light comparison screenshots captured by `frontend/e2e/s12-dashboard-comparison.spec.ts`.
- **Remaining Human Gate:** Physical device screen-reader walkthrough and fluent Kannada business reviewer sign-off.

## R36 • Printable Weekly Cash Handover
- Data source: `GET /api/v1/finance/weekly-review` (`pilot-1`, exact integer paise INR, `LISTED_OBLIGATIONS_ONLY`, `end-of-day only`).
- Reports export (`ReportExportService._collect_sales_revenue_data`) explicitly carries `period_start`, `period_end`, `data_coverage_days`, `coverage_classification`, and partial-period warnings.

## R37 • Data Controls Matrix (`HUMAN REVIEW` — Legal Approval Pending)
| Data Class | Storage | Access Scope | Retention / Withdrawal |
|---|---|---|---|
| Business profile | `businesses` | Owner & active members | Editable; revocation immediate |
| Sales uploads & lines | `sales_uploads`, `sales_transactions` | `business_id` RBAC | Delete upload cascades lines; audit preserved |
| Cash opening/obligations/holds | `cash_*`, `invoice_review_states`, `ar_*` | `business_id` RBAC | Reversal-only corrections; immutable `receipt_allocation_events` |
| Payroll obligations | `cash_obligations` (`PAYROLL_TOTAL`) | `business_id` RBAC | Aggregate total only — zero staff PII |
| Approvals & follow-up drafts | `business_approval_requests`, `action_items` | `business_id` RBAC | External sending disabled in pilot |
| Draft privacy notice | `frontend/app/privacy/page.tsx` | Public | **LEGAL REVIEW PENDING** |

## R38 • Reliability & PII-Free Telemetry Posture
- Existing `ContinuityService` (`app/services/continuity_service.py`) tracks database readiness and Gemini circuit breaker (`CLOSED`/`OPEN`/`HALF_OPEN`) with automatic deterministic fallback.
- Operational metrics avoid customer names, raw file payloads, amounts, and secrets.
- No production uptime SLA is claimed from local isolated test runs.

## R39 • Backup, Restore & Incident Rollback Drill
- Automated isolated restore drill implemented in `backend/tests/test_r31_to_r39_ai_ux_ops.py::test_r39_backup_restore_and_rollback_drill`.
- Verifies backup copy -> restore -> `SUM(outstanding_balance) == 92000.00` -> Friday gap `22000.00` on `2026-12-18` -> clean Alembic downgrade from `20261219_0001` to `20261117_0001` preserving existing business rows.
- Incident kill switch for Weekly Cash Review UI card: set `NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD=false` (zero schema or ledger side effects).
