"""
Unit tests for Google Places Client and Lead Discovery Agent.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from tools.google_places import GooglePlacesClient
from agents.discovery_agent import LeadDiscoveryAgent
from database.repositories import BusinessRepository, ApiUsageRepository


@pytest.fixture
def db_session():
    test_engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_google_places_sandbox_mode():
    client = GooglePlacesClient(api_key=None)
    assert not client.is_configured

    results = client.search_places("Restaurants in Dubai", location="Dubai, UAE", category="Restaurants", max_results=5)
    assert len(results) > 0
    assert results[0]["is_sandbox_data"] is True
    assert "name" in results[0]
    assert "city" in results[0]


def test_lead_discovery_agent_execution(db_session):
    agent = LeadDiscoveryAgent()
    result = agent.discover_leads(
        db=db_session,
        location="Dubai, UAE",
        agency_service="Website Design",
        categories=["Restaurants", "Dentists and Clinics"],
        limit_per_category=3,
        total_limit=5
    )

    assert result["status"] == "success"
    assert result["total_found"] > 0
    assert result["new_leads_added"] > 0

    # Verify businesses are in DB
    all_biz = BusinessRepository.list_all(db_session)
    assert len(all_biz) == result["total_found"]

    # Verify API usage logging
    stats = ApiUsageRepository.get_stats(db_session)
    assert stats.get("google_places", 0) > 0


def test_lead_discovery_filtering(db_session):
    agent = LeadDiscoveryAgent()
    # Filter with high min_rating (e.g. 4.8)
    result = agent.discover_leads(
        db=db_session,
        location="Dubai, UAE",
        agency_service="SEO Services",
        categories=["Dentists and Clinics"],
        limit_per_category=5,
        min_rating=4.8
    )
    for b in result["businesses"]:
        assert b.rating >= 4.8
