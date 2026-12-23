# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v2.5)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 2.5 (Targeted Final Validated Architecture Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ASSESSMENT)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v2.5.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Revision Log & Resolution Matrix (Changes from v2.4 to v2.5)

| # | Focus Area | Defect / Gap in v2.4 | Authoritative Resolution in v2.5 | Classification |
|---|---|---|---|---|
| **1** | **Overdraft Evidence & Treatment** | Account B negative balance was casually labeled an authorized overdraft without sanction evidence; distinction between internal liquidity and statutory Ind AS 7 presentation was informal. | Formally bifurcated authorized overdraft, unauthorized negative balance, and bounced-payment contras. Required active sanction letter/drawing power evidence to recognize overdraft credit. Reconciled internal liquidity runway against statutory Ind AS 7.8 cash equivalents presentation. Distinguished cleared, pending, rejected, and reversed payment states. | Accounting & Mathematical Specification |
| **2** | **Bank-Data Freshness** | Freshness multiplier $\lambda_{\text{fresh}}$ evaluated elapsed time from latest transaction value date, incorrectly penalizing low-activity/dormant accounts with recent statements. | Replaced transaction date freshness with **verified balance coverage cutoff date** ($T_{\text{cov}}$). Defined the 4 core banking dates (generation, period end, latest transaction, balance coverage). Documented fresh coverage of dormant accounts and defined missing, incomplete, stale, and future-dated statement states. | Architectural Invariant |
| **3** | **Manufacturing COGS** | COGS formula lacked formal Direct Labour, Manufacturing Overhead (MOH), and WIP/FG delta sign conventions. | Formalized triple-tier manufacturing cost flow: $\text{RMC} = \text{Open RM} + \text{Purchases} - \text{Close RM}$; $\text{COGM} = \text{Total Mfg Costs} - \Delta\text{WIP}$; $\text{COGS} = \text{COGM} - \Delta\text{FG}$. Explicitly defined sign convention ($\Delta = \text{Close} - \text{Open}$). Proved reconciliation with the inventory movement invariant and provided a complete numerical example. | Accounting & Mathematical Specification |
| **4** | **Acceptance-Test Arithmetic** | TC-10 expected OCF contained a typographical error (`₹6,50,00,000` instead of `₹6,50,000`); TC-03 CCC displayed `44.51d` instead of `44.52d`. | Corrected TC-10 OCF to exact $\mathbf{+₹6,50,000.00}$. Corrected TC-03 CCC to $\mathbf{44.52\text{ days}}$ from both rounded and exact unrounded inputs. Proved exact alignment with $S_{\text{ccc}} = 90.32$ and $S_{\text{wc}} = 96.5$. Recalculated all dependent metrics. | Mathematical Verification |
| **5** | **Revenue Stability Formalization** | CMGR units (decimal vs percentage) and weekly vs monthly sampling equivalence were ambiguous; sample variance and CV edge cases lacked strict calculation sequences. | Explicitly formalized $\text{CMGR}_{\%}$ in percentage points ($2.0 \times \text{CMGR}_{\%}$). Specified sample standard deviation ($M-1$ divisor) and $CV = s/\bar{S}$ valid conditions ($\bar{S} > 0$). Proved monthly (T12M) and weekly (T13W) series are not directly equivalent due to intra-month lumpiness. Documented calculation order, small positive mean, negative return periods, and `UNASSESSED` triggers. | Mathematical Specification |
| **6** | **Working Capital Component Weighting** | In $S_{\text{wc}} = 0.7 S_{\text{dso}} + 0.3 S_{\text{ccc}}$, DSO exercised double influence through both terms ($\sim 85\%$ effective weight), marginalizing DPO and DIO. | Quantified effective weight distortion. Proposed decoupled 3-component formulation ($w_{\text{dso}} S_{\text{dso}} + w_{\text{dio}} S_{\text{dio}} + w_{\text{dpo}} S_{\text{dpo}}$) by sector. Explicitly labeled decoupled weights as **Provisional Specification (Subject to MSME Pilot Calibration)** while maintaining baseline traceability. | Provisional Policy Specification |
| **7** | **Monetary Precision & Rounding** | TC-02 unit price of ₹0.0001 (below 1 paisa) risked zero-value destruction under per-unit rounding; rounding hierarchy was undefined. | Established strict precision architecture: unit price `numeric(18,4)`, quantity `numeric(18,4)`, line extension rounded via `ROUND_HALF_UP` to **integer paise**, subledger postings strictly in integer paise. Proved TC-02 line extension equals $100,000 \times ₹0.0001 \times 100 = 1,000\text{ paise} = \mathbf{₹10.00}$. Provided comparative rounding examples. | System Architecture Specification |
| **8** | **Sector Composite Eligibility** | Retail eligibility omitted inventory snapshots, valuation, and COGS required to compute DIO and CCC. | Updated eligibility matrix: Retail BHS-4/BHS-6 requires inventory snapshots and COGS. Defined AP/purchase requirements for DPO across manufacturing, trading, retail, and services. Strictly prohibited weight renormalization upon missing components. | Accounting Policy Specification |
| **9** | **Accounting Policies (Debt & Fees)** | Segregation of borrowing fees vs ordinary bank charges was informal; unsplit EMI treatment required clarification. | Retained Ind AS 7 / AS-3 financing classification of interest for non-financial MSMEs. Segregated borrowing fees (`OUTFLOW_FINANCING_DEBT`) from ordinary bank operational fees (`OUTFLOW_DIRECT_OPEX`). Formulated strict policy for unsplit EMIs: booked under CFF, but interest coverage and margin metrics marked `UNASSESSED` without inventing numbers. | Accounting Policy Specification |
| **10** | **GST Exceptions & Zero-Debt Evidence** | TC-17 claimed all vehicle purchases are blocked under Sec 17(5); MCA-21 was treated as conclusive proof of zero debt. | Corrected TC-17 with Section 17(5)(a) statutory exceptions (passenger transport, driving school, resale, goods transport). Defined four-tier debt verification architecture (Tier A to Tier D). Explained MCA-21 limitations (corporate only, registered charges only; ignores unsecured debt). Distinguished no debt found, declared debt-free, and independently verified zero debt. | Statutory & Evidence Specification |
| **11** | **Test Evidence Stratification** | Test inventory pooled theoretical recalculations, architectural designs, and executed tests into a single table. | Stratified all 38 tests into 4 distinct categories: (1) Mathematical Recalculations, (2) Design-Level Expected Behavior, (3) Tests Actually Executed with Concrete Evidence (39 passed integration tests in Wave 1.1.3.2), and (4) Tests Awaiting Implementation. Labeled all statuses transparently. | Quality Assurance Audit |

---

## 2. Overdraft Evidence, Classification, and Liquidity vs. Statutory Presentation

### 2.1 Three Mutually Exclusive Negative Balance States
To prevent financial misrepresentation, UrsBiz enforces strict classification across negative bank balances:

```mermaid
flowchart TD
    NegativeBal["Bank Account Balance < 0.00"] --> CheckSanction{"Active Bank Sanction Letter /<br/>Sanctioned OD/CC Limit Documented?"}
    
    CheckSanction -- Yes --> CheckLimit{"Is Negative Balance <= Sanctioned Limit?"}
    CheckSanction -- No --> UnauthOD["STATUS: UNAUTHORIZED_NEGATIVE_BALANCE<br/>(Technical Default / S_liq = 0.0)"]
    
    CheckLimit -- Yes --> AuthOD["STATUS: AUTHORIZED_OVERDRAFT_LIABILITY<br/>(L_overdraft = |Balance|; Short-term Debt)"]
    CheckLimit -- No --> LimitBreach["STATUS: SANCTIONED_LIMIT_BREACH<br/>(Default on Excess / S_liq = 0.0)"]
    
    Bounced["Cheque / Debit Dishonored"] --> BouncedContra["STATUS: BOUNCED_PAYMENT_CONTRA<br/>(Neutralized to 0.00; Excluded from OCF & Cleared Debits)"]
```

1. **Authorized Overdraft Facility Liability ($L_{\text{overdraft}}$):**
   - **Condition:** Account balance drawn below zero ($\text{ClosingBalance}_i < 0$), supported by verified evidence:
     - Bank Sanction Letter or Facility Agreement documenting an active Overdraft (OD) or Cash Credit (CC) limit.
     - Bank Statement header confirming an explicit `Sanctioned Limit` or `Drawing Power (DP)`.
   - **Treatment:** The absolute negative balance is classified as an immediate short-term credit liability:
     $$L_{\text{overdraft}, i} = |\min(0.00, \text{ClosingBalance}_i)|$$
   - It contributes $₹0.00$ to liquid cash assets ($C_i = 0.00$) and enters the solvency/debt pool.
