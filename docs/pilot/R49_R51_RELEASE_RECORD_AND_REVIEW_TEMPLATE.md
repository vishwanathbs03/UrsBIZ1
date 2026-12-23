# R49–R51 Candidate Release Record & 30/60/90-Day Review Template

> **Status:** `REHEARSAL TEMPLATE — NO PRODUCTION ROLLOUT HAS OCCURRED`

## Candidate Release Record (Matches PDF p.1544)

| Field | Value |
|---|---|
| Release Candidate SHA / Manifest | *(populate on frozen candidate build)* |
| Backend / Frontend Revisions | `HEAD 71b5c8ed6bd75f2f8e6f16263fc86e7023f79d20` (uncommitted isolated worktree) |
| Schema Revision Range | `20261219_0002` (single head; 64 app tables) |
| Feature Flags | `NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD`, `AI_PROVIDER=placeholder` (offline default) |
| Environment Alias / Restore Point | *Pending remote staging* |
| Named Release Owner | *Pending human assignment* |

| Required Evidence | Status | Evidence & Reviewer |
|---|---|---|
| Clean install, dependency check, type check & prod build | Local PASS | Prompt 3A/3B |
| PostgreSQL fresh install, upgrade, restart & restore | Local PASS | Prompt 3A/3B (`20261219_0002`) |
| Active business switch, membership revocation, export & cache separation | Re-verifying | `DashboardView` fix + `rbac_legacy_revoked.json` |
| S1–S12 and selected workflow | Re-verifying | `s1_s12_results.json` + `S10` fix |
| Four cash alternatives + disputed/unmatched holds | Local PASS | `04/05/06/07/11` PNGs |
| Financial audit 39/39 | **BLOCKED** | 29/39 passed; 10 unauthored Wave 1.1 SPs |
| Assistant facts, source links, Kannada & fallback | Partial | Offline EN/KN only; live LLM + reviewer pending |
| Mobile, desktop, keyboard, slow network & repeat submit | Partial | 390px + desktop done; physical device pending |
| Data notice, support, access, correction & withdrawal | Partial | `/privacy` export & request API added; legal pending |
| Demo separation & public claims | Re-verifying | Fallback + report modal copy cleaned |
| Monitoring, alert owner & recovered balance after restore | Pending | Remote staging & webhook owner pending |
| Paid plan lifecycle (if enabled) | Deferred | Gated on Stage 15 (`R47`) |
| Remote deployment & operational access approved | **Pending** | No deployment performed |

## R50 First-Cohort Observation & Rollback Triggers
- **Immediate containment triggers:** wrong-business disclosure, wrong-buyer outreach, unexplained balance mismatch, or repeated `5xx` errors.
- **Rollback steps:** disable `NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD=false` → redeploy previous compatible build (preserving `20261219_0002` additive schema) → preserve audit logs → restore to a separate target before any switch.

## R51 30 / 60 / 90-Day Review Scorecard (BLANK)

| Horizon | Enrolled | Indep. Repeat Users | Renewals Due / Paid | Median Time Saved | Refunds | Contribution / Active Biz | Decision (`Repeat` / `Expand` / `Stop`) |
|---|---:|---:|---|---:|---:|---:|---|
| Day 30 | | | | | | | *Choose 1 onboarding fix* |
| Day 60 | | | | | | | *Assess renewals & margin* |
| Day 90 | | | | | | | *Repeat / expand / stop* |
