# R09 • Pilot Scope & Policy Decision Log

- **Stage:** Stage 03 — Verify the Customer Problem (`R09`)
- **Decision Status:** `HUMAN REVIEW` / **PENDING FOUNDER SIGN-OFF** (Fieldwork numerator currently `0`; internal engineering & data-trust repairs proceed in parallel per playbook authorization)
- **Trigger Readiness Denominator:**
  - **Independent owners reporting recurring weekly collection/cash problem:** `0 / 3` minimum (`0 / 10` planned discovery interviews completed)
  - **Usable redacted accounting exports reviewed:** `0 / 2` minimum
  - **Confirmed willing pilot cohort participants:** `0 / 3–5` target
  - **Next scheduled review date:** `[Set by founder before Week 1 fieldwork]`

---

## 1. Decision Matrix (Aligned with `Templates/Decision_Log.md`)

| Decision Area | Evidence Needed Before Approval | Current State | Candidate Lead Path / Boundary | Rollback / Exit Option |
| :--- | :--- | :---: | :--- | :--- |
| Credit-selling wholesale segment (`Tumakuru`) | >=3 independent owner observations + >=2 usable redacted exports | **Pending** | Start strictly with B2B/wholesale credit sellers if validated; hold broader retail changes | Pivot segment if <3/10 report weekly AR/cash review friction |
| Lead Job: Weekly cash & receivable review vs. reorder check | Measured incumbent minutes, urgency, operator, buyer/payer | **Pending** | Single outcome: catch negative cash day & stop mistaken follow-ups (`B-102`/`C-103` holds) before calling | Keep behind feature flag; limit to manual CSV sales intelligence |
| Buyer vs. Operator vs. Payer Definition | Confirmed role split across 3+ wholesalers | **Pending** | Operator: bookkeeper / owner; Buyer/Payer: business proprietor (`Owner`); Exclude unattended employee self-onboarding | Pause paid SaaS pitch if payers refuse software spend |
| Explicit Exclusions for Pilot v1 | Reviewed operational & Wave 2 boundaries | **Active** | **No** automated WhatsApp/SMS sending (draft-only); **no** live Tally COM/ODBC writeback; **no** automated credit scoring | Disabled flags (`PILOT_MESSAGE_SEND=false`) |
| Tally Direct Connectivity | Measured export friction + target Tally installation test | **Optional** | Manual CSV/XLSX export first (`11_ACCOUNTING_SOFTWARE_EXPORT_GUIDE.md`); optional read-only XML later | Keep CSV upload as primary path |
| Live Customer Messaging | Demand, channel auth, opt-in consent, revocation audit | **Disabled** | Internal review tasks + owner-approved draft text only | Remains disabled throughout pilot |
| Production Release (`R42` Gate) | Qualified engineering build + backup/restore proof + founder sign-off | **Pending** | Blocked until `R40`–`R42` and fieldwork complete | Keep staging/local only |

---

## 2. Recorded Contrary Evidence & Risk Notes

- **Observed Contrary Evidence from Live Interviews:** *None collected yet (`0` sessions completed; will record owner objections, spreadsheet inertia, and refusal reasons verbatim by alias).*
- **Anticipated Structural Friction (Hypotheses to Test in Field):**
  1. Owners who handle <10 credit buyers from memory may find weekly CSV upload heavier than a paper diary unless export takes <5 minutes.
  2. Bookkeepers paid per-filing may hesitate to adopt software unless the owner explicitly mandates weekly review.

---

## 3. Active Wave 2 Financial Policy Holds *(Enforced Unchanged)*

Per `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md`, **no coding prompt alters Wave 2 policy holds**:

1. **D-05 & D-10:** Remain `UNRESOLVED`; authoritative manufacturing cost/normal waste and DSO/inventory/payable scoring curves stay held until formal policy resolution.
2. **BHS-4 & BHS-6 Composite Scoring:** Affected Business Health Score composite totals remain unassessed/blocked while dependencies are unresolved.
3. **Zero-Cash Liquidity Precedence & Overdraft Penal Interest:** Zero cash, zero obligations, missing amounts, and penal interest classifications require separate policy examples before formula release.
4. **Tier A / Tier B Debt Claims:** Provisional bank observations never claim verified absence of debt.
5. **TC-18 & D-22:** Preserve ₹607.7 lakh test assumption documentation, 10% unmapped-customer provisional status, and recorded D-22 scope boundary verbatim.

---

## 4. Parallel Engineering Authorization

Per `R09.md`: *"Repairs can proceed while discovery is pending. Customer-specific development depends on the selected path."*
Accordingly, Stage 04 (`R10`–`R12`), Stage 05 (`R13`–`R15`), Stage 06 (`R16`–`R18`), and Stage 07 (`R19`–`R21`) engineering bug fixes and isolation hardening proceed independently in `d:\UrsBIZ2-dev`.
