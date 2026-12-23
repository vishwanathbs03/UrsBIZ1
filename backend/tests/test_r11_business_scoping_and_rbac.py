"""R11 Proof Suite: Active-business Action Board scoping, RBAC membership checks,
unassigned legacy privacy, team assignments, member removal, and report/worker isolation.
"""

from __future__ import annotations

import uuid
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
import pytest

from app.main import app
from app.models.action_item import ActionItem
from app.models.collaboration import BusinessMember, BusinessRole, MemberStatus
from app.models.user import User
from app.services.ai.providers.base import AssistantContext
from app.services.ai.reasoning.business_tools import ActionBoardTool
from app.repositories.business_repository import BusinessRepository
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


def _register_and_login(client: TestClient, suffix: str) -> tuple[dict[str, str], int]:
    email = f"r11_{suffix}_{uuid.uuid4().hex[:6]}@example.com"
    r = client.post(
        "/api/v1/auth/register",
        json={"full_name": f"User {suffix}", "email": email, "password": "Password123!"},
    )
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    uid = r.json()["user"]["id"]
    return {"Authorization": f"Bearer {token}"}, uid


def _create_biz(client: TestClient, headers: dict[str, str], legal_name: str) -> int:
    r = client.post(
        "/api/v1/business/minimal",
        json={
            "legal_name": legal_name,
            "industry": "Wholesale",
            "established_year": 2020,
            "employee_count": 5,
            "annual_revenue": 1_200_000.0,
        },
        headers=headers,
    )
    assert r.status_code in (200, 201), r.text
    return int(r.json()["business"]["id"])