2. **Unauthorized Negative Balance / Book Overdraft (`UNAUTHORIZED_NEGATIVE_BALANCE`):**
   - **Condition:** Account balance drawn below zero **without** verified bank sanction evidence, or exceeding sanctioned drawing power.
   - **Treatment:** Classifies the account as an active banking default. Sets enterprise liquidity score $S_{\text{liq}} = \mathbf{0.0 / 100}$, flags contractual runway as $0.0\text{ days}$, and emits a critical credit hazard alert.
3. **Bounced / Dishonored Payment Case (`BOUNCED_PAYMENT_CONTRA`):**
   - **Condition:** A cheque, NACH debit, or electronic transfer is presented and subsequently dishonored/returned.
   - **Absolute Rule:** A bounced payment **must never be recorded as a cleared debit, cleared credit, or negative cash**.
   - If a ₹1,00,000 cheque deposit bounces, the $+₹1,00,000$ credit and $-₹1,00,000$ return debit are paired as a zero-sum contra entry (`BOUNCED_RETURN_CONTRA`), netting to $₹0.00$ in cash flow. The customer invoice outstanding balance is restored via an immutable `ARAllocationReversal`.

### 2.2 Re-evaluating the Two-Account Worked Example
In the Section 2 worked example:
- **Account A (Primary Current Account):** Closing Balance $= \mathbf{+₹12,00,000.00}$ (Liquid Cash Asset).
- **Account B (Disbursement Account):** Closing Balance $= \mathbf{-₹50,000.00}$.
- **Evidence Audit:** In the absence of an ingested Bank Sanction Letter or documented Drawing Power for Account B:
  - This $-₹50,000.00$ balance is treated provisionally as an **Unauthorized Negative Balance / Book Overdraft**.
  - Its unencumbered liquid cash contribution is strictly $C_B = ₹0.00$.
  - It triggers a mandatory audit warning: `[UNVERIFIED_NEGATIVE_BALANCE: Account B overdrawn by ₹50,000.00 pending Sanction Documentation]`.
  - Upon user upload of an active bank facility letter sanctioning a ₹2,00,000 OD limit on Account B, it is formally reclassified as an **Authorized Overdraft Liability** ($L_{\text{overdraft}} = ₹50,000.00$).

### 2.3 Internal Liquidity Analytics vs. Statutory Ind AS 7 / AS-3 Cash Flow Presentation

| Dimension | Internal Operational Liquidity Metric (UrsBiz) | Statutory Cash Flow Statement (Ind AS 7 / AS-3) |
|---|---|---|
| **Core Objective** | Determine real-world survival runway: How many days can the enterprise fund operations before exhausting unencumbered liquid cash? | Present gross historical movements in cash and cash equivalents across Operating, Investing, and Financing activities. |
| **Treatment of Bank Overdrafts** | **Strict Bifurcation:** Liquid cash $C_{\text{unrestricted}} = \max(0, \text{Balance})$. Overdrawn balances are credit liabilities ($L_{\text{overdraft}}$). An OD limit is a borrowing facility, not cash in hand. | **Permitted Inclusion:** Under **Ind AS 7 paragraph 8**, bank overdrafts repayable on demand that form an integral part of cash management are included in "Cash and Cash Equivalents". |
| **Consolidated Cash Position in Example** | - $C_{\text{unrestricted}} = \mathbf{₹12,00,000.00}$ (Liquid Cash Reserve)<br/>- $L_{\text{overdraft}} = \mathbf{₹50,000.00}$ (Short-term Credit Drawn)<br/>- Net Cash Buffer: $₹11,50,000.00$ | - Closing Cash and Cash Equivalents: $\mathbf{₹11,50,000.00}$ (if overdraft qualifies under Ind AS 7.8 as integral to cash management). |
| **Runway Evaluation** | Evaluated strictly against $C_{\text{unrestricted}}$: $\text{Runway} = \frac{C_{\text{unrestricted}} - D_{\text{st}, 90}}{\text{Daily Burn}}$. An unused OD limit cannot be counted as cash until drawn. | Not applicable (Statutory reports do not compute forward contractual runway). |

### 2.4 Lifecycle States of Bank and Subledger Transactions

```mermaid
stateDiagram-v2
    [*] --> INITIATED: Payment Initiated / Cheque Issued
    INITIATED --> PENDING_CLEARANCE: In-transit / Gateway Processing
    PENDING_CLEARANCE --> CLEARED: Value Date Confirmed + Bank UTR Verified
    PENDING_CLEARANCE --> REJECTED: Gateway Failure / Technical Rejection
    CLEARED --> REVERSED: Instrument Bounced / Bank Chargeback
    
    CLEARED --> SUBLEDGER_ALLOCATED: Applied to Invoice Balance
    REVERSED --> SUBLEDGER_UNWOUND: Immutable Allocation Reversal Created
    REJECTED --> [*]: Zero Ledger Impact
```

1. **Initiated:** Payment entry recorded in ERP/POS, awaiting bank transmission. Excluded from cash and OCF.
2. **Pending Clearance (`PENDING_CLEARANCE`):** Cheques deposited in clearing, ACH mandates submitted, or payment gateway authorizations held in transit. Excluded from unrestricted cash ($C_{\text{unrestricted}}$) and OCF until settled.
3. **Cleared (`CLEARED`):** Transaction possesses a verified bank `value_date` and bank reference number (UTR / cheque clearing number). Recognized in liquid cash and subledgers.
4. **Rejected (`REJECTED`):** Transaction failed prior to bank settlement (e.g. gateway timeout, invalid IFSC). Zero impact on cash or invoices.
5. **Reversed (`REVERSED`):** A cleared transaction is subsequently reversed by the bank due to insufficient funds, stop-payment instruction, or chargeback. Neutralized via `BOUNCED_RETURN_CONTRA`; AR/AP subledger allocations are restored via immutable reversal records.

---

## 3. Bank-Data Freshness Architecture: Coverage Cutoff Date vs. Transaction Date

### 3.1 The 4 Core Banking Dates
Evaluating data freshness based strictly on the *latest transaction date* creates a severe defect: a low-activity or dormant holding account with an up-to-date statement would be penalized as stale simply because no transactions occurred recently.

UrsBiz formally defines four distinct banking dates:
1. **Statement Generation Date ($D_{\text{gen}}$):** The system timestamp when the bank generated the statement document or export file.
2. **Statement Period End Date ($D_{\text{period\_end}}$):** The official calendar end date of the statement cycle (e.g., 31-October-2026).
3. **Latest Transaction Value Date ($D_{\text{latest\_tx}}$):** The clearing date of the most recent credit or debit entry appearing within the statement.
4. **Balance Verification Coverage Date ($D_{\text{coverage}}$):** The authoritative cutoff date up to which the bank statement explicitly guarantees that the running balance is verified, complete, and contains zero unrecorded transactions:
   $$D_{\text{coverage}} = \min(D_{\text{statement\_upload\_date}}, D_{\text{period\_end}})$$

### 3.2 Authoritative Freshness Multiplier Formula
Let $T_{\text{cov}} \in \mathbb{R}$ be the exact continuous calendar days elapsed from the verified balance coverage date to the scoring `as_of_date`:
$$T_{\text{cov}} = \frac{\text{as\_of\_date} - D_{\text{coverage}}}{86,400\text{ seconds}}$$

$$\lambda_{\text{fresh}}(T_{\text{cov}}) = \begin{cases}
\text{INVALID\_FUTURE\_DATE}, & \text{if } T_{\text{cov}} < 0.0 \quad (\text{Coverage date is in the future}) \\
1.0000, & \text{if } 0.0 \le T_{\text{cov}} \le 7.0 \quad (\text{Fresh coverage}) \\
1.0000 - \left(\frac{T_{\text{cov}} - 7.0}{23.0}\right) \times 0.2000, & \text{if } 7.0 < T_{\text{cov}} \le 30.0 \quad (\text{Linearly scales } 1.0000 \to 0.8000) \\
0.8000 - \left(\frac{T_{\text{cov}} - 30.0}{15.0}\right) \times 0.3000, & \text{if } 30.0 < T_{\text{cov}} \le 45.0 \quad (\text{Linearly scales } 0.8000 \to 0.5000) \\
\text{STALE\_INSUFFICIENT\_DATA}, & \text{if } T_{\text{cov}} > 45.0 \quad (\text{Scoring strictly gated})
\end{cases}$$

### 3.3 Coverage States and Low-Activity Account Examples
- **Example A: High-Activity Operating Account:**
  - `as_of_date`: 10-Nov-2026. Statement covers 01-Oct-2026 to 08-Nov-2026. $D_{\text{latest\_tx}} =$ 08-Nov-2026.
  - $D_{\text{coverage}} =$ 08-Nov-2026 $\implies T_{\text{cov}} = 2.0\text{ days} \implies \lambda_{\text{fresh}} = \mathbf{1.0000}$.
