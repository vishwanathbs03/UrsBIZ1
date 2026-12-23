"""Check fresh per-suite pytest JUnit evidence against the 94 recorded test IDs."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from xml.etree import ElementTree as ET

REFERENCE = Path(__file__).with_name("wave11_recorded_cases.json")


def reference():
    rows = json.loads(REFERENCE.read_text(encoding="utf-8"))
    if Counter(rows.values()) != {"passed": 61, "failure": 33}:
        raise ValueError("Invalid 94-case reference.")
    return rows


def read_report(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 32_000_000:
        raise ValueError("Missing or invalid JUnit evidence.")
    raw = p.read_bytes().decode("utf-8-sig")
    if "<!DOCTYPE" in raw or "<!ENTITY" in raw:
        raise ValueError("Unexpected JUnit declaration.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ValueError("Malformed JUnit evidence.") from None
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("Expected pytest JUnit XML.")
    rows = {}
    for item in root.iter("testcase"):
        klass = item.get("classname", "").removeprefix("backend.").split(".")
        name = item.get("name", "")
        if len(klass) < 2 or klass[0] != "tests" or not name:
            raise ValueError("A test result lacks a valid module or case name.")
        key = "::".join(["tests/" + klass[1] + ".py", *klass[2:], name])
        if key in rows:
            raise ValueError("Duplicate test ID in JUnit report.")
        if any(child.tag not in ("failure", "error", "skipped", "system-out", "system-err", "properties")
               for child in item):
            raise ValueError("Unexpected JUnit outcome.")
        rows[key] = next((status for status in ("error", "failure", "skipped")
                          if item.find(status) is not None), "passed")
    if not rows:
        raise ValueError("No executed cases in JUnit report.")
    for group in [*root.iter("testsuite"), *([root] if root.tag == "testsuites" else [])]:
        tests = list(group.iter("testcase"))
        for field, tag in (("tests", None), ("errors", "error"), ("failures", "failure"), ("skipped", "skipped")):
            if field in group.attrib:
                total = len(tests) if tag is None else sum(tc.find(tag) is not None for tc in tests)
                if group.get(field) != str(total):
                    raise ValueError("JUnit counts disagree with individual outcomes.")
    return rows


def require_suite(path, target, counts):
    rows = read_report(path)
    module = target.replace(chr(92), "/").removeprefix("backend/")
    expected = {name for name in reference() if name.startswith(module + "::")}
    if not expected:
        raise ValueError("Audit module lacks a reviewed test inventory.")
    wrong = [k for k in rows if not k.startswith(module + "::")]
    missing = expected.difference(rows)
    bad = [k for k, outcome in rows.items() if outcome != "passed"]
    if wrong or missing or bad:
        raise ValueError(f"Incomplete audit suite. Missing {len(missing)}, wrong module {len(wrong)}, "
                         f"failed, skipped or errored {len(bad)}.")
    if counts.get("passed") != len(rows) or any(
        counts.get(k) for k in ("skipped", "failed", "error", "errors", "xfailed", "xpassed", "deselected")
    ):
        raise ValueError("Pytest summary does not confirm the JUnit passes.")
    return len(rows)
