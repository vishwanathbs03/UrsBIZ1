# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v2.7)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 2.7 (Targeted Final Validated Architecture Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ASSESSMENT)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v2.7.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Version and Document Status

This document constitutes the formal, self-contained architecture and mathematical specification for Wave 2 of the UrsBiz platform. It supersedes all prior proposals (v2.1 through v2.6).

- **Implementation Authorization:** **WITHHELD**. No application source code, database migrations, SQL schemas, packages, or test files have been altered or executed.
- **Architectural Scope:** Establishes deterministic financial calculations, audit-grade subledger data flows, multi-statement banking ingestion, inventory invariants, and the Business Health Score (BHS) framework on top of the verified Wave 1 cryptographic foundation.

---

## 2. Baseline Commit and Scope

- **Repository:** `D:\UrsBIZ2`
- **Active Branch:** `main`
- **Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300`
- **Wave 1 Foundation:** Complete and verified on GitHub `origin/main`. Comprises Accounts Receivable (AR) and Accounts Payable (AP) subledgers in canonical integer paise, sequential cryptographic SHA-256 audit hash chains, Ed25519 asymmetric audit signing service with Google Cloud KMS integration, PostgreSQL `SECURITY DEFINER` stored procedures, and migration downgrade occupancy guards.

---

## 3. Executive Summary of v2.7 Corrections

| # | Focus Area | Defect / Limitation in v2.6 | Authoritative Resolution in v2.7 | Specification Category |
|---|---|---|---|---|
| **A** | **Negative Bank-Balance Classification** | v2.6 stated an overdrawn balance becomes an unauthorized default if sanction documents are not uploaded within 7 banking days; lacked intermediate evidence quarantine. | Established multi-stage reconciliation protocol with intermediate **`UNVERIFIED_NEGATIVE_BALANCE`** and **`INSUFFICIENT_EVIDENCE`** states. Re-framed the 7-day period as a review milestone rather than automatic proof of default. Defined required evidence, roles, and qualified metric badges (`[LIQUIDITY_PROVISIONAL]`). | Accounting & Operational Risk Specification |
| **B** | **Dual Manufacturing Examples** | TC-01B (COGS = ₹228L) and Section 4.3 (COGS = ₹224.5L) had different inputs without explicit distinction of their separate roles. | Explicitly distinguished **TC-01B** as an independent simplified unit-test regression dataset (zero returns/write-offs) and **Section 8.2** as a comprehensive multi-period enterprise worked example (with returns, write-offs, and shrinkage). Confirmed formulas and outputs are internally consistent within each dataset. | Testing & Accounting Specification |
| **C** | **Audit Adjustment Sign Ambiguity** | Invariant used ambiguous $\pm \text{Adj}_{\text{audit}}$ notation. | Standardized on unambiguous signed adjustment: $\text{COGS}_{\text{sales}} \equiv \text{GrossAdditions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{Writeoffs} + \text{Adj}_{\text{audit}}$, where $+ \text{Adj}_{\text{audit}}$ is verified physical surplus ($>0$) and negative is verified physical shrinkage ($<0$). Verified with numerical proof balancing to the exact rupee. | Mathematical Invariant |
| **D** | **Deduplication with Missing Reference Numbers** | 5-tuple deduplication assumed a bank reference number is always present, risking false duplicates or unhandled collisions. | Defined dual-path deduplication: **Path 1** uses primary 5-tuple (`account_id`, `value_date`, `amount_paise`, `ref_no`, `running_balance`); **Path 2** uses fallback composite fingerprint (`account_id`, `value_date`, `amount_paise`, `direction`, `normalized_narration`, `running_balance`). Prohibited silent discards; established row index and file hash idempotency for re-uploads; mandated human review for cross-file collisions lacking running balances. | Ingestion Architecture Invariant |
| **E** | **Revenue Stability Edge Cases** | Behavior for $k=M$, dormant enterprises, negative net revenue, and missing periods lacked complete algorithmic specifications. | Formulated exhaustive rules: $k=M$ returns **`UNASSESSED (INSUFFICIENT_HISTORY)`**; dormant or negative mean returns $\mathbf{0.0 / 100}$; unrecorded missing periods strictly return **`UNASSESSED (MISSING_PERIODS)`** without converting gaps to zero; genuine zero months widen $CV$. Preserved T12M primary vs T13W provisional distinction. | Algorithmic Specification |
| **F** | **Manufacturing Overhead Allocation** | Capitalized all overhead into inventory without distinguishing variable from fixed overhead or addressing idle capacity. | Delineated Variable MOH from Fixed MOH. Formally integrated Ind AS 2 / AS-2 paragraph 13 normal-capacity absorption: abnormal idle capacity costs and abnormal spoilage **must not be capitalized into inventory** and are expensed to P&L. Specified handling when normal capacity is undocumented: flagged as **`PROVISIONAL (OVERHEAD_ALLOCATION_UNVERIFIED)`**. | Cost Accounting Policy |
| **G** | **Test Evidence & POS Boundaries** | Reports cited 39 tests without clarifying historical claim boundaries, used local file URLs, and blurred backend nonce tests with POS device integration. | Stratified inventory into 4 transparent tiers: (1) Mathematical Recalculations, (2) Design-Level Acceptance Criteria, (3) Historical Wave 1 Test Claims (documented in repository closure reports), and (4) Wave 2 Pending Tests. Replaced local file URLs with relative repository paths. Confirmed TC-35 verifies backend reversal nonces, whereas hardware POS device tests (TC-33, TC-34, TC-36, TC-37) remain Category 2 design criteria. | Quality Assurance Audit |

---

## 4. Complete Wave 2 Architecture Proposal

Wave 2 transitions UrsBiz from an authoritative subledger and cryptographic foundation to a deterministic financial intelligence engine. The architecture adheres to five core principles:
1. **Deterministic Calculation:** Financial metrics (DSO, DPO, DIO, CCC, OCF, Runway, Debt Coverage, BHS) are evaluated exclusively via closed-form mathematical equations over verified underlying ledger entries. Statistical heuristics and LLM hallucinations are prohibited from core calculations.
2. **Provenance Traceability:** Every metric links back to immutable underlying transactions, bank statement lines, or invoice records signed with Ed25519 asymmetric keys in Wave 1.
3. **Integer Currency Canonicalization:** All financial quantities are tracked in minor currency units (paise) stored as 64-bit integers (`bigint`), eliminating binary floating-point roundoff errors.
4. **Explicit Gating on Incomplete Evidence:** Missing bank statements, unverified debts, or incomplete periods transition the affected metric to `UNASSESSED` or `PROVISIONAL`. Missing values are never fabricated.
5. **Multi-Tenant Isolation:** Complete logical and cryptographic isolation across business organizations is enforced at the database schema, row-level policy, and application token layers.

```mermaid
flowchart TD
    subgraph Wave1Foundation["Wave 1 Foundation (Committed Baseline: 76f8ee2)"]
        AR["AR Subledger (Invoices, Payments, Allocations)"]
        AP["AP Subledger (Vendor Bills, Payments, Allocations)"]
        Audit["Sequential SHA-256 Hash Chain & Ed25519 Signing"]
        SecDef["SECURITY DEFINER Transition Procedures"]
    end

    subgraph Wave2Ingestion["Wave 2 Banking & Operational Ingestion"]
        BankIngest["Bank Statement Parser (CSV & MT940)"]
        DedupEngine["Dual-Path Deduplication (5-Tuple & Fallback Fingerprint)"]
        ContraMatcher["Two-Legged Contra Reconciliation Engine"]
        NegQuarantine["Negative Balance Quarantine & Verification Gate"]
    end

    subgraph Wave2Intelligence["Wave 2 Deterministic Calculation Engine"]
        CashFlowEngine["Two-Account MECE OCF & CFADS Engine"]
        WC_Engine["Sector-Specific Working Capital Engine (DSO, DIO, DPO, CCC/OCC)"]
        StabilityEngine["Revenue Stability & Volatility Engine (CMGR, CV)"]
        SolvencyEngine["Tiered Debt & Contractual Runway Engine (Cov_90, DSCR)"]
        BHS_Composite["Business Health Score Framework (BHS-6 & BHS-4)"]
    end

    AR --> WC_Engine
    AP --> WC_Engine
    BankIngest --> DedupEngine --> ContraMatcher --> NegQuarantine
    NegQuarantine --> CashFlowEngine
    CashFlowEngine --> SolvencyEngine
    WC_Engine --> BHS_Composite
    CashFlowEngine --> BHS_Composite
    StabilityEngine --> BHS_Composite
    SolvencyEngine --> BHS_Composite
    Audit -.->|Cryptographic Provenance| BHS_Composite
