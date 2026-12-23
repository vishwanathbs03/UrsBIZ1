> Historical build. For the current update see [Trust Centre](TRUST_UPDATE.md) and [merge instructions](UrsBiz_Merge_Prompt.md).

# UrsBiz development update

**19 December 2026 · Local review candidate · R42 HOLD**

Use the updated ZIP for a local demonstration with synthetic data. The original upload remains untouched. No live site, repository, business database, email or deployment was changed. The project keeps its Next.js frontend, FastAPI backend, database models, navigation, themes and Digital Twin.

Start with [the Windows walkthrough](LOCAL_REVIEW.md) inside the extracted project. The ZIP also contains a sample buyer file, a focused worker patch for review, a file manifest and a single prompt for local verification.

## What a shop owner can do now

| Task | What changed |
| --- | --- |
| Try the product before entering data | Open **Dashboard → Weekly Cash Review → Try an example week**. Switch between no payment, partial, on-time and late payment. The example stays in the browser and cannot post a receipt. |
| Prepare an export | Download a blank template for each of the five cash imports. Preview a UTF-8 CSV or one visible XLSX worksheet. Formulas, spreadsheet errors, duplicate headers and unacceptable workbook sizes are rejected. Check control totals before confirming. |
| Match a bank receipt | Split one payment across 2–20 different open bills with the same identified buyer alias. The total must match to the paise. A failed split rolls back. Retrying the same operation does not apply it twice. |
| Handle a disputed bill | An authorized reviewer can apply a contact hold, flag an unmatched payment claim or release a hold with a reason. A stale form receives a conflict. Resolving a dispute does not settle the bill. Buyer messaging remains disabled. |
| Correct an allocation | A receipt contributes cash once, including any amount still unallocated. Reversing its application restores invoice credit. The workspace shows the remaining credit and distinguishes it from a refund. |
| Understand the forecast | The app distinguishes the opening date, forecast period and latest included receipt. The What-If view finds Friday and Saturday by calendar date. The cash assistant looks up actual invoice references and amounts. |
| Share a weekly review | PDF tables continue beyond 25 rows and repeat headings. Kannada text uses HarfBuzz shaping and accessible Unicode text. The CSV and PDF distinguish the opening from later records. |

The sample week begins at ₹48,000. Wednesday's supplier bill takes ₹45,000 and Friday payroll takes ₹25,000. A ₹24,000 promise adds no cash. A ₹10,000 Thursday receipt reduces the Friday shortfall from ₹22,000 to ₹12,000. Reversing only its invoice application keeps the ₹12,000 shortfall and creates unapplied credit. A real refund needs a separate, authorized workflow.

## Verification

| Independent check | Result |
| --- | --- |
| TypeScript, lint and optimized Next.js build | Passed. All 29 static pages generated. Next still warns about its legacy lint command. |
| PostgreSQL 18.6 and Chromium | All four journeys passed on desktop and phone-sized viewports in light and dark themes. The final test used the UI to reverse a split line and checked ₹3,000.25 of restored credit. |
| Temporary SQLite launcher | Desktop browser smoke passed with the original API reversal step. A normal exit stopped both servers. |
| Cash, invoice permissions, reports, localization, offline guard | 31 passed with Python network sockets disabled. Includes a stale review, forbidden viewer actions, invalid workbook inputs, overpayments and split rollback. |
| Deterministic assistant, local restore and four mocked provider/configuration cases | 9 passed with Python network sockets disabled. No live model validation was requested or completed. |
| Original seven PostgreSQL diagnostics | Before, two passed and five failed. After, five passed and two reversal cases still failed. The three stale-worker regressions passed. |
| Reapply worker-only patch to a clean second copy | Patch check and byte comparison passed. Three original worker regressions and 12 new tests passed. |
| Six PostgreSQL financial audit and worker test files | **61 passed, 33 failed**, exit 1. The focused worker results above overlap this group. |
| Schema and packaging | Fresh PostgreSQL migrations to head and a second upgrade succeeded. No new migration was introduced. Pinned Python dependencies passed pip check. The final source manifest and ZIP were validated locally. |

An earlier broad backend run reported 2,069 passed, 38 failed, 8 skipped and one collection error. This was an intermediate build. Four failures involved HTTPX client initialization with the environment's SOCKS proxy and one involved the cross-platform formatter runner. Those five tests passed in isolated reruns. The application connector that pytest treated as a test is marked explicitly as an application class.

