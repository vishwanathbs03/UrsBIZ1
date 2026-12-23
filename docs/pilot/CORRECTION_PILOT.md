# UrsBiz payment corrections • Offline prototype

**20 December 2026 • Fictional data • R42 HOLD • D1–D8 pending**

Open `scripts/demo/correction_pilot/index.html` directly in a modern browser from an extracted project. The kit's `Open_UrsBiz.html` bundles the same HTML, CSS and JavaScript for a one-file preview. Either view works offline. There is no server, account login, API, database, real approval, bank action, worker or migration. Keep all entries fictional. The reason appears in a downloaded receipt if you choose to export one.

## A two-minute walkthrough

1. Keep **Customer receipt** and **Standard review** selected. Ravi can see ₹10,000 applied. Try changing the amount to ₹2,500.01, then back to ₹2,500.00. The preview updates before any decision.
2. Choose **Send for review**. The owner can withdraw. The amount currently applied stays at ₹10,000. Switch to **Review as Meera**. Inspect the amount, reason, payment and invoice. A decline leaves every balance untouched.
3. Choose **Approve in demo**. Look for ₹7,500 applied, ₹2,500 due on the invoice, ₹2,500 in customer credit and ₹10,000 cash received. Due and credit describe the same correction from opposite sides. No refund occurs.
4. Choose **New correction** to test a different request against the remaining balance. **Full amount** selects only the amount still applied. Try **Export demo receipt** to download the complete list of simulated postings. Switching cases, resetting or reloading clears the current session. Each tab is independent.
5. Choose **Supplier payment** and confirm clearing the previous example. Start from ₹8,000 on a bill. After a ₹3,000 correction, ₹5,000 remains applied, ₹3,000 is due, ₹3,000 becomes unapplied supplier payment, and ₹8,000 cash has gone out. There is no second payment.

## What each scenario demonstrates

| Scenario | Test the behavior |
| --- | --- |
| Standard review | Whole or partial amounts, up to two decimals. Change or withdraw the request before sending another. |
| Solo owner | Submit or withdraw. No second person is available to review. |
| Duplicate submit | Two identical submissions return one request. A repeated confirmation retrieves its original result. |
| Two competing requests | Use two ₹6,000 requests against the same ₹10,000 starting balance. Accepting one leaves ₹4,000 applied. The other is now stale. |
| Lost reply after saving | Totals and export pause. Look up the same request and recover the one saved result. |
| Lost reply before saving | Look up the request. The model confirms no effect. Review the same ID again. |
| Period closes during review | The original payment date becomes closed after submission. No approval is available. |
| Reviewer loses access | The original reviewer loses the assignment before acting. |
| Interrupted update | A fault before the state swap discards the whole change. Retry the same reviewed command. |
| Another business | The other business is denied the record. The visible information stays in the demo owner's view. |

## How it works

The model keeps integer paise. A request includes its business, payment, invoice or bill, allocation ID, version, date, requester, amount and reason. A different command under the same ID fails. A fresh operation can have the same amount as an earlier one. The model checks the actor, version, open dates and available amount before replacing one in-memory snapshot and recording a result. External callers get copies. Requests expire with the tab. There is a 100-request demo limit.

The two actors are fixed sample identities operated from one browser. This demonstrates the desired separation of duties. A real system must authenticate two people independently and check active permission at the point of use. Two competing submissions share one in-memory version. This is a deterministic conflict example. It cannot establish cross-process locking, crash recovery or durable history. The export checker verifies arithmetic and consistency only. Someone could construct a consistent fictional file. No cryptographic proof is created.

There is no change to the existing cash workspace. Its real **Reverse** action still reverses a full line and still requires only one person. Cancel that action if the intended correction is partial. Do not import the demo's role switch, fixture controls or in-memory state into a live posting path.

## Verification from the project root

Use the project's existing Python 3.12 and Node installation. The first two commands use the standard libraries only. The optional browser suite uses the frontend's installed Playwright and Chromium.

```powershell
node --test scripts/demo/correction_pilot/model.test.cjs
python -B scripts/demo/correction_pilot/verify_receipt_test.py
Push-Location frontend
.\node_modules\.bin\playwright.cmd test correction-pilot.spec.ts --workers=2
Pop-Location
```

To check an exported receipt, substitute the file you just downloaded.

```powershell
python -B scripts/demo/correction_pilot/verify_receipt.py "$HOME\Downloads\UrsBiz_demo_customer.json"
```

To create a separate HTML preview, choose a new destination. Existing files are protected.

```powershell
python -B scripts/demo/correction_pilot/make_offline.py "$HOME\Downloads\UrsBiz_Practice.html"
```

## Proposed decisions for the next review

The first three rows reflect the founder's draft. The remaining rows are suggested starting points for review. All eight are pending. This document leaves the formal decision sheet intact.

| Decision | Proposal to discuss | Required review |
| --- | --- | --- |
| D1 | Support both correction sizes. Use one posting transaction and one operation ID across balance changes and history. Keep the original line and its uncorrected remainder separate. | Technical lead and finance owner |
| D2 | The verified business owner requests. A different, explicitly assigned finance reviewer decides. Verify owner recognition after signup, reviewer appointment and revocation. No automatic mapping from a title. | Security lead and product owner |
| D3 | Independent review for every amount including one paisa. Solo owners may request and preview. Decide when unresolved requests expire. | Product owner and risk reviewer |
| D4 | Assign key changes to a separately controlled operator. Resolve the historical worker-permission test expectations before enabling anything. | Security lead and infrastructure maintainer |
| D5 | Require an active replacement for routine retirement. For a suspected compromise, define who pauses signing and oversees emergency replacement and recovery. | Security and operations leads |
| D6 | Link each adjustment to its unmodified original, reason, timestamps, both identities and durable duplicate protection. Agree on retention and legacy handling. | Security lead and data or compliance reviewer |
| D7 | Use a stable instruction ID. Stop on an unknown effect, retrieve committed results, distinguish permanent errors from safe retries and protect new attempts from stale acknowledgements. | Backend and reliability leads |
| D8 | Review the signature checks, record key changes and define an independent history check with explicit action on gaps. | Security lead and database administrator |

Before any live work, record actual reviewers, scope, decision, date and conditions through the project's approval process. Keep unresolved proposals pending. The four absent database functions and the 33 historical failures require separate engineering and verification.
