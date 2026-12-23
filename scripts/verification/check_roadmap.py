"""Run the dependency-free local review suites. See LOCAL_REVIEW.md for full-stack tests."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PYTHON = [sys.executable, "-B"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="New JSON report path; keep evidence outside the source tree.")
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report filename.")
    node = shutil.which("node") or "node"
    checks = [
        ("shipped source", ROOT, PYTHON + ["scripts/verification/verify_source.py"]),
        ("receipt and invoice arithmetic", ROOT, PYTHON + ["scripts/verification/test_reconcile_finance.py"]),
        ("worker amount handling", ROOT, PYTHON + ["scripts/verification/test_worker_amounts.py"]),
        ("backup and health checks", ROOT, PYTHON + ["scripts/verification/check_reliability.py"]),
        ("audit test harness", ROOT, PYTHON + ["backend/tests/test_audit_harness_guards.py"]),
        ("pilot imports and scorecard", ROOT, PYTHON + ["scripts/pilot/test_pilot_tools.py"]),
        ("pilot register and subscriptions", ROOT, PYTHON + ["scripts/pilot/test_pilot_operations.py"]),
        ("founder report", ROOT, PYTHON + ["scripts/pilot/test_founder_report.py"]),
        ("offline correction history", ROOT, PYTHON + ["scripts/demo/correction_pilot/grouped_history_test.py"]),
        ("receipt verification", ROOT, PYTHON + ["scripts/demo/correction_pilot/verify_receipt_test.py"]),
        ("offline correction model", ROOT, [node, "--test", "scripts/demo/correction_pilot/model.test.cjs"]),
        ("inbox amounts (native Node 24)", ROOT / "frontend", [node, "--test", "scripts/test-correction-inbox.mjs"]),
    ]
    results = []
    for name, cwd, command in checks:
        print(f"Running {name}", flush=True)
        try:
            code = subprocess.run(command, cwd=cwd).returncode
            results.append({"check": name, "exit_code": code})
        except OSError as exc:
            results.append({"check": name, "exit_code": None, "error": str(exc)})
    result = {"scope": "portable checks only", "checks": results}
    if args.report:
        with args.report.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2)
    passed = sum(row["exit_code"] == 0 for row in results)
    print(f"{passed}/{len(results)} check groups passed")
    return int(passed != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