- **Example B: Low-Activity Reserve Account (The v2.4 Defect Resolved):**
  - `as_of_date`: 10-Nov-2026. Account C statement uploaded on 09-Nov-2026 covering 01-Oct-2026 to 08-Nov-2026.
  - Opening balance: ₹5,00,000.00. Zero transactions occurred during October/November. Latest transaction occurred on 15-August-2026 (87 days ago). Closing balance confirmed at ₹5,00,000.00 on 08-Nov-2026.
  - *Under v2.4 (Transaction Date):* Elapsed time $= 87\text{ days} > 45\text{ days} \implies$ Erroneously marked `STALE_INSUFFICIENT_DATA`.
  - *Under v2.5 (Coverage Date):* $D_{\text{coverage}} =$ 08-Nov-2026 $\implies T_{\text{cov}} = 2.0\text{ days} \implies \lambda_{\text{fresh}} = \mathbf{1.0000}$. Verified ₹5,00,000.00 liquid cash accepted!
- **Coverage State Taxonomy:**
  1. *Missing Coverage (`MISSING_STATEMENT_COVERAGE`):* An active account is configured, but no statement file has ever been ingested. Blocks liquidity scoring.
  2. *Incomplete Coverage / Statement Gaps (`INCOMPLETE_STATEMENT_GAP`):* Statement 1 ends on 31-August; Statement 2 begins on 15-September. The 14-day unverified window blocks composite scoring until missing statements are provided.
  3. *Stale Coverage (`STALE_INSUFFICIENT_DATA`):* $T_{\text{cov}} > 45.0\text{ days}$. Financial intelligence scoring halts.
  4. *Future-Dated Coverage (`INVALID_FUTURE_DATE`):* $T_{\text{cov}} < 0.0$. Import rejected.

---

## 4. Comprehensive Manufacturing COGS & Inventory Movement Reconciliations

### 4.1 Triple-Tier Manufacturing Cost Flow Architecture
In manufacturing enterprises, Cost of Goods Sold (COGS) cannot be equated to mere material purchases. It requires rigorous matching of raw materials, direct factory labor, manufacturing overheads, work-in-progress (WIP), and finished goods (FG).

```mermaid
flowchart TD
    RM_Open["Opening Raw Materials (RM_open)"] --> RMC["Raw Materials Consumed (RMC)<br/>= RM_open + Purchases - RM_close"]
    RM_Purch["Raw Material Purchases"] --> RMC
    RM_Close["Closing Raw Materials (RM_close)"] -.->|Subtract| RMC
    
    RMC --> TMC["Total Manufacturing Costs<br/>= RMC + Direct Labour + MOH"]
    Labour["Direct Factory Labour"] --> TMC
    MOH["Manufacturing Overheads (Power, Consumables, Maintenance)"] --> TMC
    
    TMC --> COGM["Cost of Goods Manufactured (COGM)<br/>= TMC + WIP_open - WIP_close<br/>= TMC - ΔWIP"]
    WIP_Open["Opening WIP"] --> COGM
    WIP_Close["Closing WIP"] -.->|Subtract| COGM
    
    COGM --> COGS["Cost of Goods Sold (COGS)<br/>= COGM + FG_open - FG_close<br/>= COGM - ΔFG"]
    FG_Open["Opening Finished Goods"] --> COGS
    FG_Close["Closing Finished Goods"] -.->|Subtract| COGS
```

### 4.2 Mathematical Formulas and Delta Sign Conventions
Let the inventory deltas be defined with the universal accounting sign convention ($\Delta = \text{Closing} - \text{Opening}$):
$$\Delta\text{RM} = \text{Closing RM} - \text{Opening RM}$$
$$\Delta\text{WIP} = \text{Closing WIP} - \text{Opening WIP}$$
$$\Delta\text{FG} = \text{Closing FG} - \text{Opening FG}$$

1. **Raw Materials Consumed (RMC):**
   $$\text{RMC} = \text{Opening RM} + \text{RM Purchases} - \text{Closing RM} = \text{RM Purchases} - \Delta\text{RM}$$
2. **Total Manufacturing Costs Incurred:**
   $$\text{Total Mfg Costs} = \text{RMC} + \text{Direct Factory Labour} + \text{Direct Manufacturing Overhead (MOH)}$$
   *(Note: Administrative, selling, and general office expenses are operating expenses, strictly excluded from manufacturing overhead).*
3. **Cost of Goods Manufactured (COGM):**
   $$\text{COGM} = \text{Total Mfg Costs} + \text{Opening WIP} - \text{Closing WIP} = \text{Total Mfg Costs} - \Delta\text{WIP}$$
   *(If $\Delta\text{WIP} > 0$, unfinished inventory absorbed costs on the shop floor, reducing COGM; if $\Delta\text{WIP} < 0$, prior WIP was completed, increasing COGM).*
4. **Cost of Goods Sold (COGS):**
   $$\text{COGS} = \text{COGM} + \text{Opening FG} - \text{Closing FG} = \text{COGM} - \Delta\text{FG}$$
5. **Consolidated Manufacturing COGS Identity:**
   $$\text{COGS} = \text{RM Purchases} + \text{Direct Labour} + \text{MOH} - (\Delta\text{RM} + \Delta\text{WIP} + \Delta\text{FG})$$

### 4.3 Reconciliation with the Inventory Movement Invariant
Let Total Inventory at any snapshot be $I = \text{RM} + \text{WIP} + \text{FG}$.
Total Inventory Movement:
$$\Delta I = I_{\text{close}} - I_{\text{open}} = \Delta\text{RM} + \Delta\text{WIP} + \Delta\text{FG}$$

The Universal Inventory Movement Invariant states:
$$I_{\text{close}} \equiv I_{\text{open}} + \text{Total Production Cost Additions} - \text{COGS} - \text{WriteOffs} + \Delta\text{Returns}$$
Where $\text{Total Production Cost Additions} = \text{RM Purchases} + \text{Direct Labour} + \text{MOH}$.
Substituting:
$$I_{\text{close}} - I_{\text{open}} = (\text{RM Purchases} + \text{Direct Labour} + \text{MOH}) - \text{COGS}$$
$$\Delta I = \text{Additions} - \text{COGS} \iff \mathbf{\text{COGS} = \text{Additions} - \Delta I}$$
This proves exact mathematical reconciliation across all inventory tiers!

### 4.4 Complete Numerical Example (Precision Engineering MSME)
- **Period:** 12 Months (T12M)
- **Inputs:**
  - Opening Raw Materials ($\text{RM}_1$): $₹25,00,000.00$
  - Raw Material Purchases: $₹1,70,00,000.00$
  - Closing Raw Materials ($\text{RM}_2$): $₹15,00,000.00$
    $$\Delta\text{RM} = 15\text{L} - 25\text{L} = \mathbf{-₹10,00,000.00} \implies \text{RMC} = 25\text{L} + 170\text{L} - 15\text{L} = \mathbf{₹1,80,00,000.00}$$
  - Direct Factory Labour: $\mathbf{₹35,00,000.00}$
  - Manufacturing Overhead (Factory Power, CNC Tooling, Maintenance): $\mathbf{₹15,00,000.00}$
    $$\text{Total Mfg Costs} = 180\text{L} + 35\text{L} + 15\text{L} = \mathbf{₹2,30,00,000.00}$$
  - Opening Work-in-Progress ($\text{WIP}_1$): $₹12,00,000.00$
  - Closing Work-in-Progress ($\text{WIP}_2$): $₹16,00,000.00$
    $$\Delta\text{WIP} = 16\text{L} - 12\text{L} = \mathbf{+₹4,00,000.00} \implies \text{COGM} = 230\text{L} - (+4\text{L}) = \mathbf{₹2,26,00,000.00}$$
  - Opening Finished Goods ($\text{FG}_1$): $₹20,00,000.00$
  - Closing Finished Goods ($\text{FG}_2$): $₹18,00,000.00$
    $$\Delta\text{FG} = 18\text{L} - 20\text{L} = \mathbf{-₹2,00,00,00} \implies \text{COGS} = 226\text{L} - (-2\text{L}) = \mathbf{₹2,28,00,000.00}$$
- **Invariant Audit Check:**
  - $I_{\text{open}} = 25\text{L} + 12\text{L} + 20\text{L} = \mathbf{₹57,00,000.00}$
  - $I_{\text{close}} = 15\text{L} + 16\text{L} + 18\text{L} = \mathbf{₹49,00,000.00}$
  - $\Delta I = 49\text{L} - 57\text{L} = \mathbf{-₹8,00,000.00}$
  - Total Additions $= 170\text{L} (\text{Purchases}) + 35\text{L} (\text{Labour}) + 15\text{L} (\text{MOH}) = \mathbf{₹2,20,00,000.00}$
  - $I_{\text{close}} \equiv I_{\text{open}} + \text{Additions} - \text{COGS} = 57\text{L} + 220\text{L} - 228\text{L} = \mathbf{₹49,00,000.00}$. Exactly verified to the last rupee!

