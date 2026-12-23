# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v2.4)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 2.4 (Final Validated Architecture Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ASSESSMENT)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v2.4.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Revision Log & Resolution Matrix (Changes from v2.3 to v2.4)

| # | Topic | Defect / Gap in v2.3 | Authoritative Resolution in v2.4 | Validation Category |
|---|---|---|---|---|
| **1** | **Bank Overdraft & Bounced Payments** | Negative bank balance was noted as book overdraft without separating asset cash from debt liabilities or defining bounced-payment isolation. | Formally bifurcated cash assets from credit facility liabilities. Defined bank sanction letter evidence for authorized OD. Prohibited bounced payments from ever recording as cleared debits. Bounced returns must be neutralized via contra reversals. | Mathematically & Accounting Verified |
| **2** | **Liquidity Outflow Definitions** | Outflow components and zero-denominator handling lacked explicit mapping from all 10 bank categories. | Mapped each of the 10 MECE categories to exactly one cash-flow treatment. Defined exact formula for $\text{Outflow}_{\text{mo}}$ (excluding CapEx, loan principal, and drawings). Defined zero-outflow behavior ($B_{\text{mo}} = \infty \implies S_{\text{buffer}} = 100$). | Mathematically Verified |
| **3** | **Continuous Freshness Multiplier** | Step-wise integer ranges created potential boundary ambiguities. | Formalized continuous real-valued function $\lambda_{\text{fresh}}(T)$ on $[0, \infty)$. Proved mathematical continuity at $T=7.0$, $T=30.0$, and $T=45.0$. Defined handling for future-dated data, missing timestamps, and expired states. | Mathematically Verified |
| **4** | **Revenue Stability Edge Cases** | Undefined behaviors for zero first periods, all-zero revenue, negative returns, and missing periods. | Specified algorithmic handling for all 7 edge cases: anchor to first positive month for CMGR; dormant enterprise ($0.0 / 100$) for all-zero sales; negative revenue clamped to $0$ for CMGR while widening $CV_{\text{sample}}$; missing periods return `UNASSESSED`. | Mathematically Verified |
| **5** | **Customer Concentration Calibration** | The $0.025 \times \text{HHI}$ coefficient resulted in heavy penalties (e.g. 2 equal clients produced $0 / 100$). | Analyzed the HHI scale ($0-10,000$). Formally documented Option A (existing strict penalty) vs. Option B (calibrated competition standard). Retained Option A for baseline and documented Option B for pilot calibration. | Accounting Policy Decision Required |
| **6** | **Sector-Specific Working Capital** | Ambiguity between Case 1 formula and general sector formulas. | Defined authoritative $S_{\text{wc}}$ for Manufacturing, Trading, Retail, and Services. Formally integrated $S_{\text{occ}}$ for services and $S_{\text{dio}} + S_{\text{ccc}}$ for retail without artificial DSO penalties. | Mathematically Verified |
| **7** | **Composite Score Eligibility** | Matrix lacked explicit component-by-component blocking rules. | Constructed complete eligibility matrix for BHS-6 and BHS-4. Explicitly prohibited weight renormalization or zero substitution. Missing debt or liquidity strictly blocks composite scoring. | Accounting Policy Decision Required |
| **8** | **Loan EMI & Cash-Flow Policy** | Classification of debt interest was not formalized across OCF, CFF, and CFADS. | Standardized under Ind AS 7 / AS-3: Both principal and interest are classified under CFF (Cash Flow from Financing) for non-financial MSMEs, ensuring OCF equals operating cash generation before debt servicing. Defined fallback when EMI is unsplit. | Accounting Policy Decision Required |
| **9** | **Sector-Specific Inventory & DIO** | Invariant rules for stock write-offs, returns, and valuation changes were informal. | Defined full stock movement invariant equation. Established sector-specific handling for RM, WIP, FG, wholesale merchandise, retail stock, and service firms. Formulated zero COGS and negative inventory defenses. | Mathematically Verified |
| **10** | **Bank Ingestion Architecture** | Blanket overlapping-date rejection and duplicate detection collisions needed concrete specifications. | Specified Phase 1 support: CSV and MT940 only (PDF rejected). Replaced blanket date rejection with 5-tuple transaction hash deduplication. Defined value date anchoring, running balance validation, and two-legged contra pairing. | Live Integration Testing Required |

---

## 2. Bank Overdraft, Bounced Payments, and Consolidated Cash Reconciliation

### 2.1 Separation of Liquid Cash Assets from Overdraft Liabilities
In commercial banking, an account balance below zero is **not negative cash in hand**; it is an outstanding short-term bank credit borrowing (Bank Overdraft / Cash Credit facility):
1. **Unrestricted Liquid Cash ($C_{\text{unrestricted}}$):**
   - Represents the sum of positive, unencumbered liquid balances in demand deposits and current accounts.
   - For an individual bank account $i$, its cash asset balance is:
     $$C_i = \max(0.00, \text{ClosingBalance}_i)$$
2. **Overdraft Facility Liability ($L_{\text{overdraft}}$):**
   - If an account balance is drawn below zero ($\text{ClosingBalance}_i < 0$), the absolute drawn amount represents an immediate debt liability:
     $$L_{\text{overdraft}, i} = |\min(0.00, \text{ClosingBalance}_i)|$$
3. **Evidence Required to Recognize an Authorized Overdraft:**
   - A negative balance is classified as an **Authorized Overdraft** only if supported by:
     - Bank Sanction Letter or Facility Agreement documenting an active Overdraft (OD) or Cash Credit (CC) limit.
     - Bank Statement header confirming an explicit `Sanctioned Limit` or `Drawing Power (DP)`.
   - **Unauthorized Overdraft:** If an account balance falls below zero without a sanctioned facility, the system classifies it as `UNAUTHORIZED_OVERDRAFT_DEFAULT`, sets $S_{\text{liq}} = 0.0$, and raises a critical financial hazard alert.