```

---

## 5. Financial Data Model and Ingestion Architecture

### 5.1 Dual-Path Bank Transaction Deduplication Architecture
To handle diverse banking formats where reference numbers (UTR, cheque numbers) may be blank or omitted, UrsBiz enforces a two-path deduplication pipeline:

```mermaid
flowchart TD
    TxLine["Ingested Bank Statement Transaction Line"] --> CheckRef{"Is Bank Reference Number (ref_no)<br/>Populated & Non-Empty?"}
    
    CheckRef -- Yes --> Path1["PATH 1: Primary 5-Tuple Hash<br/>SHA-256(account_id || value_date || amount_paise || ref_no || running_balance)"]
    CheckRef -- No --> Path2["PATH 2: Fallback Composite Fingerprint<br/>SHA-256(account_id || value_date || amount_paise || direction || norm_narration || running_balance)"]
    
    Path1 --> MatchDB{"Exact Hash Exists in Database<br/>for This Account?"}
    Path2 --> MatchDB
    
    MatchDB -- Hash Not Found --> InsertTx["INSERT TRANSACTION<br/>(Committed to bank_statement_lines)"]
    MatchDB -- Hash Exists --> CheckContext{"Is Transaction from Re-upload<br/>of Same Statement File?"}
    
    CheckContext -- Same File Hash + Row Index --> SkipIdempotent["SKIP IDEMPOTENTLY<br/>(Duplicate Statement Upload Prevented)"]
    CheckContext -- Different File / Missing Running Balance --> HumanReview["FLAG FOR HUMAN REVIEW<br/>(Ambiguous Collision; Never Silently Discarded)"]
