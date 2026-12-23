# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v3.1)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 3.1 (Final Consistency-Corrected Architecture Specification & Approval Candidate)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ARCHITECTURAL SPECIFICATION)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.1.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Version and Document Status

This document constitutes the formal, self-contained architecture, mathematical invariant, and test specification for Wave 2 of the UrsBiz platform. It supersedes all prior proposals (v2.1 through v3.0).

- **Implementation Authorization:** **WITHHELD**. No application source code, database migrations, SQL schemas, packages, or test files have been altered or executed.
- **Architectural Scope:** Establishes deterministic financial calculations, audit-grade subledger data flows, multi-statement banking ingestion, two-stage bank transaction deduplication (Stage 1 same-file idempotency and Stage 2 cross-file candidate review), unified Level 1 source-document validation, inventory cost invariants, and the Business Health Score (BHS) framework on top of the verified Wave 1 cryptographic foundation.
- **Self-Contained Requirement:** This document contains all necessary definitions, formulas, accounting standards, operational protocols, test inventories, and evidence standards. Developers do not need to consult prior drafts (v2.1–v3.0) to implement Wave 2.

---

## 2. Baseline Commit and Scope

- **Repository:** `D:\UrsBIZ2`
- **Active Branch:** `main`
- **Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Verified on GitHub `origin/main`)
- **Wave 1 Foundation:** Complete and verified on GitHub `origin/main`. Comprises Accounts Receivable (AR) and Accounts Payable (AP) subledgers in canonical integer paise, sequential cryptographic SHA-256 audit hash chains, Ed25519 asymmetric audit signing architecture with KMS key-provider abstraction, PostgreSQL `SECURITY DEFINER` stored procedures, and migration downgrade occupancy guards.
- **Wave 2 Scope Boundaries:**
  - Wave 2 introduces financial intelligence, multi-statement banking ingestion, and composite BHS score synthesis.
  - Wave 2 does **not** alter Wave 1 subledger schemas, stored procedure boundaries, or cryptographic hash chaining logic.
  - Wave 2 relies on verified subledger records and bank statements as primary evidence; missing evidence strictly halts calculations or emits qualified/provisional ratings.

---

## 3. Executive Summary of v3.1 Corrections

| # | Focus Area | Defect / Limitation in v3.0 | Authoritative Resolution in v3.1 | Specification Category |
|---|---|---|---|---|
| **A** | **Mandatory Cross-File Human Review for All Four Deduplication Cases** | The v3.0 flowchart still allowed Case 1 and Case 2 transactions to automatically skip in Stage 2 if running balance and reference/narration matched, allowing cross-file automatic discard. | Formally established that **Stage 1 (Same-File Idempotency) is the ONLY stage authorized to automatically skip** an already-ingested line. In Stage 2, **ALL candidate matches across different statement files across Cases 1, 1B, 2, and 3 MUST enter mandatory human review** (`MERGE_AS_DUPLICATE` vs `RETAIN_AS_DISTINCT`). No cross-file candidate is ever automatically deleted or discarded. Running balance and reference numbers serve solely as candidate matching signals. Both raw source records and ingestion provenance are preserved in the database alongside audited resolution rationale. | Ingestion Deduplication Invariant |
| **B** | **Unified Stage 1 Identity & Canonical Serialization Across All Four Cases** | The v3.0 formal table defined Case 1 and Case 2 hashes without `file_hash` and `statement_row_index`, creating inconsistency with the general definition. In addition, string serialization lacked a formal canonical standard. | Standardized one universal Stage 1 identity structure across all four cases: $H_{\text{source\_line}} = \text{SHA256}(\text{canonical}(\text{account\_id}, \text{file\_hash}, \text{period\_start}, \text{period\_end}, \text{statement\_row\_index}, \text{case\_attrs}))$. Defined a strict canonical serialization standard (fixed field order, explicit `__NULL__` representation, ISO-8601 dates, integer paise `int64`, normalized direction enum, length-prefixed framing, and UTF-8 encoding) to prevent ambiguous string concatenation. | Cryptographic Hashing Standard |
| **C** | **Unified Level 1 Revenue Validation (`LEVEL_1_SOURCE_VALIDATION_FAILURE`)** | The v3.0 revenue flowchart omitted unclassified negative adjustments and differed in terminology from the precedence table and text. | Established one authoritative, verbatim definition of **`LEVEL_1_SOURCE_VALIDATION_FAILURE`** covering all seven conditions: (1) Missing/invalid currency metadata, (2) Unsupported/unclassified document type, (3) Invalid invoice/credit-note/debit-note classification, (4) Unclassified negative invoice amounts, (5) Unclassified negative adjustments, (6) Corrupted or unparseable line items, and (7) Invalid sign conventions for declared document type. Synchronized this exact 7-item set across flowchart, prose, precedence table, and test inventory. Routes strictly to `DATA_INTEGRITY_ANOMALY`. Legitimate credit notes and legitimate negative monthly net revenue remain valid. | Algorithmic Decision Tree |
| **D** | **Removal of TC-10 Numerical Presentation Error** | TC-10 previously included an erroneous intermediate representation before the final value. | Completely eliminated the erroneous intermediate amount. TC-10 displays strictly: $\text{OCF} = ₹33,00,000 - ₹26,50,000 = \mathbf{+₹6,50,000.00}$. Verified all input parameters and output values across the entire document. | Quality Assurance Audit |

---

## 4. Complete Wave 2 Architecture Proposal

Wave 2 transitions UrsBiz from an immutable double-entry subledger foundation to a deterministic financial intelligence platform.

### Core Architectural Invariants:
1. **Deterministic Execution:** Financial metrics (DSO, DPO, DIO, CCC, OCF, Runway, Debt Coverage, BHS) are evaluated exclusively via closed-form mathematical equations over verified underlying ledger entries. Statistical heuristics and LLM hallucinations are strictly prohibited from core calculations.
2. **End-to-End Provenance:** Every metric links back to immutable underlying transactions, bank statement lines, or invoice records signed with Ed25519 asymmetric keys.
3. **Integer Currency Precision:** All financial calculations operate in minor currency units (paise) stored as 64-bit signed integers (`bigint`), eliminating binary floating-point roundoff errors.
4. **Explicit Gating on Incomplete Evidence:** Missing bank statements, unverified debts, or incomplete periods transition the affected metric to `UNASSESSED` or `PROVISIONAL`. Missing values are never fabricated or imputed.
5. **Multi-Tenant Isolation:** Complete logical and cryptographic isolation across business organizations is enforced at the database schema, row-level policy (RLS), and application token layers.

```mermaid
flowchart TD
    subgraph Wave1Foundation["Wave 1 Foundation (Committed Baseline: 76f8ee2)"]
        AR["AR Subledger (Invoices, Payments, Allocations)"]
        AP["AP Subledger (Vendor Bills, Payments, Allocations)"]
        Audit["Sequential SHA-256 Hash Chain & Ed25519 Architecture"]
        KMSAbs["KmsKeyProvider Abstraction (asymmetric_keys table)"]
        SecDef["SECURITY DEFINER Transition Procedures (ursbiz_kms_worker)"]
    end

    subgraph Wave2Ingestion["Wave 2 Banking & Operational Ingestion"]
        BankIngest["Bank Statement Parser (CSV & MT940)"]
        Stage1Dedup["Stage 1: Same-File Idempotency Check (H_source_line)"]
        Stage2Dedup["Stage 2: Cross-File Candidate Check (K_cross_file)"]
        ContraMatcher["Two-Legged Contra Reconciliation Engine"]
        NegQuarantine["Negative Balance Quarantine & Verification Gate"]
    end

    subgraph Wave2Intelligence["Wave 2 Deterministic Calculation Engine"]
        CashFlowEngine["Two-Account MECE OCF & CFADS Engine"]
        WC_Engine["Sector-Specific Decoupled Working Capital Engine (DSO, DIO, DPO)"]
        StabilityEngine["Three-Level Revenue Stability & Volatility Engine (CMGR, CV)"]
        SolvencyEngine["Tiered Debt & Contractual Runway Engine (Cov_90, DSCR)"]
        BHS_Composite["Business Health Score Framework (BHS-6 & BHS-4)"]
    end

    AR --> WC_Engine
    AP --> WC_Engine
    BankIngest --> Stage1Dedup --> Stage2Dedup --> ContraMatcher --> NegQuarantine
    NegQuarantine --> CashFlowEngine
    CashFlowEngine --> SolvencyEngine
    WC_Engine --> BHS_Composite
    CashFlowEngine --> BHS_Composite
    StabilityEngine --> BHS_Composite
    SolvencyEngine --> BHS_Composite
    Audit -.->|Cryptographic Provenance| BHS_Composite
```

---

## 5. Financial Data Model and Bank Ingestion

### 5.1 Statement Period Coverage Invariants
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

## 6. Two-Stage Bank Transaction Deduplication Architecture

Bank statement files from diverse financial institutions present varied data quality: some provide unique reference numbers (UTR, cheque numbers) and line-by-line running balances; others omit running balances; others omit reference numbers; and compact formats omit both.

