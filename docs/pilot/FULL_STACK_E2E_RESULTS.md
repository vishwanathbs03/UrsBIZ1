# Full-Stack End-to-End Verification Results (R36/R37 Final Pass)

**Date:** 2026-12-19 | **PG18:** Ephemeral `127.0.0.1:5439` (cleaned up) | **Head:** `20261219_0002`  
**Final Build / Source Snapshot:** `1,509` files (`5faf294fb33652f1db65fe09ca1466c334566b46af3f2879f023ac86a2dc9f03`, `MATCH_PRE=True`)  
**Storage Isolation:** Temp `REPORTS_STORAGE_DIR` (zero writes to `backend/storage/reports/`) | **AI Mode:** Offline default (`AI_PROVIDER=placeholder`)

*Browser tests, backend tests, and live-model checks are reported separately below.*

## 1. Frontend Static Checks & Build (`task-4231`)
- `npm run lint`: **Exit 0**, `0` ESLint warnings/errors.
- `npx tsc --noEmit`: **Exit 0**, `0` TS errors.
- `npm run build`: **Exit 0**, `29/29` routes built.

## 2. Playwright Full-Stack Browser Matrix (`task-4248`, `R36_E2E_FINAL_RC=0`)
All four browser configs executed against the exact same production Next.js build (`3009`), live FastAPI (`8009`), and disposable PG18 (`5439`) with synthetic week `14–20 Dec 2026`.

| Phase | Config(s) | Result | Key Assertions Verified |
|---|---|---|---|
| `main` | `desktop-light` (`55.0s`), `desktop-dark` (`29.8s`), `mobile-light` 390px (`24.9s`), `mobile-dark` 390px (`25.8s`) | **4 passed, 0 failed, 0 skipped** (`R36_MAIN_RC=0`) | Single `<main>` on `/dashboard`, `/assistant`, `/reports`, `/privacy`; zero 390px horizontal overflow; zero First Gap tile clipping (`₹12,000.00 on 2026-12-18`); zero `RadarChart` label clipping; zero `/assistant` header button overlaps; mobile drawer + `Escape` close; delayed A→B→A switch (`0` mixed frames); `weekly_cash_handover` preview (`₹48k`, `₹24k->₹14k`, `₹22k->₹12k`, `-₹10k`, `UTIL-02`, `B-102` resolved, `C-103` hold, Kannada `ಸಾಪ್ತಾಹಿಕ`), PDF (`%PDF`) & CSV downloads, exact `report_id` archive, Escape modal close; `/privacy` draft notice, retention table, Business A JSON export (no Business B, no `LEGACY_NULL_CHAT_EXCLUDED`, no `password_hash`, `PaymentPromise.invoice_ref == "A-101"`), support submit + resolve (`RESOLVED_AUDIT_RETAINED`, original reason preserved); Analyst denied privacy resolve + denied report archive (`Forbidden: Role 'Analyst' does not possess required permission 'data:delete'.`). |
| `revoked` | `desktop-light` (`6.7s`) | **1 passed, 0 failed** (`R36_REVOKED_RC=0`) | Revoked Analyst member sees zero Business A cash/invoice data (`48,000.00` / `A-101` absent). |
| `post-restart` | `desktop-light` (`14.2s`), `mobile-dark` (`10.4s`) | **2 passed, 0 failed** (`R36_RESTART_RC=0`) | Real FastAPI + Next.js process restart preserves Business A cash card (`48,000.00`, `12,000.00 on 2026-12-18`), handover report history, and `RESOLVED_AUDIT_RETAINED` privacy ticket with original request text. |
| `flag-off` | `desktop-light` (`12.1s`) | **1 passed, 0 failed** (`R36_FLAG_OFF_RC=0`) | `NEXT_PUBLIC_ENABLE_WEEKLY_CASH_CARD=false` cleanly hides card on **real populated Business A** (`card_count === 0`). Default enabled build restored (`RESTORED_DEFAULT_BUILD_RC=0`). |

**Real Defect Caught & Fixed During E2E:**
- First E2E run (`task-4184`) caught a real PostgreSQL 500 in `GET /api/v1/privacy/export`: `AttributeError: 'PaymentPromise' object has no attribute 'invoice_ref'` (`privacy.py:261`). Fixed with `inv_ref_by_id = {inv.id: inv.invoice_number for inv in invoices}` + regression seeded in `test_r36_r37_acceptance.py`.

**Downloaded Artifact Inspection (Fictional Synthetic Data):**
- `sample_weekly_cash_handover.pdf` (`%PDF-1.4`, `18.5 KB`): decoded `4/4` streams; verified embedded `AAAAAA+NotoSansKannada-Regular` ToUnicode CMap (`U+0CB8`..`U+0C95` for `"ಸಾಪ್ತಾಹಿಕ"`), `Kaveri`, `2026-12-14`, `2026-12-20`, `24,000.00`, `14,000.00`, `22,000.00`, `12,000.00`, `UTIL-02`, `B-102`, `C-103`, `P-01`, `Owner`. *(Caveat: ReportLab embeds Unicode Kannada without HarfBuzz conjunct shaping; verify stacked ligatures visually in a desktop viewer or consider WeasyPrint/HarfBuzz post-pilot.)*
- `sample_weekly_cash_handover.csv`: verified Kannada headings (`ಸಾಪ್ತಾಹಿಕ ನಗದು ಹಸ್ತಾಂತರ ವರದಿ`, `ಬಹಿಷ್ಕಾರಗಳು ಮತ್ತು ಮೂಲಗಳು`), `A-101` `₹24,000.00 -> ₹14,000.00`, Friday gap `₹22,000.00 -> ₹12,000.00` (Delta `-₹10,000.00`), `UTIL-02 ADDED`, `R-01` excluded, `P-01` excluded, `B-102 RESOLVED`, `C-103` active hold, `Role Visibility: Owner`, `AI Used: False`.
- `sample_privacy_export_biz_a.json`: verified `business.id: 1`, `payment_promises[0].invoice_ref: "A-101"`, `chat_sessions: []` (`LEGACY_NULL_CHAT_EXCLUDED` omitted), zero Business B rows, zero credentials/tokens.

## 3. Full Backend Pytest Suite (`task-4253`, Separate from Browser Totals)
- **Command:** `pytest backend/tests -v --tb=line -r fsxE` (CWD `D:\UrsBIZ2-dev`, PG18 `5439`, isolated `REPORTS_STORAGE_DIR`, `AI_PROVIDER` unset = offline default)
- **Result:** **`2,044 passed, 11 failed, 8 skipped, 1,124 warnings`** in `497.17s` (exit code `1`; `MATCH_PRE=True`).
- **Failures (11):** 10 Wave 1.1 audit SP tests in `test_financial_audit_security.py` + `1` stale pre-Block-1 test expectation `test_r16_r17_r18_analytics_workbench_period.py:132` (`assert None == 0.0` for anonymous walk-ins where `total_customers == 0`).
- **Skips (8):** `test_h8_11_real_llm_timeout_fix.py:374` (Ollama unreachable).
- **Separate Targeted Runs (do not sum with full suite):** `test_r36_r37_acceptance.py` + `test_report_export_centre.py` (`24/24`, `task-4178`), post-privacy-fix `test_r36_r37_acceptance.py` (`2/2`, `task-4233`).

## 4. Live-Model Checks
- **Pending / Skipped:** `8` Ollama integration tests skipped; no remote LLM keys used.