```

#### Deduplication Path Definitions:
1. **Path 1 — Reference Number Available:**
   $$H_{\text{tx, ref}} = \text{SHA-256}(\text{account\_id} \parallel \text{value\_date} \parallel \text{amount\_paise} \parallel \text{ref\_no} \parallel \text{running\_balance})$$
   - *Mandatory Fields:* `account_id`, `value_date`, `amount_paise`, `ref_no`, `running_balance`.
   - *Automated Rule:* If $H_{\text{tx, ref}}$ matches an existing record in the account, it is identified as a duplicate and skipped idempotently.
2. **Path 2 — Reference Number Missing / Blank:**
   $$H_{\text{tx, fallback}} = \text{SHA-256}(\text{account\_id} \parallel \text{value\_date} \parallel \text{amount\_paise} \parallel \text{direction} \parallel \text{normalized\_narration} \parallel \text{running\_balance})$$
   - *Mandatory Fields:* `account_id`, `value_date`, `amount_paise`, `direction` (`CREDIT` or `DEBIT`), `running_balance`.
   - *Normalized Narration:* Stripped of leading/trailing whitespace, punctuation, and converted to lowercase.
3. **Preservation of Legitimate Identical Transactions:**
   - Two distinct transactions of identical amount on the same day (e.g. two separate ₹5,000 cash withdrawals) possess different line-by-line running balances ($B_{\text{running}, 1} \neq B_{\text{running}, 2}$), resulting in distinct hash keys.
   - If `running_balance` is unavailable from the bank export, row index ($r$) within the statement file distinguishes identical lines.
   - **Absolute Invariant:** The system **never silently discards** a transaction solely because its fallback fingerprint matches another transaction across different statement files. Unresolved collisions are flagged for human review.

### 5.2 Bank Statement Coverage Verification Invariants
A user upload timestamp is **provenance metadata only**; it provides zero evidence of bank balance coverage. Coverage is bounded strictly by the statement period end date ($D_{\text{period\_end}}$).

To ensure complete coverage across multiple statements, UrsBiz enforces five invariants:
1. **Closing Balance Invariant:** $B_{\text{close}} \equiv B_{\text{open}} + \sum \text{Credits} - \sum \text{Debits}$. Any discrepancy raises `STATEMENT_ARITHMETIC_MISMATCH`.
2. **Sequential Continuity Invariant:** For consecutive statements $S_{t-1}$ and $S_t$, $B_{\text{open}}(S_t) \equiv B_{\text{close}}(S_{t-1})$. Discrepancies raise `BALANCE_CONTINUITY_BREAK`.
3. **Coverage Gap Gating Invariant:** If $D_{\text{start}}(S_t) > D_{\text{end}}(S_{t-1}) + 1\text{ calendar day}$, an unverified window exists. The account transitions to `STATEMENT_COVERAGE_GAP_UNVERIFIED`, gating composite scoring.
4. **Running Balance Line Integrity:** For every row $k$, $B_{\text{running}, k} \equiv B_{\text{running}, k-1} + \text{Credit}_k - \text{Debit}_k$.
5. **Freshness Multiplier ($\lambda_{\text{fresh}}$):** Evaluated strictly against verified coverage cutoff $T_{\text{cov}} = (\text{as\_of\_date} - D_{\text{period\_end}}) / 86400\text{s}$:
   $$\lambda_{\text{fresh}}(T_{\text{cov}}) = \begin{cases}
   \text{INVALID\_FUTURE\_DATE}, & T_{\text{cov}} < 0.0 \\
   1.0000, & 0.0 \le T_{\text{cov}} \le 7.0 \\
   1.0000 - \left(\frac{T_{\text{cov}} - 7.0}{23.0}\right) \times 0.2000, & 7.0 < T_{\text{cov}} \le 30.0 \\
   0.8000 - \left(\frac{T_{\text{cov}} - 30.0}{15.0}\right) \times 0.3000, & 30.0 < T_{\text{cov}} \le 45.0 \\
   \text{STALE\_INSUFFICIENT\_DATA}, & T_{\text{cov}} > 45.0
   \end{cases}$$

---

## 6. Bank Reconciliation and Negative-Balance Classification Architecture

### 6.1 Multi-Stage Negative Balance Reconciliation Protocol
An overdrawn bank balance does not automatically constitute an unauthorized overdraft or a banking default. UrsBiz enforces an intermediate quarantine state: **`UNVERIFIED_NEGATIVE_BALANCE`**.

```mermaid
flowchart TD
    RawNeg["Parsed Statement Closing Balance < 0.00"] --> Quarantined["STATUS: UNVERIFIED_NEGATIVE_BALANCE<br/>(Quarantined; Automatic Default Blocked)"]
    
    Quarantined --> Stage1{"Stage 1: Statement Arithmetic Check<br/>Open + Credits - Debits == Close?"}
    Stage1 -- Fail --> ParseErr["REJECT IMPORT<br/>(Statement Math Corrupted)"]
    Stage1 -- Pass --> Stage2{"Stage 2: Value-Date Float Check<br/>Deficit Cleared by Value Date Timing?"}
    
    Stage2 -- Resolved --> FloatClear["CLEAR FLOAT<br/>(Value Date Corrected; Balance >= 0)"]
    Stage2 -- Still Negative --> Stage3{"Stage 3: Bank Correction Check<br/>Same-Day Bank Clerical Error Reversal?"}
    
    Stage3 -- Corrected --> ContraClear["NEUTRALIZE CONTRA<br/>(Clerical Error Reversed; Balance >= 0)"]
    Stage3 -- Still Negative --> Stage4{"Stage 4: Bounced Payment Check<br/>Dip Caused by Dishonored Customer Cheque?"}
    
    Stage4 -- Bounced Dip --> BouncedContra["BOUNCED_PAYMENT_CONTRA<br/>(Subledger Restored; Cash Deficit Neutralized)"]
    Stage4 -- Still Negative --> Stage5{"Stage 5: Facility Sanction Review<br/>Active OD/CC Sanction Letter Uploaded?"}
    
    Stage5 -- Valid Limit & In-Bounds --> AuthOD["STATUS: AUTHORIZED_OVERDRAFT_LIABILITY<br/>(L_overdraft = |Balance|; Asset Cash = 0.00)"]
    Stage5 -- Valid Limit & Exceeded --> LimitBreach["STATUS: SANCTIONED_LIMIT_BREACH<br/>(Excess Above DP Overdrawn; S_liq = 0.0)"]
    Stage5 -- Evidence Incomplete --> Insufficient["STATUS: INSUFFICIENT_EVIDENCE<br/>(7-Day Document Milestone; Liquidity Qualified)"]
    Stage5 -- Verified No Facility Exists --> UnauthDefault["STATUS: UNAUTHORIZED_NEGATIVE_BALANCE_DEFAULT<br/>(Technical Default Confirmed; S_liq = 0.0)"]
