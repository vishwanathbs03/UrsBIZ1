# R58 Read-Only Wave 2 Policy Register Reconciliation (Implementation Hold In Force)

> **Mode:** Read-only review — **zero edits** were made to `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.4.md` or `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md`. All Wave 2 composite scoring, debt classifications, and thresholds remain **blocked / unassessed** pending separate qualified human approval.

## Exact Internal Discrepancy Found (`D-11` vs `D-14`)

Direct inspection of `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md` (Section D lines 681–713) shows `D-11` and `D-14` are swapped between the canonical table and the summary list:

| Finding | Canonical Crosswalk Table (Lines 693, 696) | Reconciliation Summary (Lines 710–711) | Discrepancy |
|---|---|---|---|
| **D-11** (Deduplication Determinism & Canonical Framing) | **`PARTIALLY RESOLVED`** | Listed under **`Genuinely Resolved (11)`** | **Swapped** |
| **D-14** (BHS-4 & BHS-6 DPO Approval Gate Contradiction) | **`GENUINELY RESOLVED`** | Listed under **`Partially Resolved (8)`** | **Swapped** |

*(Owner must reconcile which disposition governs before lifting the Wave 2 register hold; the canonical text of the source register was NOT edited.)*

## Open / Blocked Findings & Scope Boundaries (Unchanged)

- **`D-05` (`UNRESOLVED`, TECH-02 / M-02):** Working capital DSO/DIO scoring transfer functions lack approved curves and empirical MSME calibration → **both `BHS-4` and `BHS-6` composite totals remain blocked / unassessed.**
- **`D-10` (`UNRESOLVED`, MATH-03):** `TC-18` historical ₹607.7 lakh disbursement classification lacks subledger transaction evidence → documented strictly as an unresolved test assumption (separate from the provisional 10% unmapped-revenue threshold under `D-04`).
- **`D-22` (`SCOPE_LIMITATION`):** Live CIC APIs, private IRP registries, and production loan histories remain unverified.

## Six Required Owner Decisions (Pending Human Sign-Off)

| # | Decision Topic | Linked Finding | Required Reviewer & Evidence | Status | Expiry / Review Date |
|---:|---|---|---|---|---|
| 1 | Manufacturing normal process waste accounting basis | `D-01` (F-01 / TECH-06) | Chartered Accountant / Ind AS 2 §16(a) worked example | Pending | *Set at sign-off* |
| 2 | Working capital DSO/DIO/DPO curves & composite gate | `D-05`, `D-14` | Risk & MSME credit reviewer + empirical calibration | **HOLD** | *Set at sign-off* |
| 3 | Zero-cash liquidity coverage precedence (`C_unrestricted <= 0`) | `D-15` (MATH-01) | Credit policy owner + zero-cash vs missing-data cases | Pending | *Set at sign-off* |
| 4 | Overdraft penal interest cash-flow classification | `D-08` (ACCT-01) | Accountant / Ind AS 7 §31/§33 traced example | Pending | *Set at sign-off* |
| 5 | Tier B debt evidence wording (`PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`) | `D-07` (F-05 / TECH-13) | Legal & credit reviewer (no "verified debt-free" claim) | Pending | *Set at sign-off* |
| 6 | Entity-specific Tier A debt evidence checklist | `D-06` (SEC-01) | Compliance / CA (CHG-1/4/9, LLP Form 8, CERSAI limits) | Pending | *Set at sign-off* |

Separate tracking required for: `TC-18` ₹607.7L disbursement assumption (`D-10`) and provisional 10% unmapped-customer threshold (`D-04`). No authoritative scoring, debt recognition, or Wave 2 policy document was altered.