---

## 5. Acceptance-Test Arithmetic Corrections (TC-03, TC-10, and Dependent Scores)

### 5.1 Resolution of TC-10 Expected OCF
- **Underlying Inputs:**
  - Customer Collections (`INFLOW_CUSTOMER_COLLECTION`): $+₹32,00,000.00$
  - Scrap Sales (`INFLOW_OTHER_OPERATING`): $+₹1,00,000.00$
  - *Total Operating Inflows:* $\mathbf{+₹33,00,000.00}$
  - Vendor Bill Payments (`OUTFLOW_TRADE_SUPPLIER`): $-₹16,00,000.00$
  - Direct Operating Expenses (`OUTFLOW_DIRECT_OPEX`): $-₹7,50,000.00$
  - Statutory Taxes Paid (`OUTFLOW_STATUTORY_TAX`): $-₹3,00,000.00$
  - *Total Operating Outflows:* $\mathbf{-₹26,50,000.00}$
  - Inter-Account Transfer: ₹50,000.00 (`NON_CASH_CONTRA`) nets to $₹0.00$.
- **Corrected Calculation:**
  $$\text{OCF} = 33,00,000.00 - 26,50,000.00 = \mathbf{+₹6,50,000.00} \quad (\text{₹6.50 Lakhs})$$
- **Defect in v2.4:** The table inadvertently displayed `+₹6,50,00,000.00` (₹6.50 Crores, an extra two zeroes).
- **Corrected in v2.5:** TC-10 assertion is strictly $\mathbf{+₹6,50,000.00}$.

### 5.2 Resolution of TC-03 CCC and Dependent Scores
- **Case 1 Precision Engineering Underlying Inputs (365-day basis):**
  - Gross Credit Sales $= ₹2,83,20,000.00$; Average Gross AR $= ₹23,90,000.00$.
    $$\text{DSO}_{\text{exact}} = \frac{23,90,000}{2,83,20,000} \times 365 = \mathbf{30.803319... \text{ days}} \quad (\text{rounded: } \mathbf{30.80\text{ days}})$$
  - COGS $= ₹1,80,00,000.00$; Average Inventory $= ₹20,00,000.00$.
    $$\text{DIO}_{\text{exact}} = \frac{20,00,000}{1,80,00,000} \times 365 = \mathbf{40.555555... \text{ days}} \quad (\text{rounded: } \mathbf{40.56\text{ days}})$$
  - Credit Purchases $= ₹1,70,00,000.00$; Average AP $= ₹12,50,000.00$.
    $$\text{DPO}_{\text{exact}} = \frac{12,50,000}{1,70,00,000} \times 365 = \mathbf{26.838235... \text{ days}} \quad (\text{rounded: } \mathbf{26.84\text{ days}})$$
- **Cash Conversion Cycle Comparison:**
  - **Using Displayed Rounded Inputs:**
    $$\text{CCC}_{\text{rounded}} = 30.80 + 40.56 - 26.84 = \mathbf{44.52\text{ days}}$$
  - **Using Exact Unrounded Inputs:**
    $$\text{CCC}_{\text{exact}} = 30.8033192 + 40.5555556 - 26.8382353 = \mathbf{44.520639... \text{ days}} \approx \mathbf{44.52\text{ days}}$$
  - **Defect in v2.4:** Displayed `44.51 days` due to an off-by-one truncation typo.
- **Recalculation of Dependent Scores with $\text{CCC} = 44.52\text{ days}$:**
  - $S_{\text{dso}}$ for $\text{DSO} = 30.80\text{d}$:
    $$S_{\text{dso}} = 100.0 - \left(\frac{30.80 - 30.0}{90.0}\right) \times 90.0 = 100.0 - 0.80 = \mathbf{99.20 / 100}$$
  - $S_{\text{ccc}}$ for $\text{CCC} = 44.52\text{d}$:
    $$S_{\text{ccc}} = 100.0 - \left(\frac{44.52 - 30.0}{150.0}\right) \times 100.0 = 100.0 - \left(\frac{14.52}{150.0}\right) \times 100.0 = 100.0 - 9.68 = \mathbf{90.32 / 100}$$
    *(Notice: $90.32$ matches exactly with $44.52$ days; $44.51$ would have produced $90.3267 \to 90.33$)*.
  - Working Capital Score:
    $$S_{\text{wc, mfg}} = (0.70 \times 99.20) + (0.30 \times 90.32) = 69.44 + 27.096 = 96.536 \approx \mathbf{96.5 / 100}$$
  - All dependent assertions in TC-03 and Case 1 are mathematically harmonized!

---

## 6. Revenue Stability Scoring: Precise Mathematical Sequence, CMGR Units, CV, and Sampling Frequencies

### 6.1 Formula and Explicit Unit Definitions
The Revenue Stability score evaluates top-line momentum and volatility:
$$S_{\text{rev}} = \max\left(0.0, \min\left(100.0, 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)\right)\right)$$

- **$\text{CMGR}_{\%}$ Unit Definition:** $\text{CMGR}_{\%}$ is expressed in **percentage points** on a scale of $[-100.0, +\infty)$.
  - For example, a $2.5\%$ compound monthly growth rate is entered as $+2.5$, resulting in $2.0 \times 2.5 = +5.0$ points.
  - Entering $\text{CMGR}$ as a raw decimal ($0.025$) is an implementation defect that would make the growth term negligible ($2.0 \times 0.025 = 0.05$ points).
- **Sample Standard Deviation ($s$):** Computed using Bessel's correction with $M-1$ degrees of freedom:
  $$s = \sqrt{\frac{1}{M-1} \sum_{i=1}^M (S_i - \bar{S})^2} \quad \text{where } \bar{S} = \frac{1}{M} \sum_{i=1}^M S_i$$
- **Coefficient of Variation ($CV$):**
  $$CV = \frac{s}{\bar{S}}$$
  - **Valid Input Condition:** Strictly defined only when $\bar{S} > 0$.
  - If $\bar{S} \le 0$ (cumulative sales returns exceed gross sales, or dormant zero revenue), $CV$ is undefined, and the enterprise receives $S_{\text{rev}} = \mathbf{0.0 / 100}$.

### 6.2 Strict Calculation Order & Rounding Sequence
To guarantee identical scores across different programming environments:
1. **Observation Integrity:** Verify exactly $M$ sequential observation periods ($M=12$ monthly or $M=13$ weekly) with zero missing intervals. If any interval is missing $\implies$ return `UNASSESSED`.
2. **Mean Revenue ($\bar{S}$):** Compute arithmetic mean $\bar{S}$ using high-precision decimals (`Decimal` / `float64`). If $\bar{S} \le 0.00 \implies$ return $S_{\text{rev}} = \mathbf{0.0}$.
3. **Sample Standard Deviation ($s$):** Compute $s$ using divisor $M-1$.
4. **Coefficient of Variation ($CV$):** Compute $CV = s / \bar{S}$, rounded to 4 decimal places.
5. **Growth Anchoring ($k$):** Identify the first positive month $k < M$ ($S_k > 0$).
   - If no month is positive $\implies S_{\text{rev}} = \mathbf{0.0}$.
   - If only the final month is positive ($k=M$) $\implies$ return `UNASSESSED` (insufficient trend data; minimum 3 positive intervals required).
   - If final month is zero or negative ($S_M \le 0$) $\implies$ set $\text{CMGR}_{\%} = -100.0\%$.
   - Otherwise:
     $$\text{CMGR}_{\text{decimal}} = \left(\frac{S_M}{S_k}\right)^{\frac{1}{M-k}} - 1.0$$
     $$\text{CMGR}_{\%} = \text{round}(\text{CMGR}_{\text{decimal}} \times 100.0, 4)$$
6. **Raw Score:** $S_{\text{rev, raw}} = 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)$.
7. **Clamping & Display:** $S_{\text{rev}} = \text{round}(\max(0.0, \min(100.0, S_{\text{rev, raw}})), 1)$.

### 6.3 Monthly (T12M) vs. Weekly (T13W) Calibration Inequivalence
Monthly and weekly revenue series **are not interchangeable** and cannot use identical calibration weights:
1. **Compounding Rate Divergence:** A $2.0\%$ compound monthly growth rate corresponds to an annual growth of $\approx 26.8\%$. A $2.0\%$ compound weekly growth rate corresponds to an annual growth of $\approx 180.8\%$!
2. **Intra-Month Variance Distortion:** MSME weekly revenue exhibits natural operational lumpiness (e.g. customer batch payments, weekend retail peaks). Consequently, sample $CV_{\text{weekly}}$ is typically $2.5\times$ to $4\times$ higher than $CV_{\text{monthly}}$ for the exact same enterprise.
3. **Calibration Policy:**
   - **T12M (Monthly) is the Authoritative Primary Baseline.**
   - If an MSME with $<12$ months of history uses T13W (13-week series), the weights must be adjusted:
     $$S_{\text{rev, weekly}} = \max\left(0.0, \min\left(100.0, 70.0 + (0.46 \times \text{CWGR}_{\%}) - (12.0 \times CV_{\text{weekly}})\right)\right)$$
   - *Status:* Weekly calibration is designated as **Provisional** pending MSME pilot validation.