To guarantee zero duplicate ingestion while strictly preserving legitimate distinct transactions, UrsBiz decouples deduplication into two independent stages:
- **Stage 1 (Same-File Idempotency):** Detects identical file re-uploads using a deterministic source-line identity ($H_{\text{source\_line}}$) that binds `file_hash` and physical line position. This stage is the **only stage authorized to automatically skip** an already-ingested line.
- **Stage 2 (Cross-File Candidate Detection):** Detects potential cross-statement overlap across different files using a content-based candidate key ($K_{\text{cross\_file}}$) that strictly **excludes** file hash and row index. In Stage 2, **every candidate match across all four cases enters mandatory human review**. No cross-file transaction may be silently discarded.

```mermaid
flowchart TD
    subgraph Ingestion["Statement Line Ingestion"]
        TxLine["Ingested Statement Line<br/>(File F, Row r)"]
    end

    subgraph Stage1["Stage 1: Same-File Idempotency Check"]
        GenSrcID["Compute Deterministic Source-Line Identity H_source_line<br/>SHA256(canonical(account_id, file_hash, period, row_index, date, amount, direction, case_attrs))"]
        TxLine --> GenSrcID
        MatchSrc{"Exact H_source_line Exists<br/>in Database for Same File?"}
        GenSrcID --> MatchSrc
        MatchSrc -- "Yes (Same File Re-Upload)" --> AutoSkip1["STAGE 1: IDEMPOTENT SKIP<br/>(Raw File Re-Upload Ignored Safely)"]
    end

    subgraph Stage2["Stage 2: Cross-File Candidate Detection (All Cases 1, 1B, 2, 3)"]
        MatchSrc -- "No (New File or Unseen Line)" --> GenCandKey["Compute Cross-File Candidate Key K_cross_file<br/>SHA256(canonical(account_id, value_date, amount, direction, candidate_attrs))<br/>[STRICTLY EXCLUDES file_hash & statement_row_index]"]
        GenCandKey --> MatchCand{"K_cross_file Matches<br/>Different File in DB?"}
        
        MatchCand -- "No Match (Unique Transaction)" --> CommitDirect["INSERT WITH PROVENANCE<br/>(Committed to bank_statement_lines)"]
        
        MatchCand -- "Match Found (Cases 1, 1B, 2, 3)" --> HumanReview["HOLD FOR MANDATORY HUMAN REVIEW<br/>- Case 1: Ref + Running Balance Match<br/>- Case 1B: Ref Match, Balance Missing<br/>- Case 2: Running Balance Match, Ref Missing<br/>- Case 3: Narration Match, Ref/Balance Missing<br/>ZERO SILENT DISCARDS"]
    end

    subgraph Review["Human Resolution & Audited Provenance"]
        HumanReview --> ReviewAction{"Authorized Reviewer Decision<br/>in duplicate_resolution_audit"}
        ReviewAction -- "Confirm Duplicate" --> AuditedMerge["MERGE_AS_DUPLICATE<br/>- Both Source Records Preserved<br/>- Ingestion Provenance Retained<br/>- Audit Logged with Written Rationale"]
        ReviewAction -- "Confirm Distinct" --> AuditedRetain["RETAIN_AS_DISTINCT<br/>- Both Transactions Committed<br/>- Distinct Active Ledger Entries<br/>- Audit Logged with Written Rationale"]
    end
```

### 6.1 Canonical Serialization Standard

To eliminate ambiguity from raw string concatenation (e.g. distinguishing `("AB", "C")` from `("A", "BC")`), all cryptographic hash inputs must be serialized into a canonical byte sequence before hashing:

1. **Fixed Field Order:** Fields are serialized in an immutable, deterministic sequence specified per identity/candidate structure.
2. **Explicit Null Representation:** Any missing or non-applicable field is encoded strictly as the reserved ASCII token `"__NULL__"`.
3. **Stable Date Formatting:** All calendar dates are formatted strictly in ISO-8601 calendar format (`YYYY-MM-DD`, e.g. `"2026-03-31"`).
4. **Integer Minor-Unit Representation:** All financial amounts and balances are represented in integer minor units (paise) as decimal ASCII strings without leading zeros (e.g. `"100000"` for ₹1,000.00; `"-50000"` for $-₹500.00$). Floating-point representations are strictly prohibited.
5. **Normalized Direction Enum:** Transaction directions are encoded strictly as uppercase ASCII strings: `"CREDIT"` or `"DEBIT"`.
6. **Length-Prefixed Framing:** Each field $F_i$ is encoded using length prefixing: `str(len(F_i)) + ":" + F_i + "|"`.
7. **UTF-8 Binary Encoding:** The resulting framed string is encoded into UTF-8 bytes and hashed via SHA-256:
   $$H = \text{SHA256}(\text{UTF8}(\text{framed\_string}))$$

### 6.2 Formal Deduplication Cases and Identity Specifications

All four cases share the universal Stage 1 identity structure:
$$\mathbf{H_{\text{source\_line}} = \text{SHA256}(\text{canonical}(\text{account\_id}, \text{file\_hash}, \text{period\_start}, \text{period\_end}, \text{statement\_row\_index}, \text{value\_date}, \text{amount\_paise}, \text{direction}, \text{case\_attrs}))}$$

Case-specific transaction attributes supplement the common source-line identity; they **never replace file identity or physical row identity**.

Stage 2 candidate keys strictly **exclude** `file_hash` and `statement_row_index`:
$$\mathbf{K_{\text{cross\_file}} = \text{SHA256}(\text{canonical}(\text{account\_id}, \text{value\_date}, \text{amount\_paise}, \text{direction}, \text{candidate\_attrs}))}$$

| Case | Available Bank Fields | Stage 1 Source-Line Identity ($H_{\text{source\_line}}$) | Stage 2 Cross-File Candidate Key ($K_{\text{cross\_file}}$) | Stage 1 Decision (Same-File) | Stage 2 Decision (Cross-File) |
|---|---|---|---|---|---|
| **Case 1** | Reference number + running balance | Binds common source line with case attributes: $(\text{ref\_no}, B_{\text{running\_paise}})$ | Evaluates cross-file candidate key: $(\text{ref\_no}, B_{\text{running\_paise}})$ | **Idempotent Skip** (Exact same-file re-upload skipped) | **Mandatory Human Review** (Held in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`; running balance and ref strengthen match but cannot auto-delete) |
| **Case 1B** | Reference number available; running balance missing | Binds common source line with case attributes: $(\text{ref\_no}, \text{"__NULL__"})$ | Evaluates cross-file candidate key: $(\text{ref\_no}, \text{"__NULL__"})$ | **Idempotent Skip** (Exact same-file re-upload skipped) | **Mandatory Human Review** (Held in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`; shared ref cannot auto-delete) |
| **Case 2** | Running balance available; reference number missing | Binds common source line with case attributes: $(\text{norm\_narration}, B_{\text{running\_paise}})$ | Evaluates cross-file candidate key: $(\text{norm\_narration}, B_{\text{running\_paise}})$ | **Idempotent Skip** (Exact same-file re-upload skipped) | **Mandatory Human Review** (Held in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`; running balance differentiates intra-file lines, signals cross-file candidate) |
| **Case 3** | Neither reference number nor running balance | Binds common source line with case attributes: $(\text{norm\_narration}, \text{"__NULL__"})$ | Evaluates cross-file candidate key: $(\text{norm\_narration}, \text{"__NULL__"})$ | **Idempotent Skip** (Exact same-file re-upload skipped) | **Mandatory Human Review** (Held in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED`; zero silent discards) |

### 6.3 Mandatory Decision Rules for Ingestion Deduplication

1. **Stage 1 Idempotency Rule:** If Stage 1 finds an existing record with the exact matching $H_{\text{source\_line}}$, the incoming row is identified as an exact same-file re-upload and is **skipped idempotently**.
2. **Transition to Stage 2:** If Stage 1 finds no match, the row is unrecorded in the current file context and proceeds immediately to Stage 2.
3. **Stage 2 Clean Ingestion Rule:** If Stage 2 finds no match for $K_{\text{cross\_file}}$ across any previously ingested files for the account, the transaction is recognized as unique and is **inserted with full provenance** into `bank_statement_lines`.
4. **Stage 2 Candidate Quarantine Rule:** If Stage 2 finds a matching $K_{\text{cross\_file}}$ in a different file, the transaction is **held for mandatory human review**.
5. **Universal Human Review Invariant:** Every cross-file candidate match across all four cases (Case 1, Case 1B, Case 2, Case 3) must be reviewed by an authorized human operator.
6. **Reference Match Insufficiency:** A reference-number match alone **never establishes a duplicate**. Multiple distinct transactions legitimately share reference numbers (e.g. bulk payroll disbursements, consolidated bank fee runs, vendor milestone payments under one contract).
7. **Running Balance Match Insufficiency:** A running-balance match alone **never establishes a duplicate**.
8. **Combined Match Insufficiency:** A combined match across reference, amount, date, narration, and running balance remains an overlap candidate requiring human verification; automatic cross-file deletion is strictly prohibited.
9. **Human Review Options:** The authorized reviewer must choose between two explicit actions:
   - `MERGE_AS_DUPLICATE`: Confirms the cross-file line represents the same economic transaction already recorded.
   - `RETAIN_AS_DISTINCT`: Confirms the transaction represents a separate, distinct commercial event that coincidentally shares attributes.