Automatic approval review stopped two broader reruns because of the risk that a provider test could transmit project-derived data to an external AI endpoint. The second run was stopped even with local settings. Neither counts as a completed run. The final source adds an HTTPX guard for unit tests and a regression check for the guard. The focused reruns used socket restrictions and mock providers. **There is no completed all-green full-suite result for this build.** No conclusion about external delivery can be drawn from a stopped run.

## Local timing sample

The following measurements come from the final four synthetic PostgreSQL browser journeys. They measure backend request duration, excluding browser and network time. The sample is small and p95 uses nearest rank. It provides a local baseline only.

| Operation | Calls | Median (ms) | p95 (ms) |
| --- | ---: | ---: | ---: |
| imports/preview | 8 | 64.2 | 90.5 |
| weekly-review | 88 | 92.0 | 182.6 |
| receipts/split | 4 | 122.9 | 229.4 |
| invoices/review | 8 | 64.0 | 85.1 |

## Release risks and decisions

1. **The signed financial audit path is blocked.** The PostgreSQL customer and supplier reversal procedures and key rotation and revocation procedures remain absent. This prevents verifying authorization, rollback, concurrency, and some worker outcomes. Several failures share the same underlying cause. The normal owner identity mapping also needs an approved resolution. No grants, placeholder procedures or human approvals were invented.
2. **Concurrency and corrections need review.** An older worker now checks its exact claim before acknowledging. Abandoned jobs at their retry limit are left for reconciliation. Missing retry nonces use the project test contract's stable fallback. These choices need technical review. They cannot establish exactly-once money movement. The cash-review service and the signed ledger are separate.
3. **Buyer identity and dates have limits.** Matching uses the existing buyer alias because this source lacks a durable buyer ID in the cash workflow. Equal names can represent different people. Confirm the identity before a split. A forecast uses the latest recorded data. It is not a point-in-time ledger. A reader should verify Kannada print quality and copy/paste in the target PDF viewer. Poppler recovered the Kannada heading. A second extractor repeated adjacent English text in one mixed-language line.
4. **Monitoring is local.** New aggregate counters cover preview outcomes, rejected rows, control mismatches and opening status. The Prometheus file adds local latency and error rules with suggested trial thresholds. The YAML parsed locally. Alert delivery, promtool evaluation, remote CI, staging restore and cost per business review have not been verified. The deterministic cash endpoint does not itself call a paid AI model. Hosting and support costs are still unknown.
5. **Customer readiness still requires evidence.** Keep real uploads, live messaging, paid plans and Wave 2 scoring on hold. Complete privacy and retention review, owner decisions, isolated regression checks, and the staging rehearsal. The current discovery log has no verified owner trial. Interview three owners and validate two representative exports under the agreed privacy process before treating the four-week pilot as approved.

## What to do with this handoff

Extract beside the original. Start with the temporary local demo. Use the supplied next-agent prompt once to check the candidate on Windows. The priority is closing the audit and isolation gaps before adding more product scope. The existing roadmap remains the release plan. No gate was signed off by this update.

Inside the ZIP, open the following paths.

- [Local setup and walkthrough](LOCAL_REVIEW.md)
- [Next-agent prompt](UrsBiz_Next_Agent_Prompt.md)
- [Audit worker checks and rollback notes](worker-review/README.md)
- [Names of the 33 failing tests](worker-review/failures.txt)
- [Source changes](source-changes.txt) and [source checksums](source.sha256)
- [Updated backlog](REMAINING_DEVELOPMENT_BACKLOG.md)

## Build identity

The candidate changes 32 existing files and adds 26 under the backend, frontend, deployment, scripts and CI paths. Documentation is additional. The source manifest lists those five trees with SHA-256 hashes and relative paths. Its own SHA-256 digest identifies the source independently of ZIP compression and date metadata.

| Item | SHA-256 |
| --- | --- |
| Original uploaded ZIP | `e61b75040c052f7072b67e15e3710f882e6d4a3d3d9b2252280f12c9ba160823` |
| Candidate source manifest | `70d2430efec055301e931295e527c7995752ba5279c68869b33b7a4749a6b835` |

The archive excludes Git metadata, installed dependencies, compiled output, prior test results, temporary storage, four debug screenshots and six nested legacy evidence archives. The previous evidence stays in the original upload. Older historical reports remain for context. This report describes the current candidate.
