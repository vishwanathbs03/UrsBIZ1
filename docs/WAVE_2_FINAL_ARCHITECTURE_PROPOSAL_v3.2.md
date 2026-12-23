# URSBIZ — WAVE 2 FINAL ARCHITECTURE PROPOSAL (v3.2)
## Authoritative Subledgers to Deterministic Financial Intelligence

**Document Version:** 3.2 (Final Architecture Consistency, Financial Formula & Evidence Specification)  
**Status:** DESIGN-ONLY PROPOSAL (STRICTLY READ-ONLY ARCHITECTURAL SPECIFICATION)  
**Baseline Git Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300` (Branch: `main`)  
**Target Repository:** `D:\UrsBIZ2`  
**Target File Path:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.2.md`  
**Target Database:** `ursbiz_staging_disposable` (PostgreSQL 18.6)  
**Implementation Authorization:** WITHHELD (Awaiting explicit user approval)  
**Date:** November 2026  

---

## 1. Version and Document Status

This document constitutes the formal, self-contained architecture, mathematical invariant, and test specification for Wave 2 of the UrsBiz platform. It supersedes all prior proposals (v2.1 through v3.1).

- **Implementation Authorization:** **WITHHELD**. No application source code, database migrations, SQL schemas, packages, or test files have been altered or executed.
- **Architectural Scope:** Establishes deterministic financial calculations, audit-grade subledger data flows, multi-statement banking ingestion, two-stage multi-path bank transaction deduplication, typed canonical serialization, deterministic narration normalization, complete Business Health Score (BHS) component scoring mathematics, five-tier debt verification architecture, sub-paisa monetary precision, and linear revenue validation on top of the verified Wave 1 cryptographic foundation.
- **Self-Contained Requirement:** This document contains all necessary definitions, formulas, accounting standards, operational protocols, test inventories, and evidence standards. Developers do not need to consult prior drafts (v2.1–v3.1) to implement Wave 2.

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

## 3. Executive Summary of v3.2 Corrections

| # | Focus Area | Defect / Limitation in v3.1 | Authoritative Resolution in v3.2 | Specification Category |
|---|---|---|---|---|
| **A** | **Cross-Format Bank Transaction Matching (Multi-Path Detection)** | v3.1 assumed a single cross-file candidate key ($K_{\text{cross\_file}}$) containing case-specific attributes, making cross-format matching between statements with differing field availability (e.g. Case 1 with running balance vs Case 1B without) impossible. | Replaced single key assumption with a **deterministic, multi-path cross-format candidate detection architecture**. Establishes a shared mandatory transaction foundation (`account_id`, `value_date`, `amount_paise`, `direction`) evaluated across four distinct candidate paths: (1) Exact Reference-Assisted, (2) Running-Balance-Assisted, (3) Narration-Assisted, and (4) Sparse-Evidence. Missing optional fields in one statement format no longer prevent candidate detection when shared attributes match. | Ingestion Architecture Invariant |
| **B** | **Removal of Unsupported Zero-Duplicate Guarantees** | v3.1 contained phrases implying mathematical certainty of "guaranteed zero duplicate ingestion". | Removed all unsupported absolute guarantee claims. Replaced with rigorous, accurate descriptions of what the two-stage mechanism mathematically achieves (same-file re-upload idempotency, multi-path cross-format candidate flagging, mandatory human review, dual record preservation, and zero silent discards) while acknowledging that unrecorded external events or sparse non-standard bank statements remain subject to human verification. | Ingestion Quality Standard |
| **C** | **Complete BHS Scoring Mathematics** | Section 12 identified BHS pillars and weights, but omitted the underlying mathematical transfer functions that convert financial ratios into scores ($S_{\text{prof}}, S_{\text{liq}}, S_{\text{dso}}, S_{\text{dio}}, S_{\text{dpo}}, S_{\text{solv}}, S_{\text{cust}}$). | Formally documented the **complete closed-form equations, input variables, thresholds, boundary continuity, edge cases, and worked examples** for all BHS components. Formally classified standalone $S_{\text{dpo}}$ as `SCORING_FUNCTION_PENDING_APPROVAL` with a clearly separated provisional candidate, ensuring uncalibrated functions do not silently produce unverified authoritative BHS scores. | Financial Intelligence Mathematics |
| **D** | **Five-Tier Debt Verification Architecture** | v3.1 contained only four tiers and lacked an explicit state for verified outstanding debt; it also permitted Tier B to emit BHS-4 without credit bureau corroboration. | Restored a formal **five-tier debt verification architecture**: Tier A (Independently Corroborated No Debt), Tier B (Bank-Observed No-Debt Finding — requires advisory badge), Tier C (Owner-Declared Zero Debt — blocks scoring), Tier D (Missing/Incomplete Debt Data — blocks scoring), and **Tier E (Verified Outstanding Debt — evaluated under BHS-6, ineligible for BHS-4)**. Explicitly documented the evidentiary limitations of MCA-21, 365-day bank statements, and owner declarations. | Credit Assessment & Solvency |
| **E** | **Typed Canonical Serialization Standard** | v3.1 serialized null fields as literal text `"__NULL__"`, risking collisions with genuine user strings containing `"__NULL__"`. In addition, length prefixing did not specify character vs UTF-8 byte length. | Defined an **unambiguous typed canonical serialization standard** (`tag:type:len:val|`). Fields carry dedicated type codes (`T`, `I`, `D`, `E`, `N`). Null fields are encoded strictly via type code `N` with length `0` (`tag:N:0:|`), eliminating text collisions. Length is measured strictly in **binary UTF-8 bytes**, supporting multilingual Indic scripts (Kannada, Hindi). Unicode NFC normalization is deterministically enforced before serialization. | Cryptographic Data Framing |
| **F** | **Numerical Formatting & Reconciliation Corrections** | Section 8.1 contained formatting typos (`₹50,00,0.00` and `₹1,50,00,00.00`), and TC-17 displayed malformed decimal representation. | Corrected internal contra netting display strictly to `₹50,000.00` ($+₹50,000.00 - ₹50,000.00 \equiv ₹0.00$), net external movement to `+₹1,50,000.00` ($₹35,00,000.00 - ₹33,50,000.00 = +₹1,50,000.00$), and TC-17 asset basis to `₹1,18,000.00` ($11,800,000\text{ paise}$). Reconciled all balances across the entire proposal. | Numerical Consistency |
| **G** | **Sub-Paisa Monetary Precision & Rounding Standard** | TC-02 utilized a unit price of ₹0.0001 (sub-paisa), but the calculation and rounding sequence from unit price to integer paise was not formally specified. | Defined the complete calculation and rounding standard: unit prices support precision up to 6 decimal places of INR; intermediate line multiplication is evaluated in arbitrary-precision decimal arithmetic; line extension is rounded to integer paise using **`ROUND_HALF_UP`** (compliant with CGST Act Section 170); stored financial amounts strictly enforce the 64-bit integer paise ledger invariant. | Accounting Precision & Rounding |
| **H** | **Reproducible TC-18 DSCR Specification** | TC-18 stated $\text{CFADS} = -₹1,16,70,000.00$ and $\text{DSCR}_{\text{cash}} = -2.98$, but omitted the contractual debt-service denominator. | Provided the complete, reproducible derivation: Annual Contractual Debt Service $D_{\text{annual}} = \mathbf{₹39,13,632.00}$ (Principal ₹28,00,000 + Interest ₹11,13,632). Exact ratio: $-1,16,70,000 / 39,13,632 = \mathbf{-2.9819} \approx \mathbf{-2.98}$, resulting in $S_{\text{solv}} = \mathbf{0.0 / 100}$. | Test Reproducibility |
| **I** | **Deterministic Bank Narration Normalization Pipeline** | Cases 2 and 3 referenced `norm_narration`, but the normalization steps were not formally specified, risking divergent parser implementations. | Established an authoritative 7-step deterministic normalization pipeline (`NORM_V1`): Unicode NFC, control character removal, case folding, punctuation replacement with single space, whitespace collapse, banking channel token isolation, and account number masking ($\ge 8$ digits to `[ACCT_NUM]`). Preserves original raw narration unchanged in `raw_narration`. | Ingestion Data Processing |
| **J** | **Unambiguous Calendar-Day Freshness Calculation** | v3.1 defined $T_{\text{cov}} = (\text{as\_of\_date} - D_{\text{period\_end}}) / 86400\text{s}$, creating unit ambiguity between dates and seconds. | Defined freshness strictly in **integer calendar days**: $T_{\text{cov\_days}} = \text{calendar\_date}(\text{tenant\_as\_of\_time}, \text{Asia/Kolkata}) - \text{statement\_period\_end\_date}$. Fully defined timezone anchoring, future statement date gating ($T < 0$), and exact piecewise threshold behavior. | Ingestion Freshness Standard |
| **K** | **Linear Revenue Validation Pipeline Order** | Section 11.1 stated Level 1 validation occurs before monthly aggregation, whereas Section 11.3 began with a 12-month series before checking Level 1 failures. | Formally unified the execution order into a single linear pipeline: Raw Docs $\to$ Level 1 Source Validation $\to$ Validated Docs Filter $\to$ Monthly Aggregation $\to$ 12-Month Coverage Validation $\to$ 7-Step Precedence Evaluation $\to$ T12M CMGR/CV Scoring. Synchronized flowchart, prose, and table. | Algorithmic Execution Pipeline |

