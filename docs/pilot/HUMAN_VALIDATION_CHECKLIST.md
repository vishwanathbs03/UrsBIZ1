# Human Validation & Pilot Gate Checklist (Post R36/R37 Final Pass)

No item below may be marked complete without real human evidence, signatures, or external environment access. **Real customer onboarding remains ON HOLD (`R42 = HOLD`). Stopped before `R43`.**

## 1. Required Owner Engineering & Policy Decisions
- [ ] **Wave 1.1 Audit Stored Procedures DDL:** Authoritative DDL (or formal retirement) for `record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key`, `revoke_audit_public_key` ([WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md](WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md)).
- [ ] **Anonymous Walk-In Repeat Rate Contract:** Confirm `repeat_rate_pct = None` when `total_customers == 0` and approve updating `test_r16_r17_r18_analytics_workbench_period.py:132`.
- [ ] **Wave 2 `D-11` vs `D-14` Swap (`R58`):** Reconcile canonical table vs summary in `WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md`, plus the 6 owner decisions (`D-01`, `D-05/D-14`, `D-15`, `D-08`, `D-07`, `D-06`).
- [ ] **Legacy `chat_sessions` (`business_id=NULL`) Policy:** Confirm permanent read-blocked preservation vs separate general workspace.

## 2. Customer Discovery & Scope Sign-Off (R07–R09)
- [ ] Conduct 3–10 consenting wholesaler interviews (`R07_DISCOVERY_SESSION_GUIDE.md`).
- [ ] Collect ≥2 real redacted exports and compare against incumbent tool (`R08_WORKFLOW_COMPARISON_EMPTY.md`).
- [ ] Sign `R09_PILOT_SCOPE_DECISION_LOG.md` confirming cohort & exclusions.

## 3. Live AI & Fluent Kannada Language Review (R32–R33, R36)
- [ ] Run paired L1–L10 EN/KN/mixed evaluation (`Language_Evaluation.md`) with an authorized live LLM key in isolated staging (plus local Ollama `llama3.2:3b` for 8 skipped tests if targeted).
- [ ] Obtain fluent Kannada business reviewer sign-off on rupee grouping, dates, polarity, negation, hold wording, and visual PDF conjunct rendering of `sample_weekly_cash_handover.pdf`.

## 4. Legal, Privacy & Official Scheme Verification (R21, R37)
- [ ] Qualified legal counsel approves `frontend/app/privacy/page.tsx` (`pilot-draft-2026-12`: DPDP wording, statutory retention dates, designated grievance officer contact/SLA, LLM sub-processors, manual withdrawal/deletion SOP).
- [ ] Re-verify all 7 government schemes against official portals.
- [ ] Collect signed `02_PARTICIPANT_CONSENT_FORM.md` before any real MSME export.

## 5. Physical Device Accessibility & Remote Staging (R35, R38–R42)
- [ ] TalkBack / VoiceOver mobile walkthrough in EN & KN, keyboard focus, slow-3G retry, long Kannada buyer names.
- [ ] Provision isolated staging hosting pair (`render.yaml`), configure `REPORTS_STORAGE_DIR`, `COOKIE_SECURE=true`, secrets, monitoring/alerts, and object-storage backup restore drill.
- [ ] Re-run full backend suite and verify `39/39` `test_financial_audit_security.py` after Wave 1.1 DDL decision.
- [ ] Record formal **`R42` Go / No-Go** referencing `manifest_r36_r37_suite_post.json` (`5faf294f...` or successor) before opening `R43`.