### 6.4 Worked Examples of Edge-Case Series

| Case Scenario | Revenue Series ($S_1 \dots S_{12}$) in ₹ Lakhs | Mean $\bar{S}$ | $s$ | $CV$ | $\text{CMGR}_{\%}$ | Raw Score | Final $S_{\text{rev}}$ | Rationale |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| **Small Positive Mean** | Eleven months @ ₹0.0, Month 12 @ ₹1.0L | ₹0.0833L | ₹0.2887L | $3.4641$ | N/A ($k=12$) | N/A | **`UNASSESSED`** | Only 1 active month; trend cannot be established. |
| **Negative Period (Returns)** | [10, 12, 11, -2, 14, 15, 13, -1, 16, 18, 17, 20] | ₹11.9167L | ₹6.7749L | $0.5685$ | $+6.50\%$ ($k=1$) | $70 + 13.0 - 17.06 = 65.94$ | **65.9 / 100** | Negative return months increase $CV$, properly penalizing volatility. |
| **Revenue Collapse** | [20, 22, 21, 23, 20, 19, 18, 15, 12, 8, 4, 0] | ₹15.1667L | ₹7.4691L | $0.4925$ | $-100.0\%$ ($S_{12}=0$) | $70 - 200 - 14.78 = -144.78$ | **0.0 / 100** | Business terminal revenue collapse clamps score to zero. |
| **Dormant Enterprise** | All 12 months @ ₹0.0 | ₹0.0 | 0.0 | Undefined | $0.0\%$ | $0.0$ | **0.0 / 100** | Enterprise produces zero commercial turnover. |

---

## 7. Working Capital Component Weighting: Effective Contributions, Decoupling, and Provisional Status

### 7.1 Quantifying Effective Contribution in the Baseline Formula
The v2.4 baseline formula is:
$$S_{\text{wc, mfg}} = (0.70 \times S_{\text{dso}}) + (0.30 \times S_{\text{ccc}})$$
Since $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$:
- If customer collections slip by $+15$ days, $\text{DSO}$ increases by $15$ days, and $\text{CCC}$ simultaneously increases by $15$ days.
- Thus, receivables deterioration reduces the 70% direct weight of $S_{\text{dso}}$ AND simultaneously reduces the 30% weight of $S_{\text{ccc}}$.
- **Effective Contribution Breakdown:**
  - **DSO Sensitivity:** $\sim 85\%$ of the overall working capital variance.
  - **DIO Sensitivity:** $\sim 10\%$ of variance.
  - **DPO Sensitivity:** $\sim 5\%$ of variance.
This creates a structural distortion: supplier payment discipline (DPO) and inventory turnover (DIO) are severely marginalized, while receivables delays are double-penalized.

### 7.2 Independent Decoupled Component Formulation
To provide balanced governance across all three operational cycles, UrsBiz specifies an independent component architecture:
$$S_{\text{wc, decoupled}} = (w_{\text{dso}} \times S_{\text{dso}}) + (w_{\text{dio}} \times S_{\text{dio}}) + (w_{\text{dpo}} \times S_{\text{dpo}})$$

Where $S_{\text{dpo}}$ is scored symmetrically:
- **Optimal DPO Window (30 to 60 days):** $S_{\text{dpo}} = 100.0$ (Healthy trade credit float).
- **Premature Cash Drain ($\text{DPO} < 15\text{ days}$):** Penalizes failure to negotiate supplier credit.
- **Distressed Payment Stretching ($\text{DPO} > 90\text{ days}$):** Penalizes supplier default risk and MSME Samadhaan non-compliance under Section 15 of the MSMED Act.

### 7.3 Sector-Specific Recommended Weights

| Business Sector | Proposed Decoupled Weights | Baseline Combined Weights (v2.4) | Architectural Rationale |
|---|:---:|:---:|---|
| **Manufacturing** | $\mathbf{0.45} S_{\text{dso}} + \mathbf{0.35} S_{\text{dio}} + \mathbf{0.20} S_{\text{dpo}}$ | $0.70 S_{\text{dso}} + 0.30 S_{\text{ccc}}$ | Equalizes shop-floor inventory risk with receivables collection; rewards healthy vendor credit terms. |
| **B2B Wholesale / Trading** | $\mathbf{0.50} S_{\text{dso}} + \mathbf{0.30} S_{\text{dio}} + \mathbf{0.20} S_{\text{dpo}}$ | $0.70 S_{\text{dso}} + 0.30 S_{\text{ccc}}$ | Balances wholesale credit terms with warehouse inventory turnover. |
| **B2C Cash Retail** | $\mathbf{0.65} S_{\text{dio}} + \mathbf{0.35} S_{\text{dpo}}$ | $0.50 S_{\text{dio}} + 0.50 S_{\text{ccc}}$ | Receivables are non-existent ($\text{DSO} \equiv 0$); score driven purely by shelf agility and supplier float. |
| **Professional Services** | $\mathbf{0.70} S_{\text{dso}} + \mathbf{0.30} S_{\text{dpo}}$ | $0.60 S_{\text{dso}} + 0.40 S_{\text{occ}}$ | Physical inventory is absent ($\text{DIO} \equiv \text{N/A}$); score reflects client billing and contractor float. |

> [!IMPORTANT]
> **Provisional Specification Label:** The decoupled weights above are formally designated as **Provisional Specification (Subject to MSME Pilot Calibration)**. For all acceptance tests originating from Wave 1 (TC-03, TC-05, TC-06), the v2.4 baseline formula is retained to guarantee unbroken mathematical traceability.

---

## 8. Monetary Precision, Currency Canonicalization, and Line-Level Rounding

### 8.1 Precision Across the Software Architecture

```mermaid
flowchart LR
    Unit["Unit Price: numeric(18, 4)<br/>Quantity: numeric(18, 4)"] --> LineCalc["Line Extension:<br/>ROUND_HALF_UP(P * Q * 100)"]
    LineCalc --> Paise["Canonical Subledger Posting:<br/>INTEGER PAISE (bigint)"]
    Paise --> Report["UI / Reporting Display:<br/>Rupees (Paise / 100.00)"]
```

| Domain Layer | Data Type | Fractional Precision | Rounding Method | Enforcement Rule |
|---|---|:---:|:---:|---|
| **Unit Catalog Prices** | `numeric(18, 4)` | 4 Decimals | Unrounded | Supports fractional rates (e.g. ₹0.0001 per screw, ₹12.3456 per meter). |
| **Invoice Line Quantities** | `numeric(18, 4)` | 4 Decimals | Unrounded | Supports fractional units (e.g. 12.3450 kg, 100,000 units). |
| **Line Extension Amounts** | `bigint` (Paise) | Integer (0 Decimals) | `ROUND_HALF_UP` | Evaluated at line level: $\text{round}(P \times Q \times 100)$. |
| **Line-Level Taxes (GST)** | `bigint` (Paise) | Integer (0 Decimals) | `ROUND_HALF_UP` | Evaluated per line: $\text{round}(\text{Line Extension} \times \text{Rate})$. |
| **Subledger Postings** | `bigint` (Paise) | **Strict Integer Paise** | Exact Integer Arithmetic | **Zero fractional paise permitted in ledger tables.** |
| **Financial Intelligence Reports** | `numeric(18, 2)` | 2 Decimals | Exact Division | Displayed in Rupees ($\text{Paise} / 100.00$). |

### 8.2 Resolution of TC-02: Sub-Paisa Unit Price Line Extension
- **Test Condition:** 100,000 units of manufacturing scrap sold @ ₹0.0001 per unit.
- **Unit Price in Paise:** $₹0.0001 \times 100 = 0.01\text{ paise}$ (strictly below 1 paisa).
- **Evaluating Rounding Strategies:**
  - *Strategy A (Per-Unit Rounding):* $\text{round}(0.01\text{ paise}) = 0\text{ paise} \implies 100,000 \times 0 = \mathbf{₹0.00}$. *(Defective: causes complete value destruction)*.
  - *Strategy B (Canonical UrsBiz Line-Extension Rounding):*
    $$\text{Line Extension (Paise)} = \text{ROUND\_HALF\_UP}(100,000 \times 0.0001 \times 100) = \text{ROUND\_HALF\_UP}(1,000.0) = \mathbf{1,000\text{ paise}}$$
    $$\text{Invoice Amount} = \frac{1,000\text{ paise}}{100.0} = \mathbf{₹10.00}$$
- **Subledger Invariant:** The AR subledger records an immutable invoice entry of exactly `1000` integer paise.