```

### 6.2 Evidence Standards and Workflow Roles

| Negative Balance Classification | Required Evidentiary Standard | Review & Approval Authority | Impact on Liquidity ($S_{\text{liq}}$) & Solvency ($S_{\text{solv}}$) |
|---|---|---|---|
| **`UNVERIFIED_NEGATIVE_BALANCE`** | Initial parsed state upon statement ingestion. | Automated Ingestion Pipeline. | Liquid cash asset $C_i = 0.00$. Runway marked **`[LIQUIDITY_PROVISIONAL]`**. |
| **`INSUFFICIENT_EVIDENCE`** | Stages 1–4 passed without resolving deficit; sanction documentation unuploaded or incomplete. | MSME Business Owner notified; Compliance Reviewer assigned. | 7-banking-day review milestone initiated. Liquid cash $C_i = 0.00$; negative balance included in provisional debt liabilities ($L_{\text{overdraft}}$). BHS-6 marked **`QUALIFIED`**. |
| **`AUTHORIZED_OVERDRAFT_LIABILITY`** | Active Bank Sanction Letter, Facility Agreement, or bank statement header confirming `Sanctioned Limit` / `Drawing Power (DP)` $\ge |\text{Balance}|$. | Verified by Credit Operations or OCR Sanction Validator. | Liquid cash asset $C_i = 0.00$. Negative balance recognized as short-term borrowing liability ($L_{\text{overdraft}}$). Evaluated under normal solvency rules. |
| **`SANCTIONED_LIMIT_BREACH`** | Valid sanction exists, but $|\text{Balance}| > \text{Sanctioned Limit} / \text{DP}$. | Verified by Credit Operations. | Acute credit limit breach. $S_{\text{liq}} = \mathbf{0.0 / 100}$; critical covenant breach alert raised. |
| **`UNAUTHORIZED_NEGATIVE_BALANCE_DEFAULT`** | Affirmative evidence that **no facility exists** (e.g. bank letter confirming zero credit facility, non-borrowing account terms, or owner confirmation). | Requires dual sign-off: System Flag + Credit Analyst Confirmation. | Technical banking default confirmed. $S_{\text{liq}} = \mathbf{0.0 / 100}$; contractual runway set to $0.0\text{ days}$. |

> [!IMPORTANT]
> **The 7-Banking-Day Milestone:** The 7-day period is an administrative document-request milestone, **not automatic proof of unauthorized borrowing**. If documents remain unavailable after 7 days, the account remains in `INSUFFICIENT_EVIDENCE` with qualified metrics, rather than fabricated into technical default.

---

## 7. Cash-Flow Calculations

### 7.1 Two-Account Consolidated Worked Example (Exact Reconciliation)
Using the category amounts from Section 2 of the architecture:
- **Account A (Primary Current Account):**
  - Opening Balance: $\mathbf{+₹9,00,000.00}$
  - External Credits: Customer Collections ₹32,00,000 + Scrap Sales ₹1,00,000 + Term Loan ₹2,00,000 $= \mathbf{+₹35,00,000.00}$
  - External Debits: Suppliers ₹16,00,000 + Payroll/Rent ₹7,50,000 + CNC Machine (CapEx) ₹4,00,000 + Loan EMI ₹2,00,000 + GST Challan ₹2,00,000 $= \mathbf{-₹31,50,000.00}$
  - Internal Transfer Sent to Account B (`NON_CASH_CONTRA`): $\mathbf{-₹50,000.00}$
  - Account A Closing Balance: $9\text{L} + 35\text{L} - 31.5\text{L} - 0.5\text{L} = \mathbf{+₹12,00,000.00}$ (Liquid Cash Asset)
- **Account B (Disbursement & Tax Account):**
  - Opening Balance: $\mathbf{+₹1,00,000.00}$
  - Internal Transfer Received from Account A (`NON_CASH_CONTRA`): $\mathbf{+₹50,000.00}$
  - External Debits: Advance Tax ₹1,00,000 + Owner Personal Drawings ₹1,00,000 $= \mathbf{-₹2,00,000.00}$
  - Account B Closing Balance: $1\text{L} + 0.5\text{L} - 2\text{L} = \mathbf{-₹50,000.00}$ (`INSUFFICIENT_EVIDENCE` quarantine)

#### Consolidated Enterprise Reconciliation:
- Total Opening Cash: $₹9,00,000 + ₹1,00,000 = \mathbf{₹10,00,000.00}$
- Gross External Inflows: $\mathbf{+₹35,00,000.00}$
- Gross External Outflows: $₹31,50,000 + ₹2,00,000 = \mathbf{-₹33,50,000.00}$
- Internal Transfers: $\pm ₹50,000.00$ net strictly to $\mathbf{₹0.00}$.
- Net External Statement Cash Flow: $+₹35,00,000 - ₹33,50,000 = \mathbf{+₹1,50,000.00}$.
- Consolidated Net Closing Cash Position: $₹10,00,000 + ₹1,50,000 = \mathbf{+₹11,50,000.00}$.
- **Unrestricted Liquid Cash Reserve ($C_{\text{unrestricted}}$):** $\max(0, ₹12\text{L}) + \max(0, -₹0.5\text{L}) = \mathbf{₹12,00,000.00}$.
- **Provisional Overdraft Liability ($L_{\text{overdraft}}$):** $|\min(0, -₹50,000)| = \mathbf{₹50,000.00}$.

### 7.2 Ten MECE Category Cash-Flow Mapping

| Category Code | Description | Cash Flow Classification (Ind AS 7 / AS-3) | Liquidity Outflow ($\text{Outflow}_{\text{mo}}$) |
|---|---|---|:---:|
| `INFLOW_CUSTOMER_COLLECTION` | Realized customer invoice payments | Operating Cash Flow (OCF Inflow) | Excluded |
| `INFLOW_OTHER_OPERATING` | Incidental operating scrap/subsidies | Operating Cash Flow (OCF Inflow) | Excluded |
| `INFLOW_NON_OPERATING` | Bank loans, equity capital infusions | Financing Cash Flow (CFF Inflow) | Excluded |
| `OUTFLOW_TRADE_SUPPLIER` | Trade vendor bill settlements | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_DIRECT_OPEX` | Direct factory payroll, rent, utilities | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_STATUTORY_TAX` | GST PMT-06 challans, advance income tax | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_CAPEX` | Fixed assets, plant machinery, vehicles | Investing Cash Flow (CFI Outflow) | Excluded |
| `OUTFLOW_FINANCING_DEBT` | Bank loan principal EMIs, debt interest | Financing Cash Flow (CFF Outflow) | Excluded (Debt pool) |
| `OUTFLOW_EQUITY_DRAWINGS` | Owner personal drawings, dividends | Financing Cash Flow (CFF Outflow) | Excluded |
| `NON_CASH_CONTRA` | Inter-account internal bank transfers | Balance Sheet Contra Entry | Excluded |

