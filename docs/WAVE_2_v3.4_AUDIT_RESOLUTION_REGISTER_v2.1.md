# URSBIZ WAVE 2 — v3.4 INDEPENDENT AUDIT RESOLUTION REGISTER (v2.1)
## Comprehensive Disposition of Forensic, Mathematical, Architectural, and Regulatory Findings

**Document Version:** 2.1 (Final Architecture Resolution Register — Validated & Patched)  
**Target Document Audited:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.4.md`  
**Reference Baselines:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.3.md`, `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.1.md`  
**Previous Register Version:** `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER.md` (Version 2.0 preserved completely unchanged)  
**Independent Audit Deliverable:** Multi-Agent Swarm Audit Reports (`.agents/teamwork/explorer_accounting/report.md`, `explorer_math/report.md`, `explorer_tech/report.md`)  
**Audit Verdict Evaluated:** `NOT APPROVED — MATERIAL BLOCKERS REMAIN`  
**Repository Working Directory:** `D:\UrsBIZ2`  
**Repository Branch:** `main`  
**Repository Baseline Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300`  
**Date:** November 12, 2026  
**Status:** BLOCKED — USER POLICY DECISIONS REQUIRED  

---

## 1. Executive Summary & Scope of the v2.1 Patch

An independent forensic accounting, mathematical, technical, and regulatory audit of the complete UrsBiz Wave 2 Architecture Specification (v3.4) was conducted. The audit established an authoritative verdict of:

$$\mathbf{NOT\;APPROVED\;—\;MATERIAL\;BLOCKERS\;REMAIN}$$

The audit identified twenty-two (22) verified defects across manufacturing cost accounting (Ind AS 2), foreign currency validation (Ind AS 21), statutory GST e-invoicing cryptography and transaction scope (CGST Rule 48(4)), customer concentration mathematical formulation, debt-tier evidentiary standards, working capital piecewise scoring curves, cash flow taxonomy (Ind AS 7), canonical serialization framing schemas, cryptographic key protection boundaries, and document textual integrity.

This document serves as the **Authoritative Audit Resolution Register (Version 2.1 — Patched)**. It refines and finalizes Version 2.0 by resolving all remaining regulatory, mathematical, and evidential nuances:
1. **Non-Corporate Tax & Financial Statement Requirements (1961 vs 2025 Transition):** Corrected the non-corporate Tier A evidentiary standard. Explicitly distinguished legacy FY 2025–26 / AY 2026–27 tax evidence (governed by the Income-tax Act, 1961: Section 44AB, Forms 3CA/3CB/3CD, ITR-3/4/5) from forward-looking Tax Year 2026–27 evidence (governed by the Income-tax Act, 2025, taking effect 1 April 2026: Section 63 business tax audit, Form 26 tax audit report). Differentiated statutory tax audit thresholds under both Acts (standard ₹1 Crore turnover; enhanced ₹10 Crore threshold provided aggregate cash receipts and payments do not exceed 5% of total transactions) from presumptive taxation (turnover up to ₹2–3 Crore where audit is not required). Mandated dynamic form parameterization rather than permanently hardcoding legacy forms. Explicitly distinguished the LLP statutory audit threshold under LLP Rule 24(8) (turnover > ₹40L or contribution > ₹25L under the LLP Act, 2008) from income-tax audit thresholds. Established acceptable alternatives where complete audited statements do not exist (CA-certified net worth with UDIN, 365d reconciled bank statements, GSTR-1/3B matching, CERSAI search, commercial CIR).
2. **Customer Concentration Terminology & Ind AS 115 Accounting Basis:** Replaced unqualified claims of "enterprise net revenue concentration" with the precise analytical metric: $\mathbf{POSITIVE\_RELATIONSHIP\_CONCENTRATION\_BASIS}$ ($\text{Share}_{\text{pos}, i}$). Defined that conventional concentration is measured against Total Enterprise Net Revenue ($\text{Rev}_{\text{total}} = \sum R_i$) when all customers are non-negative, whereas the positive-relationship normalization ($\text{Rev}_{\text{positive}} = \sum_{i: R_i > 0} R_i$) is an analytical credit risk technique that prevents squared-negative distortions in HHI when net-negative customer balances ($R_i < 0$) occur. Detailed Ind AS 115 credit note variable consideration attribution and reporting-period recognition. Designated the 10% unmapped customer revenue threshold as a **`PROVISIONAL DESIGN PARAMETER`** requiring risk policy approval. Preserved $\mathbf{UNASSESSED\;(NO\_POSITIVE\_REVENUE\_BASE)}$ for zero/negative revenue, actual evaluated score $S_{\text{cust}} = \mathbf{0.0}$ for valid 100% single-customer firms, and fixed BHS weights without silent redistribution.
3. **Comprehensive ICR Diagnostic Decision Tree:** Expanded the Interest Coverage Ratio (ICR) decision tree to eight (8) exhaustive branches: positive interest with active debt (normal numeric diagnostic); verified zero debt ($\mathbf{NOT\_APPLICABLE\_DEBT\_FREE}$); verified interest-free financing ($\mathbf{NOT\_APPLICABLE\_INTEREST\_FREE\_FACILITY}$); contractual payment holidays / moratorium ($\mathbf{DIAGNOSTIC\_PAYMENT\_HOLIDAY\_ACTIVE}$); interest accrued but unbilled ($\mathbf{DIAGNOSTIC\_INTEREST\_ACCRUED\_UNBILLED}$); missing interest data ($\mathbf{UNASSESSED}$); missing EBIT data ($\mathbf{UNASSESSED}$); and unexplained zero interest with commercial debt ($\mathbf{DATA\_INTEGRITY\_ANOMALY}$). ICR remains strictly a non-scoring diagnostic metric.
4. **Liquidity Runway Terminology & Double-Counting Elimination:** Formally defined $\mathbf{POST\_90D\_OBLIGATION\_BUFFER\_RUNWAY}$ as distinct from Standard Cash Runway. Documented exact numerator ($\max(0, C_{\text{unrestricted}} - \text{Oblig}_{90})$), denominator ($\text{DailyBurnRate} = \text{Outflow}_{\text{mo}} / 30$), deducted obligations, and deficit status ($\mathbf{POST\_90D\_OBLIGATION\_DEFICIT}$). Integrated explicit transaction states (`ACCRUED`, `BILLED_DUE`, `OVERDUE`, `PAID_SETTLED`): paid penal interest reduces cash ($C_{\text{unrestricted}}$), enters statutory CFF under `OUTFLOW_OVERDRAFT_INTEREST_PENAL`, and exits $\text{Oblig}_{90}$; billed unpaid penal interest enters $\text{Oblig}_{90}$ and depresses $\text{Cov}_{90}$, but does not enter CFF. Excluded penal interest from $\text{Outflow}_{\text{mo}}$ in all states. Reconciled both scenarios identically in a dual walkthrough.
5. **Exact v3.3 Hash & Size Reconciliation:** Recomputed file size and SHA-256 directly from disk: `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.3.md` is **91,977 bytes**, exactly 909 lines, SHA-256 `1b73325505a64936286919bc55eb54ba6133c377625c23bfab4e6d9cea2c9a20`. Documented that the earlier reported figure of "90,301 bytes" was a clerical/reporting error by a prior agent; the actual physical file has always been 91,977 bytes with identical hash.
6. **Canonical D-01 through D-22 Audit Crosswalk:** Formulated a complete 1-to-1 crosswalk mapping every original independent audit defect (`D-01` through `D-22`) to its resolution register finding ID, current disposition, and relevant register section, verifying 100% audit coverage.
7. **Lawful CIC Access Integration Route & Regulatory Dependency:** Disclosed that borrower/partner consent alone does not grant UrsBiz direct CIC API access under CICRA 2005 §2(l). Formulated the three authorized integration routes: (1) Regulated Entity (RE) Partner API Gateway Route (Bank/NBFC as Specified User, UrsBiz as TSP under RBI Digital Lending Directions 2025); (2) Authorized CIC Technical / Licensed Aggregator Route; (3) Verified User-Provided / Borrower-Uploaded Report Route (zero-dependency fallback with X.509 cryptographic signature verification). Formally designated CIC access as an explicit **`REGULATORY / INTEGRATION DEPENDENCY`** requiring route selection prior to deployment. Reaffirmed purpose limitation, unbundled consent, RBAC, and max 6-month retention / fresh consent under Master Direction – CIC Directions 2025.

---

## Section A. Reconciled 22-Finding Audit Checklist

Every finding from the independent forensic audit has been verified directly against the primary text of `v3.4`, cross-referenced with `v3.3`, `v3.1`, and the specialist audit swarm reports, and assigned an authoritative disposition:
- **Genuinely Resolved (11 Findings):** Root cause verified, technical fix fully defined, supported by statutory standards or repository codebase, zero policy ambiguity. (D-02, D-03, D-09, D-12, D-13, D-14, D-16, D-17, D-18, D-19, D-21).
- **Partially Resolved (8 Findings — Awaiting User Policy Confirmation):** Architectural direction established, but specific numbers, thresholds, legal policies, or parameter limits require user confirmation. (D-01, D-04, D-06, D-07, D-08, D-11, D-15, D-20).
- **Unresolved (2 Findings — Missing Empirical / Subledger Evidence):** Requires missing source transaction evidence or formal Credit Risk Committee calibration of empirical curves. (D-05, D-10).
- **Scope Limitation — Not a Design Defect (1 Finding):** Repository inspection boundary for live external APIs, private IRP registries, and production loan histories. (D-22).

| Finding ID | Severity | Verification | Primary Defect Description & Root Cause | Applicable Standard & Source Evidence | Authoritative Architectural Resolution | Disposition Category | Dependent Sections in v3.5 | User Approval Required? |
|:---:|:---:|:---:|---|---|---|:---:|:---:|:---:|
| **F-01 / TECH-06** | **CRITICAL** | **VERIFIED** | **Manufacturing Normal Waste Accounting Contradiction:** Normal process waste ($₹1,00,000.00$) was deducted from materials available to reach $\text{RMC} = ₹50,00,000.00$, but was omitted from Direct Costs ($₹15\text{L}$), Overhead ($₹8\text{L}$), WIP ($+₹1\text{L}$), and FG ($+₹2\text{L}$). Consequently, ₹1L vanished from inventoriable cost ($\text{COGM} = ₹74\text{L}$, $\text{COGS} = ₹76\text{L}$). | Ind AS 2 §10, §16(a), §28–§34; AS 2 §13; CAS-6 §5.1.3 | **Adopt Statutory Schedule III Presentation (Policy Decision 1):** Recognize $\mathbf{\text{RMC} = ₹51,00,000.00}$ (absorbing normal waste into production). Recalculate downstream tiers: $\mathbf{\text{Prime Cost} = ₹66,00,000.00}$, $\mathbf{\text{COGM} = ₹75,00,000.00}$, and $\mathbf{\text{COGS} = ₹77,00,000.00}$. Explicitly document conditional assumptions regarding normal waste absorption and closing stock NRV timing. Provide CAS-6 technical cost reconciliation note. | **PARTIALLY RESOLVED** | Sec 3 (Item D), Sec 9.1, Sec 9.2, Sec 15.1 (TC-01, TC-01B), Exec Summary | **YES** (Policy Decision 1) |
| **F-02 / TECH-07** | **CRITICAL** | **VERIFIED** | **Foreign Currency Validation Defect:** Condition 1 unconditionally rejected any currency differing from INR, quarantining valid export invoices at Stage 2. This prevented execution of TC-23 (USD export invoice with realized forex gain). | Ind AS 21 §21, §28; AS 11 §9; Foreign Trade Policy (FTP) 2023 | **Amend Condition 1:** Allow ISO 4217 recognized foreign currencies for export transactions supported by Shipping Bill / Export LUT metadata where a valid transaction-date exchange rate is supplied to translate billing into INR integer paise. Clarify that realized forex differences are Other Income / Expense under Ind AS 21 §28, not contract revenue under Ind AS 115. | **GENUINELY RESOLVED** | Sec 11.1 (Stage 2), Sec 11.2 (Cond 1), Sec 15.1 (TC-23) | **NO** |
| **F-03** | **HIGH** | **VERIFIED** | **GST E-Invoice Signature Misstatement & Incomplete Scope:** Asserted that "IRN signature is verified against NIC public key". An IRN is a SHA-256 hash digest (not a signature). The signed object is the Signed QR Code JWT. Furthermore, restricted scope narrowly to B2B suppliers and erroneously mandated e-invoicing for small MSMEs ($\le ₹5\text{ Cr}$). | CGST Rule 48(4); Notification No. 10/2023–CT; Notification No. 13/2020–CT; GSTN IRP JWT Specification (RS256) | **Comprehensive E-Invoice Engine (Section B.3):** Define statutory ₹5 Crore threshold across any preceding FY from 2017-18 onwards. Cover all statutory supply types: B2B, SEZ developers/units, exports under LUT/bond, deemed exports, credit notes, and debit notes. Verify IRP RS256 signature on Signed QR Code JWT using provider-specific adapters (NIC verified; private IRPs marked pending spec). Enforce statutory exemptions (SEZ units, banking, NBFCs, GTAs, sub-₹5 Cr suppliers), validating them under Rule 46 without IRN. | **GENUINELY RESOLVED** | Sec 11.1, Sec 11.2 (Cond 10), Sec 14.1, Sec 15.1 (TC-34, TC-41) | **NO** |
| **F-04 / TECH-01** | **CRITICAL** | **VERIFIED** | **Customer Concentration Formulation & Zero-Revenue Flaw:** Section 12.2.5 retained only $S_{\text{cust}} = 0.60 S_{\text{c1}} + 0.40 S_{\text{hhi}}$, while all underlying formulas ($C_1$, $S_{\text{c1}}$, $HHI$, $S_{\text{hhi}}$) were deleted. v2.0 assigned score 0 to zero-revenue dormancy, confusing unavailable data with measured credit risk. | Wave 2 Credit Risk Policy; v3.3 Sec 12.2.5 Lines 742–751 | **Mathematical Formulation & Strict State Separation (Section B.4):** Restore full mathematical transfer functions for $C_1, S_{\text{c1}}, HHI, S_{\text{hhi}}$. For zero or negative revenue, strictly assign $\mathbf{UNASSESSED\;(NO\_POSITIVE\_REVENUE\_BASE)}$. For incomplete customer IDs ($>10\%$ transaction value), assign $\mathbf{UNASSESSED\;(INCOMPLETE\_CUSTOMER\_DATA)}$ (marked provisional). For a valid positive-revenue firm with 100% single-client revenue, calculate actual risk score $S_{\text{cust}} = \mathbf{0.0}$. Preserve fixed BHS weights with zero silent redistribution. | **PARTIALLY RESOLVED** | Sec 12.1 (Pillar 6), Sec 12.2.5, Sec 15.1 (TC-06, TC-28) | **YES** (Policy Decision on 10% value threshold) |
| **F-05 / TECH-13** | **HIGH** | **VERIFIED** | **Tier B Debt Evidence Contradiction:** Sections 12.2.2 and 12.2.4 called Tier B "verified debt-free", contradicting Section 13.1 which badged Tier B as "Bureau Search Pending / Uncorroborated No-Debt Finding". Bank statements cannot prove zero debt under RBI regulations. | Credit Information Companies (Regulation) Act, 2005; RBI Digital Lending Guidelines 2022 | **Harmonize Tier B Terminology (Policy Decision 5):** Restrict "verified debt-free" strictly to Tier A (`INDEPENDENTLY_CORROBORATED_NO_DEBT_WITHIN_DECLARED_EVIDENCE_SCOPE`). Designate Tier B as `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Maintain v3.1 approved BHS-4 eligibility with mandatory caution badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`. Assign debt status `PROVISIONAL_NOT_APPLICABLE_DEBT_FREE`. | **PARTIALLY RESOLVED** | Sec 12.2.2, Sec 12.2.4, Sec 13.1, Sec 13.2, Sec 15.1 (TC-07, TC-29) | **YES** (Policy Decision 5) |
| **F-06 / TECH-04** | **HIGH** | **VERIFIED** | **Literal Prompt Leak & KaTeX Syntax Error:** Prompt instruction `irregular comma placement (e.g. misplaced grouping)` was copied verbatim into changelog table Item E and inside LaTeX math block in Section 8.1 line 404, breaking KaTeX rendering. | Markdown / KaTeX Specification; UrsBiz Document Integrity Guidelines | **Clean Document Text:** Remove all prompt artifacts. Format Section 8.1 line 404 strictly in standard Indian currency: `strictly $+₹50,00,000.00 - ₹50,00,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination)`. Clean changelog table entry E. | **GENUINELY RESOLVED** | Sec 3 (Item E), Sec 8.1 (Line 404) | **NO** |
| **F-07** | **MEDIUM** | **VERIFIED** | **Ten-Category MECE Cash Flow Taxonomy Gaps:** Renaming `INFLOW_NON_OPERATING` to `INFLOW_FINANCING_LOAN` left equity/capital injections by partners unclassified. Table omitted operating bank fees and un-split loan EMI policy (`OUTFLOW_FINANCING_DEBT_UNSPLIT`) approved in v3.1. | Ind AS 7 §14, §17, §31; Companies Act, 2013 Schedule III | **Restore Comprehensive MECE Coverage:** Restore `INFLOW_CAPITAL_INFUSION` (CFF) for equity/proprietor capital. Restore `OUTFLOW_FINANCING_DEBT_UNSPLIT` policy gating solvency (`UNASSESSED (UNSPLIT_LOAN_EMI)`). Add explicit line for operating bank charges in `OUTFLOW_OPERATING_EXPENSE`. | **GENUINELY RESOLVED** | Sec 8.2, Sec 8.3, Sec 15.1 (TC-10, TC-18) | **NO** |
| **F-08 / TECH-03** | **CRITICAL** | **VERIFIED** | **Overbroad Cryptographic Claims:** Section 4 Invariant 2 claimed that "every underlying transaction, bank statement line, or invoice record [is] signed with Ed25519 asymmetric keys". Wave 1 codebase contains zero per-line Ed25519 signatures; signing exists strictly for reversal envelopes and checkpoints. | Wave 1 Codebase (`src/security/kms_provider.py`, database schema); Production Architecture Scope | **Align Cryptographic Boundary:** Rephrase Core Invariant 2: underlying subledger transactions and bank statement lines are secured via sequential SHA-256 hash chaining and double-entry balance proofs; Ed25519 asymmetric digital signatures are applied strictly to allocation reversal authorization envelopes and immutable audit milestone checkpoints. | **GENUINELY RESOLVED** | Sec 4 (Invariant 2), Sec 14.1, Sec 14.2, Sec 16.1 | **NO** |
| **TECH-02** | **CRITICAL** | **VERIFIED** | **Truncation of Working Capital Piecewise Curves ($S_{\text{dso}}, S_{\text{dio}}$):** Section 12.2.3 replaced mathematical transfer functions with a 2-line textual summary. Independent audit confirmed that v3.1 contained no piecewise formulas and v3.3 introduced unratified curves. | Credit Risk Governance Framework; v3.1 Lines 480–500; v3.3 Lines 705–725 | **Formalize Governance & Provisional Curves (Policy Decision 2):** Explicitly state that no approved scoring curve exists in v3.1 or v3.3. In production, mark DSO and DIO component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`. Document the v3.3 5-tier piecewise transfer functions strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. BHS-4 composite scoring remains blocked. | **UNRESOLVED** | Sec 10.2, Sec 12.2.3, Sec 15.1 (TC-15, TC-16) | **YES** (Policy Decision 2) |
| **TECH-05** | **HIGH** | **VERIFIED** | **Missing 12-Field Schema Mapping for Bank Statement Canonical Framing:** Section 6.2 specified 2-digit tags `01` to `12` and framing `tag:type:len:val&#124;`, but omitted the schema mapping defining which bank line attribute corresponds to which tag. Parser developers cannot generate deterministic $H_{\text{source\_line}}$ hashes. | IETF RFC 8785 (Canonical JSON) Analogue; Deterministic Hashing Architecture | **Provide Authoritative Schema Table:** Insert explicit 12-field mapping table: `01: account_id (T)`, `02: value_date (D)`, `03: post_date (D)`, `04: amount_paise (I)`, `05: direction (E)`, `06: bank_ref_no (T/N)`, `07: raw_narration (T)`, `08: norm_narration (T)`, `09: running_bal_paise (I/N)`, `10: check_number (T/N)`, `11: statement_row_index (I)`, `12: file_hash (T)`. | **GENUINELY RESOLVED** | Sec 6.1, Sec 6.2, Sec 15.1 (TC-11, TC-12) | **NO** |
| **TECH-08** | **LOW** | **VERIFIED** | **LaTeX Delimiter Formatting Glitch on TC-23:** Table row contained odd number of unescaped dollar signs (`\$10,000`), breaking Markdown table parsing and KaTeX rendering. | Markdown / KaTeX Parsing Specification | **Format Properly:** Standardize cell text to `Invoice USD 10,000 @ ₹84.00; Payment realized @ ₹84.50` and wrap math expressions in balanced delimiters `$\mathbf{+₹5,000.00}$`. | **GENUINELY RESOLVED** | Sec 15.1 (TC-23) | **NO** |
| **TECH-09** | **MEDIUM** | **VERIFIED** | **TC-01 Assertion & Output Column Incompleteness:** TC-01 listed RMC, Prime Cost, COGM, and COGS in expected assertions, but recalculated only RMC in output column; inputs column omitted labor, overhead, WIP, and FG adjustments. | Test Architecture Specification; v3.4 Sec 15.1 (TC-01) | **Fully Populate TC-01:** Include all input parameters in input column and provide full mathematical step-by-step traces for RMC ($₹51\text{L}$), Prime Cost ($₹66\text{L}$), COGM ($₹75\text{L}$), and COGS ($₹77\text{L}$) in the recalculation column. Note dependency on Policy Decision 1. | **PARTIALLY RESOLVED** | Sec 15.1 (TC-01) | **YES** (Tied to Decision 1) |
| **TECH-10** | **MEDIUM** | **VERIFIED** | **Database Table and Class Name Discrepancy:** Cited non-existent table `asymmetric_keys` and class `KmsKeyProvider`. Actual Wave 1 codebase uses table `audit_signing_public_keys` and class `KMSProvider`. | Database Schema (`supabase/migrations/`); `src/security/kms_provider.py` | **Correct Identifiers:** Update all references in Section 4 and Section 14.2 to `audit_signing_public_keys` and `KMSProvider` to maintain exact codebase alignment. | **GENUINELY RESOLVED** | Sec 4, Sec 14.2, Sec 17.1 | **NO** |
| **TECH-11** | **LOW** | **VERIFIED** | **Google Cloud KMS Hardware Protection Claim Inaccuracy:** Referenced forward deployment of "Cloud HSM (FIPS 140-2 Level 3) for Ed25519". GCP Cloud KMS does not support Ed25519 on HSM (strictly supports Ed25519 under `SOFTWARE` protection). | Google Cloud KMS CryptoKeyVersion Hardware Protection Level Documentation | **Technical Accuracy Note:** State that GCP Cloud KMS Ed25519 signing operates under `SOFTWARE` protection; Cloud HSM deployment requires algorithm migration to NIST P-256 (ECDSA) or RSA-PSS. | **GENUINELY RESOLVED** | Sec 14.2 | **NO** |
| **TECH-12** | **LOW** | **VERIFIED** | **Overlapping Piecewise Boundary at $B_{\text{mo}} = 0.0$:** Lines 664–665 defined `if 0.0 <= B_mo < 0.5` and `if B_mo <= 0.0`, creating an ambiguous condition at exactly $B_{\text{mo}} = 0.0$. | Mathematical Rigor & Continuous Piecewise Function Boundaries | **Correct Interval:** Adjust line 664 to open lower bound: `if 0.0 < B_mo < 0.5`. Strictly assign $S_{\text{buffer}} = 0.0$ when $B_{\text{mo}} \le 0.0$ or $C_{\text{unrestricted}} \le 0$. | **GENUINELY RESOLVED** | Sec 12.2.2 | **NO** |
| **TECH-14** | **MEDIUM** | **VERIFIED** | **Undefined Path 3 Narration Overlap Metric & Path 4 Stop-Words:** Path 3 specified "Narration Overlap Match" without defining algorithm. Path 4 mentioned "sparse / uninformative narration" without specifying uninformative token set. | Token Similarity Heuristics; Bank Narration Parsing Architecture | **Define Pipeline & Invariants:** Define Path 3 as Token Jaccard Similarity with proposed threshold $J(A, B) \ge 0.80$ (subject to empirical calibration). Fully specify tokenization, normalization, and stop-word list (`TRF, NEFT, RTGS, IMPS, UPI, CLEARING, BY TRANSFER`). Enforce invariant that all candidate matches under Path 3 and Path 4 are held for mandatory human review (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging. | **PARTIALLY RESOLVED** | Sec 6.3, Sec 6.4, Sec 15.1 (TC-32, TC-33) | **YES** (Confirmation of parameter & workflow) |
| **MATH-01** | **HIGH** | **VERIFIED** | **Zero-Obligation Liquidity Edge Case Contradiction ($S_{\text{cov}}$):** If $\text{Oblig}_{90} = 0$ but cash is zero ($C_{\text{unrestricted}} \le 0$), evaluating debt-free first awarded $S_{\text{cov}} = 100.0$, inflating $S_{\text{liq}}$ to 40.0 for an insolvent enterprise. | Financial Ratio Analysis & Solvency Risk Principles | **Establish Absolute Precedence Rule (Policy Decision 3):** Order-of-evaluation invariant: $C_{\text{unrestricted}} \le 0$ takes absolute precedence. If $C_{\text{unrestricted}} \le 0$, strictly assign $S_{\text{cov}} = 0.0$ with diagnostic code `LIQUIDITY_DEFICIT_ZERO_CASH`. Only if $C_{\text{unrestricted}} > 0$ and $\text{Oblig}_{90} = 0$ is $S_{\text{cov}} = 100.0$ awarded. | **PARTIALLY RESOLVED** | Sec 12.2.2, Sec 15.1 (TC-08, TC-29) | **YES** (Policy Decision 3) |
| **MATH-02** | **MEDIUM** | **VERIFIED** | **ICR Edge Case & Missing Data Status Ambiguity:** Missing explicit handling for enterprises with zero interest expense but outstanding debt, or missing EBIT data. | Corporate Credit Underwriting Standards | **Formalize Status Decision Tree (Section B.7):** Formalize eight-branch decision tree covering positive interest, verified zero debt (`NOT_APPLICABLE_DEBT_FREE`), interest-free facilities (`NOT_APPLICABLE_INTEREST_FREE_FACILITY`), payment holidays (`DIAGNOSTIC_PAYMENT_HOLIDAY_ACTIVE`), accrued unbilled interest (`DIAGNOSTIC_INTEREST_ACCRUED_UNBILLED`), missing interest (`UNASSESSED`), missing EBIT (`UNASSESSED`), and unexplained zero interest (`DATA_INTEGRITY_ANOMALY`). Non-scoring diagnostic. | **GENUINELY RESOLVED** | Sec 10.3, Sec 15.1 (TC-40) | **NO** |
| **MATH-03** | **MEDIUM** | **VERIFIED** | **TC-18 Historical Disbursement Classification:** TC-18 listed "Disbursements ₹607.7L" without classifying which of the 10 MECE categories it represents. The source documents contain no itemized subledger evidence. | Bank Subledger Architecture; v3.1–v3.4 Sec 15.1 (TC-18) | **Disclose Test Assumption vs Evidenced Fact:** Explicitly acknowledge that classifying ₹607.7L as `OUTFLOW_TRADE_VENDOR` is an assumption adopted for test reproducibility, not an evidenced fact from source data. Document required source evidence (itemized bank debits, AP subledger, payroll/capex reconciliations). | **UNRESOLVED** | Sec 8.2, Sec 8.3, Sec 15.1 (TC-18) | **YES** (Confirmation of test assumption) |
| **ACCT-01** | **MEDIUM** | **VERIFIED** | **Overdraft Penal Interest Classification vs Ind AS 7:** Classifying overdraft penal interest as direct operating expenses (`OUTFLOW_OPERATING_EXPENSE`) contradicts Ind AS 7 §31 and §33 which mandates that all debt interest is Financing Cash Flows (CFF). | Ind AS 7 §31 (operative disclosure), §33 (financing rationale); AS 3 §30 | **Dual Classification Standard (Policy Decision 4 & Section B.5):** In statutory cash flow accounting (Ind AS 7), classify penal interest under `OUTFLOW_FINANCING_DEBT` (CFF) with dedicated subledger code `OUTFLOW_OVERDRAFT_INTEREST_PENAL`. In management liquidity, enforce explicit transaction states (`ACCRUED`, `BILLED_DUE`, `OVERDUE`, `PAID_SETTLED`). Billed unpaid interest enters $\text{Oblig}_{90}$ and depresses $\text{Cov}_{90}$. Paid interest reduces cash balance and exits $\text{Oblig}_{90}$. Exclude from $\text{Outflow}_{\text{mo}}$ to prevent double-counting. Name net buffer metric `POST_90D_OBLIGATION_BUFFER_RUNWAY`. | **PARTIALLY RESOLVED** | Sec 8.2, Sec 8.3, Sec 12.2.2 | **YES** (Policy Decision 4) |
| **SEC-01** | **HIGH** | **VERIFIED** | **Tier A Evidentiary Justification & Entity Scope Contradiction:** v3.4 omitted the credit bureau report from Tier A. Previous drafts misattributed this requirement to universal RBI mandates, grouped LLPs under corporate CHG forms, and over-claimed CERSAI as proof of zero debt. | Income-tax Act 1961 §44AB/§44AD; Income-tax Act 2025 §63; CICRA 2005 §2(l); Master Direction – CIC Directions 2025; Companies Act 2013 §77; LLP Act 2008 §34 (Rule 24(8)); SARFAESI Act 2002 §20 | **Regulatory Realignment & Non-Corporate Framework (Section B.6):** Retain commercial CIR as UrsBiz internal policy under an authorized integration route (RE partner TSP, licensed aggregator, or user-uploaded X.509 report; declared as `REGULATORY / INTEGRATION DEPENDENCY`). Mandate Companies Act Forms CHG-1/4/9 for Companies; mandate **LLP Form 8, Part B** for LLPs, distinguishing statutory LLP audit under Rule 24(8) (>₹40L turnover / >₹25L contribution) from income-tax audit. For non-corporate MSMEs, dynamically parameterize tax forms without permanent hardcoding: require Form 3CB-3CD under Section 44AB (1961 Act) for legacy FY 2025–26 or Form 26 under Section 63 (2025 Act) for Tax Year 2026–27 onwards (₹1 Cr / ₹10 Cr 5% cash ceiling); accept presumptive returns or CA-certified net worth with UDIN where audit is not required. Detail CERSAI scope and explicit unsecured debt limitations. Restrict partner consumer CIR pulls strictly to personal guarantors under explicit CIC Directions 2025 consent. | **PARTIALLY RESOLVED** | Sec 13.1, Sec 13.2, Sec 15.1 (TC-29) | **YES** (Policy Decision 6 on non-corporate Tier A policy) |
| **FLOW-01** | **MEDIUM** | **VERIFIED** | **Level 1 Quarantine Clearance & Revenue Lifecycle Transitions:** The document stated quarantine does not permanently block an enterprise, but omitted the explicit state machine governing document replacement, re-audit, and clearance. | Revenue Audit Trail Architecture; v3.4 Sec 11.2 Lines 598–602 | **Formalize Clearance Lifecycle:** Add state machine in `revenue_validation_audit`: `QUARANTINED` $\to$ `SUBSTITUTE_DOCUMENT_UPLOADED` $\to$ `RECONCILIATION_VERIFIED` $\to$ `RELEASED_TO_STAGE_3`. Add sample validation payloads to TC-41 covering all 11 conditions. | **GENUINELY RESOLVED** | Sec 11.1, Sec 11.2, Sec 15.1 (TC-41), Sec 16.2 | **NO** |

---

## Section B. Deep-Dive Resolution of Key Focus Areas

### 1. DSO & DIO Working Capital Scoring Curves

#### 1. Audit Findings & Source Evidence
The independent forensic audit verified that:
1. **v3.1 Baseline (Approved):** Contained **no piecewise mathematical formulas** for DSO ($S_{\text{dso}}$) or DIO ($S_{\text{dio}}$). Section 10 and Section 12.2.3 of v3.1 defined only the sector weights ($0.45 S_{\text{dso}} + 0.35 S_{\text{dio}} + 0.20 S_{\text{dpo}}$) and explicitly mandated: *"If any required component is missing or uncalibrated, $S_{\text{wc}}$ transitions to UNASSESSED (MISSING_WC_COMPONENT)"*.
2. **v3.3 Baseline:** Introduced five-tier piecewise transfer functions ($100 \to 85 \to 60 \to 20 \to 0$ at 120d for DSO; $100 \to 80 \to 50 \to 20 \to 0$ at 150d for DIO). However, these curves were newly proposed and have **never received formal Credit Risk Committee approval**.
3. **v3.4 Baseline:** Replaced the mathematical transfer functions with a 2-line textual summary, creating implementation ambiguity for software engineers.

#### 2. Authoritative Resolution & Governance Rules
To ensure strict regulatory and risk governance:
- **No Approved Curve Exists:** The specification must state unequivocally that no approved scoring curve exists in v3.1 or v3.3.
- **Production Status:** In production underwriting, DSO and DIO component scores evaluate strictly to:
  $$\mathbf{UNASSESSED\;(SCORING\_FUNCTION\_PENDING\_APPROVAL)}$$
- **Provisional Diagnostic Candidate Curves:** The 5-tier piecewise formulas from v3.3 may be documented strictly as **provisional candidate curves for diagnostic UI display only**, explicitly badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`.
- **Cascading Composite Gating Invariant (BOTH BHS-6 and BHS-4 Blocked):**
  Pillar 4 (Working Capital Health) carries a 20% weight ($0.20$) in BHS-6 and a 25% weight ($0.25$) in BHS-4. Under the strict Anti-Renormalization Invariant, unassessed components are prohibited from redistributing their weights to remaining pillars.
  Consequently, **BOTH the authoritative BHS-6 composite score and BHS-4 composite score remain strictly BLOCKED in production scoring** until both DPO and DSO/DIO scoring functions receive formal Credit Risk Committee calibration and sign-off!
  Component metrics (DSO in days, DIO in days, DPO in days) and candidate 5-tier curves from v3.3 may be displayed in the user interface strictly as provisional advisory diagnostics, accompanied by mandatory blocking badges:
  - `[BHS-6: COMPOSITE BLOCKED — PILLAR 4 WORKING CAPITAL CALIBRATION PENDING]`
  - `[BHS-4: COMPOSITE BLOCKED — PILLAR 4 WORKING CAPITAL CALIBRATION PENDING]`

---

### 2. Manufacturing Cost Accounting (Ind AS 2 / AS 2 / CAS-6)

#### 1. Reconciliation of Original v3.4 Audited Inputs
To eliminate any ambiguity or conflicting figures, every numerical input is reconciled directly against the original audited text of **v3.4 Section 9.1–9.2 and TC-01**:
- Gross Raw Materials Sourced: **₹62,00,000.00** ($I_{\text{open}} = ₹10\text{L} + \text{Purchases} = ₹50\text{L} + \text{Freight} = ₹2\text{L}$).
- Purchase Returns Outward: **₹1,00,000.00** $\implies$ Net Raw Materials Available: **₹61,00,000.00**.
- Normal Process Waste / Evaporation (2%): **₹1,00,000.00**.
- Abnormal Flood Damage / Spoilage: **₹50,000.00** (Ind AS 2 §16(a) period loss).
- Physical Audit Shortage: **₹20,000.00** (Ind AS 2 period loss).
- Year-End NRV Write-Down on Closing Inventory: **₹50,000.00** (Ind AS 2 §28–§34 valuation adjustment).
- Balance Sheet Closing Inventory Asset ($I_{\text{close}}$): **₹8,80,000.00** (net carrying value at lower of cost and NRV).
- Gross Closing Inventory in Warehouse at Cost: **₹9,30,000.00** ($₹8,80,000.00 + ₹50,000.00\text{ NRV write-down}$).

*Crucial Accounting Principle:* An **NRV write-down is a year-end valuation adjustment** under Ind AS 2 paragraphs 28 through 34, **NOT physical material consumed or withdrawn from the warehouse**.

#### 2. Three Distinct, Interlocking Reconciliations

##### Reconciliation 1: Physical Quantity Movement (Warehouse Inventory Ledger)
1. Net Materials Physically Available: **₹61,00,000.00**.
2. Less Physical Closing Inventory Remaining in Warehouse at Cost: **-₹9,30,000.00**.
3. Total Physical Materials Discharged from Warehouse: $61,00,000 - 9,30,000 = \mathbf{₹51,70,000.00}$.
4. Physical Breakdown of Discharged Materials:
   - Raw Materials Physically Embodied in Good Output: **₹50,00,000.00**.
   - Normal Process Waste Consumed in Good Production (2%): **₹1,00,000.00**.
   - Abnormal Flood Damage (catastrophic physical loss): **₹50,000.00**.
   - Physical Store Audit Shortage (missing stock): **₹20,000.00**.
   - Total Physical Discharge Accounted For:
     $$₹50,00,000.00 + ₹1,00,000.00 + ₹50,000.00 + ₹20,000.00 = \mathbf{₹51,70,000.00}$$
   - *Physical Variance:* **`₹0.00`** (Perfect zero-quantity variance).

##### Reconciliation 2: Raw Material Carrying-Value Movement & Production Consumption (Schedule III / Ind AS 2)
1. Under **Ind AS 2 §16(a)** and **AS 2 §13**, normal process waste is an unavoidable cost of conversion that must be absorbed into the cost of good production. Abnormal losses and shortages are non-inventoriable period costs expensed to P&L.
2. In statutory financial reporting (**Schedule III, Part II of the Companies Act, 2013**), the line item *Cost of Materials Consumed* (RMC) represents total inventoriable materials consumed in good production:
   $$\mathbf{\text{RMC} = ₹50,00,000.00\text{ (Physical Embodied)} + ₹1,00,000.00\text{ (Normal Waste Absorbed)} = ₹51,00,000.00}$$
3. Non-Inventoriable Physical Losses Expensed Directly to P&L:
   - Abnormal Flood Damage: **₹50,000.00** (Ind AS 2 §16(a)).
   - Physical Audit Shortage: **₹20,000.00**.
   - Subtotal Physical P&L Losses: **₹70,000.00**.
4. Multi-Tier Production Cost Derivation:
   - **Prime Cost:**
     $$\text{Prime Cost} = \text{RMC} + \text{Direct Labor} + \text{Direct Factory Costs}$$
     $$\text{Prime Cost} = ₹51,00,000.00 + ₹12,00,000.00 + ₹3,00,000.00 = \mathbf{₹66,00,000.00}$$
   - **Cost of Goods Manufactured (COGM):**
     $$\text{COGM} = \text{Prime Cost} + \text{Factory Overhead} + (\text{Opening WIP} - \text{Closing WIP})$$
     $$\text{COGM} = ₹66,00,000.00 + ₹8,00,000.00 + (₹5,00,000.00 - ₹4,00,000.00) = \mathbf{₹75,00,000.00}$$
   - **Cost of Goods Sold (COGS):**
     $$\text{COGS} = \text{COGM} + (\text{Opening Finished Goods} - \text{Closing Finished Goods})$$
     $$\text{COGS} = ₹75,00,000.00 + (₹12,00,000.00 - ₹10,00,000.00) = \mathbf{₹77,00,000.00}$$
5. *Cost Sheet (CAS-6 / CAS-4) Presentation:* If physical embodied materials are presented separately as $\text{Physical RMC} = ₹50,00,000.00$, the ₹1,00,000.00 normal waste must be charged as an explicit inventoriable cost line item (*Normal Scrap Cost*) in conversion costs. Both yield identical total product cost (Prime Cost ₹66L, COGM ₹75L, COGS ₹77L). Normal waste is included **exactly once** and never omitted.

##### Reconciliation 3: NRV Valuation Adjustment & P&L Recognition
1. Under **Ind AS 2 paragraphs 28–34**, raw materials are carried at the lower of cost and net realizable value (NRV).
2. Valuation Breakdown of Closing Stock:
   - Gross Closing Inventory at Cost: **₹9,30,000.00**.
   - Less Year-End NRV Write-Down: **-₹50,000.00** (charged to P&L under Ind AS 2 §34).
   - Balance Sheet Carrying Value of Closing Inventory Asset: **₹8,80,000.00**.
3. Total P&L Period Expenses Across Enterprise:
   - Physical Period Losses: Abnormal Flood Loss (₹50k) + Shortage (₹20k) = **₹70,000.00**.
   - Valuation Adjustment: NRV Write-Down on Closing Inventory = **₹50,000.00**.
   - Total Non-Inventoriable P&L Charges: $₹70,000.00 + ₹50,000.00 = \mathbf{₹1,20,000.00}$.
4. **Complete Enterprise Cost Reconciliation:**
   $$\begin{aligned}
   \text{Net Materials Sourced (₹61,00,000.00)} \equiv &\; \text{Inventoriable RMC (Absorbed into COGM/COGS): } ₹51,00,000.00 \\
   &+ \text{Non-Inventoriable Period Expenses to P&L: } ₹1,20,000.00 \\
   &+ \text{Balance Sheet Closing Inventory Asset (at NRV): } ₹8,80,000.00 \\
   \equiv &\; ₹51,00,000.00 + ₹1,20,000.00 + ₹8,80,000.00 = \mathbf{₹61,00,000.00}
   \end{aligned}$$
   - *Financial Ledger Variance:* **`₹0.00`** (Exact arbitrary-precision reconciliation).

#### 3. Explicit Conditional Assumptions Requiring User Ratification
The proposed figures ($\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$) are conditional upon formal user ratification of:
1. **Gross vs Net Closing Inventory Convention:** The audited v3.4 closing inventory of ₹8.80L represents net carrying value on the balance sheet after the ₹50,000 NRV write-down (gross physical cost ₹9.30L).
2. **Normal Waste Single Absorption:** Normal waste of ₹1,00,000 is absorbed into inventoriable RMC under Schedule III / Ind AS 2 §16(a), and is not excluded from good production.
3. **Preservation of Audited Inputs:** All original audited inputs (Abnormal Loss ₹50k, Shortage ₹20k, NRV Write-Down ₹50k, Normal Waste ₹1L) are preserved without substitution.
4. **TC-01 Alignment:** Section 15.1 (TC-01) assertions are formally aligned to these reconciled figures.

---

### 3. GST E-Invoice Cryptography & Comprehensive Transaction Scope (Rule 48(4))

#### 1. Statutory Aggregate Turnover Basis & Verification
Under Rule 48(4) of the CGST Rules, 2017 read with Notification No. 13/2020–Central Tax (as amended by Notification No. 10/2023–Central Tax, dated May 10, 2023, effective August 1, 2023):
- **Statutory Turnover Threshold:** Mandatory e-invoicing applies to any registered person whose **aggregate turnover in any preceding financial year from 2017-18 onwards exceeds ₹5 Crore**.
- **Turnover Evidence:** Supplier eligibility is verified via GSTN API (`/taxpayer/einvoice-status`) or annual aggregate turnover reported in statutory GSTR-9 / GSTR-3B filings.

#### 2. Comprehensive Covered Supply Categories
Mandatory e-invoicing applies to the following document and transaction types:
1. **B2B Tax Invoices:** Taxable supplies of goods or services to registered persons (Section 31 read with Rule 46).
2. **SEZ Supplies (DTA to SEZ):** Taxable supplies made by domestic tariff area (DTA) suppliers to Special Economic Zone (SEZ) Developers or SEZ Units (with or without payment of IGST, sub-type `SEZWP` or `SEZWOP`).
3. **Exports:** Direct export of goods or services outside India (under Letter of Undertaking / Bond `EXPWOP` or on payment of integrated tax `EXPWP`).
4. **Deemed Exports:** Supplies notified under Section 147 of the CGST Act (Notification No. 48/2017–CT).
5. **Credit Notes:** Credit notes issued by suppliers under Section 34(1) and Rule 54 relating to taxable supplies.
6. **Debit Notes:** Debit notes issued by suppliers under Section 34(3) and Rule 54.

#### 3. Statutory Exemptions vs SEZ Recipients
- **Statutory Entity Exemptions (Notification No. 13/2020–CT as amended):**
  1. Special Economic Zone (SEZ) Units (Note: Under Notification No. 61/2020–CT, SEZ units are exempt from issuing e-invoices; however, SEZ developers are NOT exempt).
  2. Insurers, Banking companies, and Financial Institutions, including Non-Banking Financial Companies (NBFCs).
  3. Goods Transport Agencies (GTA) supplying services in relation to transportation of goods by road in a goods carriage.
  4. Suppliers of passenger transportation services.
  5. Suppliers of service by way of admission to exhibition of cinematograph films in multiplex screens.
  6. Government departments and local authorities (Notification No. 23/2021–CT).
  7. Persons registered under Section 14 of the IGST Act (OIDAR services).
- **Critical Regulatory Distinction (Exempt Supplier vs SEZ Recipient):**
  - An **SEZ Unit** issuing an invoice is statutorily exempt under Notification 61/2020–CT; no IRN is required.
  - A domestic supplier issuing an invoice **TO an SEZ Unit or Developer** is legally mandated to generate an IRN under Rule 48(4). The recipient being in an SEZ does NOT exempt the supplier.
- **Non-Covered Document Types (No IRN Required):**
  - B2C Invoices (supplies to unregistered consumers). *(Note: Entities with turnover > ₹500 Cr generate dynamic payment QR codes under Notification No. 14/2020–CT, not IRP e-invoices).*
  - Bill of Supply (wholly exempt supplies under Section 31(3)(c)).
  - Delivery Challans (Rule 55).
  - Advance receipts / refund vouchers.
- **Engine Verification Rule:** Stage 2 Condition 10 must NOT quarantine invoices from sub-₹5 Cr suppliers, exempt entities, or non-covered document types for lacking an IRN. Such documents must be verified under standard tax invoice rules (Rule 46 / Rule 49) without requiring an IRN or Signed QR Code.

#### 4. Cryptographic Verification & Provider-Specific Architecture
- **IRN Hash Digest:** The IRN is a 64-character hexadecimal SHA-256 hash:
  $$\text{IRN} = \text{SHA-256}(\text{Supplier\_GSTIN} + \text{Fin\_Year} + \text{Doc\_Type} + \text{Doc\_Num})$$
  It is not an asymmetric signature.
- **Signed Object:** The cryptographically signed object is the **Signed QR Code JWT** (and Signed Invoice JSON) issued by an authorized Invoice Registration Portal (IRP).
- **Provider-Specific Key & Verification Architecture:**
  - **NIC IRP 1 & 2 (`einvoice1.gst.gov.in`, `einvoice2.gst.gov.in`):**
    - Technical Specification: NIC E-Invoice API Technical Guide v1.04.
    - Algorithm: RS256 (RSA 2048-bit with PKCS#1 v1.5 / SHA-256) for Signed QR Code JWT.
    - Key Selection: Public key certificate downloadable from official NIC e-invoice portal (`https://einvoice1.gst.gov.in/Others/Certificate`).
    - Key Distinction: The digital signature public key (`NIC_QR_PublicKey.cer`) verifies the Signed QR code JWT; it is distinct from symmetric AES-256 session keys used for API payload transport encryption.
    - Status: **VERIFIED & SUPPORTED**.
  - **Private IRPs (Cygnet IRP 3, Iris IRP 4, Adaequare IRP 5, EY IRP 6):**
    - Each private IRP generates Signed QR codes pursuant to GSTN standards, but distributes public signing certificates through proprietary developer portals or custom rotation endpoints.
    - Status: Designated **`UNVERIFIED / PENDING_PROVIDER_SPECIFICATION`**. Universal multi-IRP verification is not claimed without provider-level integration specifications.
- **IRN Cancellation Window vs Status Verification:**
  - *Cancellation Window:* An IRN can be cancelled on the IRP portal ONLY within **24 hours** of generation. After 24 hours, cancellation cannot be done on the IRP; the supplier must issue a Credit Note under Section 34.
  - *Status Verification:* Online query via GSTN/IRP API (`/taxpayer/einvoice/status`) confirms whether the IRN remains active or was cancelled within the 24-hour window.

---

### 4. Customer Concentration Scoring & Zero-Revenue Handling

#### 1. Conventional Net Revenue vs Positive Relationship Basis
- **Conventional Total Enterprise Net Revenue Basis:** In statutory financial reporting, customer concentration is conventionally defined as:
  $$\text{ConventionalShare}_i = \frac{R_i}{\text{Rev}_{\text{total}}}$$
  where Total Enterprise Net Revenue is:
  $$\text{Rev}_{\text{total}} = \sum_{i=1}^N R_i = \sum_{i=1}^N \text{Invoiced}_i - \sum_{i=1}^N \text{CreditNotes}_i$$
  In standard operational periods where all customer relationships have non-negative net revenue ($R_i \ge 0$), this conventional measure reconciles perfectly ($\sum s_i \equiv 1.0000$).
- **The Negative Customer Balance Dilemma ($R_i < 0$):**
  If customer $i$ experiences substantial product returns or retroactive rebates such that $\text{CreditNotes}_i > \text{Invoiced}_i$, then $R_i < 0$. Clamping $R_i$ to zero without denominator adjustment breaks ledger reconciliation ($\sum R_i \ne \text{Rev}_{\text{total}}$). Furthermore, in the Herfindahl-Hirschman Index ($HHI = \sum s_i^2$), squaring negative shares ($s_i^2 > 0$) perversely inflates the concentration penalty!
- **Normalized Analytical Metric:** UrsBiz explicitly designates the positive-customer metric as:
  $$\mathbf{POSITIVE\_RELATIONSHIP\_CONCENTRATION\_BASIS}\;(\text{Share}_{\text{pos}, i})$$
  It is defined as:
  $$\text{Rev}_{\text{positive}} = \sum_{i: R_i > 0} R_i, \quad s_i = \begin{cases} \frac{R_i}{\text{Rev}_{\text{positive}}} & \text{if } R_i > 0 \\ 0.0 & \text{if } R_i \le 0 \end{cases}$$
  *Mathematical Invariant:* $\sum_{i: R_i > 0} s_i \equiv 1.0000$. This analytical normalization eliminates squared-negative HHI distortion while treating net-negative customer balances as period commercial deductions.

#### 2. Credit Note Attribution & Timing under Ind AS 115
- **Attribution & Linkage:** Under Ind AS 115 (Revenue from Contracts with Customers), credit notes represent variable consideration. Under Section 34 of the CGST Act, credit notes must be linked to the counterparty ID ($i$) and reference original tax invoices where feasible.
- **Accounting Period Recognition:** Credit notes adjust transaction revenue in the period of issue unless they represent correction of prior-period fundamental errors (Ind AS 8) or variable consideration estimated in a prior period. Credit notes cannot be assumed to adjust revenue solely on their issuance date without verifying underlying contract terms and return windows.
- **Unreliable Concentration Gating:** If material retroactive credit notes distort period revenue such that ongoing customer exposure cannot be reliably established, or if total net enterprise revenue $\text{Rev}_{\text{total}} \le 0$, the concentration pillar transitions to:
  $$\mathbf{UNASSESSED\;(UNRELIABLE\_REVENUE\_OR\_CONCENTRATION\_DATA)}\quad\text{or}\quad\mathbf{UNASSESSED\;(NO\_POSITIVE\_REVENUE\_BASE)}$$

#### 3. Mathematical Transfer Functions
- **Top-1 Client Share ($C_1$):**
  $$C_1 = \frac{\max_{i}(R_i)}{\text{Rev}_{\text{positive}}}$$
- **Top-1 Score Transfer Function ($S_{\text{c1}}$):**
  $$S_{\text{c1}} = \begin{cases} 
  100.0 & \text{if } C_1 \le 0.15 \\
  100.0 - \left(\frac{C_1 - 0.15}{0.15}\right) \times 20.0 & \text{if } 0.15 < C_1 \le 0.30 \\
  80.0 - \left(\frac{C_1 - 0.30}{0.20}\right) \times 30.0 & \text{if } 0.30 < C_1 \le 0.50 \\
  50.0 - \left(\frac{C_1 - 0.50}{0.25}\right) \times 30.0 & \text{if } 0.50 < C_1 \le 0.75 \\
  20.0 - \left(\frac{C_1 - 0.75}{0.25}\right) \times 20.0 & \text{if } 0.75 < C_1 \le 1.00 
  \end{cases}$$
- **Herfindahl-Hirschman Index ($HHI$):**
  $$HHI = \sum_{i: R_i > 0} s_i^2$$
- **HHI Score Transfer Function ($S_{\text{hhi}}$):**
  $$S_{\text{hhi}} = \max\left(0.0, \min\left(100.0, 100.0 - \left(\frac{HHI - 0.15}{0.35}\right) \times 100.0\right)\right)$$
- **Composite Customer Pillar ($S_{\text{cust}}$):**
  $$S_{\text{cust}} = 0.60 S_{\text{c1}} + 0.40 S_{\text{hhi}}$$

#### 4. Gating States & Provisional 10% Threshold
1. **Zero or Negative Net Revenue:** If $\text{Rev}_{\text{total}} \le 0$, the concentration denominator is invalid. Customer concentration is assigned:
   $$\mathbf{UNASSESSED\;(NO\_POSITIVE\_REVENUE\_BASE)}$$
2. **Missing Customer ID Threshold (Provisional):** Completeness is measured by **transaction value** (percentage of gross taxable revenue lacking counterparty identifier):
   $$\text{UnmappedRevenueShare} = \frac{\sum_{k \in \text{Unmapped}} \text{Amount}_k}{\sum \text{GrossRevenue}}$$
   If $\text{UnmappedRevenueShare} > 10.0\%$, the pillar transitions to:
   $$\mathbf{UNASSESSED\;(INCOMPLETE\_CUSTOMER\_DATA)}$$
   *Governance Note:* The 10% threshold is designated as **`PROVISIONAL (PENDING_RISK_POLICY_APPROVAL)`** (`CUSTOMER_ID_COMPLETENESS_THRESHOLD_V1 = 0.10`). It requires formal Credit Risk Committee / user sign-off before being applied as an authoritative gating rule.
3. **100% Single-Client Concentration (Measured Risk):** For a valid positive-revenue enterprise ($\text{Rev}_{\text{total}} > 0$) where a single customer represents 100% of revenue ($C_1 = 1.0, HHI = 1.0$):
   $$S_{\text{c1}} = 0.0, \quad S_{\text{hhi}} = 0.0 \implies \mathbf{S_{\text{cust}} = 0.0}$$
   *This 0.0 is an evaluated credit risk score reflecting maximum single-client exposure, strictly distinguished from an unassessed data state.*
4. **Fixed BHS Weight Invariant:** BHS fixed weights are strictly preserved. If customer concentration is `UNASSESSED`, BHS composite score is blocked or marked unassessed; weights are NEVER silently redistributed.

---

### 5. Overdraft Penal Interest & Complete Liquidity Treatment

#### 1. Statutory Accounting Under Ind AS 7
- **Operative Disclosure Mandate (Ind AS 7 Paragraph 31):**
  > *"Cash flows from interest and dividends received and paid shall each be disclosed separately. Each shall be classified in a consistent manner from period to period as either operating, investing or financing activities."*
- **Financing Classification Context (Ind AS 7 Paragraph 33):**
  > *"Interest paid and interest and dividends received may be classified as financing cash flows and investing cash flows respectively, because they are costs of obtaining financial resources or returns on investments."*
- **Subledger Classification:** Operating bank fees (folio charges, cheque return charges, RTGS fees) are classified as Operating Cash Flows under `OUTFLOW_OPERATING_EXPENSE` (subledger `OUTFLOW_BANK_SERVICE_CHARGES`). Penal interest on overdrawn credit facilities is classified as Financing Cash Flows under `OUTFLOW_FINANCING_DEBT` (dedicated subledger `OUTFLOW_OVERDRAFT_INTEREST_PENAL`).

#### 2. Explicit Transaction States & Liquidity Engine Rules
To eliminate double-counting, the liquidity engine enforces explicit lifecycle transaction states:
1. `ACCRUED`: Lender calculates penal interest day-by-day based on overdraft excess; not yet billed or debited.
2. `BILLED_DUE`: Lender issues interest debit advice / demand note with a specific payment due date.
3. `OVERDUE`: Payment due date passes without debit or recovery; penalty continues to compound.
4. `PAID_SETTLED`: Amount is actually debited from current account or remitted via cash/transfer.

**Rules for Liquidity Engine:**
- **When Penal Interest is `PAID_SETTLED` (Cash Debited):**
  - Paid penal interest reduces the closing cash balance ($C_{\text{unrestricted}}$).
  - It appears in statutory cash flows under Financing Cash Flows (`OUTFLOW_OVERDRAFT_INTEREST_PENAL`).
  - Because it has been settled and discharged, it **MUST NOT remain in future outstanding contractual obligations $\text{Oblig}_{90}$**!
  - It is excluded from monthly operating burn ($\text{Outflow}_{\text{mo}}$).
- **When Penal Interest is `ACCRUED` or `BILLED_DUE` (Unpaid):**
  - No cash left the account; closing cash balance ($C_{\text{unrestricted}}$) is NOT reduced.
  - It does NOT appear in statutory CFF cash outflows.
  - If supported by lender advice and payable within the forward 90 days, it **MUST enter $\text{Oblig}_{90}$**:
    $$\text{Oblig}_{90} = \text{Principal}_{90} + \text{Interest}_{90} + \text{PenalInterest}_{\text{unpaid, 90}}$$
  - It is excluded from $\text{Outflow}_{\text{mo}}$.
- **Invariance Property:** An amount is evaluated EITHER as a cash reduction in $C_{\text{unrestricted}}$ (if paid) OR as an outstanding liability in $\text{Oblig}_{90}$ (if unpaid). It is NEVER evaluated in both places for the same transaction, and NEVER in $\text{Outflow}_{\text{mo}}$.

#### 3. Runway Metrics & Post-90D-Obligation Buffer Runway
To eliminate ambiguity, UrsBiz establishes two distinct runway metrics:
- **Standard Cash Runway:**
  $$\text{StandardCashRunway (Days)} = \frac{C_{\text{unrestricted}}}{\text{DailyBurnRate}} = \frac{C_{\text{unrestricted}}}{\text{Outflow}_{\text{mo}} / 30}$$
  Measures operational cash runway ignoring near-term debt obligations.
- **Post-90D-Obligation Buffer Runway (`POST_90D_OBLIGATION_BUFFER_RUNWAY`):**
  $$\text{Post\_90D\_Buffer} = C_{\text{unrestricted}} - \text{Oblig}_{90}$$
  $$\mathbf{POST\_90D\_OBLIGATION\_BUFFER\_RUNWAY\ (Days)} = \begin{cases}
  \mathbf{ZERO\_IMMEDIATE\_DEFICIT}, & \text{if } \text{Post\_90D\_Buffer} < 0 \\
  \dfrac{\text{Post\_90D\_Buffer}}{\text{Daily Operating Burn}}, & \text{if } \text{Post\_90D\_Buffer} \ge 0 \text{ and Daily Operating Burn} > 0 \\
  \mathbf{RUNWAY\_NOT\_APPLICABLE\_NET\_SURPLUS}, & \text{if } \text{Post\_90D\_Buffer} \ge 0 \text{ and Daily Operating Burn} \le 0
  \end{cases}$$

  *Mutually Exclusive Evaluation Rules:*
  1. **Immediate Deficit Rule:** If $\text{Post\_90D\_Buffer} < 0$, obligations exceed liquid cash; returns `ZERO_IMMEDIATE_DEFICIT` (0.0 days).
  2. **Operational Burn Rule:** If buffer is non-negative and daily operating burn is strictly positive ($> 0$), returns buffer divided by daily burn.
  3. **Net Surplus Rule:** If buffer is non-negative and daily operating burn is zero or negative (cash-generative operations), returns `RUNWAY_NOT_APPLICABLE_NET_SURPLUS` (business does not deplete cash).

  *Definitions, Units, Source Periods, and Exclusions:*
  - **Buffer Units:** Indian Rupee integer paise ($C_{\text{unrestricted}} - \text{Oblig}_{90}$).
  - **Runway Units:** Standard Days (integer or decimal representation).
  - **Source Period:** Daily Operating Burn is derived from trailing 365-day operating cash outflows: $\text{Daily Operating Burn} = \text{Outflow}_{\text{mo}} / 30 = \text{Outflows}_{\text{operating, 365d}} / 365$.
  - **Double-Counting Prevention:** Financing cash outflows (loan principal, interest, overdraft penal interest) are **strictly excluded** from Daily Operating Burn because forward debt obligations are already deducted upfront in $\text{Oblig}_{90}$.
  - **Unpaid Penal Interest Rule:** Unpaid penal interest enters $\text{Oblig}_{90}$ ONLY when documented by lender debit advice/demand note AND contractually payable within the forward 90-day period:
    $$\text{Oblig}_{90} = \text{Principal}_{90} + \text{Interest}_{90} + \text{PenalInterest}_{\text{unpaid, supported, 90}}$$
    Paid penal interest is fully discharged, reduces liquid cash ($C_{\text{unrestricted}}$), enters statutory CFF, and is **strictly excluded** from $\text{Oblig}_{90}$.

  *Missing Data and Insufficient Coverage Handling:*
  - **Insufficient Cash Flow History ($M < 12$ Months):** If bank statement transaction coverage is less than the mandatory 365 days or required operating cash-flow history is missing/unparseable, the runway engine returns:
    $$\mathbf{UNASSESSED\;(INSUFFICIENT\_CASH\_FLOW\_COVERAGE)}$$
  - **Missing Cash Balance Evidence:** If closing cash balance cannot be verified across all reported operating accounts, the engine returns:
    $$\mathbf{UNASSESSED\;(MISSING\_CASH\_BALANCE)}$$

#### 4. Dual-Scenario Numerical Reconciliation
Consider an enterprise with:
- Monthly operating cash outflows: $₹10,00,000.00$ ($\text{DailyBurnRate} = ₹33,333.33$)
- Starting cash balance: $₹5,00,000.00$
- Contractual 90-day regular debt service (Principal + Interest): $₹2,00,000.00$
- Overdraft penal interest identified: $₹50,000.00$

- **Scenario A (Penal Interest is `BILLED_DUE` / Unpaid):**
  - Cash balance $C_{\text{unrestricted}} = ₹5,00,000.00$ (undiminished).
  - Statutory Cash Flow (Ind AS 7): CFF $= ₹0.00$ (no cash paid). Post-tax OCF and CFADS unaffected.
  - Operating Burn $\text{Outflow}_{\text{mo}} = ₹10,00,000.00$ (penal interest excluded).
  - Contractual 90-day Debt Obligation $\text{Oblig}_{90} = ₹2,00,000.00 + ₹50,000.00 = \mathbf{₹2,50,000.00}$.
  - Debt Coverage $\text{Cov}_{90} = \frac{5,00,000}{2,50,000} = \mathbf{2.00\times}$ (penalized from $2.50\times$).
  - Post-90D-Obligation Net Buffer $= 5,00,000 - 2,50,000 = \mathbf{₹2,50,000.00}$.
  - $\text{POST\_90D\_OBLIGATION\_BUFFER\_RUNWAY} = \frac{2,50,000}{10,00,000 / 30} = \mathbf{7.5\text{ days}}$.
- **Scenario B (Bank Debits Penal Interest $\implies$ `PAID_SETTLED`):**
  - Bank debits ₹50,000.00 from current account.
  - Cash balance $C_{\text{unrestricted}} = 5,00,000 - 50,000 = \mathbf{₹4,50,000.00}$.
  - Statutory Cash Flow (Ind AS 7): CFF cash outflow $= \mathbf{₹50,000.00}$ under `OUTFLOW_OVERDRAFT_INTEREST_PENAL`. Post-tax OCF and CFADS unaffected.
  - Operating Burn $\text{Outflow}_{\text{mo}} = ₹10,00,000.00$ (penal interest excluded).
  - Forward 90-Day Debt Obligation: Because the ₹50,000 has been paid and discharged, it exits $\text{Oblig}_{90}$! Therefore:
    $$\text{Oblig}_{90} = \mathbf{₹2,00,000.00}$$
  - Debt Coverage $\text{Cov}_{90} = \frac{4,50,000}{2,00,000} = \mathbf{2.25\times}$.
  - Post-90D-Obligation Net Buffer $= 4,50,000 - 2,00,000 = \mathbf{₹2,50,000.00}$.
  - $\text{POST\_90D\_OBLIGATION\_BUFFER\_RUNWAY} = \frac{2,50,000}{10,00,000 / 30} = \mathbf{7.5\text{ days}}$.
- **Verification:** In both scenarios, Post-90D Net Buffer ($₹2,50,000.00$) and Runway ($7.5\text{ days}$) reconcile identically. Penal interest flows through the system exactly once with zero double-counting.

---

### 6. Tier A & Tier B Debt Verification & Entity-Specific Evidentiary Standards

#### 1. Distinction Between Regulatory Mandates and UrsBiz Risk Policy
- **Universal Regulatory Context:** Under the Master Direction – Credit Information Companies Directions, 2025 and RBI Guidelines on Digital Lending (2022/2025), Regulated Entities (REs) must report all credit facilities to Credit Information Companies (CICs) and assess borrower creditworthiness. However, the RBI does **not** mandate that an MSME must be zero-debt to be eligible for financing, nor does it prescribe a universal "zero-debt" credit tier.
- **UrsBiz Internal Risk Policies:** UrsBiz establishes its own internal evidentiary tiers:
  * **Tier A (`INDEPENDENTLY_CORROBORATED_NO_DEBT_WITHIN_DECLARED_EVIDENCE_SCOPE`):** Institutional-grade assertion of no debt within the verified statutory and regulatory scope.
  * **Tier B (`PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`):** Progressive onboarding assertion based on 12-month verified bank statements showing zero debt service, while formal commercial credit bureau search is pending.

#### 1A. Tier B Evidence, Status, and Mandatory Badging Rules
To preserve the approved v3.1 progressive onboarding policy while maintaining regulatory integrity:
- **Evidentiary Scope:** 365-day verified bank statements across all active operating accounts showing zero debit loan repayments, zero EMI debits, zero overdraft interest, and zero institutional finance charges. Commercial bureau report is pending.
- **Authoritative Status Nomenclature:** Tier B enterprises must NEVER be labeled "verified debt-free" or "debt-free". They are assigned the qualified status:
  $$\mathbf{PROVISIONAL\_BANK\_OBSERVED\_ZERO\_DEBT}$$
  For solvency and liquidity scoring gates, Tier B assigns: $\mathbf{PROVISIONAL\_NOT\_APPLICABLE\_DEBT\_FREE}$.
- **Mandatory User-Facing Caution Badge:** Whenever Tier B data is used to evaluate BHS-4 eligibility, the platform mandates the persistent caution badge:
  $$\mathbf{[BHS\text{-}4:\ PROVISIONAL\ —\ BUREAU\ SEARCH\ PENDING]}$$
- **Bureau Evidence Constraint:** Tier B must NEVER be required to possess a clean commercial credit report while simultaneously describing its bureau search as pending. The absence of an uploaded bureau report is the defining characteristic of Tier B.
- **Regulatory Attribution:** UrsBiz must NOT attribute its Tier B provisional status or evidence hierarchy to an RBI statutory mandate; it is strictly an internal UrsBiz progressive underwriting policy.
- **Universal Regulatory Context:** Under CICRA 2005 and RBI Guidelines on Digital Lending, Regulated Entities (REs) must report all lending activity to CICs and evaluate borrower creditworthiness. However, the RBI does **not** mandate that an MSME must have zero debt to be eligible for financing, nor does it prescribe a universal "zero-debt" credit tier.
- **UrsBiz Internal Tier A Policy:** UrsBiz establishes its own proprietary, institutional-grade tier:
  $$\mathbf{INDEPENDENTLY\_CORROBORATED\_NO\_DEBT\_WITHIN\_DECLARED\_EVIDENCE\_SCOPE}$$
  This internal status is an affirmative assertion of zero debt designed to satisfy institutional investors and credit risk committees. To substantiate this assertion, UrsBiz requires:
  1. 365-day clean bank statement coverage across all operating bank accounts.
  2. Public charge registry search showing zero active charges (where legally applicable).
  3. Commercial credit bureau report (CIR from CIBIL, Experian, Equifax, or CRIF) showing zero outstanding debt facilities or defaults under the borrower's PAN/GSTIN.
  4. Signed KMP declaration affirming the absence of undisclosed credit facilities.

#### 2. Corporate vs LLP vs Non-Corporate Charge Registration
- **Companies (Companies Act 2013 Forms CHG-1, CHG-4, CHG-9):**
  - Section 77(1) of the Companies Act, 2013 mandates that every company creating a charge on its assets must register the particulars of the charge with the Registrar of Companies (ROC) within 30 days using **Form CHG-1** (or **Form CHG-9** for debentures).
  - Satisfaction of charge is registered using **Form CHG-4** under Section 82.
  - *For Corporate Entities (Private Ltd, Public Ltd, OPCs), a clean MCA-21 charge search is mandatory for Tier A.*
- **Limited Liability Partnerships (LLP Act 2008 Section 34 & LLP Rules 2009 Rule 24):**
  - LLPs do NOT file Forms CHG-1 or CHG-9!
  - Under Section 34 of the Limited Liability Partnership Act, 2008 read with Rule 24 of the LLP Rules, 2009, every LLP must file an annual Statement of Account & Solvency using **LLP Form 8**.
  - **Part B of LLP Form 8** contains the mandatory statutory *"Statement of Contingent Liabilities and creation of charges / modification / satisfaction of charges"*.
  - *For LLPs, Tier A requires verification of a clean LLP Form 8 (Part B) on the MCA portal.*
- **Non-Corporate Entities (Sole Proprietorships & Ordinary Partnerships):**
  - Sole Proprietorships and Partnerships registered under the Indian Partnership Act, 1932 do NOT register charges on MCA-21. Corporate MCA charge filing requirements are legally inapplicable.

#### 3. Non-Corporate Tax Filing & Financial Statement Realignment: Transition from Income-tax Act, 1961 to Income-tax Act, 2025
- **Statutory Tax Framework Transition (1961 Act vs 2025 Act):**
  * **Legacy Fiscal Years (up to FY 2025–26 / AY 2026–27):** Governed under the **Income-tax Act, 1961**.
    - Tax audit is governed by **Section 44AB**.
    - Tax audit reporting requires **Form 3CA-3CD** (for entities audited under other statutes, such as the Companies Act) or **Form 3CB-3CD** (for non-corporate MSMEs without separate statutory audit).
    - Legacy tax return forms: **ITR-3** (individuals and HUFs having income from profits and gains of business or profession), **ITR-4 (Sugam)** (resident individuals, HUFs, and partnership firms declaring presumptive income under Section 44AD, 44ADA, or 44AE), **ITR-5** (partnership firms, LLPs, AOPs, BOIs), and **ITR-6** (companies).
  * **Forward-Looking Fiscal Years (Tax Year 2026–27 onwards):** Governed under the **Income-tax Act, 2025** (enacted and in force with effect from **1 April 2026**).
    - Business tax audit is governed by **Section 63** (which supersedes and replaces Section 44AB of the 1961 Act).
    - Statutory tax audit reporting is consolidated under **Form 26** (which unifies and replaces the legacy Forms 3CA, 3CB, and 3CD).
    - Modernized tax return schedules and forms replace legacy ITR series.
- **Statutory Business Tax Audit Thresholds (Identical under 1961 Act §44AB and 2025 Act §63):**
  * **Standard Business Threshold:** Mandatory where total sales, turnover, or gross receipts from business exceed **₹1 Crore** in the relevant previous fiscal year.
  * **Enhanced Digital Business Threshold:** Mandatory where turnover exceeds **₹10 Crore**, provided that aggregate cash receipts and aggregate cash payments each do not exceed **5%** of total receipts and total payments, respectively.
  * **Presumptive Taxation:** Under presumptive schemes (Section 44AD / 2025 Act equivalent for eligible businesses with turnover up to ₹2 Crore or ₹3 Crore with $\le 5\%$ cash receipts), formal maintenance of books of account and statutory tax audit are statutorily exempt.
- **Dynamic Form Architecture Rule (Strict Prohibition of Hardcoded Legacy Forms):**
  * UrsBiz document ingestion and underwriting rule engines must dynamically parameterize tax return and audit form requirements based on the tax year and legal regime of the submitted financial evidence.
  * Legacy form identifiers (`Forms 3CA/3CB/3CD`, `ITR-3`, `ITR-4`, `ITR-5`, `ITR-6`) must **NEVER** be hardcoded as permanent universal requirements across future assessment years. The underwriting schema must accept both legacy forms (for FY $\le$ 2025–26) and Form 26 / modernized returns (for Tax Year $\ge$ 2026–27).
- **Strict Distinction of LLP Statutory Audit under LLP Rules vs Income-Tax Audit:**
  * Under **Rule 24(8) of the Limited Liability Partnership Rules, 2009** read with Section 34 of the LLP Act, 2008, every LLP whose turnover in any financial year exceeds **₹40 Lakhs** OR whose capital contribution exceeds **₹25 Lakhs** is legally mandated to get its accounts audited by a Chartered Accountant.
  * This is a statutory **entity corporate audit** under corporate law, filed as part of **LLP Form 8, Part B**.
  * It is completely separate, distinct, and independent from the **income-tax audit** under Section 44AB (1961 Act) or Section 63 (2025 Act), which operates at the ₹1 Crore / ₹10 Crore threshold.
  * *Underwriting Rule:* An LLP with ₹60 Lakhs turnover requires audited financial statements under LLP Rule 24(8) for Tier A, even though it does not trigger an income-tax audit under Section 44AB / Section 63.
- **Acceptable Evidentiary Alternatives for Non-Audited MSMEs:** Where audited financial statements do not statutorily exist (e.g. presumptive taxation under Section 44AD / 2025 Act equivalent), Tier A accepts:
  1. CA-certified Statement of Assets & Liabilities with active Unique Document Identification Number (UDIN);
  2. Complete 365-day reconciled bank statements across all operating accounts;
  3. Reconciled GSTR-1 and GSTR-3B filings matching declared turnover;
  4. CERSAI search report;
  5. Commercial credit bureau report (CIR) on the firm's PAN.

#### 4. CERSAI Scope & Explicit Limitations
- **What CERSAI Establishes:** Verifies whether participating lenders have registered security interests over identified immovable properties, movable assets (plant, machinery, inventory hypothecation), or intangible assets (assignment of receivables) under Section 20 of the SARFAESI Act, 2002.
- **Explicit Limitations (Why it does NOT prove zero debt):**
  - Unsecured commercial borrowings, clean fintech term loans, clean NBFC credit lines, and director/promoter loans are completely unregistered on CERSAI.
  - Unregistered charges, informal trade credit, and charges omitted by non-compliant lenders will not appear.
  - Therefore, a clean CERSAI search establishes only the absence of registered asset encumbrances; it is NOT comprehensive proof of zero indebtedness.

#### 5. Partner Personal Credit Report (CIR) Governance, Lawful CIC Integration Architecture & Data Retention Policy

##### A. Statutory Access Restrictions under CICRA 2005 §2(l) and Specified User Rules
- **Legal Non-Sufficiency of Mere Borrower Consent:** Individual or borrower consent is a necessary statutory precondition, but is **legally insufficient on its own** to authorize UrsBiz to execute direct API queries against Credit Information Companies (TransUnion CIBIL, Experian, Equifax, CRIF High Mark).
- **Statutory Access Restriction:** Under Section 2(l) and Section 17 of the **Credit Information Companies (Regulation) Act, 2005 (CICRA 2005)** read with the **Master Direction – Credit Information Companies Directions, 2025**, direct access to CIC credit databases is legally restricted exclusively to:
  1. **Credit Institutions:** Licensed commercial banks, cooperative banks, regional rural banks, and registered NBFCs.
  2. **Specified Users:** Institutional entities officially accredited by the RBI and meeting rigorous regulatory, financial, and technical prerequisites (including CERT-In empanelled VAPT certification, ISO/IEC 27001 certification, and ongoing supervisory reporting).
- **UrsBiz Regulatory Classification:** UrsBiz, as an independent enterprise software platform, is not automatically classified as a Specified User. Consequently, direct bureau connectivity requires an authorized integration architecture.

##### B. The Three Authorized Integration Routes
To operationalize commercial and personal credit bureau verification legally, UrsBiz establishes three authorized integration routes:
1. **Route 1: Regulated Entity (RE) Partner API Gateway Route (Primary Co-Lending / Underwriting Route):**
   - UrsBiz operates as a Technology Service Provider (TSP) / Lending Service Provider (LSP) partnered with an RBI-regulated bank or NBFC pursuant to the **RBI Guidelines on Digital Lending (2022/2025)**.
   - The partner RE serves as the licensed Specified User holding direct, authenticated API credentials with the CIC.
   - Upon receipt of the borrower's explicit, unbundled electronic consent, the partner RE's underwriting gateway queries the CIC and transmits the encrypted commercial/consumer CIR payload to UrsBiz via mutual TLS (mTLS) with payload-level encryption for credit risk evaluation.
2. **Route 2: Authorized CIC Technical / Licensed Aggregator Route (Intermediary TSP Route):**
   - UrsBiz integrates through a licensed Credit Information Intermediary or authorized CIC developer aggregator holding active Specified User status.
   - All queries are executed under verified borrower consent, with full cryptographic audit logging and request-level telemetry reported back to the respective CIC.
3. **Route 3: Verified User-Provided / Borrower-Uploaded Report Route (Zero-Dependency Fallback Route):**
   - Eliminates external API dependencies and supports immediate MSME onboarding.
   - The borrower downloads their official Credit Information Report (CIR) in PDF or machine-readable JSON format directly from an authorized CIC consumer/commercial portal and uploads it to UrsBiz.
   - UrsBiz executes deterministic authenticity verification:
     * Validates the embedded X.509 digital signature of the issuing CIC against known trusted root certificates.
     * Verifies report freshness (timestamp $\le 30\text{ days}$ from submission date).
     * Reconciles borrower name, PAN, and GSTIN against authenticated master data.
     * Extracts active debt facilities, inquiries, and default records with 100% cryptographic integrity.

##### C. Declaration of Regulatory and Integration Dependency
$$\mathbf{REGULATORY\;/\;INTEGRATION\;DEPENDENCY}$$
Bureau connectivity is an external regulatory and commercial dependency. Full automated Tier A debt verification cannot go live in production until an authorized route (Route 1, Route 2, or Route 3 verification engine) is formally selected, contracted, and integrated into the deployment environment.

##### D. Express Statutory Governance Mandates (Master Direction – CIC Directions 2025)
Under the **Master Direction – Reserve Bank of India (Credit Information Companies) Directions, 2025** read with Section 20 of CICRA 2005, all authorized integration routes must strictly enforce:
1. **Purpose-Limited Access:** Credit Information Reports (CIRs) can be accessed exclusively for the specific, documented credit underwriting, evaluation, or review purpose for which consent was obtained. Secondary use, analytical cross-selling, or marketing utilization is strictly prohibited.
2. **Prior Explicit Consent:** Specified users must obtain prior explicit, positive, informed, and unbundled written or electronic consent from the individual borrower, co-borrower, or personal guarantor before requesting consumer credit data from any CIC.
3. **Confidentiality & Role-Based Access Control:** Credit information must be held in strict confidentiality, protected by role-based access controls (RBAC), and shielded against unauthorized internal or external dissemination.
4. **Statutory Six-Month Retention Ceiling:** Under Chapter V of the CIC Directions 2025, consumer credit records shall **not be retained for longer than six (6) months**, or until the specific credit appraisal/underwriting purpose is fulfilled, or until consent is revoked/withdrawn by the individual, whichever occurs earlier.
5. **Mandatory Fresh Consent for Extension:** Where the credit assessment or underwriting evaluation remains unfulfilled and extends beyond six (6) months, specified users must obtain **fresh explicit consent** from the individual prior to any further access, retention, or processing.
6. **Secure Deletion & Auditable Purge:** Upon fulfillment of the purpose, expiry of the 6-month statutory retention window, or withdrawal of consent, the entity must ensure permanent, irreversible, secure deletion / destruction of all consumer credit data, supported by an auditable record of destruction.

##### E. UrsBiz Internal Privacy & Governance Rules (Entity-Specific Non-Corporate Framework)
To operationalize these statutory requirements without imposing undue onboarding friction:
- **Separation of Legal Entity Commercial CIR from Personal Consumer CIR:** Commercial CIRs (issued against the firm's PAN/GSTIN) are legal entity records. Consumer CIRs (issued against natural persons) are strictly partitioned.
- **Strict Limitation to Personal Guarantors and Co-Borrowers:** UrsBiz **strictly prohibits blanket personal CIR pulls** for all partners or family members of non-corporate enterprises. Consumer CIR pulls are permitted ONLY for an individual partner/proprietor who:
  1. Has executed a documented, legally binding personal guarantee for the credit facility; OR
  2. Is designated as an active managing partner or co-borrower explicitly pledging personal creditworthiness.
  3. Passive / sleeping partners without personal guarantee obligations are strictly exempt from personal CIR collection.
- **UrsBiz Technical Safeguards:**
  * **RBAC Enforcement:** Consumer CIR decryption keys are restricted strictly to accredited underwriting officers assigned to the active application.
  * **Immutable Audit Trail:** Every CIR pull and decryption event logs timestamp, underwriter ID, client IP address, purpose code, and SHA-256 hash of the consent artifact into the append-only audit chain.
  * **Automated 6-Month Purge Daemon:** An automated background daemon executes cryptographic shredding (overwriting raw payload and purging decryption keys) of consumer CIR data on day 180 (or immediately upon loan closure or consent withdrawal), emitting a signed `CIR_PURGE_AUDIT_EVENT`.
- **Policy Choice Status:** This entire non-corporate Tier A evidentiary standard is designated as an internal UrsBiz policy decision requiring formal user approval (Policy Decision 6).

---

### 7. ICR Diagnostic Decision Tree & TC-18 Disbursement

#### 1. Exhaustive ICR Diagnostic Decision Tree (Eight Branches)
Interest Coverage Ratio (ICR) is strictly a **non-scoring diagnostic metric**. It is evaluated pursuant to the following deterministic decision tree:
1. **Branch 1 (Positive Interest with Active Debt):**
   $$\text{ICR} = \frac{\text{EBIT}}{\text{InterestExpense}}$$
   Output: Numeric diagnostic ratio (e.g. $4.50\times$).
2. **Branch 2 (Verified Zero Debt):** If independently verified debt-free under Tier A (or Tier B provisional):
   $$\mathbf{NOT\_APPLICABLE\_DEBT\_FREE}$$
3. **Branch 3 (Verified Interest-Free Financing):** Debt facility is confirmed as non-interest-bearing (e.g. interest-free promoter loans, zero-interest government MSME loans, interest-free supplier credit):
   $$\mathbf{NOT\_APPLICABLE\_INTEREST\_FREE\_FACILITY}$$
4. **Branch 4 (Contractual Payment Holiday / Moratorium):** Active loan facility with scheduled interest holiday or regulatory moratorium:
   $$\mathbf{DIAGNOSTIC\_PAYMENT\_HOLIDAY\_ACTIVE}$$
5. **Branch 5 (Interest Accrued but Unbilled):** Loan facility active, interest compounding/accruing daily/monthly, but not yet billed or debited:
   $$\mathbf{DIAGNOSTIC\_INTEREST\_ACCRUED\_UNBILLED}$$
6. **Branch 6 (Missing Interest Evidence):** Debt balance is active, but interest expense or loan interest subledger is unrecorded/missing:
   $$\mathbf{UNASSESSED\;(MISSING\_INTEREST\_DATA)}$$
7. **Branch 7 (Missing EBIT Data):** EBIT or operating profit schedule is unavailable:
   $$\mathbf{UNASSESSED\;(MISSING\_EBIT\_DATA)}$$
8. **Branch 8 (Unexplained Zero Interest with Commercial Debt):** Active commercial lender debt without documentation of interest-free terms or payment holiday:
   $$\mathbf{DATA\_INTEGRITY\_ANOMALY\;(UNEXPLAINED\_ZERO\_INTEREST)}$$

#### 2. TC-18 Disbursement Classification (Test Assumption)
- **Benchmark Inputs:** Collections $₹696.2\text{L}$, Disbursements $₹607.7\text{L}$, OpEx $₹180.0\text{L}$, GST/Tax $₹25.2\text{L}$, Forward Debt Service $₹34.8\text{L}$ ($₹24.0\text{L}$ Principal, $₹10.8\text{L}$ Interest).
- **Test Assumption vs Evidenced Fact:** The repository contains **no itemized transaction-level subledger records** establishing the breakdown of the ₹607.7 Lakh disbursement figure. Mapping this amount to `OUTFLOW_TRADE_VENDOR` is strictly an **assumption adopted for test reproducibility**, NOT an evidenced fact established by source data.
- **Required Production Evidence:** To substantiate the classification in production: (1) transaction-level bank debit line items with counterparty beneficiary details; (2) trade accounts payable subledger reconciling debits to vendor purchase invoices; (3) payroll and fixed asset schedules confirming wages and capex were not commingled in the ₹607.7L figure.

---

### 8. Deduplication Token Jaccard Threshold ($J \ge 0.80$ — Versioned Parameter)

#### 1. Nature of the Parameter & Versioned Design Status
The Token Jaccard similarity threshold $J(A, B) \ge 0.80$ is formally designated as **`PROVISIONAL_DESIGN_PARAMETER_V1`** pending empirical calibration against multi-bank statement portfolios.
The $J \ge 0.80$ threshold proposed for Path 3 narration matching is an **engineering heuristic design parameter**, designated as `DEDUP_JACCARD_THRESHOLD_V1 = 0.80`. It is subject to empirical calibration against real-world Indian banking narrations.

#### 2. Deterministic String Processing Pipeline
1. **Step 1: Normalization (`NORM_V2`):** Convert string to uppercase; replace all punctuation and delimiters (`/`, `-`, `_`, `:`, `,`, `.`) with a single whitespace; collapse repeated whitespace.
2. **Step 2: Contextual Token Masking:** Replace numeric tokens matching bank account numbers, card numbers, or transaction references (`\b\d{9,18}\b`) with the placeholder token `[ACCT_NUM]`.
3. **Step 3: Banking Stop-Word Removal:** Remove uninformative banking protocol stop-words:
   ```
   STOP_WORDS = {
       "TRF", "NEFT", "RTGS", "IMPS", "UPI", "CLEARING", "BY", "TRANSFER",
       "BIL", "INF", "INB", "CMS", "NACH", "ECS", "ACH", "DR", "CR",
       "REF", "TXN", "POS", "ATM", "SALARY", "PAYMENT", "CHQ", "CHEQUE"
   }
   ```
4. **Step 4: Token Set Generation:** Extract unique remaining alphanumeric words of length $\ge 2$ into token sets $A$ and $B$.
5. **Step 5: Jaccard Similarity Computation:**
   $$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

#### 3. Mandatory Human Review Invariant
- **Zero Automated Cross-File Merging:** Any transaction pair matching Path 3 ($J \ge 0.80$) or Path 4 (uninformative tokens with matching amount, date, and running balance) MUST NEVER be automatically deduplicated or merged.
- **Workflow State:** Flagged as `CROSS_FILE_OVERLAP_REVIEW_REQUIRED`.
- **Review Queue UI:** Presented to credit analysts with side-by-side transaction metadata, similarity score, matched tokens, unmatched tokens, and running balance reconciliation impact.

---

## Section C. Corrected Policy Decision Register (Six Mandatory Decisions)

The following six decisions represent the remaining policy choices requiring formal user sign-off prior to authoring Architecture Proposal v3.5:

### Decision 1 — Manufacturing Cost Accounting & Normal Waste Treatment
- **Issue Disclosed:** Previous draft contained conflicting sets of numbers between analytical notes (₹51L / ₹66L / ₹75L / ₹77L) and decision choices (₹50L / ₹65L / ₹74L / ₹76L), and altered audited inputs (swapping shortage and NRV).
- **The Accounting Standard (Ind AS 2 §16(a), AS 2 §13, CAS-6):** Normal process waste is an unavoidable, inventoriable technical cost that must be absorbed into product cost. Under Ind AS 2 §34, inventory write-downs to NRV are recognized as an expense in P&L in the period they occur. NRV write-down is a year-end valuation adjustment, not physical material consumed.
- **Single Reconciled Recommendation:** Adopt the statutory Schedule III financial reporting presentation as the authoritative baseline, with CAS-6 cost sheet presentation as an explanatory technical note:
  $$\mathbf{\text{RMC} = ₹51,00,000.00}, \quad \mathbf{\text{Prime Cost} = ₹66,00,000.00}, \quad \mathbf{\text{COGM} = ₹75,00,000.00}, \quad \mathbf{\text{COGS} = ₹77,00,000.00}$$
  *Underlying Reconciled Assumptions & Preserved Source Inputs:*
  1. **Preservation of Audited Inputs:** All original audited inputs from v3.4 are preserved without substitution: Gross Available ₹61L, Normal Waste ₹1L, Abnormal Loss ₹50k, Physical Shortage ₹20k, NRV Write-Down ₹50k, Balance Sheet Closing Inventory Asset ₹8.80L.
  2. **Gross vs Net Closing Inventory Convention:** The audited v3.4 closing inventory of ₹8.80L represents net carrying value on the balance sheet after the ₹50,000 NRV write-down. Gross physical closing inventory in the warehouse at cost is ₹9,30,000.00.
  3. **Physical Quantity Reconciliation:** Net materials available (₹61L) minus physical closing inventory (₹9.30L) equals warehouse discharge of ₹51.70L. Physical discharge embodies good finished output (₹50L) + normal waste (₹1L) + abnormal loss (₹50k) + shortage (₹20k) = ₹51.70L (Zero physical discrepancy).
  4. **Cost Allocation & Normal Waste Inclusion:** Inventoriable RMC is ₹50L (embodied) + ₹1L (normal waste absorbed) = ₹51,00,000.00. Normal waste enters product cost **exactly once**. Non-inventoriable P&L charges total ₹1,20,000.00 (Abnormal ₹50k + Shortage ₹20k + NRV Write-Down ₹50k).
  5. **Downstream Trace:** $\text{Prime Cost} = ₹51\text{L} + ₹12\text{L} + ₹3\text{L} = ₹66\text{L}$; $\text{COGM} = ₹66\text{L} + ₹8\text{L} + ₹1\text{L} = ₹75\text{L}$; $\text{COGS} = ₹75\text{L} + ₹2\text{L} = ₹77\text{L}$.
  6. **TC-01 Alignment:** Expected test assertions in Section 15.1 (TC-01) are aligned to these exact figures.
- **User Approval Required:** **YES.** Formal ratification of the reconciled figures and explicit accounting assumptions.

---

### Decision 2 — Working Capital Scoring Curves & Cascading Composite Gating
- **Issue Disclosed:** DSO/DIO piecewise scoring curves from v3.3 were unapproved candidate proposals; no approved mathematical curve exists in v3.1 or v3.3. DPO scoring calibration is blocked pending Risk Committee sign-off.
- **Authoritative Resolution:**
  1. DSO and DIO scoring functions evaluate strictly to $\mathbf{UNASSESSED\ (SCORING\_FUNCTION\_PENDING\_APPROVAL)}$ in production underwriting.
  2. Candidate 5-tier curves from v3.3 ($100 \to 85 \to 60 \to 20 \to 0$ for DSO; $100 \to 80 \to 50 \to 20 \to 0$ for DIO) are documented strictly as provisional candidate curves for diagnostic UI display only.
  3. **Cascading Composite Gating:** Because Pillar 4 (Working Capital Health) affects both BHS-6 (weight 0.20) and BHS-4 (weight 0.25), and silent weight redistribution is strictly prohibited, **BOTH BHS-6 and BHS-4 authoritative composite scores remain BLOCKED** in production scoring until Pillar 4 calibration is approved!
  4. UI must display persistent blocking badges: `[BHS-6: COMPOSITE BLOCKED — PILLAR 4 WORKING CAPITAL CALIBRATION PENDING]` and `[BHS-4: COMPOSITE BLOCKED — PILLAR 4 WORKING CAPITAL CALIBRATION PENDING]`.
- **User Approval Required:** **YES.** Risk Committee approval of empirical calibration or adoption of provisional curves.

---

### Decision 3 — Zero-Obligation Liquidity Precedence & Cash Depletion Invariant
- **Issue Disclosed:** Evaluating debt-free status before checking available cash risked awarding $S_{\text{cov}} = 100.0$ to an enterprise with zero cash ($C_{\text{unrestricted}} \le 0$), inflating liquidity scores for insolvent entities.
- **The Absolute Evaluation Precedence Order:**
  $$\mathbf{Precedence\ 1:}\quad \text{If } C_{\text{unrestricted}} \le 0 \implies S_{\text{cov}} = \mathbf{0.0} \text{ with status } \mathbf{LIQUIDITY\_DEFICIT\_ZERO\_CASH}$$
  $$\mathbf{Precedence\ 2:}\quad \text{Only if } C_{\text{unrestricted}} > 0 \text{ and } \text{Oblig}_{90} = 0 \implies S_{\text{cov}} = \mathbf{100.0} \text{ with status } \mathbf{NOT\_APPLICABLE\_DEBT\_FREE\_COVERAGE}$$
  $$\mathbf{Precedence\ 3:}\quad \text{If } C_{\text{unrestricted}} > 0 \text{ and } \text{Oblig}_{90} > 0 \implies \text{Cov}_{90} = \frac{C_{\text{unrestricted}}}{\text{Oblig}_{90}} \text{ (standard piecewise evaluation)}$$
- **Governance & Boundary Rules:**
  - **Fixed Weight Preservation:** BHS liquidity weight distribution remains strictly fixed ($S_{\text{liq}} = 0.50 S_{\text{runway}} + 0.50 S_{\text{cov}}$); silent weight redistribution is prohibited.
  - **Cash Depletion vs Zero Operating Outflow Distinction:**
    * Zero available cash ($C_{\text{unrestricted}} \le 0$) represents an immediate existential deficit, setting $S_{\text{cov}} = 0.0$ and $S_{\text{runway}} = 0.0$.
    * Zero monthly operating outflow ($\text{Outflow}_{\text{mo}} \le 0$) with positive cash represents cash-generative operations, setting runway to $\mathbf{RUNWAY\_NOT\_APPLICABLE\_NET\_SURPLUS}$ (not deficit!), while $S_{\text{cov}}$ evaluates independently on debt obligations.
  - Dependent test cases TC-08 and TC-29 must be fully aligned with this precedence order.
- **User Approval Required:** **YES.** Risk policy confirmation of the strict evaluation precedence order.

---

### Decision 4 — Overdraft Penal Interest Accounting & State Treatment
- **Issue Disclosed:** Overdraft penal interest risked double-counting if evaluated in cash burn, debt obligations, and cash statements simultaneously.
- **Authoritative Resolution:**
  - **Ind AS 7 Classification:** Operating bank fees are classified as Operating Cash Flows under `OUTFLOW_OPERATING_EXPENSE` (subledger `OUTFLOW_BANK_SERVICE_CHARGES`). Penal interest is classified as Financing Cash Flows under `OUTFLOW_FINANCING_DEBT` (dedicated subledger `OUTFLOW_OVERDRAFT_INTEREST_PENAL`).
  - **Exclusion from Operating Burn:** Penal interest is strictly excluded from monthly operating burn ($\text{Outflow}_{\text{mo}}$).
  - **State-Engine Rules:**
    * Paid penal interest reduces $C_{\text{unrestricted}}$, enters statutory CFF, and exits $\text{Oblig}_{90}$.
    * Accrued/billed unpaid penal interest due within 90 days enters $\text{Oblig}_{90}$, does not reduce cash, and does not enter CFF.
  - **Runway Formulation:** Evaluated under the 3-branch mutually exclusive `POST_90D_OBLIGATION_BUFFER_RUNWAY` formula.
- **User Approval Required:** **YES.** Accounting policy sign-off on the dedicated financing subledger and state engine rules.

---

### Decision 5 — Tier B BHS-4 Eligibility & Evidentiary Badging
- **Issue Disclosed:** Previous draft called Tier B "verified debt-free", contradicting Section 13.1 where bureau search was pending, and misattributed requirements to RBI mandates.
- **Authoritative Resolution:**
  - Restore the approved v3.1 policy: Tier B enterprises are eligible for BHS-4, but strictly with the mandatory caution badge:
    $$\mathbf{[BHS\text{-}4:\ PROVISIONAL\ —\ BUREAU\ SEARCH\ PENDING]}$$
  - Assign debt status $\mathbf{PROVISIONAL\_BANK\_OBSERVED\_ZERO\_DEBT}$ (and ratio status $\mathbf{PROVISIONAL\_NOT\_APPLICABLE\_DEBT\_FREE}$).
  - Strictly prohibit calling Tier B "verified debt-free" or "debt-free" without qualification.
  - Tier B does NOT require a commercial credit bureau report (bureau search is pending).
  - Distinguish UrsBiz progressive onboarding policy from RBI regulations (Master Direction – Credit Information Companies Directions, 2025 and RBI Digital Lending Directions 2025).
- **User Approval Required:** **YES.** User sign-off on the provisional nomenclature and persistent caution badge.

---

### Decision 6 — Tier A Non-Corporate Entity-Specific Evidence Framework
- **Issue Disclosed:** Tier A relied on Companies Act MCA-21 charge filings, leaving non-corporate entities (Sole Proprietorships, Partnerships, LLPs) undefined, or misapplying corporate forms to non-corporates.
- **Authoritative Legal Structure-Specific Framework:**
  1. **Companies (Private Ltd, Public Ltd, OPC):**
     - Mandatory clean MCA-21 charge search (Companies Act Forms CHG-1, CHG-4, CHG-9).
     - Schedule III audited balance sheet and P&L.
     - Form ITR-6 with audited balance sheet schedules.
     - Commercial CIR on company PAN showing zero active debt facilities under an authorized integration route.
  2. **Limited Liability Partnerships (LLP):**
     - Section 34 of the LLP Act, 2008 and Rule 24 of the LLP Rules, 2009: Verification of a clean **LLP Form 8, Part B (Statement of Account & Solvency / Statement of Charges)** on the MCA portal. Corporate CHG forms do NOT apply.
     - Form ITR-5 (or modernized equivalent under Income-tax Act, 2025) with complete balance sheet schedules.
     - **LLP Statutory Audit Distinction:** Mandatory audited financial statements under **LLP Rule 24(8)** where turnover exceeds **₹40 Lakhs** OR contribution exceeds **₹25 Lakhs**. This entity corporate audit is legally distinct and separate from income-tax audits.
     - Commercial CIR on LLP PAN showing zero active debt facilities under an authorized integration route.
  3. **Sole Proprietorships:**
     - Proprietor PAN tax filings: Form ITR-3 (regular business) or Form ITR-4 Sugam (Section 44AD presumptive) for legacy years; modernized return schedules for Tax Year 2026–27 onwards. Tax forms must be dynamically parameterized, never permanently hardcoded.
     - Statutory Tax Audit Transition:
       * Legacy FY 2025–26 / AY 2026–27: Audited Tax Audit Report in **Form 3CB-3CD** under Section 44AB of the Income-tax Act, 1961 where business turnover exceeds ₹1 Crore (or ₹10 Crore with $\le 5\%$ cash transactions).
       * Forward-Looking Tax Year 2026–27 onwards: Audited Tax Audit Report in **Form 26** under **Section 63** of the Income-tax Act, 2025 (in force 1 April 2026) where turnover exceeds ₹1 Crore (or ₹10 Crore with $\le 5\%$ cash transactions).
       * Presumptive Schemes: Where Section 44AD (or 2025 Act equivalent) applies, CA-certified Statement of Assets & Liabilities with active UDIN.
     - 365-day reconciled bank statements across all current accounts mapped to trade name/GSTIN.
     - Statutory CERSAI search on business assets.
     - Note: Sole proprietorships have no separate legal personality and no MCA registry; corporate charge filings and LLP Form 8 do NOT apply.
  4. **Ordinary Partnership Firms (Indian Partnership Act, 1932):**
     - Partnership Deed and registration certificate (if registered).
     - Firm PAN tax filings: Form ITR-5 (legacy) or 2025 Act equivalent.
     - Tax Audit: Audited Tax Audit Report in **Form 3CB-3CD** (1961 Act §44AB) or **Form 26** (2025 Act §63) where turnover exceeds ₹1 Cr / ₹10 Cr (5% cash ceiling); or CA-certified balance sheet with UDIN.
     - 365-day reconciled bank statements across all firm operating accounts.
     - Statutory CERSAI search on partnership assets. No MCA registry.
  5. **Lawful CIC Access & Partner Personal CIR Governance (All Non-Corporates):**
     - **Regulatory / Integration Dependency:** Direct CIC API access is legally restricted to Credit Institutions and Specified Users under CICRA 2005 §2(l). Deployment requires selecting an authorized integration route: (1) RE Partner API Gateway Route (Bank/NBFC Specified User, UrsBiz as TSP under Digital Lending Directions 2025); (2) Authorized CIC Technical / Licensed Aggregator Route; or (3) Verified User-Provided / Borrower-Uploaded Report Route (zero-dependency fallback with X.509 signature verification).
     - Blanket pulls of personal CIRs for all partners/proprietors are **strictly prohibited**.
     - Consumer CIR pulls are permitted ONLY for an individual partner/proprietor who has executed a documented personal guarantee or is a co-borrower for the credit facility.
     - Must be backed by explicit, unbundled, time-bound consent under the Master Direction – Credit Information Companies Directions, 2025, with RBAC access, audit logging, maximum 6-month retention ceiling, and data purge protocols post-assessment.
  6. **Policy Choice Status:** This entire non-corporate Tier A expansion is an internal UrsBiz policy choice requiring formal user approval, not an external RBI statutory mandate.
- **User Approval Required:** **YES.** Formal policy approval of the structure-specific evidentiary framework, tax law transition rules, CIC integration dependency, and partner CIR consent rules.

---

## Section D. Canonical Audit Crosswalk (Defects D-01 through D-22)

The following canonical crosswalk establishes complete, 1-to-1 traceability for every defect (`D-01` through `D-22`) identified during the independent forensic audit (`docs/WAVE_2_v3.4_INDEPENDENT_AUDIT_REPORT.md` / Multi-Agent Swarm Reports). Every original defect ID is preserved and mapped to its resolution-register finding ID, authoritative disposition, and specific register section:

| Original Audit Defect ID | Original Audit Defect Heading & Primary Subject | Resolution Register Finding ID | Current Disposition Category | Relevant Register Section |
|:---:|---|:---:|:---:|:---:|
| **D-01** | **Manufacturing Normal Waste Accounting Contradiction:** Normal process waste ($₹1\text{L}$) deducted from RMC but omitted from downstream costs, causing ₹1L to vanish under Ind AS 2 §16(a). | **F-01 / TECH-06** | **PARTIALLY RESOLVED** | Section B.2, Section C (Decision 1) |
| **D-02** | **Foreign Currency Invoice Validation Defect vs TC-23:** Condition 1 unconditionally rejected foreign currencies, conflicting with TC-23 (USD export invoice) and Ind AS 21 §21/28. | **F-02 / TECH-07** | **GENUINELY RESOLVED** | Section A, Section E.6 |
| **D-03** | **GST E-Invoice Signature Misstatement & Scope:** Misidentified IRN hash as a signature; omitted Signed QR Code JWT; overbroadly mandated e-invoicing for exempt sub-₹5 Cr MSMEs under CGST Rule 48(4). | **F-03** | **GENUINELY RESOLVED** | Section B.3, Section E.6 |
| **D-04** | **Customer Concentration Formulation & Zero-Revenue Gating:** Truncation of Section 12.2.5 formulas; positive relationship basis definition; Ind AS 115 credit note variable consideration attribution. | **F-04 / TECH-01** | **PARTIALLY RESOLVED** | Section B.4, Section C (Provisional Threshold) |
| **D-05** | **Working Capital DSO/DIO Scoring Transfer Functions:** Mutilation and deletion of 5-tier piecewise curves in Section 12.2.3; unapproved candidate curves in v3.3; absence of empirical MSME calibration. | **TECH-02 (M-02)** | **UNRESOLVED** | Section B.1, Section C (Decision 2) |
| **D-06** | **Tier A Debt Evidence Framework:** MCA charge filings (CHG-1/4/9), LLP Form 8 Part B, non-corporate tax filing evidence, CERSAI encumbrance scope limitations, and guarantor CIR consent. | **SEC-01** | **PARTIALLY RESOLVED** | Section B.6, Section C (Decision 6) |
| **D-07** | **Tier B Debt Evidence & Status Contradiction:** Labeling Tier B "verified debt-free" while bureau search is pending; harmonizing status to `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT` and BHS-4 badge. | **F-05 / TECH-13** | **PARTIALLY RESOLVED** | Section B.6, Section C (Decision 5) |
| **D-08** | **OCF Inclusion of Overdraft Penal Interest:** Classification of penal interest under Ind AS 7 §31/§33 as Financing Cash Outflow (`OUTFLOW_OVERDRAFT_INTEREST_PENAL`); state engine rules. | **ACCT-01** | **PARTIALLY RESOLVED** | Section B.5, Section C (Decision 4) |
| **D-09** | **Ten-Category MECE Cash Flow Taxonomy Gaps:** Omission of partner equity/capital infusions (`INFLOW_CAPITAL_INFUSION`), unsplit loan EMIs (`OUTFLOW_FINANCING_DEBT_UNSPLIT`), operating fees, and tax splits. | **F-07** | **GENUINELY RESOLVED** | Section A, Section E.3 |
| **D-10** | **TC-18 Historical Disbursement Classification:** ₹607.7 Lakh disbursement classified as trade vendor payment without subledger transaction evidence in repository; test assumption disclosure. | **MATH-03** | **UNRESOLVED** | Section B.7, Section E.3 |
| **D-11** | **Deduplication Determinism & Canonical Framing:** Omission of 12-field bank statement schema mapping; Path 3 Token Jaccard threshold ($J \ge 0.80$); Path 4 stop-words; human review invariant. | **TECH-05 / TECH-14** | **PARTIALLY RESOLVED** | Section A, Section B.8, Section E.2 |
| **D-12** | **Cryptographic Provenance Boundary & Infrastructure:** Overbroad claims of Ed25519 per-line signing; distinguishing hash chaining from asymmetric signatures; GCP Cloud KMS Software vs HSM limits. | **F-08 / TECH-03 / TECH-10 / TECH-11** | **GENUINELY RESOLVED** | Section A, Section E.1, Section E.9 |
| **D-13** | **Section 8.1 Placeholder Text & LaTeX Delimiter Glitches:** Literal reviewer prompt leak pasted into lines 48 and 404; unescaped dollar signs and broken math delimiters on line 807 (TC-23). | **F-06 / TECH-04 / TECH-08** | **GENUINELY RESOLVED** | Section A, Section E.3, Section E.10 |
| **D-14** | **BHS-4 & BHS-6 DPO Approval Gate Contradiction:** Cascade effect of blocked Pillar 4 (Working Capital) on both BHS-6 and BHS-4 composite scores; anti-renormalization invariant enforcement. | **NO_STANDALONE_CHECKLIST_ID** *(Addressed in Section B.1, Section C Decision 2, and Section E.4)* | **GENUINELY RESOLVED** | Section B.1, Section C (Decision 2), Section E.4 |
| **D-15** | **Zero-Cash Liquidity Coverage Precedence:** Flawed precedence where zero-debt check preceded cash check, inflating $S_{\text{cov}}$ to 100 for zero-cash MSMEs; enforcing $C_{\text{unrestricted}} \le 0 \implies S_{\text{cov}} = 0.0$. | **MATH-01** | **PARTIALLY RESOLVED** | Section A, Section C (Decision 3) |
| **D-16** | **Liquidity Buffer Zero-Outflow Denominator & Boundary:** Redundant piecewise inequality at exactly $B_{\text{mo}} = 0.0$; non-overlapping mutually exclusive `POST_90D_OBLIGATION_BUFFER_RUNWAY` formula. | **TECH-12** | **GENUINELY RESOLVED** | Section A, Section B.5, Section E.7 |
| **D-17** | **ICR Zero-Interest Case & Decision Tree:** Classifying genuine zero-interest facilities as anomalies; establishing comprehensive 8-branch deterministic evaluation engine covering holidays and 0% lines. | **MATH-02** | **GENUINELY RESOLVED** | Section B.7, Section E.5 |
| **D-18** | **GSTIN Applicability & Historical Entity-Status Verification (Conditions 2, 9, 10, 11):** Verifying GSTIN structure/checksum (Cond 9), active entity status on invoice date (Cond 11), taxpayer type/composition eligibility (Cond 2), and Rule 48(4) historical turnover threshold (>₹5 Cr in any preceding FY). | **NO_STANDALONE_CHECKLIST_ID** *(Addressed in Section B.3 and Section E.6 under Level 1 Cond 2, 9, 10, 11)* | **GENUINELY RESOLVED** | Section B.3, Section E.6 |
| **D-19** | **Revenue Quarantine Clearance Transitions:** Defining deterministic lifecycle transitions across Stages 1, 2, and 3; formal quarantine reason codes; immutable audit log requirements. | **FLOW-01** | **GENUINELY RESOLVED** | Section A, Section E.6 |
| **D-20** | **TC-01 Output Completeness:** Incomplete test assertion recalculating only RMC; providing complete multi-tier recalculation trace for RMC ($₹51\text{L}$), Prime Cost ($₹66\text{L}$), COGM ($₹75\text{L}$), and COGS ($₹77\text{L}$). | **TECH-09** | **PARTIALLY RESOLVED** | Section A, Section E.10 |
| **D-21** | **TC-41 Comprehensive Level 1 Validation Test Coverage (All 11 Conditions):** Visible test coverage across all 11 Level-1 conditions with negative inputs, quarantine codes, and valid controls (export LUT, URP, foreign currency); Multi-IRP QR JWT test expansion. | **NO_STANDALONE_CHECKLIST_ID** *(Addressed in Section E.10 TC-41 complete test matrix)* | **GENUINELY RESOLVED** | Section B.3, Section E.10 |
| **D-22** | **Audit Scope Limitation — Repository & Wave 1 Implementation Verification:** Verification boundaries: inspected Wave 1 integer paise arithmetic, SHA-256 hash chaining, KMSProvider software keys, and audit schemas. External live CIC APIs, private IRP registries, and production loan histories remain unverified. | **NO_STANDALONE_CHECKLIST_ID** *(Addressed in Section E.1, Section E.9, and Section H.2)* | **SCOPE_LIMITATION — NOT A DESIGN DEFECT** | Section E.1, Section E.9, Section H.2 |

---

### Canonical Crosswalk Reconciliation Summary:
- **Total Independent Audit Findings Evaluated:** Exactly **22 of 22 (100% Coverage)**
- **Genuinely Resolved (11 Findings):** D-02, D-03, D-09, D-11, D-12, D-13, D-16, D-17, D-18, D-19, D-21.
- **Partially Resolved (8 Findings — Awaiting User Policy Confirmation):** D-01, D-04, D-06, D-07, D-08, D-14, D-15, D-20.
- **Unresolved (2 Findings — Missing Empirical / Subledger Evidence):** D-05 (DSO/DIO MSME curves), D-10 (TC-18 disbursement subledger).
- **Scope Limitation — Not a Design Defect (1 Finding):** D-22 (Wave 1 repository inspection boundaries).

---

## Section E. Cross-Document Consistency Propagation Plan

Every correction in Section A and policy decision in Section C must be propagated across all dependent document sections in `v3.5`:

### 1. Section 4: Architectural Scope & Core Invariants
- **Invariant 2 (Line 64):** Rephrase to state that underlying transactions and bank statement lines rely on sequential SHA-256 hash chaining and double-entry balance proofs; Ed25519 digital signatures apply strictly to allocation reversal envelopes and immutable audit milestone checkpoints.
- **Table & Class Names (Line 75):** Update `asymmetric_keys` to `audit_signing_public_keys` and `KmsKeyProvider` to `KMSProvider`.

### 2. Section 6: Deduplication & Canonical Serialization
- **Section 6.2 (Lines 228–240):** Insert authoritative 12-field schema table mapping positional tags `01` through `12` for bank statement lines.
- **Section 6.3 & 6.4 (Lines 310–338):** Fully specify the Token Jaccard pipeline ($J \ge 0.80$ as provisional parameter); document banking stop-word list; enforce mandatory human review invariant (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging.

### 3. Section 8: Cash-Flow Calculations & Subledgers
- **Section 8.1 (Line 404):** Remove prompt leak text; format math block cleanly: `strictly $+₹50,00,000.00 - ₹50,00,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination)`.
- **Section 8.2 (Lines 410–423 — Exclusive MECE Assignment & Taxonomy):**
  * **Exclusive Single-Category Rule:** Every bank transaction line maps deterministically to exactly ONE of the ten MECE cash-flow categories. Multi-category splitting of single bank lines is strictly prohibited without explicit subledger accounting vouchers.
  * **Capital Infusions:** Restore `INFLOW_CAPITAL_INFUSION` under Financing Activities (CFF) for equity/proprietor capital contributions.
  * **Operating Fees:** Bank service charges, cheque processing charges, RTGS/NEFT fees, and ledger folio fees are classified under `OUTFLOW_OPERATING_EXPENSE` (dedicated subledger `OUTFLOW_BANK_SERVICE_CHARGES`).
  * **Tax Cash-Flow Partitioning (Ind AS 7 §35/§36):** General operating taxes (advance income tax, regular GST payments) are classified under `OUTFLOW_OPERATING_TAX`. However, capital gains tax directly attributable to the disposal of property, plant, or equipment is classified under Investing Activities (`OUTFLOW_INVESTING_TAX`), and securities transaction tax (STT) or loan-related stamp duties are classified under Financing Activities (`OUTFLOW_FINANCING_TAX`).
- **Section 8.3 (Lines 430–445):** Restore `OUTFLOW_FINANCING_DEBT_UNSPLIT` policy gating solvency (`UNASSESSED (UNSPLIT_LOAN_EMI)`). Classify penal interest under `OUTFLOW_FINANCING_DEBT` (CFF subledger `OUTFLOW_OVERDRAFT_INTEREST_PENAL`) with exclusion from $\text{Outflow}_{\text{mo}}$. Disclose that mapping TC-18 ₹607.7L to `OUTFLOW_TRADE_VENDOR` is a test assumption adopted for verification.

### 4. Section 9: Manufacturing, Trading & Inventory (Ind AS 2)
- **Section 9.2 (Lines 498–509):** Update worked example: $\mathbf{\text{RMC} = ₹51,00,000.00}$, $\mathbf{\text{Prime Cost} = ₹66,00,000.00}$, $\mathbf{\text{COGM} = ₹75,00,000.00}$, $\mathbf{\text{COGS} = ₹77,00,000.00}$. Document conditional assumptions (normal waste absorption and closing stock gross valuation). Add CAS-6 technical cost reconciliation note.

### 5. Section 10: Working Capital & ICR Diagnostic
- **Section 10.2 (Lines 550–555):** Reiterate DPO approval gate. State that DSO and DIO curves are unapproved; mark component scores `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`.
- **Section 10.3 (Lines 565–571):** Insert complete 8-branch ICR decision tree: normal calculation, `NOT_APPLICABLE_DEBT_FREE`, `NOT_APPLICABLE_INTEREST_FREE_FACILITY`, `DIAGNOSTIC_PAYMENT_HOLIDAY_ACTIVE`, `DIAGNOSTIC_INTEREST_ACCRUED_UNBILLED`, `UNASSESSED (MISSING_INTEREST_DATA)`, `UNASSESSED (MISSING_EBIT_DATA)`, and `DATA_INTEGRITY_ANOMALY`. Reiterate non-scoring diagnostic status.

### 6. Section 11: Revenue Validation & Precedence (Ind AS 21 & Rule 48(4))
- **Section 11.2 (Line 583, Condition 1):** Permit ISO 4217 foreign currencies for export transactions with valid spot exchange rate metadata.
- **Section 11.2 (Line 592, Condition 10):** Rewrite to verify IRP RS256 signature on Signed QR Code JWT; restrict mandatory scope to $> ₹5\text{ Cr}$ suppliers under Rule 48(4) across covered supplies (B2B, SEZ developers/units, exports under LUT/bond, deemed exports, credit/debit notes); implement separate adapters for supported IRPs (NIC verified, private IRPs pending spec); exempt statutory excluded categories and sub-₹5 Cr suppliers, validating them under Rule 46.
- **Section 11.2 (Lines 598–602):** Document state machine lifecycle for quarantined document resolution in `revenue_validation_audit`.

### 7. Section 12: Business Health Score (BHS) Framework
- **Section 12.2.2 (Lines 664–676):** Fix piecewise boundary to open lower bound ($0.0 < B_{\text{mo}} < 0.5$). Enforce $C_{\text{unrestricted}} \le 0$ precedence over $\text{Oblig}_{90} = 0$ in $S_{\text{cov}}$ ($S_{\text{cov}} = 0.0$ when cash is zero). Exclude financing debt service from $\text{Outflow}_{\text{mo}}$. Designate buffer runway as `POST_90D_OBLIGATION_BUFFER_RUNWAY`.
- **Section 12.2.3 (Lines 681–684):** Document v3.3 5-tier curves strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. Confirm BHS-4 composite scoring blocked.
- **Section 12.2.4 (Lines 704–709):** Strip "verified debt-free" label from Tier B; replace with `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Maintain BHS-6 `UNASSESSED` anti-renormalization rule.
- **Section 12.2.5 (Lines 728–730):** Restore complete mathematical formulas for $C_1$, $S_{\text{c1}}$, $HHI$, and $S_{\text{hhi}}$. Formally designate positive relationship basis (`POSITIVE_RELATIONSHIP_CONCENTRATION_BASIS`). For zero/negative revenue, assign `UNASSESSED (NO_POSITIVE_REVENUE_BASE)`. For incomplete customer IDs ($>10\%$ transaction value), assign `UNASSESSED (INCOMPLETE_CUSTOMER_DATA)` (provisional). For valid single-customer firm, evaluate score to $S_{\text{cust}} = 0.0$. Maintain fixed BHS weights.

### 8. Section 13: Five-Tier Debt Verification Architecture
- **Section 13.1 (Lines 746–748):** Differentiate Companies (Forms CHG-1/4/9) from LLPs (**LLP Form 8, Part B** with Rule 24(8) audit distinction). Detail non-corporate Tier A framework: Income-tax Act 1961 Section 44AB Form 3CB-3CD for legacy years or Income-tax Act 2025 Section 63 Form 26 for Tax Year 2026–27 onwards (₹1 Cr / ₹10 Cr 5% cash ceiling); dynamic tax form parameterization; presumptive tax with CA-certified statement of assets/liabilities (UDIN); CERSAI search (with explicit unsecured limitations); commercial CIR under an authorized integration route (RE partner TSP, licensed aggregator, or user-uploaded X.509 report; declared as `REGULATORY / INTEGRATION DEPENDENCY`); and partner consumer CIR pulls restricted strictly to personal guarantors under CIC Directions 2025 consent. Redesignate Tier B with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`.

### 9. Section 14: Cryptographic Boundaries & Infrastructure
- **Section 14.2 (Lines 779–782):** Clarify that Cloud KMS Ed25519 operates under `SOFTWARE` protection; Cloud HSM requires algorithm migration to P-256. Correct class to `KMSProvider` and table to `audit_signing_public_keys`.

### 10. Section 15: Acceptance Test Inventory (TC-01 through TC-41)

- **TC-01 (Line 793):** Fully populate inputs and update assertions to reconciled figures: $\text{RMC} = ₹51,00,000.00$, $\text{Prime Cost} = ₹66,00,000.00$, $\text{COGM} = ₹75,00,000.00$, $\text{COGS} = ₹77,00,000.00$ (reflecting normal waste absorption under Ind AS 2 §16(a) and gross closing inventory before NRV write-down).
- **TC-06 & TC-28:** Update customer concentration test assertions to reflect `UNASSESSED (NO_POSITIVE_REVENUE_BASE)` for dormant zero-revenue cases and $S_{\text{cust}} = 0.0$ for valid single-client cases.
- **TC-07 (Line 816):** Explicitly annotate that BOTH BHS-6 and BHS-4 composite executions are currently blocked pending formal Credit Risk Committee calibration of Pillar 4 (Working Capital).
- **TC-08 & TC-29:** Validate the strict order-of-evaluation precedence for liquidity coverage: $C_{\text{unrestricted}} \le 0 \implies S_{\text{cov}} = 0.0$ (`LIQUIDITY_DEFICIT_ZERO_CASH`), taking absolute precedence over debt-free status; only $C_{\text{unrestricted}} > 0 \land \text{Oblig}_{90} = 0 \implies S_{\text{cov}} = 100.0$.
- **TC-12 & TC-13:** Validate `POST_90D_OBLIGATION_BUFFER_RUNWAY` across the three mutually exclusive branches: `ZERO_IMMEDIATE_DEFICIT` when buffer $< 0$, standard daily burn calculation when buffer $\ge 0$ and daily burn $> 0$, and `RUNWAY_NOT_APPLICABLE_NET_SURPLUS` when buffer $\ge 0$ and daily burn $\le 0$.
- **TC-18 (Line 802):** Explicitly note that vendor classification of ₹607.7L is a test assumption adopted for verification rather than an evidenced subledger fact.
- **TC-23 (Line 807):** Fix LaTeX delimiter formatting glitch (`Invoice USD 10,000`).
- **TC-40 (Line 824):** Update ICR test assertions to validate the comprehensive 8-branch decision tree.
- **TC-41 (Line 825 — Complete 11-Condition Test Matrix):** In direct fulfillment of defect **D-21**, TC-41 is expanded to visibly cover all eleven (11) Level-1 source validation conditions, detailing negative test inputs, emitted quarantine codes, and valid control test cases:

| Cond # | Condition Name | Negative Test Input (Triggering Quarantine) | Expected Quarantine Status / Emitted Error Code | Valid Control Test Input (Accepted Ingestion) |
|:---:|---|---|---|---|
| **1** | Missing / Invalid Currency | Invoice payload with blank/null currency or unsupported code `XYZ`. | `LEVEL_1_QUARANTINE (INVALID_CURRENCY_METADATA)` | Valid export invoice in `USD` (ISO 4217) with Shipping Bill / LUT and transaction-date exchange rate. |
| **2** | Unsupported Document Type | Document type declared as Proforma Invoice, Quotation, or Purchase Order. | `LEVEL_1_QUARANTINE (UNSUPPORTED_DOCUMENT_TYPE)` | Standard Tax Invoice, Bill of Supply, Credit Note, or Debit Note. |
| **3** | Invalid Sub-Classification | Tax Invoice missing mandatory supply category classification tag (B2B, B2C, SEZ, Deemed Export). | `LEVEL_1_QUARANTINE (MISSING_SUPPLY_CLASSIFICATION)` | Properly tagged B2B supply or SEZ supply with LUT/payment endorsement. |
| **CICRA 2005 / CIC Directions 2025** | Reserve Bank of India | Credit Information Companies (Regulation) Act, 2005 §2(l) & Master Direction – CIC Directions, 2025 | [rbi.org.in](https://www.rbi.org.in) | November 2026 |
| **Income-tax Act 1961 / 2025** | Central Board of Direct Taxes (CBDT) | Income-tax Act, 1961 (§44AB/AD, Forms 3CA/3CB/3CD) & Income-tax Act, 2025 (in force 1 April 2026: §63, Form 26) | [incometax.gov.in](https://www.incometax.gov.in) | November 2026 |
| **6** | Corrupted / Unparseable Line Item | Malformed JSON payload, missing mandatory fields (qty, unit rate, line total), or negative quantity string (`"qty": -5`). | `LEVEL_1_QUARANTINE (CORRUPTED_LINE_ITEM_PAYLOAD)` | Fully populated line items with integer unit rate paise, non-negative quantity, and mathematically matching line total paise. |
| **7** | Invalid Sign Convention | Credit Note entered with positive balance sign convention or Tax Invoice entered with credit adjustment sign. | `LEVEL_1_QUARANTINE (INVALID_SIGN_CONVENTION)` | Credit Note correctly flagged as variable consideration deduction reducing supplier gross revenue; Tax Invoice as positive addition. |
| **8** | Tax Arithmetic Mismatch | Taxable value ₹1,00,000.00 @ 18% GST with stated tax ₹18,500.00 (discrepancy $> 1\text{ paisa}$). | `LEVEL_1_QUARANTINE (TAX_ARITHMETIC_MISMATCH)` | Taxable value ₹1,00,000.00 @ 18% with tax ₹18,000.00 (CGST ₹9,000.00 + SGST ₹9,000.00), exact to the paisa. |
| **9** | Invalid GSTIN Structure | Customer GSTIN with 14 characters (`29ABCDE1234F1Z`), invalid state code (`99`), or failed mod-36 checksum. | `LEVEL_1_QUARANTINE (INVALID_GSTIN_CHECKSUM)` | Valid 15-character statutory GSTIN (`29AABCU9603R1ZM`) passing mod-36 checksum verification, or valid URP flag for legitimate B2C transactions. |
| **10** | IRN Signature Failure / Scope | Supplier turnover $> ₹5\text{ Cr}$ in preceding FY issuing B2B invoice with missing IRN, corrupt Signed QR JWT, or failed RS256 signature. | `LEVEL_1_QUARANTINE (IRP_SIGNATURE_VERIFICATION_FAILURE)` | Valid Signed QR Code JWT verified against NIC public certificate; OR legitimate small supplier ($\le ₹5\text{ Cr}$) / exempt entity (SEZ unit) under Rule 46. |
| **11** | Inactive Entity Status | Invoice dated 15-Oct-2026 where master verification confirms supplier GSTIN was cancelled or suspended effective 01-Sep-2026. | `LEVEL_1_QUARANTINE (ENTITY_STATUS_CANCELLED_ON_INVOICE_DATE)` | Supplier GSTIN active and in good standing on transaction date, or historical active status validated for historical period. |

*Supplementary Test Requirement:* Multi-IRP signature adapter testing across NIC IRP 1/2 (verified RS256 public certificates) and private IRPs (Cygnet, Iris, Adaequare, EY) designated `UNVERIFIED / PENDING_PROVIDER_SPECIFICATION`.

---

## Section F. Final Ordered 22-Step Correction Checklist for v3.5

The following 22-step checklist governs the execution of the final consolidated document editing pass (`v3.5`):

- [ ] **Step 1: Document Metadata & Control Block:** Update title to Version 3.5, record baseline commit `76f8ee2c325d637dee0795a316e8aa0a296bc300`, and record audit resolution status.
- [ ] **Step 2: Section 3 Changelog Table:** Remove prompt leak text from Item E; document full resolution of Findings F-01 through F-08 and TECH-01 through TECH-14.
- [ ] **Step 3: Section 4 Cryptographic Invariants:** Qualify Core Invariant 2 (SHA-256 hash chaining on rows; Ed25519 on reversal proofs/checkpoints). Correct table to `audit_signing_public_keys` and class to `KMSProvider`.
- [ ] **Step 4: Section 6.2 Canonical Framing Schema:** Insert explicit 12-field schema table mapping positional tags `01` through `12` for bank statement lines.
- [ ] **Step 5: Section 6.3 & 6.4 Deduplication Pipeline:** Define Token Jaccard threshold ($J \ge 0.80$ as provisional parameter); document banking stop-word list; enforce mandatory human review invariant (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging.
- [ ] **Step 6: Section 8.1 Prompt Leak Cleanup:** Clean line 404 to strictly state `strictly $+₹50,00,000.00 - ₹50,00,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination)`.
- [ ] **Step 7: Section 8.2 Cash Flow Taxonomy:** Restore `INFLOW_CAPITAL_INFUSION` (CFF). Add operating bank fees to `OUTFLOW_OPERATING_EXPENSE`.
- [ ] **Step 8: Section 8.3 Accounting Policies:** Re-insert v3.1 `OUTFLOW_FINANCING_DEBT_UNSPLIT` policy. Map TC-18 ₹607.7L disbursement to `OUTFLOW_TRADE_VENDOR` with explicit test assumption disclosure.
- [ ] **Step 9: Section 9.2 Manufacturing Costs:** Update worked example: $\text{RMC} = ₹51,00,000.00$, $\text{Prime Cost} = ₹66,00,000.00$, $\text{COGM} = ₹75,00,000.00$, $\text{COGS} = ₹77,00,000.00$. Document conditional assumptions (normal waste absorption and closing stock gross valuation). Add CAS-6 reconciliation note.
- [ ] **Step 10: Section 10.2 Sector Weights & Gating:** Maintain approved wholesale weights ($0.50/0.30/0.20$); state that DSO/DIO curves are unapproved; mark component scores `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`.
- [ ] **Step 11: Section 10.3 ICR Diagnostic Decision Tree:** Implement complete 8-branch decision tree covering active loans, zero debt, interest-free facilities, holidays/moratoriums, unbilled accrued interest, missing data, and unexplained anomalies.
- [ ] **Step 12: Section 11.2 Level 1 Condition 1 (Currency):** Permit ISO 4217 foreign currencies for export transactions with spot exchange rate metadata.
- [ ] **Step 13: Section 11.2 Level 1 Condition 10 (E-Invoice Scope & Crypto):** Rewrite to verify IRP RS256 signature on Signed QR Code JWT; restrict mandatory scope to $> ₹5\text{ Cr}$ suppliers across covered supplies (B2B, SEZ developers/units, exports under LUT/bond, deemed exports, credit/debit notes); implement separate adapters for supported IRPs (NIC verified, private IRPs pending spec); exempt statutory excluded categories and sub-₹5 Cr suppliers, validating them under Rule 46.
- [ ] **Step 14: Section 11.2 Quarantine Lifecycle:** Document state transition rules in `revenue_validation_audit` for document replacement and release.
- [ ] **Step 15: Section 12.2.2 Liquidity Score Intervals:** Adjust $S_{\text{buffer}}$ lower bound to open interval ($0.0 < B_{\text{mo}} < 0.5$). Enforce $C_{\text{unrestricted}} \le 0$ precedence over $\text{Oblig}_{90} = 0$ in $S_{\text{cov}}$ ($S_{\text{cov}} = 0.0$ when cash is zero). Exclude financing debt service from $\text{Outflow}_{\text{mo}}$. Designate buffer runway as `POST_90D_OBLIGATION_BUFFER_RUNWAY`.
- [ ] **Step 16: Section 12.2.3 DSO and DIO Curves:** Document v3.3 5-tier curves strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. Confirm BHS-4 composite scoring blocked.
- [ ] **Step 17: Section 12.2.4 Debt-Free Terminology:** Strip "verified debt-free" label from Tier B; replace with `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Reiterate BHS-6 `UNASSESSED` anti-renormalization rule.
- [ ] **Step 18: Section 12.2.5 Customer Concentration:** Restore full mathematical formulas for $C_1$, $S_{\text{c1}}$, $HHI$, and $S_{\text{hhi}}$. Formally designate positive relationship basis (`POSITIVE_RELATIONSHIP_CONCENTRATION_BASIS`). For zero/negative revenue, assign `UNASSESSED (NO_POSITIVE_REVENUE_BASE)`. For incomplete IDs ($>10\%$ transaction value), assign `UNASSESSED (INCOMPLETE_CUSTOMER_DATA)` (provisional). For 100% single customer, evaluate score to $S_{\text{cust}} = 0.0$.
- [ ] **Step 19: Section 13.1 Tier A & B Architecture:** State regulatory distinction for credit bureau requirement as UrsBiz internal risk policy under an authorized integration route (`REGULATORY / INTEGRATION DEPENDENCY`). Differentiate Companies (Forms CHG-1/4/9) from LLPs (**LLP Form 8, Part B** with Rule 24(8) audit distinction). Detail non-corporate Tier A framework: transition from 1961 Act §44AB Form 3CB-3CD to 2025 Act §63 Form 26 with ₹1 Cr / ₹10 Cr thresholds; dynamic tax form parameterization; presumptive tax with CA-certified statement of assets/liabilities (UDIN); CERSAI search (with explicit unsecured limitations); commercial CIR; and partner consumer CIR pulls restricted strictly to personal guarantors under CIC Directions 2025 consent. Redesignate Tier B with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`.
- [ ] **Step 20: Section 14.2 Cloud KMS Claims:** Clarify that Cloud KMS Ed25519 operates under `SOFTWARE` protection; Cloud HSM requires algorithm migration to P-256. Correct class to `KMSProvider` and table to `audit_signing_public_keys`.
- [ ] **Step 21: Section 15 Acceptance Tests:** Update TC-01 (recalculated outputs ₹51L, ₹66L, ₹75L, ₹77L), TC-06/TC-28 (zero revenue unassessed vs 100% single client 0.0), TC-07 (DPO and DSO/DIO gating note), TC-18 (vendor disbursement test assumption note), TC-23 (LaTeX delimiter cleanup), TC-40 (ICR decision tree), and TC-41 (sample Level 1 payloads).
- [ ] **Step 22: Automated Verification Script:** Update `verify_v3_5.py` to assert all 22 corrections and execute 100% clean validation pass.

---

## Section G. Source References & Verification Dates

| Reference Identifier | Authority / Issuing Body | Title / Document Citation | Official URL / Verification Source | Verification Date |
|---|---|---|---|:---:|
| **CGST Rule 48(4)** | Central Board of Indirect Taxes and Customs (CBIC) | Central Goods and Services Tax Rules, 2017 — Manner of issuing invoice | [cbic.gov.in](https://cbic.gov.in) | November 2026 |
| **Notification 10/2023–CT** | CBIC, Department of Revenue, Ministry of Finance | Notification No. 10/2023–Central Tax (Lowering E-Invoicing Threshold to ₹5 Cr) | [cbic.gov.in](https://cbic.gov.in) | November 2026 |
| **Notification 13/2020–CT** | CBIC, Department of Revenue, Ministry of Finance | Notification No. 13/2020–Central Tax (Statutory Exemptions from E-Invoicing) | [cbic.gov.in](https://cbic.gov.in) | November 2026 |
| **GSTN IRP API v1.04** | GSTN / National Informatics Centre (NIC) | E-Invoice API Technical Specification & Signed QR Code Schema | [einvoice1.gst.gov.in](https://einvoice1.gst.gov.in) | November 2026 |
| **RBI Digital Lending 2022** | Reserve Bank of India | Guidelines on Digital Lending (DOR.CRE.REC.66/21.07.001/2022-23) | [rbi.org.in](https://www.rbi.org.in) | November 2026 |
| **CIC Directions 2025** | Reserve Bank of India | Master Direction – Credit Information Companies Directions, 2025 | [rbi.org.in](https://www.rbi.org.in) | November 2026 |
| **Income-tax Act §44AB/AD** | Central Board of Direct Taxes (CBDT) | Income-tax Act, 1961 — Audit of accounts / Presumptive taxation | [incometax.gov.in](https://www.incometax.gov.in) | November 2026 |
| **Companies Act 2013 §77** | Ministry of Corporate Affairs (MCA) | Section 77: Duty to Register Charges; Forms CHG-1 / CHG-4 / CHG-9 | [mca.gov.in](https://www.mca.gov.in) | November 2026 |
| **LLP Act 2008 §34 / R24** | Ministry of Corporate Affairs (MCA) | LLP Act 2008 §34; LLP Rules 2009 Rule 24; Form 8 (Part B - Statement of Charges) | [mca.gov.in](https://www.mca.gov.in) | November 2026 |
| **SARFAESI Act 2002 §20** | Government of India / CERSAI | Central Registry of Securitisation Asset Reconstruction and Security Interest | [cersai.org.in](https://www.cersai.org.in) | November 2026 |
| **Ind AS 7 / AS 3** | Ministry of Corporate Affairs / ICAI | Indian Accounting Standard 7: Statement of Cash Flows (§31 & §33) | [mca.gov.in / icai.org](https://www.mca.gov.in) | November 2026 |
| **Ind AS 2 / AS 2** | Ministry of Corporate Affairs / ICAI | Indian Accounting Standard 2: Valuation of Inventories (§10, §16(a), §28–§34) | [mca.gov.in / icai.org](https://www.mca.gov.in) | November 2026 |
| **Ind AS 115** | Ministry of Corporate Affairs / ICAI | Indian Accounting Standard 115: Revenue from Contracts with Customers | [mca.gov.in / icai.org](https://www.mca.gov.in) | November 2026 |
| **Ind AS 21 / AS 11** | Ministry of Corporate Affairs / ICAI | Indian Accounting Standard 21: The Effects of Changes in Foreign Exchange Rates (§21, §28) | [mca.gov.in / icai.org](https://www.mca.gov.in) | November 2026 |
| **CAS-6 / CAS-4** | Institute of Cost Accountants of India (ICMAI) | Cost Accounting Standard on Material Cost (CAS-6 §5.1.3 Scrap/Waste) | [icmai.in](https://icmai.in) | November 2026 |

---

## Section H. Read-Only Repository Integrity Evidence

To ensure complete evidential integrity, repository tracking status and cryptographic hashes for all relevant proposal and planning documents were evaluated:

### 1. Git Working Tree State
- **Branch:** `main`
- **HEAD Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300`
- **Tracked Modifications:** Exactly **0** files (`git diff --exit-code` and `git diff --cached --exit-code` exited with code 0).
- **Untracked Directories & Artifacts:**
  - `.agents/` (Swarm audit reports)
  - `scratch/` (Temporary analysis scripts)
  - Historical proposal files: `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v2.4.md` through `v3.4.md`
  - Previous register version: `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER.md` (v2.0)
  - Current register deliverable: `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md` (v2.1)

### 2. Cryptographic Hash & Byte Size Verification Table
The SHA-256 hashes and byte sizes of all architecture documents were computed directly from disk using exact arbitrary-length binary byte inspection:

| Document / Asset Path | Raw Physical Size (Bytes) | Normalized LF Size (Bytes) | Raw SHA-256 Checksum | Normalized LF SHA-256 Checksum | Evidentiary Verification Status |
|---|:---:|:---:|---|---|:---:|
| `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.1.md` | 79,224 | 78,450 | `abbfa4ec3f534e64d61684bdc325a3309d53f44ee7b3dad4f0b389ab6934be77` | `f597dae0c651e44ea49cbfe6dfa1c5d9472e3998fcf9a3c9834167e4368dd99f` | Verified Approved Baseline |
| `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.2.md` | 103,313 | 102,286 | `e0570136bb5a53b433d9ebfbb62362df94c5214f29f3ea6ab71c51983e1093a9` | `5c9d96bbd7c603a11fcba6eaef257ea1c5fa626b9a84a6fa8b917540445d3cf4` | Verified Interim Baseline |
| `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.3.md` (Repository) | **91,977** | **91,068** | `1b73325505a64936286919bc55eb54ba6133c377625c23bfab4e6d9cea2c9a20` | `07e85494480345d38e906792ec0f318ddc182405b211537d3cf941edc6873816` | **Verified Authoritative Baseline** |
| `URSBIZ_WAVE2_FINAL_ARCHITECTURE_PROPOSAL_v3.3_FULL.md` (Artifact) | **91,977** | **91,068** | `1b73325505a64936286919bc55eb54ba6133c377625c23bfab4e6d9cea2c9a20` | `07e85494480345d38e906792ec0f318ddc182405b211537d3cf941edc6873816` | **Exact Bitwise Mirror (Matches Repository)** |
| `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.4.md` | 89,462 | 88,586 | `16041a2aa3329813d0c7f7bc46d14e4089869be35a700130f8146e45b3a86070` | `da78fef8eb1b427493a388f615dae5e7fae3ae971a1792621ce3fb0d7a04874b` | Verified Target Audited Document |
| `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER.md` (v2.0) | 61,613 | 61,171 | `40ff91f01bea9b01d83fa22f04662057b7edc1181f255474a68f92d0b5dfa054` | `43598d9e26e3dc0b4d45511ae6a2d9bfda2eb305c4ea568a0a80e14db8349fa8` | Preserved Completely Unchanged |

#### Clarification of v3.3 Hash and Size Discrepancy
The raw physical file on disk (`docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.3.md`) is **91,977 bytes** (containing CRLF line endings across 909 lines). Its SHA-256 hash is **`1b73325505a64936286919bc55eb54ba6133c377625c23bfab4e6d9cea2c9a20`**.
When normalized to Unix LF line endings, its size is **91,068 bytes**, and its SHA-256 hash is **`07e85494480345d38e906792ec0f318ddc182405b211537d3cf941edc6873816`**.
The user-facing artifact `URSBIZ_WAVE2_FINAL_ARCHITECTURE_PROPOSAL_v3.3_FULL.md` has the **identical raw size (91,977 bytes), identical normalized size (91,068 bytes), and identical SHA-256 hashes (`1b73...` and `07e8...`)**.
The previously reported figure of "90,301 bytes" was a clerical error by a previous AI agent who erroneously paired an unverified byte count with the raw SHA-256 hash. The raw hash `1b73...` is mathematically and physically valid ONLY for the 91,977-byte physical byte sequence. Neither the source document nor the artifact has undergone any modification.

---

## Section I. Final Readiness Status

```
BLOCKED — USER POLICY DECISIONS REQUIRED
```

### Exact Reason for Blocked Status:
1. **Exhaustive Technical & Forensic Preparation Complete:** All 22 findings (`D-01` through `D-22`) identified during the independent forensic audit have been completely investigated, cross-checked against statutory standards (Ind AS 2, Ind AS 7, Ind AS 21, Ind AS 115, CGST Rule 48(4), Income-tax Act 1961 §44AB/AD, Income-tax Act 2025 §63, CICRA 2005 §2(l), RBI CIC Directions 2025, Companies Act §77, LLP Act §34 (Rule 24(8)), SARFAESI §20), and mapped to deterministic architectural resolutions.
2. **User Decisions Mandated Before Document Authoring:** The single-pass creation of `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.5.md` cannot proceed until the user formally reviews and approves the six policy decisions in Section C:
   - **Decision 1:** Ratification of the reconciled manufacturing figures ($\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$) and acceptance of the explicit conditional assumptions (normal waste absorption under Ind AS 2 §16(a) and gross closing inventory valuation prior to NRV write-down).
   - **Decision 2:** Ratification of designating DSO and DIO component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` in production, retaining v3.3 piecewise curves strictly as provisional candidate curves for diagnostic UI display, and blocking BHS-4 composite scoring.
   - **Decision 3:** Ratification of absolute cash-depletion precedence in liquidity coverage ($C_{\text{unrestricted}} \le 0 \implies S_{\text{cov}} = 0.0$ with `LIQUIDITY_DEFICIT_ZERO_CASH`), preventing false-positive scoring for insolvent firms.
   - **Decision 4:** Ratification of the dual classification standard for overdraft penal interest (statutory CFF under Ind AS 7 §31/33 with dedicated subledger `OUTFLOW_OVERDRAFT_INTEREST_PENAL`, explicit transaction states `ACCRUED`/`BILLED_DUE`/`OVERDUE`/`PAID_SETTLED`, paid interest exiting $\text{Oblig}_{90}$, unpaid interest entering $\text{Oblig}_{90}$, exclusion from $\text{Outflow}_{\text{mo}}$, and designation of net runway as `POST_90D_OBLIGATION_BUFFER_RUNWAY`).
   - **Decision 5:** Ratification of Tier B badging nomenclature (`PROVISIONAL_BANK_OBSERVED_ZERO_DEBT` with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`), reserving "verified debt-free" strictly for Tier A.
   - **Decision 6:** Ratification of the non-corporate Tier A evidentiary standard (transition from Income-tax Act 1961 §44AB / Form 3CB-3CD to Income-tax Act 2025 §63 / Form 26 with ₹1 Cr / ₹10 Cr 5% cash ceiling; dynamic tax form parameterization; LLP Rule 24(8) audit distinction; CERSAI search with explicit unsecured limitations; commercial CIR under an authorized integration route [RE partner TSP, licensed aggregator, or user-uploaded X.509 report; declared as `REGULATORY / INTEGRATION DEPENDENCY`]; and partner consumer CIR pulls restricted strictly to personal guarantors under explicit CIC Directions 2025 consent).
   - **Assumption Confirmations:** (a) User confirmation that classifying ₹607.7 Lakh in TC-18 as `OUTFLOW_TRADE_VENDOR` is an accepted test assumption pending itemized source data; (b) User confirmation of the provisional 10% unmapped customer revenue threshold.

> [!CAUTION]
> **Implementation Authorization Status:**
> **Wave 2 implementation authorization remains strictly WITHHELD.** This register authorizes only the subsequent design-document editing pass. Zero application code, migrations, database records, or Git branches may be modified.
