"""R12 Proof Suite: Repeatable writes & approvals.

Simulates:
  1. Duplicate submission with identical Idempotency-Key + payload -> deterministic replay, single DB effect.
  2. Conflicting payload or filename under same Idempotency-Key -> HTTP 409 Conflict, zero side effects.
  3. Mid-write failure during transaction insert -> full rollback (0 orphan uploads), FAILED key retryable.
  4. Stale approval (mismatched expected_version or concurrent review) -> HTTP 409 / 400 rejection, exact 1 audit transition.
"""

from __future__ import annotations

import json
import uuid
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.action_item import ActionItem
from app.models.collaboration import ApprovalAudit, ApprovalEntityType, ApprovalRequest, BusinessMember, BusinessRole, MemberStatus
from app.models.sales import SalesTransaction, SalesUpload
from app.utils.database import Base, get_db


@pytest.fixture
def isolated_env():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(eng, "connect")
    def _fk_on(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=eng)
    SessionLocalTest = sessionmaker(bind=eng, autocommit=False, autoflush=False, expire_on_commit=False)
    db = SessionLocalTest()

    def _override_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    try:
        yield db, client
    finally:
        app.dependency_overrides.clear()
        db.close()
        Base.metadata.drop_all(bind=eng)
        eng.dispose()


def _setup_owner_and_biz(client: TestClient, suffix: str) -> tuple[dict[str, str], int, int]:
    email = f"r12_{suffix}_{uuid.uuid4().hex[:6]}@example.com"
    r = client.post(
        "/api/v1/auth/register",
        json={"full_name": f"Owner {suffix}", "email": email, "password": "Password123!"},
    )
    assert r.status_code == 201
    token = r.json()["access_token"]
    uid = int(r.json()["user"]["id"])
    hdrs = {"Authorization": f"Bearer {token}"}
    b = client.post(
        "/api/v1/business/minimal",
        json={
            "legal_name": f"R12 Store {suffix}",
            "industry": "Wholesale",
            "established_year": 2020,
            "employee_count": 5,
            "annual_revenue": 1_200_000.0,
        },
        headers=hdrs,
    )
    assert b.status_code in (200, 201)
    return hdrs, uid, int(b.json()["business"]["id"])


def test_r12_sales_idempotency_conflict_and_midwrite_rollback(isolated_env) -> None:
    db, client = isolated_env
    hdrs, _uid, biz_id = _setup_owner_and_biz(client, "sales")

    csv_a = b"date,product_name,quantity,unit_price\n2026-04-01,Atta 10kg,2,300\n"
    csv_b = b"date,product_name,quantity,unit_price\n2026-04-01,Rice 25kg,1,900\n"
    mapping = json.dumps({
        "transaction_date": "date",
        "product_name": "product_name",
        "quantity": "quantity",
        "unit_price": "unit_price",
    })
    key = f"r12-key-{uuid.uuid4().hex[:8]}"

    # 1. Mid-write failure during bulk_insert_transactions must roll back SalesUpload completely
    with patch(
        "app.repositories.sales_repository.SalesRepository.bulk_insert_transactions",
        side_effect=RuntimeError("Simulated mid-write disk interruption"),
    ):
        fail_res = client.post(
            "/api/v1/sales/upload/confirm",
            headers={**hdrs, "Idempotency-Key": key},
            files={"file": ("sales_a.csv", csv_a, "text/csv")},
            data={"mapping": mapping},
        )
        assert fail_res.status_code == 500
    assert db.query(SalesUpload).filter(SalesUpload.business_id == biz_id).count() == 0
    assert db.query(SalesTransaction).filter(SalesTransaction.business_id == biz_id).count() == 0

    # 2. Retry with same key succeeds once
    res1 = client.post(
        "/api/v1/sales/upload/confirm",
        headers={**hdrs, "Idempotency-Key": key},
        files={"file": ("sales_a.csv", csv_a, "text/csv")},
        data={"mapping": mapping},
    )
    assert res1.status_code == 200, res1.text
    upload_id_1 = res1.json()["upload_id"]
    assert db.query(SalesUpload).filter(SalesUpload.business_id == biz_id).count() == 1
    assert db.query(SalesTransaction).filter(SalesTransaction.business_id == biz_id).count() == 1

    # 3. Duplicate submission replay with identical payload returns exact cached response & keeps count=1
    res2 = client.post(
        "/api/v1/sales/upload/confirm",
        headers={**hdrs, "Idempotency-Key": key},
        files={"file": ("sales_a.csv", csv_a, "text/csv")},
        data={"mapping": mapping},
    )
    assert res2.status_code == 200
    assert res2.json()["upload_id"] == upload_id_1
    assert db.query(SalesUpload).filter(SalesUpload.business_id == biz_id).count() == 1

    # 4. Conflicting payload under the SAME idempotency key returns 409 Conflict!
    conflict_res = client.post(
        "/api/v1/sales/upload/confirm",
        headers={**hdrs, "Idempotency-Key": key},
        files={"file": ("sales_a.csv", csv_b, "text/csv")},
        data={"mapping": mapping},
    )
    assert conflict_res.status_code == 409
    assert db.query(SalesUpload).filter(SalesUpload.business_id == biz_id).count() == 1
    assert db.query(SalesTransaction).filter(SalesTransaction.business_id == biz_id).count() == 1


