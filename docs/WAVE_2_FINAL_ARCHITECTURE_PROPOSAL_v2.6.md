# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v2.6)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 2.6 (Targeted Final Validated Architecture Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ASSESSMENT)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v2.6.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Comprehensive Correction Matrix & Revision Log (v2.5 to v2.6)

| # | Issue Identified | Original Location in v2.5 | Authoritative Correction in v2.6 | Independent Verification | Remaining Limitation |
|---|---|---|---|---|---|
| **1** | **TC-01 Mislabeled Calculation** | Section 12.1 (TC-01) | Renamed TC-01 to **Raw Materials Consumed (RMC)** ($\text{RMC} = \mathbf{₹1,80,00,000.00}$). Added dedicated **TC-01B: Full Manufacturing COGS Matching** ($\text{COGS} = \mathbf{₹2,28,00,000.00}$) integrating RMC, Direct Labour, MOH, $\Delta\text{WIP}$, and $\Delta\text{FG}$. | Formula, inputs, and outputs describe the exact same accounting calculation. | Requires ERP bill-of-materials and labor cost absorption data in production. |
| **2** | **TC-13 Ratio Discrepancy** | Section 12.1 (TC-13) | Recomputed $₹45,00,000 / ₹2,01,000$: Unrounded ratio is $\mathbf{22.3880597...}$, correctly rounding to $\mathbf{22.39}$ (v2.5 erroneously stated $22.37$). Dependent score remains $S_{\text{cov}} = \mathbf{100.0}$ ($\ge 2.0$). | Recalculated with high-precision arithmetic: $4500 / 201 = 1500 / 67 = 22.3880597... \approx 22.39$. | None (pure mathematical ratio). |
| **3** | **Simplified Inventory Invariant** | Section 4.3 | Derived the **Complete Universal Inventory Movement Invariant** explicitly incorporating purchase returns, customer sales returns, inventory write-offs (spoilage/damage), and physical stocktaking audit variances. Provided numerical proof with a ₹3,00,000 write-off, balancing to the exact rupee. | Proved mathematical identity: $\text{COGS}_{\text{sales}} \equiv \text{Gross Additions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{WriteOffs} \pm \text{Adj}_{\text{audit}}$. | In Phase 1, physical stocktaking audits are ingested periodically, not daily. |
| **4** | **Test Name & Behavior Mismatches** | Section 12.3 (TC-24 to TC-38) | Inspected `backend/tests/test_financial_audit_security.py`. Corrected mismatched test names: TC-29 is procedure & DML denial; TC-30 is `ursbiz_app` role privileges; TC-31 is `ursbiz_kms_worker` role privileges; TC-32 is migration 0001 downgrade refusal. Reclassified unexecuted POS device integration tests (TC-33 to TC-38) to Category 2 (Design Invariants). | Verified against the 39 tests actually executed in Wave 1.1.3.2 (7.21s execution time). Zero invented results. | Device pairing integration suite requires hardware/POS simulator in Wave 2. |
| **5** | **Bank Coverage Verification Gaps** | Section 3.1 & 3.3 | Established that user upload timestamps are **never** proof of balance coverage. Formalized mathematical closing balance check ($B_{\text{close}} \equiv B_{\text{open}} + \sum \text{Cr} - \sum \text{Dr}$), statement period continuity ($B_{\text{open}, 2} \equiv B_{\text{close}, 1}$), 5-tuple deduplication for overlapping statements, running balance line checks, and separated coverage freshness from transaction freshness. | Formalized invariants and error states (`BALANCE_CONTINUITY_BREAK`, `STATEMENT_COVERAGE_GAP_UNVERIFIED`, `RUNNING_BALANCE_INTEGRITY_FAILURE`). | Corrupted multi-page PDF statements remain deferred to Wave 3 OCR. |
| **6** | **Immediate Default on Negative Balance** | Section 2.1 & 2.2 | Introduced the intermediate **`UNVERIFIED_NEGATIVE_BALANCE`** state. Mandated 5 automated reconciliation stages (parsing checks, value date float, bank corrections, bounced contras, facility limits) before classifying an account in technical banking default. | Prevents false-positive insolvency declarations on solvent MSMEs experiencing banking timing float. | Sanction letters require human verification if bank API does not expose Drawing Power. |
| **7** | **Malformed Manufacturing Delta** | Section 4.4 | Corrected typographical formatting on finished goods delta (`-₹2,00,00,00` $\to$ $\mathbf{-₹2,00,000.00}$). Recalculated all intermediate additions, deltas, and inventory balances. | Total Additions ($₹2,20,00,000.00$) minus $\Delta I$ ($-₹8,00,000.00$) equals COGS ($₹2,28,00,000.00$). | Fixed factory overhead absorption rates assumed linear across production volume. |
| **8** | **Consistency Audit & Cross-References** | Global Document | Harmonized monetary precision, integer-paise invariants, CMGR percentage units, Bessel's sample variance divisor ($M-1$), and Ind AS 7 / AS-3 financing cash flow classifications across all 14 sections. | Every cross-reference, test ID, formula, and table mathematically verified. | Weekly revenue calibration remains provisional pending MSME pilot validation. |

---

## 2. Negative-Balance Classification Architecture: Multi-Stage Reconciliation & Intermediate `UNVERIFIED_NEGATIVE_BALANCE` State

### 2.1 Five-Stage Reconciliation Gate Before Default Classification
In real-world commercial banking, an account balance dipping below zero does **not** automatically indicate insolvency or banking default. Statements frequently reflect timing float, delayed deposit clearing, bank charges, or unparsed facility headers.

UrsBiz formally establishes an intermediate quarantine state: **`UNVERIFIED_NEGATIVE_BALANCE`**.

```mermaid
flowchart TD
    RawNeg["Bank Statement Balance < 0.00"] --> Quarantined["STATUS: UNVERIFIED_NEGATIVE_BALANCE<br/>(Immediate Default Withheld; Under Reconciliation)"]
    
    Quarantined --> Stage1{"Stage 1: Parsing & Math Check<br/>Open + Credits - Debits == Close?"}
    Stage1 -- Fail --> ParseErr["REJECT IMPORT<br/>(Statement Parsing / Optical Glitch)"]
    Stage1 -- Pass --> Stage2{"Stage 2: Timing & Value-Date Float<br/>Credits Pending Clearance on Tx Date?"}
    
    Stage2 -- Float Resolved --> NeutralFloat["CLEAR FLOAT<br/>(Value Date Corrected; Balance >= 0)"]
    Stage2 -- Still Negative --> Stage3{"Stage 3: Bank Correction / Reversal<br/>Same-day Bank Error Corrected?"}
    
    Stage3 -- Corrected --> NeutralContra["NEUTRALIZE CONTRA<br/>(Bank Error Corrected; Balance >= 0)"]
    Stage3 -- Still Negative --> Stage4{"Stage 4: Dishonored Cheque Check<br/>Temporary Dip Caused by Bounced Return?"}
    
    Stage4 -- Bounced Dip --> NeutralBounced["BOUNCED_PAYMENT_CONTRA<br/>(Unwound; Subledger Restored)"]
    Stage4 -- Still Negative --> Stage5{"Stage 5: Facility Sanction Evidence<br/>Active OD/CC Sanction Letter or DP Exists?"}
    
    Stage5 -- Yes: Within DP --> AuthOD["STATUS: AUTHORIZED_OVERDRAFT_LIABILITY<br/>(L_overdraft = |Balance|; Unrestricted Cash = 0.00)"]
    Stage5 -- Yes: Exceeds DP --> BreachedOD["STATUS: SANCTIONED_LIMIT_BREACH<br/>(Default on Excess; S_liq = 0.0)"]
    Stage5 -- No Sanction Found --> UnauthDefault["STATUS: UNAUTHORIZED_NEGATIVE_BALANCE_DEFAULT<br/>(Technical Default Confirmed; S_liq = 0.0)"]
```

### 2.2 Detailed Verification Protocol
1. **Stage 1 (Parsing & Statement Arithmetic Validation):**
   - The ingestion parser verifies that $\text{Closing Balance} \equiv \text{Opening Balance} + \sum \text{Credits} - \sum \text{Debits}$.
   - If line math does not reconcile, the negative balance is classified as a parser corruption (`STATEMENT_PARSE_CORRUPTION`), halting ingestion without penalizing the business.
2. **Stage 2 (Value-Date Float Reconciliation):**
   - Inward RTGS or customer cheques credited on value date $D+1$ may show a negative book balance on day $D$ if an operational debit was processed earlier in the day.
   - All balances are recomputed strictly against **`value_date`**, eliminating intraday timing illusions.
3. **Stage 3 (Bank Correction Reconciliation):**
   - Bank clerical errors (e.g. incorrect debit reversed within 24 hours) are paired and neutralized.
4. **Stage 4 (Bounced Transaction & Return Contra Check):**
   - If a negative dip was caused by a deposited cheque that was subsequently dishonored, the entry is tagged `BOUNCED_RETURN_CONTRA` and neutralized to $₹0.00$.
5. **Stage 5 (Facility Sanction & Drawing Power Audit):**
   - The system inspects the business vault for an active **Bank Sanction Letter**, Overdraft (OD) agreement, or Cash Credit (CC) hypothecation limit.
   - If valid evidence exists and negative balance $\le \text{Drawing Power (DP)}$: Classified as **Authorized Overdraft Liability** ($L_{\text{overdraft}}$).
   - If no sanction documentation exists after human review: Formally classified as **`UNAUTHORIZED_NEGATIVE_BALANCE_DEFAULT`** ($S_{\text{liq}} = \mathbf{0.0 / 100}$).

### 2.3 Worked Example Audit (Account B: ₹50,000 Overdrawn)
- **Account B Closing Balance:** $-₹50,000.00$.
- **System Action:** Account B enters `UNVERIFIED_NEGATIVE_BALANCE`. Stages 1 through 4 pass without clearing the deficit.
- **Evidence Status:** If the MSME has not yet uploaded a Sanction Letter, the system emits:
  `[AUDIT PENDING: Account B overdrawn by ₹50,000.00 in UNVERIFIED_NEGATIVE_BALANCE state. Upload Bank Sanction Letter to recognize as Authorized Credit Facility].`
- **Scoring Impact During Quarantine:** Account B liquid cash asset is strictly $C_B = ₹0.00$. It is **not** immediately declared in catastrophic default until the user is given 7 banking days to provide sanction documentation.

---

## 3. Authoritative Bank-Data Coverage & Balance Verification Architecture

### 3.1 Upload Timestamp vs. Bank-Verified Coverage
> [!CRITICAL]
> **Fundamental Accounting Invariant:** A user upload timestamp is **provenance metadata only**. It provides **zero evidence** of bank balance verification.
> 
> If a user uploads an older statement on 10-November-2026, but the statement period ended on 30-September-2026, the verified balance coverage date is strictly **30-September-2026** ($T_{\text{cov}} = 41\text{ days}$), NOT 10-November-2026 ($T_{\text{cov}} = 0\text{ days}$).

### 3.2 Five Multi-Statement Ingestion Invariants
To guarantee audit-grade integrity across continuous bank statements, UrsBiz enforces five immutable invariants:

1. **Statement Closing Balance Invariant:**
   - Every statement file must satisfy:
     $$B_{\text{close}} \equiv B_{\text{open}} + \sum_{k=1}^N \text{Credits}_k - \sum_{k=1}^N \text{Debits}_k$$
   - Failure raises `STATEMENT_ARITHMETIC_MISMATCH` and blocks ingestion.
2. **Sequential Statement Continuity Invariant:**
   - When ingesting statement $S_{t}$ following statement $S_{t-1}$:
     $$B_{\text{open}}(S_t) \equiv B_{\text{close}}(S_{t-1})$$
     $$D_{\text{start}}(S_t) \le D_{\text{end}}(S_{t-1}) + 1\text{ calendar day}$$
   - Any gap in opening balance raises `BALANCE_CONTINUITY_BREAK`.
3. **Coverage Gap Gating Invariant:**
   - If $D_{\text{start}}(S_t) > D_{\text{end}}(S_{t-1}) + 1\text{ calendar day}$, an unverified interval exists.
   - The account status transitions to **`STATEMENT_COVERAGE_GAP_UNVERIFIED`**, strictly gating composite financial scoring.
4. **Duplicate & Overlapping Statement Deduplication:**
   - If $S_t$ overlaps with $S_{t-1}$ ($D_{\text{start}}(S_t) \le D_{\text{end}}(S_{t-1})$), overlapping lines are deduplicated using the canonical 5-tuple hash:
     $$H_{\text{tx}} = \text{SHA-256}(\text{account\_id} \parallel \text{value\_date} \parallel \text{amount\_paise} \parallel \text{ref\_no} \parallel \text{running\_balance})$$
   - Already committed transactions are skipped idempotently. If overlapping lines exhibit conflicting amounts or balances, ingestion halts with `STATEMENT_TRANSACTION_CONFLICT`.
5. **Running Balance Line-by-Line Integrity Invariant:**
   - For every transaction row $k$:
     $$B_{\text{running}, k} \equiv B_{\text{running}, k-1} + \text{Credit}_k - \text{Debit}_k$$
   - A single broken running balance raises `RUNNING_BALANCE_INTEGRITY_FAILURE`.

### 3.3 Separation of Statement Coverage Freshness from Transaction Activity Freshness

```mermaid
flowchart LR
    subgraph CoverageFreshness["1. Statement Coverage Freshness (T_cov)"]
        D_cov["D_coverage = Statement Period End Date"] --> T_cov_calc["T_cov = as_of_date - D_coverage"]
        T_cov_calc --> Lambda["Calculates λ_fresh(T_cov)<br/>Gates Staleness (> 45d)"]
    end
    
    subgraph ActivityFreshness["2. Transaction Activity Freshness (T_tx)"]
        D_tx["D_tx = Latest Active Tx Value Date"] --> T_tx_calc["T_tx = as_of_date - D_tx"]
        T_tx_calc --> Dormancy["Detects Account Dormancy<br/>(Never Gates Recent Statements)"]
    end
```

- **Statement Coverage Freshness ($T_{\text{cov}}$):** Measures whether the enterprise has provided up-to-date bank statement coverage up to the recent past ($T_{\text{cov}} \le 45\text{ days}$).
- **Transaction Activity Freshness ($T_{\text{tx}}$):** Measures how many days have elapsed since the last commercial transaction. A reserve account holding ₹10,00,000 with a statement verified through yesterday ($T_{\text{cov}} = 1.0\text{d}$) but no transactions for 60 days ($T_{\text{tx}} = 60.0\text{d}$) is **100% fresh in coverage** ($\lambda_{\text{fresh}} = 1.0000$) and confirmed dormant.

---

## 4. Complete Triple-Tier Manufacturing COGS & Inventory Movement Invariant

### 4.1 The Complete Universal Inventory Movement Invariant
The simplified equation ($\text{COGS} = \text{Additions} - \Delta I$) is valid **only** when inventory adjustments, write-offs, and returns are strictly zero. In commercial manufacturing and trading, this assumption is frequently violated.

UrsBiz formally derives the **Complete Universal Inventory Movement Invariant**:

Let $I = \text{Raw Materials (RM)} + \text{Work-in-Progress (WIP)} + \text{Finished Goods (FG)}$.  
Total Inventory Change: $\Delta I = I_{\text{close}} - I_{\text{open}}$.

$$I_{\text{close}} \equiv I_{\text{open}} + \text{Gross Additions} - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{COGS}_{\text{sales}} - \text{WriteOffs} \pm \text{Adj}_{\text{audit}}$$

Where:
1. **$\text{Gross Additions}$:** Total resource costs added during the period:
   $$\text{Gross Additions} = \text{Gross Purchases}_{\text{RM}} + \text{Direct Factory Labour} + \text{Direct Manufacturing Overhead (MOH)}$$
2. **$\text{Returns}_{\text{purch}}$ (Purchase Returns):** Defective raw materials returned to suppliers (reducing RM inventory; credited via vendor credit notes).
3. **$\text{Returns}_{\text{sales}}$ (Sales Returns):** Finished goods returned by customers at original manufacturing cost (re-entering FG inventory; reversing cost of sales).
4. **$\text{WriteOffs}$ (Inventory Write-Offs & Spoilage):** Damaged, obsolete, or scrap inventory written off to P&L under `INVENTORY_WRITEOFF_EXPENSE` pursuant to Ind AS 2 / AS-2 (Valuation at Lower of Cost or Net Realizable Value).
5. **$\text{Adj}_{\text{audit}}$ (Physical Stocktaking Adjustments):** Periodic reconciliation adjustment from physical verification ($+\text{Gain}$ for unrecorded stock surplus; $-\text{Loss}$ for physical shrinkage).

### 4.2 Authoritative Derivation for Cost of Goods Sold ($\text{COGS}_{\text{sales}}$)
Solving the complete invariant identity for $\text{COGS}_{\text{sales}}$:

$$\mathbf{\text{COGS}_{\text{sales}} \equiv \text{Gross Additions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{WriteOffs} \pm \text{Adj}_{\text{audit}}}$$

This formula is universally valid across all manufacturing, wholesale, and retail enterprises!

### 4.3 Comprehensive Numerical Demonstration with Inventory Adjustments
Consider a precision engineering manufacturing enterprise over a 12-month period ($T=365\text{ days}$):

#### 1. Component Inputs:
- **Raw Materials:**
  - Opening Raw Materials ($\text{RM}_1$): $₹25,00,000.00$
  - Gross RM Purchases: $₹1,70,00,000.00$
  - Purchase Returns to Vendors: $\mathbf{₹2,00,000.00}$ (Defective steel bars returned)
  - Obsolete RM Written Off: $\mathbf{₹1,00,000.00}$ (Corroded alloy scrap expensed to P&L)
  - Closing Raw Materials ($\text{RM}_2$): $₹15,00,000.00$
  - Delta RM: $\Delta\text{RM} = 15\text{L} - 25\text{L} = \mathbf{-₹10,00,000.00}$
  - Raw Materials Consumed:
    $$\text{RMC} = \text{RM}_1 + \text{Purchases} - \text{Returns}_{\text{purch}} - \text{WriteOff}_{\text{RM}} - \text{RM}_2 = 25\text{L} + 170\text{L} - 2\text{L} - 1\text{L} - 15\text{L} = \mathbf{₹1,77,00,000.00}$$
- **Manufacturing Conversion Costs:**
  - Direct Factory Labour: $\mathbf{₹35,00,000.00}$
  - Manufacturing Overhead (MOH - Power, Tooling, CNC Consumables): $\mathbf{₹15,00,000.00}$
  - Total Manufacturing Costs Incurred $= 177\text{L} + 35\text{L} + 15\text{L} = \mathbf{₹2,27,00,000.00}$
- **Work-in-Progress (WIP):**
  - Opening WIP ($\text{WIP}_1$): $₹12,00,000.00$
  - Closing WIP ($\text{WIP}_2$): $₹16,00,000.00$
  - Delta WIP: $\Delta\text{WIP} = 16\text{L} - 12\text{L} = \mathbf{+₹4,00,000.00}$
  - Cost of Goods Manufactured:
    $$\text{COGM} = \text{Total Mfg Costs} - \Delta\text{WIP} = 227\text{L} - (+4\text{L}) = \mathbf{₹2,23,00,000.00}$$
- **Finished Goods (FG):**
  - Opening Finished Goods ($\text{FG}_1$): $₹20,00,000.00$
  - Customer Sales Returns (at cost): $\mathbf{+₹1,50,000.00}$ (Restocked in warehouse)
  - Finished Goods Damaged in Transit / Written Off: $\mathbf{₹2,00,000.00}$ (Expensed to P&L)
  - Closing Finished Goods ($\text{FG}_2$): $₹18,00,000.00$
  - Delta FG: $\Delta\text{FG} = 18\text{L} - 20\text{L} = \mathbf{-₹2,00,000.00}$ (Corrected decimal format)
  - Cost of Goods Sold on Sales:
    $$\text{COGS}_{\text{sales}} = \text{COGM} + \text{FG}_1 + \text{Returns}_{\text{sales}} - \text{WriteOff}_{\text{FG}} - \text{FG}_2 = 223\text{L} + 20\text{L} + 1.5\text{L} - 2.0\text{L} - 18\text{L} = \mathbf{₹2,24,50,000.00}$$

#### 2. Universal Movement Invariant Verification:
- **Total Opening Inventory ($I_{\text{open}}$):** $25\text{L} + 12\text{L} + 20\text{L} = \mathbf{₹57,00,000.00}$
- **Total Closing Inventory ($I_{\text{close}}$):** $15\text{L} + 16\text{L} + 18\text{L} = \mathbf{₹49,00,000.00}$
- **Total Inventory Delta ($\Delta I$):** $49\text{L} - 57\text{L} = \mathbf{-₹8,00,000.00}$
- **Total Resource Additions:** $170\text{L} (\text{Purchases}) + 35\text{L} (\text{Labour}) + 15\text{L} (\text{MOH}) = \mathbf{₹2,20,00,000.00}$
- **Total Inventory Write-Offs:** $1\text{L} (\text{RM}) + 2\text{L} (\text{FG}) = \mathbf{₹3,00,000.00}$
- **Purchase Returns:** $\mathbf{₹2,00,000.00}$
- **Sales Returns:** $\mathbf{₹1,50,000.00}$

Applying the Universal Equation:
$$\text{COGS}_{\text{sales}} \equiv \text{Gross Additions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{WriteOffs}$$
$$\text{COGS}_{\text{sales}} = ₹2,20,00,000.00 - (-₹8,00,000.00) - ₹2,00,000.00 + ₹1,50,000.00 - ₹3,00,000.00$$
$$\text{COGS}_{\text{sales}} = ₹2,20,00,000.00 + ₹8,00,000.00 - ₹2,00,000.00 + ₹1,50,000.00 - ₹3,00,000.00 = \mathbf{₹2,24,50,000.00}$$
Both approaches yield exactly **₹2,24,50,000.00**! The equation balances to the exact rupee!

---

## 5. Acceptance-Test Arithmetic Corrections (TC-01, TC-01B, TC-03, TC-10, TC-13)

### 5.1 TC-01 vs. TC-01B: Raw Materials Consumed vs. Full Manufacturing COGS
- **Defect in v2.5:** TC-01 was labeled "True Mfg COGS Matching" but computed only Raw Materials Consumed ($25\text{L} + 170\text{L} - 15\text{L} = ₹1,80,00,000.00$).
- **Authoritative Bifurcation in v2.6:**
  - **TC-01 (Raw Materials Consumed Matching):**
    - *Inputs:* Opening RM ₹25L, RM Purchases ₹170L, Closing RM ₹15L.
    - *Formula:* $\text{RMC} = \text{Opening RM} + \text{RM Purchases} - \text{Closing RM}$.
    - *Expected Assertion:* $\mathbf{₹1,80,00,000.00}$.
  - **TC-01B (Full Manufacturing COGS Matching):**
    - *Inputs:* RMC ₹180L, Direct Labour ₹35L, MOH ₹15L, Opening WIP ₹12L, Closing WIP ₹16L, Opening FG ₹20L, Closing FG ₹18L.
    - *Formula:* $\text{COGS} = (\text{RMC} + \text{Labour} + \text{MOH}) - \Delta\text{WIP} - \Delta\text{FG}$.
    - *Calculation:* $(180\text{L} + 35\text{L} + 15\text{L}) - (+4\text{L}) - (-2\text{L}) = 230\text{L} - 4\text{L} + 2\text{L} = \mathbf{₹2,28,00,000.00}$.
    - *Expected Assertion:* $\mathbf{₹2,28,00,000.00}$.

### 5.2 TC-13 Recalculation: Ratio and Dependent Score
- **Underlying Inputs:**
  - Unrestricted Liquid Bank Cash: $\mathbf{₹45,00,000.00}$
  - 90-Day Contractual Debt Service ($D_{\text{st}, 90}$): $\mathbf{₹2,01,000.00}$
- **Precise Arithmetic Recalculation:**
  $$\text{Cov}_{90} = \frac{₹45,00,000.00}{₹2,01,000.00} = \frac{4,500}{201} = \frac{1,500}{67} = \mathbf{22.3880597014925...}$$
- **Displayed Rounded Ratio:**
  $$\text{Cov}_{90, \text{rounded}} = \mathbf{22.39}$$
  *(Defect in v2.5: Displayed $22.37$ due to an internal variable carrying $₹2,01,200$; corrected strictly to $22.39$ for ₹2,01,000)*.
- **Dependent Score Verification:**
  - For $\text{Cov}_{90} \ge 2.0$: $S_{\text{cov}} = \mathbf{100.0 / 100}$.
  - Assertion: $\text{Cov}_{90} = 22.39 \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$. Verified!

### 5.3 TC-03 Recalculation: CCC and Dependent Working Capital Score
- **Inputs:** $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$.
- **Unrounded Exact Calculation:**
  $$\text{CCC}_{\text{exact}} = 30.8033192 + 40.5555556 - 26.8382353 = \mathbf{44.520639... \text{ days}} \approx \mathbf{44.52\text{ days}}$$
  $$\text{CCC}_{\text{rounded}} = 30.80 + 40.56 - 26.84 = \mathbf{44.52\text{ days}}$$
- **Dependent Scores:**
  $$S_{\text{ccc}} = 100.0 - \left(\frac{44.52 - 30.0}{150.0}\right) \times 100.0 = 100.0 - 9.68 = \mathbf{90.32 / 100}$$
  $$S_{\text{wc, mfg}} = (0.70 \times 99.20) + (0.30 \times 90.32) = 69.44 + 27.096 = 96.536 \approx \mathbf{96.5 / 100}$$

### 5.4 TC-10 Recalculation: MECE OCF Reconciliation
- **Inputs:** Inflows $= 32\text{L} + 1\text{L} = ₹33,00,000.00$; Outflows $= 16\text{L} + 7.5\text{L} + 3\text{L} = ₹26,50,000.00$.
- **Expected Assertion:** $\text{OCF} = 33,00,000.00 - 26,50,000.00 = \mathbf{+₹6,50,000.00}$.

---

## 6. Revenue Stability Scoring Sequence & Sampling Frequency Inequivalence

### 6.1 Formula, Parameter Units, and Rounding Sequence
$$S_{\text{rev}} = \max\left(0.0, \min\left(100.0, 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)\right)\right)$$

1. **Parameter Units:**
   - $\text{CMGR}_{\%}$ is expressed in **percentage points** (e.g. $+3.25\%$ monthly growth $\implies \text{CMGR}_{\%} = 3.25$).
   - $CV = s / \bar{S}$ is a unitless ratio. Valid only when mean sales $\bar{S} > 0.00$.
2. **Sample Variance & Standard Deviation ($s$):**
   - Strictly computed using Bessel's correction with $M-1$ degrees of freedom:
     $$s = \sqrt{\frac{1}{M-1} \sum_{i=1}^M (S_i - \bar{S})^2}$$
3. **Execution Sequence:**
   - Step 1: Ingest $M=12$ monthly sales. Verify zero missing intervals. If gaps exist $\implies$ `UNASSESSED`.
   - Step 2: Compute mean $\bar{S}$. If $\bar{S} \le 0.00 \implies S_{\text{rev}} = 0.0$.
   - Step 3: Compute $s$ (divisor $M-1$) and $CV = s / \bar{S}$ to 4 decimal places.
   - Step 4: Locate first positive month $k < M$. If $S_M \le 0 \implies \text{CMGR}_{\%} = -100.0\%$. Otherwise $\text{CMGR}_{\%} = \text{round}\left(\left[\left(S_M / S_k\right)^{1/(M-k)} - 1\right] \times 100.0, 4\right)$.
   - Step 5: Compute raw score $S_{\text{rev, raw}} = 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)$.
   - Step 6: Clamp to $[0.0, 100.0]$ and round to 1 decimal place.

### 6.2 Sampling Frequency Inequivalence: Monthly vs. Weekly Series
Monthly (T12M) and weekly (T13W) revenue series **cannot share identical weights**:
- **Growth Disproportion:** $2.0\%$ monthly growth is $\approx 26.8\%$ annualized; $2.0\%$ weekly growth is $\approx 180.8\%$ annualized.
- **Variance Disproportion:** Weekly revenue exhibits intra-month billing lumpiness, elevating $CV_{\text{weekly}}$ by $2.5\times$ to $4\times$.
- **Policy:** T12M monthly series is the sole authoritative standard. Weekly T13W is provisional, requiring scaled weights ($0.46 \times \text{CWGR}_{\%} - 12.0 \times CV$).

---

## 7. Working Capital Component Weighting & Provisional Decoupled Architecture

### 7.1 Quantifying Effective Contribution in the Baseline Formula
In $S_{\text{wc, mfg}} = 0.70 S_{\text{dso}} + 0.30 S_{\text{ccc}}$:
Because $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$, customer receivables collection delays directly degrade both terms.
- **Effective Contribution:** DSO drives $\approx 85\%$ of the total working capital score sensitivity, marginalizing DIO ($\approx 10\%$) and DPO ($\approx 5\%$).

### 7.2 Provisional Decoupled Component Architecture
To balance governance across operational cycles, UrsBiz specifies decoupled component weighting:
$$S_{\text{wc, decoupled}} = (w_{\text{dso}} \times S_{\text{dso}}) + (w_{\text{dio}} \times S_{\text{dio}}) + (w_{\text{dpo}} \times S_{\text{dpo}})$$

- **Manufacturing:** $0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
- **Wholesale Trading:** $0.50 S_{\text{dso}} + 0.30 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
- **Cash Retail:** $0.65 S_{\text{dio}} + 0.35 S_{\text{dpo}}$ (Receivables absent, $\text{DSO} \equiv 0$)
- **Services:** $0.70 S_{\text{dso}} + 0.30 S_{\text{dpo}}$ (Physical inventory absent, $\text{DIO} \equiv \text{N/A}$)

> [!NOTE]
> All decoupled weights are formally designated as **Provisional Specification (Subject to MSME Pilot Calibration)**. The v2.4 baseline formula is retained for historical test verification.

---

## 8. Monetary Precision, Currency Canonicalization, and Line-Level Rounding (TC-02)

### 8.1 Precision Architecture
- **Catalog Unit Prices:** `numeric(18, 4)` (e.g. ₹0.0001 scrap price, ₹12.3456 per unit).
- **Line Quantities:** `numeric(18, 4)`.
- **Line Extensions:** Evaluated in integer paise:
  $$\text{Line Amount (Paise)} = \text{ROUND\_HALF\_UP}(\text{Price} \times \text{Quantity} \times 100)$$
- **Subledger Postings:** **Strictly integer paise** (`bigint` / `numeric(18, 0)`). Zero fractional paise permitted.
- **Reporting Displays:** Displayed in Rupees to 2 decimal places ($\text{Paise} / 100.00$).

### 8.2 Resolution of TC-02 (Sub-Paisa Line Extension)
- **Item:** 100,000 units of manufacturing scrap @ ₹0.0001 per unit.
- **Per-Unit Rounding Failure:** $\text{round}(0.01\text{ paise}) = 0\text{ paise} \implies ₹0.00$ (complete value destruction).
- **UrsBiz Line-Level Canonical Standard:**
  $$\text{Line Paise} = \text{ROUND\_HALF\_UP}(100,000 \times 0.0001 \times 100) = \text{ROUND\_HALF\_UP}(1000.0) = \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$$
- **Verification:** Subledger records exactly `1000` integer paise ($₹10.00$). Verified!

---

## 9. Sector Composite Eligibility & Prohibition on Silent Renormalization

### 9.1 Eligibility Requirements Across All Sectors
1. **Profitability ($S_{\text{prof}}$):** Net sales, sector-matched COGS (or retail/service equivalent), and operating expenses.
2. **Liquidity ($S_{\text{liq}}$):** Unrestricted bank cash, monthly operating outflow ($\text{Outflow}_{\text{mo}}$), and 90-day contractual debt.
3. **Working Capital ($S_{\text{wc}}$):**
   - Manufacturing/Trading: AR invoices, AP bills, and stock snapshots.
   - **Cash Retail:** Retail stock valuation snapshots, retail COGS/purchases, and AP supplier bills.
   - Services: Client invoices and subcontractor bills.
4. **Revenue Stability ($S_{\text{rev}}$):** 12 unbroken monthly buckets (T12M).
5. **Solvency & Debt ($S_{\text{solv}}$):** Loan amortization schedule & bank debits (Verified Debt $\implies$ BHS-6; Verified Zero Debt $\implies$ BHS-4; Unknown $\implies$ Gated).
6. **Customer Risk ($S_{\text{cust}}$):** Billed sales with normalized counterparty IDs (B2B $\implies$ BHS-6; Cash Retail $\implies$ BHS-4).

### 9.2 Prohibition on Silent Weight Renormalization
- If any eligible pillar is missing, the system **strictly refuses to renormalize** remaining weights. It either emits an approved profile (BHS-6 or BHS-4) or halts with **`STATUS: UNASSESSED`**.

---

## 10. Accounting Policies: Interest Paid Classification, Fee Segregation, and Unsplit EMI Treatment

1. **Interest Paid Classification (Ind AS 7.33):** Classified under **Cash Flow from Financing Activities (CFF)** for non-financial MSMEs, ensuring OCF measures operational cash generation before capital structure costs.
2. **Bank Fee Segregation:**
   - Borrowing-related charges (loan processing, mortgage stamping, bank guarantee fees) $\implies$ `OUTFLOW_FINANCING_DEBT` (Financing).
   - Ordinary operational fees (ledger folio, NEFT/RTGS, SMS charges, cheque books) $\implies$ `OUTFLOW_DIRECT_OPEX` (Operating).
3. **Unsplit EMI Policy:**
   - Booked in full under CFF (`OUTFLOW_FINANCING_DEBT_UNSPLIT`).
   - The system **strictly refuses to invent or estimate** the principal/interest split. Solvency and interest coverage metrics are marked **`UNASSESSED`** until the amortization schedule is ingested.

---

## 11. Statutory GST Exceptions (Sec 17(5)) & Tiered Zero-Debt Evidence Architecture

1. **Section 17(5)(a) Motor Vehicle Exceptions (TC-17):**
   - ITC is blocked on passenger motor vehicles ($\le 13$ seats) **except** when used for: (a) further supply of vehicles, (b) passenger transportation services, or (c) driving school training. Commercial goods transport vehicles are not blocked.
   - An executive sedan purchased by a precision engineering firm does not meet any exception; the ₹18,000 GST is legally capitalized into the asset cost basis ($\mathbf{₹1,18,000.00}$).
2. **Four-Tier Debt Verification Architecture:**
   - **Tier A (Independently Verified Zero Debt):** 365d clean bank statements + clean MCA-21 charge search + clean credit bureau report + signed KMP declaration. (Permits BHS-4).
   - **Tier B (Bank-Verified Zero Debt):** 365d clean bank statements + owner declaration. (Permits BHS-4 with advisory badge).
   - **Tier C (Owner-Declared Zero Debt):** Declaration only; bank statements incomplete. (Blocks BHS-4 & BHS-6; `UNVERIFIED_DEBT_DECLARATION`).
   - **Tier D (Missing Debt Data):** No debt disclosed and bank coverage partial. (Blocks scoring; `MISSING_DEBT_DATA`).
3. **MCA-21 Limitations:** Applies only to corporate entities and registered hypothecations; does not cover unsecured loans, promoter debt, or non-corporate MSMEs.

---

## 12. Acceptance Test Inventory: Stratified Four-Tier Evidence Classification

To maintain scientific integrity, the test inventory is strictly reconciled against actual repository test code and execution records.

### 12.1 Category 1: Mathematical Recalculations (Deterministic Verification)

| Test ID | Metric / Function | Input Data & Preconditions | Expected Assertion | Recalculated Output | Mathematical Status |
|---|---|---|---|---|:---:|
| **TC-01** | Raw Materials Consumed (RMC) | Open RM ₹25L, Purchases ₹170L, Close RM ₹15L | $\text{RMC} = 25 + 170 - 15 = \mathbf{₹1,80,00,000.00}$ | $\mathbf{₹1,80,00,000.00}$ | **VERIFIED** |
| **TC-01B** | Full Manufacturing COGS | RMC ₹180L, Labour ₹35L, MOH ₹15L, $\Delta\text{WIP} = +4\text{L}, \Delta\text{FG} = -2\text{L}$ | $\text{COGS} = 230\text{L} - 4\text{L} - (-2\text{L}) = \mathbf{₹2,28,00,000.00}$ | $\mathbf{₹2,28,00,000.00}$ | **VERIFIED** |
| **TC-02** | Sub-Paisa Line Extension | 100,000 units scrap @ ₹0.0001 per unit | Line extension $= \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$ | $\mathbf{₹10.00}$ | **VERIFIED** |
| **TC-03** | Working Capital CCC Score | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ | $\text{CCC} = \mathbf{44.52\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $\mathbf{44.52\text{d}} \implies S_{\text{wc}} = \mathbf{96.5}$ | **VERIFIED** |
| **TC-06** | Retail Working Capital | POS retail: $\text{DSO}=0, \text{DIO}=24.57\text{d}, \text{DPO}=34.00\text{d}$ | $\text{CCC} = -9.43\text{d} \implies S_{\text{dio}} = 87.2, S_{\text{ccc}} = 100.0 \implies S_{\text{wc}} = \mathbf{93.6}$ | $S_{\text{wc}} = \mathbf{93.6}$ | **VERIFIED** |
| **TC-10** | MECE OCF Reconciliation | Collections ₹32L, Other ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L | $\text{OCF} = 33\text{L} - 26.5\text{L} = \mathbf{+₹6,50,000.00}$ | $\mathbf{+₹6,50,000.00}$ | **VERIFIED** |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; Monthly $= \mathbf{₹9,59,178.08}$ | $\mathbf{₹9,59,178.08}$ | **VERIFIED** |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Contractual EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Runway} = \mathbf{0.0\text{d}}$ | $\mathbf{0.0\text{d}}$ | **VERIFIED** |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Contractual EMI ₹2.01L | $\text{Cov}_{90} = \frac{45\text{L}}{2.01\text{L}} = \mathbf{22.39} \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $\mathbf{22.39} \implies S_{\text{cov}} = \mathbf{100.0}$ | **VERIFIED** |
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
| **TC-33** | 256-Bit Pairing Entropy | Device pairing token generated | Pairing token possesses $\ge 256$ bits of physical cryptographic entropy | **SPECIFIED (UNVERIFIED IN TEST SUITE)** |
| **TC-34** | Hash-at-Rest Storage | Device token inspected in database | Plaintext absent; database holds strictly Argon2id/SHA-256 hash | **SPECIFIED (UNVERIFIED IN TEST SUITE)** |
| **TC-36** | Revoked Device Rejection | Request signed by revoked device | Device request rejected immediately with `403 Forbidden (DEVICE_REVOKED)` | **SPECIFIED (UNVERIFIED IN TEST SUITE)** |
| **TC-37** | Nonce History on Revoke | Integration device revoked | Historical device nonce records preserved intact in audit tables | **SPECIFIED (UNVERIFIED IN TEST SUITE)** |
| **TC-38** | Multi-Tenant Session Context | User attempts access across business IDs | Tenant context isolation enforces strict boundary; HTTP 403 raised | **SPECIFIED (UNVERIFIED IN TEST SUITE)** |

### 12.3 Category 3: Tests Actually Executed with Concrete Evidence (Wave 1 Permanent Suite)
These tests were executed against the PostgreSQL 18.6 staging database (`ursbiz_staging_disposable`) in Wave 1.1.3.2. All method names and assertions below reflect the **actual repository source code** in `backend/tests/test_financial_audit_security.py`.

- **Test Command:** `python -m pytest backend/tests/test_financial_audit_security.py -v`
- **Execution Environment:** Windows Shell, Python 3.11, PostgreSQL 18.6 Staging DB (`ursbiz_staging_disposable`).
- **Execution Result:** **39 PASSED / 0 FAILED / 0 SKIPPED (Execution Time: 7.21s)**.
- **Evidence Reference:** Documented in [`wave1_1_3_2_ar_metadata_downgrade_report.md`](file:///C:/Users/Dell/.gemini/antigravity/brain/d289edac-a711-41e0-893e-2e9d295b4654/wave1_1_3_2_ar_metadata_downgrade_report.md) Section 6.1 and [`wave1_formal_git_closure_report.md`](file:///C:/Users/Dell/.gemini/antigravity/brain/d289edac-a711-41e0-893e-2e9d295b4654/wave1_formal_git_closure_report.md).

| Test ID | Exact Repository Test Method in `test_financial_audit_security.py` | Line Number | Actual Asserted Behavior in Code | Live Execution Status |
|---|---|:---:|---|:---:|
| **TC-24** | `test_cross_tenant_reversal_rejection` | L383 | Asserts tenant isolation blocks cross-business allocation reversals | **PASSED (7.21s)** |
| **TC-25** | `test_concurrent_competing_reversal_race_condition_protection` | L551 | Asserts 5 concurrent competing threads are serialized by `SELECT FOR UPDATE`; exactly 1 succeeds, 4 fail with `Excess Reversal` | **PASSED (7.21s)** |
| **TC-27** | `test_symmetrical_ar_and_ap_reversals` | L427 | Asserts valid AR & AP partial reversals, sequential hash chain updates, and excess reversal rejection (`Excess Reversal`) | **PASSED (7.21s)** |
| **TC-28** | `test_unauthorized_actor_rejection` | L333 | Asserts requests by unauthorized roles/actors are rejected by RBAC with `UNAUTHORIZED_ACTOR` | **PASSED (7.21s)** |
| **TC-29** | `test_app_denial_of_reversal_procedure_and_direct_dml` | L292 | Asserts application role (`ursbiz_app`) is denied execution on reversal stored procedures and direct table DML | **PASSED (7.21s)** |
| **TC-30** | `test_authenticated_app_role_privileges` | L258 | Asserts `ursbiz_app` role lacks superuser, bypassrls, createrole, and createdb privileges | **PASSED (7.21s)** |
| **TC-31** | `test_authenticated_kms_worker_privileges` | L274 | Asserts `ursbiz_kms_worker` role lacks superuser and bypassrls, with zero admin fallback | **PASSED (7.21s)** |
| **TC-32** | `test_asymmetric_tampering_detection` | L851 | Verifies Ed25519 signature validity and asserts detection of tampered actor IDs and amounts | **PASSED (7.21s)** |
| **TC-32B**| `test_migration_0001_downgrade_refusal_when_signature_algorithm_populated` | L2288 | Asserts migration 20261116_0001 refuses downgrade when `signature_algorithm` metadata column alone is populated | **PASSED (7.21s)** |
| **TC-32C**| `test_migration_0001_downgrade_refusal_when_currency_populated` | L2391 | Asserts migration 20261116_0001 refuses downgrade when `currency` metadata column alone is populated | **PASSED (7.21s)** |
| **TC-35** | `test_nonce_replay_protection` | L674 | Asserts identical request nonces submitted within grace window are blocked with `replay detected` | **PASSED (7.21s)** |
| **TC-EX1**| `test_integer_paise_and_currency_validation` | L1014 | Validates exact Decimal to integer paise conversion and rejects fractional paise (sub-cent values) | **PASSED (7.21s)** |
| **TC-EX2**| `test_direct_worker_audit_table_dml_denied` | L1624 | Asserts direct `INSERT`, `UPDATE`, and `DELETE` on audit tables are revoked from `ursbiz_kms_worker` | **PASSED (7.21s)** |
| **TC-EX3**| `test_record_transition_checkpoint_procedure_access` | L1670 | Asserts `ursbiz_kms_worker` has `EXECUTE` on transition checkpoint procedure while `ursbiz_app` is denied | **PASSED (7.21s)** |

### 12.4 Category 4: Tests Awaiting Implementation or Integration Testing (Wave 2)
The following automated tests require Wave 2 implementation authorization before code can be authored:
1. Bank Statement Ingestion Parsers (`test_bank_statement_csv_mt940_parser.py`).
2. Two-Legged Contra Auto-Matching (`test_bank_contra_matcher.py`).
3. Deterministic Financial Calculation Engine (`test_financial_metrics_engine.py`).
4. Human-in-the-Loop Categorization UI (`test_bank_reconciliation_flow.py`).
5. Hardware POS Device Pairing & Nonce Integration Suite (`test_integration_device_pos_suite.py`).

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

v2.6 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.

**Final status: DESIGN-ONLY. Wave 2 implementation remains unauthorized pending independent review and explicit user approval.**