10. **Dual Source Record Preservation:** Under both resolutions, **both original source records are preserved in the database**. `MERGE_AS_DUPLICATE` flags the secondary record as linked duplicate provenance, preventing double-counting in financial calculations while maintaining an unbroken audit trail back to the raw bank statement file.
11. **Immutable Resolution Audit:** Every resolution records `reviewer_id`, `timestamp`, `decision`, written `rationale`, and both source-line identities ($H_{\text{source\_line, 1}}$, $H_{\text{source\_line, 2}}$) in the append-only `duplicate_resolution_audit` ledger.
12. **Absolute Prohibition of Silent Discard:** No cross-file bank transaction may ever be discarded, dropped, or merged without explicit human review and cryptographic audit logging.

### 6.4 Design Acceptance Criteria for Deduplication Scenarios

- **TC-DEDUP-01 (Exact Same-File Re-Upload):** File A re-uploaded with matching file hash $\implies$ Stage 1 detects matching $H_{\text{source\_line}}$ on all lines $\implies 0$ duplicate rows inserted; idempotent skip confirmed.
- **TC-DEDUP-02 (Repeated Parser Execution):** Parser executed multiple times over the exact same raw file $\implies$ deterministic 0-indexed physical line position ($r_{\text{row}}$) produces 100% identical source-line identities ($H_{\text{source\_line}}$) across runs; zero identity drift.
- **TC-DEDUP-03 (Identical Same-File Distinct Rows):** File A contains two distinct ₹500 cash withdrawals on the same date with identical descriptions $\implies$ distinct physical row indices ($r_1 \neq r_2$) generate distinct $H_{\text{source\_line}}$ values $\implies$ both transactions committed as distinct ledger rows.
- **TC-DEDUP-04 (Case 1 Cross-File Match with Ref and Running Balance):** File A (Jan 1–31) and File B (Jan 15–Feb 15) both contain a transaction with identical reference and cleared running balance $\implies$ Stage 1 passes (different file hashes) $\implies$ Stage 2 detects candidate match via $K_{\text{cross\_file}} \implies$ **held for mandatory human review** in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`; zero automatic discard.
- **TC-DEDUP-05 (Case 1B Cross-File Match with Ref, No Running Balance):** Overlapping statement files contain matching reference number, date, amount, and direction, but neither provides running balances $\implies$ Stage 2 detects candidate match $\implies$ held for human review in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`.
- **TC-DEDUP-06 (Case 2 Cross-File Match with Running Balance, No Ref):** Overlapping statement files lack reference numbers but share cleared running balance, normalized narration, date, and amount $\implies$ Stage 2 detects candidate match $\implies$ held for human review; running balance acts as strong matching signal but cannot auto-delete.
- **TC-DEDUP-07 (Case 3 Cross-File Match with Neither Ref nor Running Balance):** Overlapping files share date, amount, direction, and normalized narration $\implies$ Stage 2 detects collision $\implies$ held for human review in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED`; zero silent discards.
- **TC-DEDUP-08 (Shared Reference Cross-File Genuinely Distinct):** File A and File B share batch payout reference "BATCH-PAYROLL-901" for two distinct employee payments $\implies$ Stage 2 flags candidate match $\implies$ reviewer inspects details and selects `RETAIN_AS_DISTINCT` $\implies$ both records committed as active distinct ledger entries.
- **TC-DEDUP-09 (Human Duplicate Resolution with Dual Provenance):** Reviewer reviews candidate overlap and selects `MERGE_AS_DUPLICATE` $\implies$ both source line records are retained in the database; secondary record is flagged as merged duplicate with link to primary; immutable entry written to `duplicate_resolution_audit` capturing reviewer identity, timestamp, decision, and rationale.

---

## 7. Bank Reconciliation and Negative-Balance Classification Architecture

### 7.1 Multi-Stage Negative Balance Reconciliation Protocol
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

### 7.2 Evidence Distinction & Standards for Negative Balances

To classify an overdrawn balance accurately, UrsBiz enforces strict evidentiary distinctions:
- **Owner Declaration:** Supporting information only; **not independent proof**. An owner declaration alone must never establish that no bank facility exists.
- **Bank Confirmation:** Primary affirmative evidence from the lending bank regarding facility status or account terms (e.g. bank confirmation certificate stating the account is a non-borrowing current account with zero credit accommodation).
- **Sanction Letter / Facility Agreement:** Primary evidence of an authorized borrowing facility, defining `Sanctioned Limit`, `Drawing Power (DP)`, `Margin Requirements`, `Interest Spread`, and `Expiry / Renewal Date`.
- **Other Reliable Records:** Supporting secondary evidence, subject to professional reviewer assessment (e.g. Statutory Audit Report notes on borrowings, Credit Bureau CIR / Commercial CIBIL report for the entity).

#### Detailed Negative Balance Classification Hierarchy:

| Status | Required Evidentiary Standard | Review & Approval Authority | Impact on Liquidity ($S_{\text{liq}}$) & Solvency ($S_{\text{solv}}$) |
|---|---|---|---|
| **`UNVERIFIED_NEGATIVE_BALANCE`** | Initial parsed state upon statement ingestion. | Automated Ingestion Pipeline. | Liquid cash asset $C_i = 0.00$. Runway marked **`[LIQUIDITY_PROVISIONAL]`**. |
| **`INSUFFICIENT_EVIDENCE`** | Stages 1–4 passed without resolving deficit; sanction documentation unuploaded or incomplete. | MSME Business Owner notified; Compliance Reviewer assigned. | 7-banking-day review milestone initiated. Liquid cash $C_i = 0.00$; negative balance included in provisional debt liabilities ($L_{\text{overdraft}}$). BHS-6 marked **`QUALIFIED`**. |
| **`AUTHORIZED_OVERDRAFT_LIABILITY`** | Active Bank Sanction Letter, Facility Agreement, or bank statement header confirming `Sanctioned Limit` / `Drawing Power (DP)` $\ge |\text{Balance}|$. Evidence covers exact account number and value date. | Verified by Credit Operations or OCR Sanction Validator. | Liquid cash asset $C_i = 0.00$. Negative balance recognized as short-term borrowing liability ($L_{\text{overdraft}}$). Evaluated under normal solvency rules. |
| **`SANCTIONED_LIMIT_BREACH`** | Valid sanction exists, but $|\text{Balance}| > \text{Sanctioned Limit} / \text{DP}$. | Verified by Credit Operations. | Acute credit limit breach. $S_{\text{liq}} = \mathbf{0.0 / 100}$; critical covenant breach alert raised. |
| **`UNAUTHORIZED_NEGATIVE_BALANCE_DEFAULT`** | Independent bank confirmation confirming zero facility, or account opening terms proving non-borrowing account, covering exact account and date. | Dual sign-off required: **Credit Operations Reviewer** + **Credit Manager / System Auditor Approval**. | Technical banking default confirmed. $S_{\text{liq}} = \mathbf{0.0 / 100}$; contractual runway set to $0.0\text{ days}$. |

### 7.3 Operational Protocols for Evidence Gaps and Contradictions
1. **Minimum Evidence for Unauthorized Overdraft:** Requires independent bank documentation (bank letter, certificate of non-credit account, or verified non-borrowing account opening contract). An owner statement or absence of response cannot establish unauthorized default.
2. **Account and Date Specificity:** All facility documents must explicitly match the account number and must be legally in force as of the value date of the negative balance.
3. **Contradictory Evidence Handling:** If evidence conflicts (e.g. owner asserts no facility exists, but bank statement debits periodic `OD FOLLO CHARGES` or lists `OD Limit: ₹5,00,000`), the account enters `CONTRADICTORY_EVIDENCE_HOLD`. The system maintains `INSUFFICIENT_EVIDENCE` and halts default declarations until bank verification is obtained.
4. **Absence of Confirmation:** When no reliable confirmation can be obtained, the account **remains quarantined** in `INSUFFICIENT_EVIDENCE`.
5. **The 7-Banking-Day Milestone:** The 7-day period is an administrative documentation request milestone, **never automatic proof of unauthorized borrowing**. If documents are not uploaded within 7 days, the account remains in `INSUFFICIENT_EVIDENCE` with qualified metrics; default is never fabricated.
6. **Limitations of MCA-21 Search:** A clean search on the Ministry of Corporate Affairs (MCA-21) portal **does not prove the absence of debt**. MCA-21 records charges only for registered corporate entities (excluding proprietorships and partnerships) and captures only registered hypothecations (excluding clean overdrafts, unsecured loans, promoter debt, and bill discounting).

---

## 8. Cash-Flow Calculations

### 8.1 Two-Account Consolidated Worked Example (Exact Reconciliation)
Using verified enterprise category movements across two distinct bank accounts:
- **Account A (Primary Operating Current Account):**
  - Opening Balance: $\mathbf{+₹9,00,000.00}$
  - External Statement Credits: Customer Collections ₹32,00,000 + Scrap Sales ₹1,00,000 + Term Loan Disbursement ₹2,00,000 $= \mathbf{+₹35,00,000.00}$
  - External Statement Debits: Trade Suppliers ₹16,00,000 + Payroll/Rent ₹7,50,000 + CNC Machine CapEx ₹4,00,000 + Loan EMI ₹2,00,000 + GST Challan ₹2,00,000 $= \mathbf{-₹31,50,000.00}$
  - Internal Transfer Sent to Account B (`NON_CASH_CONTRA`): $\mathbf{-₹50,000.00}$
  - Account A Closing Balance: $9\text{L} + 35\text{L} - 31.5\text{L} - 0.5\text{L} = \mathbf{+₹12,00,000.00}$ (Liquid Cash Asset)
- **Account B (Disbursement & Tax Account):**
  - Opening Balance: $\mathbf{+₹1,00,000.00}$
  - Internal Transfer Received from Account A (`NON_CASH_CONTRA`): $\mathbf{+₹50,000.00}$
  - External Statement Debits: Advance Income Tax ₹1,00,000 + Owner Personal Drawings ₹1,00,000 $= \mathbf{-₹2,00,000.00}$
  - Account B Closing Balance: $1\text{L} + 0.5\text{L} - 2\text{L} = \mathbf{-₹50,000.00}$ (`INSUFFICIENT_EVIDENCE` quarantine)

#### Consolidated Enterprise Cash-Flow Reconciliation:
- Total Consolidated Opening Cash: $₹9,00,000 + ₹1,00,000 = \mathbf{₹10,00,000.00}$
- Gross External Statement Inflows: $\mathbf{+₹35,00,000.00}$
- Gross External Statement Outflows: $₹31,50,000 + ₹2,00,000 = \mathbf{-₹33,50,000.00}$
- Internal Transfers Netting: $+₹50,000.00 - ₹50,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination).
- Net External Cash Movement: $+₹35,00,000 - ₹33,50,000 = \mathbf{+₹1,50,000.00}$ (paise: $+15000000 = +₹1,50,000.00$).
- Consolidated Net Closing Cash Position: $₹10,00,000 + ₹1,50,000 = \mathbf{+₹11,50,000.00}$.
- **Unrestricted Liquid Cash Reserve ($C_{\text{unrestricted}}$):** $\max(0, ₹12\text{L}) + \max(0, -₹0.5\text{L}) = \mathbf{₹12,00,000.00}$.
- **Provisional Overdraft Liability ($L_{\text{overdraft}}$):** $|\min(0, -₹50,000)| = \mathbf{₹50,000.00}$.

### 8.2 Ten MECE Category Cash-Flow Mapping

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

### 8.3 Accounting Policy Standards (Interest, Fees, Unsplit EMIs)
1. **Interest Paid Classification (Ind AS 7.33):** Classified consistently under **Financing Cash Flow (CFF)** for non-financial MSMEs. This keeps Operating Cash Flow (OCF) pure as operational cash generation before debt service costs, enabling decoupled $\text{CFADS} = \text{OCF}_{\text{pre-debt}}$.
2. **Bank Fee Segregation:**
   - Borrowing-related charges (loan appraisal, mortgage stamping, bank guarantee fees) $\implies$ `OUTFLOW_FINANCING_DEBT` (Financing).
   - Ordinary operational fees (ledger folio, NEFT/RTGS, SMS charges, cheque books) $\implies$ `OUTFLOW_DIRECT_OPEX` (Operating).
3. **Unsplit EMI Policy:**
   - Lump-sum debits without loan schedule are tagged `OUTFLOW_FINANCING_DEBT_UNSPLIT` under CFF.
   - The engine **refuses to fabricate** the principal/interest split. Solvency and interest coverage metrics are marked **`UNASSESSED (UNSPLIT_LOAN_EMI)`** until amortization schedules are ingested.

---

## 9. Manufacturing, Trading, Retail, and Service Financial Calculations

### 9.1 The Universal Inventory Movement Invariant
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

### 9.2 Complete RMC Derivation in Comprehensive Enterprise Example

To ensure complete clarity and auditability, the Raw Materials Consumed (RMC) is derived explicitly from base inventory movements:

$$\mathbf{\text{RMC} \equiv \text{Opening RM} + \text{Gross RM Purchases} - \text{Purchase Returns} - \text{RM Write-offs} - \text{Closing RM}}$$

#### Comprehensive Enterprise Worked Example (with Adjustments):
- **Raw Material Inputs:**
  - Opening RM ($\text{RM}_1$): ₹25,00,000.00 (₹25 lakh)
  - Gross RM Purchases: ₹1,70,00,000.00 (₹170 lakh)
  - Purchase Returns to Vendors ($\text{Returns}_{\text{purch}}$): ₹2,00,000.00 (₹2 lakh)
  - Raw Material Write-offs ($\text{Writeoffs}_{\text{RM}}$): ₹1,00,000.00 (₹1 lakh)
  - Closing RM ($\text{RM}_2$): ₹15,00,000.00 (₹15 lakh)
- **Explicit RMC Derivation:**
  $$\text{RMC} = 25\text{L} + 170\text{L} - 2\text{L} - 1\text{L} - 15\text{L} = \mathbf{₹1,77,00,000.00}\quad (\mathbf{₹177\text{ lakh}})$$

#### Trace Through Manufacturing Cost Tiers:
1. **Total Manufacturing Costs (TMC):**
   - Direct Labour ($DL$): ₹35,00,000.00 (₹35 lakh)
   - Manufacturing Overhead ($MOH$): ₹15,00,000.00 (₹15 lakh)
   - $\text{TMC} = \text{RMC} + DL + MOH = 177\text{L} + 35\text{L} + 15\text{L} = \mathbf{₹2,27,00,000.00}\quad (\mathbf{₹227\text{ lakh}})$
2. **Work-in-Progress (WIP) Movement & Cost of Goods Manufactured (COGM):**
   - Opening WIP ($\text{WIP}_1$): ₹12,00,000.00 (₹12 lakh)
   - Closing WIP ($\text{WIP}_2$): ₹16,00,000.00 (₹16 lakh)
   - WIP Delta ($\Delta\text{WIP}$): $16\text{L} - 12\text{L} = +₹4,00,000.00$ ($+₹4\text{ lakh}$)
   - $\text{COGM} = \text{TMC} - \Delta\text{WIP} = 227\text{L} - 4\text{L} = \mathbf{₹2,23,00,000.00}\quad (\mathbf{₹223\text{ lakh}})$
3. **Finished Goods (FG) Movement & Final Cost of Goods Sold ($\text{COGS}_{\text{sales}}$):**
   - Opening FG ($\text{FG}_1$): ₹20,00,000.00 (₹20 lakh)
   - Closing FG ($\text{FG}_2$): ₹18,00,000.00 (₹18 lakh)
   - FG Delta ($\Delta\text{FG}$): $18\text{L} - 20\text{L} = -₹2,00,000.00$ ($-₹2\text{ lakh}$)
   - Customer Sales Returns Restocked at Cost ($\text{Returns}_{\text{sales}}$): $+₹1,50,000.00$ ($+₹1.5\text{ lakh}$)
   - Finished Goods Write-offs ($\text{Writeoffs}_{\text{FG}}$): ₹2,00,000.00 (₹2.0 lakh)
   - Signed Audit Physical Shrinkage ($\text{Adj}_{\text{audit}}$): $-₹50,000.00$ ($-₹0.5\text{ lakh}$)
   - Final Sales COGS:
     $$\text{COGS}_{\text{sales}} = \text{COGM} - \Delta\text{FG} + \text{Returns}_{\text{sales}} - \text{Writeoffs}_{\text{FG}} + \text{Adj}_{\text{audit}}$$
     $$\text{COGS}_{\text{sales}} = 223\text{L} - (-2\text{L}) + 1.5\text{L} - 2\text{L} + (-0.5\text{L}) = \mathbf{₹2,24,00,000.00}\quad (\mathbf{₹224\text{ lakh}})$$

#### Reconciliation with Universal Invariant:
- Total Opening Inventory: $I_{\text{open}} = 25\text{L} + 12\text{L} + 20\text{L} = \mathbf{₹57,00,000.00}$
- Total Closing Inventory: $I_{\text{close}} = 15\text{L} + 16\text{L} + 18\text{L} = \mathbf{₹49,00,000.00}$
- Inventory Change: $\Delta I = 49\text{L} - 57\text{L} = \mathbf{-₹8,00,000.00}$
- Total Additions: $\text{GrossAdditions} = 170\text{L} + 35\text{L} + 15\text{L} = \mathbf{₹2,20,00,000.00}$
- Total Write-offs: $\text{Writeoffs} = 1\text{L} (\text{RM}) + 2\text{L} (\text{FG}) = \mathbf{₹3,00,000.00}$
- Invariant Evaluation:
   $$\text{COGS}_{\text{sales}} = 220\text{L} - (-8\text{L}) - 2\text{L} + 1.5\text{L} - 3\text{L} - 0.5\text{L} = \mathbf{₹2,24,00,000.00}$$
   $$I_{\text{close}} = 57\text{L} + 220\text{L} - 2\text{L} + 1.5\text{L} - 224\text{L} - 3\text{L} - 0.5\text{L} = \mathbf{₹49,00,000.00} \equiv I_{\text{close}}$$
   The comprehensive enterprise calculation balances to the exact rupee!

### 9.3 Independent TC-01B Simplified Test Dataset (Unit Test Standard)
The architecture explicitly keeps **TC-01B** separate from the comprehensive example. TC-01B validates pure conversion without operational returns or write-offs:
- Inputs:
  - $\text{RMC} = ₹1,80,00,000.00$
  - $\text{Direct Labour} = ₹35,00,000.00$
  - $\text{Manufacturing Overhead (MOH)} = ₹15,00,000.00$
  - $\Delta\text{WIP} = +₹4,00,000.00$
  - $\Delta\text{FG} = -₹2,00,000.00$
  - Returns, Write-offs, and $\text{Adj}_{\text{audit}} \equiv 0.00$.
- Calculation:
  $$\text{COGM} = (180\text{L} + 35\text{L} + 15\text{L}) - (+4\text{L}) = 230\text{L} - 4\text{L} = ₹2,26,00,000.00$$
  $$\text{COGS} = 226\text{L} - (-2\text{L}) = \mathbf{₹2,28,00,000.00}\quad (\mathbf{₹2.28\text{ Cr}})$$
TC-01B and the comprehensive example serve distinct testing purposes and are not expected to produce matching results.

### 9.4 Manufacturing Overhead Allocation & Abnormal Idle Capacity
In accordance with **Ind AS 2 / AS-2 (paragraph 13)**:
1. **Variable Manufacturing Overhead:** Power, machine consumables, lubricants. Allocated directly based on actual production units.
2. **Fixed Manufacturing Overhead:** Factory rent, equipment depreciation, supervisor salaries.
   - **Normal Capacity Principle:** Allocated based on the **normal capacity** of production facilities (expected average production over regular seasons).
   - **Abnormal Idle Capacity:** If production is abnormally low, fixed overhead is **not** loaded onto remaining units (which would artificially inflate inventory value). Unallocated fixed overhead is expensed immediately to P&L as a period cost.
   - **Abnormal Spoilage:** Catastrophic spoilage or strike costs are expensed to P&L, never capitalized into inventory.
3. **Handling Incomplete Normal Capacity Data:**
   - In MSMEs lacking standard costing records, if production volume exhibits extreme anomalies ($>40\%$ deviation), the engine marks affected metrics as **`PROVISIONAL (OVERHEAD_ALLOCATION_UNVERIFIED)`**, refusing to invent normal capacity numbers.
   - *Operational Trigger Clarification:* The 40% production anomaly threshold is a **provisional operational trigger** for gating automation in MSME environments, not a statutory accounting rule under Ind AS 2.

---

## 10. Financial Ratios and Working-Capital Calculations

### 10.1 Working Capital Core Metrics
- **Days Sales Outstanding (DSO):** $\text{DSO} = \left(\frac{\text{Average Gross AR}}{\text{Gross Credit Sales}}\right) \times 365.0$
- **Days Inventory Outstanding (DIO):** $\text{DIO} = \left(\frac{\text{Average Inventory}}{\text{COGS}}\right) \times 365.0$
- **Days Payable Outstanding (DPO):** $\text{DPO} = \left(\frac{\text{Average AP}}{\text{Credit Purchases}}\right) \times 365.0$
- **Cash Conversion Cycle (CCC):** $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$
- **Operating Cash Cycle (OCC - Services):** $\text{OCC} = \text{DSO} - \text{DPO}$

### 10.2 Authoritative Sector-Specific Working Capital Formulas

To avoid distortion caused by DSO dominance in traditional CCC formulas ($\approx 85\%$ variance), UrsBiz establishes authoritative decoupled sector formulas:

$$S_{\text{wc, decoupled}} = (w_{\text{dso}} \times S_{\text{dso}}) + (w_{\text{dio}} \times S_{\text{dio}}) + (w_{\text{dpo}} \times S_{\text{dpo}})$$

| Sector | Authoritative Weight Formula | Invariant Conditions & Preconditions |
|---|---|---|
| **Manufacturing** | $$S_{\text{wc}} = 0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$$ | All 3 components required. Full inventory tracking ($\text{RM} + \text{WIP} + \text{FG}$). |
| **Wholesale Trading** | $$S_{\text{wc}} = 0.50 S_{\text{dso}} + 0.30 S_{\text{dio}} + 0.20 S_{\text{dpo}}$$ | All 3 components required. Merchandise trading inventory. |
| **Cash Retail** | $$S_{\text{wc}} = 0.65 S_{\text{dio}} + 0.35 S_{\text{dpo}}$$ | B2C cash counter; $\text{DSO} \equiv 0$ (omitted from formula). |
| **Services** | $$S_{\text{wc}} = 0.70 S_{\text{dso}} + 0.30 S_{\text{dpo}}$$ | No physical inventory held; $\text{DIO} \equiv \text{N/A}$ (omitted from formula). |

> [!IMPORTANT]
> **Component Unavailability Invariant:** If any required component for a sector is unavailable (e.g. vendor bills missing, preventing DPO calculation), the engine **must never silently renormalize remaining weights** (e.g. dividing by $0.70$). $S_{\text{wc}}$ strictly transitions to **`UNASSESSED (MISSING_WC_COMPONENT)`**.

---

## 11. Revenue Stability: Algorithmic Specification and Precedence

### 11.1 Three-Level Revenue Validation Architecture
To prevent confusion between invalid data entry and genuine commercial operations (such as return credit notes exceeding sales), UrsBiz structures revenue processing into three distinct validation levels:

```mermaid
flowchart TD
    subgraph Level1["Level 1: Source-Document Validation"]
        DocIn["Source Invoices, Credit Notes, Debit Notes"] --> CheckLevel1{"LEVEL_1_SOURCE_VALIDATION_FAILURE Check:<br/>1. Missing/invalid currency<br/>2. Unsupported/unclassified doc type<br/>3. Invalid classification<br/>4. Unclassified negative invoice amount<br/>5. Unclassified negative adjustment<br/>6. Corrupted line items<br/>7. Invalid sign conventions"}
        CheckLevel1 -- "Valid Doc (e.g. Credit Note or Invoice with Valid Sign)" --> ValidDoc["VALID SOURCE DOCUMENT"]
        CheckLevel1 -- "Any of 7 Level 1 Failures Matched" --> DocAnomaly["DATA_INTEGRITY_ANOMALY<br/>(Halted; Integrity Hold Raised)"]
    end

    subgraph Level2["Level 2: Monthly Revenue Aggregation"]
        ValidDoc --> AggMonth["Aggregate Calendar Month m:<br/>R_m = Invoiced Sales - GST - Returns/Credit Notes"]
        AggMonth --> CheckNet{"Is Monthly Net Revenue R_m < 0?"}
        CheckNet -- Yes --> ValidNeg["PRESERVE LEGITIMATE NEGATIVE NET REVENUE<br/>(Valid Operation; Never Forced to Zero)"]
        CheckNet -- No --> ValidPos["VALID POSITIVE / ZERO NET REVENUE"]
    end

    subgraph Level3["Level 3: Revenue Stability Evaluation"]
        ValidNeg --> Series["Validated Monthly Series R = [R_1..R_M]"]
        ValidPos --> Series
        Series --> PrecedenceTree["Deterministic 7-Step Evaluation Precedence"]
    end
