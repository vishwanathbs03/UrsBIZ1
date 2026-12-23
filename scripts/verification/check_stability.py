"""Run focused regression checks on a temporary SQLite test workspace with provider calls off."""
from pathlib import Path
import os
import secrets
import shutil
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[2]
TESTS = [
    "test_phase8_health.py",
    "test_r11_business_scoping_and_rbac.py",
    "test_collaboration_approval_rbac.py",
    "test_cash_trust.py",
    "test_r31_to_r39_ai_ux_ops.py",
    "test_cash_extensions.py",
    "test_hybrid_cash.py",
    "test_follow_up_centre.py",
    "test_business_actions.py",
    "test_expense_plan.py",
    "test_weekly_insights.py",
    "test_r22_to_r30_cash_review_suite.py",
    "test_r36_r37_acceptance.py",
    "test_phase6_29_accessibility_localization.py",
    "test_offline_http_policy.py",
    "test_stability.py",
    "test_worker_queue_amounts.py",
    "test_report_export_centre.py",
    "test_sprint13_reports_suite.py",
    "test_sprint23_profile.py",
    "test_connector_framework.py::test_production_encryption_key_enforcement",
]


def main() -> int:
    backend = PROJECT / "backend"
    with tempfile.TemporaryDirectory(prefix="ursbiz-stability-") as temp:
        # Keep OS tools and platform settings. Never forward a developer's service credentials.
        allowed = {"PATH", "PATHEXT", "USERPROFILE", "HOME", "LANG", "SYSTEMROOT", "TMP", "TEMP",
                   "TMPDIR", "COMSPEC", "LOCALAPPDATA", "APPDATA", "WINDIR", "LD_LIBRARY_PATH"}
        env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
        env.update(
            APP_ENV="test", APP_DEBUG="false", RATE_LIMIT_ENABLED="false", COOKIE_SECURE="false",
            DATABASE_URL="sqlite:///" + (Path(temp) / "test.db").as_posix(), DATABASE_URL_UNPOOLED="", URSBIZ_PYTEST_USE_EXTERNAL_DB="0",
            AI_PROVIDER="placeholder", AI_SECONDARY_PROVIDER="", AI_API_KEY="", AI_SECONDARY_API_KEY="",
            AI_BASE_URL="http://127.0.0.1:1", OLLAMA_BASE_URL="http://127.0.0.1:1",
            KMS_PROVIDER_TYPE="memory", KMS_DATABASE_URL="", JWT_SECRET_KEY=secrets.token_hex(32),
            CONNECTOR_ENCRYPTION_KEY="", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
            REPORTS_STORAGE_DIR=str(Path(temp) / "reports"),
        )
        for path in (backend / ".env", backend / "backend/.env"):
            if path.exists():
                print("Run from a clean extracted copy without a private .env file.", file=sys.stderr)
                return 2
        node = shutil.which("node", path=env.get("PATH"))
        if node is None or subprocess.run(
            [node, "--import", "tsx", "-e", ""], cwd=PROJECT / "frontend",
            env=env, capture_output=True,
        ).returncode:
            print("Setup incomplete: the formatter check requires Node with the tsx loader. "
                  "Run npm ci --offline --include=dev in the staged frontend using the approved cache, "
                  "then rerun check_stability.py.", file=sys.stderr)
            return 2
        isolation = (["--allow-hosts=127.0.0.1,localhost,::1"] if sys.platform == "win32"
                     else ["--disable-socket", "--allow-unix-socket"])
        args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", *isolation]
        return subprocess.run([*args, *("tests/" + name for name in TESTS)], env=env, cwd=backend).returncode


if __name__ == "__main__":
    raise SystemExit(main())
