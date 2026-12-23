# URSBIZ WAVE 2 — v3.4 INDEPENDENT AUDIT RESOLUTION REGISTER
## Comprehensive Disposition of Forensic, Mathematical, Architectural, and Regulatory Findings

**Document Version:** 2.0 (Corrected Audit Resolution Register)  
**Target Document Audited:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.4.md`  
**Reference Baselines:** `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.3.md`, `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.1.md`  
**Independent Audit Deliverable:** Multi-Agent Swarm Audit Reports (`.agents/teamwork/explorer_accounting/report.md`, `explorer_math/report.md`, `explorer_tech/report.md`)  
**Audit Verdict Evaluated:** `NOT APPROVED — MATERIAL BLOCKERS REMAIN`  
**Repository Branch:** `main`  
**Repository Baseline Commit:** `76f8ee2c325d637dee0795a316e8aa0a296bc300`  
**Date:** November 12, 2026  
**Status:** BLOCKED — USER POLICY DECISIONS REQUIRED  

---

## 1. Executive Summary & Audit Context

An independent forensic accounting, mathematical, technical, and regulatory audit of the complete UrsBiz Wave 2 Architecture Specification (v3.4) was conducted. The audit established an authoritative verdict of:

$$\mathbf{NOT\;APPROVED\;—\;MATERIAL\;BLOCKERS\;REMAIN}$$

The audit identified twenty-two (22) verified defects across manufacturing cost accounting (Ind AS 2), foreign currency validation (Ind AS 21), statutory GST e-invoicing cryptography and turnover thresholds (CGST Rule 48(4)), customer concentration mathematical formulation, debt-tier evidentiary standards (RBI Digital Lending Guidelines), working capital piecewise scoring curves, cash flow taxonomy (Ind AS 7), canonical serialization framing schemas, cryptographic key protection boundaries, and document textual integrity.

This document serves as the **Authoritative Audit Resolution Register (Version 2.0)**. It systematically resolves the factual inconsistencies, unsupported claims, and incomplete issue dispositions of previous passes. Specifically:
1. **DSO & DIO Curves:** States unequivocally that no approved scoring curve exists in v3.1 or v3.3; marks component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` in production; documents v3.3 curves strictly as provisional candidate curves for diagnostic UI display; and confirms BHS-4 composite scoring remains blocked.
2. **Manufacturing Cost Accounting (Ind AS 2):** Presents the proposed ₹51L / ₹66L / ₹75L / ₹77L figures as conditional on two explicit accounting assumptions (normal waste absorption under Ind AS 2 §16(a) and closing inventory gross cost valuation prior to the ₹50,000 NRV write-down under Ind AS 2 §28–§34).
3. **GST E-Invoicing Cryptography & Scope:** Reconciles the IRN (a SHA-256 hash digest) with the signed object (the IRP Signed QR Code JWT); addresses the multi-IRP public key infrastructure (NIC, Cygnet, Iris, Adaequare, EY); and enforces the statutory ₹5 Crore aggregate turnover threshold under CGST Rule 48(4) alongside statutory sectoral exemptions (SEZs, banking, NBFCs, GTAs).
4. **Overdraft Penal Interest (Ind AS 7):** Cites operative Ind AS 7 paragraph 31 and explanatory paragraph 33; distinguishes operating bank service charges from financing interest; assigns distinct subledger codes; and formulates the dual standard (statutory Financing Cash Flows vs exclusion from management monthly burn $\text{Outflow}_{\text{mo}}$).
5. **TC-18 Disbursement Classification:** Discloses that the ₹607.7 Lakh disbursement figure lacks transaction-level subledger evidence in the repository; establishes that classifying it as `OUTFLOW_TRADE_VENDOR` is an assumption adopted for testing rather than an evidenced fact; and documents the source evidence required to substantiate it.
6. **Deduplication Token Jaccard Threshold:** Designates $J \ge 0.80$ as a proposed design parameter subject to empirical calibration; fully specifies the string normalization, tokenization, contextual masking, and stop-word filtering pipeline; and enforces the invariant that all candidate matches under Path 3 and Path 4 are held for mandatory human review (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging.

---

## Section A. Reconciled 22-Finding Audit Checklist

Every finding identified during the independent forensic audit has been verified directly against the primary text of `v3.4`, cross-referenced with `v3.3`, `v3.1`, and the specialist audit swarm reports, and assigned an authoritative disposition:
- **Genuinely Resolved (14 Findings):** Root cause verified, technical fix fully defined, supported by statutory standards or repository codebase, zero policy ambiguity.
- **Partially Resolved (6 Findings):** Architectural direction established, but specific numbers, thresholds, or text require final user confirmation.
- **Unresolved (2 Findings):** Requires missing source data or formal Credit Risk Committee calibration of empirical curves.

| Finding ID | Severity | Verification | Primary Defect Description & Root Cause | Applicable Standard & Source Evidence | Authoritative Architectural Resolution | Disposition Category | Dependent Sections in v3.5 | User Approval Required? |
|:---:|:---:|:---:|---|---|---|:---:|:---:|:---:|
| **F-01 / TECH-06** | **CRITICAL** | **VERIFIED** | **Manufacturing Normal Waste Accounting Contradiction:** Normal process waste ($₹1,00,000.00$) was deducted from materials available to reach $\text{RMC} = ₹50,00,000.00$, but was omitted from Direct Costs ($₹15\text{L}$), Overhead ($₹8\text{L}$), WIP ($+₹1\text{L}$), and FG ($+₹2\text{L}$). Consequently, ₹1L vanished from inventoriable cost ($\text{COGM} = ₹74\text{L}$, $\text{COGS} = ₹76\text{L}$). | Ind AS 2 §10, §16(a), §28–§34; AS 2 §13; CAS-6 §5.1.3 | **Adopt Statutory Schedule III Presentation (Policy Decision 1):** Recognize $\mathbf{\text{RMC} = ₹51,00,000.00}$ (absorbing normal waste into production). Recalculate downstream tiers: $\mathbf{\text{Prime Cost} = ₹66,00,000.00}$, $\mathbf{\text{COGM} = ₹75,00,000.00}$, and $\mathbf{\text{COGS} = ₹77,00,000.00}$. Explicitly document conditional assumptions regarding normal waste absorption and closing stock NRV timing. Provide CAS-6 technical cost reconciliation note. | **PARTIALLY RESOLVED** | Sec 3 (Item D), Sec 9.1, Sec 9.2, Sec 15.1 (TC-01, TC-01B), Exec Summary | **YES** (Policy Decision 1) |
| **F-02 / TECH-07** | **CRITICAL** | **VERIFIED** | **Foreign Currency Validation Defect:** Condition 1 unconditionally rejected any currency differing from INR, quarantining valid export invoices at Stage 2. This prevented execution of TC-23 (USD export invoice with realized forex gain). | Ind AS 21 §21, §28; AS 11 §9; Foreign Trade Policy (FTP) 2023 | **Amend Condition 1:** Allow ISO 4217 recognized foreign currencies for export transactions supported by Shipping Bill / Export LUT metadata where a valid transaction-date exchange rate is supplied to translate billing into INR integer paise. Clarify that realized forex differences are Other Income / Expense under Ind AS 21 §28, not contract revenue under Ind AS 115. | **GENUINELY RESOLVED** | Sec 11.1 (Stage 2), Sec 11.2 (Cond 1), Sec 15.1 (TC-23) | **NO** |
| **F-03** | **HIGH** | **VERIFIED** | **GST E-Invoice Signature Misstatement & Scope:** Asserted that "IRN signature is verified against NIC public key". An IRN is a SHA-256 hash digest (not a signature). The signed object is the Signed QR Code JWT. Furthermore, mandated e-invoicing for small MSMEs ($\le ₹5\text{ Cr}$) legally exempt under Notification 10/2023–CT. | CGST Rule 48(4); Notification No. 10/2023–CT; Notification No. 13/2020–CT; GSTN IRP JWT Specification (RS256) | **Rewrite Condition 10:** Restrict mandatory e-invoice verification strictly to B2B suppliers with aggregate turnover $> ₹5\text{ Crore}$ under Rule 48(4) (excluding exempt sectors like SEZs, banks, NBFCs, GTAs). Verify the IRP digital signature on the Signed QR Code JWT using the issuing IRP's public key (resolved dynamically via `kid` / certificate chain across NIC, Cygnet, Iris, etc.). Standard tax invoices for sub-₹5 Cr or exempt suppliers verified under Rule 46. | **GENUINELY RESOLVED** | Sec 11.1, Sec 11.2 (Cond 10), Sec 14.1, Sec 15.1 (TC-34, TC-41) | **NO** |
| **F-04 / TECH-01** | **CRITICAL** | **VERIFIED** | **Catastrophic Truncation of Customer Concentration Scoring ($S_{\text{cust}}$):** Section 12.2.5 retained only $S_{\text{cust}} = 0.60 S_{\text{c1}} + 0.40 S_{\text{hhi}}$, while all underlying formulas ($C_1$, $S_{\text{c1}}$, $HHI$, $S_{\text{hhi}}$) and edge case rules present in v3.3 lines 742–751 were deleted. | Wave 2 Credit Risk Policy; v3.3 Sec 12.2.5 Lines 742–751 | **Restore Complete Mathematical Formulation:** Restore $C_1 = \frac{\text{Rev}_{\text{top1}}}{\text{Rev}_{\text{total}}}$, the 5-tier piecewise curve for $S_{\text{c1}}$ ($100 \to 80 \to 50 \to 20 \to 0$), $HHI = \sum s_i^2$, and $S_{\text{hhi}} = \max(0, \min(100, 100 - (\frac{HHI - 0.15}{0.35}) \times 100))$. Restore missing customer ID gating (`[BHS-4: Customer Concentration Unassessed]`), 100% single-client concentration ($S_{\text{cust}} = 0$), and zero-revenue dormancy ($S_{\text{cust}} = 0$). | **GENUINELY RESOLVED** | Sec 12.1 (Pillar 6), Sec 12.2.5, Sec 15.1 (TC-06, TC-28) | **NO** |
| **F-05 / TECH-13** | **HIGH** | **VERIFIED** | **Tier B Debt Evidence Contradiction:** Sections 12.2.2 and 12.2.4 called Tier B "verified debt-free", contradicting Section 13.1 which badged Tier B as "Bureau Search Pending / Uncorroborated No-Debt Finding". Bank statements cannot prove zero debt under RBI regulations. | Credit Information Companies (Regulation) Act, 2005; RBI Digital Lending Guidelines 2022 | **Harmonize Tier B Terminology (Policy Decision 5):** Restrict "verified debt-free" strictly to Tier A (`INDEPENDENTLY_CORROBORATED_NO_DEBT_WITHIN_DECLARED_EVIDENCE_SCOPE`). Designate Tier B as `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Maintain v3.1 approved BHS-4 eligibility with mandatory caution badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`. Assign debt status `PROVISIONAL_NOT_APPLICABLE_DEBT_FREE`. | **PARTIALLY RESOLVED** | Sec 12.2.2, Sec 12.2.4, Sec 13.1, Sec 13.2, Sec 15.1 (TC-07, TC-29) | **YES** (Policy Decision 5) |
| **F-06 / TECH-04** | **HIGH** | **VERIFIED** | **Literal Prompt Leak & KaTeX Syntax Error:** Prompt instruction `irregular comma placement (e.g. misplaced grouping)` was copied verbatim into changelog table Item E and inside LaTeX math block in Section 8.1 line 404, breaking KaTeX rendering. | Markdown / KaTeX Specification; UrsBiz Document Integrity Guidelines | **Clean Document Text:** Remove all prompt artifacts. Format Section 8.1 line 404 strictly in standard Indian currency: `strictly $+₹50,00,000.00 - ₹50,00,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination)`. Clean changelog table entry E. | **GENUINELY RESOLVED** | Sec 3 (Item E), Sec 8.1 (Line 404) | **NO** |
| **F-07** | **MEDIUM** | **VERIFIED** | **Ten-Category MECE Cash Flow Taxonomy Gaps:** Renaming `INFLOW_NON_OPERATING` to `INFLOW_FINANCING_LOAN` left equity/capital injections by partners unclassified. Table omitted operating bank fees and un-split loan EMI policy (`OUTFLOW_FINANCING_DEBT_UNSPLIT`) approved in v3.1. | Ind AS 7 §14, §17, §31; Companies Act, 2013 Schedule III | **Restore Comprehensive MECE Coverage:** Restore `INFLOW_CAPITAL_INFUSION` (CFF) for equity/proprietor capital. Restore `OUTFLOW_FINANCING_DEBT_UNSPLIT` policy gating solvency (`UNASSESSED (UNSPLIT_LOAN_EMI)`). Add explicit line for operating bank charges in `OUTFLOW_OPERATING_EXPENSE`. | **GENUINELY RESOLVED** | Sec 8.2, Sec 8.3, Sec 15.1 (TC-10, TC-18) | **NO** |
| **F-08 / TECH-03** | **CRITICAL** | **VERIFIED** | **Overbroad Cryptographic Claims:** Section 4 Invariant 2 claimed that "every underlying transaction, bank statement line, or invoice record [is] signed with Ed25519 asymmetric keys". Wave 1 codebase contains zero per-line Ed25519 signatures; signing exists strictly for reversal envelopes and checkpoints. | Wave 1 Codebase (`src/security/kms_provider.py`, database schema); Production Architecture Scope | **Align Cryptographic Boundary:** Rephrase Core Invariant 2: underlying subledger transactions and bank statement lines are secured via sequential SHA-256 hash chaining and double-entry balance proofs; Ed25519 asymmetric digital signatures are applied strictly to allocation reversal authorization envelopes and immutable audit milestone checkpoints. | **GENUINELY RESOLVED** | Sec 4 (Invariant 2), Sec 14.1, Sec 14.2, Sec 16.1 | **NO** |
| **TECH-02** | **CRITICAL** | **VERIFIED** | **Truncation of Working Capital Piecewise Curves ($S_{\text{dso}}, S_{\text{dio}}$):** Section 12.2.3 replaced mathematical transfer functions with a 2-line textual summary. Independent audit confirmed that v3.1 contained no piecewise formulas and v3.3 introduced unratified curves. | Credit Risk Governance Framework; v3.1 Lines 480–500; v3.3 Lines 705–725 | **Formalize Governance & Provisional Curves (Policy Decision 2):** Explicitly state that no approved scoring curve exists in v3.1 or v3.3. In production, mark DSO and DIO component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`. Document the v3.3 5-tier piecewise transfer functions strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. BHS-4 composite scoring remains blocked. | **UNRESOLVED** | Sec 10.2, Sec 12.2.3, Sec 15.1 (TC-15, TC-16) | **YES** (Policy Decision 2) |
| **TECH-05** | **HIGH** | **VERIFIED** | **Missing 12-Field Schema Mapping for Bank Statement Canonical Framing:** Section 6.2 specified 2-digit tags `01` to `12` and framing `tag:type:len:val|`, but omitted the schema mapping defining which bank line attribute corresponds to which tag. Parser developers cannot generate deterministic $H_{\text{source\_line}}$ hashes. | IETF RFC 8785 (Canonical JSON) Analogue; Deterministic Hashing Architecture | **Provide Authoritative Schema Table:** Insert explicit 12-field mapping table: `01: account_id (T)`, `02: value_date (D)`, `03: post_date (D)`, `04: amount_paise (I)`, `05: direction (E)`, `06: bank_ref_no (T/N)`, `07: raw_narration (T)`, `08: norm_narration (T)`, `09: running_bal_paise (I/N)`, `10: check_number (T/N)`, `11: statement_row_index (I)`, `12: file_hash (T)`. | **GENUINELY RESOLVED** | Sec 6.1, Sec 6.2, Sec 15.1 (TC-11, TC-12) | **NO** |
| **TECH-08** | **LOW** | **VERIFIED** | **LaTeX Delimiter Formatting Glitch on TC-23:** Table row contained odd number of unescaped dollar signs (`\$10,000`), breaking Markdown table parsing and KaTeX rendering. | Markdown / KaTeX Parsing Specification | **Format Properly:** Standardize cell text to `Invoice USD 10,000 @ ₹84.00; Payment realized @ ₹84.50` and wrap math expressions in balanced delimiters `$\mathbf{+₹5,000.00}$`. | **GENUINELY RESOLVED** | Sec 15.1 (TC-23) | **NO** |
| **TECH-09** | **MEDIUM** | **VERIFIED** | **TC-01 Assertion & Output Column Incompleteness:** TC-01 listed RMC, Prime Cost, COGM, and COGS in expected assertions, but recalculated only RMC in output column; inputs column omitted labor, overhead, WIP, and FG adjustments. | Test Architecture Specification; v3.4 Sec 15.1 (TC-01) | **Fully Populate TC-01:** Include all input parameters in input column and provide full mathematical step-by-step traces for RMC ($₹51\text{L}$), Prime Cost ($₹66\text{L}$), COGM ($₹75\text{L}$), and COGS ($₹77\text{L}$) in the recalculation column. Note dependency on Policy Decision 1. | **PARTIALLY RESOLVED** | Sec 15.1 (TC-01) | **YES** (Tied to Decision 1) |
| **TECH-10** | **MEDIUM** | **VERIFIED** | **Database Table and Class Name Discrepancy:** Cited non-existent table `asymmetric_keys` and class `KmsKeyProvider`. Actual Wave 1 codebase uses table `audit_signing_public_keys` and class `KMSProvider`. | Database Schema (`supabase/migrations/`); `src/security/kms_provider.py` | **Correct Identifiers:** Update all references in Section 4 and Section 14.2 to `audit_signing_public_keys` and `KMSProvider` to maintain exact codebase alignment. | **GENUINELY RESOLVED** | Sec 4, Sec 14.2, Sec 17.1 | **NO** |
| **TECH-11** | **LOW** | **VERIFIED** | **Google Cloud KMS Hardware Protection Claim Inaccuracy:** Referenced forward deployment of "Cloud HSM (FIPS 140-2 Level 3) for Ed25519". GCP Cloud KMS does not support Ed25519 on HSM (strictly supports Ed25519 under `SOFTWARE` protection). | Google Cloud KMS CryptoKeyVersion Hardware Protection Level Documentation | **Technical Accuracy Note:** State that GCP Cloud KMS Ed25519 signing operates under `SOFTWARE` protection; Cloud HSM deployment requires algorithm migration to NIST P-256 (ECDSA) or RSA-PSS. | **GENUINELY RESOLVED** | Sec 14.2 | **NO** |
| **TECH-12** | **LOW** | **VERIFIED** | **Overlapping Piecewise Boundary at $B_{\text{mo}} = 0.0$:** Lines 664–665 defined `if 0.0 <= B_mo < 0.5` and `if B_mo <= 0.0`, creating an ambiguous condition at exactly $B_{\text{mo}} = 0.0$. | Mathematical Rigor & Continuous Piecewise Function Boundaries | **Correct Interval:** Adjust line 664 to open lower bound: `if 0.0 < B_mo < 0.5`. Strictly assign $S_{\text{buffer}} = 0.0$ when $B_{\text{mo}} \le 0.0$ or $C_{\text{unrestricted}} \le 0$. | **GENUINELY RESOLVED** | Sec 12.2.2 | **NO** |
| **TECH-14** | **MEDIUM** | **VERIFIED** | **Undefined Path 3 Narration Overlap Metric & Path 4 Stop-Words:** Path 3 specified "Narration Overlap Match" without defining algorithm. Path 4 mentioned "sparse / uninformative narration" without specifying uninformative token set. | Token Similarity Heuristics; Bank Narration Parsing Architecture | **Define Pipeline & Invariants:** Define Path 3 as Token Jaccard Similarity with proposed threshold $J(A, B) \ge 0.80$ (subject to empirical calibration). Fully specify tokenization, normalization, and stop-word list (`TRF, NEFT, RTGS, IMPS, UPI, CLEARING, BY TRANSFER`). Enforce invariant that all candidate matches under Path 3 and Path 4 are held for mandatory human review (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging. | **PARTIALLY RESOLVED** | Sec 6.3, Sec 6.4, Sec 15.1 (TC-32, TC-33) | **YES** (Confirmation of parameter & workflow) |
| **MATH-01** | **HIGH** | **VERIFIED** | **Zero-Obligation Liquidity Edge Case Contradiction ($S_{\text{cov}}$):** If $\text{Oblig}_{90} = 0$ but cash is zero ($C_{\text{unrestricted}} \le 0$), evaluating debt-free first awarded $S_{\text{cov}} = 100.0$, inflating $S_{\text{liq}}$ to 40.0 for an insolvent enterprise. | Financial Ratio Analysis & Solvency Risk Principles | **Establish Absolute Precedence Rule (Policy Decision 3):** Order-of-evaluation invariant: $C_{\text{unrestricted}} \le 0$ takes absolute precedence. If $C_{\text{unrestricted}} \le 0$, strictly assign $S_{\text{cov}} = 0.0$ with diagnostic code `LIQUIDITY_DEFICIT_ZERO_CASH`. Only if $C_{\text{unrestricted}} > 0$ and $\text{Oblig}_{90} = 0$ is $S_{\text{cov}} = 100.0$ awarded. | **PARTIALLY RESOLVED** | Sec 12.2.2, Sec 15.1 (TC-08, TC-29) | **YES** (Policy Decision 3) |
| **MATH-02** | **MEDIUM** | **VERIFIED** | **ICR Edge Case & Missing Data Status Ambiguity:** Missing explicit handling for enterprises with zero interest expense but outstanding debt, or missing EBIT data. | Corporate Credit Underwriting Standards | **Formalize Status Decision Tree:**  <br/>1. If $\text{Interest} > 0$ and $\text{EBIT}$ available $\implies \text{ICR} = \frac{\text{EBIT}}{\text{Interest}}$.  <br/>2. If $\text{Interest} = 0$ and Verified Debt-Free $\implies \text{Status: } \mathbf{NOT\_APPLICABLE\_DEBT\_FREE}$.  <br/>3. If $\text{Interest} = 0$ but Debt $> 0$ $\implies \mathbf{DATA\_INTEGRITY\_ANOMALY}$.  <br/>4. If $\text{EBIT}$ missing $\implies \mathbf{UNASSESSED (MISSING\_EBIT\_DATA)}$.  <br/>5. If $\text{Interest}$ missing $\implies \mathbf{UNASSESSED (MISSING\_INTEREST\_DATA)}$. | **GENUINELY RESOLVED** | Sec 10.3, Sec 15.1 (TC-40) | **NO** |
| **MATH-03** | **MEDIUM** | **VERIFIED** | **TC-18 Historical Disbursement Classification:** TC-18 listed "Disbursements ₹607.7L" without classifying which of the 10 MECE categories it represents. The source documents contain no itemized subledger evidence. | Bank Subledger Architecture; v3.1–v3.4 Sec 15.1 (TC-18) | **Disclose Test Assumption vs Evidenced Fact:** Explicitly acknowledge that classifying ₹607.7L as `OUTFLOW_TRADE_VENDOR` is an assumption adopted for test reproducibility, not an evidenced fact from source data. Document required source evidence (itemized bank debits, AP subledger, payroll/capex reconciliations). | **UNRESOLVED** | Sec 8.2, Sec 8.3, Sec 15.1 (TC-18) | **YES** (Confirmation of test assumption) |
| **ACCT-01** | **MEDIUM** | **VERIFIED** | **Overdraft Penal Interest Classification vs Ind AS 7:** Classifying overdraft penal interest as direct operating expenses (`OUTFLOW_OPERATING_EXPENSE`) contradicts Ind AS 7 §31 and §33 which mandates that all debt interest is Financing Cash Flows (CFF). | Ind AS 7 §31 (operative disclosure), §33 (financing rationale); AS 3 §30 | **Dual Classification Standard (Policy Decision 4):** In statutory cash flow accounting (Ind AS 7), classify penal interest under `OUTFLOW_FINANCING_DEBT` (CFF) with distinct subledger code. In management liquidity burn ($\text{Outflow}_{\text{mo}}$), exclude financing debt service (captured in $\text{Cov}_{90}$ and $\text{Oblig}_{90}$), preventing double-counting. Distinguish operating bank service charges (`OUTFLOW_OPERATING_EXPENSE`). | **PARTIALLY RESOLVED** | Sec 8.2, Sec 8.3, Sec 12.2.2 | **YES** (Policy Decision 4) |
| **SEC-01** | **HIGH** | **VERIFIED** | **Omission of Credit Bureau Report in Tier A Evidence Scope:** In v3.1 Section 13.1, Tier A required clean bank statements + MCA-21 charge search + credit bureau report + signed declaration. v3.4 dropped the credit bureau requirement. | RBI Digital Lending Guidelines 2022; v3.1 Sec 13.1 Line 571 | **Restore Bureau Report to Tier A:** Restore mandatory external commercial credit bureau search (CIR from CIBIL/Experian/Equifax/CRIF showing zero commercial debt) to Tier A evidentiary requirements. Align with RBI Digital Lending Guidelines. | **GENUINELY RESOLVED** | Sec 13.1, Sec 13.2, Sec 15.1 (TC-29) | **NO** |
| **FLOW-01** | **MEDIUM** | **VERIFIED** | **Level 1 Quarantine Clearance & Revenue Lifecycle Transitions:** The document stated quarantine does not permanently block an enterprise, but omitted the explicit state machine governing document replacement, re-audit, and clearance. | Revenue Audit Trail Architecture; v3.4 Sec 11.2 Lines 598–602 | **Formalize Clearance Lifecycle:** Add state machine in `revenue_validation_audit`: `QUARANTINED` $\to$ `SUBSTITUTE_DOCUMENT_UPLOADED` $\to$ `RECONCILIATION_VERIFIED` $\to$ `RELEASED_TO_STAGE_3`. Add sample validation payloads to TC-41 covering all 11 conditions. | **GENUINELY RESOLVED** | Sec 11.1, Sec 11.2, Sec 15.1 (TC-41), Sec 16.2 | **NO** |

---

## Section B. Comprehensive Resolution of the Six Focus Issues

### Issue 1 — DSO & DIO Working Capital Scoring Curves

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
- **Composite Gating:** The authoritative composite working capital score ($S_{\text{wc}}$) and the composite BHS score remain strictly **blocked** until both DPO and DSO/DIO curves receive formal Credit Risk Committee calibration and sign-off.

```mermaid
flowchart TD
    Raw["Raw DSO / DIO Computed from Subledger"] --> GatingCheck{"Evaluation Context"}
    GatingCheck -->|Production Credit Underwriting| BlockProd["Component Status: UNASSESSED<br/>(SCORING_FUNCTION_PENDING_APPROVAL)<br/>Composite S_wc: BLOCKED"]
    GatingCheck -->|Internal Operational Diagnostic UI| DiagUI["Evaluate Candidate Piecewise Curve<br/>Badge: [PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]<br/>Display Metric & Sub-Score for Monitoring Only"]
```

---

### Issue 2 — Manufacturing Cost Accounting (Ind AS 2 / AS 2 / CAS-6)

#### 1. Mathematical & Accounting Analysis of v3.4
In v3.4 Section 9.2 lines 498–509, the enterprise dataset is specified as:
- Gross Raw Materials Available: $₹61,00,000.00$
- Closing Stock: $₹8,80,000.00$ $\implies$ Materials Subtracted: $61,00,000 - 8,80,000 = ₹52,20,000.00$
- Deductions applied in formula:
  - Normal process waste: $₹1,00,000.00$
  - Abnormal waste: $₹50,00,0.00$
  - NRV write-down: $₹50,000.00$
  - Physical shortage: $₹20,000.00$
  - Total deductions: $₹2,20,000.00$
  - Yielding: $\text{RMC} = 52,20,000 - 2,20,000 = \mathbf{₹50,00,000.00}$
- Downstream additions:
  - Direct Labor: $₹12,00,000.00$
  - Direct Expenses: $₹3,00,000.00$
  - $\implies \text{Prime Cost} = 50\text{L} + 12\text{L} + 3\text{L} = \mathbf{₹65,00,000.00}$
  - Factory Overhead: $₹8,00,000.00$
  - WIP Adjustment: $+₹1,00,000.00$
  - $\implies \text{COGM} = 65\text{L} + 8\text{L} + 1\text{L} = \mathbf{₹74,00,000.00}$
  - FG Adjustment: $+₹2,00,000.00$
  - $\implies \text{COGS} = 74\text{L} + 2\text{L} = \mathbf{₹76,00,000.00}$

#### 2. The Inconsistencies Identified
1. **Normal Waste Vanishing from Production Cost:** Normal process waste ($₹1,00,000.00$) was deducted from material availability, but was never added back in Direct Costs ($₹15\text{L}$), Overhead ($₹8\text{L}$), WIP ($+₹1\text{L}$), or FG ($+₹2\text{L}$). Consequently, ₹1L vanished from inventoriable cost, violating Ind AS 2 §16(a).
2. **Double-Deduction vs Timing of NRV Write-Down:** Under Ind AS 2 paragraphs 28 through 34, inventories are written down to net realisable value on an item-by-item basis, and paragraph 34 requires write-downs to be recognized as an expense in P&L in the period they occur. If the ₹8,80,000 closing stock is *already* valued at lower of cost and NRV, deducting ₹50,000 again in the consumption equation double-counts the write-down.

#### 3. Explicit Conditional Assumptions for Proposed Figures
The proposed reconciled figures ($\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$) are **conditional on two explicit accounting assumptions**:
- **Assumption 1 (Normal Process Waste Absorption):** Under Ind AS 2 §10 and §16(a), normal process waste is an unavoidable cost of bringing goods to their present location and condition. Only abnormal waste is excluded from inventory cost. In statutory financial reporting under Schedule III Part II of the Companies Act 2013, raw materials consumed represents total raw materials issued into production, including normal process shrinkage. Therefore, normal waste remains absorbed within RMC:
  $$\text{RMC} = 52,20,000 - 50,000\text{ (Abnormal)} - 50,000\text{ (NRV)} - 20,000\text{ (Shortage)} = \mathbf{₹51,00,000.00}$$
  *(Alternatively, under Cost Accounting Standard CAS-6 §5.1.3, normal waste is credited against materials and charged to conversion costs: Direct Material Embodied ₹50L + Normal Scrap Cost ₹1L in Conversion Costs $\implies$ Prime Cost remains identically ₹66L).*
- **Assumption 2 (Closing Inventory Gross Valuation):** The ₹8,80,000.00 closing inventory represents physical stock at **gross cost** prior to the balance-sheet-date NRV write-down. Carrying closing inventory on the balance sheet at net realisable value of $8,80,000 - 50,000 = \mathbf{₹8,30,000.00}$ allows the ₹50,000 write-down to be expensed to P&L under Ind AS 2 §34 without double-deduction.

$$\begin{aligned}
\mathbf{\text{Raw Material Consumed (RMC)}} &= \mathbf{₹51,00,000.00} \\
\mathbf{\text{Prime Cost}} &= 51,00,000 + 12,00,000 + 3,00,000 = \mathbf{₹66,00,000.00} \\
\mathbf{\text{Cost of Goods Manufactured (COGM)}} &= 66,00,000 + 8,00,000 + 1,00,000 = \mathbf{₹75,00,000.00} \\
\mathbf{\text{Cost of Goods Sold (COGS)}} &= 75,00,000 + 2,00,000 = \mathbf{₹77,00,000.00}
\end{aligned}$$

---

### Issue 3 — E-Invoice Cryptographic Verification (CBIC / NIC / IRP & Rule 48(4))

#### 1. Technical Nature of the IRN and Signed Object
- **IRN is a Hash, Not a Signature:** The Invoice Reference Number (IRN) is a 64-character hexadecimal SHA-256 hash digest generated from concatenation of supplier GSTIN, financial year, document type, and document number:
  $$\text{IRN} = \text{SHA-256}(\text{Supplier\_GSTIN} + \text{Fin\_Year} + \text{Doc\_Type} + \text{Doc\_Num})$$
  No private key or public key is associated with the IRN itself.
- **Signed QR Code JWT:** The cryptographically signed object generated by the IRP is the **Signed QR Code JWT** (and Signed Invoice JSON). The JWT payload contains key invoice parameters and is digitally signed by the IRP using RSA with SHA-256 (`RS256`).

#### 2. Multi-IRP Public Key Infrastructure
In India, e-invoices are generated across multiple authorized Invoice Registration Portals (IRPs):
- IRP 1: National Informatics Centre (NIC)
- IRP 2: National Informatics Centre (NIC)
- IRP 3: Cygnet (Clear / Cygnet Infotech)
- IRP 4: IRIS Business Services
- IRP 5: Adaequare
- IRP 6: Ernst & Young (EY)

Each IRP signs with its own distinct asymmetric private key and X.509 certificate. Verification cannot rely on a single static `NIC_QR_PublicKey.cer`. The verification engine must dynamically resolve the appropriate public certificate using the `kid` (Key ID) header in the JWT or the authorized IRP certificate registry, verifying signature validity, expiry, and revocation.

#### 3. Statutory Turnover Scope & Sectoral Exemptions (Rule 48(4))
- **Turnover Threshold:** Under Rule 48(4) of the CGST Rules, 2017 read with Notification No. 10/2023–Central Tax, mandatory e-invoicing applies only to registered suppliers whose **aggregate turnover in any preceding financial year from 2017-18 onwards exceeds ₹5 Crore**.
- **Statutory Exemptions:** Under Notification No. 13/2020–Central Tax (as amended), the following entities are legally exempt from e-invoicing regardless of turnover:
  1. Special Economic Zone (SEZ) Units
  2. Insurers, Banking companies, and Financial Institutions, including NBFCs
  3. Goods Transport Agencies (GTA) supplying services in relation to transportation of goods by road
  4. Suppliers of passenger transportation service
  5. Suppliers of service by way of admission to exhibition of cinematograph films in multiplex screens
  6. Government departments and local authorities
- **Verification Rule:** Condition 10 must NOT quarantine invoices from suppliers with turnover $\le ₹5\text{ Crore}$ or exempt entities for lacking an IRN. Such invoices must be validated under standard GST tax invoice rules (Rule 46) without requiring a Signed QR Code JWT.

---

### Issue 4 — Overdraft Penal Interest & Cash-Flow Classification (Ind AS 7)

#### 1. Operative Provisions of Ind AS 7
- **Operative Disclosure Requirement (Ind AS 7 Paragraph 31):**
  > *"Cash flows from interest and dividends received and paid shall each be disclosed separately. Each shall be classified in a consistent manner from period to period as either operating, investing or financing activities."*
- **Classification Rationale (Ind AS 7 Paragraph 33):**
  > *"Interest paid and interest and dividends received may be classified as financing cash flows and investing cash flows respectively, because they are costs of obtaining financial resources or returns on investments."*

#### 2. Penal Interest vs Operating Bank Service Charges
Under Indian accounting principles and the Companies Act 2013:
- **Operating Bank Service Charges:** Folio fees, ledger maintenance charges, processing fees, RTGS/NEFT charges, and cheque bounce charges are payments for services rendered by the bank. They are classified as Operating Cash Flows under `OUTFLOW_OPERATING_EXPENSE` (subledger code `OUTFLOW_BANK_SERVICE_CHARGES`).
- **Overdraft Interest (Regular and Penal):** Penal interest charged on an overdrawn cash credit or overdraft facility is compensation to the lender for financial default and breach of sanctioned borrowing limits. Legally and economically, it is part of the cost of obtaining debt finance. It is classified under Financing Cash Flows under `OUTFLOW_FINANCING_DEBT` (subledger code `OUTFLOW_OVERDRAFT_INTEREST_PENAL`).

#### 3. Dual Classification Standard (Statutory CFF vs Management Burn)
- **Statutory Cash Flow Statements (Ind AS 7):** Classified strictly under `OUTFLOW_FINANCING_DEBT` (Financing Cash Outflow).
- **Management Liquidity Burn ($\text{Outflow}_{\text{mo}}$ in Section 12.2.2):** Excluded from monthly operating cash drain. $\text{Outflow}_{\text{mo}}$ captures operational working capital burn. Debt service and penal interest are explicitly evaluated in the Debt Service / Liquidity Coverage metrics ($\text{Cov}_{90}$ and $\text{Oblig}_{90}$). Including penal interest in $\text{Outflow}_{\text{mo}}$ would double-count the penalty as both an operational drain and a contractual debt obligation.

---

### Issue 5 — TC-18 Disbursement Classification

#### 1. Evaluation of Source Data
In v3.1 through v3.4 Section 15.1 (TC-18), the benchmark inputs are:
- Historical 365-day Collections: $₹696.2\text{ Lakh}$
- Historical 365-day Disbursements: $₹607.7\text{ Lakh}$
- Historical 365-day Operating Expenses: $₹180.0\text{ Lakh}$
- Historical 365-day GST / Direct Tax: $₹25.2\text{ Lakh}$
- Contractual Forward 365-day Debt Service: Principal $₹24.0\text{ Lakh}$, Interest $₹10.8\text{ Lakh}$ (Total $₹34.8\text{ Lakh}$)

#### 2. Test Assumption vs Evidenced Fact
The repository contains **no itemized subledger transaction records** establishing the composition of the ₹607.7 Lakh disbursement. While mapping this amount to `OUTFLOW_TRADE_VENDOR` allows the CFADS calculation to balance:
$$\text{OCF} = 696.2 - 607.7 - 180.0 - 25.2 = -116.7\text{ Lakh}$$
$$\text{CFADS} = \text{OCF} - \text{Mandatory Capex} - \text{Tax} = -116.7 - 0 - 0 = -116.7\text{ Lakh}$$
$$\text{DSCR} = \frac{-116.7}{34.8} = -3.35$$

This mapping is strictly an **assumption adopted for test reproducibility**, NOT an evidenced fact established by source data.

#### 3. Required Source Evidence to Conclusively Verify
To conclusively prove the classification in production:
1. Transaction-level bank statement debit line items with categorized counterparty beneficiary details.
2. Trade accounts payable subledger reconciling debits to vendor purchase invoices.
3. Payroll and fixed asset registers confirming that wages and capex were not commingled in the ₹607.7L figure.

---

### Issue 6 — Deduplication Token Jaccard Threshold ($J \ge 0.80$)

#### 1. Nature of the Parameter
The $J \ge 0.80$ threshold proposed for Path 3 narration matching is an **engineering heuristic design parameter**, designated as `DEDUP_JACCARD_THRESHOLD_V1 = 0.80`. It is subject to empirical calibration against real-world Indian banking narrations.

#### 2. Deterministic String Processing & Tokenization Pipeline
```mermaid
flowchart LR
    RawNarr["Raw Narration String"] --> Norm["Step 1: Normalization (Uppercase, Strip Special Chars)"]
    Norm --> Mask["Step 2: Contextual Token Masking (Acct Nos -> [ACCT])"]
    Mask --> StopWords["Step 3: Banking Stop-Word Removal (NEFT, RTGS, etc.)"]
    StopWords --> TokenSet["Step 4: Generate Discrete Token Set A"]
    TokenSet --> Jaccard["Step 5: Jaccard Similarity J = |A ∩ B| / |A ∪ B|"]
```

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

## Section C. Corrected Policy Decision Register (Five Mandatory Decisions)

```mermaid
flowchart TD
    subgraph DecisionTree["Five Mandatory Policy Decisions"]
        D1["Decision 1: Manufacturing Cost Accounting<br/>(Normal Waste & Closing Stock NRV)"]
        D2["Decision 2: Working Capital Scoring<br/>(DSO & DIO Curves)"]
        D3["Decision 3: Zero-Obligation Liquidity<br/>(S_cov Precedence)"]
        D4["Decision 4: Overdraft Penal Interest<br/>(Ind AS 7 Classification)"]
        D5["Decision 5: Tier B BHS-4 Eligibility<br/>(Provisional Badging)"]
    end
    
    D1 --> Choice1["Choice A: Schedule III Statutory Presentation<br/>RMC=₹51L, Prime Cost=₹66L, COGM=₹75L, COGS=₹77L<br/>(Conditional on explicit absorption & valuation assumptions)"]
    D2 --> Choice2["Choice B: Retain Component Scores UNASSESSED<br/>Document v3.3 Curves strictly as PROVISIONAL Candidates for UI;<br/>BHS-4 Composite Scoring Blocked"]
    D3 --> Choice3["Choice A: Absolute Cash-Depletion Precedence<br/>If C_unrestricted <= 0, S_cov = 0.0;<br/>Only if C > 0 and Oblig_90 = 0 is S_cov = 100.0"]
    D4 --> Choice4["Choice C: Dual Classification Standard<br/>Statutory CFF for Penal Interest; Excluded from Outflow_mo"]
    D5 --> Choice5["Choice A: Preserve Approved v3.1 Policy with Precise Badging<br/>Permit BHS-4 with Mandatory Badge [BHS-4: PROVISIONAL]"]
```

---

### Decision 1 — Manufacturing Cost Accounting & Normal Waste Treatment

- **Existing Rule in v3.4:** Section 9.2 deducted ₹1,00,000 normal waste from materials available to force $\text{RMC} = ₹50,00,000.00$, but omitted it from conversion costs, causing ₹1,00,000 to vanish from total product cost ($\text{Prime Cost} = ₹65\text{L}, \text{COGM} = ₹74\text{L}, \text{COGS} = ₹76\text{L}$).
- **The Accounting Standard:** Under Ind AS 2 §16(a), normal process waste is an inventoriable technical cost that must be absorbed into product cost. Under Ind AS 2 §34, inventory write-downs to NRV are recognized as an expense in P&L in the period they occur.
- **Available Choices:**
  - **Choice A (Statutory Financial Reporting Method — Ind AS 2 / Schedule III) [RECOMMENDED]:** Recognize normal process waste as an integral part of raw material consumed:
    $$\mathbf{\text{RMC} = ₹51,00,000.00}, \quad \mathbf{\text{Prime Cost} = ₹66,00,000.00}, \quad \mathbf{\text{COGM} = ₹75,00,000.00}, \quad \mathbf{\text{COGS} = ₹77,00,000.00}$$
    *Explicit Conditional Assumptions:* (1) Normal waste is absorbed into production cost; (2) Closing inventory of ₹8.80L is gross cost before the ₹50,000 NRV adjustment (yielding net closing inventory ₹8.30L on the balance sheet and expensing ₹50,000 to P&L).
  - **Choice B (Cost Accounting Standard Method — CAS-6 / CAS-4):** Isolate physical material embodied in finished goods as $\text{Direct Material Embodied} = \mathbf{₹50,00,000.00}$, and charge $\text{Normal Scrap Cost} = \mathbf{+₹1,00,000.00}$ into conversion costs. Both yield identical product totals ($\text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$).
  - **Choice C (Force Old Numbers ₹50L / ₹65L / ₹74L / ₹76L):** Statutorily non-compliant and mathematically irreconcilable (REJECTED).
- **Recommended Choice:** **Choice A** as the primary statutory presentation, with **Choice B** as an explanatory technical costing note.
- **Financial & Product Impact:** Ensures 100% compliance with Ind AS 2 and Companies Act Schedule III; prevents trial balance leakage.
- **User Approval Required:** **YES.** Formal ratification of the reconciled figures ($\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$) and their explicit conditional assumptions.

---

### Decision 2 — Working Capital Scoring Curves for DSO and DIO

- **Existing Rule in v3.4:** Section 12.2.3 provided a 2-line textual summary. Independent audit confirmed that v3.1 contained no piecewise formulas and v3.3 proposed unratified curves.
- **The Risk Governance Problem:** While sector weights are approved, the Credit Risk Committee has not calibrated or ratified empirical transfer functions for DSO and DIO. Publishing unratified curves as authoritative credit policies violates risk governance.
- **Available Choices:**
  - **Choice A (Formal Operational Gating):** Mark $S_{\text{dso}}$ and $S_{\text{dio}}$ as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`, with no curves displayed anywhere.
  - **Choice B (Provisional Diagnostic UI Display with Authoritative Composite Gating) [RECOMMENDED]:** State clearly that no approved scoring curve exists in v3.1 or v3.3. In production underwriting, mark DSO and DIO component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`. Document the v3.3 5-tier piecewise formulas strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. BHS-4 composite scoring remains blocked until formal committee approval.
- **Recommended Choice:** **Choice B.** Unblocks front-end telemetry and UI dashboards while maintaining strict credit risk governance.
- **Financial & Product Impact:** Preserves credit underwriting integrity while giving development teams deterministic algorithms for prototype diagnostics.
- **User Approval Required:** **YES.** Credit Risk Committee sign-off on the provisional candidate curves and gating rules.

---

### Decision 3 — Zero-Obligation Liquidity Coverage ($S_{\text{cov}}$)

- **Existing Rule in v3.4:** Awarded $S_{\text{cov}} = 100.0$ if $\text{Oblig}_{90} = 0$, but $S_{\text{cov}} = 0.0$ if $C_{\text{unrestricted}} \le 0$. If cash was zero and debt was zero, evaluating debt-free first awarded 100.0, falsely inflating $S_{\text{liq}}$ to 40.0 for a bankrupt business.
- **The Financial Problem:** Cash depletion is an immediate existential insolvency event that must override debt-free status.
- **Available Choices:**
  - **Choice A (Absolute Cash-Depletion Precedence) [RECOMMENDED]:** Enforce strict order-of-evaluation invariant:
    1. If $C_{\text{unrestricted}} \le 0 \implies \mathbf{S_{\text{cov}} = 0.0}$ with diagnostic status `LIQUIDITY_DEFICIT_ZERO_CASH`.
    2. If $C_{\text{unrestricted}} > 0$ and $\text{Oblig}_{90} = 0 \implies \mathbf{S_{\text{cov}} = 100.0}$.
    3. If $C_{\text{unrestricted}} > 0$ and $\text{Oblig}_{90} > 0 \implies$ Normal $\text{Cov}_{90}$ ratio evaluation.
  - **Choice B (Non-Applicable Gating):** Assign $S_{\text{cov}} = \text{NOT_APPLICABLE}$ for zero-obligation entities, reweighting the liquidity pillar. (REJECTED: Violates anti-renormalization rule).
- **Recommended Choice:** **Choice A.**
- **Financial & Product Impact:** Prevents false-positive liquidity scores for distressed zero-cash MSMEs.
- **User Approval Required:** **YES.** Risk policy confirmation of the evaluation precedence order.

---

### Decision 4 — Overdraft Penal Interest Accounting Classification

- **Existing Rule in v3.4:** Classified overdraft penal interest as direct operating expenses (`OUTFLOW_OPERATING_EXPENSE`).
- **The Accounting Standard:** Under Ind AS 7 §31 and §33, all interest payments are costs of obtaining finance and must be classified as Financing Cash Flows (CFF). Operating bank service charges are operating expenses.
- **Available Choices:**
  - **Choice A (Strict Statutory Ind AS 7 Classification):** Classify all interest under `OUTFLOW_FINANCING_DEBT`; classify service charges under `OUTFLOW_OPERATING_EXPENSE`.
  - **Choice B (Dual Classification Standard) [RECOMMENDED]:** In statutory cash flow subledgers (Section 8.2), classify penal interest under `OUTFLOW_FINANCING_DEBT` (CFF) pursuant to Ind AS 7 §31/33 with distinct subledger code. In management monthly liquidity burn ($\text{Outflow}_{\text{mo}}$ in Section 12.2.2), exclude financing debt service (captured in $\text{Cov}_{90}$ and $\text{Oblig}_{90}$), preventing double-counting.
- **Recommended Choice:** **Choice B.**
- **Financial & Product Impact:** Guarantees statutory compliance under Companies Act Section 133 while maintaining precision in credit scoring.
- **User Approval Required:** **YES.** Confirmation of the dual accounting classification standard.

---

### Decision 5 — Tier B BHS-4 Eligibility & Evidentiary Badging

- **Existing Rule in v3.4:** Called Tier B "verified debt-free", contradicting Section 13.1 which badged Tier B as an uncorroborated bank finding with bureau search pending.
- **The Regulatory Standard:** Under the CIC Act 2005 and RBI Digital Lending Guidelines 2022, uncorroborated bank statements cannot establish verified debt-free status.
- **Available Choices:**
  - **Choice A (Preserve Approved v3.1 Policy with Precise Badging) [RECOMMENDED]:** Preserve the approved v3.1 policy allowing Tier B enterprises to receive BHS-4, but strictly with the mandatory caution badge:
    $$\mathbf{[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING / UNCORROBORATED NO-DEBT FINDING]}$$
    Strip all language describing Tier B as "verified debt-free". Assign debt status $\mathbf{PROVISIONAL\_NOT\_APPLICABLE\_DEBT\_FREE}$. Restrict "verified debt-free" strictly to Tier A.
  - **Choice B (Strict Credit Halt):** Block BHS-4 completely for Tier B until external bureau search is uploaded. (REJECTED: Overly restrictive for MSME onboarding).
- **Recommended Choice:** **Choice A.**
- **Financial & Product Impact:** Protects UrsBiz from regulatory liability while preserving progressive onboarding conversion.
- **User Approval Required:** **YES.** User sign-off on the tightened nomenclature and badging.

---

## Section D. Cross-Document Consistency Propagation Plan

Every correction in Section A and policy decision in Section C must be propagated across all dependent document sections in `v3.5`:

### 1. Section 4: Architectural Scope & Core Invariants
- **Invariant 2 (Line 64):** Rephrase to state that underlying transactions and bank statement lines rely on sequential SHA-256 hash chaining and double-entry balance proofs; Ed25519 digital signatures apply strictly to allocation reversal envelopes and immutable audit milestone checkpoints.
- **Table & Class Names (Line 75):** Update `asymmetric_keys` to `audit_signing_public_keys` and `KmsKeyProvider` to `KMSProvider`.

### 2. Section 6: Deduplication & Canonical Serialization
- **Section 6.2 (Lines 228–240):** Insert authoritative 12-field schema table mapping positional tags `01` through `12` for bank statement lines.
- **Section 6.3 & 6.4 (Lines 310–338):** Fully specify the Token Jaccard pipeline ($J \ge 0.80$ as provisional parameter); document banking stop-word list; enforce mandatory human review invariant (`CROSS_FILE_OVERLAP_REVIEW_REQUIRED`) with zero automated merging.

### 3. Section 8: Cash-Flow Calculations & Subledgers
- **Section 8.1 (Line 404):** Remove prompt leak text; format math block cleanly: `strictly $+₹50,00,000.00 - ₹50,00,000.00 \equiv \mathbf{₹0.00}$ (Perfect contra elimination)`.
- **Section 8.2 (Lines 410–423):** Restore `INFLOW_CAPITAL_INFUSION` (CFF). Add operating bank fees to `OUTFLOW_OPERATING_EXPENSE`.
- **Section 8.3 (Lines 430–445):** Restore `OUTFLOW_FINANCING_DEBT_UNSPLIT` policy gating solvency (`UNASSESSED (UNSPLIT_LOAN_EMI)`). Classify penal interest under `OUTFLOW_FINANCING_DEBT` (CFF) with exclusion from $\text{Outflow}_{\text{mo}}$. Disclose that mapping TC-18 ₹607.7L to `OUTFLOW_TRADE_VENDOR` is a test assumption.

### 4. Section 9: Manufacturing, Trading & Inventory (Ind AS 2)
- **Section 9.2 (Lines 498–509):** Update worked example: $\mathbf{\text{RMC} = ₹51,00,000.00}$, $\mathbf{\text{Prime Cost} = ₹66,00,000.00}$, $\mathbf{\text{COGM} = ₹75,00,000.00}$, $\mathbf{\text{COGS} = ₹77,00,000.00}$. Document explicit conditional assumptions (normal waste absorption and closing stock gross valuation). Add CAS-6 technical cost reconciliation note.

### 5. Section 10: Working Capital & ICR Diagnostic
- **Section 10.2 (Lines 550–555):** Reiterate DPO approval gate. State that DSO and DIO curves are unapproved; mark component scores `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)`.
- **Section 10.3 (Lines 565–571):** Expand ICR decision tree: add statuses `NOT_APPLICABLE_DEBT_FREE`, `DATA_INTEGRITY_ANOMALY`, `UNASSESSED (MISSING_EBIT_DATA)`, and `UNASSESSED (MISSING_INTEREST_DATA)`.

### 6. Section 11: Revenue Validation & Precedence (Ind AS 21 & Rule 48(4))
- **Section 11.2 (Line 583, Condition 1):** Permit ISO 4217 foreign currencies for export transactions with valid spot exchange rate metadata.
- **Section 11.2 (Line 592, Condition 10):** Rewrite to verify IRP RS256 signature on Signed QR Code JWT; restrict mandatory scope to $> ₹5\text{ Cr}$ suppliers under Rule 48(4) (excluding exempt sectors); validate sub-₹5 Cr suppliers under Rule 46.
- **Section 11.2 (Lines 598–602):** Document state machine lifecycle for quarantined document resolution in `revenue_validation_audit`.

### 7. Section 12: Business Health Score (BHS) Framework
- **Section 12.2.2 (Lines 664–676):** Fix piecewise boundary to open lower bound ($0.0 < B_{\text{mo}} < 0.5$). Enforce $C_{\text{unrestricted}} \le 0$ precedence over $\text{Oblig}_{90} = 0$ in $S_{\text{cov}}$ ($S_{\text{cov}} = 0.0$ when cash is zero). Exclude financing debt service from $\text{Outflow}_{\text{mo}}$.
- **Section 12.2.3 (Lines 681–684):** Document v3.3 5-tier curves strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. Confirm BHS-4 composite scoring blocked.
- **Section 12.2.4 (Lines 704–709):** Strip "verified debt-free" label from Tier B; replace with `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Maintain BHS-6 `UNASSESSED` anti-renormalization rule.
- **Section 12.2.5 (Lines 728–730):** Restore complete mathematical formulas for $C_1$, $S_{\text{c1}}$, $HHI$, and $S_{\text{hhi}}$, along with missing customer metadata gating and single-client concentration rules.