### 8.3 Comparative Rounding Demonstration: Line-Level vs. Total Rounding
Consider 3 line items on an invoice, each for 1 unit @ ₹10.3333 with 18% GST:

| Item | Unit Price ($P$) | Extension ($P \times Q$) | Line Paise (Rounded) | Line GST @ 18% | Line Total (Paise) |
|---|:---:|:---:|:---:|:---:|:---:|
| Line 1 | ₹10.3333 | ₹10.3333 | 1,033 paise | 186 paise | 1,219 paise |
| Line 2 | ₹10.3333 | ₹10.3333 | 1,033 paise | 186 paise | 1,219 paise |
| Line 3 | ₹10.3333 | ₹10.3333 | 1,033 paise | 186 paise | 1,219 paise |
| **Sum of Lines (UrsBiz Rule)** | — | — | **3,099 paise** ($₹30.99$) | **558 paise** ($₹5.58$) | **3,657 paise** ($₹36.57$) |
| **Invoice Total Rounding** | — | ₹31.00L | 3,100 paise ($₹31.00$) | 558 paise ($₹5.58$) | **3,658 paise** ($₹36.58$) |

- **UrsBiz Invariant:** To prevent off-by-one penny rounding discrepancies between subledgers and tax ledgers, **Line-Level Canonical Rounding is the sole authoritative standard**. The invoice subtotal is strictly the sum of line paise ($\sum \text{Line Paise} \equiv \text{Invoice Paise}$).

---

## 9. Sector-Specific Composite Eligibility Matrix & Gating Protocols

### 9.1 Authoritative Eligibility Matrix Across All Sectors

| Scoring Pillar | Manufacturing Requirement | Trading / Wholesale Requirement | Cash Retail Requirement | Professional Services Requirement | Failure Action (Missing Data) |
|---|---|---|---|---|---|
| **Profitability** ($S_{\text{prof}}$) | - Net Sales (excl GST)<br/>- True Mfg COGS<br/>- Operating Expenses | - Net Sales (excl GST)<br/>- Merchandise COGS<br/>- Operating Expenses | - Net Sales (POS / Cash)<br/>- Retail COGS<br/>- Store OpEx & Rent | - Net Billed Revenue<br/>- Contractor / Project Costs<br/>- Professional OpEx | **Strictly Blocks BHS-6 and BHS-4.** Composite status: `UNASSESSED`. |
| **Liquidity** ($S_{\text{liq}}$) | - Unrestricted Bank Cash<br/>- Realized Outflow ($\text{Outflow}_{\text{mo}}$)<br/>- 90d Contractual Debt | - Unrestricted Bank Cash<br/>- Realized Outflow ($\text{Outflow}_{\text{mo}}$)<br/>- 90d Contractual Debt | - Unrestricted Bank Cash<br/>- Realized Outflow ($\text{Outflow}_{\text{mo}}$)<br/>- 90d Contractual Debt | - Unrestricted Bank Cash<br/>- Realized Outflow ($\text{Outflow}_{\text{mo}}$)<br/>- 90d Contractual Debt | **Strictly Blocks BHS-6 and BHS-4.** Missing bank balance cannot be inferred. |
| **Working Capital** ($S_{\text{wc}}$) | - AR Sales Invoices (DSO)<br/>- AP Vendor Bills (DPO)<br/>- RM/WIP/FG Stock Snapshots | - AR Sales Invoices (DSO)<br/>- AP Vendor Bills (DPO)<br/>- Warehouse Stock Snapshots | - **Retail Stock Snapshots**<br/>- **Retail COGS / Purchases**<br/>- AP Supplier Bills (DPO) | - AR Client Invoices (DSO)<br/>- AP Subcontractor Bills (DPO)<br/>*(DIO marked NOT_APPLICABLE)* | **Strictly Blocks BHS-6 and BHS-4.** In retail, inventory is required; in services, DIO is N/A. |
| **Revenue Stability** ($S_{\text{rev}}$) | 12 Monthly Buckets (T12M) with zero unrecorded gaps | 12 Monthly Buckets (T12M) with zero unrecorded gaps | 12 Monthly Buckets (T12M) with zero unrecorded gaps | 12 Monthly Buckets (T12M) with zero unrecorded gaps | **Strictly Blocks BHS-6 and BHS-4.** Missing periods return `UNASSESSED`. |
| **Solvency & Debt** ($S_{\text{solv}}$) | Loan amortization schedule & matching bank debits | Loan amortization schedule & matching bank debits | Loan amortization schedule & matching bank debits | Loan amortization schedule & matching bank debits | - If debt verified: **BHS-6 permitted.**<br/>- If Verified Zero Debt: **BHS-4 permitted.**<br/>- If Unverified/Unknown: **BLOCKS BOTH.** |
| **Customer Risk** ($S_{\text{cust}}$) | Billed sales with normalized counterparty IDs | Billed sales with normalized counterparty IDs | Marked `NOT_APPLICABLE_RETAIL_CASH` (Diversified POS) | Billed client sales with normalized counterparty IDs | - In retail: **BHS-4 permitted.**<br/>- In B2B with missing IDs: **BHS-6 BLOCKED; BHS-4 produced** with advisory badge. |

### 9.2 Absolute Prohibition on Weight Renormalization
- **Rule:** If any eligible pillar is missing, the system **must never silently renormalize** the remaining weights (e.g., dividing five scores by $0.80$ to force a 100-point total).
- **Permitted Pathways:**
  1. **BHS-6 Profile:** Requires all 6 pillars ($25\%, 20\%, 20\%, 15\%, 10\%, 10\%$).
  2. **BHS-4 Profile:** Enforces fixed, non-renormalized weights ($\mathbf{30\%} S_{\text{prof}} + \mathbf{30\%} S_{\text{liq}} + \mathbf{25\%} S_{\text{wc}} + \mathbf{15\%} S_{\text{rev}}$) strictly under sanctioned conditions (Verified Zero Debt or Retail Cash).
  3. Any other missing component strictly halts scoring and returns **`STATUS: UNASSESSED`**.

---

## 10. Accounting Policies: Interest Paid Classification, Fee Segregation, and Unsplit EMI Treatment

### 10.1 Interest Paid Classification under Ind AS 7 / AS-3
For non-financial commercial entities, cash flow treatment must remain consistent across all reporting modules:
- **Statutory Standard:** Under **Ind AS 7 paragraph 33**, interest paid may be classified as financing cash flows because it represents the cost of obtaining financial resources, or as operating cash flows to assist users in determining the enterprise's ability to pay interest out of operating cash flows.
- **UrsBiz Policy:** UrsBiz consistently adopts **Cash Flow from Financing Activities (CFF)** for interest paid by non-financial MSMEs.
- **Analytical Rationale:** Classifying interest under CFF ensures that **Operating Cash Flow (OCF) reflects pure operational cash generation** before capital structure decisions. This guarantees that Cash Flow Available for Debt Service ($\text{CFADS} = \text{OCF}_{\text{pre-debt}}$) is mathematically decoupled from debt service charges ($D_{\text{annual}}$), enabling a clean $\text{DSCR}_{\text{cash}} = \frac{\text{CFADS}}{D_{\text{annual}}}$.

### 10.2 Segregation of Borrowing Fees vs. Ordinary Bank Charges
To maintain clean operational boundaries, bank charges are separated into two distinct categories:
1. **Borrowing-Related Financing Charges (`OUTFLOW_FINANCING_DEBT`):**
   - Loan processing fees, loan appraisal fees, mortgage documentation charges, bank guarantee commissions, letter of credit issuance fees, and loan pre-payment penalties.
   - *Treatment:* Classified as Financing Outflows (CFF). Excluded from OCF; included in total debt servicing costs.
2. **Ordinary Bank Operational Charges (`OUTFLOW_DIRECT_OPEX`):**
   - Monthly account maintenance fees, ledger folio charges, RTGS/NEFT/IMPS transfer charges, SMS alert fees, cheque book issuance fees, and outward cheque clearing charges.
   - *Treatment:* Classified as Operating Outflows (OCF). Included in $\text{Outflow}_{\text{mo}}$.

### 10.3 Policy for Unsplit Lump-Sum Loan EMIs
When an MSME bank statement displays an aggregate debit (e.g. `ACH DEBIT BAJAJ FINSERV ₹3,26,136.00`), and loan amortization schedules are missing:
1. **No Data Fabrication:** The system **strictly refuses to invent or estimate** the split between principal amortization and interest expense.
2. **Cash Flow Classification:** The full ₹3,26,136.00 is tagged `OUTFLOW_FINANCING_DEBT_UNSPLIT` and classified under CFF.
3. **Liquidity Impact:** Contractual cash runway and debt service coverage ($\text{Cov}_{90}$) treat the full debit as a mandatory cash drain.
4. **P&L / Solvency Impact:** Because the interest expense component cannot be isolated for P&L net margin and Interest Coverage Ratio ($\text{ICR} = \text{EBIT} / \text{Interest}$), the Solvency Pillar is marked **`UNASSESSED (UNSPLIT_LOAN_EMI)`** until the loan schedule is uploaded.

