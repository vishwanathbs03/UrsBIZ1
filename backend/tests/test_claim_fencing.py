"""PostgreSQL regressions. Only use a disposable local database with no active workers."""
from unittest.mock import patch

import pytest
from sqlalchemy import text
from wave11_test_support import isolate_job

from test_wave11_d2_d7_diagnostics import (
    AuditWorkerService, TestIdentityAuthority as Identity, WorkerContextEncryption,
    pg_engines, d7_fixture,
)


@pytest.fixture()
def queue(pg_engines, d7_fixture):
    admin, app, worker = pg_engines
    identity = Identity()
    private, public = WorkerContextEncryption.generate_keypair()
    fix = d7_fixture

    def enqueue(label):
        return AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"], job_type="TRANSITION_CHECKPOINT",
            idempotency_key=label + fix["suffix"], worker_public_key_pem=public,
            auth_token=identity.mint_token(subject=fix["owner_id"]),
            payload={"transition_id": label + fix["suffix"]}, app_engine=app,
        )

    def run(owner):
        return AuditWorkerService.claim_and_process_job(
            worker_engine=worker, worker_private_key_pem=private,
            idp_public_key_pem=identity.public_key_pem, kms_provider=fix["kms_provider"],
            lease_owner=owner,
        )

    job = enqueue("first")
    with isolate_job(admin, job):
        yield admin, job, enqueue, run


def _current(admin, job):
    with admin.connect() as db:
        return db.execute(text("SELECT * FROM audit_worker_jobs WHERE job_id=:j"), {"j": job}).mappings().one()


@pytest.mark.parametrize("late_failure", [False, True])
@pytest.mark.parametrize("replacement", ["different", "original"])
@pytest.mark.parametrize("finish_first", [False, True])
def test_claim_generation_guards_entire_row(queue, late_failure, replacement, finish_first):
    """Nest two workers deterministically. Each claim, read and ACK has its own DB transaction."""
    admin, job, _, run = queue
    snapshots = []
    calls = 0

    def work(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            with admin.begin() as db:
                db.execute(text("UPDATE audit_worker_jobs SET lease_expires_at=NOW()-INTERVAL '1 second' "
                                "WHERE job_id=:j"), {"j": job})
            if finish_first:
                assert run(replacement)["status"] == "COMPLETED"
                snapshots.append(_current(admin, job))
            else:
                # Pause the replacement just before its real conditional ACK.
                with patch.object(AuditWorkerService, "_finish_claim", side_effect=intercept):
                    assert run(replacement)["status"] == "STALE_CLAIM"
                snapshots.append(_current(admin, job))
            if late_failure:
                raise ValueError("obsolete")
            return {"worker": "old"}
        return {"worker": "new"}

    pending = []
    def intercept(*args, **kwargs):
        pending.append((args, kwargs))
        return False

    with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=work):
        result = run("original")
    assert len(snapshots) == 1
    before = snapshots[0]
    assert before["status"] == ("COMPLETED" if finish_first else "CLAIMED")
    assert before["attempts"] == 2 and before["lease_owner"] == replacement
    assert result["status"] == "STALE_CLAIM" and result["acknowledged"] is False
    assert dict(_current(admin, job)) == dict(before)
    if pending:
        args, kwargs = pending[0]
        assert AuditWorkerService._finish_claim(*args, **kwargs)
        assert not AuditWorkerService._finish_claim(*args, **kwargs)
    assert _current(admin, job)["status"] == "COMPLETED"


def test_exhausted_row_does_not_starve_next_job(queue):
    admin, job, enqueue, run = queue
    with admin.begin() as db:
        db.execute(text("UPDATE audit_worker_jobs SET status='CLAIMED', attempts=max_attempts, "
                        "lease_owner='abandoned', lease_expires_at=NOW()-INTERVAL '1 minute' "
                        "WHERE job_id=:j"), {"j": job})
    before = _current(admin, job)
    healthy = enqueue("next")
    with patch.object(AuditWorkerService, "execute_transition_checkpoint", return_value={"status": "ok"}) as execute:
        receipt = run("next-worker")
        assert receipt["job_id"] == healthy and receipt["status"] == "COMPLETED"
        notice = run("next-worker")
        assert notice["job_id"] == job and notice["status"] == "RECONCILIATION_REQUIRED"
        assert execute.call_count == 1
    assert dict(_current(admin, job)) == dict(before)


def test_current_failure_retries_without_leaking_raw_error(queue):
    admin, job, _, run = queue
    with patch.object(AuditWorkerService, "execute_transition_checkpoint",
                      side_effect=[ValueError("private details"), {"status": "ok"}]):
        result = run("current")
        assert result["status"] == "PENDING" and result["error"] == "ValueError"
        assert _current(admin, job)["error_message"] == "ValueError"
        assert run("current")["status"] == "COMPLETED"
    after = _current(admin, job)
    assert after["attempts"] == 2 and after["error_message"] is None


def test_unreclaimed_expired_worker_can_still_finish(queue):
    admin, job, _, run = queue

    def finish_after_expiry(**kwargs):
        with admin.begin() as db:
            db.execute(text("UPDATE audit_worker_jobs SET lease_expires_at=NOW()-INTERVAL '1 second' "
                            "WHERE job_id=:j"), {"j": job})
        return {"status": "ok"}

    with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=finish_after_expiry):
        assert run("current")["status"] == "COMPLETED"
    assert _current(admin, job)["attempts"] == 1


def test_last_current_failure_stops_at_configured_attempt_count(queue):
    admin, job, _, run = queue
    limit = _current(admin, job)["max_attempts"]
    with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=ValueError("cannot finish")) as op:
        for attempt in range(1, limit + 1):
            response = run("current")
            assert response["status"] == ("PENDING" if attempt < limit else "FAILED")
        idle = run("current")
        assert idle is None or idle.get("job_id") != job
        assert op.call_count == limit
    assert _current(admin, job)["attempts"] == limit