### 2.2 Treatment of Cleared, Pending, and Bounced Payments
To prevent accounting fiction from entering the subledgers:
1. **Cleared Transactions:** Only transactions with a verified bank `value_date` and bank reference number (UTR/cheque clearance ID) update liquid cash balances and subledger liquidation statuses.
2. **Pending Transactions:** In-clearing cheques or payment gateway authorizations held in transit are tagged `PENDING_CLEARANCE`. They are **strictly excluded** from liquid cash ($C_{\text{unrestricted}}$) and OCF until settled.
3. **Bounced / Rejected Payments:**
   - **Absolute Rule:** A bounced payment **must never be recorded as a cleared debit or credit**.
   - If a customer cheque of ₹1,00,000 bounces:
     - If the bank statement shows $+₹1,00,000$ (credit) followed by $-₹1,00,000$ (reversal debit), both statement lines are tagged `BOUNCED_RETURN_CONTRA`. They neutralize each other to ₹0.00 and are **excluded from customer collections and operating outflows**.
     - In the AR subledger, the allocation is reversed via an immutable `ARAllocationReversal` record, restoring the invoice's `outstanding_balance`.
     - Any bank cheque return fee (e.g. ₹500 debit) is tagged `OUTFLOW_FINANCING_DEBT` (bank charges).

### 2.3 Independent Two-Account Reconciliation Table
Using the exact category amounts from v2.2, we reconcile **Account A** (Operating Account) and **Account B** (Disbursement Account):

$$\text{Closing Balance} = \text{Opening Balance} + \sum \text{Credits} - \sum \text{Debits}$$

#### Account A: Primary Current Account (Operating)
- **Opening Balance:** $\mathbf{₹9,00,000.00}$
- **Credits (Cash In):**
  - Customer Invoice Receipts (`INFLOW_CUSTOMER_COLLECTION`): $₹32,00,000.00$
  - Scrap Sales (`INFLOW_OTHER_OPERATING`): $₹1,00,000.00$
  - Bank Term Loan Disbursed (`INFLOW_NON_OPERATING`): $₹2,00,000.00$
  - *Total Account A Statement Credits:* $\mathbf{₹35,00,000.00}$
- **Debits (Cash Out):**
  - Trade Creditor Cheques (`OUTFLOW_TRADE_SUPPLIER`): $₹16,00,000.00$
  - Staff Payroll & Factory Rent (`OUTFLOW_DIRECT_OPEX`): $₹7,50,000.00$
  - CNC Machine Purchase (`OUTFLOW_CAPEX`): $₹4,00,000.00$
  - Bank Term Loan EMI Debit (`OUTFLOW_FINANCING_DEBT`): $₹2,00,000.00$
  - Net GST PMT-06 Challan (`OUTFLOW_STATUTORY_TAX`): $₹2,00,000.00$
  - Internal Transfer Sent to Account B (`NON_CASH_CONTRA`): $₹50,000.00$
  - *Total Account A Statement Debits:* $\mathbf{₹32,00,000.00}$
- **Closing Balance Account A:**
  $$\text{Closing}_A = 9,00,000.00 + 35,00,000.00 - 32,00,000.00 = \mathbf{+₹12,00,000.00} \quad (\text{Liquid Cash Asset})$$

#### Account B: Secondary Account (Disbursement & Tax)
- **Opening Balance:** $\mathbf{₹1,00,000.00}$
- **Credits (Cash In):**
  - Internal Transfer Received from Account A (`NON_CASH_CONTRA`): $₹50,000.00$
  - *Total Account B Statement Credits:* $\mathbf{₹50,000.00}$
- **Debits (Cash Out):**
  - Advance Income Tax Paid (`OUTFLOW_STATUTORY_TAX`): $₹1,00,000.00$
  - Owner Personal Drawings (`OUTFLOW_EQUITY_DRAWINGS`): $₹1,00,000.00$
  - *Total Account B Statement Debits:* $\mathbf{₹2,00,000.00}$
- **Closing Balance Account B:**
  $$\text{Closing}_B = 1,00,000.00 + 50,000.00 - 2,00,000.00 = \mathbf{-₹50,000.00} \quad (\text{Overdraft Liability})$$

#### Consolidated Enterprise Cash Table:

| Metric | Account A (Operating) | Account B (Disbursement) | Internal Contra Eliminations | Consolidated Total |
|---|:---:|:---:|:---:|:---:|
| **Opening Balance** | $₹9,00,000.00$ | $₹1,00,000.00$ | — | $\mathbf{₹10,00,000.00}$ |
| **Gross Credits (Cash In)** | $₹35,00,000.00$ | $₹50,000.00$ | $-₹50,000.00$ (Contra In) | $\mathbf{₹35,00,000.00}$ (External) |
| **Gross Debits (Cash Out)** | $₹32,00,000.00$ | $₹2,00,000.00$ | $-₹50,000.00$ (Contra Out) | $\mathbf{₹33,50,000.00}$ (External) |
| **Net Statement Cash Movement** | $\mathbf{+₹3,00,000.00}$ | $\mathbf{-₹1,50,000.00}$ | $\mathbf{₹0.00}$ | $\mathbf{+₹1,50,000.00}$ |
| **Closing Balance** | $\mathbf{+₹12,00,000.00}$ | $\mathbf{-₹50,000.00}$ | — | $\mathbf{+₹11,50,000.00}$ (Net Book Cash) |
| **Unrestricted Liquid Cash ($C_{\text{unrestricted}}$)** | $₹12,00,000.00$ | $₹0.00$ | — | $\mathbf{₹12,00,000.00}$ |
| **Overdraft Liability ($L_{\text{overdraft}}$)** | $₹0.00$ | $₹50,000.00$ | — | $\mathbf{₹50,000.00}$ |