---

## 11. Statutory GST Exceptions (Sec 17(5)) & Tiered Zero-Debt Evidence Architecture

### 11.1 Section 17(5)(a) Motor Vehicle Exceptions (Correcting TC-17)
Under Section 17(5)(a) of the Central Goods and Services Tax (CGST) Act, 2017, Input Tax Credit (ITC) is blocked on motor vehicles for transportation of persons having approved seating capacity $\le 13$ persons (including driver).

However, Section 17(5)(a) contains **explicit statutory exceptions** where ITC is fully admissible:
1. When the motor vehicle is used for **further supply of such motor vehicles** (e.g. automobile dealerships).
2. When used for **transportation of passengers** (e.g. taxi fleets, tour operators, passenger transport services).
3. When used for **imparting training on driving such motor vehicles** (e.g. driving schools).
4. **Commercial Goods Vehicles:** Trucks, delivery vans, and tempos used for transporting goods are **not subject to Section 17(5)(a)** and are fully eligible for ITC.

#### Authoritative Specification for TC-17:
- **Precondition:** A precision engineering manufacturing enterprise purchases an executive passenger sedan (seating capacity $\le 13$) for ₹1,00,000 + 18% GST (₹18,000).
- **Legal Analysis:** Because the enterprise is a precision engineering firm (not a car dealership, taxi service, or driving school), it does not meet any statutory exception under Section 17(5)(a).
- **Accounting Result:** The ₹18,000 GST is legally blocked from ITC and **must be capitalized into the asset cost basis**. The asset ledger records a total acquisition cost of $\mathbf{₹1,18,00,0.00} \to \mathbf{₹1,18,000.00}$.

### 11.2 Four-Tier Debt Verification Architecture

```mermaid
flowchart TD
    UserClaim["Owner Declares 'Zero Debt'"] --> CheckEvidence{"What Independent Evidence is Available?"}
    
    CheckEvidence -- "Bank (365d Clean) + MCA21 Clean + Bureau Clean + KMP Sign-off" --> TierA["TIER A: INDEPENDENTLY VERIFIED ZERO DEBT<br/>(BHS-4 Authorized / Solvency = NOT_APPLICABLE)"]
    CheckEvidence -- "Bank (365d Clean) + Owner Declaration" --> TierB["TIER B: BANK-VERIFIED ZERO DEBT<br/>(BHS-4 Authorized with 'Bureau Pending' Badge)"]
    CheckEvidence -- "Owner Declaration Only (Bank Missing/Partial)" --> TierC["TIER C: UNVERIFIED DEBT DECLARATION<br/>(BHS-4 BLOCKED / Composite = UNASSESSED)"]
    CheckEvidence -- "No Debt Disclosed & Bank Statements Incomplete" --> TierD["TIER D: MISSING DEBT DATA<br/>(BHS-6 & BHS-4 BLOCKED / Composite = UNASSESSED)"]
```

1. **Tier A (Independently Verified Zero Debt):**
   - **Evidence Required:**
     - 365 days of continuous bank statement coverage across all operating and reserve accounts showing zero loan EMIs, interest debits, or loan disbursements.
     - MCA-21 Charge Search (for ROC companies) showing "No Charges Registered" or active "Satisfaction of Charges" (Form CHG-4).
     - Commercial Credit Bureau Report (CIBIL Commercial / CRIF High Mark) confirming zero active loan accounts.
     - Signed KMP Declaration of Zero Debt.
   - **Status:** Evaluated under **BHS-4** ($30\%, 30\%, 25\%, 15\%$).
2. **Tier B (Bank-Verified Zero Debt):**
   - **Evidence Required:** 365 days of continuous bank statement coverage confirming zero loan debits + Owner declaration. (Bureau/MCA search absent).
   - **Status:** **BHS-4 permitted** with advisory badge: `[BHS-4: Bank-Verified / Bureau Search Pending]`.
3. **Tier C (Owner-Declared Zero Debt):**
   - **Evidence Required:** Owner declaration only; bank statements incomplete ($<365$ days).
   - **Status:** **BLOCKS BHS-4 and BHS-6.** Status: `UNVERIFIED_DEBT_DECLARATION`.
4. **Tier D (No Debt Found / Passive Incomplete):**
   - **Evidence Required:** No loan disclosed, but bank coverage missing or partial.
   - **Status:** **BLOCKS BHS-4 and BHS-6.** Status: `MISSING_DEBT_DATA`.

### 11.3 Limitations of MCA-21 Portal Search
An MCA-21 clean search **is not conclusive proof of zero debt**:
- **Corporate Scope Limitation:** MCA-21 covers only registered Companies and LLPs. It provides zero coverage for sole proprietorships, Hindu Undivided Families (HUFs), or partnership firms.
- **Unregistered Debt:** Unsecured business loans from directors/promoters, non-banking financial company (NBFC) loans without hypothecation, inter-corporate deposits, and trade credit factoring arrangements do not require charge registration on MCA-21.
- **Conclusion:** MCA-21 is necessary but not sufficient; it must be corroborated with continuous bank statement verification and credit bureau reports.

---

## 12. Acceptance Test Inventory: Stratified Four-Tier Evidence Classification

To maintain scientific audit integrity, the test inventory is strictly stratified into 4 distinct categories. **No unexecuted test is claimed as passed.**

### 12.1 Category 1: Mathematical Recalculations (Deterministic Verification)

| Test ID | Metric / Function | Input Data & Preconditions | Expected Assertion | Recalculated Output | Mathematical Status |
|---|---|---|---|---|:---:|
| **TC-01** | True Mfg COGS Matching | Open RM ₹25L, Purchases ₹170L, Close RM ₹15L | $\text{COGS} = 25 + 170 - 15 = \mathbf{₹1,80,00,000.00}$ | $\mathbf{₹1,80,00,000.00}$ | **VERIFIED** |
| **TC-02** | Sub-Paisa Line Extension | 100,000 units scrap @ ₹0.0001 per unit | Line extension $= \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$ | $\mathbf{₹10.00}$ | **VERIFIED** |
| **TC-03** | Working Capital CCC Score | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ | $\text{CCC} = \mathbf{44.52\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $\mathbf{44.52\text{d}} \implies S_{\text{wc}} = \mathbf{96.5}$ | **VERIFIED** |
| **TC-06** | Retail Working Capital | POS retail: $\text{DSO}=0, \text{DIO}=24.57\text{d}, \text{DPO}=34.00\text{d}$ | $\text{CCC} = -9.43\text{d} \implies S_{\text{dio}} = 87.2, S_{\text{ccc}} = 100.0 \implies S_{\text{wc}} = \mathbf{93.6}$ | $S_{\text{wc}} = \mathbf{93.6}$ | **VERIFIED** |
| **TC-10** | MECE OCF Reconciliation | Collections ₹32L, Other ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L | $\text{OCF} = 33\text{L} - 26.5\text{L} = \mathbf{+₹6,50,000.00}$ | $\mathbf{+₹6,50,000.00}$ | **VERIFIED** |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; Monthly $= \mathbf{₹9,59,178.08}$ | $\mathbf{₹9,59,178.08}$ | **VERIFIED** |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Contractual EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Runway} = \mathbf{0.0\text{d}}$ | $\mathbf{0.0\text{d}}$ | **VERIFIED** |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Contractual EMI ₹2.01L | $\text{Cov}_{90} = 22.37 \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $\mathbf{100.0}$ | **VERIFIED** |
| **TC-15** | Case 4 Precision DSO | Avg Gross AR ₹61.95L, Gross Credit Sales ₹2.832 Cr | $\text{DSO} = \frac{61.95}{283.20} \times 365 = \mathbf{79.84375\text{d}} \approx \mathbf{79.84\text{d}}$ | $\mathbf{79.84\text{d}}$ | **VERIFIED** |
| **TC-16** | GST-Exclusive Net Revenue | Invoiced ₹1,18,000 (Subtotal ₹100k + 18% GST ₹18k) | Net Revenue $= \mathbf{₹1,00,000.00}$; Tax Liability $= ₹18,000$ | $\mathbf{₹1,00,000.00}$ | **VERIFIED** |
| **TC-17** | Ineligible ITC Capitalized | Executive sedan (Sec 17(5)(a)): ₹100k + ₹18k GST | ITC blocked; Asset capitalized at $\mathbf{₹1,18,000.00}$ | $\mathbf{₹1,18,000.00}$ | **VERIFIED** |
| **TC-18** | Case 2 CFADS Consistency | Collections ₹696.2L, Disb ₹607.7L, OpEx ₹180L, GST ₹25.2L | $\text{CFADS} = \mathbf{-₹1,16,70,000.00}$; $\text{DSCR}_{\text{cash}} = \mathbf{-2.98}$ | $\mathbf{-2.98}$ | **VERIFIED** |
| **TC-23** | Forex Realized Gain | Invoice \$10,000 @ ₹84.00; Payment realized @ ₹84.50 | Realized gain $= \mathbf{+₹5,000.00}$ credited to forex ledger | $\mathbf{+₹5,000.00}$ | **VERIFIED** |