---

## 4. Complete Wave 2 Architecture Proposal

Wave 2 transitions UrsBiz from an immutable double-entry subledger foundation to a deterministic financial intelligence platform.

### Core Architectural Invariants:
1. **Deterministic Execution:** Financial metrics (DSO, DPO, DIO, CCC, OCF, Runway, Debt Coverage, BHS) are evaluated exclusively via closed-form mathematical equations over verified underlying ledger entries. Statistical heuristics and LLM hallucinations are strictly prohibited from core calculations.
2. **End-to-End Provenance:** Every metric links back to immutable underlying transactions, bank statement lines, or invoice records signed with Ed25519 asymmetric keys.
3. **Integer Currency Precision:** All financial calculations operate in minor currency units (paise) stored as 64-bit signed integers (`bigint`), eliminating binary floating-point roundoff errors. Sub-paisa unit prices are evaluated in exact decimal arithmetic and rounded to paise at line extension using `ROUND_HALF_UP`.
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
        Stage2MultiPath["Stage 2: Multi-Path Cross-Format Candidate Check"]
        ContraMatcher["Two-Legged Contra Reconciliation Engine"]
        NegQuarantine["Negative Balance Quarantine & Verification Gate"]
    end

    subgraph Wave2Intelligence["Wave 2 Deterministic Calculation Engine"]
        CashFlowEngine["Two-Account MECE OCF & CFADS Engine"]
        WC_Engine["Sector-Specific Decoupled Working Capital Engine (DSO, DIO, DPO)"]
        StabilityEngine["Linear Revenue Validation & Stability Engine (CMGR, CV)"]
        SolvencyEngine["Tiered Debt & Contractual Runway Engine (Cov_90, DSCR)"]
        BHS_Composite["Business Health Score Framework (BHS-6 & BHS-4)"]
    end

    AR --> WC_Engine
    AP --> WC_Engine
    BankIngest --> Stage1Dedup --> Stage2MultiPath --> ContraMatcher --> NegQuarantine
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
4. **Running Balance Line Integrity:** For every row $k$, $B_{\text{running}, k} \equiv B_{\text{running}, k-1} + \text{Credit}_k - \text{Debit}_k$. Discrepancies raise `RUNNING_BALANCE_ARITHMETIC_BREAK`.
5. **Unambiguous Calendar-Day Freshness Multiplier ($\lambda_{\text{fresh}}$):**
   Freshness is evaluated strictly against the verified coverage cutoff expressed in whole integer calendar days:
   $$T_{\text{cov\_days}} = \text{calendar\_date}(\text{tenant\_as\_of\_time}, \text{Asia/Kolkata}) - \text{statement\_period\_end\_date}$$
   - **Timezone Standard:** Calendar dates are evaluated at `00:00:00` in Indian Standard Time (`Asia/Kolkata`, UTC+05:30).
   - **Piecewise Transfer Function:**
     $$\lambda_{\text{fresh}}(T_{\text{cov\_days}}) = \begin{cases}
     \text{INVALID\_FUTURE\_DATE}, & T_{\text{cov\_days}} < 0 \\
     1.0000, & 0 \le T_{\text{cov\_days}} \le 7 \\
     1.0000 - \left(\frac{T_{\text{cov\_days}} - 7.0}{23.0}\right) \times 0.2000, & 7 < T_{\text{cov\_days}} \le 30 \\
     0.8000 - \left(\frac{T_{\text{cov\_days}} - 30.0}{15.0}\right) \times 0.3000, & 30 < T_{\text{cov\_days}} \le 45 \\
     \text{STALE\_INSUFFICIENT\_DATA}, & T_{\text{cov\_days}} > 45
     \end{cases}$$
   - **Boundary Continuity Values:** At 0d: 1.0000; at 7d: 1.0000; at 8d: 0.9913; at 30d: 0.8000; at 31d: 0.7800; at 45d: 0.5000; at $>45$d: Liquidity pillar marked `STALE_INSUFFICIENT_DATA`, gating composite scoring.

---

## 6. Two-Stage Bank Transaction Deduplication & Multi-Path Cross-Format Matching

Bank statement files from diverse financial institutions exhibit substantial variation in data formatting: some provide unique reference numbers (UTR, cheque numbers) and line-by-line running balances (Case 1); others omit running balances (Case 1B); others omit reference numbers (Case 2); and compact statements omit both (Case 3).

### 6.1 Two-Stage Architecture & Scope of Guarantees

To ensure robust ingestion while strictly preserving legitimate distinct transactions, UrsBiz separates deduplication into two distinct architectural stages:
- **Stage 1 (Same-File Idempotency):** Detects identical file re-uploads using a deterministic source-line identity ($H_{\text{source\_line}}$) that binds `file_hash`, `statement_period`, and physical `statement_row_index`. This deterministic source-line identity provides strict same-file deduplication. This stage is the **only stage authorized to automatically skip** an already-ingested line.
- **Stage 2 (Cross-File Candidate Detection):** Detects potential cross-statement overlap across different files using a content-based comparison foundation that strictly **excludes** file hash and row index. In Stage 2, **every candidate match across all four cases enters mandatory human review**. No cross-file transaction may be silently discarded.

> [!IMPORTANT]
> **Explicit Scope of Ingestion Guarantees:**
> The platform mathematically guarantees:
> 1. Exact same-file re-upload idempotency when deterministic source identity matches.
> 2. Deterministic candidate generation across defined matching paths.
> 3. Mandatory human review for every detected cross-file candidate.
> 4. Preservation of both original source records in the database.
> 5. Immutable audit logging of all duplicate resolutions.
> 6. Zero silent deletion or automated merging across files.
> 
> The platform does **not** claim a mathematical guarantee that every possible real-world duplicate will be detected when external statement files contain missing, truncated, or inconsistent bank narrations. Absence of a candidate match is accurately recorded as `NO_CANDIDATE_FOUND`, never as verified proof of real-world commercial uniqueness.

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

    subgraph Stage2["Stage 2: Multi-Path Cross-Format Candidate Detection"]
        MatchSrc -- "No (New File or Unseen Line)" --> Foundation["Extract Mandatory Core Comparison Foundation:<br/>[account_id, value_date, amount_paise, direction]"]
        
        Foundation --> Path1{"Path 1: Exact Reference Match?<br/>(Shared ref_no in both records)"}
        Path1 -- Match --> CandFlag["FLAG CROSS-FILE CANDIDATE<br/>(CROSS_FILE_OVERLAP_REVIEW_REQUIRED)"]
        
        Path1 -- No / Ref Absent --> Path2{"Path 2: Running Balance Match?<br/>(Shared B_running in both records)"}
        Path2 -- Match --> CandFlag
        
        Path2 -- No / Balance Absent --> Path3{"Path 3: Narration Overlap Match?<br/>(Matching norm_narration when ref absent)"}
        Path3 -- Match --> CandFlag
        
        Path3 -- No / Differing Narration --> Path4{"Path 4: Sparse Evidence Match?<br/>(Same date/amount/direction, sparse evidence)"}
        Path4 -- Match --> CandFlag
        
        Path4 -- "No Candidate Found Across All Paths" --> IngestClean["STATUS: NO_CANDIDATE_FOUND<br/>(UNIQUE_NOT_INDEPENDENTLY_VERIFIED)<br/>Committed with Provenance to bank_statement_lines"]
    end

    subgraph Review["Human Resolution & Audited Provenance"]
        CandFlag --> HoldReview["HOLD FOR MANDATORY HUMAN REVIEW<br/>(Applicable to All Cases: 1, 1B, 2, 3)<br/>ZERO SILENT DISCARDS"]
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
4. **Byte Length Calculation:** Length is measured strictly in **binary UTF-8 bytes** (`len(value.encode('utf-8'))`), not character count. This ensures 100% precision across multilingual Indian scripts:
   - Kannada `"ಬೆಂಗಳೂರು"`: 24 UTF-8 bytes $\implies$ `Tag:T:24:ಬೆಂಗಳೂರು|`.
   - Hindi `"वेतन भुगतान"`: 32 UTF-8 bytes $\implies$ `Tag:T:32:वेतन भुगतान|`.
5. **Unicode Normalization:** All text matching fields undergo Unicode Normalization Form C (NFC) before length measurement and byte encoding.
6. **Binary Output:** The framed sequence is encoded to UTF-8 binary bytes and passed to SHA-256:
   $$H = \text{SHA256}(\text{UTF8}(\text{framed\_sequence}))$$

### 6.3 Deterministic Bank Narration Normalization Pipeline (`NORM_V1`)

To enable reliable candidate matching when reference numbers are missing or inconsistent across banks, narrations are processed through a deterministic 7-step pipeline:

1. **Source Preservation:** The raw, unedited statement text is permanently preserved in `raw_narration`.
2. **Step 1 — Unicode Normalization:** Convert text to Unicode Normalization Form C (NFC).
3. **Step 2 — Control Character Stripping:** Strip ASCII control characters (0–31, 127).
4. **Step 3 — Case Folding:** Convert all Latin alphabetic characters to uppercase (`UPPER()`). Localized Indic scripts (Kannada, Hindi, Tamil) are unaltered.
5. **Step 4 — Punctuation Normalization:** Replace transaction separator punctuation (`/`, `-`, `_`, `:`, `,`, `;`, `*`, `#`) with a single ASCII space ` `.
6. **Step 5 — Whitespace Collapsing:** Collapse consecutive whitespace characters into a single ASCII space ` ` and trim leading/trailing whitespace.
7. **Step 6 — Banking Channel Token Isolation:** Extract pure transaction channel prefixes (e.g. `NEFT`, `RTGS`, `IMPS`, `UPI`, `ACH`, `CMS`, `POS`, `INF`, `BIL`) into a separate `channel_tag` column, preventing channel format variations from disrupting narration comparison.
8. **Step 7 — Account Number Masking:** Replace continuous numerical sequences $\ge 8$ digits with the token `[ACCT_NUM]` to harmonize varying bank masking conventions (e.g. `A/C 123456789012` vs `XX1234`).
9. **Deterministic Pipeline Versioning:** The pipeline is tagged `NORM_V1`. Future algorithm upgrades increment the version without altering historical raw statement lines.

### 6.4 Multi-Path Cross-Format Candidate Detection Architecture

To enable comparison between statement files with differing field availability, Stage 2 implements four distinct, complementary candidate generation paths operating over a shared mandatory foundation:

#### Mandatory Core Foundation:
All four candidate paths require exact equality across the core transaction attributes:
$$\text{Core Foundation} = \left( \text{account\_id}, \text{value\_date}, \text{amount\_paise}, \text{direction} \right)$$

#### Candidate Detection Paths:
1. **Path 1 (Exact Reference-Assisted Path):**
   - *Condition:* Both records have a non-null reference number (`ref_no`).
   - *Match Rule:* Core Foundation matches AND `ref_no_1 == ref_no_2`.
   - *Cross-Case Application:* Case 1 vs Case 1; Case 1 vs Case 1B; Case 1B vs Case 1B.
2. **Path 2 (Running-Balance-Assisted Path):**
   - *Condition:* Both records have a non-null running balance (`B_running_paise`).
   - *Match Rule:* Core Foundation matches AND `B_running_1 == B_running_2`.
   - *Cross-Case Application:* Case 1 vs Case 2; Case 2 vs Case 2; Case 1 vs Case 1.
3. **Path 3 (Narration-Assisted Path):**
   - *Condition:* Reference number is missing in one or both records, but both possess non-null `norm_narration`.
   - *Match Rule:* Core Foundation matches AND `norm_narration_1 == norm_narration_2`.
   - *Cross-Case Application:* Case 1B vs Case 3; Case 2 vs Case 3; Case 3 vs Case 3.
4. **Path 4 (Sparse-Evidence / Core Collision Path):**
   - *Condition:* Neither reference numbers nor running balances can be matched across sources.
   - *Match Rule:* Core Foundation matches exactly on `value_date`, `amount_paise`, and `direction`.
   - *Cross-Case Application:* Case 3 vs Case 3; Case 1B vs Case 3. Flags potential duplicate for manual verification; avoids silent omission.

#### Cross-Format Comparison Matrix:

| Incoming Source Format | Existing Database Record | Active Detection Paths | Resolution & Review Action |
|---|---|---|---|
| **Case 1** (Ref + Balance) | **Case 1B** (Ref, No Balance) | **Path 1** (Exact Reference) | Held for human review via Path 1 match. Missing balance in 1B does not prevent candidate detection. |
| **Case 1** (Ref + Balance) | **Case 2** (Balance, No Ref) | **Path 2** (Running Balance) | Held for human review via Path 2 match. Missing ref in Case 2 does not prevent candidate detection. |
| **Case 1B** (Ref, No Balance) | **Case 3** (Neither Ref nor Balance) | **Path 3** (Narration) & **Path 4** (Core) | Held for human review via narration or sparse core collision match. |
| **Case 2** (Balance, No Ref) | **Case 3** (Neither Ref nor Balance) | **Path 3** (Narration) & **Path 4** (Core) | Held for human review via narration match. Missing balance in Case 3 does not block review. |
| **Case 3** (Neither) | **Case 3** (Neither) | **Path 3** (Narration) & **Path 4** (Core) | Held for human review in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED`. |

### 6.5 Mandatory Decision Rules for Ingestion Deduplication

1. **Stage 1 Idempotency Rule:** If Stage 1 finds an existing record with the exact matching $H_{\text{source\_line}}$, the incoming row is identified as an exact same-file re-upload and is **skipped idempotently**.
2. **Transition to Stage 2:** If Stage 1 finds no match, the row is unrecorded in the current file context and proceeds immediately to Stage 2.
3. **Stage 2 Clean Ingestion Rule:** If Stage 2 finds no match across any of the four candidate paths, the transaction is marked **`NO_CANDIDATE_FOUND`** (`UNIQUE_NOT_INDEPENDENTLY_VERIFIED`) and is inserted with full provenance into `bank_statement_lines`.
4. **Stage 2 Candidate Quarantine Rule:** If Stage 2 matches on any candidate path across a different statement file, the transaction is marked **`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`** and held for mandatory human review.
5. **Universal Human Review Invariant:** Every cross-file candidate match across all four cases must be reviewed by an authorized human operator.
6. **Reference Match Insufficiency:** A reference-number match alone **never establishes a duplicate**. Multiple distinct transactions legitimately share reference numbers (e.g. bulk payroll disbursements, consolidated bank fee runs, vendor milestone payments under one contract).
7. **Running Balance Match Insufficiency:** A running-balance match alone **never establishes a duplicate**.
8. **Combined Match Insufficiency:** A combined match across reference, amount, date, narration, and running balance remains an overlap candidate requiring human verification; automatic cross-file deletion is strictly prohibited.
9. **Human Review Options:** The authorized reviewer must choose between two explicit actions:
   - `MERGE_AS_DUPLICATE`: Confirms the cross-file line represents the same economic transaction already recorded.
   - `RETAIN_AS_DISTINCT`: Confirms the transaction represents a separate, distinct commercial event that coincidentally shares attributes.
10. **Dual Source Record Preservation:** Under both resolutions, **both original source records are preserved in the database**. `MERGE_AS_DUPLICATE` flags the secondary record as linked duplicate provenance, preventing double-counting in financial calculations while maintaining an unbroken audit trail back to the raw bank statement file.
11. **Immutable Resolution Audit:** Every resolution records `reviewer_id`, `timestamp`, `decision`, written `rationale`, and both source-line identities ($H_{\text{source\_line, 1}}$, $H_{\text{source\_line, 2}}$) in the append-only `duplicate_resolution_audit` ledger.
12. **Absolute Prohibition of Silent Discard:** No cross-file bank transaction may ever be discarded, dropped, or merged without explicit human review and cryptographic audit logging.

### 6.6 Design Acceptance Criteria for Deduplication Scenarios

- **TC-DEDUP-01 (Exact Same-File Re-Upload):** File A re-uploaded with matching file hash $\implies$ Stage 1 detects matching $H_{\text{source\_line}}$ on all lines $\implies 0$ duplicate rows inserted; idempotent skip confirmed.
- **TC-DEDUP-02 (Repeated Parser Execution):** Parser executed multiple times over the exact same raw file $\implies$ deterministic 0-indexed physical line position ($r_{\text{row}}$) produces 100% identical source-line identities ($H_{\text{source\_line}}$) across runs; zero identity drift.
- **TC-DEDUP-03 (Identical Same-File Distinct Rows):** File A contains two distinct ₹500 cash withdrawals on the same date with identical descriptions $\implies$ distinct physical row indices ($r_1 \neq r_2$) generate distinct $H_{\text{source\_line}}$ values $\implies$ both transactions committed as distinct ledger rows.
- **TC-DEDUP-04 (Cross-Format Match: Case 1 vs Case 1B):** File A (Case 1: with running balance) and File B (Case 1B: without running balance) share transaction date, amount, direction, and reference number $\implies$ Stage 2 Path 1 detects match $\implies$ held for human review in `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`; missing balance in 1B does not prevent candidate detection.
- **TC-DEDUP-05 (Cross-Format Match: Case 1 vs Case 2):** File A (Case 1: with ref) and File B (Case 2: without ref) share date, amount, direction, and cleared running balance $\implies$ Stage 2 Path 2 detects match $\implies$ held for human review; missing ref in Case 2 does not prevent detection.
- **TC-DEDUP-06 (Cross-Format Match: Case 1B vs Case 3):** File A (Case 1B: with ref, no balance) and File B (Case 3: no ref, no balance) share date, amount, direction, and normalized narration $\implies$ Stage 2 Path 3 detects match $\implies$ held for human review.
- **TC-DEDUP-07 (Cross-Format Match: Case 2 vs Case 3):** File A (Case 2: with balance) and File B (Case 3: no balance) share date, amount, direction, and normalized narration $\implies$ Stage 2 Path 3 detects match $\implies$ held for human review; missing balance in Case 3 does not block detection.
- **TC-DEDUP-08 (Shared Reference Cross-File Genuinely Distinct):** File A and File B share batch payout reference "BATCH-PAYROLL-901" for two distinct employee payments $\implies$ Stage 2 flags candidate match $\implies$ reviewer inspects details and selects `RETAIN_AS_DISTINCT` $\implies$ both records committed as active distinct ledger entries.
- **TC-DEDUP-09 (Human Duplicate Resolution with Dual Provenance):** Reviewer reviews candidate overlap and selects `MERGE_AS_DUPLICATE` $\implies$ both source line records are retained in the database; secondary record is flagged as merged duplicate with link to primary; immutable entry written to `duplicate_resolution_audit` capturing reviewer identity, timestamp, decision, and rationale.
- **TC-DEDUP-10 (No Candidate Found):** Unique transaction uploaded $\implies$ evaluates Paths 1–4 without match $\implies$ marked `NO_CANDIDATE_FOUND` (`UNIQUE_NOT_INDEPENDENTLY_VERIFIED`) $\implies$ committed to ledger with full provenance.
- **TC-DEDUP-11 (Ambiguous Sparse Collision):** Two different files contain a ₹1,000 debit on the same date with sparse descriptions and no reference or balance $\implies$ Path 4 flags candidate match $\implies$ held for human review in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED`.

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
- Total Consolidated Opening Cash: $₹9,00,000.00 + ₹1,00,000.00 = \mathbf{₹10,00,000.00}$
- Gross External Statement Inflows: $\mathbf{+₹35,00,000.00}$
- Gross External Statement Outflows: $₹31,50,000.00 + ₹2,00,000.00 = \mathbf{-₹33,50,000.00}$
- Internal Transfers Netting: $+₹50,000.00 - ₹50,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination).
- Net External Cash Movement: $+₹35,00,000.00 - ₹33,50,000.00 = \mathbf{+₹1,50,000.00}$.
- Consolidated Net Closing Cash Position: $₹10,00,000.00 + ₹1,50,000.00 = \mathbf{+₹11,50,000.00}$.
- **Unrestricted Liquid Cash Reserve ($C_{\text{unrestricted}}$):** $\max(0, ₹12,00,000.00) + \max(0, -₹50,000.00) = \mathbf{₹12,00,000.00}$.
- **Provisional Overdraft Liability ($L_{\text{overdraft}}$):** $|\min(0, -₹50,000.00)| = \mathbf{₹50,000.00}$.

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