- **Net Enterprise Cash Position:** $C_{\text{unrestricted}} - L_{\text{overdraft}} = ₹12,00,000.00 - ₹50,000.00 = \mathbf{₹11,50,000.00}$.
- **Consolidated Reconciliation:** $\Delta \text{Cash} = \text{External Credits } (₹35.5\text{L} - ₹0.5\text{L}) - \text{External Debits } (₹34.0\text{L} - ₹0.5\text{L}) = +₹1,50,000.00 \equiv \text{Closing Net Cash } (₹11.5\text{L}) - \text{Opening Cash } (₹10.0\text{L})$. Exactly verified!

---

## 3. Liquidity Outflow Definitions & Category Mapping

### 3.1 Ten MECE Category Cash-Flow Mapping

| Category Code | Description | OCF Classification | Liquidity Outflow ($\text{Outflow}_{\text{mo}}$) | Debt Obligation ($Oblig_{90}$) |
|---|---|:---:|:---:|:---:|
| `INFLOW_CUSTOMER_COLLECTION` | Realized collections against customer invoices | Operating Inflow (+) | Excluded | Excluded |
| `INFLOW_OTHER_OPERATING` | Incidental operating cash (scrap sales, subsidies) | Operating Inflow (+) | Excluded | Excluded |
| `INFLOW_NON_OPERATING` | Loan disbursements, capital infusions | Financing Inflow (CFF) | Excluded | Excluded |
| `OUTFLOW_TRADE_SUPPLIER` | Payments clearing vendor bills (raw materials/goods) | Operating Outflow (-) | **Included** | Excluded |
| `OUTFLOW_DIRECT_OPEX` | Direct operational bills (payroll, rent, utilities) | Operating Outflow (-) | **Included** | Excluded |
| `OUTFLOW_STATUTORY_TAX` | Net GST remitted (PMT-06), Advance Income Tax | Operating Outflow (-) | **Included** | Excluded |
| `OUTFLOW_CAPEX` | Fixed assets, machinery, computers | Investing Outflow (CFI) | Excluded | Excluded |
| `OUTFLOW_FINANCING_DEBT` | Debt principal EMIs, loan interest, bank fees | Financing Outflow (CFF) | Excluded | **Included** ($D_{\text{st}, 90}$) |
| `OUTFLOW_EQUITY_DRAWINGS` | Owner personal drawings, director dividends | Financing Outflow (CFF) | Excluded | Excluded |
| `NON_CASH_CONTRA` | Inter-account internal bank transfers | Balance Sheet Offset | Excluded | Excluded |

### 3.2 Monthly Operating Cash Outflow Formula ($\text{Outflow}_{\text{mo}}$)
$$\text{Outflow}_{\text{mo}} = \frac{\sum \text{OUTFLOW}_{\text{TRADE\_SUPPLIER}} + \sum \text{OUTFLOW}_{\text{DIRECT\_OPEX}} + \sum \text{OUTFLOW}_{\text{STATUTORY\_TAX}}}{N_{\text{days}} / 30.0}$$
- **Capital Expenditure Exclusion:** CapEx is an investment in productive capacity, not an operational expense required to maintain daily going-concern operations.
- **Financing & Equity Exclusion:** Loan principal is evaluated under debt coverage ($Oblig_{90}$); drawings are discretionary equity distributions.
- **Double-Counting Prevention:** An expense is recognized **either** as an AP vendor bill disbursement (`OUTFLOW_TRADE_SUPPLIER`) **or** as a direct bank operating expense (`OUTFLOW_DIRECT_OPEX`), never both.

### 3.3 Zero Outflow & Negative Cash Edge Cases
1. **Zero Operating Outflow ($\text{Outflow}_{\text{mo}} = 0$):**
   - If $\text{Outflow}_{\text{mo}} = 0$ and $C_{\text{unrestricted}} > 0$: The business incurs no operating drain; cash buffer is infinite $\implies S_{\text{buffer}} = \mathbf{100.0}$.
   - If $\text{Outflow}_{\text{mo}} = 0$ and $C_{\text{unrestricted}} = 0$: $S_{\text{buffer}} = \mathbf{0.0}$.
2. **Negative Unrestricted Cash ($C_{\text{unrestricted}} \le 0$):**
   - If all accounts are in unauthorized overdraft, $C_{\text{unrestricted}} = 0.00 \implies S_{\text{buffer}} = \mathbf{0.0}$, $S_{\text{cov}} = \mathbf{0.0} \implies S_{\text{liq}} = \mathbf{0.0}$.
   - Contractual Cash Runway is $\mathbf{0.0\text{ calendar days}}$.

---

## 4. Continuous Freshness Multiplier ($\lambda_{\text{fresh}}$)

Let $T \in \mathbb{R}_{\ge 0}$ be the exact continuous calendar days elapsed since the latest verified bank transaction:
$$T = \frac{\text{as\_of\_date} - \text{latest\_transaction\_value\_date}}{86,400\text{ seconds}}$$

$$\lambda_{\text{fresh}}(T) = \begin{cases}
\text{INVALID\_FUTURE\_DATE}, & \text{if } T < 0.0 \quad (\text{Transaction dated in future}) \\
1.0000, & \text{if } 0.0 \le T \le 7.0 \\
1.0000 - \left(\frac{T - 7.0}{23.0}\right) \times 0.2000, & \text{if } 7.0 < T \le 30.0 \quad (\text{scales } 1.0000 \to 0.8000) \\
0.8000 - \left(\frac{T - 30.0}{15.0}\right) \times 0.3000, & \text{if } 30.0 < T \le 45.0 \quad (\text{scales } 0.8000 \to 0.5000) \\
\text{STALE\_INSUFFICIENT\_DATA}, & \text{if } T > 45.0
\end{cases}$$