```

#### Detailed Definitions of the Three Levels:

1. **Level 1 — Source-Document Validation (`LEVEL_1_SOURCE_VALIDATION_FAILURE`):**
   - Evaluates raw invoice line items, credit notes, debit notes, quantities, unit prices, currency metadata, and document classifications.
   - An ingestion line or document fails Level 1 validation if **any** of the following seven authoritative conditions are met:
     1. **Missing or invalid currency metadata** (e.g. null currency code, unmapped ISO currency symbol).
     2. **Unsupported or unclassified document type** (e.g. unknown document identifier lacking tax/accounting mapping).
     3. **Invalid invoice/credit-note/debit-note classification** (e.g. contradictory header-level classification tags).
     4. **Unclassified negative invoice amounts** (e.g. standard sales invoice `TAX_INVOICE` containing a negative line item without credit-note metadata).
     5. **Unclassified negative adjustments** (e.g. manual negative balance adjustments lacking an approved adjustment reason code or debit/credit note parent reference).
     6. **Corrupted or unparseable line items** (e.g. malformed tokens, non-numeric quantity/price fields, truncated CSV rows).
     7. **Invalid sign conventions for declared document type** (e.g. standard tax invoice declared with negative gross total, or credit note with positive reversal direction violating schema constraints).
   - Any document matching these conditions triggers **`DATA_INTEGRITY_ANOMALY`**, halting revenue processing for the affected tenant until corrected.
   - **Legitimate Commercial Documents Validated:** A genuine credit note (`CREDIT_NOTE`), cancellation reversal (`TAX_INVOICE_REVERSAL`), or discount adjustment possessing valid document classification and compliant sign conventions is fully accepted as a valid source document.

2. **Level 2 — Monthly Revenue Aggregation:**
   - Calculates monthly net revenue across validated documents:
     $$R_m = \text{Gross Invoiced Sales}_m - \text{GST}_m - \text{Returns / Credit Notes}_m$$
   - **Legitimate Negative Net Revenue Preservation:** If valid customer returns or credit notes exceed sales in month $m$, $R_m$ is legitimately negative. The engine **strictly preserves negative monthly net revenue** and never converts it to zero.
   - *Example:* Gross invoiced sales of ₹2,00,000 with legitimate customer credit notes of ₹3,00,000 yields valid monthly net revenue of $-₹1,00,000.00$.

3. **Level 3 — Revenue Stability Evaluation:**
   - Evaluates the validated monthly series $R = [R_1, R_2, \dots, R_M]$ through the deterministic 7-step precedence sequence.
   - Valid negative months are assessed by the appropriate business rule (Step 4, Step 5, or Step 7); they are **never rejected merely because monthly net revenue is negative**.

### 11.2 Authoritative T12M Series & Mathematical CMGR Formula
The primary revenue evaluation window is the **Trailing 12-Month (T12M)** series:
$$R = [R_1, R_2, \dots, R_M]\quad (M = 12\text{ calendar months})$$

Let $k$ be the index of the **first positive-revenue month** ($k \in \{1, 2, \dots, M\}$ such that $R_k > 0$ and $R_j \le 0$ for all $j < k$).  
The elapsed monthly intervals between first positive month and final month is $\Delta m = M - k$.

Where mathematical preconditions ($R_k > 0, R_M > 0, M - k \ge 2$, and $\ge 3$ positive months) are satisfied, the **Compound Monthly Growth Rate ($\text{CMGR}_{\%}$)** is evaluated via the closed-form equation:

$$\mathbf{\text{CMGR}_{\%} = \left( \left(\frac{R_M}{R_k}\right)^{\frac{1}{M - k}} - 1 \right) \times 100}$$

#### Volatility & Stability Scoring Formula:
$$\text{Sample Mean: } \bar{R} = \frac{1}{M} \sum_{m=1}^M R_m$$
$$\text{Sample Standard Deviation: } s = \sqrt{\frac{1}{M - 1} \sum_{m=1}^M (R_m - \bar{R})^2}$$
$$\text{Coefficient of Variation: } CV = \frac{s}{\bar{R}}\quad (\text{defined only when }\bar{R} > 0)$$
$$\mathbf{S_{\text{rev}} = \max\left(0.0, \min\left(100.0, 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)\right)\right)}$$

### 11.3 Deterministic 7-Step Revenue Status Precedence Decision Tree

To eliminate ambiguity from overlapping revenue conditions, the engine evaluates conditions in strict sequential order from Step 1 to Step 7. The first matching condition terminates evaluation:

```mermaid
flowchart TD
    Start["Validated 12-Month Revenue Series R = [R_1..R_12]"] --> Step1{"Step 1: LEVEL_1_SOURCE_VALIDATION_FAILURE?<br/>1. Missing/invalid currency metadata<br/>2. Unsupported/unclassified document type<br/>3. Invalid document classification<br/>4. Unclassified negative invoice amounts<br/>5. Unclassified negative adjustments<br/>6. Corrupted or unparseable line items<br/>7. Invalid sign conventions for declared type"}
    Step1 -- Yes --> S1["STATUS: DATA_INTEGRITY_ANOMALY<br/>S_rev: UNAVAILABLE | BHS: BLOCKED<br/>Action: Correct corrupted or unclassified source entries"]
    Step1 -- No --> Step2{"Step 2: Missing Monthly Periods?<br/>Unrecorded monthly gaps or <12 months ingested?"}
    
    Step2 -- Yes --> S2["STATUS: UNASSESSED (MISSING_PERIODS)<br/>S_rev: UNAVAILABLE | BHS: BLOCKED<br/>Action: User must upload missing statement months"]
    Step2 -- No --> Step3{"Step 3: All 12 Months Zero?<br/>R_m == 0 for all m?"}
    
    Step3 -- Yes --> S3["STATUS: ASSESSED_DORMANT<br/>S_rev: 0.0 / 100 | BHS: ASSESSED (0.0)<br/>Action: Enterprise dormant; no files needed"]
    Step3 -- No --> Step4{"Step 4: All 12 Months Negative?<br/>R_m < 0 for all m (returns > sales)?"}
    
    Step4 -- Yes --> S4["STATUS: ASSESSED_CHRONIC_DEFICIT<br/>S_rev: 0.0 / 100 | BHS: ASSESSED (0.0)<br/>Action: Severe distress; no files needed"]
    Step4 -- No --> Step5{"Step 5: Non-Positive Mean Revenue?<br/>Sample Mean R_bar <= 0?"}
    
    Step5 -- Yes --> S5["STATUS: ASSESSED_NET_NONPOSITIVE<br/>S_rev: 0.0 / 100 | BHS: ASSESSED (0.0)<br/>Action: Net negative trading over 12 months"]
    Step5 -- No --> Step6{"Step 6: Insufficient Positive History?<br/>k == M (M-k=0) OR positive months < 3 OR R_M <= 0?"}
    
    Step6 -- Yes --> S6["STATUS: UNASSESSED (INSUFFICIENT_HISTORY)<br/>S_rev: UNAVAILABLE | BHS: BLOCKED<br/>Action: Needs >=3 positive months spanning >=2 intervals"]
    Step6 -- No --> Step7{"Step 7: Valid Active Trading Series<br/>R_k > 0, R_M > 0, M-k >= 2, positive months >= 3<br/>STATUS: ASSESSED_ACTIVE<br/>S_rev: CALCULATED VIA CLOSED-FORM EQUATION"}