### 9.5 Sub-Paisa Monetary Precision & Section 170 GST Rounding Standard

To support businesses trading in micro-metered goods, bulk commodities, industrial fasteners, or high-volume scrap, UrsBiz defines a strict precision and rounding hierarchy:

1. **Unit Price Precision:** Unit prices in contracts, price lists, and raw invoice lines may be specified with precision up to **6 decimal places of a rupee** (e.g. ₹0.0001 per unit scrap, ₹12.3456 per kg raw material).
2. **Intermediate Calculation Arithmetic:** All multiplication and tax calculations are evaluated using exact arbitrary-precision decimal arithmetic (Python `Decimal` with context precision $\ge 28$, or SQL `numeric(20, 6)`). Binary floating point (`float`, `double precision`) is strictly prohibited.
3. **Line Extension Evaluation:**
   $$\text{Raw Extension} = \text{Decimal}(\text{quantity}) \times \text{Decimal}(\text{unit\_price\_rupees})$$
4. **Rounding Sequence & Mode:**
   - The raw extension is converted to minor currency units (paise) by multiplying by 100:
     $$\text{Paise Exact} = \text{Raw Extension} \times 100$$
   - The line amount is rounded to the nearest integer paisa using **`ROUND_HALF_UP`** (half-way fractions rounded away from zero: $0.5$ rounds to $1.0$).
5. **Statutory Tax Rounding (Section 170 of CGST Act, 2017):**
   - Line-level CGST, SGST, and IGST amounts are calculated in exact decimal and rounded to the nearest integer paisa using `ROUND_HALF_UP`.
   - On final invoice totals, Section 170 of the CGST Act mandates that total tax payable be rounded to the nearest whole rupee ($50\text{ paise}$ or more rounded up, $<50\text{ paise}$ rounded down). The platform records the fractional paisa adjustment in `gst_rounding_difference`.
6. **Integer-Paise Ledger Invariant:** Once rounded, all subledger entries, account balances, and sequential SHA-256 audit chain payloads store monetary amounts strictly as **64-bit signed integers (`bigint`) in minor currency units (paise)**. Sub-paisa fractions exist exclusively as pricing metadata.

---

## 10. Financial Ratios and Working-Capital Calculations

### 10.1 Working Capital Core Metrics
- **Days Sales Outstanding (DSO):** $\text{DSO} = \left(\frac{\overline{\text{AR}}_{\text{gross}}}{\text{Gross Credit Sales}}\right) \times 365.0$
- **Days Inventory Outstanding (DIO):** $\text{DIO} = \left(\frac{\overline{\text{Inventory}}}{\text{COGS}}\right) \times 365.0$
- **Days Payable Outstanding (DPO):** $\text{DPO} = \left(\frac{\overline{\text{AP}}_{\text{gross}}}{\text{Credit Purchases}}\right) \times 365.0$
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

## 11. Revenue Stability: Algorithmic Specification, Pipeline Order, and Precedence

### 11.1 Linear Revenue Validation Execution Order
To eliminate execution ambiguity, UrsBiz organizes revenue validation into a strict, linear feedforward pipeline where source-document validation occurs before any monthly aggregation:

```mermaid
flowchart TD
    RawDocs["1. Raw Source Documents Ingested<br/>(Invoices, Credit Notes, Debit Notes)"] --> Level1Check{"2. LEVEL_1_SOURCE_VALIDATION_FAILURE Check:<br/>- Currency metadata valid?<br/>- Supported document type?<br/>- Valid document classification?<br/>- No unclassified negative invoices?<br/>- No unclassified negative adjustments?<br/>- Line items parseable without corruption?<br/>- Compliant sign conventions?"}
    
    Level1Check -- Fail (Any of 7 conditions) --> AnomalyHold["DATA_INTEGRITY_ANOMALY<br/>(Processing Halted for Tenant; BHS Blocked)"]
    Level1Check -- Pass --> ValidDocs["3. Validated Document Set Filtered<br/>(Invoices + Valid Credit Notes / Reversals)"]
    
    ValidDocs --> Level2Agg["4. Level 2: Monthly Net Revenue Aggregation<br/>R_m = Invoiced Sales - GST - Valid Credit Notes<br/>(Legitimately Negative Monthly Totals Preserved)"]
    
    Level2Agg --> Level3Coverage{"5. Level 3: 12-Month Coverage Validation<br/>Are >= 12 continuous calendar months present?"}
    Level3Coverage -- Gaps / <12 Months --> MissingPeriods["UNASSESSED (MISSING_PERIODS)<br/>(S_rev Blocked; Upload Missing Statements)"]
    
    Level3Coverage -- 12 Months Present --> PrecedenceTree["6. Deterministic 7-Step Precedence Sequence<br/>(Evaluated Step 1 through Step 7 sequentially)"]
    PrecedenceTree --> CalcScore["7. T12M CMGR, CV & S_rev Calculation<br/>STATUS: ASSESSED_ACTIVE"]
```

### 11.2 Authoritative Level 1 Validation Definition (`LEVEL_1_SOURCE_VALIDATION_FAILURE`)
An ingested document or transaction line fails Level 1 validation if **any** of the following seven authoritative conditions are met:
1. **Missing or invalid currency metadata** (e.g. null currency code, non-INR code without exchange rate mapping).
2. **Unsupported or unclassified document type** (e.g. unknown document identifier lacking accounting taxonomy mapping).
3. **Invalid invoice/credit-note/debit-note classification** (e.g. contradictory header classification tags).
4. **Unclassified negative invoice amounts** (e.g. standard sales invoice `TAX_INVOICE` containing a negative line item without credit-note metadata).
5. **Unclassified negative adjustments** (e.g. manual negative balance adjustments lacking an approved adjustment reason code or parent debit/credit note reference).
6. **Corrupted or unparseable line items** (e.g. non-numeric quantity/price tokens, truncated CSV lines).
7. **Invalid sign conventions for declared document type** (e.g. standard invoice declared with negative gross total, or credit note with positive reversal violating schema constraints).

- **Legitimate Commercial Documents Validated:** A genuine credit note (`CREDIT_NOTE`), cancellation reversal (`TAX_INVOICE_REVERSAL`), or trade discount adjustment possessing valid document classification and compliant sign conventions is fully accepted as a valid source document.
- **Legitimate Negative Net Revenue Preservation:** If valid customer returns or credit notes exceed sales in month $m$, $R_m$ is legitimately negative. The engine **strictly preserves negative monthly net revenue** and never converts it to zero.

### 11.3 Authoritative T12M Series & Mathematical CMGR Formula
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

### 11.4 Deterministic 7-Step Revenue Status Precedence Decision Tree