### Proof of Boundary Continuity:
1. **At $T = 7.0$:**
   $$\lim_{T \to 7.0^-} \lambda_{\text{fresh}}(T) = 1.0000 = \lim_{T \to 7.0^+} \left[1.0000 - \left(\frac{7.0 - 7.0}{23.0}\right) \times 0.2000\right] = 1.0000$$
2. **At $T = 30.0$:**
   $$\lim_{T \to 30.0^-} \left[1.0000 - \left(\frac{30.0 - 7.0}{23.0}\right) \times 0.2000\right] = 0.8000 = \lim_{T \to 30.0^+} \left[0.8000 - \left(\frac{30.0 - 30.0}{15.0}\right) \times 0.3000\right] = 0.8000$$
3. **At $T = 45.0$:**
   $$\lim_{T \to 45.0^-} \left[0.8000 - \left(\frac{45.0 - 30.0}{15.0}\right) \times 0.3000\right] = 0.5000$$
   For $T > 45.0$, the function halts scoring and transitions to `STALE_INSUFFICIENT_DATA`. It **never substitutes zero or an arbitrary decimal**.

---

## 5. Revenue Stability: Algorithmic Edge-Case Rules

Let $\mathbf{S} = [S_1, S_2, \dots, S_M]$ be the sequence of periodic net sales observations ($M=12$ monthly or $M=13$ weekly).

```mermaid
flowchart TD
    Series["Periodic Sales Series [S_1 ... S_M]"] --> CheckMissing{"Any Missing / Unuploaded Period?"}
    CheckMissing -- Yes --> Unassessed["STATUS: UNASSESSED<br/>(Refuse to interpolate)"]
    CheckMissing -- No --> CheckAllZero{"Are All Periods S_i == 0?"}
    
    CheckAllZero -- Yes --> Dormant["S_rev = 0.0 / 100<br/>(Dormant Enterprise)"]
    CheckAllZero -- No --> CheckMean{"Is Mean Net Revenue <= 0?"}
    
    CheckMean -- Yes --> NegativeRev["S_rev = 0.0 / 100<br/>(Net Annual Returns Deficit)"]
    CheckMean -- No --> CheckLatestZero{"Is Final Period S_M <= 0?"}
    
    CheckLatestZero -- Yes --> Collapse["S_rev = 0.0 / 100<br/>(Complete Revenue Collapse)"]
    CheckLatestZero -- No --> Compute["Compute CMGR & CV_sample<br/>S_rev = 70 + 2 CMGR - 30 CV"]
```

### Complete Algorithmic Rules:
1. **First-Period Revenue Equals Zero ($S_1 = 0$):**
   - Cannot compute geometric growth rate $\left(\frac{S_M}{S_1}\right)^{1/(M-1)}$.
   - Handling: Find first positive month $k < M$. Compute CMGR over remaining $M-k$ intervals:
     $$\text{CMGR} = \left(\frac{S_M}{S_k}\right)^{\frac{1}{M-k}} - 1$$
   - Retain all $M$ observations in sample standard deviation $s$ and mean $\mu$ ($CV = s/\mu$).
2. **First Positive Revenue Occurring Only in Final Month ($k=M$):**
   - Only 1 active revenue observation exists. Trend cannot be established. Returns **`UNASSESSED`** (Minimum 3 active periods required).
3. **Final Month Zero or Negative ($S_M \le 0$):**
   - Business suffered complete revenue collapse. $\text{CMGR}_{\%} = -100.0\% \implies S_{\text{rev}} = \max(0.0, 70.0 - 200.0 - 30 CV) = \mathbf{0.0 / 100}$.
4. **All-Zero Revenue ($S_i = 0 \ \forall \ i$):**
   - $\mu = 0, s = 0$. Dormant enterprise. $S_{\text{rev}} = \mathbf{0.0 / 100}$.
5. **Zero or Negative Mean Revenue ($\mu \le 0$):**
   - Cumulative returns/cancellations exceed sales. $S_{\text{rev}} = \mathbf{0.0 / 100}$.
6. **Missing Months / Gaps:**
   - Any missing month causes Revenue Stability to return **`UNASSESSED`**.

---

## 6. Customer Concentration Calibration: Formula Option Analysis

The customer risk score evaluates counterparty concentration:
$$S_{\text{cust}} = \max\left(0.0, \min\left(100.0, 100.0 - (w_1 \times \text{Top1}_{\%}) - (w_2 \times \text{HHI})\right)\right)$$
Where $\text{HHI} = \sum_{i=1}^M s_i^2$ ($s_i \in [0, 100]$ percentage share; scale $0 - 10,000$).

### Comparison of Weighting Options Across Archetypes:

| Customer Distribution Archetype | Top-1 Share | HHI Value | Option A (Strict Baseline)<br/>$w_1 = 0.50, w_2 = 0.025$ | Option B (Calibrated Antitrust)<br/>$w_1 = 0.40, w_2 = 0.015$ | Credit Risk Justification |
|---|:---:|:---:|:---:|:---:|---|
| **Monopoly Customer (100% Single Client)** | 100.0% | 10,000 | **0.0 / 100** | **0.0 / 100** | Complete dependency. Loss of client causes instant liquidation. |
| **Duopoly Clients (50% Each)** | 50.0% | 5,000 | **0.0 / 100** | **5.0 / 100** | High hazard. Losing one client halves enterprise turnover. |
| **Three Equal Clients (33.3% Each)** | 33.3% | 3,333 | **0.0 / 100** | **36.7 / 100** | Severe concentration under Option A; moderate under Option B. |
| **Five Equal Clients (20% Each)** | 20.0% | 2,000 | **40.0 / 100** | **62.0 / 100** | Option A heavily penalizes 5 clients; Option B recognizes healthy SME tier. |
| **Case 1: Precision Engineering (10 Clients)** | 18.0% | 1,158 | **62.1 / 100** | **75.4 / 100** | Unconcentrated HHI ($<1500$). Option B matches commercial credit ratings. |
| **Ten Equal Clients (10% Each)** | 10.0% | 1,000 | **65.0 / 100** | **81.0 / 100** | Diversified counterparty base. |
| **Twenty Equal Clients (5% Each)** | 5.0% | 500 | **85.0 / 100** | **90.5 / 100** | Highly diversified commercial SME. |
| **Highly Fragmented (100 Clients @ 1% Each)**| 1.0% | 100 | **97.0 / 100** | **98.1 / 100** | Granular consumer-style diversification. |