```

#### Detailed Precedence Table:

| Precedence Step | Authoritative Condition Definition | System Status | $S_{\text{rev}}$ Value | BHS Eligibility | Required Operational Action |
|---|---|---|---|---|---|
| **1** | **`LEVEL_1_SOURCE_VALIDATION_FAILURE`**: (1) Missing or invalid currency metadata, (2) Unsupported or unclassified document type, (3) Invalid invoice/credit-note/debit-note classification, (4) Unclassified negative invoice amounts, (5) Unclassified negative adjustments, (6) Corrupted or unparseable line items, or (7) Invalid sign conventions for declared document type | `DATA_INTEGRITY_ANOMALY` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | User/Admin must classify or correct source entries. Valid credit notes and legitimate negative monthly totals are not failures. |
| **2** | Fewer than 12 calendar months ingested, or calendar gaps between statements | `UNASSESSED (MISSING_PERIODS)` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | User must upload missing monthly statements. Gaps are **never** replaced with zero. |
| **3** | All 12 months have $R_m = 0$ | `ASSESSED_DORMANT` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | Commercially dormant enterprise. |
| **4** | All 12 months have $R_m < 0$ (validated returns exceed billings every month) | `ASSESSED_CHRONIC_DEFICIT` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | Chronic contraction distress. |
| **5** | Mixed positive/negative months with 12-month mean $\bar{R} \le 0$ | `ASSESSED_NET_NONPOSITIVE` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | $CV$ mathematically undefined; score floored. |
| **6** | $k=M$ (only final month positive, $M-k=0$), or positive months $< 3$, or $R_M \le 0$ | `UNASSESSED (INSUFFICIENT_HISTORY)` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | Requires additional operating history before compound growth can be evaluated. |
| **7** | $\bar{R} > 0, R_k > 0, R_M > 0, M-k \ge 2$, and $\ge 3$ positive months | `ASSESSED_ACTIVE` | $\mathbf{\text{Calculated}}$ | **Eligible** (uses $S_{\text{rev}}$) | Fully verified deterministic score. |

### 11.4 T13W High-Frequency Provisional Series
For fast-growing MSMEs, UrsBiz defines a provisional Trailing 13-Week (T13W) weekly series:
$$\text{CWGR}_{\%} = \left( \left(\frac{W_{13}}{W_1}\right)^{\frac{1}{12}} - 1 \right) \times 100$$
$$\mathbf{S_{\text{rev, provisional}} = \max\left(0.0, \min\left(100.0, 70.0 + (0.46 \times \text{CWGR}_{\%}) - (12.0 \times CV_{\text{weekly}})\right)\right)}$$
The T13W score is explicitly marked **`[PROVISIONAL_WEEKLY_CALIBRATION]`** and does not override the authoritative T12M score in formal bank credit reports.

---

## 12. BHS Scoring and Eligibility Framework

### 12.1 Six Pillars of Financial Intelligence
1. **Profitability ($S_{\text{prof}}$ - Weight: 25% in BHS-6 / 30% in BHS-4):** Operating Profit Margin (OPM).
2. **Liquidity ($S_{\text{liq}}$ - Weight: 20% in BHS-6 / 30% in BHS-4):** Unrestricted cash buffer ($B_{\text{mo}}$) and 90-day debt coverage ($\text{Cov}_{90}$).
3. **Working Capital ($S_{\text{wc}}$ - Weight: 20% in BHS-6 / 25% in BHS-4):** Authoritative sector-specific decoupled scoring ($S_{\text{wc, decoupled}}$) defined in Section 10.2:
   - *Manufacturing:* $0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
   - *Wholesale Trading:* $0.50 S_{\text{dso}} + 0.30 S_{\text{dio}} + 0.20 S_{\text{dpo}}$
   - *Cash Retail:* $0.65 S_{\text{dio}} + 0.35 S_{\text{dpo}}$ ($\text{DSO} \equiv 0$)
   - *Services:* $0.70 S_{\text{dso}} + 0.30 S_{\text{dpo}}$ ($\text{DIO} \equiv \text{N/A}$)  
   *Diagnostic Invariant:* Cash Conversion Cycle (CCC) and Operating Cash Cycle (OCC) remain separately calculated diagnostic metrics only. Legacy CCC/OCC scoring is retained solely for historical regression compatibility where explicitly labeled (e.g. TC-03) and must never substitute for the authoritative sector-specific BHS score. If any required component is missing, $S_{\text{wc}}$ transitions to **`UNASSESSED (MISSING_WC_COMPONENT)`**.
4. **Revenue Stability ($S_{\text{rev}}$ - Weight: 15% in BHS-6 / 15% in BHS-4):** CMGR and volatility ($CV$) evaluated via the 7-step sequence.
5. **Solvency & Debt ($S_{\text{solv}}$ - Weight: 10% in BHS-6 / N/A in BHS-4):** $\text{DSCR}_{\text{cash}}$ and ICR.
6. **Customer Risk ($S_{\text{cust}}$ - Weight: 10% in BHS-6 / N/A in BHS-4):** Top-1% share and HHI counterparty risk.

### 12.2 Absolute Prohibition on Silent Weight Renormalization
If any required component is missing, the system **must never silently renormalize** remaining weights (e.g. dividing scores by $0.80$). It emits either **BHS-6** (all 6 pillars verified), **BHS-4** (under approved Zero-Debt or Retail Cash profiles with fixed 30/30/25/15 weights), or halts with **`STATUS: UNASSESSED`**.

---

## 13. Debt Evidence and Solvency Classification

### 13.1 Four-Tier Debt Verification Architecture
1. **Tier A (Independently Verified Zero Debt):** 365d clean bank statements across all accounts + clean MCA-21 charge search + clean credit bureau report + signed KMP declaration. (Permits BHS-4).
2. **Tier B (Bank-Verified Zero Debt):** 365d clean bank statements + owner declaration (bureau search absent). (Permits BHS-4 with advisory badge `[BHS-4: Bureau Search Pending]`).
3. **Tier C (Owner-Declared Zero Debt):** Declaration only; bank statements incomplete ($<365$ days). (Blocks BHS-4 & BHS-6; `UNVERIFIED_DEBT_DECLARATION`).
4. **Tier D (Missing Debt Data):** No debt disclosed and bank coverage partial. (Blocks scoring; `MISSING_DEBT_DATA`).

### 13.2 Limitations of MCA-21 Portal Search
An MCA-21 clean search **does not prove zero debt**: it covers only corporate entities (not proprietorships/partnerships) and registered charges (ignoring unsecured business loans, promoter loans, NBFC loans without hypothecation, and factoring debt).

---

## 14. Cryptographic Audit, Provenance, and Security Boundaries

Wave 2 preserves all Wave 1 cryptographic guarantees while explicitly bounding infrastructure maturity:

### 14.1 Immutable Sequential SHA-256 Hash Chain
Audit logs form an immutable sequential hash chain:
$$H_n = \text{SHA-256}(H_{n-1} \mathbin{\Vert} \text{Payload}_n)$$
- **Not a Merkle Tree:** The subledger is strictly **not a Merkle tree**; it provides linear sequential tamper-evidence rather than logarithmic tree inclusion proofs.

### 14.2 Wave 1 Asymmetric Signing Status & KMS Provider Abstraction
To ensure technical accuracy, UrsBiz explicitly distinguishes implemented architectural components from unverified live cloud infrastructure:

- **Implemented in Wave 1 (According to Repository Closure Evidence):**
  1. *Ed25519 Signing Architecture:* Asymmetric signature generation and verification data structures.
  2. *Key-Provider Abstraction:* The `KmsKeyProvider` interface designed to decouple application business logic from specific cryptographic backends.
  3. *Public-Key Storage & Verification Architecture:* Dedicated `asymmetric_keys` database table storing active and rotated public keys with downgrade metadata occupancy guards.
  4. *External Private-Key Boundary:* Application database schemas store only public verification keys; private keys are isolated outside web application context.
  5. *Worker-Side Signing & Least-Privilege Architecture:* Stored procedures grant execution rights to dedicated role `ursbiz_kms_worker` while denying direct audit table DML to application role `ursbiz_app`.

- **Not Verified as Live Production Infrastructure:**
  1. *GCP KMS Keyring Provisioning:* Live Google Cloud KMS keyrings, crypto keys, and resource IDs have not been verified as provisioned in production.
  2. *Live Cloud KMS Signing Operations:* Live HTTP/gRPC round-trip signing against live cloud KMS APIs has not been tested or verified in live staging.
  3. *Cloud HSM Deployment:* Hardware Security Module (FIPS 140-2 Level 3 HSM) deployment has **not** occurred and must not be claimed without independent live operational evidence.
  4. *Production IAM & Key Lifecycle Configuration:* Production service account IAM bindings, automatic annual key rotation policies, and key destruction lifecycles remain forward deployment tasks.
  5. *KMS Failover & Disaster Recovery:* Production disaster recovery, cross-region failover, and KMS outage fallback handlers remain to be implemented.

---

## 15. Complete Test Inventory and Evidence Classification

The test suite is strictly stratified into four distinct categories. **No unexecuted test is claimed as passed.**

### 15.1 Category 1: Mathematical Recalculations (Deterministic Verification)

| Test ID | Metric / Function | Input Data & Preconditions | Expected Assertion | Recalculated Output | Authoritative Status |
|---|---|---|---|---|:---:|
| **TC-01** | Complete RMC Derivation | Open RM ₹25L, Purchases ₹170L, Returns ₹2L, Write-off ₹1L, Close RM ₹15L | $\text{RMC} = 25 + 170 - 2 - 1 - 15 = \mathbf{₹1,77,00,000.00}$ | $\mathbf{₹1,77,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-01B** | Unit-Test Manufacturing COGS | RMC ₹180L, Labour ₹35L, MOH ₹15L, $\Delta\text{WIP} = +4\text{L}, \Delta\text{FG} = -2\text{L}$ | $\text{COGS} = 230\text{L} - 4\text{L} - (-2\text{L}) = \mathbf{₹2,28,00,000.00}$ | $\mathbf{₹2,28,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-02** | Sub-Paisa Line Extension | 100,000 units scrap @ ₹0.0001 per unit | Line extension $= \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$ | $\mathbf{₹10.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03** | Working Capital CCC Score (Historical) | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ (Legacy v2.4 formula) | $\text{CCC} = \mathbf{44.52\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $\mathbf{44.52\text{d}} \implies S_{\text{wc}} = \mathbf{96.5}$ | `HISTORICAL_REGRESSION_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03B**| Manufacturing Working Capital (Authoritative) | $S_{\text{dso}} = 85.0, S_{\text{dio}} = 90.0, S_{\text{dpo}} = 80.0$ (Decoupled formula) | $S_{\text{wc}} = 0.45(85.0) + 0.35(90.0) + 0.20(80.0) = \mathbf{85.75}$ | $S_{\text{wc}} = \mathbf{85.75}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-06** | Decoupled Retail Working Capital | Cash retail: $S_{\text{dio}} = 87.2, S_{\text{dpo}} = 100.0$ | $S_{\text{wc}} = 0.65(87.2) + 0.35(100.0) = \mathbf{91.68}$ | $S_{\text{wc}} = \mathbf{91.68}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-10** | MECE OCF Reconciliation | Collections ₹32L, Other ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L | $\text{OCF} = ₹33,00,000 - ₹26,50,000 = \mathbf{+₹6,50,000.00}$ | $\mathbf{+₹6,50,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; Monthly $= \mathbf{₹9,59,178.08}$ | $\mathbf{₹9,59,178.08}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Contractual EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Runway} = \mathbf{0.0\text{d}}$ | $\mathbf{0.0\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Contractual EMI ₹2.01L | $\text{Cov}_{90} = \frac{45\text{L}}{2.01\text{L}} = \mathbf{22.39} \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $\mathbf{22.39} \implies S_{\text{cov}} = \mathbf{100.0}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-15** | Case 4 Precision DSO | Avg Gross AR ₹61.95L, Gross Credit Sales ₹2.832 Cr | $\text{DSO} = \frac{61.95}{283.20} \times 365 = \mathbf{79.84375\text{d}} \approx \mathbf{79.84\text{d}}$ | $\mathbf{79.84\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-16** | GST-Exclusive Net Revenue | Invoiced ₹1,18,000 (Subtotal ₹100k + 18% GST ₹18k) | Net Revenue $= \mathbf{₹1,00,000.00}$; Tax Liability $= ₹18,000$ | $\mathbf{₹1,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-17** | Ineligible ITC Capitalized | Executive sedan (Sec 17(5)(a)): ₹100k + ₹18k GST | ITC blocked; Asset capitalized at $\mathbf{₹1,18,000.00}$ | $\mathbf{₹1,18,00,00.00}$ (paise: 11800000 = ₹1,18,000.00) | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-18** | Case 2 CFADS Consistency | Collections ₹696.2L, Disb ₹607.7L, OpEx ₹180L, GST ₹25.2L | $\text{CFADS} = \mathbf{-₹1,16,70,000.00}$; $\text{DSCR}_{\text{cash}} = \mathbf{-2.98}$ | $\mathbf{-2.98}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-23** | Forex Realized Gain | Invoice \$10,000 @ ₹84.00; Payment realized @ ₹84.50 | Realized gain $= \mathbf{+₹5,000.00}$ credited to forex ledger | $\mathbf{+₹5,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |

### 15.2 Category 2: Design-Level Acceptance Criteria (Architectural Invariants)

| Test ID | Focus Area | Precondition | Expected Design Invariant | Authoritative Status |
|---|---|---|---|:---:|
| **TC-04** | Missing Credit Purchases | Inventory held; AP bills missing | Working Capital marked $\mathbf{INSUFFICIENT\_DATA}$; composite halted | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-05** | Service Working Capital (Historical) | Software firm ($\text{DIO} = \text{N/A}$); legacy v2.4 formula | Evaluated via $\text{OCC} = \text{DSO} - \text{DPO}$; $S_{\text{wc}} = 0.6 S_{\text{dso}} + 0.4 S_{\text{occ}}$ | `HISTORICAL_REGRESSION_SPEC — PENDING_IMPLEMENTATION` |
| **TC-05B**| Service Working Capital (Authoritative) | Software firm ($\text{DIO} = \text{N/A}$); decoupled formula | $S_{\text{dso}} = 85.0, S_{\text{dpo}} = 90.0 \implies S_{\text{wc}} = 0.70(85.0) + 0.30(90.0) = \mathbf{86.50}$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-07** | BHS-4 Fixed Weights | Verified debt-free MSME | Weights enforced: $\mathbf{30\%, 30\%, 25\%, 15\%}$; no renormalization | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-08** | Retail Profile Badge | B2C walk-in retail store | System emits badge `[BHS-4 (Retail Cash Profile)]` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-09** | Missing Customer IDs | B2B firm; customer IDs missing | BHS-6 blocked; **BHS-4 emitted** with advisory badge | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-14** | Acute Negative Cash | Bank balance in unauthorized overdraft | $S_{\text{liq}} = \mathbf{0.0 / 100}$; Critical default alert raised | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-19** | Unverified Debt Claim | Declares debt-free, bank debits show EMI | Claim rejected; Solvency marked $\mathbf{MISSING\_DEBT\_DATA}$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-20** | Tier A Debt Verification | Bank clean, MCA21 clean, bureau clean | Solvency marked `NOT_APPLICABLE_DEBT_FREE`; BHS-4 emitted | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-21** | Stale Statement Coverage | Statement coverage cutoff date $>45$ days ago | Liquidity marked $\mathbf{STALE\_INSUFFICIENT\_DATA}$; composite gated | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-22** | Bank Contra Transfer | Internal transfer between Current A and B | Both entries tagged `NON_CASH_CONTRA`; OCF impact $= \mathbf{₹0.00}$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-26** | Canonical Scores API | Client queries `/api/v1/business/scores` | Response conforms to `BusinessScoresResponse` schema | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-33** | 256-Bit Pairing Entropy | Device pairing token generated | Pairing token possesses $\ge 256$ bits of physical cryptographic entropy | `DESIGN_SPECIFICATION — PENDING_POS_SUITE` |
| **TC-34** | Hash-at-Rest Storage | Device token inspected in database | Plaintext absent; database holds strictly Argon2id/SHA-256 hash | `DESIGN_SPECIFICATION — PENDING_POS_SUITE` |
| **TC-36** | Revoked Device Rejection | Request signed by revoked device | Device request rejected immediately with `403 Forbidden (DEVICE_REVOKED)` | `DESIGN_SPECIFICATION — PENDING_POS_SUITE` |
| **TC-37** | Nonce History on Revoke | Integration device revoked | Historical device nonce records preserved intact in audit tables | `DESIGN_SPECIFICATION — PENDING_POS_SUITE` |
| **TC-38** | Multi-Tenant Session Context | User attempts access across business IDs | Tenant context isolation enforces strict boundary; HTTP 403 raised | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-01** | Exact Same-File Re-Upload | File A re-uploaded with matching file hash | Stage 1 matches $H_{\text{source\_line}} \implies 0$ duplicate rows inserted; idempotent skip | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-02** | Repeated Parser Execution | Repeated parsing of same raw file | Deterministic 0-indexed row position produces identical $H_{\text{source\_line}}$; zero drift | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-03** | Identical Same-File Distinct Rows | Two distinct ₹500 withdrawals in same statement | Distinct row indices $r_1 \neq r_2 \implies$ both committed as distinct ledger rows | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-04** | Case 1 Cross-File Match (Ref + Balance) | Matching ref & running balance in different files | Stage 2 flags $K_{\text{cross\_file}} \implies$ held for human review; zero auto-deletion | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-05** | Case 1B Cross-File Match (Ref, No Balance) | Matching ref, running balance absent | Stage 2 flags candidate match $\implies$ held for human review in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-06** | Case 2 Cross-File Match (Balance, No Ref) | Matching running balance & narration, ref absent | Stage 2 flags candidate match $\implies$ held for human review; balance cannot auto-delete | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-07** | Case 3 Cross-File Match (Neither Ref Nor Balance) | Matching date, amount, direction, narration | Stage 2 flags candidate match $\implies$ held for human review in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-08** | Shared Reference Cross-File Distinct | Shared batch payroll ref across files | Enters human review; reviewer selects `RETAIN_AS_DISTINCT`; both committed | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-09** | Human Duplicate Resolution Audit | Reviewer selects `MERGE_AS_DUPLICATE` | Both source records retained; secondary flagged; resolution audited with written rationale | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |

### 15.3 Category 3: Historical Wave 1 Test Execution Claims (Repository Reports)
These tests reflect historical execution claims recorded in project reports (`docs/wave1_1_3_2_ar_metadata_downgrade_report.md` Section 6.1 and `docs/wave1_formal_git_closure_report.md`). **These tests were not re-executed or independently validated during this v3.1 architecture review.**
- **Reported Command in Historical Docs:** `python -m pytest backend/tests/test_financial_audit_security.py -v`
- **Reported Result in Historical Docs:** **39 PASSED / 0 FAILED / 0 SKIPPED (Execution Time: 7.21s)**.

| Test ID | Repository Test Method in Historical Report | Reported Line | Asserted Behavior in Repository Code | Historical Claim Status |
|---|---|:---:|---|:---:|
| **TC-24** | `test_cross_tenant_reversal_rejection` | L383 | Asserts tenant isolation blocks cross-business allocation reversals | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-25** | `test_concurrent_competing_reversal_race_condition_protection` | L551 | Asserts 5 concurrent competing threads are serialized by `SELECT FOR UPDATE`; 1 succeeds, 4 fail | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-27** | `test_symmetrical_ar_and_ap_reversals` | L427 | Asserts valid AR & AP partial reversals, sequential hash chain updates, and excess reversal rejection | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-28** | `test_unauthorized_actor_rejection` | L333 | Asserts requests by unauthorized roles/actors are rejected by RBAC with `UNAUTHORIZED_ACTOR` | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-29** | `test_app_denial_of_reversal_procedure_and_direct_dml` | L292 | Asserts application role (`ursbiz_app`) is denied execution on reversal stored procedures and direct table DML | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-30** | `test_authenticated_app_role_privileges` | L258 | Asserts `ursbiz_app` role lacks superuser, bypassrls, createrole, and createdb privileges | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-31** | `test_authenticated_kms_worker_privileges` | L274 | Asserts `ursbiz_kms_worker` role lacks superuser and bypassrls, with zero admin fallback | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-32** | `test_asymmetric_tampering_detection` | L851 | Verifies Ed25519 signature validity and asserts detection of tampered actor IDs and amounts | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-32B**| `test_migration_0001_downgrade_refusal_when_signature_algorithm_populated` | L2288 | Asserts migration 20261116_0001 refuses downgrade when `signature_algorithm` metadata column alone is populated | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-32C**| `test_migration_0001_downgrade_refusal_when_currency_populated` | L2391 | Asserts migration 20261116_0001 refuses downgrade when `currency` metadata column alone is populated | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-35** | `test_nonce_replay_protection` | L674 | Asserts identical request nonces submitted within grace window are blocked with `replay detected` (Backend security test) | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-EX1**| `test_integer_paise_and_currency_validation` | L1014 | Validates exact Decimal to integer paise conversion and rejects fractional paise | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-EX2**| `test_direct_worker_audit_table_dml_denied` | L1624 | Asserts direct `INSERT`, `UPDATE`, and `DELETE` on audit tables are revoked from `ursbiz_kms_worker` | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |
| **TC-EX3**| `test_record_transition_checkpoint_procedure_access` | L1670 | Asserts `ursbiz_kms_worker` has `EXECUTE` on transition checkpoint procedure while `ursbiz_app` is denied | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.1` |

### 15.4 Category 4: Tests Awaiting Wave 2 Implementation
The following automated tests require Wave 2 implementation authorization before code can be authored:
1. Bank Statement Ingestion Parsers (`test_bank_statement_csv_mt940_parser.py`).
2. Two-Stage Deduplication Engine (`test_bank_deduplication_two_stage.py`).
3. Two-Legged Contra Auto-Matching (`test_bank_contra_matcher.py`).
4. Deterministic Financial Calculation Engine (`test_financial_metrics_engine.py`).
5. Human-in-the-Loop Categorization UI (`test_bank_reconciliation_flow.py`).
6. Hardware POS Device Pairing & Nonce Integration Suite (`test_integration_device_pos_suite.py`).

---

## 16. Unresolved Risks and Pilot Validation Requirements

1. **Customer Risk Weight Calibration:** Option A ($w_1 = 0.50, w_2 = 0.025$) produces strict penalties on 5-client SMEs ($40/100$); Option B ($w_1 = 0.40, w_2 = 0.015$) aligns with commercial banking standards ($62/100$). Requires empirical pilot calibration before production freeze.
2. **Decoupled Working Capital Weights:** Sector weights ($0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$) are designated as provisional pending MSME cohort testing.
3. **Weekly Revenue Series Calibration:** T13W scaling factor ($0.46 \times \text{CWGR}_{\%} - 12.0 \times CV$) remains provisional pending high-frequency MSME data validation.
4. **Production Cloud HSM & KMS Infrastructure:** Live Google Cloud KMS keyrings, HSM IAM roles, and key rotation policies must be provisioned during production deployment.
5. **Physical POS Hardware Testing:** Hardware pairing entropy and token lifecycle tests require dedicated device integration testing in Wave 2.

---

## 17. Explicit Implementation Authorization Status

v3.1 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.

**Final status: DESIGN-ONLY. Wave 2 implementation remains unauthorized pending independent review and explicit user approval.**