| Precedence Step | Authoritative Condition Definition | System Status | $S_{\text{rev}}$ Value | BHS Eligibility | Required Operational Action |
|---|---|---|---|---|---|
| **1** | **`LEVEL_1_SOURCE_VALIDATION_FAILURE`**: (1) Missing or invalid currency metadata, (2) Unsupported or unclassified document type, (3) Invalid invoice/credit-note/debit-note classification, (4) Unclassified negative invoice amounts, (5) Unclassified negative adjustments, (6) Corrupted or unparseable line items, or (7) Invalid sign conventions for declared document type | `DATA_INTEGRITY_ANOMALY` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | User/Admin must classify or correct source entries. Valid credit notes and legitimate negative monthly totals are not failures. |
| **2** | Fewer than 12 calendar months ingested, or calendar gaps between statements | `UNASSESSED (MISSING_PERIODS)` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | User must upload missing monthly statements. Gaps are **never** replaced with zero. |
| **3** | All 12 months have $R_m = 0$ | `ASSESSED_DORMANT` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | Commercially dormant enterprise. |
| **4** | All 12 months have $R_m < 0$ (validated returns exceed billings every month) | `ASSESSED_CHRONIC_DEFICIT` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | Chronic contraction distress. |
| **5** | Mixed positive/negative months with 12-month mean $\bar{R} \le 0$ | `ASSESSED_NET_NONPOSITIVE` | $\mathbf{0.0 / 100}$ | **Eligible** (uses $0.0$) | $CV$ mathematically undefined; score floored. |
| **6** | $k=M$ (only final month positive, $M-k=0$), or positive months $< 3$, or $R_M \le 0$ | `UNASSESSED (INSUFFICIENT_HISTORY)` | `UNAVAILABLE` | **Blocked** (`UNASSESSED`) | Requires additional operating history before compound growth can be evaluated. |
| **7** | $\bar{R} > 0, R_k > 0, R_M > 0, M-k \ge 2$, and $\ge 3$ positive months | `ASSESSED_ACTIVE` | $\mathbf{\text{Calculated}}$ | **Eligible** (uses $S_{\text{rev}}$) | Fully verified deterministic score. |

### 11.5 T13W High-Frequency Provisional Series
For fast-growing MSMEs, UrsBiz defines a provisional Trailing 13-Week (T13W) weekly series:
$$\text{CWGR}_{\%} = \left( \left(\frac{W_{13}}{W_1}\right)^{\frac{1}{12}} - 1 \right) \times 100$$
$$\mathbf{S_{\text{rev, provisional}} = \max\left(0.0, \min\left(100.0, 70.0 + (0.46 \times \text{CWGR}_{\%}) - (12.0 \times CV_{\text{weekly}})ight)\right)}$$
The T13W score is explicitly marked **`[PROVISIONAL_WEEKLY_CALIBRATION]`** and does not override the authoritative T12M score in formal bank credit reports.

---

## 12. Business Health Score (BHS) Component Mathematics and Framework

### 12.1 Six Pillars and Authoritative Weights

UrsBiz synthesizes financial health into two deterministic composite scores using fixed, approved weights:

#### Comprehensive Six-Dimension Index (BHS-6 Weights):
$$\mathbf{\text{BHS-6} = (0.25 \times S_{\text{prof}}) + (0.20 \times S_{\text{liq}}) + (0.20 \times S_{\text{wc}}) + (0.15 \times S_{\text{rev}}) + (0.10 \times S_{\text{solv}}) + (0.10 \times S_{\text{cust}})}$$

#### Core Four-Pillar Operational Diagnostic Index (BHS-4 Weights):
$$\mathbf{\text{BHS-4} = (0.30 \times S_{\text{prof}}) + (0.30 \times S_{\text{liq}}) + (0.25 \times S_{\text{wc}}) + (0.15 \times S_{\text{rev}})}$$

### 12.2 Complete Mathematical Specifications for All BHS Components

All scoring transfer functions evaluate to continuous decimal values in $[0.0, 100.0]$ using Python `Decimal` arithmetic with `ROUND_HALF_UP`.

#### 12.2.1 Profitability Pillar Score ($S_{\text{prof}}$)
- **Input Variables:** Operating Profit Margin ($\text{OPM} = \frac{\text{EBIT}}{\text{Net Revenue}}$), where Net Revenue excludes GST.
  - $\text{Net Revenue} = \text{Gross Invoiced Sales} - \text{GST} - \text{Customer Returns/Credit Notes}$
  - $\text{EBIT} = \text{Net Revenue} - \text{COGS} - \text{Direct OpEx} - \text{Depreciation}$
- **Mathematical Transfer Function:**
  $$S_{\text{prof}} = \begin{cases}
  100.0, & \text{if } \text{OPM} \ge 25.0\% \\
  90.0 + \left(\frac{\text{OPM} - 0.18}{0.07}\right) \times 10.0, & \text{if } 18.0\% \le \text{OPM} < 25.0\% \quad (\text{scales } 90 \to 100) \\
  70.0 + \left(\frac{\text{OPM} - 0.10}{0.08}\right) \times 20.0, & \text{if } 10.0\% \le \text{OPM} < 18.0\% \quad (\text{scales } 70 \to 90) \\
  40.0 + \left(\frac{\text{OPM} - 0.04}{0.06}\right) \times 30.0, & \text{if } 4.0\% \le \text{OPM} < 10.0\% \quad (\text{scales } 40 \to 70) \\
  \left(\frac{\text{OPM}}{0.04}\right) \times 40.0, & \text{if } 0.0\% \le \text{OPM} < 4.0\% \quad (\text{scales } 0 \to 40) \\
  \max\left(0.0, 40.0 \times \left(\frac{\text{OPM} + 0.15}{0.15}\right)\right), & \text{if } -15.0\% \le \text{OPM} < 0.0\% \quad (\text{scales } 0 \to 40) \\
  0.0, & \text{if } \text{OPM} < -15.0\%
  \end{cases}$$
- **Boundary Continuity:** Continuous at $-15\% \to 0$; $0\% \to 0$; $4\% \to 40$; $10\% \to 70$; $18\% \to 90$; $25\% \to 100$.
- **Edge Cases:** If Net Revenue $\le 0$ and $\text{EBIT} < 0$, $S_{\text{prof}} = 0.0$. If Net Revenue $= 0$ and $\text{EBIT} = 0$, enterprise is dormant ($S_{\text{prof}} = 0.0$).
- **Worked Example:** $\text{OPM} = 22.50\% \implies S_{\text{prof}} = 90.0 + \left(\frac{0.225 - 0.18}{0.07}\right) \times 10.0 = 90.0 + 6.4286 = \mathbf{96.43 / 100}$.

#### 12.2.2 Liquidity Pillar Score ($S_{\text{liq}}$)
$$S_{\text{liq}} = \left[ 0.60 \times S_{\text{buffer}}(B_{\text{mo}}) + 0.40 \times S_{\text{cov}}(\text{Cov}_{90}) \right] \times \lambda_{\text{fresh}}$$

##### A. Unrestricted Cash Buffer Score ($S_{\text{buffer}}$):
- **Input Variables:** $B_{\text{mo}} = \frac{C_{\text{unrestricted}}}{\text{Outflow}_{\text{mo}}}$
  - $C_{\text{unrestricted}} = \sum_{i} \max(0, B_{\text{close}, i})$ across verified operating bank accounts.
  - $\text{Outflow}_{\text{mo}} = \frac{\text{Trade Vendor Disbursements} + \text{Direct OpEx} + \text{GST Challans} + \text{Statutory Tax}}{N_{\text{days}} / 30.0}$
- **Mathematical Transfer Function:**
  $$S_{\text{buffer}} = \begin{cases}
  100.0, & \text{if } B_{\text{mo}} \ge 3.0\text{ months} \\
  70.0 + \left(\frac{B_{\text{mo}} - 1.0}{2.0}\right) \times 30.0, & \text{if } 1.0 \le B_{\text{mo}} < 3.0\text{ months (scales } 70 \to 100) \\
  40.0 + \left(\frac{B_{\text{mo}} - 0.5}{0.5}\right) \times 30.0, & \text{if } 0.5 \le B_{\text{mo}} < 1.0\text{ months (scales } 40 \to 70) \\
  \left(\frac{B_{\text{mo}}}{0.5}\right) \times 40.0, & \text{if } 0.0 \le B_{\text{mo}} < 0.5\text{ months (scales } 0 \to 40) \\
  0.0, & \text{if } B_{\text{mo}} \le 0.0\text{ or } C_{\text{unrestricted}} \le 0
  \end{cases}$$

##### B. 90-Day Contractual Debt Coverage Score ($S_{\text{cov}}$):
- **Input Variables:** $\text{Cov}_{90} = \frac{C_{\text{unrestricted}}}{\text{Oblig}_{90}}$
  - $\text{Oblig}_{90} = D_{\text{st}, 90} + T_{\text{due}}$ (Contractual loan principal/interest due in 90 days + statutory tax payable).
- **Mathematical Transfer Function:**
  $$S_{\text{cov}} = \begin{cases}
  100.0, & \text{if Enterprise is Verified Zero Debt (Tier A/B) } (\text{Oblig}_{90} = 0) \\
  100.0, & \text{if } \text{Cov}_{90} \ge 2.0 \\
  50.0 + (\text{Cov}_{90} - 1.0) \times 50.0, & \text{if } 1.0 \le \text{Cov}_{90} < 2.0 \quad (\text{scales } 50 \to 100) \\
  \text{Cov}_{90} \times 50.0, & \text{if } 0.0 \le \text{Cov}_{90} < 1.0 \quad (\text{scales } 0 \to 50) \\
  0.0, & \text{if } C_{\text{unrestricted}} \le 0
  \end{cases}$$
