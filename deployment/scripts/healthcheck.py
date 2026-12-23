"""Check service responses without printing URLs, credentials or response bodies."""
import http.client
import json
import os
import sys
from urllib.parse import urlsplit


def fetch(origin, path, timeout):
    url = urlsplit(origin)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.password is not None or url.path not in ("", "/") or url.query or url.fragment):
        raise ValueError("Expected a service origin")
    client = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    conn = client(url.hostname, url.port, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Accept": "text/html" if path == "/" else "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError("Unhealthy status")
        if path == "/":
            if res.headers.get_content_type() != "text/html" or not res.read(1):
                raise ValueError("Frontend unavailable")
            return {}
        if res.headers.get_content_type() != "application/json":
            raise ValueError("Expected JSON")
        raw = res.read(65537)
        if len(raw) > 65536:
            raise ValueError("Oversized probe")
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise ValueError("Unexpected response")
        return body
    finally:
        conn.close()


def probe(label, origin, path, timeout):
    try:
        body = fetch(origin, path, timeout)
        if path.endswith("/live") and body.get("status") != "alive":
            raise ValueError("Not alive")
        if path.endswith("/ready"):
            if not all(body.get(k) is True for k in ("ready", "database", "knowledge", "migrations")):
                raise ValueError("Core unavailable")
            if (not body.get("expected_head") or body.get("current_revision") != body["expected_head"]
                    or body.get("missing_tables") != []):
                raise ValueError("Schema incomplete")
            if body.get("degraded") is True or body.get("ai") is not True:
                print("[WARN]", label, "AI degraded")
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        print("[FAIL]", label)
        return False
    print("[OK]", label)
    return True


def main():
    if len(sys.argv) != 1:
        return 2
    try:
        timeout = int(os.environ.get("HEALTHCHECK_TIMEOUT", "5"))
        if not 1 <= timeout <= 60:
            return 2
    except ValueError:
        return 2
    proxy = os.environ.get("PROXY_URL", "http://127.0.0.1")
    checks = [("proxy live", proxy, "/health/live"), ("proxy ready", proxy, "/health/ready"),
              ("frontend", proxy, "/")]
    if "BACKEND_URL" in os.environ:
        checks.append(("backend ready", os.environ["BACKEND_URL"], "/health/ready"))
    results = [probe(*item, timeout) for item in checks]
    return int(not all(results))


if __name__ == "__main__":
    sys.exit(main())