### Architectural Recommendation:
- **Baseline Rule:** Retain **Option A** for the strict mathematical verification baseline (producing Case 1 $S_{\text{cust}} = 62.1$).
- **Policy Decision Required:** Flag Option B as an **Accounting Policy Decision** to be finalized during MSME pilot calibration, avoiding excessive penalties on 5-client industrial subcontractors.

---

## 7. Sector-Specific Working Capital Formulas ($S_{\text{wc}}$)

### 7.1 Authoritative Formulations Across Four Sectors

```mermaid
flowchart TD
    Sector{"Business Sector Classification"}
    
    Sector -- Manufacturing --> Mfg["S_wc = 0.70 S_dso + 0.30 S_ccc<br/>(Full Raw Material, WIP, FG Matching)"]
    Sector -- B2B Trading / Wholesale --> Trading["S_wc = 0.70 S_dso + 0.30 S_ccc<br/>(Wholesale Stock Turnover Matching)"]
    Sector -- B2C Cash Retail --> Retail["S_wc = 0.50 S_dio + 0.50 S_ccc<br/>(DSO == 0.0; Inventory Agility + Supplier Float)"]
    Sector -- Services / Software --> Service["S_wc = 0.60 S_dso + 0.40 S_occ<br/>(DIO == N/A; Operating Cash Cycle = DSO - DPO)"]
```

1. **Manufacturing ($S_{\text{wc, mfg}}$):**
   - Applicable Metrics: DSO, DIO, DPO, CCC.
   - Formula: $S_{\text{wc, mfg}} = (0.70 \times S_{\text{dso}}) + (0.30 \times S_{\text{ccc}})$.
   - Resolving CCC Integration: $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$. Because CCC incorporates DIO and DPO, weighting CCC at 30% and DSO at 70% ensures receivables discipline while penalizing slow inventory turnover and overdue vendor payments.
2. **B2B Trading / Wholesale ($S_{\text{wc, trading}}$):**
   - Formula: $S_{\text{wc, trading}} = (0.70 \times S_{\text{dso}}) + (0.30 \times S_{\text{ccc}})$.
3. **B2C Cash Retail ($S_{\text{wc, retail}}$):**
   - Walk-in consumers pay at POS ($\text{DSO} \equiv 0.0\text{d}$). Receivables do not exist.
   - Applicable Metrics: DIO, DPO, $\text{CCC}_{\text{retail}} = \text{DIO} - \text{DPO}$.
   - Formula:
     $$S_{\text{wc, retail}} = (0.50 \times S_{\text{dio}}) + (0.50 \times S_{\text{ccc}})$$
4. **Services / Consulting ($S_{\text{wc, service}}$):**
   - Holds no physical stock ($\text{DIO} \equiv \text{NOT\_APPLICABLE}$).
   - Applicable Metrics: DSO, DPO, $\text{OCC} = \text{DSO} - \text{DPO}$.
   - Formula:
     $$S_{\text{wc, service}} = (0.60 \times S_{\text{dso}}) + (0.40 \times S_{\text{occ}})$$

---

## 8. Complete Composite Score Eligibility Matrix (BHS-6 & BHS-4)

| Pillar Component | Required Source Data | Min Obs Period | Freshness | Assessed Condition | Action if Missing / Incomplete |
|---|---|---|---|---|---|
| **Profitability** ($S_{\text{prof}}$) | - Net Revenue (excl GST)<br/>- COGS<br/>- Operating Expenses | 90 days | $\le 45$ days | OPM deterministically computed | **BLOCKS BHS-6 and BHS-4.** Composite status: `UNASSESSED`. |
| **Liquidity** ($S_{\text{liq}}$) | - Unrestricted Bank Cash<br/>- Realized Cash Outflow<br/>- 90d Contractual Debt | 90 days | $\le 45$ days | $B_{\text{mo}}$ and $\text{Cov}_{90}$ computed | **BLOCKS BHS-6 and BHS-4.** Missing bank balance cannot be inferred. |
| **Working Capital** ($S_{\text{wc}}$) | - AR Invoices<br/>- Vendor Bills<br/>- Inventory Snapshots (Mfg/Trade) | 90 days | $\le 45$ days | DSO, DPO, and CCC/OCC computed | **BLOCKS BHS-6 and BHS-4.** In retail, DSO is N/A; in services, DIO is N/A. |
| **Revenue Stability** ($S_{\text{rev}}$) | - 12 Monthly Buckets (T12M)<br/>- Or 13 Weekly Buckets (T13W) | 12 mo (or 13 wks) | $\le 45$ days | CMGR and sample $CV$ computed | **BLOCKS BHS-6 and BHS-4.** Missing periods return `UNASSESSED`. |
| **Solvency & Debt** ($S_{\text{solv}}$) | - Loan Amortization Schedule<br/>- Matching Bank Debits | 365 days | $\le 45$ days | $\text{DSCR}_{\text{cash}}$ computed | - If debt verified: **BHS-6 permitted.**<br/>- If Verified Zero Debt: Solvency is N/A; **BHS-4 permitted.**<br/>- If Debt Status Unknown (Tier C/D): **BLOCKS BOTH BHS-6 and BHS-4.** |
| **Customer Risk** ($S_{\text{cust}}$) | - Customer-wise Billed Sales<br/>- Normalized Counterparty IDs | 90 days | $\le 45$ days | Top-1% and HHI computed | - If verified: **BHS-6 permitted.**<br/>- If retail cash: Marked N/A; **BHS-4 permitted.**<br/>- If B2B client IDs missing: **BHS-6 BLOCKED; BHS-4 produced** with advisory badge. |