- **Worked Example (TC-13):** $C_{\text{unrestricted}} = ₹45\text{L}, \text{Oblig}_{90} = ₹2.01\text{L} \implies \text{Cov}_{90} = 22.39 \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0 / 100}$.

#### 12.2.3 Working Capital Component Scores ($S_{\text{dso}}, S_{\text{dio}}, S_{\text{dpo}}$)

##### A. Days Sales Outstanding Score ($S_{\text{dso}}$):
- **Formula:** $\text{DSO} = \frac{\overline{\text{AR}}_{\text{gross}}}{\text{CreditSales}_{\text{gross}}} \times 365.0$
- **Mathematical Transfer Function:**
  $$S_{\text{dso}} = \begin{cases}
  100.0, & \text{if } \text{DSO} \le 30.0\text{ days} \\
  100.0 - \left(\frac{\text{DSO} - 30.0}{15.0}\right) \times 15.0, & \text{if } 30.0 < \text{DSO} \le 45.0\text{ days (scales } 100 \to 85) \\
  85.0 - \left(\frac{\text{DSO} - 45.0}{15.0}\right) \times 25.0, & \text{if } 45.0 < \text{DSO} \le 60.0\text{ days (scales } 85 \to 60) \\
  60.0 - \left(\frac{\text{DSO} - 60.0}{30.0}\right) \times 40.0, & \text{if } 60.0 < \text{DSO} \le 90.0\text{ days (scales } 60 \to 20) \\
  \max\left(0.0, 20.0 - \left(\frac{\text{DSO} - 90.0}{30.0}\right) \times 20.0\right), & \text{if } \text{DSO} > 90.0\text{ days (reaches } 0.0 \text{ at } 120\text{d)}
  \end{cases}$$
- **Edge Cases:** Cash Retail Profile $\implies \text{DSO} \equiv 0.0\text{d} \implies S_{\text{dso}} = 100.0$. If Credit Sales $= 0$ and $\overline{\text{AR}} > 0 \implies S_{\text{dso}} = 0.0$.

##### B. Days Inventory Outstanding Score ($S_{\text{dio}}$):
- **Formula:** $\text{DIO} = \frac{\overline{\text{Inventory}}}{\text{COGS}} \times 365.0$
- **Mathematical Transfer Function:**
  $$S_{\text{dio}} = \begin{cases}
  \text{NOT\_APPLICABLE}, & \text{if Sector is Services / Software} \\
  100.0, & \text{if } \text{DIO} \le 15.0\text{ days} \\
  100.0 - \left(\frac{\text{DIO} - 15.0}{15.0}\right) \times 20.0, & \text{if } 15.0 < \text{DIO} \le 30.0\text{ days (scales } 100 \to 80) \\
  80.0 - \left(\frac{\text{DIO} - 30.0}{30.0}\right) \times 30.0, & \text{if } 30.0 < \text{DIO} \le 60.0\text{ days (scales } 80 \to 50) \\
  50.0 - \left(\frac{\text{DIO} - 60.0}{30.0}\right) \times 30.0, & \text{if } 60.0 < \text{DIO} \le 90.0\text{ days (scales } 50 \to 20) \\
  \max\left(0.0, 20.0 - \left(\frac{\text{DIO} - 90.0}{60.0}\right) \times 20.0\right), & \text{if } \text{DIO} > 90.0\text{ days (scales } 20 \to 0 \text{ at } 150\text{d)}
  \end{cases}$$

##### C. Days Payable Outstanding Score ($S_{\text{dpo}}$):
> [!WARNING]
> **Status:** `SCORING_FUNCTION_PENDING_APPROVAL` (Standing Design Decision).  
> **Historical Precedent:** In Wave 2.0–2.3 proposals, DPO was modeled as an operational component within the legacy Cash Conversion Cycle (CCC), where higher DPO shortened the cycle. In the decoupled framework ($S_{\text{wc, decoupled}}$), an independent standalone transfer function converting raw DPO days into $S_{\text{dpo}} \in [0, 100]$ has not undergone multi-sector empirical calibration.  
> **Proposed Candidate Transfer Function (`PROVISIONAL — NOT APPROVED`):**
> $$S_{\text{dpo, provisional}} = \begin{cases}
> 100.0, & \text{if } 30.0 \le \text{DPO} \le 60.0\text{ days (Optimal commercial float)} \\
> 70.0 + \left(\frac{\text{DPO} - 15.0}{15.0}\right) \times 30.0, & \text{if } 15.0 \le \text{DPO} < 30.0\text{ days (scales } 70 \to 100) \\
> \left(\frac{\text{DPO}}{15.0}\right) \times 70.0, & \text{if } 0.0 \le \text{DPO} < 15.0\text{ days (scales } 0 \to 70) \\
> 100.0 - \left(\frac{\text{DPO} - 60.0}{30.0}\right) \times 40.0, & \text{if } 60.0 < \text{DPO} \le 90.0\text{ days (scales } 100 \to 60) \\
> \max\left(0.0, 60.0 - \left(\frac{\text{DPO} - 90.0}{30.0}\right) \times 60.0\right), & \text{if } \text{DPO} > 90.0\text{ days (Vendor distress; reaches } 0 \text{ at } 120\text{d)}
> \end{cases}$$
> **Production Gating Rule:** In production environments, until the standalone $S_{\text{dpo}}$ transfer function is formally approved, live systems evaluating decoupled working capital must receive $S_{\text{dpo}}$ as an explicitly calibrated input score (as established in acceptance tests TC-03B where $S_{\text{dpo}} = 80.0$, TC-05B where $S_{\text{dpo}} = 90.0$, and TC-06 where $S_{\text{dpo}} = 100.0$) or mark $S_{\text{wc}}$ as `PROVISIONAL_WORKING_CAPITAL_PENDING_DPO_APPROVAL`.

#### 12.2.4 Solvency Pillar Score ($S_{\text{solv}}$)
- **Input Variables:** $\text{DSCR}_{\text{cash}} = \frac{\text{CFADS}}{D_{\text{annual}}}$
  - $\text{CFADS} = \text{Customer Collections} - \text{Trade Supplier Settlements} - \text{Direct OpEx} - \text{Statutory Tax}$
  - $D_{\text{annual}} = \text{Contractual Principal Repayments} + \text{Contractual Interest Obligations}$ over the assessment period.
- **Mathematical Transfer Function:**
  $$S_{\text{solv}} = \begin{cases}
  \text{NOT\_APPLICABLE\_DEBT\_FREE}, & \text{if Enterprise is Verified Zero Debt (Tier A/B — Evaluates under BHS-4)} \\
  100.0, & \text{if } \text{DSCR}_{\text{cash}} \ge 2.00 \\
  70.0 + \left(\frac{\text{DSCR}_{\text{cash}} - 1.25}{0.75}\right) \times 30.0, & \text{if } 1.25 \le \text{DSCR}_{\text{cash}} < 2.00 \quad (\text{scales } 70 \to 100) \\
  40.0 + \left(\frac{\text{DSCR}_{\text{cash}} - 1.00}{0.25}\right) \times 30.0, & \text{if } 1.00 \le \text{DSCR}_{\text{cash}} < 1.25 \quad (\text{scales } 40 \to 70) \\
  \text{DSCR}_{\text{cash}} \times 40.0, & \text{if } 0.00 \le \text{DSCR}_{\text{cash}} < 1.00 \quad (\text{scales } 0 \to 40) \\
  0.0, & \text{if } \text{DSCR}_{\text{cash}} < 0.00 \text{ (Operating cash drain; critical default hazard)}
  \end{cases}$$
- **Debt-Free Applicability Invariant:** A debt-free business does not receive an automatic 100.0 score in BHS-6 (which would artificially inflate distressed businesses with zero debt but negative cash flow). It is formally evaluated under **BHS-4**.

#### 12.2.5 Customer Concentration & Counterparty Risk Score ($S_{\text{cust}}$)
- **Input Variables:**
  - $\text{Top1}_{\%}$: Percentage of gross billings attributable to the largest single client ($0.0\% \le \text{Top1}_{\%} \le 100.0\%$).
  - $\text{HHI}$: Herfindahl-Hirschman Index across all clients: $\text{HHI} = \sum_{i=1}^M s_i^2$, where $s_i$ is client $i$'s percentage revenue share ($s_i \in [0, 100]$, HHI scale $0$ to $10,000$).
- **Approved Baseline Transfer Function:**
  $$S_{\text{cust}} = \max\left(0.0, \min\left(100.0, 100.0 - (0.50 \times \text{Top1}_{\%}) - (0.025 \times \text{HHI})\right)\right)$$
- **Provisional Commercial Banking Alternative (Option B — Pilot Calibration):**
  $$S_{\text{cust, Option B}} = \max\left(0.0, \min\left(100.0, 100.0 - (0.40 \times \text{Top1}_{\%}) - (0.015 \times \text{HHI})\right)\right)$$
