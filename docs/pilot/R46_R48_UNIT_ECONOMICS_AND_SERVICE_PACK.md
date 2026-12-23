# R46–R48 Unit Economics & Service Materials (DRAFT — ILLUSTRATIVE ONLY)

> **Status:** `DRAFT TEMPLATE — NO LIVE PAYMENTS, NO CUSTOMER CLAIMS, NO BILLING CODE`  
> `R47` automated plan/entitlement implementation is intentionally deferred until Stage 15 supplies continuation evidence.

## R46 Monthly Contribution Model (Illustrative Assumptions Only — NOT Observed Profit)

| Scenario | Subscription (₹) | Direct Service Cost (₹)* | Support Effort | Support Cost @ ₹400/hr (₹) | Monthly Contribution (₹) | Note |
|---|---:|---:|---|---:|---:|---|
| Low Support | 999 | 150 | 15 min | 100 | **749** | Illustrative assumption |
| Base Case (PDF p.20) | 999 | 150 | 30 min | 200 | **649** | Matches roadmap example |
| High-Support Month | 999 | 150 | 3 hr | 1,200 | **−351** | Negative — break-even undefined |

*\*Direct cost covers hosting allocation, model usage, storage, messaging, and payment processor fees net of refunds. Keep fixed costs and acquisition spend separate.*

**Break-even formula (only when contribution > 0):** `ceil(Monthly Fixed Costs / Contribution per Active Business)`.

## R48 Owner Onboarding, Support & Cancellation Draft Checklist
- **Onboarding (verified capabilities only):** create active business → upload CSV sales/open bills/obligations/allocations → confirm `Weekly Cash Review` opening balance → verify holds (`DISPUTED`/`PAID_CLAIM_UNMATCHED`) → inspect `What-If` 4 timing cases → export handover diff CSV or Executive PDF.
- **Explicit non-claims:** no live Tally sync, no automatic WhatsApp/SMS/email sending, no banking/GST portal connection, no guaranteed cash recovery.
- **Cancellation & export:** owner submits withdrawal/deletion request on `/privacy` and downloads active business JSON via **Export Active Business Data (JSON)** (append-only audit logs retained per accounting policy).
- **Acquisition experiment metrics (blank until executed):** Introductions `___` → Qualified Demos `___` → Self-Completed Reviews `___` → Paid Month `___` → Renewals `___` → Channel Cost `₹___`.
