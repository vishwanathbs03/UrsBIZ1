# Run UrsBiz locally

This build is for synthetic testing. Keep the uploaded project and its database intact. Extract the updated ZIP into its own short path, such as `D:\UrsBIZ2-review`. The project root is the folder that contains `frontend`, `backend`, and `scripts`.

See [the stability release notes](STABILITY.md) for current checks and limits. See [the Trust Centre walkthrough](TRUST_UPDATE.md) for the correction, comparison and close-date checks.

## First run on Windows

Use a clean PowerShell window from that root. These commands assume Python 3.12 with the Windows Python launcher and Node.js 24 with npm. Dependency installation needs access to the package registries. Keep your production environment files out of this folder. No Gemini token, account on a hosted service, or PostgreSQL server is needed for the demo.

```powershell
py -3.12 scripts\verification\verify_source.py
py -3.12 -m venv backend\.venv
$python = (Resolve-Path .\backend\.venv\Scripts\python.exe).Path
& $python -m pip install -r backend\requirements-dev.txt
& $python -m pip check
$env:VERCEL = "1"
$env:BACKEND_URL = "http://127.0.0.1:8001"
$env:NEXT_TELEMETRY_DISABLED = "1"
Push-Location frontend
npm.cmd ci
npm.cmd run type-check
npm.cmd run lint
npm.cmd run build
Pop-Location
& $python scripts\demo\local_cash.py
```

Stop if any command fails. Here `VERCEL=1` selects the repository's regular Next.js build output so that the local launcher can use `next start`. It performs no deployment. The launcher runs both services on loopback ports 3000 and 8001. It sets a random local session secret, uses placeholder AI and migrates a new temporary SQLite database. Use Ctrl+C to stop. A normal exit removes that database. An abrupt shutdown can leave a temporary folder behind.

For later runs in a fresh terminal, run `backend\.venv\Scripts\python.exe scripts\demo\local_cash.py` from the project root. On macOS or Linux use `python3.12 -m venv backend/.venv`, `backend/.venv/bin/python`, `npm`, and `export VERCEL=1 BACKEND_URL=http://127.0.0.1:8001 NEXT_TELEMETRY_DISABLED=1` for the same steps.

## First five minutes

1. Open [the local registration screen](http://127.0.0.1:3000/register) in a private window. Use fictional details and a fresh password you do not use anywhere else. Create a test business.
2. On the Dashboard, open **Weekly Cash Review → Try an example week**. Choose the Thursday and Saturday payments. A full Thursday payment changes the Friday result from a ₹22,000 shortfall to ₹2,000 left. A Saturday payment still leaves Friday short. The example writes no records.
3. Open **Cash Workspace → Imports**. For a repeatable test use the files under `backend/tests/fixtures/cash`. Preview and confirm each file once using the order below. The separate alternative outcomes file is a reference table. Do not import it.

| Import type | File | Control total (₹) |
| --- | --- | ---: |
| Opening cash | opening_cash.csv | 48,000 |
| Open customer bills | invoice_register.csv | 104,000 |
| Confirmed obligations | obligations.csv | 70,000 |
| Cleared allocations | cleared_allocations.csv | 12,000 |
| Payment promises | promises.csv | 24,000 |

4. Confirm A-101 has ₹24,000 open. R-01 is included in the opening and the promise adds no cash. Record a new receipt R-02 for ₹10,000 on 2026-12-17 against A-101. Leave the opening checkbox clear. Friday's shortfall should become ₹12,000 and A-101 should have ₹14,000 open.
5. Enter a reason and click Reverse on R-02. Check the ₹10,000 amount and A-101. Cancel once and verify that the balances stay unchanged. Open the same review again and choose Confirm full reversal. A-101 should have ₹24,000 open and the Friday shortfall should remain ₹12,000. Verify the unallocated credit. This action does not issue a refund.
6. In **Invoices & Receipts**, review B-102. Record a reason for resolving the dispute and confirm the hold has cleared. Check that no buyer was contacted.
7. To try splitting a receipt, add the two bills from `docs/pilot/examples/same_buyer.csv`. Use a fresh reference, ₹10,000.25 on 2026-12-17, ₹7,000 on INV-901 and ₹3,000.25 on INV-902. Try ₹3,000 first. Save should stay disabled while ₹0.25 is missing. A saved split is one receipt with two applications.

Dates in these fixtures are fixed. A stale-opening warning is expected more than seven days after the sample opening. The card uses latest records and a dated forecast window. It does not reconstruct what was known at a historical instant.

## Run the local checks

Stop the manual demo first. Use the same PowerShell window as setup or set `$python` again. Browser installation downloads Chromium if absent. The automated journey uses synthetic registration, two import confirmations, a blocked conflict, a correction request and withdrawal, a period close, a hold, a release, a split, a reversal and two comparison downloads. The browser test needs a desktop browser binary. Running a project named mobile emulates a phone viewport.

```powershell
$python = (Resolve-Path .\backend\.venv\Scripts\python.exe).Path
Push-Location frontend
npx.cmd playwright install chromium
Pop-Location
& $python scripts\demo\local_cash.py --check
& $python scripts\verification\check_stability.py
```

The SQLite check does not test the privileged audit worker. PostgreSQL tests may write destructive fixtures and must have their own empty, local, disposable cluster with no other users or workers. See `docs/pilot/worker-review/README.md`. Do not use a shared development or production database.

## Restoration and review

The ZIP contains the updated source. Any older worker patch is historical. Applying it again can overwrite the new checks. No production record needs rolling back. To discard the candidate, stop its processes and remove only the separate extracted folder. Keep the original project and ZIP.

## Roadmap candidate checks

From the extracted application root, run `python -B scripts/verification/check_roadmap.py` with Python 3.12 and Node 24. This runs portable checks and returns failure if any group fails. Add `--report <new-json-path>` to keep its results. After installing the locked dependencies and building the frontend as above, run `python scripts/verification/check_stability.py` and `python scripts/demo/local_cash.py --check-roadmap` using the backend virtual environment. The latter creates a disposable database and runs the cash workspace, wholesaler and offline correction browser specs. Never point this review at customer records.