### 7.3 Accounting Policy Standards (Interest, Fees, Unsplit EMIs)
1. **Interest Paid Classification (Ind AS 7.33):** Classified consistently under **Financing Cash Flow (CFF)** for non-financial MSMEs. This keeps Operating Cash Flow (OCF) pure as operational cash generation before debt service costs, enabling decoupled $\text{CFADS} = \text{OCF}_{\text{pre-debt}}$.
2. **Bank Fee Segregation:**
   - Borrowing-related charges (loan appraisal, mortgage stamping, bank guarantee fees) $\implies$ `OUTFLOW_FINANCING_DEBT` (Financing).
   - Ordinary operational fees (ledger folio, NEFT/RTGS, SMS charges, cheque books) $\implies$ `OUTFLOW_DIRECT_OPEX` (Operating).
3. **Unsplit EMI Policy:**
   - Lump-sum debits without loan schedule are tagged `OUTFLOW_FINANCING_DEBT_UNSPLIT` under CFF.
   - The engine **refuses to fabricate** the principal/interest split. Solvency and interest coverage metrics are marked **`UNASSESSED (UNSPLIT_LOAN_EMI)`** until amortization schedules are ingested.

---

## 8. Manufacturing, Trading, Retail, and Service Financial Calculations

### 8.1 The Complete Universal Inventory Movement Invariant
Let total physical inventory be $I = \text{Raw Materials (RM)} + \text{Work-in-Progress (WIP)} + \text{Finished Goods (FG)}$.  
Inventory Change: $\Delta I = I_{\text{close}} - I_{\text{open}}$.

Physical stock movement balances according to the identity:
$$I_{\text{close}} \equiv I_{\text{open}} + \text{GrossAdditions} - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{COGS}_{\text{sales}} - \text{Writeoffs} + \text{Adj}_{\text{audit}}$$