def test_r12_stale_approval_version_conflict_and_audit_trail(isolated_env) -> None:
    db, client = isolated_env
    owner_hdrs, owner_id, biz_id = _setup_owner_and_biz(client, "app_owner")

    # Add an Analyst requester + Manager reviewer
    ana_email = f"r12_ana_{uuid.uuid4().hex[:6]}@example.com"
    r_ana = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Analyst", "email": ana_email, "password": "Password123!"},
    )
    ana_id = int(r_ana.json()["user"]["id"])
    ana_hdrs = {"Authorization": f"Bearer {r_ana.json()['access_token']}"}
    db.add(BusinessMember(business_id=biz_id, user_id=ana_id, role=BusinessRole.ANALYST.value, status=MemberStatus.ACTIVE.value))
    db.commit()
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_id}, headers=ana_hdrs).status_code == 200

    # Create target ActionItem inside this business
    item = ActionItem(owner_id=owner_id, business_id=biz_id, task_scope="financial", title="Credit hold release")
    db.add(item)
    db.commit()
    db.refresh(item)

    sub = client.post(
        "/api/v1/approvals",
        json={
            "entity_type": ApprovalEntityType.BUDGET.value,
            "entity_id": str(item.id),
            "title": "Approve vendor payment release",
            "financial_impact_amount": 45000.0,
        },
        headers=ana_hdrs,
    )
    assert sub.status_code == 201, sub.text
    req_id = sub.json()["id"]
    assert sub.json()["version"] == 1

    # First reviewer (Owner) approves with expected_version=1 -> version becomes 2
    rev1 = client.post(
        f"/api/v1/approvals/{req_id}/review",
        json={"action": "APPROVE", "decision_notes": "Verified invoice", "expected_version": 1},
        headers=owner_hdrs,
    )
    assert rev1.status_code == 200, rev1.text
    assert rev1.json()["status"] == "APPROVED"
    assert rev1.json()["version"] == 2

    # Stale second approval attempt with expected_version=1 -> 409 Conflict!
    stale_rev = client.post(
        f"/api/v1/approvals/{req_id}/review",
        json={"action": "REJECT", "decision_notes": "Stale browser tab", "expected_version": 1},
        headers=owner_hdrs,
    )
    assert stale_rev.status_code == 409

    # Verify structured audit metadata written cleanly
    audits = db.query(ApprovalAudit).filter(ApprovalAudit.approval_request_id == req_id).all()
    assert len(audits) == 2
    approve_audit = [a for a in audits if a.action == "APPROVE"][0]
    assert approve_audit.details["actor_user_id"] == owner_id
    assert approve_audit.details["business_id"] == biz_id
    assert approve_audit.details["original_reference"] == f"BUDGET:{item.id}"
    assert approve_audit.details["version"] == 2
    assert approve_audit.details["reason"] == "Verified invoice"