### 8. Section 13: Five-Tier Debt Verification Architecture
- **Section 13.1 (Lines 746–748):** Restore commercial credit bureau report to Tier A. Redesignate Tier B with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`.

### 9. Section 14: Cryptographic Boundaries & Infrastructure
- **Section 14.2 (Lines 779–782):** Clarify that Cloud KMS Ed25519 operates under `SOFTWARE` protection; Cloud HSM requires algorithm migration to P-256. Correct class to `KMSProvider` and table to `audit_signing_public_keys`.

### 10. Section 15: Acceptance Test Inventory (TC-01 through TC-41)
- **TC-01 (Line 793):** Fully populate inputs and update assertions to $\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$.
- **TC-07 (Line 816):** Explicitly annotate that BHS-4 composite execution is currently gated pending DPO and DSO/DIO calibration.
- **TC-18 (Line 802):** Explicitly note that vendor classification of ₹607.7L is a test assumption.
- **TC-23 (Line 807):** Fix LaTeX delimiter formatting glitch (`Invoice USD 10,000`).
- **TC-41 (Line 825):** Fully populate sample test payloads covering all 11 Level 1 conditions.

---

## Section E. Final Ordered 22-Step Correction Checklist for v3.5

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
- [ ] **Step 11: Section 10.3 ICR Diagnostic Decision Tree:** Add explicit branches for zero interest with zero debt (`NOT_APPLICABLE_DEBT_FREE`), zero interest with active debt (`DATA_INTEGRITY_ANOMALY`), missing EBIT, and missing interest data.
- [ ] **Step 12: Section 11.2 Level 1 Condition 1 (Currency):** Permit ISO 4217 foreign currencies for export transactions with spot exchange rate metadata.
- [ ] **Step 13: Section 11.2 Level 1 Condition 10 (E-Invoice):** Rewrite to verify IRP RS256 signature on Signed QR Code JWT; restrict mandatory scope to $> ₹5\text{ Cr}$ suppliers under Rule 48(4) (excluding exempt sectors); validate sub-₹5 Cr suppliers under Rule 46.
- [ ] **Step 14: Section 11.2 Quarantine Lifecycle:** Document state transition rules in `revenue_validation_audit` for document replacement and release.
- [ ] **Step 15: Section 12.2.2 Liquidity Score Intervals:** Adjust $S_{\text{buffer}}$ lower bound to open interval ($0.0 < B_{\text{mo}} < 0.5$). Enforce $C_{\text{unrestricted}} \le 0$ precedence over $\text{Oblig}_{90} = 0$ in $S_{\text{cov}}$ ($S_{\text{cov}} = 0.0$ when cash is zero). Exclude financing debt service from $\text{Outflow}_{\text{mo}}$.
- [ ] **Step 16: Section 12.2.3 DSO and DIO Curves:** Document v3.3 5-tier curves strictly as provisional candidate curves for diagnostic UI display, badged `[PROVISIONAL_CALIBRATION_PENDING_COMMITTEE_APPROVAL]`. Confirm BHS-4 composite scoring blocked.
- [ ] **Step 17: Section 12.2.4 Debt-Free Terminology:** Strip "verified debt-free" label from Tier B; replace with `PROVISIONAL_BANK_OBSERVED_ZERO_DEBT`. Reiterate BHS-6 `UNASSESSED` anti-renormalization rule.
- [ ] **Step 18: Section 12.2.5 Customer Concentration:** Restore full mathematical formulas for $C_1$, $S_{\text{c1}}$, $HHI$, and $S_{\text{hhi}}$, along with missing customer metadata gating and single-client concentration rules.
- [ ] **Step 19: Section 13.1 Tier A & B Architecture:** Restore credit bureau report to Tier A evidence scope. Redesignate Tier B with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`.
- [ ] **Step 20: Section 14.2 Cloud KMS Claims:** Clarify that Cloud KMS Ed25519 operates under `SOFTWARE` protection; Cloud HSM requires algorithm migration to P-256. Correct class to `KMSProvider` and table to `audit_signing_public_keys`.
- [ ] **Step 21: Section 15 Acceptance Tests:** Update TC-01 (recalculated outputs ₹51L, ₹66L, ₹75L, ₹77L), TC-07 (DPO and DSO/DIO gating note), TC-18 (vendor disbursement test assumption note), TC-23 (LaTeX delimiter cleanup), and TC-41 (sample Level 1 payloads).
- [ ] **Step 22: Automated Verification Script:** Update `verify_v3_5.py` to assert all 22 corrections and execute 100% clean validation pass.

