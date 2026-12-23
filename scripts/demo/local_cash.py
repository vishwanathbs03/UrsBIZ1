"""Launch a disposable, synthetic-only UrsBiz session using installed dependencies."""
import argparse
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend"
BACK = ROOT / "backend"


def ready(process, url):
    local = build_opener(ProxyHandler({}))
    for _ in range(90):
        if process.poll() is not None:
            raise RuntimeError("A local server stopped. Check the preceding output.")
        try:
            with local.open(url, timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(1)
    raise RuntimeError(f"The local service at {url} did not become ready.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check", action="store_true", help="Run the desktop Playwright cash test and exit.")
    checks.add_argument("--check-roadmap", action="store_true", help="Run the cash, wholesaler and offline correction journeys on all four browser projects.")
    args = parser.parse_args()
    node = shutil.which("node")
    if not node or not (FRONT / "node_modules/next/dist/bin/next").is_file() or not (FRONT / ".next/BUILD_ID").exists():
        raise SystemExit("Install Node.js, run npm ci and build the frontend first. See docs/pilot/LOCAL_REVIEW.md.")
    for port in (3000, 8001):
        with socket.socket() as check:
            try:
                check.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(f"Port {port} is already in use. Leave existing services alone and retry later.")
    scratch = tempfile.mkdtemp(prefix="ursbiz-synthetic-")
    base = Path(scratch)
    url = "sqlite:///" + (base / "demo.db").as_posix()
    env = dict(os.environ, APP_ENV="test", DATABASE_URL=url, DATABASE_URL_UNPOOLED=url,
               JWT_SECRET_KEY=secrets.token_urlsafe(48), COOKIE_SECURE="false",
               AI_PROVIDER="placeholder", AI_API_KEY="", AI_SECONDARY_PROVIDER="",
               AI_SECONDARY_API_KEY="", AI_BASE_URL="http://127.0.0.1:1",
               OLLAMA_BASE_URL="http://127.0.0.1:1", NEXT_TELEMETRY_DISABLED="1",
               REPORTS_STORAGE_DIR=str(base / "reports"), UPLOAD_STORAGE_DIR=str(base / "uploads"),
               BACKEND_URL="http://127.0.0.1:8001", E2E_BASE_URL="http://127.0.0.1:3000",
               CASH_LOCAL_E2E="1", VERCEL="1")
    if args.check_roadmap:
        env["RATE_LIMIT_ENABLED"] = "false"
    services = []
    try:
        subprocess.run([sys.executable, "-m", "alembic", "-c", "migrations.ini", "upgrade", "head"],
                       cwd=BACK, env=env, check=True)
        services.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                                           "--host", "127.0.0.1", "--port", "8001"], cwd=BACK, env=env))
        ready(services[-1], env["BACKEND_URL"] + "/")
        services.append(subprocess.Popen([node, "node_modules/next/dist/bin/next", "start",
                                           "-H", "127.0.0.1", "-p", "3000"], cwd=FRONT, env=env))
        ready(services[-1], env["E2E_BASE_URL"] + "/register")
        if args.check_roadmap:
            return subprocess.run(
                [node, "node_modules/@playwright/test/cli.js", "test", "cash-workspace-local.spec.ts",
                 "wholesaler-journey.spec.ts", "correction-pilot.spec.ts", "--workers=1"],
                cwd=FRONT, env=env,
            ).returncode
        if args.check:
            return subprocess.run(
                [node, "node_modules/@playwright/test/cli.js", "test", "cash-workspace-local.spec.ts",
                 "--project=desktop-light"], cwd=FRONT, env=env
            ).returncode
        print("Open http://127.0.0.1:3000/register in a private window. Use synthetic data only.", flush=True)
        print("Ctrl+C ends this session and deletes its temporary database.", flush=True)
        while all(service.poll() is None for service in services):
            time.sleep(1)
        raise SystemExit("A server stopped unexpectedly.")
    except KeyboardInterrupt:
        return 0
    finally:
        for service in reversed(services):
            if service.poll() is None:
                service.terminate()
                try:
                    service.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    service.kill()
                    service.wait()
        # On Windows, SQLite file handles can lag briefly after TerminateProcess.
        for _ in range(10):
            shutil.rmtree(scratch, ignore_errors=True)
            if not base.exists():
                break
            time.sleep(0.5)
        if base.exists():
            print(f"Warning: could not remove temporary folder {scratch}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