Solving for Cost of Goods Sold on Sales ($\text{COGS}_{\text{sales}}$):
$$\mathbf{\text{COGS}_{\text{sales}} \equiv \text{GrossAdditions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{Writeoffs} + \text{Adj}_{\text{audit}}}$$

Where:
- $\text{GrossAdditions} = \text{Purchases}_{\text{RM}} + \text{Direct Labour} + \text{Manufacturing Overhead (MOH)}$.
- $\text{Returns}_{\text{purch}}$: Defective raw materials returned to suppliers.
- $\text{Returns}_{\text{sales}}$: Customer sales returns restocked at cost.
- $\text{Writeoffs}$: Obsolete/damaged stock expensed to P&L under `INVENTORY_WRITEOFF_EXPENSE`.
- **$\text{Adj}_{\text{audit}}$ (Signed Physical Audit Adjustment):**
  - $\text{Adj}_{\text{audit}} > 0$ (positive) = **Verified inventory surplus** (physical stock found; count > book).
  - $\text{Adj}_{\text{audit}} < 0$ (negative) = **Verified inventory shrinkage** (physical stock missing/unaccounted; count < book).

### 8.2 Distinct Manufacturing Datasets (TC-01B vs. Comprehensive Example)

> [!IMPORTANT]
> **Clarification of Datasets:** The v2.7 architecture maintains two distinct manufacturing datasets designed for different purposes. TC-01B is an isolated unit-test dataset with zero adjustments, whereas Section 8.2 is a comprehensive enterprise life-cycle scenario. They are not expected to produce matching results.

#### Dataset 1: TC-01B Independent Simplified Test Dataset (Unit Test Standard)
- Purpose: Unit-level regression testing of standard triple-tier cost conversion without returns or write-offs.
- Inputs:
  - $\text{RMC} = ₹1,80,00,000.00$
  - $\text{Direct Labour} = ₹35,00,000.00$
  - $\text{Manufacturing Overhead (MOH)} = ₹15,00,000.00$
  - $\text{WIP Delta } (\Delta\text{WIP}) = +₹4,00,000.00$
  - $\text{FG Delta } (\Delta\text{FG}) = -₹2,00,000.00$
  - Returns, Write-offs, and $\text{Adj}_{\text{audit}} \equiv 0.00$.
- Calculation:
  $$\text{COGM} = (180\text{L} + 35\text{L} + 15\text{L}) - (+4\text{L}) = 230\text{L} - 4\text{L} = ₹2,26,00,000.00$$
  $$\text{COGS} = 226\text{L} - (-2\text{L}) = \mathbf{₹2,28,00,000.00}$$

#### Dataset 2: Comprehensive Multi-Period Enterprise Worked Example (with Adjustments)
- Purpose: End-to-end enterprise demonstration incorporating vendor returns, scrap write-offs, customer returns, and physical audit shrinkage.
- Inputs:
  - Opening Inventory: $\text{RM}_1 = ₹25\text{L}$, $\text{WIP}_1 = ₹12\text{L}$, $\text{FG}_1 = ₹20\text{L} \implies I_{\text{open}} = \mathbf{₹57,00,000.00}$.
  - Closing Inventory: $\text{RM}_2 = ₹15\text{L}$, $\text{WIP}_2 = ₹16\text{L}$, $\text{FG}_2 = ₹18\text{L} \implies I_{\text{close}} = \mathbf{₹49,00,000.00}$.
  - Inventory Delta: $\Delta I = 49\text{L} - 57\text{L} = \mathbf{-₹8,00,000.00}$.
  - Gross RM Purchases: $₹1,70,00,000.00$.
  - Purchase Returns to Vendors ($\text{Returns}_{\text{purch}}$): $\mathbf{₹2,00,000.00}$.
  - Customer Sales Returns at Cost ($\text{Returns}_{\text{sales}}$): $\mathbf{+₹1,50,000.00}$.
  - Inventory Write-offs ($\text{Writeoffs}$): $₹1\text{L} (\text{RM}) + ₹2\text{L} (\text{FG}) = \mathbf{₹3,00,000.00}$.
  - Direct Labour: $\mathbf{₹35,00,000.00}$.
  - Manufacturing Overhead: $\mathbf{₹15,00,000.00}$.
  - Gross Additions $= 170\text{L} + 35\text{L} + 15\text{L} = \mathbf{₹2,20,00,000.00}$.
  - Signed Audit Adjustment ($\text{Adj}_{\text{audit}}$): $\mathbf{-₹50,000.00}$ (Verified physical shrinkage discovered during annual stocktaking).
- Calculation:
  $$\text{COGS}_{\text{sales}} \equiv \text{GrossAdditions} - \Delta I - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{Writeoffs} + \text{Adj}_{\text{audit}}$$
  $$\text{COGS}_{\text{sales}} = ₹2,20,00,000.00 - (-₹8,00,000.00) - ₹2,00,000.00 + ₹1,50,000.00 - ₹3,00,000.00 + (-₹50,000.00)$$
  $$\text{COGS}_{\text{sales}} = 220\text{L} + 8\text{L} - 2\text{L} + 1.5\text{L} - 3\text{L} - 0.5\text{L} = \mathbf{₹2,24,00,000.00}$$
- Physical Inventory Invariant Check:
  $$I_{\text{close}} \equiv I_{\text{open}} + \text{GrossAdditions} - \text{Returns}_{\text{purch}} + \text{Returns}_{\text{sales}} - \text{COGS}_{\text{sales}} - \text{Writeoffs} + \text{Adj}_{\text{audit}}$$
  $$I_{\text{close}} = 57\text{L} + 220\text{L} - 2\text{L} + 1.5\text{L} - 224\text{L} - 3\text{L} - 0.5\text{L} = \mathbf{₹49,00,000.00} \equiv I_{\text{close}}$$
  The equation balances to the exact rupee!

### 8.3 Manufacturing Overhead Allocation Assumptions
In accordance with **Ind AS 2 / AS-2 (paragraph 13)**:
1. **Variable Manufacturing Overhead:** Power, machine consumables, lubricants. Allocated directly based on actual production units.
2. **Fixed Manufacturing Overhead:** Factory rent, equipment depreciation, supervisor salaries.
   - **Normal Capacity Principle:** Allocated based on the **normal capacity** of production facilities (expected average production over regular seasons).
   - **Abnormal Idle Capacity:** If production is abnormally low, fixed overhead is **not** loaded onto remaining units (which would artificially inflate inventory value). Unallocated fixed overhead is expensed immediately to P&L as a period cost.
   - **Abnormal Spoilage:** Catastrophic spoilage or strike costs are expensed to P&L, never capitalized into inventory.
3. **Handling Incomplete Normal Capacity Data:**
   - In MSMEs lacking standard costing records, if production volume exhibits extreme anomalies ($>40\%$ deviation), the engine marks affected metrics as **`PROVISIONAL (OVERHEAD_ALLOCATION_UNVERIFIED)`**, refusing to invent normal capacity numbers.

---

## 9. Financial Ratios and Working-Capital Calculations

### 9.1 Working Capital Core Metrics
- **Days Sales Outstanding (DSO):** $\text{DSO} = \left(\frac{\text{Average Gross AR}}{\text{Gross Credit Sales}}\right) \times 365.0$
- **Days Inventory Outstanding (DIO):** $\text{DIO} = \left(\frac{\text{Average Inventory}}{\text{COGS}}\right) \times 365.0$
- **Days Payable Outstanding (DPO):** $\text{DPO} = \left(\frac{\text{Average AP}}{\text{Credit Purchases}}\right) \times 365.0$
- **Cash Conversion Cycle (CCC):** $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$
- **Operating Cash Cycle (OCC - Services):** $\text{OCC} = \text{DSO} - \text{DPO}$

### 9.2 Provisional Decoupled Component Architecture
In the baseline formula $S_{\text{wc}} = 0.70 S_{\text{dso}} + 0.30 S_{\text{ccc}}$, DSO drives $\approx 85\%$ of the effective variance. UrsBiz specifies a decoupled component architecture:
$$S_{\text{wc, decoupled}} = (w_{\text{dso}} \times S_{\text{dso}}) + (w_{\text{dio}} \times S_{\text{dio}}) + (w_{\text{dpo}} \times S_{\text{dpo}})$$

- **Manufacturing:** $0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
- **Wholesale Trading:** $0.50 S_{\text{dso}} + 0.30 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
- **Cash Retail:** $0.65 S_{\text{dio}} + 0.35 S_{\text{dpo}}$ ($\text{DSO} \equiv 0$)
- **Services:** $0.70 S_{\text{dso}} + 0.30 S_{\text{dpo}}$ ($\text{DIO} \equiv \text{N/A}$)

> [!NOTE]
> All decoupled weights are formally designated as **Provisional Specification (Subject to MSME Pilot Calibration)**. The v2.4 baseline formula is retained for historical test verification.

---

## 10. BHS Scoring and Eligibility Framework

### 10.1 Six Pillars of Financial Intelligence
1. **Profitability ($S_{\text{prof}}$ - Weight: 25% in BHS-6 / 30% in BHS-4):** Operating Profit Margin (OPM).
2. **Liquidity ($S_{\text{liq}}$ - Weight: 20% in BHS-6 / 30% in BHS-4):** Unrestricted cash buffer ($B_{\text{mo}}$) and 90-day debt coverage ($\text{Cov}_{90}$).
3. **Working Capital ($S_{\text{wc}}$ - Weight: 20% in BHS-6 / 25% in BHS-4):** Sector-matched CCC / OCC scoring.
4. **Revenue Stability ($S_{\text{rev}}$ - Weight: 15% in BHS-6 / 15% in BHS-4):** CMGR and volatility ($CV$).
5. **Solvency & Debt ($S_{\text{solv}}$ - Weight: 10% in BHS-6 / N/A in BHS-4):** $\text{DSCR}_{\text{cash}}$ and ICR.
6. **Customer Risk ($S_{\text{cust}}$ - Weight: 10% in BHS-6 / N/A in BHS-4):** Top-1% share and HHI counterparty risk.

### 10.2 Absolute Prohibition on Silent Weight Renormalization
If any required component is missing, the system **must never silently renormalize** remaining weights (e.g. dividing scores by $0.80$). It emits either **BHS-6** (all 6 pillars verified), **BHS-4** (under approved Zero-Debt or Retail Cash profiles with fixed 30/30/25/15 weights), or halts with **`STATUS: UNASSESSED`**.

---

## 11. Revenue Stability: Algorithmic Edge-Case Rules

$$S_{\text{rev}} = \max\left(0.0, \min\left(100.0, 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)\right)\right)$$

