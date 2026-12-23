# Weekly Founder Pilot Report (Blank Template)

> **ALL VALUES INTENTIONALLY BLANK — ZERO LIVE PILOT DATA.**
> Populate from `scripts/pilot/founder_report.py --db <register.sqlite> --scorecard <scorecard.csv> --inputs <costs.json>`. Keep actual pilot databases and customer identities strictly outside Git.

- **Report week / date (IST):** `________`
- **Release status:** `HOLD` *(live posting and automated messaging disabled)*

---

## 1. Weekly Funnel (Counts With Explicit Denominators)

| Metric | Count | Denominator | Ratio / % | Notes |
|---|---:|---:|---:|---|
| Shops invited | | — | — | |
| Activated (onboarded) | | Invited (`___`) | | |
| Active for 2 consecutive weeks | | Prev. active observed (`___`) / Prev. active (`___`) | | Show missing observations separately |
| Offered a paid trial | | Activated (`___`) | | Separate from accepted |
| Actually paid (distinct shops) | | Offered (`___`) / Accepted (`___`) | | Real receipts only — never surveys |

---

## 2. Strict Commercial Separation (Never Combine Stages)

| Stage | Count | INR Amount | Source Table / Input |
|---|---:|---:|---|
| Enrolled trials (active / total) | | — | `trials` |
| Marked `interested` (status only) | | — | `trials.status='interested'` |
| Offers made | | — | Manual `offered_paid_trial_count` |
| Accepted agreements | | — | `pilot_plans` |
| Issued statements | | | `pilot_statements` |
| Money actually received | *(distinct receipts: ___)* | | `pilot_collections` (idempotent ref) |
| Unpaid balance (`issued − received`) | — | | Computed |
| Cancellations (`end_month` set) | | — | `pilot_plans` |

---

## 3. Variable Costs & Contribution per Paying Shop

Label every basis strictly as **`actual`**, **`estimate`**, or **`missing`**. Leave contribution blank (`incomplete_data`) if any cost line or paying shop is missing.

| Cost / Revenue Line | Quantity / Rate | INR Amount | Basis (`actual` / `estimate` / `missing`) |
|---|---|---:|---|
| Actual receipts (`pilot_collections`) | | | |
| Support cost | `___ min @ ₹___/hr` | | |
| Hosting cost (attributable) | | | |
| AI / API cost (attributable) | | | |
| Other variable cost (attributable) | | | |
| **Total variable cost** | — | | |
| **Total contribution (`receipts − variable cost`)** | — | | |
| **Contribution per paying shop (`÷ paying shops`)** | `÷ ___` | | |

---

## 4. Missing Data & Explicit Notes

- **Missing inputs:** `____________________________________________`
- **Duplicate/conflicting receipt references caught:** `_____________`
- **Founder decision for next week:** `[ ] Keep pilot small  [ ] Pause  [ ] Revise offer` *(real offers, prices, and collections require explicit founder approval)*

## Evidence for independent reuse

Use one private register per enrolled cohort and keep withdrawn shops in it. In the weekly scorecard enter `independent=1` only for a completed review without founder preparation, `0` for assisted or inactive, and blank when unknown. The older ten-column format still works for activity reporting; it supplies no evidence of independence.

Set `report_week` (1–4) in the JSON inputs to exclude later observations. The independent-review result counts each confirmed repeat shop once, across adjacent weeks, against every enrolled shop in the supplied register. It reports unknown assistance separately. Enter the same measured baseline minutes for each shop's paired reviews. The timing result takes each shop's baseline minus its median independent review time, then reports the median across shops with a usable pair and their count.

Register and cash amounts are cumulative for the supplied database snapshot. Use a dated copy for that reporting cutoff and matching cumulative cost inputs. The as-of label does not reconstruct historical billing. A missing billing table means unknown receipts or agreements; an initialized, observed empty ledger can establish zero.

### Monthly scenarios (optional)

To model R46, include a `monthly_scenario` object in the JSON inputs. The following example is fictional. Each rupee field describes one active business for one month, except `company_fixed_cost`, which covers the whole company for the month. Enter refunds and pass-through charges separately. Enter each direct cost once; keep acquisition spending separate. Low, base, and high support scenarios are always labelled assumptions even when some inputs come from measured costs.

```json
{"monthly_scenario":{"collected":999,"refunds":0,"pass_through":0,"hosting":80,"model":40,"storage":10,"messaging":5,"processor":15,"hourly_support_rate":400,"company_fixed_cost":1300,"support_minutes":{"low":15,"base":30,"high":180}}}
```