- **Special Edge Cases:**
  1. *Missing Customer IDs:* In B2B enterprises lacking customer metadata, $S_{\text{cust}}$ cannot be evaluated. BHS-6 is blocked; system emits **BHS-4 with advisory badge** `[BHS-4: Customer Concentration Unassessed]`.
  2. *Single-Client Enterprises (100% Concentration):* $\text{Top1}_{\%} = 100, \text{HHI} = 10,000 \implies 100 - 50 - 250 = -200 \implies S_{\text{cust}} = \mathbf{0.0 / 100}$.
  3. *Zero Revenue Dormancy:* If total annual revenue is zero, $S_{\text{cust}} = 0.0$.
  4. *Case 1 Worked Example:* $\text{Top1}_{\%} = 18.0\%, \text{HHI} = 1,158 \implies S_{\text{cust}} = 100 - (0.50 \times 18) - (0.025 \times 1,158) = 100 - 9.0 - 28.95 = \mathbf{62.05 / 100}$.

### 12.3 Absolute Prohibition on Silent Weight Renormalization
If any required component is missing or unverified, the engine **must never silently renormalize** remaining weights (e.g. dividing scores by $0.80$). It emits either **BHS-6** (all 6 pillars verified), **BHS-4** (under approved Zero-Debt or Retail Cash profiles with fixed 30/30/25/15 weights), or halts with **`STATUS: UNASSESSED`**.

---

## 13. Five-Tier Debt Verification and Solvency Eligibility Framework

### 13.1 Five-Tier Debt Verification Architecture

To eliminate ambiguity regarding whether an enterprise is genuinely debt-free, UrsBiz establishes an authoritative five-tier classification:

| Tier | Status Name | Mandatory Evidentiary Standard | Review Authority | Permitted Scoring Profile |
|---|---|---|---|:---:|
| **Tier A** | **Independently Corroborated No-Debt Evidence** | All four independent sources affirmatively verified: (1) 365 calendar days of continuous bank statements across all operating accounts showing zero debt debits/EMIs, (2) Clean MCA-21 portal charge search showing zero registered charges, (3) Commercial Credit Bureau Report (CIBIL/Equifax CIR) showing zero active credit facilities, and (4) Signed KMP/Director statutory declaration of zero borrowings. | Credit Operations + Automated Registry Crawler | **BHS-4 Permitted**<br/>(Full zero-debt profile) |
| **Tier B** | **Bank-Observed No-Debt Finding** | 365 calendar days of continuous bank statements across all accounts show zero debt debits, and owner declaration asserts zero debt, but commercial credit bureau report is pending or unavailable. | Credit Analyst Reviewer | **BHS-4 Permitted with Mandatory Advisory Badge:**<br/>`[BHS-4: Bureau Search Pending / Uncorroborated No-Debt Finding]` |
| **Tier C** | **Owner-Declared Zero Debt** | Owner statutory declaration asserts zero borrowings, but bank statement coverage is incomplete ($<365\text{ days}$ or unverified accounts). | Automated Ingestion Gate | **BLOCKS BHS-6 and BHS-4**<br/>Status: `UNVERIFIED_DEBT_DECLARATION` |
| **Tier D** | **Missing or Incomplete Debt Evidence** | Bank statement debits show loan repayment tokens, EMIs, or interest debits, but loan sanction letters or amortization schedules are unuploaded; or banking coverage has unexplained gaps. | Automated Ingestion Gate | **BLOCKS BHS-6 and BHS-4**<br/>Status: `MISSING_DEBT_DATA` |
| **Tier E** | **Verified Outstanding Debt** | Active loans, credit facilities, overdraft liabilities, or contractual debt schedules are verified via bank records or sanction letters. | Credit Operations / Sanction Validator | **Evaluated under BHS-6**<br/>($S_{\text{solv}}$ active via $\text{DSCR}_{\text{cash}}$)<br/>*Ineligible for BHS-4* |

### 13.2 Evidentiary Limitations of Supporting Records

1. **Limitations of MCA-21 Portal Search:**
   - A clean MCA-21 search **does not prove zero debt**.
   - MCA-21 registers charges exclusively for registered corporate entities (Private Limited and Limited companies). It has zero jurisdiction over sole proprietorships and partnership firms (which constitute $>90\%$ of Indian MSMEs).
   - Furthermore, MCA-21 records only hypothecations and asset-backed charges; it does not capture unsecured business loans, clean overdrafts, director/promoter loans, NBFC equipment leases, or invoice discounting debt.
2. **Limitations of 365-Day Bank Statements:**
   - Bank statements prove the absence of debt servicing only within the specific accounts uploaded. They cannot detect loans serviced through undisclosed secondary accounts, non-banking financial entities, or cash.
3. **Owner Declarations as Secondary Evidence:**
   - An owner declaration is **supporting evidence only, never independent proof**. An owner declaration can never override banking debits or registry charges.