Where $\text{CMGR}_{\%}$ is in **percentage points** ($[-100.0, +\infty)$), $s = \sqrt{\frac{1}{M-1} \sum (S_i - \bar{S})^2}$, and $CV = s / \bar{S}$.

### Exhaustive Edge-Case Taxonomy:
1. **All 12 Months Zero Revenue:** Commercially dormant enterprise. $\bar{S} = 0, s = 0$. Status: **`ASSESSED_DORMANT`**, $S_{\text{rev}} = \mathbf{0.0 / 100}$.
2. **All 12 Months Negative Net Revenue:** Cumulative returns exceed sales in all months. $\bar{S} < 0$. Status: **`ASSESSED_DEFICIT`**, $S_{\text{rev}} = \mathbf{0.0 / 100}$.
3. **Mean Net Revenue Zero or Negative ($\bar{S} \le 0$):** $CV$ is mathematically undefined. Status: **`ASSESSED_NET_ZERO`**, $S_{\text{rev}} = \mathbf{0.0 / 100}$.
4. **First Positive Revenue Month is the Final Month ($k=M$):** Exactly 1 positive observation exists. Compound growth rate is mathematically undefined ($M-k = 0$). Status: **`UNASSESSED (INSUFFICIENT_HISTORY)`** (refuses to compute undefined growth; minimum 3 positive periods required).
5. **Missing Monthly Periods (Unrecorded Gaps):** If months are missing from the series, the system **strictly refuses to convert missing months to zero**. Status: **`UNASSESSED (MISSING_PERIODS)`**.
6. **Genuine Zero-Revenue Months Between Positive Months:** Valid operating periods with zero sales. Included in $M=12$ sample, properly widening $CV$ and penalizing volatility.
7. **Negative Revenue Caused by Returns / Credit Notes:** Genuine commercial returns. Recorded as negative net revenue, properly penalizing sample variance $s^2$. If final month $S_M \le 0 \implies \text{CMGR}_{\%} = -100.0\%$.
8. **Negative Values from Unclassified Data-Entry Errors:** Quarantined as `DATA_INTEGRITY_ANOMALY` and excluded from revenue until verified by human review.

---

## 12. Debt Evidence and Solvency Classification

### 12.1 Four-Tier Debt Verification Architecture
1. **Tier A (Independently Verified Zero Debt):** 365d clean bank statements across all accounts + clean MCA-21 charge search + clean credit bureau report + signed KMP declaration. (Permits BHS-4).
2. **Tier B (Bank-Verified Zero Debt):** 365d clean bank statements + owner declaration (bureau search absent). (Permits BHS-4 with advisory badge `[BHS-4: Bureau Search Pending]`).
3. **Tier C (Owner-Declared Zero Debt):** Declaration only; bank statements incomplete ($<365$ days). (Blocks BHS-4 & BHS-6; `UNVERIFIED_DEBT_DECLARATION`).
4. **Tier D (Missing Debt Data):** No debt disclosed and bank coverage partial. (Blocks scoring; `MISSING_DEBT_DATA`).

### 12.2 Limitations of MCA-21 Portal Search
An MCA-21 clean search **does not prove zero debt**: it covers only corporate entities (not proprietorships/partnerships) and registered charges (ignoring unsecured business loans, promoter loans, NBFC loans without hypothecation, and factoring debt).

---

## 13. Audit, Provenance, and Security Boundaries

Wave 2 preserves all Wave 1 cryptographic guarantees:
- **Sequential SHA-256 Hash Chain:** Audit logs form an immutable sequential hash chain ($H_n = \text{SHA-256}(H_{n-1} \parallel \text{Payload}_n)$). It is strictly **not a Merkle tree**; it provides linear tamper-evidence rather than logarithmic tree inclusion proofs.
- **Asymmetric Ed25519 Signing:** Critical financial transitions are signed using Ed25519 keys managed via Google Cloud KMS / Cloud HSM.
- **Least-Privilege Roles:** Application role `ursbiz_app` is denied direct audit table DML and denied execution of stored procedures; dedicated role `ursbiz_kms_worker` possesses execution access.

---

## 14. Test Inventory and Evidence Classification

The test suite is strictly stratified into four distinct categories. **No unexecuted test is claimed as passed.**

### 14.1 Category 1: Mathematical Recalculations (Deterministic Verification)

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

### 14.2 Category 2: Design-Level Acceptance Criteria (Architectural Invariants)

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
| **TC-33** | 256-Bit Pairing Entropy | Device pairing token generated | Pairing token possesses $\ge 256$ bits of physical cryptographic entropy | **SPECIFIED (PENDING POS SUITE)** |
| **TC-34** | Hash-at-Rest Storage | Device token inspected in database | Plaintext absent; database holds strictly Argon2id/SHA-256 hash | **SPECIFIED (PENDING POS SUITE)** |
| **TC-36** | Revoked Device Rejection | Request signed by revoked device | Device request rejected immediately with `403 Forbidden (DEVICE_REVOKED)` | **SPECIFIED (PENDING POS SUITE)** |
| **TC-37** | Nonce History on Revoke | Integration device revoked | Historical device nonce records preserved intact in audit tables | **SPECIFIED (PENDING POS SUITE)** |
| **TC-38** | Multi-Tenant Session Context | User attempts access across business IDs | Tenant context isolation enforces strict boundary; HTTP 403 raised | **SPECIFIED (PENDING POS SUITE)** |

