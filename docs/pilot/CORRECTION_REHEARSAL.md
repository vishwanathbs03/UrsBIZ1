# Can a payment correction happen twice?

**20 December 2026 · Fictional records only · D1–D8 pending · R42 HOLD**

A shop owner corrects ₹2,500 of a ₹10,000 customer receipt. The app loses its connection before the owner sees a result. Should the owner start a new correction? In this prototype the answer is no. Look up the original request. If it was committed, a second decision using the same request has no additional effect. If it was interrupted before commit, the original state remains and that same request can be tried again.

## Results from two different engines

The isolated rehearsal passed the same 36 scenarios on SQLite 3.55.0 and PostgreSQL 18.6. Each engine ran 18 customer cases and 18 supplier cases. The two example receipts matched the existing correction pilot's JavaScript exports field for field. The original independent Python receipt verifier also accepted the results.

| Example | Cash unchanged | Amount corrected | Still applied | Due again | Unapplied credit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Customer receipt REC-104 | ₹10,000 received | ₹2,500 | ₹7,500 | ₹2,500 | ₹2,500 |
| Supplier payment PAY-208 | ₹8,000 paid | ₹3,000 | ₹5,000 | ₹3,000 | ₹3,000 |

The supplier amount is credit with the supplier. It is not additional cash available to the business. Both examples start with a single fully paid document and use integer paise. These are independent fictional records.

| What the test did | What the fresh reader observed |
| --- | --- |
| Stopped a client process after changing the allocation, after credit, after history, or after the handover, before committing | No partial change survived. A retry produced one history entry. |
| Stopped the client immediately after commit and before returning its result | One saved correction survived. Retrying the decision left it unchanged. |
| Held a writer open while a second process read and attempted the same request | The reader saw the original figures. The second writer encountered a database lock. After release it saw a replay. |
| Submitted a different request against the same original balance | The second writer encountered a lock, then a stale version. A fresh review was needed. |
| Submitted two equal amounts under different IDs against successive current versions | Both legitimate corrections survived. The system did not deduplicate on the rupee amount alone. |
| Used a wrong reviewer, a revoked reviewer, an unrelated business or a closed case | No balance, history or handover changed. |

Each case has its own small synthetic record set. SQLite serializes writers with BEGIN IMMEDIATE. PostgreSQL locks the selected row. The second writer uses a non-waiting lock attempt. The test checks the actual lock result and explicitly retries after release. Neither process sleeps to guess when the other is ready. A fresh connection checks the results after interruption. These are client-process tests, not power-loss or database-server crash tests.

## The current application still needs a design change

I tested the existing Cash Workspace and Trust Centre readers with three synthetic snapshots in an in-memory SQLite fixture. Each snapshot starts from one ₹10,000 line. The middle row deliberately models a proposed representation which leaves the original allocation unchanged and appends a smaller reversal. The current application did not post these records.

| Snapshot supplied to the readers | Outcomes | Trust Centre |
| --- | --- | --- |
| Original allocation | ₹10,000 applied | No arithmetic issue |
| Original ₹10,000 line plus a ₹2,500 reversal, ₹7,500 paid and ₹2,500 credit | One receipt requires review | Paid amount vs allocations and Receipt vs credit |
| Whole line reversed | ₹0 applied | No arithmetic issue |

The result is expected under the current whole-line contract. Keep the safeguards. CashReviewService._receipt_breakdown expects a reversal event to match the original line amount. CashTrustService._records adds the original amount for each ALLOCATED row. A partial event alone cannot satisfy both readers. The supplier flow needs its own checks.

**D1 recommendation for review.** Keep the original gross allocation unchanged. Calculate its remaining amount once from accepted corrections. Have the document, payment, customer or supplier credit, history, handover, Outcomes and Trust Centre use the same remaining amount. Include the same business and operation ID for both entry paths. Revalidate the version and prevent any additional correction beyond the remainder. Test that a genuine duplicate is harmless and that a new request for the same amount can succeed after a fresh review. Do not enable partial posting by simply relaxing the warning.

The existing pilot draft proposes an owner request and independent finance review for every amount, with preview and request only for a solo owner. These are examples. No user permissions are granted. Review D1 with the technical and finance owners, D2 with the security and product owners and D3 with the product and risk reviewers. Resolve D4–D8 separately before implementing the privileged path.

## Run on an extracted review copy

From the project root, with Python 3.12, run the following. The default uses only the standard library, a new temporary SQLite file and the adjacent fictional receipt verifier. The receipt files are printed only if you add --json. No existing database path or connection URL is accepted.

    python -B scripts/demo/correction_pilot/rehearse.py

Optional Linux replication is separate from Windows verification. In a clean non-root Linux environment with psycopg2 and a trusted local PostgreSQL installation, specify the installation's bin folder containing initdb, postgres and pg_ctl. The helper starts a fresh temporary cluster using a private password on a randomly allocated loopback port. It verifies the data directory, stops the cluster and removes the temporary files on normal exit. It refuses a shell containing PG-prefixed variables. There is no need to run this on Windows.

    python -B scripts/demo/correction_pilot/rehearse.py --postgres-bin /path/to/postgresql/bin --json

The rehearsal has five simplified tables and fixed fictional identities. No real identity provider, signed audit history, live schema, external worker, bank, refund, or actual reporting pipeline is involved. The version and operation ID apply within one isolated test case. The handover is a small derived row. The controls are not a production implementation. The existing six audit modules still have 61 passes and 33 failures on the last isolated run. No missing routine is supplied here.
