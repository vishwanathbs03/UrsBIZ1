# R08 • Actual Workflow Comparison Table

- **Stage:** Stage 03 — Verify the Customer Problem (`R08`)
- **Status:** `HUMAN REVIEW` / **FIELDWORK PENDING** (`0` owner-approved observation notes available in repository)
- **Important Boundaries:**
  - Zero field observations have been conducted in this environment. No synthetic records are disguised as customer interviews.
  - Section 2 below remains an empty comparison template awaiting founder-recorded notes and real timing benchmarks from `R07`.
  - Section 3 documents the **synthetic reference week** from `Checks/02_cash_example` strictly as a technical baseline for minimum required export fields — **not** as proof of customer behavior.

---

## 1. Incumbent vs. Proposed UrsBiz Workflow Comparison *(Empty — Fieldwork Pending)*

| Alias | Observed Trade & Incumbent Tool | Observed Routine Description | Baseline Steps (#) | Baseline Minutes | Amount Mismatches Observed | Unresolved Receipts Observed | Avoidable Calls Observed | Proposed UrsBiz Minutes *(Simulated / Same Dataset)* | Reasons Owner Might Stay with Incumbent Tool | Smallest Unmet Need |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `TMK-WS-01` | *[Fieldwork pending]* | — | — | — | — | — | — | — | — | — |
| `TMK-WS-02` | *[Fieldwork pending]* | — | — | — | — | — | — | — | — | — |
| `TMK-WS-03` | *[Fieldwork pending]* | — | — | — | — | — | — | — | — | — |
| *(More rows)* | *[No real interview notes present]* | — | — | — | — | — | — | — | — | — |

---

## 2. Synthetic Baseline Reference (`Checks/02_cash_example` — NON-CUSTOMER BENCHMARK)

> [!NOTE]
> The figures below come exclusively from the deterministic execution-kit synthetic week (`02_cash_example`) to calibrate column requirements for Stages 05–10. They do **not** represent real wholesaler behavior.

- **Minimum Export Columns Required Across Incumbent Tools:**
  - **Sales & Receipts Register (`Tally / Vyapar / Zoho`):** `date`, `invoice_id`, `customer_name` / `buyer_alias`, `product_name`, `quantity`, `unit_price`, `total_amount` / `gross_inr`, plus optional credit-note indicator (`is_credit_note`) and `due_date`.
  - **Weekly Cash Reconciliation Inputs:** `as_of_local` opening cash balance (`OPEN-01`: ₹48,000, noting cleared receipt `R-01` ₹12,000 already included), dated obligations (`O-01` Supplier bill ₹45,000 on `2026-12-16`; `O-02` Payroll ₹25,000 on `2026-12-18`), and hold statuses (`PROMISE_OPEN` on `A-101`, `DISPUTED` on `B-102`, `PAID_CLAIM_UNMATCHED` on `C-103`).
- **Baseline Synthetic Math Check (No New Receipt):**
  - `2026-12-14` Opening cash = **₹48,000** (`R-01` already included; cannot be double-counted).
  - `2026-12-16` After `O-01` (-₹45,000) = **₹3,000**.
  - `2026-12-18` After `O-02` (-₹25,000) = **-₹22,000** (`friday_gap_inr = ₹22,000`).
- **Feature-vs-Action Boundary (For Field Interviews):**
  - Software *claiming* automated ledger sync or reminders is distinct from what owners *actually execute* weekly. Field notes must confirm whether the owner actually reviews receivables on a calendar cadence or relies purely on verbal / WhatsApp memory.

---

## 3. Blockers to Mark `R08` Complete

1. Minimum 3–10 founder-conducted timed workflow observations recorded under private aliases (`TMK-WS-*`).
2. Minimum 2 redacted accounting exports (`Tally`, `Vyapar`, `Zoho`, or CSV) verified against the `minimum export fields` list above.
3. Founder sign-off summarizing actual objections/reasons incumbents win before finalizing commercial pilot scope (`R09`).
