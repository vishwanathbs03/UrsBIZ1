"""Test suite for Insights API backend — Sprint 16."""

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
from app.repositories.business_repository import BusinessRepository
from app.services.insights_service import InsightsService
from app.utils.database import Base, SessionLocal, engine

Base.metadata.create_all(bind=engine)


def test_insights_api():
    client = TestClient(app)
    ts = int(time.time())
    email = f"insights_test_{ts}@example.com"

    # 1. Unauthenticated -> 401
    assert client.get("/api/v1/insights").status_code == 401

    # 2. Register & Login
    client.post(
        "/api/v1/auth/register",
        json={"full_name": "Insights User", "email": email, "password": "Password123!"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    cookies = login.cookies

    # 3. Missing profile -> 404
    assert client.get("/api/v1/insights", cookies=cookies).status_code == 404

    # 4. Create business profile -> 200 OK
    client.post(
        "/api/v1/business",
        json={
            "basic": {
                "legal_name": "Apex Quantum Tech",
                "industry": "Robotics",
                "established_year": 2019,
                "employee_count": 14,
                "annual_revenue": 650000.0,
                "revenue_currency": "USD",
            }
        },
        cookies=cookies,
    )

    get_res = client.get("/api/v1/insights", cookies=cookies)
    assert get_res.status_code == 200
    body = get_res.json()
    assert "generated_at" in body
    assert "insights" in body
    insights = body["insights"]
    assert len(insights["key_findings"]) >= 1
    assert len(insights["positive_observations"]) >= 1
    assert len(insights["improvement_suggestions"]) >= 1
    assert "industry_comparison" in insights
    assert insights["industry_comparison"]["industry_name"] == "Robotics"

    print("[PASS] Insights API test suite passed cleanly!")


def test_insights_with_digital_presence():
    """Verify /api/v1/insights handles DigitalPresence with and without website_url."""
    client = TestClient(app)
    suffix = uuid.uuid4().hex[:10]
    email = f"insights_dp_{suffix}@example.com"

    client.post(
        "/api/v1/auth/register",
        json={"full_name": "DP Insights User", "email": email, "password": "Password123!"},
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
                "legal_name": "Acme Insights Digital",
                "industry": "Textiles",
                "established_year": 2018,
                "employee_count": 12,
                "annual_revenue": 18000000.0,
                "revenue_currency": "INR",
            },
            "digital_presence": {
                "website_url": "https://acme-insights.example.com",
                "has_ecommerce": False,
            },
        },
        cookies=cookies,
    )
    assert create_res.status_code == 201

    with_site = client.get("/api/v1/insights", cookies=cookies)
    assert with_site.status_code == 200
    ins_with_site = with_site.json()["insights"]
    assert "Active digital presence with registered domain." in ins_with_site["positive_observations"]
    assert "Missing digital web channel limits inbound customer acquisition." not in ins_with_site["risks"]
    assert "Launch dedicated web portal and e-commerce channel" not in ins_with_site["opportunities"]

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

    without_site = client.get("/api/v1/insights", cookies=cookies)
    assert without_site.status_code == 200
    ins_without_site = without_site.json()["insights"]
    assert "Active digital presence with registered domain." not in ins_without_site["positive_observations"]
    assert "Missing digital web channel limits inbound customer acquisition." in ins_without_site["risks"]
    assert "Launch dedicated web portal and e-commerce channel" in ins_without_site["opportunities"]


def test_insights_whitespace_website_url():
    db = SessionLocal()
    try:
        user = User(
            email=f"insights_ws_{uuid.uuid4().hex[:10]}@example.com",
            password_hash="hash",
            full_name="Whitespace Insights User",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        repo = BusinessRepository(db)
        biz = repo.create(
            owner_id=user.id,
            legal_name="Whitespace Insights Co",
            industry="Apparel",
            established_year=2020,
            employee_count=10,
            annual_revenue=500000.0,
            revenue_currency="INR",
        )
        db.add(DigitalPresence(business_id=biz.id, website_url="   ", has_ecommerce=False))
        db.commit()

        res = InsightsService(repo).compute(user.id)
        assert "Missing digital web channel limits inbound customer acquisition." in res.insights.risks
    finally:
        db.close()


if __name__ == "__main__":
    test_insights_api()