4. **Distinction Between Absence of Evidence and Evidence of Absence:**
   - The platform strictly distinguishes `NO_DEBT_FOUND_IN_AVAILABLE_EVIDENCE` (Tier B) from `INDEPENDENTLY_CORROBORATED_NO_DEBT` (Tier A).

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
| **TC-02** | Sub-Paisa Line Extension & Rounding | 100,000 units scrap @ ₹0.0001 per unit (intermediate: $100,000 \times 0.0001 = ₹10.00$) | Line extension $= \mathbf{1,000\text{ paise}} = \mathbf{₹10.00}$ via `ROUND_HALF_UP` | $\mathbf{₹10.00}$ ($1,000\text{ paise}$) | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03** | Working Capital CCC Score (Historical) | $\text{DSO} = 30.80\text{d}, \text{DIO} = 40.56\text{d}, \text{DPO} = 26.84\text{d}$ (Legacy v2.4 formula) | $\text{CCC} = \mathbf{44.52\text{d}} \implies S_{\text{ccc}} = 90.32, S_{\text{wc}} = \mathbf{96.5}$ | $\mathbf{44.52\text{d}} \implies S_{\text{wc}} = \mathbf{96.5}$ | `HISTORICAL_REGRESSION_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-03B**| Manufacturing Working Capital (Authoritative) | $S_{\text{dso}} = 85.0, S_{\text{dio}} = 90.0, S_{\text{dpo}} = 80.0$ (Decoupled formula) | $S_{\text{wc}} = 0.45(85.0) + 0.35(90.0) + 0.20(80.0) = \mathbf{85.75}$ | $S_{\text{wc}} = \mathbf{85.75}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-06** | Decoupled Retail Working Capital | Cash retail: $S_{\text{dio}} = 87.2, S_{\text{dpo}} = 100.0$ | $S_{\text{wc}} = 0.65(87.2) + 0.35(100.0) = \mathbf{91.68}$ | $S_{\text{wc}} = \mathbf{91.68}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-10** | MECE OCF Reconciliation | Collections ₹32L, Other ₹1L, Suppliers ₹16L, OpEx ₹7.5L, Tax ₹3L | $\text{OCF} = ₹33,00,000.00 - ₹26,50,000.00 = \mathbf{+₹6,50,000.00}$ (OCF = ₹33,00,000.00 - ₹26,50,000.00 = \mathbf{+₹6,50,000.00}) | $\mathbf{+₹6,50,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-11** | Standardized 30d Burn | $\text{OCF} = -₹1,16,70,000.00$ over 365 days; Cash ₹8L | $\text{Daily Burn} = \mathbf{₹31,972.60}$; Monthly $= \mathbf{₹9,59,178.08}$ | $\mathbf{₹9,59,178.08}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-12** | Near-Term Debt Netting | Bank Cash ₹8L, 90d Contractual EMI ₹9.78L | $C_{\text{net}} = -1.78\text{L} \le 0 \implies \text{Runway} = \mathbf{0.0\text{d}}$ | $\mathbf{0.0\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-13** | Contractual Debt Coverage | Cash ₹45L, 90d Contractual EMI ₹2.01L | $\text{Cov}_{90} = \frac{45\text{L}}{2.01\text{L}} = \mathbf{22.39} \ge 2.0 \implies S_{\text{cov}} = \mathbf{100.0}$ | $\mathbf{22.39} \implies S_{\text{cov}} = \mathbf{100.0}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-15** | Case 4 Precision DSO | Avg Gross AR ₹61.95L, Gross Credit Sales ₹2.832 Cr | $\text{DSO} = \frac{61.95}{283.20} \times 365 = \mathbf{79.84375\text{d}} \approx \mathbf{79.84\text{d}}$ | $\mathbf{79.84\text{d}}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-16** | GST-Exclusive Net Revenue | Invoiced ₹1,18,000 (Subtotal ₹100k + 18% GST ₹18k) | Net Revenue $= \mathbf{₹1,00,000.00}$; Tax Liability $= ₹18,000$ | $\mathbf{₹1,00,000.00}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-17** | Ineligible ITC Capitalized | Executive sedan (Sec 17(5)(a)): ₹100k + ₹18k GST | ITC blocked; Asset capitalized at $\mathbf{₹1,18,000.00}$ | $\mathbf{₹1,18,000.00}$ ($11,800,000\text{ paise}$) | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
| **TC-18** | Case 2 CFADS & DSCR Reproducibility | Collections ₹696.2L, Disb ₹607.7L, OpEx ₹180L, GST ₹25.2L; CFADS = -₹1,16,70,000.00 ($	ext{CFADS} = -₹1,16,70,000.00$). Denominator $D_{\text{annual}} = \mathbf{₹39,13,632.00}$ (Principal ₹28L + Interest ₹11.13632L) | $\text{DSCR}_{\text{cash}} = \frac{-1,16,70,000}{39,13,632} = \mathbf{-2.9819} \implies S_{\text{solv}} = \mathbf{0.0 / 100}$ | $\mathbf{-2.98} \implies S_{\text{solv}} = \mathbf{0.0}$ | `MATHEMATICALLY_RECALCULATED — NOT SOFTWARE_EXECUTED` |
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
| **TC-21** | Stale Statement Coverage | Statement coverage cutoff date $>45$ days ago ($T_{\text{cov\_days}} > 45$) | Liquidity marked $\mathbf{STALE\_INSUFFICIENT\_DATA}$; composite gated | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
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
| **TC-DEDUP-04** | Case 1 vs Case 1B Cross-Format | Matching ref across Case 1 (with balance) and 1B (no balance) | Path 1 flags match $\implies$ held for human review; missing balance does not block detection | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-05** | Case 1 vs Case 2 Cross-Format | Matching running balance across Case 1 and Case 2 (no ref) | Path 2 flags match $\implies$ held for human review; missing ref does not block detection | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-06** | Case 1B vs Case 3 Cross-Format | Matching date, amount, direction, narration across 1B and 3 | Path 3 flags match $\implies$ held for human review | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-07** | Case 2 vs Case 3 Cross-Format | Matching narration across Case 2 (with balance) and 3 (no balance) | Path 3 flags match $\implies$ held for human review; missing balance in Case 3 does not block review | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-08** | Shared Reference Cross-File Distinct | Shared batch payroll ref across distinct files | Enters human review; reviewer selects `RETAIN_AS_DISTINCT`; both committed | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-09** | Human Duplicate Resolution Audit | Reviewer selects `MERGE_AS_DUPLICATE` | Both source records retained; secondary flagged; resolution audited with written rationale | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-10** | No Candidate Found Ingestion | Unique transaction evaluated across Paths 1–4 | Marked `NO_CANDIDATE_FOUND` (`UNIQUE_NOT_INDEPENDENTLY_VERIFIED`); inserted with provenance | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-DEDUP-11** | Sparse Core Collision | Sparse records sharing date, amount, direction | Path 4 flags candidate $\implies$ held for human review in `COLLISION_AMBIGUOUS_REVIEW_REQUIRED` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-01** | Null vs Literal Text "__NULL__" | Field carries literal text `"__NULL__"` vs actual null field | Type `T` (`tag:T:8:__NULL__|`) vs Type `N` (`tag:N:0:|`) $\implies$ distinct hashes; zero collision | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-02** | Multilingual Kannada UTF-8 Framing | Narration in Kannada `"ಬೆಂಗಳೂರು"` | UTF-8 byte length (24 bytes) correctly framed $\implies$ `Tag:T:24:ಬೆಂಗಳೂರು|` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-03** | Multilingual Hindi UTF-8 Framing | Narration in Hindi `"वेतन भुगतान"` | UTF-8 byte length (32 bytes) correctly framed $\implies$ `Tag:T:32:वेतन भुगतान|` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |
| **TC-CANON-04** | Freshness Calendar-Day Boundaries | $T_{\text{cov\_days}}$ evaluated at 7d, 8d, 30d, 31d, 45d, 46d | Evaluates strictly to 1.0000, 0.9913, 0.8000, 0.7800, 0.5000, and `STALE_INSUFFICIENT_DATA` | `DESIGN_SPECIFICATION — PENDING_IMPLEMENTATION` |

### 15.3 Category 3: Historical Wave 1 Test Execution Claims (Repository Reports)
These tests reflect historical execution claims recorded in project reports (`docs/wave1_1_3_2_ar_metadata_downgrade_report.md` Section 6.1 and `docs/wave1_formal_git_closure_report.md`). **These tests were not re-executed or independently validated during this v3.2 architecture review.**
- **Reported Command in Historical Docs:** `python -m pytest backend/tests/test_financial_audit_security.py -v`
- **Reported Result in Historical Docs:** **39 PASSED / 0 FAILED / 0 SKIPPED (Execution Time: 7.21s)**.

| Test ID | Repository Test Method in Historical Report | Reported Line | Asserted Behavior in Repository Code | Historical Claim Status |
|---|---|:---:|---|:---:|
| **TC-24** | `test_cross_tenant_reversal_rejection` | L383 | Asserts tenant isolation blocks cross-business allocation reversals | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-25** | `test_concurrent_competing_reversal_race_condition_protection` | L551 | Asserts 5 concurrent competing threads are serialized by `SELECT FOR UPDATE`; 1 succeeds, 4 fail | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-27** | `test_symmetrical_ar_and_ap_reversals` | L427 | Asserts valid AR & AP partial reversals, sequential hash chain updates, and excess reversal rejection | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-28** | `test_unauthorized_actor_rejection` | L333 | Asserts requests by unauthorized roles/actors are rejected by RBAC with `UNAUTHORIZED_ACTOR` | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-29** | `test_app_denial_of_reversal_procedure_and_direct_dml` | L292 | Asserts application role (`ursbiz_app`) is denied execution on reversal stored procedures and direct table DML | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-30** | `test_authenticated_app_role_privileges` | L258 | Asserts `ursbiz_app` role lacks superuser, bypassrls, createrole, and createdb privileges | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-31** | `test_authenticated_kms_worker_privileges` | L274 | Asserts `ursbiz_kms_worker` role lacks superuser and bypassrls, with zero admin fallback | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-32** | `test_asymmetric_tampering_detection` | L851 | Verifies Ed25519 signature validity and asserts detection of tampered actor IDs and amounts | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-32B**| `test_migration_0001_downgrade_refusal_when_signature_algorithm_populated` | L2288 | Asserts migration 20261116_0001 refuses downgrade when `signature_algorithm` metadata column alone is populated | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-32C**| `test_migration_0001_downgrade_refusal_when_currency_populated` | L2391 | Asserts migration 20261116_0001 refuses downgrade when `currency` metadata column alone is populated | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-35** | `test_nonce_replay_protection` | L674 | Asserts identical request nonces submitted within grace window are blocked with `replay detected` (Backend security test) | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-EX1**| `test_integer_paise_and_currency_validation` | L1014 | Validates exact Decimal to integer paise conversion and rejects fractional paise | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-EX2**| `test_direct_worker_audit_table_dml_denied` | L1624 | Asserts direct `INSERT`, `UPDATE`, and `DELETE` on audit tables are revoked from `ursbiz_kms_worker` | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |
| **TC-EX3**| `test_record_transition_checkpoint_procedure_access` | L1670 | Asserts `ursbiz_kms_worker` has `EXECUTE` on transition checkpoint procedure while `ursbiz_app` is denied | `HISTORICALLY_DOCUMENTED_CLAIM — NOT_RE-EXECUTED_IN_V3.2` |

### 15.4 Category 4: Tests Awaiting Wave 2 Implementation
The following automated tests require Wave 2 implementation authorization before code can be authored:
1. Bank Statement Ingestion Parsers (`test_bank_statement_csv_mt940_parser.py`).
2. Two-Stage Multi-Path Deduplication Engine (`test_bank_deduplication_two_stage.py`).
3. Two-Legged Contra Auto-Matching (`test_bank_contra_matcher.py`).
4. Deterministic Financial Calculation Engine (`test_financial_metrics_engine.py`).
5. Human-in-the-Loop Categorization UI (`test_bank_reconciliation_flow.py`).
6. Hardware POS Device Pairing & Nonce Integration Suite (`test_integration_device_pos_suite.py`).

---

## 16. Unresolved Risks and Pilot Validation Requirements

1. **Standalone DPO Scoring Function Calibration:** As documented in Section 12.2.3, $S_{\text{dpo}}$ is classified as `SCORING_FUNCTION_PENDING_APPROVAL`. The proposed piecewise candidate requires empirical calibration across multi-sector trade payables cohorts during Wave 2 pilots.
2. **Customer Risk Weight Calibration:** Option A ($w_1 = 0.50, w_2 = 0.025$) produces strict penalties on 5-client SMEs ($40/100$); Option B ($w_1 = 0.40, w_2 = 0.015$) aligns with commercial banking standards ($62/100$). Requires empirical pilot calibration before production freeze.
3. **Decoupled Working Capital Weights:** Sector weights ($0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$) are designated as provisional pending MSME cohort testing.
4. **Weekly Revenue Series Calibration:** T13W scaling factor ($0.46 \times \text{CWGR}_{\%} - 12.0 \times CV$) remains provisional pending high-frequency MSME data validation.
5. **Production Cloud HSM & KMS Infrastructure:** Live Google Cloud KMS keyrings, HSM IAM roles, and key rotation policies must be provisioned during production deployment.
6. **Physical POS Hardware Testing:** Hardware pairing entropy and token lifecycle tests require dedicated device integration testing in Wave 2.

---

## 17. Explicit Implementation Authorization Status

v3.2 is a design-only proposal. No application code, database schema, migrations or packages were modified. Wave 2 implementation remains blocked pending separate explicit user authorization.

**Final status: DESIGN SPECIFICATION COMPLETE — AWAITING USER APPROVAL.**
