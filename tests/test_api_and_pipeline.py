"""
Integration tests for SCOUT Pipeline and FastAPI REST API.
"""
import pytest
from fastapi.testclient import TestClient
from api.main import app
from database.db import Base, get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from workflows.pipeline import ScoutPipeline


@pytest.fixture
def client_and_db():
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, TestingSessionLocal
    app.dependency_overrides.clear()


def test_health_endpoint(client_and_db):
    client, _ = client_and_db
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "online"
    assert data["app_name"] == "SCOUT"


def test_pipeline_end_to_end(client_and_db):
    _, TestingSessionLocal = client_and_db
    session = TestingSessionLocal()
    pipeline = ScoutPipeline()

    result = pipeline.run_pipeline(
        db=session,
        location="Dubai, UAE",
        agency_service="Website Design & Development",
        categories=["Dentists and Clinics"],
        total_limit=4
    )

    assert result["status"] == "success"
    assert result["total_discovered"] > 0
    assert len(result["leads"]) > 0
    # Check that lead has score and priority
    first_lead = result["leads"][0]
    assert first_lead.lead_score > 0
    assert first_lead.priority in ("High Priority", "Medium Priority", "Low Priority")
    session.close()


def test_api_discover_and_crm_flow(client_and_db):
    client, _ = client_and_db

    # 1. Trigger Discovery
    resp = client.post("/api/leads/discover", json={
        "location": "Dubai, UAE",
        "agency_service": "SEO Services",
        "categories": ["Restaurants"],
        "total_limit": 3
    })
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"

    # 2. List Leads
    leads_resp = client.get("/api/leads")
    assert leads_resp.status_code == 200
    leads_data = leads_resp.json()
    assert leads_data["total"] > 0
    lead_id = leads_data["leads"][0]["lead_id"]

    # 3. Update status
    update_resp = client.patch(f"/api/leads/{lead_id}/status", json={"new_status": "Contacted"})
    assert update_resp.status_code == 200
    assert update_resp.json()["new_status"] == "Contacted"


def test_api_chat_endpoint(client_and_db):
    client, _ = client_and_db
    chat_resp = client.post("/api/chat", json={
        "message": "How does the lead scoring model work?"
    })
    assert chat_resp.status_code == 200
    data = chat_resp.json()
    assert "response" in data
    assert "0–100 Scale" in data["response"]
    assert data["requires_confirmation"] is False


def test_pipeline_website_status_filters(client_and_db):
    _, TestingSessionLocal = client_and_db
    session = TestingSessionLocal()
    pipeline = ScoutPipeline()

    # Test 1: No Website filter
    res_no_web = pipeline.run_pipeline(
        db=session,
        location="Dubai, UAE",
        agency_service="Website Design & Development",
        categories=["Dentists and Clinics"],
        total_limit=2,
        website_status_filter="No Website"
    )
    assert res_no_web["status"] == "success"
    assert len(res_no_web["leads"]) > 0
    for lead in res_no_web["leads"]:
        assert lead.business.website_url is None or "Without Websites" in (lead.classification_category or "")

    # Test 2: Website with Technical Issues filter
    res_issues = pipeline.run_pipeline(
        db=session,
        location="Dubai, UAE",
        agency_service="SEO Services",
        categories=["Restaurants"],
        total_limit=2,
        website_status_filter="Website with Technical Issues"
    )
    assert res_issues["status"] == "success"
    for lead in res_issues["leads"]:
        assert lead.business.website_url is not None

    session.close()


def test_lead_approval_gate_and_rejection(client_and_db):
    client, TestingSessionLocal = client_and_db
    session = TestingSessionLocal()
    pipeline = ScoutPipeline()

    # 1. Run pipeline without auto_draft (default)
    result = pipeline.run_pipeline(
        db=session,
        location="Dubai, UAE",
        agency_service="Website Design & Development",
        categories=["Dentists and Clinics"],
        total_limit=2,
        auto_draft=False
    )
    assert result["status"] == "success"
    lead = result["leads"][0]

    # Verify NO email draft exists prior to human approval
    from database.repositories import EmailRepository
    draft_before = EmailRepository.get_by_lead_id(session, lead.id)
    assert draft_before is None
    session.close()

    # 2. Approve lead via API -> Email draft is generated
    app_resp = client.post(f"/api/leads/{lead.id}/approve")
    assert app_resp.status_code == 200
    data = app_resp.json()
    assert data["status"] == "success"
    assert data["lead_status"] == "Draft Created"
    assert "draft_id" in data

    # 3. Reject lead via API -> Status updated to Lost
    rej_resp = client.post(f"/api/leads/{lead.id}/reject")
    assert rej_resp.status_code == 200
    assert rej_resp.json()["new_status"] == "Lost"