### 14.3 Category 3: Historical Wave 1 Test Claims (Documented Repository Suite)
These tests reflect historical execution claims recorded in project reports (`wave1_1_3_2_ar_metadata_downgrade_report.md` Section 6.1 and `wave1_formal_git_closure_report.md`). They were executed in Wave 1.1.3.2 against PostgreSQL 18.6 staging (`ursbiz_staging_disposable`).
- **Reported Command:** `python -m pytest backend/tests/test_financial_audit_security.py -v`
- **Reported Result:** **39 PASSED / 0 FAILED / 0 SKIPPED (Execution Time: 7.21s)**.

| Test ID | Repository Test Method in `test_financial_audit_security.py` | Line | Asserted Behavior in Code | Historical Execution Status |
|---|---|:---:|---|:---:|
| **TC-24** | `test_cross_tenant_reversal_rejection` | L383 | Asserts tenant isolation blocks cross-business allocation reversals | **DOCUMENTED PASSED (7.21s)** |
| **TC-25** | `test_concurrent_competing_reversal_race_condition_protection` | L551 | Asserts 5 concurrent competing threads are serialized by `SELECT FOR UPDATE`; 1 succeeds, 4 fail with `Excess Reversal` | **DOCUMENTED PASSED (7.21s)** |
| **TC-27** | `test_symmetrical_ar_and_ap_reversals` | L427 | Asserts valid AR & AP partial reversals, sequential hash chain updates, and excess reversal rejection (`Excess Reversal`) | **DOCUMENTED PASSED (7.21s)** |
| **TC-28** | `test_unauthorized_actor_rejection` | L333 | Asserts requests by unauthorized roles/actors are rejected by RBAC with `UNAUTHORIZED_ACTOR` | **DOCUMENTED PASSED (7.21s)** |
| **TC-29** | `test_app_denial_of_reversal_procedure_and_direct_dml` | L292 | Asserts application role (`ursbiz_app`) is denied execution on reversal stored procedures and direct table DML | **DOCUMENTED PASSED (7.21s)** |
| **TC-30** | `test_authenticated_app_role_privileges` | L258 | Asserts `ursbiz_app` role lacks superuser, bypassrls, createrole, and createdb privileges | **DOCUMENTED PASSED (7.21s)** |
| **TC-31** | `test_authenticated_kms_worker_privileges` | L274 | Asserts `ursbiz_kms_worker` role lacks superuser and bypassrls, with zero admin fallback | **DOCUMENTED PASSED (7.21s)** |
| **TC-32** | `test_asymmetric_tampering_detection` | L851 | Verifies Ed25519 signature validity and asserts detection of tampered actor IDs and amounts | **DOCUMENTED PASSED (7.21s)** |
| **TC-32B**| `test_migration_0001_downgrade_refusal_when_signature_algorithm_populated` | L2288 | Asserts migration 20261116_0001 refuses downgrade when `signature_algorithm` metadata column alone is populated | **DOCUMENTED PASSED (7.21s)** |
| **TC-32C**| `test_migration_0001_downgrade_refusal_when_currency_populated` | L2391 | Asserts migration 20261116_0001 refuses downgrade when `currency` metadata column alone is populated | **DOCUMENTED PASSED (7.21s)** |
| **TC-35** | `test_nonce_replay_protection` | L674 | Asserts identical request nonces submitted within grace window are blocked with `replay detected` | **DOCUMENTED PASSED (7.21s)** |
| **TC-EX1**| `test_integer_paise_and_currency_validation` | L1014 | Validates exact Decimal to integer paise conversion and rejects fractional paise (sub-cent values) | **DOCUMENTED PASSED (7.21s)** |
| **TC-EX2**| `test_direct_worker_audit_table_dml_denied` | L1624 | Asserts direct `INSERT`, `UPDATE`, and `DELETE` on audit tables are revoked from `ursbiz_kms_worker` | **DOCUMENTED PASSED (7.21s)** |
| **TC-EX3**| `test_record_transition_checkpoint_procedure_access` | L1670 | Asserts `ursbiz_kms_worker` has `EXECUTE` on transition checkpoint procedure while `ursbiz_app` is denied | **DOCUMENTED PASSED (7.21s)** |

### 14.4 Category 4: Tests Awaiting Wave 2 Implementation
The following automated tests require Wave 2 implementation authorization before code can be authored:
1. Bank Statement Ingestion Parsers (`test_bank_statement_csv_mt940_parser.py`).
2. Two-Legged Contra Auto-Matching (`test_bank_contra_matcher.py`).
3. Deterministic Financial Calculation Engine (`test_financial_metrics_engine.py`).
4. Human-in-the-Loop Categorization UI (`test_bank_reconciliation_flow.py`).
5. Hardware POS Device Pairing & Nonce Integration Suite (`test_integration_device_pos_suite.py`).

---

## 15. Unresolved Risks and Pilot Validation Requirements

1. **Customer Risk Weight Calibration:** Option A ($w_1 = 0.50, w_2 = 0.025$) produces strict penalties on 5-client SMEs ($40/100$); Option B ($w_1 = 0.40, w_2 = 0.015$) aligns with commercial banking standards ($62/100$). Requires empirical pilot calibration before production freeze.
2. **Decoupled Working Capital Weights:** Sector weights ($0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$) are designated as provisional pending MSME cohort testing.
3. **Weekly Revenue Series Calibration:** T13W scaling factor ($0.46 \times \text{CWGR}_{\%} - 12.0 \times CV$) remains provisional pending high-frequency MSME data validation.
4. **Production Cloud HSM & KMS Infrastructure:** Live Google Cloud KMS keyrings and HSM IAM roles must be provisioned during production deployment.
5. **Physical POS Hardware Testing:** Hardware pairing entropy and token lifecycle tests require dedicated device integration testing in Wave 2.

---

## 16. Explicit Implementation Authorization Status

v2.7 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.

**Final status: DESIGN-ONLY. Wave 2 implementation remains unauthorized pending independent review and explicit user approval.**
