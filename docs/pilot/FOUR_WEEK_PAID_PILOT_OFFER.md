# Four-Week Paid-Pilot Offer (Draft — Not Sent)

> **Status: DRAFT HYPOTHESIS ONLY — PENDING REAL PILOT NOTES.**
> Zero real customer interviews have occurred yet in this workspace. Do **not** send this offer, quote a price, or collect money until you review real discovery notes and explicitly select a price.

## Price (Founder-Selected Experiment)

- **Proposed monthly fee:** `₹[FOUNDER-SELECTED PRICE] / month` *(leave blank until founder decides; treat as an experiment, not a final list price)*.
- **Evidence rule:** Compliments, "sounds useful", and survey checkboxes do **not** prove willingness to pay. Count willingness to pay only from **actual money received** against an issued statement.

## Who It Is For

Credit-selling wholesalers (micro/small) who track invoices and supplier bills in Tally, Vyapar, Excel, or a notebook and want one calm weekly check to spot upcoming cash shortfalls before supplier or payroll dates — without risking automated buyer messages or automatic ledger changes.

## What They Receive Each Week (4 Weeks)

| Week | Deliverable | Safety Boundary |
|---|---|---|
| **Week 1** | Guided onboarding using **CSV templates** (`OPENING_CASH`, `OPEN_BILLS`, `OBLIGATIONS`, `CLEARED_ALLOCATIONS`, `PROMISES`) with same-name buyer codes (`buyer_id`) and a verified baseline shortfall check. | Preview → Confirm on every import. No bank credentials requested. |
| **Week 2** | Weekly 7-day cash shortfall review showing exact source bills/obligations, disputed-invoice holds (`do not contact`), and separation of older receipts already in opening cash. | Promises and completed checks always add `₹0`. External messaging stays **off**. |
| **Week 3** | Receipt timing simulation (`On time` / `Delayed` / `No collection`) and downloadable EN/ಕನ್ನಡ weekly review report + reconciliation check. | Simulations never mutate balances. Experimental posting stays isolated. |
| **Week 4** | End-of-pilot review: handover diff CSV, support-time review, honest continuation or clean stop decision (using the founder report & real receipts only). | No auto-renewal or hidden billing. |

## Support Included

- **Onboarding:** One 30-minute setup call (EN or ಕನ್ನಡ once reviewed).
- **Weekly help:** Up to `[FOUNDER-SET CAP, e.g., 45]` support minutes/week via agreed single channel for template mapping, data-quality flags, and balance checks.
- **Excluded:** Tax filing, legal/audit certification, bank transfers, automated WhatsApp/SMS chasing, and custom ERP integrations.

## How They Can Stop (Any Time)

- Send one written message before the next calendar month starts to cancel effective the **1st of that month** (`subscriptions.py cancel`).
- No cancellation fee and no auto-renewal.
- Issued statements for a month already started remain tracked honestly until settled or resolved by agreement; future unbilled months stop immediately.
- On exit, download your weekly review report and handover CSV, and request deletion of the pilot workspace under your retention agreement.

## Operational Tracking (Local Register Only)

Use existing tools — keep every stage strictly separate (never mix offers with cash):
- `scripts/pilot/trial_register.py` — enrollment (`trial`), explicit `interested`/`closed` status, support tickets
- `scripts/pilot/subscriptions.py` — accepted agreement (`start`), issued statement (`issue`), manual receipt with idempotent reference (`collect`), cancellation (`cancel`)
- `scripts/pilot/founder_report.py` — weekly funnel denominators, variable costs, and contribution per paying shop

**Real offers, prices, invoices, and collections require explicit founder action.**
