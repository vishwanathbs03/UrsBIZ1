# R07 • Discovery Session Guide, Alias Scheme & Baseline Timing Protocol

- **Stage:** Stage 03 — Verify the Customer Problem (`R07`)
- **Status:** `HUMAN REVIEW` (Draft materials only; fieldwork pending — zero interviews conducted in this workspace)
- **Target Segment:** Credit-selling wholesalers around Tumakuru (one trade per session batch; start with owners & bookkeepers)
- **Privacy Rule:** Keep raw business names, GSTINs, phone numbers, account numbers, and exports **outside Git** in an access-controlled location. Obtain verbal/written permission before the session and separate permission before reviewing any redacted export. Collect the minimum data necessary.

---

## 1. Private Alias Scheme (Out-of-Band Lookup Only)

Assign aliases sequentially before recording any note. Store the mapping table (`alias -> legal_name, contact_name, permission_date, retention_until`) strictly **outside Git** in a password-protected local vault.

| Alias | Trade / Sub-sector Category | Size Band (Micro / Small) | Accounting Tool Used | Permission Obtained? | Retention Expiry |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `TMK-WS-01` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-02` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-03` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-04` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-05` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-06` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-07` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-08` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-09` | *[Pending]* | — | — | [ ] No | — |
| `TMK-WS-10` | *[Pending]* | — | — | [ ] No | — |

---

## 2. One-Page Interview & Observation Guide (Observe Routine Before Showing UrsBiz)

Ask about **actual recent events**, not hypothetical opinions:

1. **Last missed collection:** *"Think of the last customer who paid late. Which supplier bill, EMIs, or payroll payment did that delay affect?"*
2. **Picking the call list:** *"Show me how you chose the first buyer to call this week, with names and identifiers covered or redacted."*
3. **Mistaken follow-up:** *"When did someone last follow up with a customer who had already paid or raised a dispute? How did your team discover the mistake?"*
4. **Time & weekly reconciliation:** *"Walk me through how long it takes to build your weekly receivable/cash call list — from exporting the file to getting the owner's go-ahead."*
5. **Existing tools & export friction:** *"Which report from Tally Prime / Vyapar / Zoho Books / Excel / physical register do you already pull? Which column or date format needs manual fixing every week?"* (Cross-check export headers against [Accounting Software Export Guide](file:///d:/UrsBIZ2-dev/docs/pilot/11_ACCOUNTING_SOFTWARE_EXPORT_GUIDE.md).)
6. **State clarity:** *"From your current file, can you tell a disputed invoice (`DISPUTED`), an open promise-to-pay (`PROMISE_OPEN`), and an unmatched paid claim (`PAID_CLAIM_UNMATCHED`) apart without calling your bookkeeper?"*
7. **Lost repeat orders:** *"When a regular buyer quietly stops reordering, how do you notice it today? Tell me about the last customer who slipped away before anyone called."*
8. **Role split & purchasing authority:** *"Between the owner, bookkeeper, and sales rep, who builds the list, who approves messages/calls, and who approves paying for a software subscription?"*

---

## 3. Baseline Timing Protocol (Standardized Stopwatch Measurement)

To compare current software/spreadsheets fairly against UrsBiz (feeding into `R08`):

1. **Timer Start:** The exact moment the operator (owner or bookkeeper) opens their raw accounting software / spreadsheet export for the target review week.
2. **Timer Stop:** The exact moment the owner accepts a verified follow-up / cash-gap checklist ready to act on.
3. **Must Log During Run:**
   - Exact elapsed minutes & distinct manual steps (copy/paste, filter, column rename, phone call to confirm payment).
   - Assistance provided (if any) and delays (e.g., waiting on bookkeeper confirmation).
   - Any amount mismatch, unresolved receipt, or avoidable call caught only at review end.
4. **Synthetic 3-Minute Product Walkthrough (Only *After* Observing Incumbent Routine):**
   - `0:00–0:40` **Redacted Export Walkthrough:** Compare malformed CSV (`02_extra_comma.csv`) vs repaired upload (`SalesView` upload preview); ask what column errors resemble their real file.
   - `0:40–1:30` **Dated Opening Cash vs Obligations:** Show dated `OPEN-01` (₹48,000) vs supplier bill (`O-01` ₹45,000) and payroll (`O-02` ₹25,000); ask which day first goes negative.
   - `1:30–2:10` **Receipts & Double-Count Check:** Show full, partial, and Saturday receipts (`R-01` already inside `OPEN-01` for invoice `A-101`).
   - `2:10–2:40` **Follow-up Holds:** Show `B-102` (disputed quantity) and `C-103` (unmatched paid claim) held back; ask why contacting before check hurts trust.
   - `2:40–3:00` **Internal Review Task:** Log an internal task and confirm completing a task does not invent cash without a reconciled receipt.

---

## 4. Field Observation Capture Sheet *(Outcomes Blank — Pending Real Sessions)*

| Session Field | Captured Value *(Leave blank until real interview)* |
| :--- | :--- |
| Business Alias / Role / Trade / Date | *[Pending]* |
| Permission Logged (Conversation / Export?) | `[ ] Conversation  [ ] Redacted Export` |
| Last Missed Collection & Consequence | |
| Mistaken Follow-up Incident | |
| Minutes Spent & Step Count (Timed) | |
| Existing Software & Recurring Export Fix | |
| Export Fields Available (Header Names Only) | |
| How Lost Repeat Orders Are Detected | |
| Operator vs Payer / Subscription Approver | |
| What Proposed Feature Felt Unsafe / Unwanted | |
| Evidence Against UrsBiz Hypothesis | |
| Confirmed Next Action or Reason Declined | |