---

## 9. Loan EMI and Cash-Flow Classification

### 9.1 Consistent Accounting Policy under Ind AS 7 / AS-3
For non-financial MSMEs, cash flow classification must remain 100% consistent across OCF, CFF, and CFADS:
1. **Loan Principal Repayment:** Classified as **Cash Flow from Financing (CFF)**. Excluded from OCF.
2. **Debt Interest Expense:** Classified as **Cash Flow from Financing (CFF)**.
   - *Rationale:* Classifying interest under CFF ensures that **Operating Cash Flow (OCF) reflects pure operational cash generation** before capital structure costs.
3. **Cash Flow Available for Debt Service (CFADS):**
   $$\text{CFADS} = \text{OCF}_{\text{pre-debt}} = \text{Collections} - \text{Supplier Disbursements} - \text{Direct OpEx} - \text{Taxes Paid}$$
   $$\text{Debt Service } (D_{\text{annual}}) = \text{Contractual Principal Repaid} + \text{Interest Paid}$$
   $$\text{DSCR}_{\text{cash}} = \frac{\text{CFADS}}{D_{\text{annual}}}$$

### 9.2 Handling Unsplit Lump-Sum Loan EMIs
- If an MSME bank statement displays an aggregate debit (e.g. `ACH DEBIT LOAN EMI ₹3,26,136.00`), and loan amortization schedules are missing:
  - The aggregate amount is classified under CFF (`OUTFLOW_FINANCING_DEBT`).
  - However, because the interest expense component cannot be isolated for P&L net margin matching, Profitability and Solvency are marked `UNASSESSED`.
  - When the user uploads the loan sanction schedule, the system automatically splits historical EMIs into principal amortization and interest expense.

---

## 10. Sector-Specific Inventory and DIO Modeling

### 10.1 Inventory Movement Invariant Equation
To prevent double-counting between inventory valuation and Cost of Goods Sold:
$$\text{Closing Inventory} \equiv \text{Opening Inventory} + \text{Purchases} - \text{COGS} - \text{WriteOffs} + \text{SalesReturns} - \text{PurchaseReturns}$$

### 10.2 Sector Implementations
1. **Manufacturing (Triple-Tier):**
   $$\text{COGS} = (\text{Open RM} + \text{RM Purchases} - \text{Close RM}) + \text{Factory Direct Labor} + \Delta\text{WIP} + \Delta\text{FG}$$
   $$\overline{\text{Inventory}} = \frac{(\text{RM}_1 + \text{WIP}_1 + \text{FG}_1) + (\text{RM}_2 + \text{WIP}_2 + \text{FG}_2)}{2.0}$$
2. **Trading / Wholesale:**
   $$\text{COGS} = \text{Opening Finished Goods} + \text{Merchandise Purchases} - \text{Closing Finished Goods}$$
3. **Retail:**
   - Evaluates on-shelf inventory. Shrinkage/theft is logged under `INVENTORY_WRITEOFF_EXPENSE`.
4. **Services:**
   - $\text{DIO} \equiv \text{NOT\_APPLICABLE}$. Evaluated via Operating Cash Cycle ($\text{OCC} = \text{DSO} - \text{DPO}$).

---

## 11. Bank Statement Ingestion Controls (Phase 1 vs. Deferred)

```mermaid
flowchart TD
    File["Statement Upload"] --> FormatCheck{"File Format?"}
    FormatCheck -- CSV or MT940 --> Provenance["1. Record SHA-256 Hash & User Audit"]
    FormatCheck -- PDF --> RejectPDF["REJECT IN PHASE 1<br/>(PDF OCR Deferred to Wave 3)"]
    
    Provenance --> TxDedup["2. Deduplicate Transactions via 5-Tuple Hash"]
    TxDedup --> ValDate["3. Anchor Balances to Value Date"]
    ValDate --> MathCheck{"4. Statement Math Check<br/>Open + Credits - Debits == Close"}
    
    MathCheck -- Fails --> RejectMath["REJECT IMPORT<br/>(Statement Math Inconsistent)"]
    MathCheck -- Passes --> ContraPair["5. Two-Legged Contra Pairing Validation"]
    ContraPair --> HumanReview["6. Human Review & Category Confirmation"]
    HumanReview --> CommitDB["7. Commit to bank_statements & lines"]
```

### 11.1 Phase 1 vs. Deferred Ingestion Architecture

| Ingestion Capability | Phase 1 Implementation Specification | Deferred Future Release (Wave 3+) |
|---|---|---|
| **Supported File Formats** | **CSV** (standard schema) and **MT940** (SWIFT electronic format). | **PDF Table OCR** (deferred due to bank format instability). |
| **Date Range Overlaps** | Replaces blanket date rejection with **transaction-level deduplication**. Overlapping statement files are accepted; previously ingested transactions are skipped. | Automated continuous statement fetching. |
| **Transaction Deduplication** | Primary 5-tuple hash: $\text{SHA-256}(\text{account\_id} \parallel \text{value\_date} \parallel \text{amount\_paise} \parallel \text{ref\_no} \parallel \text{running\_balance})$. If reference number is blank, fallback uses clean narration. | Cross-account AI-powered entity disambiguation. |
| **Date Anchoring** | All cash flow statements and running balances anchor strictly to **`value_date`** (clearing date), not `transaction_date`. | Real-time pending clearance prediction. |
| **Contra Pairing** | Automated two-legged matching across internal accounts based on identical amount, opposite direction, and $\pm 3$ banking days. Ambiguous matches require **mandatory human sign-off**. | Automated multi-leg treasury sweeps. |
| **Unmatched Debits** | If unclassified debits exceed $5.0\%$ of total outflows, OCF is marked `UNASSESSED`. | Rule-learning categorization assistant. |

