# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v3.4)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 3.4 (Final Financial Accuracy, Scoring Consistency & Architecture Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ARCHITECTURAL SPECIFICATION)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.4.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Version and Document Status

This document constitutes the formal, self-contained architecture, mathematical invariant, and test specification for Wave 2 of the UrsBiz platform. It supersedes all prior proposals (v2.1 through v3.3).

- **Implementation Authorization:** **WITHHELD**. No application source code, database migrations, SQL schemas, packages, or test files have been altered or executed.
- **Architectural Scope:** Establishes deterministic financial calculations, audit-grade subledger data flows, multi-statement banking ingestion, two-stage multi-path bank transaction deduplication across all 10 pairwise format combinations, typed canonical serialization, reference-preserving narration normalization (`NORM_V2`), complete Business Health Score (BHS) component scoring mathematics with strict DPO approval gating, five-tier debt verification architecture with qualified Tier A scope, post-tax OCF and single-deduction CFADS, single-tax liquidity outflow accounting, corrected manufacturing cost tiers, complete 11-condition Level 1 revenue validation, sample standard deviation revenue scoring, and non-scoring Interest Coverage Ratio (ICR) diagnostics on top of the verified Wave 1 cryptographic foundation.
- **Self-Contained Requirement:** This document contains all necessary definitions, formulas, accounting standards, operational protocols, test inventories, and evidence standards. Developers do not need to consult prior drafts (v2.1–v3.3) to implement Wave 2.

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

## 3. Executive Summary of v3.4 Corrections & Change Log

This version resolves all financial accuracy, scoring consistency, and architectural defects identified during independent review of v3.3. Every change is categorized below:

| # | Focus Area | Status in v3.3 | Authoritative Specification in v3.4 | Specification Category |
|---|---|---|---|---|
| **A** | **Wholesale Working-Capital Weights** | v3.3 inadvertently used an unauthorized 40/40/20 weight distribution ($0.40 S_{\text{dso}} + 0.40 S_{\text{dio}} + 0.20 S_{\text{dpo}}$). | **Restored approved wholesale/trading formula**: $\mathbf{S_{\text{wc, wholesale}} = 0.50 S_{\text{dso}} + 0.30 S_{\text{dio}} + 0.20 S_{\text{dpo}}}$. Manufacturing ($45/35/20$), retail ($65/35$), and services ($70/30$) remain unchanged. Standalone DPO gate preserved. | Approved Policy Restored |
| **B** | **Post-Tax OCF & Authoritative CFADS** | Section 8.2 included statutory taxes in OCF outflows, while Section 8.3 subtracted statutory tax again in CFADS, double-counting tax cash outflows. | **Established consistent post-tax OCF convention**: $\text{OCF}$ includes operating cash tax payments. CFADS is defined strictly as $\mathbf{\text{CFADS} = \text{OCF} - \text{MandatoryMaintenanceCapEx}}$. Statutory tax is not deducted twice. Reconciled TC-10 ($+₹6.50\text{L}$) and TC-18 ($-₹116.70\text{L}$). | Accounting Standard Correction |
| **C** | **Liquidity Outflow Single-Tax Invariant** | Section 12.2.2 separately added `GST Challans + Statutory Tax`, risking double-counting GST. | **Standardized liquidity outflow to single-tax inclusion**: $\text{Outflow}_{\text{mo}} = (\text{TradeVendor} + \text{DirectOpEx} + \text{StatutoryTax}) / (N_{\text{days}}/30)$, where `OUTFLOW_STATUTORY_TAX` encompasses GST, advance tax, and TDS. Added TC-38. | Liquidity Mathematics Correction |
| **D** | **Manufacturing Cost Flow Recalculation** | RMC text stated ₹49L while arithmetic gave ₹50L; downstream Prime Cost, COGM, and COGS were distorted. | **Corrected derivation**: $\mathbf{\text{RMC} = ₹50,00,000.00}$, $\mathbf{\text{Prime Cost} = ₹65,00,000.00}$, $\mathbf{\text{COGM} = ₹74,00,000.00}$, $\mathbf{\text{COGS} = ₹76,00,000.00}$. Detailed accounting treatment of normal process waste (absorbed in good production) vs abnormal loss/NRV/shortage (expensed to P&L). | Cost Accounting Recalculation |
| **E** | **Financial Formatting Cleanliness** | Table in Section 8.1 contained malformed typographical grouping `irregular comma placement (e.g. misplaced grouping)`. | Corrected typographical display strictly to standard Indian numbering: $\mathbf{₹50,000.00}$. All opening, closing, and contra balances verified. | Formatting Correction |
| **F** | **Full 11-Condition Level 1 Revenue Validation** | v3.3 omitted seven general integrity checks, retaining only four GST validations. | **Restored complete 11-condition validation suite** (7 general integrity + 4 GST/e-invoice). Clarified document vs dataset quarantine; allowed valid credit notes, reversals, and legitimate negative monthly revenue. Added TC-41. | Data Integrity Specification |
| **G** | **Sample CV & Approved Revenue Scoring** | v3.3 used population standard deviation ($N$) and unauthorized scoring coefficients ($60 + 1.3333 \times \text{CMGR} - 20 \times CV$). | **Restored approved sample standard deviation** (Bessel's correction $M-1$) and approved scoring formula: $\mathbf{S_{\text{rev}} = \max(0, \min(100, 70.0 + 2.0 \times \text{CMGR}_{\%} - 30.0 \times CV))}$. Edge cases and 7-step precedence preserved. | Approved Scoring Formula Restored |
| **H** | **Debt-Free Solvency Scoring & BHS-6 Gating** | v3.3 automatically assigned $S_{\text{solv}} = 100.0$ to debt-free entities, masking negative cash flows. | **Separated debt service from cash-generation health**: Verified debt-free entities receive $\mathbf{\text{Debt-Service Status} = NOT\_APPLICABLE\_DEBT\_FREE}$. BHS-6 marked $\mathbf{UNASSESSED}$ under no-renormalization rule. Negative CFADS exposed clearly. | Credit Assessment Correction |
| **I** | **Qualified Tier A Zero-Debt Evidence Scope** | Tier A was labeled absolute zero debt, conflicting with documented limitations of MCA-21 and bank statements. | **Renamed to $\mathbf{INDEPENDENTLY\_CORROBORATED\_NO\_DEBT\_WITHIN\_DECLARED\_EVIDENCE\_SCOPE}$**. Explicitly documented legal and evidentiary coverage limits of MCA-21, 365-day bank statements, and owner declarations. | Evidentiary Standard Qualification |
| **J** | **ICR Diagnostic & DSCR 365-Day Period Invariant** | ICR was undefined; DSCR horizon lacked explicit forward-period alignment rules. | **Defined ICR as a separate non-scoring diagnostic**: $\mathbf{\text{ICR} = \frac{\text{EBIT}}{\text{InterestExpense}}}$ (does not affect $S_{\text{solv}}$ or BHS). Enforced forward 365-calendar-day alignment for DSCR; mismatched periods return $\mathbf{UNASSESSED}$. Added TC-39 and TC-40. | Metric Specification & Invariant |
| **K** | **Deduplication Semantics & Flowchart Execution Order** | Flowchart placed reference extraction after Stage 2; core mismatches were labeled commercial distinctness. | **Corrected flowchart order**: `NORM_V2` Reference Extraction precedes Stage 2 candidate detection. Mismatches labeled $\text{NO\_CANDIDATE\_FOUND}$ or $\text{MATCHING\_EVIDENCE\_INSUFFICIENT}$ without claiming proof of commercial uniqueness. | Pipeline Flow & Terminology |

---

## 4. Complete Wave 2 Architecture Proposal

Wave 2 transitions UrsBiz from an immutable double-entry subledger foundation to a deterministic financial intelligence platform.

### Core Architectural Invariants:
1. **Deterministic Execution:** Financial metrics (DSO, DPO, DIO, CCC, OCF, Runway, Debt Coverage, BHS) are evaluated exclusively via closed-form mathematical equations over verified underlying ledger entries. Statistical heuristics and LLM hallucinations are strictly prohibited from core calculations.
2. **End-to-End Provenance:** Every metric links back to immutable underlying transactions, bank statement lines, or invoice records signed with Ed25519 asymmetric keys.
3. **Integer Currency Precision:** All financial calculations operate in minor currency units (paise) stored as 64-bit signed integers (`bigint`), eliminating binary floating-point roundoff errors. Sub-paisa unit prices are evaluated in exact decimal arithmetic and rounded to paise at line extension using `ROUND_HALF_UP`.
4. **Explicit Gating on Incomplete Evidence:** Missing bank statements, unverified debts, unapproved scoring functions, or incomplete periods transition the affected metric to `UNASSESSED` or `PROVISIONAL`. Missing values are never fabricated or imputed.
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
        RefExtractor["NORM_V2: Structured Reference Extraction & Account Masking"]
        Stage2MultiPath["Stage 2: 10-Pair Cross-Format Candidate Engine"]
        ContraMatcher["Two-Legged Contra Reconciliation Engine"]
        NegQuarantine["Negative Balance Quarantine & Verification Gate"]
    end

    subgraph Wave2Intelligence["Wave 2 Deterministic Calculation Engine"]
        CashFlowEngine["Two-Account Post-Tax OCF & CFADS Engine"]
        WC_Engine["Sector-Specific Decoupled Working Capital Engine (DSO, DIO, DPO)"]
        StabilityEngine["7-Stage Linear Revenue Validation Engine (CMGR, CV)"]
        SolvencyEngine["Tiered Debt & Contractual Runway Engine (Cov_90, DSCR, ICR)"]
        DPOGate{"DPO Function Formally Approved?"}
        BHS_Composite["Business Health Score Framework (BHS-6 & BHS-4)"]
    end

    AR --> WC_Engine
    AP --> WC_Engine
    BankIngest --> Stage1Dedup --> RefExtractor --> Stage2MultiPath --> ContraMatcher --> NegQuarantine
    NegQuarantine --> CashFlowEngine
    CashFlowEngine --> SolvencyEngine
    WC_Engine --> DPOGate
    DPOGate -- "No (Pending Approval)" --> BlockBHS["BLOCK AUTHORITATIVE COMPOSITE BHS<br/>(Emit BHS_SCORING_BLOCKED_PENDING_DPO_APPROVAL)"]
    DPOGate -- "Yes (Calibrated & Approved)" --> BHS_Composite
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
4. **Running Balance Line Integrity:** For every row $k$, $B_{\text{running}, k} \equiv B_{\text{running}, k-1} + \text{Credit}_k - \text{Debit}_k$. Discrepancies raise `RUNNING_BALANCE_ARITHMETIC_BREAK`.
5. **Approved Calendar-Day Freshness Multiplier ($\lambda_{\text{fresh}}$):**
   Freshness is evaluated strictly against the verified coverage cutoff expressed in whole integer calendar days:
   $$T_{\text{cov\_days}} = \text{calendar\_date}(\text{tenant\_as\_of\_time}, \text{Asia/Kolkata}) - \text{statement\_period\_end\_date}$$
   - **Timezone Standard:** Calendar dates are evaluated at `00:00:00` in Indian Standard Time (`Asia/Kolkata`, UTC+05:30).
   - **Restored Approved Piecewise Transfer Function:**
     $$\lambda_{\text{fresh}}(T_{\text{cov\_days}}) = \begin{cases}
     \text{INVALID\_FUTURE\_DATE}, & T_{\text{cov\_days}} < 0 \\
     1.0000, & 0 \le T_{\text{cov\_days}} \le 7 \\
     1.0000 - \left(\frac{T_{\text{cov\_days}} - 7.0}{23.0}\right) \times 0.2000, & 7 < T_{\text{cov\_days}} \le 30 \\
     0.8000 - \left(\frac{T_{\text{cov\_days}} - 30.0}{15.0}\right) \times 0.3000, & 30 < T_{\text{cov\_days}} \le 45 \\
     \text{STALE\_INSUFFICIENT\_DATA}, & T_{\text{cov\_days}} > 45
     \end{cases}$$
   - **Mathematical Boundary Verification:**
     - $T = 0\text{ days} \implies \lambda_{\text{fresh}} = \mathbf{1.0000}$
     - $T = 7\text{ days} \implies \lambda_{\text{fresh}} = \mathbf{1.0000}$
     - $T = 8\text{ days} \implies 1.0000 - \left(\frac{8-7}{23}\right) \times 0.2000 = 1.0000 - 0.00869565... = \mathbf{0.9913}$
     - $T = 30\text{ days} \implies 1.0000 - \left(\frac{30-7}{23}\right) \times 0.2000 = 1.0000 - 0.2000 = \mathbf{0.8000}$
     - $T = 31\text{ days} \implies 0.8000 - \left(\frac{31-30}{15}\right) \times 0.3000 = 0.8000 - 0.0200 = \mathbf{0.7800}$
     - $T = 45\text{ days} \implies 0.8000 - \left(\frac{45-30}{15}\right) \times 0.3000 = 0.8000 - 0.3000 = \mathbf{0.5000}$
     - $T = 46\text{ days} \implies T > 45 \implies \mathbf{STALE\_INSUFFICIENT\_DATA}$ (Composite scoring halted)
     - $T < 0\text{ days} \implies \mathbf{INVALID\_FUTURE\_DATE}$ (Upload date validation exception)
   - **Policy Invariant:** No 30/60/90-day alternative freshness policy exists. Any statement older than 45 calendar days is strictly stale.

---

## 6. Two-Stage Bank Transaction Deduplication & 10-Pair Cross-Format Matching

Bank statement files from diverse financial institutions exhibit substantial variation in data formatting: some provide unique reference numbers (UTR, cheque numbers) and line-by-line running balances (Case 1); others omit running balances (Case 1B); others omit reference numbers (Case 2); and compact statements omit both (Case 3).

### 6.1 Two-Stage Architecture & Scope of Guarantees

To ensure robust ingestion while strictly preserving legitimate distinct transactions, UrsBiz separates deduplication into two distinct architectural stages:
- **Stage 1 (Same-File Idempotency):** Detects identical file re-uploads using a deterministic source-line identity ($H_{\text{source\_line}}$) that binds `file_hash`, `statement_period`, and physical `statement_row_index`. This deterministic source-line identity provides strict same-file deduplication. This stage is the **only stage authorized to automatically skip** an already-ingested line.
- **Stage 2 (Cross-File Candidate Detection):** Detects potential cross-statement overlap across different files using a content-based comparison foundation that strictly **excludes** file hash and row index. In Stage 2, **every candidate match across all ten pairwise cases enters mandatory human review**. No cross-file transaction may be silently discarded.

> [!IMPORTANT]
> **Explicit Scope of Ingestion Guarantees & Mismatch Semantics:**
> 1. Exact same-file re-upload idempotency when deterministic source identity matches.
> 2. Deterministic candidate generation across all 10 pairwise format combinations.
> 3. Mandatory human review for every detected cross-file candidate (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`).
> 4. Preservation of both original source records in the database.
> 5. Immutable audit logging of all duplicate resolutions in `duplicate_resolution_audit`.
> 6. Zero silent deletion or automated merging across files.
> 
> A mismatch during exact core-field comparison indicates that no candidate was produced under that specific path; **it does not constitute mathematical proof that two real-world transactions are distinct**, especially where bank posting delays or date conventions differ. When no candidate is generated, the record is accurately assigned status **`NO_CANDIDATE_FOUND` (`UNIQUE_NOT_INDEPENDENTLY_VERIFIED`)** or **`MATCHING_EVIDENCE_INSUFFICIENT`**. The platform never claims mathematical certainty of real-world uniqueness.

```mermaid
flowchart TD
    subgraph Ingestion["Statement Line Ingestion"]
        TxLine["Ingested Statement Line<br/>(File F, Row r)"]
    end

    subgraph Stage1["Stage 1: Same-File Idempotency Check"]
        GenSrcID["Compute Deterministic Source-Line Identity H_source_line<br/>SHA256(canonical_typed_bytes)"]
        TxLine --> GenSrcID
        MatchSrc{"Exact H_source_line Exists<br/>in Database for Same File?"}
        GenSrcID --> MatchSrc
        MatchSrc -- "Yes (Same File Re-Upload)" --> AutoSkip1["STAGE 1: IDEMPOTENT SKIP<br/>(Raw File Re-Upload Ignored Safely)"]
    end

    subgraph Preprocessing["Pipeline Preprocessing: NORM_V2"]
        MatchSrc -- "No (New File or Unseen Line)" --> RawPreserve["Operation A: Raw Narration Preservation<br/>raw_narration, file_id, row_index"]
        RawPreserve --> RefExtract["Operation B: Structured Bank Reference / Narration Extraction<br/>extracted_ref_no, ref_type (UTR, RRN, IMPS, CHQ)"]
        RefExtract --> Masking["Operation C: Contextual Sensitive Account Masking<br/>Mask anchored accounts to [ACCT_NUM]"]
        Masking --> NormText["Operation D: Narration Normalization (NORM_V2)<br/>Unicode NFC, uppercase, collapse whitespace"]
    end

    subgraph Stage2["Stage 2: 10-Pair Cross-Format Candidate Detection"]
        NormText --> Foundation["Extract Mandatory Core Comparison Foundation:<br/>[account_id, value_date, amount_paise, direction]"]
        
        Foundation --> EvalPair["Determine Comparison Pair Format<br/>(Cases: 1, 1B, 2, 3)"]
        
        EvalPair --> Path1{"Path 1: Shared Reference Match?<br/>(Cases: 1v1, 1v1B, 1Bv1B)"}
        Path1 -- Match --> CandFlag["FLAG CROSS-FILE CANDIDATE<br/>(CROSS_FILE_OVERLAP_REVIEW_REQUIRED)"]
        
        Path1 -- "No / Ref Absent" --> Path2{"Path 2: Running Balance Match?<br/>(Cases: 1v2, 2v2)"}
        Path2 -- Match --> CandFlag
        
        Path2 -- "No / Bal Absent" --> Path3{"Path 3: Narration Overlap Match?<br/>(Cases: 1v3, 1Bv2, 1Bv3, 2v3, 3v3)"}
        Path3 -- Match --> CandFlag
        
        Path3 -- "No / Differing Narration" --> Path4{"Path 4: Sparse Evidence Collision?<br/>(Core fields match, disjoint features)"}
        Path4 -- Match --> CandSparse["FLAG CANDIDATE WITH STATUS:<br/>MATCHING_EVIDENCE_INSUFFICIENT<br/>(CROSS_FILE_OVERLAP_REVIEW_REQUIRED)"]
        
        Path4 -- "No Candidate Found Across All Paths" --> IngestClean["STATUS: NO_CANDIDATE_FOUND<br/>(UNIQUE_NOT_INDEPENDENTLY_VERIFIED)<br/>Committed with Provenance to bank_statement_lines"]
    end

    subgraph Review["Human Resolution & Audited Provenance"]
        CandFlag --> HoldReview["HOLD FOR MANDATORY HUMAN REVIEW<br/>(Zero Silent Discards Across All 10 Pairs)"]
        CandSparse --> HoldReview
        HoldReview --> ReviewAction{"Authorized Reviewer Decision<br/>in duplicate_resolution_audit"}
        ReviewAction -- "Confirm Duplicate" --> AuditedMerge["MERGE_AS_DUPLICATE<br/>- Both Source Records Preserved<br/>- Ingestion Provenance Retained<br/>- Audit Logged with Written Rationale"]
        ReviewAction -- "Confirm Distinct" --> AuditedRetain["RETAIN_AS_DISTINCT<br/>- Both Transactions Committed<br/>- Distinct Active Ledger Entries<br/>- Audit Logged with Written Rationale"]
    end
```

### 6.2 Typed Canonical Serialization Standard

To eliminate ambiguity from raw string concatenation (e.g. distinguishing `("AB", "C")` from `("A", "BC")`) and prevent literal text collisions with null tokens (e.g. distinguishing the literal text `"__NULL__"` from a genuine missing field), all cryptographic hash inputs must be serialized into a typed, framed byte sequence before hashing:

#### Framing Specification:
$$\text{Framed Field} = \text{field\_tag} \mathbin{\Vert} \text{":"} \mathbin{\Vert} \text{type\_code} \mathbin{\Vert} \text{":"} \mathbin{\Vert} \text{byte\_length} \mathbin{\Vert} \text{":"} \mathbin{\Vert} \text{value\_bytes} \mathbin{\Vert} \text{"|"}$$

Framing specification format is `tag:type:len:val|` where `field_tag` is the 2-digit field identifier, `type_code` represents the data type, `byte_length` is the binary UTF-8 byte count, and `value_bytes` is the serialized content.

1. **Fixed Field Tag:** 2-digit zero-padded decimal string representing fixed positional identity (`01` to `12`).
2. **Type Codes:**
   - `T`: Text string (encoded as UTF-8 bytes).
   - `I`: Integer paise (`int64` represented as ASCII decimal without leading zeros).
   - `D`: Calendar date (ISO-8601 string `YYYY-MM-DD`).
   - `E`: Direction enum (`CREDIT` or `DEBIT`).
   - `N`: Null / Missing field.
3. **Null Representation Invariant:**
   A missing or non-applicable field is encoded strictly with type code `N`, byte length `0`, and empty value:
   $$\text{Null Field} = \text{field\_tag} \mathbin{\Vert} \text{":N:0:|"}$$
   In typed framing, every null field resolves to `field_tag \mathbin{\Vert} \text{":N:0:|"}` with type code `N` with length `0`.
   A literal text field containing the characters `"__NULL__"` is encoded with type code `T` and byte length `8`:
   $$\text{Literal Text} = \text{field\_tag} \mathbin{\Vert} \text{":T:8:__NULL__|"}$$
   This completely guarantees that missing fields and literal text strings can **never collide**.
4. **Binary UTF-8 Byte Length Calculation:** Length is measured strictly in **binary UTF-8 bytes** (`len(value.encode('utf-8'))`), not character count. Unicode Normalization Form C (NFC) is deterministically enforced before measurement and byte serialization.
   - **ASCII Text:** `"Salary"` $\to 6$ UTF-8 bytes $\implies$ `Tag:T:6:Salary|`.
   - **Kannada Text:** `"ಬೆಂಗಳೂರು"` $\to \mathbf{24\text{ UTF-8 bytes}}$ $\implies$ `Tag:T:24:ಬೆಂಗಳೂರು|`.
   - **Hindi Text:** `"वेतन भुगतान"` $\to \mathbf{31\text{ UTF-8 bytes}}$ $\implies$ `Tag:T:31:वेतन भुगतान|`.
   - **Mixed-Language Text:** `"UPI/Salary/ಬೆಂಗಳೂರು/वेतन"` $\to \mathbf{48\text{ UTF-8 bytes}}$ $\implies$ `Tag:T:48:UPI/Salary/ಬೆಂಗಳೂರು/वेतन|`.
   - **NFC vs NFD Invariant:** Visually equivalent strings in decomposed form (NFD) are converted to canonical precomposed form (NFC) before measurement. E.g. decomposed `"e\u0301"` (3 bytes) normalizes to precomposed `"\u00e9"` (2 bytes), guaranteeing identical byte lengths and identical SHA-256 hashes across differing client platforms.
   - **Empty Text:** `""` $\to 0$ UTF-8 bytes $\implies$ `Tag:T:0:|`.
   - **Null Field:** Missing value $\to 0$ bytes $\implies$ `Tag:N:0:|`.
5. **Binary Output:** The framed sequence is encoded to UTF-8 binary bytes and passed to SHA-256:
   $$H = \text{SHA256}(\text{UTF8}(\text{framed\_sequence}))$$

### 6.3 Reference-Preserving Bank Narration Normalization Pipeline (`NORM_V2`)

To enable reliable candidate matching when reference numbers are embedded within narrations while safeguarding sensitive account numbers, UrsBiz implements `NORM_V2`. This pipeline strictly executes **prior to Stage 2 candidate detection** and separates four distinct operations:

#### Operation A — Raw Source Preservation
- The original, unedited statement narration is permanently stored in `raw_narration`.
- Raw source text is **never overwritten**, truncated, or mutated. Full file and row provenance (`statement_file_id`, `statement_row_index`) is retained.

#### Operation B — Structured Reference Extraction
Before text normalization and masking, an extraction engine scans the raw narration for standard Indian banking identifiers:
- **UTR Numbers:** 16-character alphanumeric sequences matching RBI UTR patterns (e.g. `UTRB...`, `PUNB...`, `HDFC...`).
- **UPI Transaction IDs / RRN:** 12-digit numeric sequences following `UPI/`, `UPI-`, `UPI/CR/`, `UPI/DR/`, or standalone 12-digit Retrieval Reference Numbers (RRN).
- **IMPS References:** 10- or 12-digit numeric sequences following `IMPS/` or `IMPS-`.
- **Cheque Numbers:** 6-digit numeric sequences associated with clearing tokens (`CHQ`, `CHEQUE`, `CLR`).
- Extracted references are stored as structured provenance-bearing attributes: `extracted_ref_no`, `ref_type`, `ref_source_fragment`. They remain available as first-class matching signals (Path 1) regardless of downstream narration transformations.

#### Operation C — Contextual Sensitive-Token Masking
- Indiscriminate masking of all long numbers is **strictly prohibited**, as it destroys reference matching evidence.
- Masking is applied **only** to numbers positively identified as sensitive account or card numbers via contextual anchoring keywords:
  - Sequences immediately preceded by `A/C`, `ACCT`, `AC NO`, `SB`, `CA`, `OD`, `CC`, or `TO A/C`.
  - Specific recipient account digits in NEFT/RTGS beneficiary tokens.
- Numbers matching extracted reference formats (UTRs, RRNs) are **never masked**.
- Ambiguous numeric sequences that lack account keywords and cannot be confidently classified are **preserved unmasked** in normalized text with an audit flag `AMBIGUOUS_NUMERIC_TOKEN`.
- Raw unmasked source text is permanently accessible to compliance officers in the access-controlled audit log.

#### Operation D — Narration Normalization Steps (`NORM_V2`):
1. **Preserve Source:** Store raw text in `raw_narration`.
2. **Extract References:** Populate `extracted_ref_no` and `ref_type`.
3. **Unicode NFC:** Convert text to Unicode Normalization Form C.
4. **Strip Control Characters:** Remove ASCII control characters (0–31, 127).
5. **Case Folding:** Convert to uppercase (`UPPER()`).
6. **Contextual Account Masking:** Mask confirmed account numbers preceded by account keywords to `[ACCT_NUM]`.
7. **Punctuation Replacement:** Replace punctuation characters with a single space, preserving alphanumeric tokens and hyphens within reference codes.
8. **Whitespace Collapse:** Collapse consecutive whitespace to a single space and trim (`strip()`). Store result in `norm_narration`.

### 6.4 Complete 4 × 4 Multi-Path Cross-Format Candidate Detection Matrix

UrsBiz defines a complete 4 × 4 matching matrix covering all **ten unique unordered pairwise format combinations** (and their symmetric equivalents):

- **Case 1:** Reference Present (`ref_no != NULL`), Running Balance Present (`B_running != NULL`).
- **Case 1B:** Reference Present (`ref_no != NULL`), Running Balance Absent (`B_running == NULL`).
- **Case 2:** Reference Absent (`ref_no == NULL`), Running Balance Present (`B_running != NULL`).
- **Case 3:** Reference Absent (`ref_no == NULL`), Running Balance Absent (`B_running == NULL`).

#### Mandatory Core Foundation:
Every candidate check across all ten pairs begins by evaluating the mandatory shared core foundation:
$$\text{Core Foundation} = [\text{account\_id}, \text{value\_date}, \text{amount\_paise}, \text{direction}]$$
If any core attribute differs, no candidate is produced under the exact-match paths.

#### The Complete Ten-Pair Matching Matrix:

| # | Pair Combination | Available Shared Attributes | Incompatible / Disjoint Features | Primary Candidate Path | Matching Behavior & Status Assignment |
|---|---|---|---|---|---|
| **1** | **Case 1 vs Case 1** | Core fields, `ref_no`, `B_running`, `norm_narration` | None (Both fully featured) | **Path 1** (Ref) & **Path 2** (Bal) | Evaluates shared reference number primary; running balance corroborates. Candidate flagged with high confidence (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`). |
| **2** | **Case 1 vs Case 1B** | Core fields, `ref_no`, `norm_narration` | Case 1 has `B_running`; Case 1B lacks `B_running` | **Path 1** (Ref-Assisted) | Matches on shared external reference number. Missing running balance in Case 1B is ignored; it is never treated as evidence of a different transaction. Candidate flagged for human review. |
| **3** | **Case 1 vs Case 2** | Core fields, `B_running`, `norm_narration` | Case 1 has `ref_no`; Case 2 lacks `ref_no` | **Path 2** (Balance-Assisted) | Matches on shared running balance assisted by normalized narration overlap. Missing reference in Case 2 is ignored. Candidate flagged for human review. |
| **4** | **Case 1 vs Case 3** | Core fields, `norm_narration` (if present) | Case 1 has `ref_no` and `B_running`; Case 3 has neither | **Path 3** (Narration) / **Path 4** (Sparse) | Evaluates core fields and narration overlap. Missing reference and balance in Case 3 are **not** evidence of non-duplicate status. If narration matches, flagged under Path 3; if narration is uninformative, flagged under Path 4 with status `MATCHING_EVIDENCE_INSUFFICIENT`. Mandatory human review. |
| **5** | **Case 1B vs Case 1B** | Core fields, `ref_no`, `norm_narration` | Neither has `B_running` | **Path 1** (Ref-Assisted) | Matches on shared reference number assisted by normalized narration. Candidate flagged for human review. |
| **6** | **Case 1B vs Case 2** | Core fields, `norm_narration` (if present) | Disjoint: Case 1B has `ref_no` only; Case 2 has `B_running` only | **Path 3** (Narration) / **Path 4** (Sparse) | Neither shared reference nor shared balance exists. System evaluates core foundation plus narration overlap. If narrations match, flagged under Path 3; if narrations diverge or are sparse, flagged under Path 4 with status `MATCHING_EVIDENCE_INSUFFICIENT`. Zero silent skips; mandatory human review. |
| **7** | **Case 1B vs Case 3** | Core fields, `norm_narration` (if present) | Case 1B has `ref_no`; Case 3 has neither `ref_no` nor `B_running` | **Path 3** (Narration) / **Path 4** (Sparse) | Matches on core foundation plus narration. If narration matches, flagged under Path 3; if sparse, flagged under Path 4 with status `MATCHING_EVIDENCE_INSUFFICIENT`. Mandatory human review. |
| **8** | **Case 2 vs Case 2** | Core fields, `B_running`, `norm_narration` | Neither has `ref_no` | **Path 2** (Balance-Assisted) | Matches on shared running balance assisted by narration. Candidate flagged for human review. |
| **9** | **Case 2 vs Case 3** | Core fields, `norm_narration` (if present) | Case 2 has `B_running`; Case 3 has neither `ref_no` nor `B_running` | **Path 3** (Narration) / **Path 4** (Sparse) | Matches on core foundation plus narration. If narration matches, flagged under Path 3; if sparse, flagged under Path 4 with status `MATCHING_EVIDENCE_INSUFFICIENT`. Mandatory human review. |
| **10**| **Case 3 vs Case 3** | Core fields, `norm_narration` (if present) | Neither has `ref_no` nor `B_running` | **Path 3** (Narration) / **Path 4** (Sparse) | Matches on core foundation plus narration. If narration matches, flagged under Path 3; if sparse, flagged under Path 4 with status `MATCHING_EVIDENCE_INSUFFICIENT`. Mandatory human review. |

#### Symmetric Equivalence Invariant:
For all pairs $(X, Y)$, the reverse comparison $(Y, X)$ evaluates identically:
$$\text{Match}(X, Y) \equiv \text{Match}(Y, X)$$
Specifically: Case 1B vs 1 $\equiv$ Pair 2; Case 2 vs 1 $\equiv$ Pair 3; Case 3 vs 1 $\equiv$ Pair 4; Case 2 vs 1B $\equiv$ Pair 6; Case 3 vs 1B $\equiv$ Pair 7; Case 3 vs 2 $\equiv$ Pair 9.

#### Authoritative Ingestion Rules:
1. **Compare Shared Attributes Only:** Comparison evaluates only fields present in both records.
2. **Missing Fields Never Equal Values:** A missing field is never treated as matching a present field, nor as matching another missing field.
3. **Missing Fields Never Equal Proof of Distinctness:** The absence of a reference number or running balance in one statement format is never treated as proof that transactions are commercially distinct.
4. **Mandatory Human Review:** Every candidate generated across all 10 pairs is quarantined with status `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`. Zero automated cross-file deletion or merging is permitted.
5. **Epistemically Modest Unmatched Status:** If no candidate is generated across all paths, the record is stored as `NO_CANDIDATE_FOUND` (`UNIQUE_NOT_INDEPENDENTLY_VERIFIED`). The platform never claims mathematical proof of uniqueness.
6. **No Arbitrary Tolerances:** Fixed monetary tolerances (e.g. $\pm ₹1.00$) or arbitrary string edit distances are strictly prohibited from core code. Any similarity scoring thresholds must be pilot-configurable policies documented in operational guidelines.

---

## 7. Bank Reconciliation and Negative-Balance Classification Architecture

### 7.1 Multi-Stage Negative Balance Reconciliation Protocol

When a bank statement line produces a negative closing or running balance ($B_i < 0$), UrsBiz strictly quarantines the balance to prevent premature default declarations:

```mermaid
flowchart TD
    NegDetect["Negative Balance Detected on Account i<br/>(B_i < 0 at Value Date D)"] --> Quarantine["STAGE 1: QUARANTINE<br/>- Zero Liquid Cash Asset (C_i = 0)<br/>- Exclude from Unrestricted Cash Reserve<br/>- Status: INSUFFICIENT_EVIDENCE<br/>- Clock Starts: 7-Banking-Day Administrative Window"]
    
    Quarantine --> InspectEvidence{"Stage 2: Inspect Uploaded<br/>Facility Documentation"}
    
    InspectEvidence -- "Valid Sanction Letter / Facility Agreement<br/>(Sanctioned Limit >= |B_i|)" --> AuthOD["STAGE 3A: AUTHORIZED OVERDRAFT<br/>- Status: AUTHORIZED_OVERDRAFT_LIABILITY<br/>- Recognized as Short-Term Borrowing Liability (L_overdraft)<br/>- Evaluated under Solvency/DSCR Rules<br/>- Composite Scoring Eligible"]
    
    InspectEvidence -- "Documented Bank Reversal / Bounced Cheque<br/>(Debit Reversal / Insufficient Funds Notice)" --> Bounced["STAGE 3B: BOUNCED / FAILED PAYMENT<br/>- Status: BOUNCED_PAYMENT_REVERSAL<br/>- Reverse Vendor Settlement in AP Subledger<br/>- Restore Original Payable Obligation<br/>- Negative Balance Cleared via Reversal Entry"]
    
    InspectEvidence -- "Certified Bank Confirmation of Non-Credit Account<br/>OR Confirmed Overdraft Breach" --> UnauthOD["STAGE 3C: UNAUTHORIZED OVERDRAWING<br/>- Status: UNAUTHORIZED_OVERDRAWING_DEFAULT<br/>- Immediate Solvency Penalty (S_solv = 0.0)<br/>- Critical Audit Alert Emitted<br/>- BHS Capped at Distressed Ceiling"]
    
    InspectEvidence -- "No Independent Bank Evidence Received<br/>Within 7 Banking Days" --> Unresolved["STAGE 3D: UNRESOLVED QUARANTINE<br/>- Status Remains: INSUFFICIENT_EVIDENCE<br/>- Never Fabricate Default Declarations<br/>- Solvency Marked: UNASSESSED (INSUFFICIENT_DATA)<br/>- Authoritative BHS Score Blocked"]
```

### 7.2 Evidence Distinction & Standards for Negative Balances

| Negative Balance Classification | Mandatory Corroborating Evidence | Verification Agent | Ledger & Analytical Treatment |
|---|---|---|---|
| **`AUTHORIZED_OVERDRAFT_LIABILITY`** | Active Bank Sanction Letter, Facility Agreement, or bank statement header confirming `Sanctioned Limit` / `Drawing Power (DP)` $\ge |\text{Balance}|$. Evidence covers exact account number and value date. | Verified by Credit Operations or OCR Sanction Validator. | Liquid cash asset $C_i = 0.00$. Negative balance recognized as short-term borrowing liability ($L_{\text{overdraft}}$). Evaluated under normal solvency rules. |
| **`BOUNCED_PAYMENT_REVERSAL`** | Formal Bank Return Memo, Cheque Return Advice, or direct statement reversal entry referencing failed debit transaction. | Automated Contra/Reversal Engine or Operations Review. | Debit transaction reversed; vendor payable restored in AP subledger; bank balance corrected; default penalty waived. |
| **`UNAUTHORIZED_OVERDRAWING_DEFAULT`** | Independent bank documentation certifying account has no credit facility, or bank notice demanding immediate regularization of unauthorized negative balance. | Credit Committee or Risk Operations. | Recognized as unauthorized borrowing liability; Solvency score penalized to $0.0$; credit alert emitted. |
| **`INSUFFICIENT_EVIDENCE` (Quarantine)** | Temporary absence of corroborating sanction letters or bank confirmation. | System Automated Quarantine. | Liquid cash $C_i = 0.00$; recognized as provisional liability; Solvency marked `UNASSESSED`; composite BHS blocked. |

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
  - Net Account A Movement: $+₹35,00,000.00 - ₹31,50,000.00 - ₹50,000.00 = \mathbf{+₹3,00,000.00}$
  - Account A Closing Balance: $₹9,00,000.00 + ₹3,00,000.00 = \mathbf{+₹12,00,000.00}$ (Liquid Cash Asset)
- **Account B (Disbursement & Tax Account):**
  - Opening Balance: $\mathbf{+₹1,00,000.00}$
  - Internal Transfer Received from Account A (`NON_CASH_CONTRA`): $\mathbf{+₹50,000.00}$
  - External Statement Debits: Advance Income Tax ₹1,00,000 + Owner Personal Drawings ₹1,00,000 $= \mathbf{-₹2,00,000.00}$
  - Net Account B Movement: $+₹50,000.00 - ₹2,00,000.00 = \mathbf{-₹1,50,000.00}$
  - Account B Closing Balance: $₹1,00,000.00 - ₹1,50,000.00 = \mathbf{-₹50,000.00}$ (`INSUFFICIENT_EVIDENCE` quarantine)

#### Authoritative Two-Account Reconciliation Table:

| Entity / Account | Opening Balance | External Inflows (Credits) | External Outflows (Debits) | Internal Contra Transfers | Net Account Movement | Closing Balance | Accounting / Liquidity Classification |
|---|---|---|---|---|---|---|---|
| **Bank Account A** (Operating) | $+₹9,00,000.00$ | $+₹35,00,000.00$ | $-₹31,50,000.00$ | $-₹50,000.00$ (Sent to B) | $+₹3,00,000.00$ | $\mathbf{+₹12,00,000.00}$ | Unrestricted Liquid Cash Asset |
| **Bank Account B** (Disbursement/Tax) | $+₹1,00,000.00$ | $₹0.00$ | $-₹2,00,000.00$ | $+₹50,000.00$ (Rec'd from A) | $-₹1,50,000.00$ | $\mathbf{-₹50,000.00}$ | Quarantined Negative Balance (Provisional Liability) |
| **Internal Contra Netting** | — | — | — | $+₹50,000.00 - ₹50,000.00 = \mathbf{₹0.00}$ | $\mathbf{₹0.00}$ | — | Non-Cash Contra Netting (Zero Enterprise Movement) |
| **Consolidated External Movement** | — | $\mathbf{+₹35,00,000.00}$ | $\mathbf{-₹33,50,000.00}$ | — | $\mathbf{+₹1,50,000.00}$ | — | Net External Cash Movement |
| **Consolidated Enterprise Cash** | $\mathbf{+₹10,00,000.00}$ | $+₹35,00,000.00$ | $-₹33,50,000.00$ | $₹0.00$ | $\mathbf{+₹1,50,000.00}$ | $\mathbf{+₹11,50,000.00}$ | Net Bank Position ($C_{\text{unrestricted}} = ₹12\text{L}, L_{\text{overdraft}} = ₹50\text{k}$) |

#### Consolidated Enterprise Cash-Flow Reconciliation:
- Total Consolidated Opening Cash: $₹9,00,000.00 + ₹1,00,000.00 = \mathbf{₹10,00,000.00}$
- Gross External Statement Inflows: $\mathbf{+₹35,00,000.00}$
- Gross External Statement Outflows: $₹31,50,000.00 + ₹2,00,000.00 = \mathbf{-₹33,50,000.00}$
- Internal Transfers Netting: $+irregular comma placement (e.g. misplaced grouping) - irregular comma placement (e.g. misplaced grouping)$ typo eliminated; strictly $+₹50,000.00 - ₹50,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination).
- Net External Cash Movement: $+₹35,00,000.00 - ₹33,50,000.00 = \mathbf{+₹1,50,000.00}$.
- Consolidated Net Closing Cash Position: $₹10,00,000.00 + ₹1,50,000.00 = \mathbf{+₹11,50,000.00}$.
- **Unrestricted Liquid Cash Reserve ($C_{\text{unrestricted}}$):** $\max(0, ₹12,00,000.00) + \max(0, -₹50,000.00) = \mathbf{₹12,00,000.00}$.
- **Provisional Overdraft Liability ($L_{\text{overdraft}}$):** $|\min(0, -₹50,000.00)| = \mathbf{₹50,000.00}$.

### 8.2 Ten MECE Category Cash-Flow Mapping

| Category Code | Description | Cash Flow Classification (Ind AS 7 / AS-3) | Liquidity Outflow ($\text{Outflow}_{\text{mo}}$) |
|---|---|---|:---:|
| `INFLOW_CUSTOMER_COLLECTION` | Realized customer invoice payments | Operating Cash Flow (OCF Inflow) | Excluded |
| `INFLOW_OTHER_OPERATING` | Incidental operating scrap/subsidies | Operating Cash Flow (OCF Inflow) | Excluded |
| `INFLOW_FINANCING_LOAN` | Term loan / credit line disbursements | Financing Cash Flow (CFF Inflow) | Excluded |
| `OUTFLOW_TRADE_VENDOR` | Trade vendor disbursements for goods | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_OPERATING_EXPENSE` | Payroll, utility, rent, freight disbursements | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_STATUTORY_TAX` | GST, Advance Income Tax, TDS challans | Operating Cash Flow (OCF Outflow) | **Included** |
| `OUTFLOW_CAPITAL_EXPENDITURE`| Plant, machinery, IT hardware additions | Investing Cash Flow (CFI Outflow) | Excluded |
| `OUTFLOW_FINANCING_DEBT` | Contractual debt service (EMI principal/interest) | Financing Cash Flow (CFF Outflow) | Excluded (Captured in $\text{Oblig}_{90}$) |
| `OUTFLOW_PROMOTER_DRAWING` | Owner dividends, profit withdrawals | Financing Cash Flow (CFF Outflow) | Excluded |
| `NON_CASH_CONTRA` | Inter-account transfers within enterprise | Non-Cash Internal Transfer | Excluded |

### 8.3 Post-Tax OCF & Authoritative CFADS Accounting Convention

UrsBiz adopts one consistent, authoritative accounting convention across all financial modules:

#### 1. Operating Cash Flow (OCF) is Post-Tax:
$$\mathbf{\text{OCF} = \text{Operating Cash Inflows} - \text{Operating Cash Outflows}}$$
Where Operating Cash Outflows include:
- `OUTFLOW_TRADE_VENDOR` (Raw material, merchandise purchases)
- `OUTFLOW_OPERATING_EXPENSE` (Payroll, utilities, rent, operating freight)
- `OUTFLOW_STATUTORY_TAX` (GST challans, Advance Corporate Tax, TDS challans)
- Operating bank fees, processing charges, and overdraft penal interest.

Operating Cash Outflows strictly exclude: CapEx, financing loan principal, contractual debt interest, owner personal drawings, and non-cash contra transfers.

#### 2. Authoritative Cash Flow Available for Debt Service (CFADS):
Because statutory operating taxes are already deducted in deriving post-tax OCF, **statutory tax must never be deducted a second time**:
$$\boxed{\mathbf{\text{CFADS} = \text{OCF} - \text{Mandatory Maintenance CapEx}}}$$

If an external source provides an explicitly pre-tax OCF measure, the platform normalizes it by subtracting actual cash taxes paid exactly once before evaluating CFADS.

#### 3. Reconciled Reference Examples:
- **TC-10 Reconciliation:**
  Collections ₹32L + Other Inflows ₹1L - Suppliers ₹16L - OpEx ₹7.5L - Tax ₹3L $\implies \mathbf{\text{OCF} = +₹6,50,000.00}$.
  With Maintenance CapEx $= 0$, $\mathbf{\text{CFADS} = +₹6,50,000.00}$.
- **TC-18 Benchmark Reconciliation (Arithmetic Test Benchmark vs. Forward Forecast):**
  Collections ₹696.2L - Disbursements ₹607.7L - OpEx ₹180L - GST/Tax ₹25.2L $\implies \mathbf{\text{OCF} = -₹1,16,70,000.00}$.
  With Maintenance CapEx explicitly stated as $₹0$, $\mathbf{\text{CFADS} = -₹1,16,70,000.00}$.
  Contractual Debt Service Denominator: $D_{\text{annual}} = \mathbf{₹39,13,632.00}$ (Principal ₹28L + Interest ₹11.13632L).
  Exact Ratio: $\text{DSCR}_{\text{cash}} = \frac{-1,16,70,000}{39,13,632} = \mathbf{-2.9819} \approx \mathbf{-2.98} \implies S_{\text{solv}} = \mathbf{0.0 / 100}$.

  > [!IMPORTANT]
  > **TC-18 Horizon Invariant (Clarification 3):**
  > TC-18 explicitly distinguishes arithmetic test inputs from forecast evidence. Historical cash flows are **not** labeled as a forward 365-day forecast. The authoritative DSCR calculation requires CFADS and contractual principal and interest covering the identical forward 365-calendar-day horizon. Where aligned forward forecast and contractual debt service data are missing or mismatched, the ratio returns `UNASSESSED (INSUFFICIENT_PERIOD_ALIGNED_DATA)`. TC-18 serves strictly as a static closed-form arithmetic test benchmark to verify calculator formula execution.

---

## 9. Manufacturing, Trading, Retail, and Service Financial Calculations

### 9.1 The Universal Inventory Movement Invariant
All manufacturing, assembly, and trading operations strictly satisfy the Universal Inventory Movement Invariant:
$$\mathbf{I_{\text{close}} \equiv I_{\text{open}} + \text{Gross Additions} - \text{Gross Reductions} \pm \text{Adjustments}}$$

#### Detailed Universal Equation:
$$\begin{aligned}
I_{\text{close}} \equiv I_{\text{open}} &+ \text{Gross Purchases (Raw Material Inward)} \\
&- \text{Purchase Returns / Rejections to Vendors} \\
&- \text{Raw Materials Consumed in Production (RMC)} \\
&- \text{Normal Process Waste / Shrinkage} \\
&- \text{Abnormal Loss / Spoilage / Damage} \\
&- \text{Inventory Write-downs (Lower of Cost or NRV)} \\
&+ \text{Physical Stock Audit Surplus} \\
&- \text{Physical Stock Audit Shortage}
\end{aligned}$$

### 9.2 Complete RMC Derivation in Comprehensive Enterprise Example

#### Comprehensive Enterprise Worked Example (with Adjustments):
- Opening Raw Materials Inventory ($I_{\text{open}}$): **₹10,00,000.00**
- Gross Raw Material Purchases: **₹50,00,000.00**
- Inward Freight & Handling: **₹2,00,000.00**
- Purchase Returns / Rejections Outward: **₹1,00,000.00**
- Normal Process Waste / Evaporation (2%): **₹1,00,000.00**
- Abnormal Flood Damage / Spoilage: **₹50,000.00**
- Year-End NRV Write-down: **₹50,000.00**
- Physical Audit Shortage: **₹20,000.00**
- Closing Raw Materials Inventory ($I_{\text{close}}$): **₹8,80,000.00**

#### Trace Through Manufacturing Cost Tiers:
1. **Gross Materials Sourced:** $₹10,00,000 + ₹50,00,000 + ₹2,00,000 = ₹62,00,000.00$
2. **Net Materials Available:** $₹62,00,000 - ₹1,00,000\text{ (Returns)} = ₹61,00,000.00$
3. **Materials Issued to Production Floor:** $₹61,00,000 - ₹8,80,000\text{ (Closing)} = ₹52,20,000.00$
4. **Raw Materials Consumed (RMC):**
   $$\begin{aligned}
   \text{RMC} &= \text{Available} - I_{\text{close}} - \text{Normal Waste} - \text{Abnormal Loss} - \text{Write-down} - \text{Shortage} \\
   &= ₹61,00,000 - ₹8,80,000 - ₹1,00,000 - ₹50,000 - ₹50,000 - ₹20,000 \\
   &= \mathbf{₹50,00,000.00}
   \end{aligned}$$
5. **Prime Cost:** Direct Labor ₹12,00,000 + Direct Factory Costs ₹3,00,000 $\implies \text{Prime Cost} = ₹50,00,000 + ₹12,00,000 + ₹3,00,000 = \mathbf{₹65,00,000.00}$.
6. **Cost of Goods Manufactured (COGM):** Normal Overhead ₹8,00,000 + WIP Adjustment ($+₹1,00,000$) $\implies \text{COGM} = ₹65,00,000 + ₹8,00,000 + ₹1,00,000 = \mathbf{₹74,00,000.00}$.
   Where $\text{WIPAdjustment} = \text{WIP}_{\text{opening}} - \text{WIP}_{\text{closing}} = +₹1,00,000.00$.
7. **Cost of Goods Sold (COGS):** Finished Goods Adjustment ($+₹2,00,000$) $\implies \mathbf{\text{COGS} = ₹74,00,000 + ₹2,00,000 = ₹76,00,000.00}$.
   Where $\text{FGAdjustment} = \text{FG}_{\text{opening}} - \text{FG}_{\text{closing}} = +₹2,00,000.00$.

#### Accounting Treatment of Normal vs Abnormal Adjustments (Ind AS 2 / AS-2):
- **Normal Process Waste ($₹1,00,000.00$):** Normal shrinkage, evaporation, and process scrap are unavoidable technical costs of conversion. Under Ind AS 2, the cost of normal waste is **absorbed into the cost of good production** (increasing the per-unit product cost). In this derivation, deducting normal waste isolates pure physical raw material embodied in finished output (₹50,00,000.00); its cost is absorbed in good output conversion so that normal waste is never excluded from total production cost.
- **Abnormal Losses ($₹50,000.00$):** Abnormal flood damage and catastrophic wastage are non-inventoriable period charges expensed directly to P&L.
- **NRV Write-downs ($₹50,000.00$):** Valuation adjustments reflecting the lower of cost or net realizable value; not physical material consumption.
- **Physical Shortages ($₹20,000.00$):** Discrepancies identified during inventory counts; require stock-audit provenance and are expensed separately.

### 9.3 Independent TC-01B Simplified Test Dataset (Unit Test Standard)
For isolated unit testing of the RMC calculation engine without multi-tier production overhead, UrsBiz maintains standard dataset TC-01B:
- Opening Raw Materials ($I_{\text{open}}$): **₹5,00,000.00**
- Gross Purchases: **₹20,00,000.00**
- Purchase Returns Outward: **₹50,000.00**
- Normal Shrinkage: **₹25,000.00**
- Abnormal Damaged Scrap: **₹25,000.00**
- Closing Raw Materials ($I_{\text{close}}$): **₹4,00,000.00**
- **Deterministic RMC Output:**
  $$\text{RMC}_{\text{TC-01B}} = (5,00,000 + 20,00,000 - 50,000) - 4,00,000 - 25,000 - 25,000 = \mathbf{₹20,00,000.00}$$

### 9.4 Manufacturing Overhead Allocation & Abnormal Idle Capacity
- **Normal Capacity Rule (AS-2 / Ind AS 2):** Fixed production overhead is allocated to inventory based on normal operating capacity.
- **Idle Capacity Expensing:** Overhead costs resulting from unutilized or idle factory capacity are **expensed immediately to P&L** as period costs and are excluded from inventoriable COGS.

### 9.5 Sub-Paisa Precision, Ledger Integer Storage, and Statutory GST Rounding Standards
1. **Internal Commercial Invoice Calculation Precision:** Unit prices support up to 6 decimal places of a rupee; intermediate multiplication is evaluated in exact arbitrary-precision arithmetic (`Decimal` with precision $\ge 28$, or SQL `numeric(20, 6)`). Line extension amounts are rounded to integer paise using `ROUND_HALF_UP` as an internal accounting standard (not prescribed by the CGST Act).
2. **Application Ledger Storage Precision:** All subledger balances are stored strictly as 64-bit signed integers (`bigint`) representing **integer paise** (1 INR = 100 paise).
3. **Statutory Rounding under Section 170 of the CGST Act, 2017:** Section 170 applies to **aggregate statutory tax amounts payable or refundable under the Act**, rounding to the nearest whole rupee (fraction $\ge 50$ paise rounded up to ₹1.00; $< 50$ paise ignored). It does not govern line-item sub-calculations or internal paise ledgers.

---

## 10. Financial Ratios and Working-Capital Calculations

### 10.1 Working Capital Core Metrics
- **Days Sales Outstanding (DSO):** $\text{DSO} = \frac{\overline{\text{AR}}_{\text{gross}}}{\text{CreditSales}_{\text{gross}}} \times 365.0$
- **Days Inventory Outstanding (DIO):** $\text{DIO} = \frac{\overline{\text{Inventory}}}{\text{COGS}} \times 365.0$
- **Days Payable Outstanding (DPO):** $\text{DPO} = \frac{\overline{\text{AP}}_{\text{trade}}}{\text{Purchases}_{\text{credit}}} \times 365.0$
- **Cash Conversion Cycle (CCC):** $\text{CCC} = \text{DSO} + \text{DIO} - \text{DPO}$

### 10.2 Authoritative Sector-Specific Working Capital Formulas
UrsBiz evaluates working capital across four distinct business models using approved weights:
1. **Manufacturing:** $S_{\text{wc}} = 0.45(S_{\text{dso}}) + 0.35(S_{\text{dio}}) + 0.20(S_{\text{dpo}})$
2. **Wholesale / Trading (Restored Approved Weights):**
   $$\mathbf{S_{\text{wc, wholesale}} = 0.50(S_{\text{dso}}) + 0.30(S_{\text{dio}}) + 0.20(S_{\text{dpo}})}$$
3. **Retail (B2C Cash Sales):** $\text{DSO} \equiv 0.0\text{d} \implies S_{\text{wc}} = 0.65(S_{\text{dio}}) + 0.35(S_{\text{dpo}})$
4. **Services / Software:** $\text{DIO} \equiv \text{N/A} \implies S_{\text{wc}} = 0.70(S_{\text{dso}}) + 0.30(S_{\text{dpo}})$

> [!CAUTION]
> **DPO Scoring Gating Invariant:**
> Because standalone $S_{\text{dpo}}$ is currently pending formal Credit Risk Committee approval (Section 12.2.3), **authoritative composite $S_{\text{wc}}$ cannot be computed**. All four sector formulas are gated: affected enterprises are marked `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`, and composite BHS scoring is halted until DPO calibration is ratified.

### 10.3 Interest Coverage Ratio (ICR) Diagnostic Metric
UrsBiz defines the Interest Coverage Ratio (ICR) as a separate financial diagnostic:
$$\mathbf{\text{ICR} = \frac{\text{EBIT}}{\text{InterestExpense}}}$$
- **EBIT:** Earnings Before Interest and Taxes for the defined accounting period.
- **Interest Expense:** Accrued financing interest expense for the identical period (excluding debt principal).
- **Scope & Independence Invariant:** **ICR is strictly an accounting diagnostic metric; it does NOT affect $S_{\text{solv}}$, BHS-6, or BHS-4 scoring weights.**
- **Evaluation Rules:**
  - $\text{Interest Expense} > 0 \implies$ Calculate ICR.
  - $\text{Interest Expense} = 0$ with verified zero debt $\implies$ Status `NOT_APPLICABLE`.
  - Missing EBIT or interest data $\implies$ Status `UNASSESSED`.
  - Negative EBIT $\implies$ Preserve negative ICR ratio without flooring.

---

## 11. Revenue Stability: Algorithmic Specification, Pipeline Order, and Precedence

### 11.1 7-Stage Linear Revenue Validation and Scoring Pipeline
1. **Stage 1 — Raw Source Documents Ingestion & Storage:** Ingest raw invoice JSON, PDF extracts, and GST returns with SHA-256 hashes.
2. **Stage 2 — Level 1 Source Validation:** Check the full 11-condition integrity suite.
3. **Stage 3 — Validated Document Filtering:** Segregate valid documents; quarantine failures.
4. **Stage 4 — Monthly Revenue Aggregation:** Aggregate validated invoices into monthly net revenue ($R_{\text{month}, m}$) in integer paise.
5. **Stage 5 — 12-Month Coverage Validation:** Verify 12 continuous calendar months ($M = 12$).
6. **Stage 6 — Revenue Status Precedence Evaluation:** Evaluate the 7-step decision tree.
7. **Stage 7 — Trailing 12-Month CMGR / CV Scoring:** Compute sample volatility and composite $S_{\text{rev}}$.

### 11.2 Authoritative Level 1 Validation Suite (Full 11-Condition Specification)
A source document triggers `LEVEL_1_SOURCE_VALIDATION_FAILURE` and is quarantined upon meeting any of the following eleven conditions:
1. **Missing or Invalid Currency Metadata:** Currency is absent, unsupported, or differs from enterprise functional currency (INR).
2. **Unsupported Document Type:** Document does not classify into recognized financial schemas (Tax Invoice, Bill of Supply, Credit Note, Debit Note).
3. **Invalid Document Sub-Classification:** Missing mandatory classification tags required for ledger posting.
4. **Unclassified Negative Invoice Amounts:** Gross line items or total amounts are negative without explicit Credit Note or Debit Note classification.
5. **Unclassified Negative Adjustments:** Arbitrary debit deductions that lack audited debit note references.
6. **Corrupted or Unparseable Line Items:** JSON syntax errors, missing mandatory fields (quantity, unit rate, line total), or binary truncation.
7. **Invalid Sign Conventions:** Document type sign violates standard conventions (e.g. positive tax invoice entered as credit adjustment).
8. **Tax Arithmetic Mismatch:** Invoiced tax differs from taxable subtotal $\times$ GST rate by $> 1\text{ paisa}$ (beyond allowed rounding).
9. **Invalid GSTIN Structure:** Customer or vendor GSTIN violates statutory 15-character alphanumeric syntax or checksum.
10. **IRN Cryptographic Verification Failure:** B2B e-invoice IRN signature cannot be cryptographically verified against the NIC public key.
11. **Inactive Entity Status:** Master verification confirms entity was cancelled, suspended, or inactive on invoice date.

#### Document vs. Dataset Quarantine Behavior:
- Legitimate commercial adjustments (valid Credit Notes, Debit Notes, and reversals) with correct classification and sign conventions **remain accepted**.
- Legitimate negative monthly net revenue (returns exceeding billings) does not trigger source-integrity failure.
- A single corrupted document is quarantined without permanently invalidating the business; once replaced or formally reconciled, revenue processing resumes.

### 11.3 Restored Approved Sample CV & Mathematical Revenue Scoring Formula
For an active enterprise with verified 12-month net revenue series $[R_1, R_2, \dots, R_{12}]$ where $R_k$ is the first positive month ($k \le 10$) and $R_{12} > 0$:
$$\mathbf{\text{CMGR}_{\%} = \left( \left(\frac{R_{12}}{R_k}\right)^{\frac{1}{12 - k}} - 1 \right) \times 100}$$

#### Restored Approved Volatility & Scoring Formula:
$$\bar{R} = \frac{1}{M} \sum_{m=1}^{M} R_m, \quad s = \sqrt{\frac{1}{M - 1} \sum_{m=1}^{M} (R_m - \bar{R})^2}, \quad CV = \frac{s}{\bar{R}} \quad (\bar{R} > 0)$$
For authoritative 12-month series ($M = 12$), the degrees of freedom denominator is strictly $M - 1 = 12 - 1 = 11$:
$$s = \sqrt{\frac{1}{11} \sum_{m=1}^{12} (R_m - \bar{R})^2}$$
$$\boxed{\mathbf{S_{\text{rev}} = \max\left(0.0, \min\left(100.0, 70.0 + (2.0 \times \text{CMGR}_{\%}) - (30.0 \times CV)\right)\right)}}$$

### 11.4 Deterministic 7-Step Revenue Status Precedence Decision Tree
Operates within Stage 6 of the revenue pipeline:
1. `LEVEL_1_SOURCE_VALIDATION_FAILURE` $\implies$ Blocked (`UNASSESSED`)
2. `INSUFFICIENT_COVERAGE_HALT` ($M < 12$) $\implies$ Blocked (`UNASSESSED`)
3. `ASSESSED_DORMANT` (All 12 months $R_m = 0$) $\implies S_{\text{rev}} = 0.0$
4. `ASSESSED_CHRONIC_DEFICIT` (All 12 months $R_m < 0$) $\implies S_{\text{rev}} = 0.0$
5. `ASSESSED_NET_NONPOSITIVE` (Mixed months, $\bar{R} \le 0$) $\implies S_{\text{rev}} = 0.0$
6. `UNASSESSED (INSUFFICIENT_HISTORY)` ($k=M$, $<3$ positive months, or $R_M \le 0$) $\implies$ Blocked (`UNASSESSED`)
7. `ASSESSED_ACTIVE` (Active criteria met) $\implies S_{\text{rev}}$ calculated via restored formula.

### 11.5 T13W High-Frequency Provisional Series
$$\text{CWGR}_{\%} = \left( \left(\frac{W_{13}}{W_1}\right)^{\frac{1}{12}} - 1 \right) \times 100, \quad S_{\text{rev, provisional}} = \max\left(0.0, \min\left(100.0, 70.0 + (0.46 \times \text{CWGR}_{\%}) - (12.0 \times CV_{\text{weekly}})\right)\right)$$
Explicitly badged `[PROVISIONAL_WEEKLY_CALIBRATION]` and does not override T12M.

---

## 12. Business Health Score (BHS) Component Mathematics and Framework

### 12.1 Six Pillars and Authoritative Weights

#### Comprehensive Six-Dimension Index (BHS-6 Weights):
$$\mathbf{\text{BHS-6} = (0.25 \times S_{\text{prof}}) + (0.20 \times S_{\text{liq}}) + (0.20 \times S_{\text{wc}}) + (0.15 \times S_{\text{rev}}) + (0.10 \times S_{\text{solv}}) + (0.10 \times S_{\text{cust}})}$$

#### Core Four-Pillar Operational Diagnostic Index (BHS-4 Weights):
$$\mathbf{\text{BHS-4} = (0.30 \times S_{\text{prof}}) + (0.30 \times S_{\text{liq}}) + (0.25 \times S_{\text{wc}}) + (0.15 \times S_{\text{rev}})}$$

### 12.2 Complete Mathematical Specifications for All BHS Components

#### 12.2.1 Profitability Pillar Score ($S_{\text{prof}}$)
$$\text{OPM} = \frac{\text{EBIT}}{\text{Net Revenue}} \quad (\text{Net Revenue excludes GST})$$
$$S_{\text{prof}} = \begin{cases}
100.0, & \text{if } \text{OPM} \ge 25.0\% \\
90.0 + \left(\frac{\text{OPM} - 0.18}{0.07}\right) \times 10.0, & \text{if } 18.0\% \le \text{OPM} < 25.0\% \\
70.0 + \left(\frac{\text{OPM} - 0.10}{0.08}\right) \times 20.0, & \text{if } 10.0\% \le \text{OPM} < 18.0\% \\
40.0 + \left(\frac{\text{OPM} - 0.04}{0.06}\right) \times 30.0, & \text{if } 4.0\% \le \text{OPM} < 10.0\% \\
\left(\frac{\text{OPM}}{0.04}\right) \times 40.0, & \text{if } 0.0\% \le \text{OPM} < 4.0\% \\
\max\left(0.0, 40.0 \times \left(\frac{\text{OPM} + 0.15}{0.15}\right)\right), & \text{if } -15.0\% \le \text{OPM} < 0.0\% \\
0.0, & \text{if } \text{OPM} < -15.0\%
\end{cases}$$

#### 12.2.2 Liquidity Pillar Score ($S_{\text{liq}}$)
$$S_{\text{liq}} = \left[ 0.60 \times S_{\text{buffer}}(B_{\text{mo}}) + 0.40 \times S_{\text{cov}}(\text{Cov}_{90}) \right] \times \lambda_{\text{fresh}}$$

##### A. Unrestricted Cash Buffer Score ($S_{\text{buffer}}$) & Single-Tax Outflow Invariant:
$$\mathbf{\text{Outflow}_{\text{mo}} = \frac{\text{TradeVendorOutflows} + \text{DirectOperatingOutflows} + \text{StatutoryTaxOutflows}}{N_{\text{days}} / 30.0}}$$
Where:
- `StatutoryTaxOutflows` (`OUTFLOW_STATUTORY_TAX`) encompasses all cash tax payments (GST challans, Advance Corporate Tax, and TDS payments).
- GST challans are **never added a second time** as an independent term.
- Debt service payments are excluded from operating liquidity outflows (evaluated in $\text{Cov}_{90}$).
$$B_{\text{mo}} = \frac{C_{\text{unrestricted}}}{\text{Outflow}_{\text{mo}}}$$
$$S_{\text{buffer}} = \begin{cases}
100.0, & \text{if } B_{\text{mo}} \ge 3.0\text{ months} \\
70.0 + \left(\frac{B_{\text{mo}} - 1.0}{2.0}\right) \times 30.0, & \text{if } 1.0 \le B_{\text{mo}} < 3.0\text{ months} \\
40.0 + \left(\frac{B_{\text{mo}} - 0.5}{0.5}\right) \times 30.0, & \text{if } 0.5 \le B_{\text{mo}} < 1.0\text{ months} \\
\left(\frac{B_{\text{mo}}}{0.5}\right) \times 40.0, & \text{if } 0.0 \le B_{\text{mo}} < 0.5\text{ months} \\
0.0, & \text{if } B_{\text{mo}} \le 0.0\text{ or } C_{\text{unrestricted}} \le 0
\end{cases}$$

##### B. 90-Day Contractual Debt Coverage Score ($S_{\text{cov}}$):
$$\text{Cov}_{90} = \frac{C_{\text{unrestricted}}}{\text{Oblig}_{90}} \quad (\text{Oblig}_{90} = D_{\text{st}, 90} + T_{\text{due}})$$
$$S_{\text{cov}} = \begin{cases}
100.0, & \text{if Enterprise has Verified Zero Debt } (\text{Oblig}_{90} = 0) \\
100.0, & \text{if } \text{Cov}_{90} \ge 2.0 \\
50.0 + (\text{Cov}_{90} - 1.0) \times 50.0, & \text{if } 1.0 \le \text{Cov}_{90} < 2.0 \\
\text{Cov}_{90} \times 50.0, & \text{if } 0.0 \le \text{Cov}_{90} < 1.0 \\
0.0, & \text{if } C_{\text{unrestricted}} \le 0
\end{cases}$$

##### C. Calendar-Day Freshness Multiplier ($\lambda_{\text{fresh}}$):
Evaluated strictly using the approved 7/30/45-day piecewise schedule defined in Section 5.1.

#### 12.2.3 Working Capital Component Scores ($S_{\text{dso}}, S_{\text{dio}}, S_{\text{dpo}}$)
- $S_{\text{dso}}$: Evaluated over $\text{DSO} \le 30\text{d} \implies 100$; $>90\text{d} \implies 20 \to 0$ at $120\text{d}$.
- $S_{\text{dio}}$: Evaluated over $\text{DIO} \le 15\text{d} \implies 100$; $>90\text{d} \implies 20 \to 0$ at $150\text{d}$.

##### C. Days Payable Outstanding Score ($S_{\text{dpo}}$) — Formal Gating & Diagnostic Separation:
1. **Authoritative Status:** **`SCORING_FUNCTION_PENDING_APPROVAL`**.
2. **Diagnostic vs. Composite Gating Separation:**
   - Individual operational diagnostics ($S_{\text{prof}}, S_{\text{liq}}, S_{\text{dso}}, S_{\text{dio}}, S_{\text{rev}}$) **may be displayed** in UI monitoring views where valid underlying data exists.
   - However, the **authoritative composite BHS-4 score remains strictly BLOCKED** (`BHS_SCORING_BLOCKED_PENDING_DPO_APPROVAL`) until standalone DPO calibration is ratified.
   - BHS-6 remains strictly **UNASSESSED** for debt-free enterprises under the approved zero-renormalization invariant.
3. **Prohibition of Benchmark Substitution:** Production systems must never substitute hardcoded benchmark values (80, 90, 100) into calculations.
4. **Provisional Curve (`PROVISIONAL — NOT APPROVED`):**
   $$S_{\text{dpo, prov}} = \begin{cases}
   60 + (\text{DPO}/30) \times 30, & 0 \le \text{DPO} \le 30\text{d} \\
   90 + ((\text{DPO}-30)/15) \times 10, & 30 < \text{DPO} \le 45\text{d} \\
   100 - ((\text{DPO}-45)/15) \times 15, & 45 < \text{DPO} \le 60\text{d} \\
   85 - ((\text{DPO}-60)/30) \times 35, & 60 < \text{DPO} \le 90\text{d} \\
   \max(0, 50 - ((\text{DPO}-90)/30) \times 50), & \text{DPO} > 90\text{d}
   \end{cases}$$

#### 12.2.4 Solvency Pillar Score ($S_{\text{solv}}$) & Forward 365-Day DSCR Invariant

##### A. Debt-Free Solvency Scoring Policy:
- When an enterprise is verified debt-free under Tier A or Tier B, its debt-service obligation is zero.
- The platform assigns:
  $$\mathbf{\text{Debt-Service Status} = NOT\_APPLICABLE\_DEBT\_FREE}$$
- **Zero Debt is Not Automatic Proof of Solvency:** The platform **does not assign $S_{\text{solv}} = 100.0$** merely because contractual debt service is zero.
- **Negative Cash Generation Disclosure:** If CFADS is negative, the enterprise is burning cash. The cash deficit must be exposed clearly in liquidity and cash-flow reporting, rather than masked under a perfect solvency score.
- **BHS-6 Gating for Debt-Free Businesses:** Because BHS-6 contains a mandatory 10% solvency pillar and silent weight renormalization is strictly prohibited, debt-free enterprises are marked **`UNASSESSED`** under BHS-6. Such enterprises are evaluated under the 4-pillar operational diagnostic index (BHS-4).

##### B. Forward 365-Calendar-Day DSCR Alignment Invariant:
$$\mathbf{\text{DSCR}_{\text{cash}} = \frac{\text{CFADS}_{365}}{\text{Principal}_{365} + \text{Interest}_{365}}}$$
- **Strict Common-Period Invariant:** $\text{CFADS}_{365}$ and contractual debt service must cover the **identical forward 365-calendar-day horizon**.
- **Historical vs. Forward Separation:** Historical trailing 12-month cash flows must **never be silently compared** against forward contractual debt obligations without an explicit, approved cash-flow forecasting methodology.
- **Period Mismatch Gating:** If the forward forecast basis or contractual debt schedule is missing, or covers mismatched assessment windows, the system strictly returns:
  $$\mathbf{S_{\text{solv}} = UNASSESSED (INSUFFICIENT\_PERIOD\_ALIGNED\_DATA)}$$

##### C. Solvency Transfer Function (for Enterprises with Verified Debt):
$$S_{\text{solv}} = \begin{cases}
100.0, & \text{if } \text{DSCR}_{\text{cash}} \ge 2.0 \\
80.0 + \left(\frac{\text{DSCR}_{\text{cash}} - 1.5}{0.5}\right) \times 20.0, & \text{if } 1.5 \le \text{DSCR}_{\text{cash}} < 2.0 \\
50.0 + \left(\frac{\text{DSCR}_{\text{cash}} - 1.2}{0.3}\right) \times 30.0, & \text{if } 1.2 \le \text{DSCR}_{\text{cash}} < 1.5 \\
20.0 + \left(\frac{\text{DSCR}_{\text{cash}} - 1.0}{0.2}\right) \times 30.0, & \text{if } 1.0 \le \text{DSCR}_{\text{cash}} < 1.2 \\
\max\left(0.0, \text{DSCR}_{\text{cash}} \times 20.0\right), & \text{if } 0.0 \le \text{DSCR}_{\text{cash}} < 1.0 \\
0.0, & \text{if } \text{DSCR}_{\text{cash}} < 0.0 \text{ (Negative CFADS)}
\end{cases}$$

#### 12.2.5 Customer Concentration & Counterparty Risk Score ($S_{\text{cust}}$)
$$S_{\text{cust}} = (0.60 \times S_{\text{c1}}) + (0.40 \times S_{\text{hhi}})$$

### 12.3 Absolute Prohibition on Silent Weight Renormalization
When any scoring pillar is unavailable ($S_{\text{dpo}}$ pending approval, revenue coverage gap, debt-free solvency non-applicable), the platform **must never silently renormalize** remaining weights. Missing components result strictly in `UNASSESSED` or `PROVISIONAL` composite statuses.

---

## 13. Five-Tier Debt Verification and Solvency Eligibility Framework

### 13.1 Five-Tier Debt Verification Architecture

UrsBiz categorizes enterprise debt evidence into five strict operational tiers:

```mermaid
flowchart TD
    DebtCheck["Debt Assessment Engine"] --> AssessTier{"Evaluate Available Corroboration"}
    
    AssessTier -- "MCA-21 Search Clear (Corporate) + 365d Bank Statements Clear + Owner Affidavit" --> TierA["TIER A: Independently Corroborated No Debt Within Declared Scope<br/>- Debt Status: NOT_APPLICABLE_DEBT_FREE<br/>- Eligible for BHS-4 (Subject to DPO Gate)<br/>- BHS-6 Marked UNASSESSED (No Weight Renormalization)"]
    
    AssessTier -- "365d Bank Clear + Owner Affidavit<br/>(External Bureau / MCA-21 Pending)" --> TierB["TIER B: Bank-Observed Zero Debt Finding<br/>- Mandatory Badge: [BHS-4: Bureau Search Pending / Uncorroborated No-Debt Finding]<br/>- Debt Status: NOT_APPLICABLE_DEBT_FREE<br/>- BHS-6 Marked UNASSESSED"]
    
    AssessTier -- "Owner Self-Declaration Only<br/>(No 365d Bank Statements or Bureau)" --> TierC["TIER C: Owner-Declared Zero Debt<br/>- Uncorroborated Self-Reporting<br/>- Solvency Marked: UNASSESSED<br/>- BHS-4 & BHS-6 GATED AND HALTED"]
    
    AssessTier -- "Missing Statement Periods / Unverified Accounts" --> TierD["TIER D: Missing / Incomplete Debt Data<br/>- Evidentiary Coverage Gap<br/>- Solvency Marked: UNASSESSED<br/>- BHS-4 & BHS-6 GATED AND HALTED"]
    
    AssessTier -- "Verified Active Debt Liabilities<br/>(Term Loans, Overdraft Facilities, Sanction Letters)" --> TierE["TIER E: Verified Outstanding Debt<br/>- Evaluated under Comprehensive BHS-6 (Subject to DPO Gate)<br/>- Strictly Ineligible for BHS-4<br/>- Full Contractual DSCR Scored via S_solv"]
```

### 13.2 Evidentiary Limitations & Scope Qualifications of Supporting Records
1. **Tier A Scope Qualification (`INDEPENDENTLY_CORROBORATED_NO_DEBT_WITHIN_DECLARED_EVIDENCE_SCOPE`):**
   - Tier A represents corroborated evidence **within declared evidentiary boundaries**, not an absolute guarantee that no debt exists anywhere.
2. **Ministry of Corporate Affairs (MCA-21) Registry:**
   - MCA-21 registers charges exclusively for incorporated companies (Pvt Ltd, Ltd); it does **not** cover sole proprietorships or partnership firms.
   - It captures only registered secured hypothecations; it omits clean overdrafts, unsecured NBFC loans, director borrowings, and bill discounting lines.
3. **365-Day Bank Statements:**
   - Statements from uploaded accounts prove only that debt service was not debited from those specific accounts. They cannot detect borrowings serviced through undisclosed accounts.
4. **Owner Declarations:**
   - Self-declarations are inherently uncorroborated self-reporting and carry zero evidentiary standing without banking or statutory corroboration.

---

## 14. Cryptographic Audit, Provenance, and Security Boundaries

Wave 2 preserves all Wave 1 cryptographic guarantees while explicitly bounding infrastructure maturity:

### 14.1 Immutable Sequential SHA-256 Hash Chain
Audit logs form an immutable sequential hash chain:
$$H_n = \text{SHA-256}(H_{n-1} \mathbin{\Vert} \text{Payload}_n)$$
- **Not a Merkle Tree:** The subledger is strictly **not a Merkle tree**; it provides linear sequential tamper-evidence rather than logarithmic tree inclusion proofs.

### 14.2 Wave 1 Asymmetric Signing Status & KMS Provider Abstraction
- **Implemented in Wave 1:** Ed25519 signing structures, `KmsKeyProvider` interface, `asymmetric_keys` database table, isolated private-key boundary, and `ursbiz_kms_worker` `SECURITY DEFINER` execution.
- **Not Verified as Live Production Infrastructure:** Live GCP KMS keyring provisioning, live HTTP/gRPC round-trip signing, Cloud HSM (FIPS 140-2 Level 3) deployment, and production key rotation policies remain forward deployment tasks.

---

## 15. Complete Test Inventory and Evidence Classification

The test suite is strictly stratified into four distinct categories. **No unexecuted test is claimed as passed.**

### 15.1 Category 1: Mathematical Recalculations (Deterministic Verification)

| Test ID | Metric / Function | Input Data & Preconditions | Expected Assertion | Recalculated Output | Authoritative Status |
|---|---|---|---|---|:---:|
| **TC-01** | Manufacturing Cost Flow & RMC | Sourced ₹62L, Returns ₹1L, Floor ₹52.2L, Waste ₹1L, Loss ₹50k, NRV ₹50k, Shortage ₹20k, Closing ₹8.8L | $\text{RMC} = \mathbf{₹50,00,000.00}$; Prime Cost $= \mathbf{₹65,00,000.00}$; $\text{COGM} = \mathbf{₹74,00,000.00}$; $\text{COGS} = \mathbf{₹76,00,000.00}$ | $\text{RMC} = \mathbf{₹50,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-01B**| Isolated Unit RMC Calculation | Standard dataset: $I_{\text{open}} = ₹5\text{L}$, Purchases ₹20L, Returns ₹50k, Shrinkage ₹25k, Damage ₹25k, $I_{\text{close}} = ₹4\text{L}$ | $\text{RMC} = \mathbf{₹20,00,000.00}$ in integer paise ($200,000,000\text{ paise}$) | $\mathbf{₹20,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-02** | Sub-Paisa Line Extension & Rounding | 100,000 units scrap @ ₹0.0001 per unit (intermediate: $100,000 \times 0.0001 = ₹10.00$) | Line extension $= \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$ via internal commercial `ROUND_HALF_UP` (CGST Sec 170 whole-rupee rule documented separately) | $\mathbf{₹10.00}$ ($1,000\text{ paise}$) | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03** | Working Capital CCC Score (Historical) | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ (Legacy v2.4 formula) | $\text{CCC} = \mathbf{44.52\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $\mathbf{44.52\text{d}} \implies S_{\text{wc}} = \mathbf{96.5}$ | `HISTORICAL_REGRESSION_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03B**| Manufacturing Working Capital (Decoupled) | $S_{\text{dso}} = 85.0, S_{\text{dio}} = 90.0$, $S_{\text{dpo}}$ pending approval | Authoritative score blocked; requires approved $S_{\text{dpo}}$ | `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-06** | Decoupled Retail Working Capital | Cash retail: $S_{\text{dio}} = 87.2$, $S_{\text{dpo}}$ pending approval | Authoritative score blocked; requires approved $S_{\text{dpo}}$ | `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-10** | MECE OCF & CFADS Reconciliation | Collections ₹32L, Other ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L; Maintenance CapEx $= 0$ | $\text{OCF} = \mathbf{+₹6,50,000.00}$; $\text{CFADS} = \text{OCF} - 0 = \mathbf{+₹6,50,000.00}$ (Taxes not deducted twice) | $\mathbf{+₹6,50,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000.00$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; Monthly $= \mathbf{₹9,59,178.08}$ | $\mathbf{₹9,59,178.08}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Contractual EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Runway} = \mathbf{0.0\text{d}}$ | $\mathbf{0.0\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Contractual EMI ₹2.01L | $\text{Cov}_{90} = \frac{45\text{L}}{2.01\text{L}} = \mathbf{22.39} \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $\mathbf{22.39} \implies S_{\text{cov}} = \mathbf{100.0}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-15** | Case 4 Precision DSO | Avg Gross AR ₹61.95L, Gross Credit Sales ₹2.832 Cr | $\text{DSO} = \frac{61.95}{283.20} \times 365 = \mathbf{79.84375\text{d}} \approx \mathbf{79.84\text{d}}$ | $\mathbf{79.84\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-16** | GST-Exclusive Net Revenue | Invoiced ₹1,18,000 (Subtotal ₹100k + 18% GST ₹18k) | Net Revenue $= \mathbf{₹1,00,000.00}$; Tax Liability $= ₹18,000$ | $\mathbf{₹1,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-17** | Ineligible ITC Capitalized | Executive sedan (Sec 17(5)(a)): ₹100k + ₹18k GST | ITC blocked; Asset capitalized at $\mathbf{₹1,18,000.00}$ | $\mathbf{₹1,18,000.00}$ ($11,800,000\text{ paise}$) | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-18** | Case 2 CFADS & DSCR Benchmark | Collections ₹696.2L, Disb ₹607.7L, OpEx ₹180L, GST ₹25.2L; Maintenance CapEx $= 0 \implies \text{CFADS} = -₹1,16,70,000.00$; Denominator $D_{\text{annual}} = \mathbf{₹39,13,632.00}$ | Closed-form arithmetic benchmark: $\text{DSCR}_{\text{cash}} = \frac{-1,16,70,000}{39,13,632} = \mathbf{-2.9819} \implies S_{\text{solv}} = \mathbf{0.0 / 100}$ | $\mathbf{-2.98} \implies S_{\text{solv}} = 0.0$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-23** | Forex Realized Gain | Invoice \$10,000 @ ₹84.00; Payment realized @ ₹84.50 | Realized gain $= \mathbf{+₹5,000.00}$ credited to forex ledger | $\mathbf{+₹5,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |

### 15.2 Category 2: Design-Level Acceptance Criteria (Architectural Invariants)

| Test ID | Focus Area | Precondition | Expected Design Invariant | Authoritative Status |
|---|---|---|---|:---:|
| **TC-04** | Missing Credit Purchases | Inventory held; AP bills missing | Working Capital marked $\mathbf{INSUFFICIENT\_DATA}$; composite halted | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-05** | Service Working Capital (Historical) | Software firm ($\text{DIO} = \text{N/A}$); legacy v2.4 formula | Evaluated via $\text{OCC} = \text{DSO} - \text{DPO}$; $S_{\text{wc}} = 0.6 S_{\text{dso}} + 0.4 S_{\text{occ}}$ | `HISTORICAL_REGRESSION_SPEC — PENDING_IMPLEMENTATION` |
| **TC-05B**| Service Working Capital (Decoupled) | Software firm ($\text{DIO} = \text{N/A}$); $S_{\text{dpo}}$ pending approval | Authoritative score blocked; requires approved $S_{\text{dpo}}$ | `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-07** | BHS-4 Fixed Weights | Verified debt-free MSME | Weights enforced: $\mathbf{30\%, 30\%, 25\%, 15\%}$; no renormalization | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-08** | Retail Profile Badge | B2C walk-in retail store | System emits badge `[BHS-4 (Retail Cash Profile)]` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-09** | Unauthorized Negative Balance | Bank confirms no overdraft facility | Recognized as unauthorized liability; Solvency $= 0.0$; alert emitted | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-14** | Zero Operating Inflows | Dormant enterprise | Daily Burn calculated from expenses; Runway $= 0\text{d}$ if cash $\le 0$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-19** | Contra Elimination | Inter-account transfer ₹50k between A and B | Net enterprise cash flow effect $\equiv \mathbf{₹0.00}$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-20** | Negative Balance Quarantine | Account B negative ₹50k without evidence | Quarantined in `INSUFFICIENT_EVIDENCE`; liquid cash asset $= ₹0$ | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-21** | Incomplete Bank Coverage | 90-day gap between bank statements | System emits `STATEMENT_COVERAGE_GAP_UNVERIFIED`; scoring halted | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-22** | Pre-Opening Ledger Postings | Invoice dated prior to tenant start | System blocks posting with `PRE_OPENING_DATE_VIOLATION` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-24** | Subledger Balance Invariant | Line-item sum vs account closing | Imbalance raises `SUBLEDGER_INTEGRITY_VIOLATION` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-25** | Uncorroborated No Debt | Clean bank statements; bureau pending | Tier B assigned: `[BHS-4: Bureau Search Pending / Uncorroborated No-Debt Finding]` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-26** | Canonical Scores API | Client queries `/api/v1/business/scores` | Response conforms to `BusinessScoresResponse` schema | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-33** | 256-Bit Pairing Cryptography | Wave 1 audit signature verification | Asymmetric signature verification passes | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-34** | GSTR-3B vs GSTR-1 Reconciliation | GSTR-3B ₹1.00 Cr, GSTR-1 ₹1.15 Cr | Precedence assigns GSTR-3B ₹1.00 Cr; variance flagged | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-35** | 7-Stage Linear Revenue Pipeline | Document ingestion through T12M scoring | 7-stage sequence enforced; Level 1 failures quarantined | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-36** | Cross-Format Matching (Case 1 vs Case 3) | Case 1 (Ref + Bal) vs Case 3 (Neither) | Core foundation + narration evaluated; candidate flagged under Path 4 with `MATCHING_EVIDENCE_INSUFFICIENT` if narration sparse; human review enforced | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-37** | Cross-Format Matching (Case 1B vs Case 2) | Case 1B (Ref only) vs Case 2 (Bal only) | Disjoint features handled cleanly; core foundation + narration evaluated; candidate flagged under Path 4 with `MATCHING_EVIDENCE_INSUFFICIENT` if narration sparse; human review enforced | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-38** | Liquidity Outflow Single-Tax Invariant | Operating payments include GST challans + Advance Tax | Taxes summed once into `StatutoryTaxOutflows`; GST not added twice | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-39** | Forward 365-Day DSCR Period Alignment | Forward CFADS missing or mismatched with debt schedule | System returns `UNASSESSED (INSUFFICIENT_PERIOD_ALIGNED_DATA)` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-40** | ICR Diagnostic Metric Computation | EBIT ₹25L, Accrued Interest ₹5L | $\text{ICR} = 5.0$; excluded from $S_{\text{solv}}$ and BHS weights | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-41** | Full 11-Condition Level 1 Validation | Unclassified negative amount, corrupt line item, invalid GSTIN | System traps violation and emits `LEVEL_1_SOURCE_VALIDATION_FAILURE` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-01** | Framing Delimiters & Type Codes | Text field serializes | Framing matches `tag:type:len:val|`; type codes `T,I,D,E,N` enforced | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-02** | Binary UTF-8 Byte Lengths | Multilingual strings tested | ASCII "Salary" (6B), Kannada "ಬೆಂಗಳೂರು" (24B), Hindi "वेतन भुगतान" (31B), Mixed (48B), NFC vs NFD, Empty (0B), Null (0B), Literal "__NULL__" (8B) | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-03** | Reference-Preserving `NORM_V2` | Narration with UTR and sensitive account | UTR preserved in structured field; account masked to `[ACCT_NUM]`; reference evidence available for matching | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-04** | Freshness Calendar-Day Boundaries | $T_{\text{cov\_days}}$ evaluated at 0d, 7d, 8d, 30d, 31d, 45d, 46d, future | Evaluates strictly to 1.0000, 1.0000, 0.9913, 0.8000, 0.7800, 0.5000, `STALE_INSUFFICIENT_DATA`, and `INVALID_FUTURE_DATE` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |

### 15.3 Category 3: Historical Wave 1 Test Execution Claims (Repository Reports)

| Test ID | Metric / Function | Source Wave 1 Evidence File | Historical Outcome Reported | Authoritative Status in Wave 2 |
|---|---|---|---|:---:|
| **TC-HIST-01** | Sequential SHA-256 Chaining | `wave1_final_acceptance_verification_report.md` | Sequential integrity verified across 10,000 subledger rows | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.4` |
| **TC-HIST-02** | Migration Downgrade Guard | `wave1_1_3_2_ar_metadata_downgrade_report.md` | Stored procedure blocked backward migration when data occupied | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.4` |
| **TC-HIST-03** | Integer Minor Units Invariant | `wave1_1_3_1_remediation_completion_report.md` | Database schemas validated 0 decimal/floating-point columns | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.4` |

### 15.4 Category 4: Tests Awaiting Wave 2 Implementation

| Test ID | Target Component | Required Implementation Artifact | Gating Condition for Execution |
|---|---|---|---|
| **TC-FUT-01** | Multi-Statement Parser Performance | `BankStatementParser.ts` | Wave 2 implementation authorization |
| **TC-FUT-02** | 10-Pair Cross-Format Engine | `BankDeduplicationEngine.ts` | Wave 2 implementation authorization |
| **TC-FUT-03** | Deterministic BHS Engine | `BusinessHealthScoreCalculator.ts` | Formal DPO calibration and Credit Committee approval |

---

## 16. Unresolved Risks and Pilot Validation Requirements

1. **Standalone DPO Scoring Calibration:** Standalone $S_{\text{dpo}}$ is explicitly `SCORING_FUNCTION_PENDING_APPROVAL`. It requires an empirical calibration study on MSME payment cycles across target sectors before it can be activated in production. Until approved, authoritative BHS-6 and BHS-4 scoring is blocked.
2. **Retail Cash Profile DSO Threshold:** Pilot validation is required to confirm whether cash-heavy retail enterprises require a tighter default DSO threshold (e.g. $\le 5\text{ days}$ vs $\le 10\text{ days}$).
3. **Fresh-Business Revenue Coverage Waiver:** Startups and newly incorporated entities operating under 12 months require policy ratification on minimum acceptable calendar months (e.g. 6 months) for BHS calculation.
4. **Bank Narration Variability Across Tier-2/Tier-3 Banks:** Field testing during pilot onboarding must validate that `NORM_V2` correctly extracts UTR and IMPS reference patterns from co-operative and regional rural bank statement exports.

---

## 17. Explicit Implementation Authorization Status

**IMPLEMENTATION AUTHORIZATION REMAINS WITHHELD.**

This document represents an authoritative architectural specification and mathematical design. No application source code has been modified, no database migrations have been executed, and no deployments have occurred. Wave 2 implementation shall begin only upon explicit written authorization.

```text
DESIGN SPECIFICATION READY FOR FINAL INDEPENDENT APPROVAL
```
