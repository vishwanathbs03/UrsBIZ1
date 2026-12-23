"""Unit and Integration tests for /api/v1/analytics endpoint — Sprint 13.1."""

from __future__ import annotations

import os
import sys
import time
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite:///" + str(BACKEND / "atlas_ai.db").replace("\\", "/"))
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-32-bytes-long-key-12345")

from fastapi.testclient import TestClient
from app.main import app
from app.models.digital_presence import DigitalPresence
from app.models.user import User
from app.repositories.business_repository import BusinessNotFound, BusinessRepository
from app.services.analytics_v1_service import AnalyticsV1Service
from app.utils.database import Base, SessionLocal, engine

Base.metadata.create_all(bind=engine)


def test_analytics_v1_unit():
    db = SessionLocal()
    try:
        ts = int(time.time())
        user = User(
            email=f"anv1_new_{ts}@example.com",
            password_hash="hash",
            full_name="Analytics V1 User",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        repo = BusinessRepository(db)
        service = AnalyticsV1Service(repo)

        # 1. Profile missing -> raises BusinessNotFound
        try:
            service.compute(user.id)
            assert False, "Expected BusinessNotFound"
        except BusinessNotFound:
            pass

        # 2. Create business
        repo.create(
            owner_id=user.id,
            legal_name="Apex Global Logistics",
            industry="Supply Chain",
            established_year=2019,
            employee_count=16,
            annual_revenue=520000.0,
            revenue_currency="USD",
            country="US",
            state_region="IL",
            city="Chicago",
        )
        db.commit()

        fresh = repo.get_by_owner(user.id)
        assert fresh is not None

        res = service.calculate_overview(fresh)
        assert res.overview.business_name == "Apex Global Logistics"
        assert res.overview.health_score > 0
        assert res.metrics.growth_score > 0
        assert res.metrics.digital_readiness > 0
        assert len(res.trends.monthly_trend) == 6
        assert len(res.trends.yearly_trend) == 3
        assert len(res.strengths) >= 1

        print("[PASS] Unit test for AnalyticsV1Service passed cleanly!")

    finally:
        db.close()


def test_analytics_v1_api():
    client = TestClient(app)
    ts = int(time.time())

    # 1. Unauthenticated -> 401
    res = client.get("/api/v1/analytics")
    assert res.status_code == 401

    # 2. Register & login
    email = f"anv1_api_new_{ts}@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"full_name": "API User", "email": email, "password": "Password123!"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    cookies = login.cookies

    # 3. Missing profile -> 404
    assert client.get("/api/v1/analytics", cookies=cookies).status_code == 404

    # 4. Create business -> 200 OK
    client.post(
        "/api/v1/business",
        json={
            "basic": {
                "legal_name": "Apex Analytics Enterprise",
                "industry": "Robotics",
                "established_year": 2020,
                "employee_count": 20,
                "annual_revenue": 780000.0,
                "revenue_currency": "USD",
            }
        },
        cookies=cookies,
    )

    get_res = client.get("/api/v1/analytics", cookies=cookies)
    assert get_res.status_code == 200
    body = get_res.json()
    assert "generated_at" in body
    assert "analytics" in body
    assert body["analytics"]["overview"]["business_name"] == "Apex Analytics Enterprise"

    print("[PASS] Integration test for /api/v1/analytics passed cleanly!")


def test_analytics_v1_with_digital_presence():
    """Verify /api/v1/analytics uses DigitalPresence.website_url for both present and blank URLs."""
    client = TestClient(app)
    suffix = uuid.uuid4().hex[:10]
    email = f"anv1_dp_{suffix}@example.com"

    client.post(
        "/api/v1/auth/register",
        json={"full_name": "DP Analytics User", "email": email, "password": "Password123!"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    cookies = login.cookies

    create_res = client.post(
        "/api/v1/business",
        json={
            "basic": {
                "legal_name": "Acme Digital Check",
                "industry": "Textiles",
                "established_year": 2018,
                "employee_count": 12,
                "annual_revenue": 18000000.0,
                "revenue_currency": "INR",
            },
            "digital_presence": {
                "website_url": "https://acme-check.example.com",
                "has_ecommerce": False,
            },
        },
        cookies=cookies,
    )
    assert create_res.status_code == 201

    with_site = client.get("/api/v1/analytics", cookies=cookies)
    assert with_site.status_code == 200
    data_with_site = with_site.json()["analytics"]
    assert data_with_site["metrics"]["digital_readiness"] == 80
    assert "Active digital presence and web channel" in data_with_site["strengths"]

    # Update DigitalPresence with blank/no website URL while keeping DigitalPresence row present
    update_res = client.put(
        "/api/v1/business",
        json={
            "digital_presence": {
                "website_url": None,
                "has_ecommerce": False,
            }
        },
        cookies=cookies,
    )
    assert update_res.status_code == 200

    without_site = client.get("/api/v1/analytics", cookies=cookies)
    assert without_site.status_code == 200
    data_without_site = without_site.json()["analytics"]
    assert data_without_site["metrics"]["digital_readiness"] == 45
    assert "Expand online presence with e-commerce & web portal" in data_without_site["opportunities"]


def test_analytics_v1_whitespace_website_url():
    db = SessionLocal()
    try:
        user = User(
            email=f"anv1_ws_{uuid.uuid4().hex[:10]}@example.com",
            password_hash="hash",
            full_name="Whitespace Website User",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        repo = BusinessRepository(db)
        biz = repo.create(
            owner_id=user.id,
            legal_name="Whitespace DP Co",
            industry="Apparel",
            established_year=2020,
            employee_count=10,
            annual_revenue=500000.0,
            revenue_currency="INR",
        )
        db.add(DigitalPresence(business_id=biz.id, website_url="   ", has_ecommerce=False))
        db.commit()

        fresh = repo.get_by_owner(user.id)
        assert fresh is not None
        res = AnalyticsV1Service(repo).calculate_overview(fresh)
        assert res.metrics.digital_readiness == 45
    finally:
        db.close()


if __name__ == "__main__":
    test_analytics_v1_unit()
    test_analytics_v1_api()
