"""Isolated unit tests proving honest exit-code and collect-all behavior of run_wave11_matrix.py.

Covers the 4 mandatory runner proof scenarios without touching PostgreSQL or existing runs:
  1. All required steps succeed -> overall_exit_code == 0.
  2. Single failing child -> remaining steps STILL execute and are collected;
     raw child exit codes preserved; overall_exit_code == 1.
  3. Missing required result/evidence step -> overall_exit_code == 1 with missing IDs recorded.
  4. Interrupted execution (KeyboardInterrupt) -> recorded as INTERRUPTED, prior steps kept,
     overall_exit_code == 130.
"""

from __future__ import annotations

import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from run_wave11_matrix import (
    StepResult,
    evaluate_run_result,
    execute_steps_collect_all,
    parse_pytest_output,
)


def test_runner_all_required_steps_pass_returns_zero() -> None:
    plan = [
        ("build", "build", lambda: StepResult("build", "build", "PASS", 0)),
        ("fresh_orig39", "test", lambda: StepResult("fresh_orig39", "test", "PASS", 0)),
        ("evidence", "evidence", lambda: StepResult("evidence", "evidence", "PASS", 0)),
    ]
    steps, verdict = execute_steps_collect_all(plan, ["build", "fresh_orig39", "evidence"])
    assert set(steps.keys()) == {"build", "fresh_orig39", "evidence"}
    assert verdict["overall_status"] == "PASS"
    assert verdict["overall_exit_code"] == 0
    assert verdict["missing_required_steps"] == []
    assert verdict["failed_required_steps"] == []


def test_runner_single_failing_child_collects_all_and_returns_nonzero() -> None:
    executed: list[str] = []

    def _ok(sid: str):
        def _fn() -> StepResult:
            executed.append(sid)
            return StepResult(sid, "test", "PASS", 0)
        return _fn

    def _fail() -> StepResult:
        executed.append("fresh_orig39")
        return StepResult(
            "fresh_orig39",
            "test",
            "FAIL",
            1,
            failed_ids=["backend/tests/test_financial_audit_security.py::test_rollback_atomicity_after_partial_failure"],
        )

    plan = [
        ("step_a", "test", _ok("step_a")),
        ("fresh_orig39", "test", _fail),
        ("step_after_failure", "test", _ok("step_after_failure")),
    ]
    steps, verdict = execute_steps_collect_all(plan, ["step_a", "fresh_orig39", "step_after_failure"])
    # Must NOT abort early after fresh_orig39 fails.
    assert executed == ["step_a", "fresh_orig39", "step_after_failure"]
    assert verdict["overall_status"] == "FAIL"
    assert verdict["overall_exit_code"] == 1
    assert verdict["failed_required_steps"] == ["fresh_orig39"]
    assert verdict["child_exit_codes"] == {"step_a": 0, "fresh_orig39": 1, "step_after_failure": 0}
    assert steps["fresh_orig39"].failed_ids == [
        "backend/tests/test_financial_audit_security.py::test_rollback_atomicity_after_partial_failure"
    ]


def test_runner_missing_required_result_returns_nonzero() -> None:
    steps = {
        "fresh_orig39": StepResult("fresh_orig39", "test", "PASS", 0),
        "fresh_sep19": StepResult("fresh_sep19", "test", "MISSING", None),
    }
    verdict = evaluate_run_result(steps, ["fresh_orig39", "fresh_sep19", "evidence_archive"])
    assert verdict["overall_status"] == "FAIL"
    assert verdict["overall_exit_code"] == 1
    assert verdict["missing_required_steps"] == ["fresh_sep19", "evidence_archive"]


def test_runner_interrupted_execution_records_status_and_returns_130() -> None:
    def _interrupt() -> StepResult:
        raise KeyboardInterrupt("Simulated SIGINT")

    plan = [
        ("step_before", "test", lambda: StepResult("step_before", "test", "PASS", 0)),
        ("step_interrupt", "test", _interrupt),
        ("step_never_run", "test", lambda: StepResult("step_never_run", "test", "PASS", 0)),
    ]
    steps, verdict = execute_steps_collect_all(plan, ["step_before", "step_interrupt", "step_never_run"])
    assert steps["step_before"].status == "PASS"
    assert steps["step_interrupt"].status == "INTERRUPTED"
    assert steps["step_interrupt"].exit_code == 130
    assert "step_never_run" not in steps
    assert verdict["overall_status"] == "INTERRUPTED"
    assert verdict["overall_exit_code"] == 130
    assert verdict["interrupted_steps"] == ["step_interrupt"]
    assert verdict["missing_required_steps"] == ["step_never_run"]


def test_parse_pytest_output_extracts_counts_failures_and_skips() -> None:
    sample = "\n".join([
        "FAILED backend/tests/a.py::test_one - AssertionError: boom",
        "SKIPPED [8] backend\\tests\\test_h8_11_real_llm_timeout_fix.py:374: Ollama unreachable",
        "==== 1 failed, 2 passed, 8 skipped, 4 warnings in 2.10s ====",
    ])
    summary_line, counts, failed_ids, skip_reasons = parse_pytest_output(sample)
    assert summary_line.startswith("==== 1 failed")
    assert counts == {"passed": 2, "failed": 1, "skipped": 8, "warnings": 4}
    assert failed_ids == ["backend/tests/a.py::test_one"]
    assert len(skip_reasons) == 1
    assert "Ollama unreachable" in skip_reasons[0]
