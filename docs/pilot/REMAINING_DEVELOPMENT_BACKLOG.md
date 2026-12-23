> Read [the 20 December update](STABILITY.md) first. This page records the previous backlog.

# Remaining development backlog · 19 December 2026

## Current release decision

R42 remains on hold. The full earlier audit suite count in the historical notes below is superseded by [the latest isolated checks](UrsBiz_Change_Report.md). This build includes the example week, staged XLSX cash imports, blank templates, review actions, split receipts, worker claim protection, Kannada shaping and local monitoring rules. See [local review](LOCAL_REVIEW.md) for an example.

## Next decisions and tests

1. Resolve the owner and worker identity contract, get decisions D1–D8 recorded by the right people and obtain the reviewed specifications for the four missing database routines. Preserve nonzero exits and test denial paths once the routines exist.
2. Complete a network-isolated regression run, verify new CI jobs remotely only when authorized, rehearse a staging restore, and test alert routing. Review Kannada with a fluent reader. Verify the privacy wording and retention schedule with the appropriate reviewer.
3. The historical D-11 and D-14 summary list still disagrees with the canonical register. The canonical table and introduction list D-11 as partial and D-14 as resolved. Treat the final list as inconsistent. Keep the original frozen documents intact pending owner review.
4. Verify first-use tasks with three owners and two representative export formats only after the relevant privacy and pilot approvals. Use the existing discovery and scorecard templates. Start the four-week pilot only after explicit release approval. Keep billing, bank integrations and Wave 2 scoring behind their existing evidence gates.

---

## Historical notes from the uploaded build


## P0 — External / Owner-Gated Blockers (Cannot Be Solved Solely by Code)
1. **Wave 1.1 unauthored cryptographic audit stored procedures (`BLOCKED` — 10 failing + 1 vacuous = 11 paths):** Owner decision & authoritative DDL required for `record_ar_allocation_reversal`, `record_ap_allocation_reversal`, `rotate_audit_public_key`, and `revoke_audit_public_key`. Full 4-row decision table: [WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md](WAVE_1_1_MISSING_AUDIT_PROCEDURES_SPEC.md).
2. **Wave 2 `D-11` vs `D-14` register reconciliation (`R58`):** Fix swapped summary vs canonical table entries in `docs/WAVE_2_v3.4_AUDIT_RESOLUTION_REGISTER_v2.1.md` (kept untouched read-only).
3. **Qualified Legal Review (`R37`):** Counsel sign-off on `pilot-draft-2026-12` notice wording, statutory retention periods, designated grievance officer contact/SLA, LLM sub-processor terms, and legacy `business_id=NULL` chat retention policy.

## P1 — Minor Engineering & Pre-Release Follow-Ups
4. **Reconcile `test_r16_r17_r18_analytics_workbench_period.py:132`:** Anonymous walk-in buyers (`total_customers == 0`) now return `repeat_rate_pct = None` (honest unknown, Block 1 `S10` fix) instead of `0.0`. Confirm expected contract and update line 132 in the next PR.
5. **PDF Complex Indic Script Shaping (`R36`):** ReportLab embeds `NotoSansKannada-Regular.ttf` with valid ToUnicode CMap (exact Unicode copy/extract), but does not run HarfBuzz conjunct shaping for complex Kannada ligatures. Confirm visual legibility with a fluent Kannada reader or migrate PDF rendering to WeasyPrint/HarfBuzz if required.
6. **Residual UI/copy polish:** `92% Match` pill on unverified `/schemes` cards; `"CALCULATED BY URSBIZ 100/100"` badge on deterministic chat fallback; `Comparison Mode` underscore/wrap formatting in `ReportPreviewModal.tsx`; `Quality Score 33.3%` penalizing deduped re-uploads; `"No conversations found."` in left chat rail until reload on first chat.
7. **Add dispute-resolution UI controls** (`OPEN` / `DISPUTED` / `PAID_CLAIM_UNMATCHED` / `RESOLVED`), **multi-invoice split allocation UI**, **`.xlsx` cash import**, and **R34 one-click synthetic week loader**.
8. **Add R38 telemetry/alerting** (cost per weekly review, import p95 latency, webhook alerts) and **remote CI + staging rehearsal (`R06`, `R41`)**.

## P2 — Post-Pilot / Evidence-Gated Extensions (Do NOT Build Before R42)
- `R47` business-level plan/entitlement code (gated on Stage 15).
- `R52–R54` read-only Tally import, OCR review, bank statement reconciliation.
- `R55–R57` missed-reorder list, demand/inventory benchmarks, margin-to-supplier tool.
- `R58–R60` Wave 2 policy scoring (`D-05`, `D-10`, `BHS-4/6`, `TC-18`, `D-22`), partner feasibility, measured bottleneck scaling.
- Technical debt: `datetime.utcnow()` deprecation warnings (`jose/jwt.py`, `app/schemas/business.py:478`), `starlette` `BlockingPortal` & per-request cookies deprecation warnings, ESLint CLI migration before Next.js 16.