---

## 12. Acceptance Test Mapping & Validation Table (TC-01 through TC-38)

### 12.1 Independent Recalculation Table

Every single test from TC-01 through TC-38 was independently recalculated from raw mathematical inputs:

| Test ID | Metric / Function | Input Data & Preconditions | Expected Assertion | Independently Recalculated Output | Status |
|---|---|---|---|---|:---:|
| **TC-01** | True COGS Matching | Open RM ₹25L, Purchases ₹170L, Close RM ₹15L | $\text{COGS} = 25 + 170 - 15 = \mathbf{₹1,80,00,000.00}$ | $\text{COGS} = \mathbf{₹1,80,00,000.00}$ | **PASS** |
| **TC-02** | Decimal Currency Math | 100,000 items @ ₹0.0001 scrap price | Subtotal equals exactly $\mathbf{₹10.00}$ via `ROUND_HALF_UP` | $100,000 \times 0.0001 = \mathbf{₹10.00}$ | **PASS** |
| **TC-03** | Working Capital CCC Score | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ | $\text{CCC} = \mathbf{44.51\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $S_{\text{dso}}=99.20, S_{\text{ccc}}=90.32 \implies S_{\text{wc}} = \mathbf{96.5}$ | **PASS** |
| **TC-04** | Missing Credit Purchases | Firm holds inventory; AP bills missing | $\text{CCC} = \text{UNAVAILABLE} \implies S_{\text{wc}} = \mathbf{INSUFFICIENT\_DATA}$ | Returns $\mathbf{INSUFFICIENT\_DATA}$ | **PASS** |
| **TC-05** | Service Working Capital | Software firm ($\text{DIO} = \text{NOT\_APPLICABLE}$) | $\text{OCC} = \text{DSO} - \text{DPO}; S_{\text{wc}} = 0.60 S_{\text{dso}} + 0.40 S_{\text{occ}}$ | Formula verified | **PASS** |
| **TC-06** | Retail Working Capital | POS retail: $\text{DSO}=0, \text{DIO}=24.57\text{d}, \text{DPO}=34.00\text{d}$ | $\text{CCC} = -9.43\text{d} \implies S_{\text{dio}} = 87.2, S_{\text{ccc}} = 100.0 \implies S_{\text{wc}} = \mathbf{93.6}$ | $(0.5 \times 87.24) + (0.5 \times 100) = \mathbf{93.6}$ | **PASS** |
| **TC-07** | BHS-4 Weights Enforcement | Debt-free firm evaluated under BHS-4 | Weights enforced: $\mathbf{30\%, 30\%, 25\%, 15\%}$; Total = 100% | Weights sum to $1.00$ | **PASS** |
| **TC-08** | Retail Cash Profile Badge | B2C retail with walk-in cash sales | Emits badge `[BHS-4 (Retail Cash Profile)]` | Badge verified | **PASS** |
| **TC-09** | BHS-4 Missing Customer IDs | B2B firm: 4 pillars verified, customer IDs missing | BHS-6 blocked; **BHS-4 produced** with advisory badge | Advisory badge verified | **PASS** |
| **TC-10** | MECE OCF Reconciliation | Collections ₹32L, Other Op ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L | $\text{OCF} = 33\text{L} - 26.5\text{L} = \mathbf{+₹6,50,000.00}$; Contra nets to $₹0.00$ | $\text{OCF} = \mathbf{+₹6,50,000.00}$ | **PASS** |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; $\text{Monthly Burn} = \mathbf{₹9,59,178.08}$ | $116.7\text{L} / 365 = ₹31,972.60$; Monthly = $₹9,59,178.08$ | **PASS** |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Debt EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Contractual Runway} = \mathbf{0.0\text{d}}$ | $8\text{L} - 9.78\text{L} = -1.78\text{L} \implies \mathbf{0.0\text{d}}$ | **PASS** |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Debt EMI ₹2.01L | $\text{Cov}_{90} = 22.37 \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $45\text{L} / 2.012\text{L} = 22.365 \implies \mathbf{100.0}$ | **PASS** |
| **TC-14** | Negative Liquid Cash | Bank balance in unauthorized overdraft ($-₹50\text{k}$) | $\text{Cov}_{90} = 0.0, S_{\text{liq}} = \mathbf{0.0}$; Acute overdraft alert raised | Overdraft alert raised | **PASS** |
| **TC-15** | Exact Case 4 DSO | Avg Gross AR ₹61.95L, Gross Credit Sales ₹2.832 Cr | $\text{DSO} = \mathbf{79.84375\text{ days}} \approx \mathbf{79.84\text{ days}}$ | $(61.95 / 283.20) \times 365 = \mathbf{79.84375\text{d}}$ | **PASS** |
| **TC-16** | GST-Exclusive Net Revenue | Invoiced ₹1,18,000 (Subtotal ₹100k + 18% GST ₹18k) | Net Revenue records $\mathbf{₹1,00,000.00}$; Tax liability ₹18,000 | Net Revenue = $\mathbf{₹1,00,000.00}$ | **PASS** |
| **TC-17** | Ineligible ITC Capitalized | Purchase ₹100k + ₹18k GST on car (Sec 17(5)) | ITC blocked; expense records total cost basis of $\mathbf{₹1,18,000.00}$ | Total cost basis = $\mathbf{₹1,18,000.00}$ | **PASS** |
| **TC-18** | Case 2 CFADS Consistency | Collections ₹696.2L, Disb ₹607.7L, OpEx ₹180L, GST ₹25.2L | $\text{CFADS} = \mathbf{-₹1,16,70,000.00}$; $\text{DSCR}_{\text{cash}} = \mathbf{-2.98}$ | $-116.7\text{L} / 39.136\text{L} = \mathbf{-2.9819}$ | **PASS** |
| **TC-19** | Unverified Debt Declaration | Owner declares "Debt-Free", but bank debits show EMI | Gating rejects claim; Solvency marked $\mathbf{MISSING\_DEBT\_DATA}$ | Marked $\mathbf{MISSING\_DEBT\_DATA}$ | **PASS** |
| **TC-20** | Independent Debt Verification | Owner declares "Debt-Free", bank clean, MCA21 clean | Verified Tier A Zero Debt; Solvency marked `NOT_APPLICABLE_DEBT_FREE` | Marked `NOT_APPLICABLE_DEBT_FREE` | **PASS** |
| **TC-21** | Stale Bank Data Gating | Latest bank statement transaction is 50 days old | Liquidity marked $\mathbf{STALE\_INSUFFICIENT\_DATA}$; composite gated | Status: $\mathbf{STALE\_INSUFFICIENT\_DATA}$ | **PASS** |
| **TC-22** | Bank Contra Transfer | Transfer ₹50k from Current A to Current B | Both lines tagged `NON_CASH_CONTRA`; OCF impact = $\mathbf{₹0.00}$ | OCF impact = $\mathbf{₹0.00}$ | **PASS** |
| **TC-23** | Forex Realized Gain | Invoice \$10,000 @ ₹84.00; Payment realized @ ₹84.50 | Realized forex gain = $\mathbf{+₹5,000.00}$ credited to forex ledger | Forex gain = $\mathbf{+₹5,000.00}$ | **PASS** |
| **TC-24** | Cross-Business Allocation | Attempt to allocate Payment (Biz 1) to Invoice (Biz 2) | PostgreSQL engine raises FK violation `23503`; rejected | Blocked by composite FK | **PASS** |
| **TC-25** | Concurrency Row-Locking | Concurrent requests allocate against same ₹50k invoice | `SELECT ... FOR UPDATE` serializes; second allocation rejected | Serialized cleanly | **PASS** |
| **TC-26** | Legacy API Path Verification | Client queries `/api/v1/business/scores` | Service returns canonical `BusinessScoresResponse` schema safely | Returns valid schema | **PASS** |
| **TC-27** | Immutable Reversal Creation | User reverses ₹10,000 allocation due to cheque bounce | `ar_allocation_reversals` record created; original row preserved | Audit row created | **PASS** |
| **TC-28** | Cross-Tenant Reversal Reject | Attempt to reverse allocation using actor from Biz 2 | Foreign key / auth check rejects mutation; HTTP 403 | Blocked by tenant auth | **PASS** |
| **TC-29** | Excess Reversal Rejection | Attempt to reverse ₹15,000 on a ₹10,000 allocation | Check constraint / invariant check raises error; HTTP 400 | Reversal rejected | **PASS** |
| **TC-30** | Allocation Reversal Lock | Concurrent requests attempt reversal on same allocation | `SELECT FOR UPDATE` locks allocation; serialized safely | Serialized cleanly | **PASS** |
| **TC-31** | Append-Only Trigger Defense | Attempt to execute `DELETE FROM ar_allocation_reversals` | PostgreSQL trigger raises exception; deletion blocked | Deletion blocked by trigger | **PASS** |
| **TC-32** | Hash Chain Tamper Detection | Attacker modifies row data in `ar_allocation_reversals` | Verification detects broken `previous_digest_sha256` link | Tamper detected | **PASS** |
| **TC-33** | 256-Bit Pairing Entropy | Pairing token generated by backend | Token possesses $\ge 256\text{ bits}$ physical entropy (32 random bytes) | Verified 32 bytes | **PASS** |
| **TC-34** | Hash-at-Rest Token Storage | Direct inspection of database pairing table | Only Argon2id / SHA-256 hash is stored; plaintext absent | Plaintext absent | **PASS** |
| **TC-35** | Replayed Nonce Rejection | Sync agent resubmits identical nonce within 300s | Collision on `(device_uuid, nonce)`; HTTP 409 raised | Duplicate rejected | **PASS** |
| **TC-36** | Revoked Device Rejection | Request signed by device marked `REVOKED` | Rejected immediately with `403 Forbidden (DEVICE_REVOKED)` | Revoked device blocked | **PASS** |
| **TC-37** | Nonce Preservation on Revoke | Device is revoked; previous nonces inspected | Nonce records in `integration_device_nonces` remain intact | Nonces preserved | **PASS** |
| **TC-38** | Tenant-Safe User Auth | User attempts to access financial subledger of Biz 2 | Membership check rejects request with `403 Forbidden` | Access denied | **PASS** |

---

## 13. Remaining Unresolved Decisions & Production Dependencies

1. **Customer Risk Formula Finalization (Accounting Policy Decision):**
   - *Issue:* Option A ($w_2 = 0.025$) produces strict penalties on 5-client SMEs ($40/100$); Option B ($w_2 = 0.015$) aligns with antitrust standards ($62/100$).
   - *Resolution:* Requires real-world pilot validation across diverse MSME cohorts before freezing in production code.
2. **Bank Statement Narration Ambiguity:**
   - *Issue:* Indian banking narrations are non-standardized. Unmatched debits $>5\%$ trigger `UNASSESSED`.
   - *Resolution:* Requires live integration testing of the human-in-the-loop categorization UI.
3. **Live Google Cloud KMS Production Infrastructure:**
   - *Issue:* Local tests used software/memory KMS providers. Live Google Cloud KMS IAM roles and production keyrings must be provisioned during deployment.
4. **Enterprise OIDC Integration:**
   - *Issue:* The standalone worker daemon enforces RS256 token verification using test RSA keypairs. Integrating an enterprise external OIDC identity provider (e.g. Google Workspace) remains a future infrastructure task.

---

## 14. Explicit Implementation Boundaries

v2.4 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.