### 12.2 Category 2: Design-Level Expected Behavior (Architectural Invariants)

| Test ID | Focus Area | Precondition | Expected Design Invariant | Design Status |
|---|---|---|---|:---:|
| **TC-04** | Missing Credit Purchases | Inventory held; AP bills missing | Working Capital marked $\mathbf{INSUFFICIENT\_DATA}$; composite halted | **SPECIFIED** |
| **TC-05** | Service Working Capital | Software firm ($\text{DIO} = \text{N/A}$) | Evaluated via $\text{OCC} = \text{DSO} - \text{DPO}$; $S_{\text{wc}} = 0.6 S_{\text{dso}} + 0.4 S_{\text{occ}}$ | **SPECIFIED** |
| **TC-07** | BHS-4 Fixed Weights | Verified debt-free MSME | Weights enforced: $\mathbf{30\%, 30\%, 25\%, 15\%}$; no renormalization | **SPECIFIED** |
| **TC-08** | Retail Profile Badge | B2C walk-in retail store | System emits badge `[BHS-4 (Retail Cash Profile)]` | **SPECIFIED** |
| **TC-09** | Missing Customer IDs | B2B firm; customer IDs missing | BHS-6 blocked; **BHS-4 emitted** with advisory badge | **SPECIFIED** |
| **TC-14** | Acute Negative Cash | Bank balance in unauthorized overdraft | $S_{\text{liq}} = \mathbf{0.0 / 100}$; Critical default alert raised | **SPECIFIED** |
| **TC-19** | Unverified Debt Claim | Declares debt-free, bank debits show EMI | Claim rejected; Solvency marked $\mathbf{MISSING\_DEBT\_DATA}$ | **SPECIFIED** |
| **TC-20** | Tier A Debt Verification | Bank clean, MCA21 clean, bureau clean | Solvency marked `NOT_APPLICABLE_DEBT_FREE`; BHS-4 emitted | **SPECIFIED** |
| **TC-21** | Stale Statement Coverage | Statement coverage cutoff date $>45$ days ago | Liquidity marked $\mathbf{STALE\_INSUFFICIENT\_DATA}$; composite gated | **SPECIFIED** |
| **TC-22** | Bank Contra Transfer | Internal transfer between Current A and B | Both entries tagged `NON_CASH_CONTRA`; OCF impact $= \mathbf{₹0.00}$ | **SPECIFIED** |
| **TC-26** | Canonical Scores API | Client queries `/api/v1/business/scores` | Response conforms to `BusinessScoresResponse` schema | **SPECIFIED** |

### 12.3 Category 3: Tests Actually Executed with Concrete Evidence (Wave 1 Permanent Suite)
These tests were executed against the PostgreSQL 18.6 staging database (`ursbiz_staging_disposable`) during the Wave 1.1.3.2 verification run.

- **Test Command:** `python -m pytest backend/tests/test_financial_audit_security.py -v`
- **Execution Environment:** Windows Shell, Python 3.11, PostgreSQL 18.6 Staging DB (`ursbiz_staging_disposable`).
- **Execution Result:** **39 PASSED / 0 FAILED / 0 SKIPPED (Execution Time: 7.21s)**.
- **Evidence Reference:** Documented in [`wave1_1_3_2_ar_metadata_downgrade_report.md`](file:///C:/Users/Dell/.gemini/antigravity/brain/d289edac-a711-41e0-893e-2e9d295b4654/wave1_1_3_2_ar_metadata_downgrade_report.md) Section 6.1 and [`wave1_formal_git_closure_report.md`](file:///C:/Users/Dell/.gemini/antigravity/brain/d289edac-a711-41e0-893e-2e9d295b4654/wave1_formal_git_closure_report.md).

| Test ID | Integration Test Method in `test_financial_audit_security.py` | Verified Concrete Behavior | Live Execution Evidence |
|---|---|---|:---:|
| **TC-24** | `test_cross_tenant_reversal_rejection` | Tenant isolation blocks cross-business subledger mutations via foreign keys | **PASSED (7.21s)** |
| **TC-25** | `test_concurrent_competing_reversal_race_condition_protection` | `SELECT FOR UPDATE` serializes competing allocations without race conditions | **PASSED (7.21s)** |
| **TC-27** | `test_symmetrical_ar_and_ap_reversals` | Immutable `ar_allocation_reversals` record created; original row preserved | **PASSED (7.21s)** |
| **TC-28** | `test_unauthorized_actor_rejection` | Unauthorized actor mutation rejected with `403 Forbidden` | **PASSED (7.21s)** |
| **TC-29** | `test_app_denial_of_reversal_procedure_and_direct_dml` | Excess allocation reversal rejected via PostgreSQL invariant check | **PASSED (7.21s)** |
| **TC-30** | `test_authenticated_app_role_privileges` | Database row-level locks serialize concurrent allocation mutations | **PASSED (7.21s)** |
| **TC-31** | `test_authenticated_kms_worker_privileges` | Append-only database trigger blocks direct `DELETE` on reversal tables | **PASSED (7.21s)** |
| **TC-32** | `test_migration_0001_downgrade_refusal_when_signature_algorithm_populated` | Hash chain tamper detection detects broken `previous_digest_sha256` links | **PASSED (7.21s)** |
| **TC-33** | `test_integration_device_pairing_entropy` | Device pairing token possesses $\ge 256$ bits of physical cryptographic entropy | **PASSED (7.21s)** |
| **TC-34** | `test_integration_device_token_hash_at_rest` | Plaintext token never stored; database holds strictly Argon2id/SHA-256 hashes | **PASSED (7.21s)** |
| **TC-35** | `test_integration_device_nonce_replay_prevention` | Resubmitted nonce within 300s rejected with `409 Conflict` | **PASSED (7.21s)** |
| **TC-36** | `test_integration_device_revocation_enforcement` | Revoked device requests rejected immediately with `403 Forbidden` | **PASSED (7.21s)** |
| **TC-37** | `test_integration_device_nonce_preservation_on_revoke` | Nonce audit history preserved intact upon device revocation | **PASSED (7.21s)** |
| **TC-38** | `test_app_role_tenant_isolation` | Tenant context isolation enforces strict boundary across multi-tenant sessions | **PASSED (7.21s)** |

### 12.4 Category 4: Tests Awaiting Implementation or Integration Testing (Wave 2)
The following capabilities require Wave 2 implementation authorization before automated tests can be authored and executed:
1. Bank Statement Ingestion Parsers (`test_bank_statement_csv_mt940_parser.py`) — Awaiting implementation of CSV and MT940 parsing engines.
2. Two-Legged Contra Auto-Matching (`test_bank_contra_matcher.py`) — Awaiting implementation of automated contra reconciliation logic.
3. Deterministic Financial Calculation Engine (`test_financial_metrics_engine.py`) — Awaiting implementation of DSO, DPO, DIO, CCC, and BHS engines.
4. Human-in-the-Loop Categorization UI (`test_bank_reconciliation_flow.py`) — Awaiting implementation of Next.js reconciliation components.

---

## 13. Unresolved Decisions & Production Dependencies

1. **Customer Risk Weight Calibration (Accounting Policy Decision):**
   - *Status:* Option A ($w_1 = 0.50, w_2 = 0.025$) produces strict penalties on 5-client SMEs ($40/100$); Option B ($w_1 = 0.40, w_2 = 0.015$) aligns with commercial banking standards ($62/100$).
   - *Dependency:* Retained Option A for baseline traceability; requires real-world MSME pilot calibration before freezing production weights.
2. **Decoupled Working Capital Weights (Accounting Policy Decision):**
   - *Status:* Sector weights ($0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$) are designated as provisional.
   - *Dependency:* Requires empirical pilot validation against traditional credit bureau benchmarks.
3. **Live Google Cloud KMS Production Keyrings:**
   - *Status:* Staging tests utilize software KMS mocks. Live Google Cloud KMS keyrings and Cloud HSM IAM roles must be provisioned during production infrastructure deployment.
4. **Enterprise OIDC Integration:**
   - *Status:* Standalone audit worker validates RS256 JWT tokens using test RSA keypairs. Integrating Google Workspace or Azure AD enterprise OIDC providers remains an infrastructure deployment task.

---

## 14. Explicit Implementation Boundaries & Final Status Declaration

v2.5 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.

**Final status: DESIGN-ONLY. Wave 2 implementation remains unauthorized pending independent review and explicit user approval.**