---

## Section F. Final Readiness Status

```
BLOCKED — USER POLICY DECISIONS REQUIRED
```

### Exact Reason for Blocked Status:
1. **Exhaustive Technical & Forensic Preparation Complete:** All 22 findings identified during the independent forensic audit have been completely investigated, cross-checked against statutory standards (Ind AS 2, Ind AS 7, Ind AS 21, CGST Rule 48(4), RBI CIC Regulations), and mapped to deterministic architectural resolutions.
2. **User Decisions Mandated Before Document Authoring:** The single-pass creation of `docs/WAVE_2_FINAL_ARCHITECTURE_PROPOSAL_v3.5.md` cannot proceed until the user formally reviews and approves the five policy decisions in Section C:
   - **Decision 1:** Ratification of the reconciled manufacturing figures ($\text{RMC} = ₹51\text{L}, \text{Prime Cost} = ₹66\text{L}, \text{COGM} = ₹75\text{L}, \text{COGS} = ₹77\text{L}$) and acceptance of the explicit conditional assumptions (normal waste absorption under Ind AS 2 §16(a) and gross closing inventory valuation prior to NRV write-down).
   - **Decision 2:** Ratification of designating DSO and DIO component scores as `UNASSESSED (SCORING_FUNCTION_PENDING_APPROVAL)` in production, retaining v3.3 piecewise curves strictly as provisional candidate curves for diagnostic UI display, and blocking BHS-4 composite scoring.
   - **Decision 3:** Ratification of absolute cash-depletion precedence in liquidity coverage ($C_{\text{unrestricted}} \le 0 \implies S_{\text{cov}} = 0.0$ with `LIQUIDITY_DEFICIT_ZERO_CASH`), preventing false-positive scoring for insolvent firms.
   - **Decision 4:** Ratification of the dual classification standard for overdraft penal interest (statutory CFF under Ind AS 7 §31/33 with distinct subledger code, excluded from $\text{Outflow}_{\text{mo}}$ in management liquidity burn).
   - **Decision 5:** Ratification of Tier B badging nomenclature (`PROVISIONAL_BANK_OBSERVED_ZERO_DEBT` with mandatory badge `[BHS-4: PROVISIONAL — BUREAU SEARCH PENDING]`), reserving "verified debt-free" strictly for Tier A.
   - **Assumption Confirmation:** User confirmation that classifying ₹607.7 Lakh in TC-18 as `OUTFLOW_TRADE_VENDOR` is an accepted test assumption pending itemized source data.

> [!CAUTION]
> **Implementation Authorization Status:**
> **Wave 2 implementation authorization remains strictly WITHHELD.** This register authorizes only the subsequent design-document editing pass. Zero application code, migrations, database records, or Git branches may be modified.