def test_r11_two_companies_shared_owner_and_restricted_member_isolation(isolated_env) -> None:
    db, client = isolated_env

    owner_hdrs, owner_id = _register_and_login(client, "owner")
    mgr_hdrs, mgr_id = _register_and_login(client, "manager")
    viewer_hdrs, viewer_id = _register_and_login(client, "viewer")
    outsider_hdrs, outsider_id = _register_and_login(client, "outsider")

    # 1. Pre-onboarding financial task requires explicit business link
    fin_no_biz = client.post(
        "/api/v1/action-board",
        json={"title": "Follow up overdue invoice", "task_scope": "financial"},
        headers=owner_hdrs,
    )
    assert fin_no_biz.status_code == 422

    # 2. Ambiguous / unassigned legacy task owned exclusively by owner
    legacy_private = ActionItem(
        owner_id=owner_id,
        business_id=None,
        task_scope="general",
        title="Private Owner Unassigned Task",
    )
    db.add(legacy_private)
    db.commit()
    db.refresh(legacy_private)

    # Create two synthetic companies sharing owner
    biz_a = _create_biz(client, owner_hdrs, "Tumakuru Grain Traders")
    biz_b = _create_biz(client, owner_hdrs, "Kolar Silk Looms")

    # Add Manager & Viewer on Company A only
    db.add(BusinessMember(business_id=biz_a, user_id=mgr_id, role=BusinessRole.MANAGER.value, status=MemberStatus.ACTIVE.value))
    db.add(BusinessMember(business_id=biz_a, user_id=viewer_id, role=BusinessRole.VIEWER.value, status=MemberStatus.ACTIVE.value))
    db.commit()

    # Team members switch active_business_id to Company A cleanly; outsider rejected with 403
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=mgr_hdrs).status_code == 200
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=viewer_hdrs).status_code == 200
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=outsider_hdrs).status_code == 403

    # Owner switches to Company A, creates Company A financial task assigned to mgr_id
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=owner_hdrs).status_code == 200
    t_a_resp = client.post(
        "/api/v1/action-board",
        json={
            "title": "Alpha Cash Collection Check",
            "task_scope": "financial",
            "assigned_to_user_id": mgr_id,
        },
        headers=owner_hdrs,
    )
    assert t_a_resp.status_code == 201, t_a_resp.text
    task_a_id = t_a_resp.json()["id"]
    assert t_a_resp.json()["business_id"] == biz_a
    assert t_a_resp.json()["assigned_to_user_id"] == mgr_id

    # Cannot assign Company A task to outsider
    bad_assign = client.post(
        "/api/v1/action-board",
        json={"title": "Invalid Assignment", "assigned_to_user_id": outsider_id},
        headers=owner_hdrs,
    )
    assert bad_assign.status_code == 422

    # Owner switches to Company B, creates Company B task
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_b}, headers=owner_hdrs).status_code == 200
    t_b_resp = client.post(
        "/api/v1/action-board",
        json={"title": "Beta Supplier Reconciliation", "task_scope": "financial"},
        headers=owner_hdrs,
    )
    assert t_b_resp.status_code == 201
    task_b_id = t_b_resp.json()["id"]
    assert t_b_resp.json()["business_id"] == biz_b

    # Check list, direct detail, and export isolation when active on Company B:
    board_b = client.get("/api/v1/action-board", headers=owner_hdrs).json()
    assert [it["title"] for it in board_b["items"]] == ["Beta Supplier Reconciliation"]
    assert client.get(f"/api/v1/action-board/{task_a_id}", headers=owner_hdrs).status_code == 404
    export_b = client.get("/api/v1/action-board/export", headers=owner_hdrs)
    assert export_b.status_code == 200
    assert "Beta Supplier Reconciliation" in export_b.text
    assert "Alpha Cash Collection Check" not in export_b.text

    # Switch back to Company A -> list, detail, export swap cleanly; unassigned legacy stays out of shared board
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=owner_hdrs).status_code == 200
    board_a = client.get("/api/v1/action-board", headers=owner_hdrs).json()
    assert [it["title"] for it in board_a["items"]] == ["Alpha Cash Collection Check"]
    assert client.get(f"/api/v1/action-board/{task_b_id}", headers=owner_hdrs).status_code == 404

    # Private legacy unassigned visible ONLY to owner on /unassigned, NEVER to Manager or Viewer
    owner_unassigned = client.get("/api/v1/action-board/unassigned", headers=owner_hdrs).json()
    assert any(it["id"] == legacy_private.id for it in owner_unassigned["items"])
    mgr_unassigned = client.get("/api/v1/action-board/unassigned", headers=mgr_hdrs).json()
    assert mgr_unassigned["items"] == []
    assert client.get(f"/api/v1/action-board/{legacy_private.id}", headers=mgr_hdrs).status_code == 404

    # Role restriction: Viewer can list/detail/export Company A, cannot create/update/delete or run What-If
    assert client.get("/api/v1/action-board", headers=viewer_hdrs).status_code == 200
    assert client.get(f"/api/v1/action-board/{task_a_id}", headers=viewer_hdrs).status_code == 200
    assert client.get("/api/v1/action-board/export", headers=viewer_hdrs).status_code == 200
    assert client.post("/api/v1/action-board", json={"title": "Blocked Viewer Write"}, headers=viewer_hdrs).status_code == 403
    assert client.patch(f"/api/v1/action-board/{task_a_id}", json={"priority": "Low"}, headers=viewer_hdrs).status_code == 403
    assert client.post("/api/v1/scenarios/simulate", json={"title": "Blocked", "parameters": {"scenario_type": "sales_drop"}}, headers=viewer_hdrs).status_code == 403

    # Active Manager can read What-If, Data Confidence, Metrics Explorer, Reports
    assert client.get("/api/v1/data-confidence", headers=mgr_hdrs).status_code == 200
    assert client.get("/api/v1/metrics/gross_margin/explore", headers=mgr_hdrs).status_code == 200
    assert client.get("/api/v1/reports/unified", headers=mgr_hdrs).status_code == 200

    # AI ActionBoardTool strictly honors active business context
    tool = ActionBoardTool(BusinessRepository(db))
    res_a = tool.invoke(owner_id=owner_id, call=None, context=AssistantContext(business_id=biz_a, overall_business_score=50, band="Developing", dna=None))  # type: ignore[arg-type]
    res_b = tool.invoke(owner_id=owner_id, call=None, context=AssistantContext(business_id=biz_b, overall_business_score=50, band="Developing", dna=None))  # type: ignore[arg-type]
    assert [it["title"] for it in res_a.payload["items"]] == ["Alpha Cash Collection Check"]
    assert [it["title"] for it in res_b.payload["items"]] == ["Beta Supplier Reconciliation"]

    # Remove Manager membership -> immediate revocation across Action Board, What-If, Data Confidence, Reports, and Auth switcher
    member_row = db.query(BusinessMember).filter(BusinessMember.business_id == biz_a, BusinessMember.user_id == mgr_id).one()
    member_row.status = MemberStatus.REVOKED.value
    db.commit()

    assert client.get("/api/v1/action-board", headers=mgr_hdrs).status_code in (403, 404)
    assert client.get(f"/api/v1/action-board/{task_a_id}", headers=mgr_hdrs).status_code in (403, 404)
    assert client.get("/api/v1/scenarios", headers=mgr_hdrs).status_code in (403, 404)
    assert client.get("/api/v1/data-confidence", headers=mgr_hdrs).status_code in (403, 404)
    assert client.get("/api/v1/reports/unified", headers=mgr_hdrs).status_code in (403, 404)
    assert client.patch("/api/v1/auth/me", json={"active_business_id": biz_a}, headers=mgr_hdrs).status_code == 403
