"""
Unit tests for Website Verification Agent and Business Classification Agent.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.repositories import BusinessRepository
from agents.website_verification_agent import WebsiteVerificationAgent
from agents.classification_agent import BusinessClassificationAgent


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


def test_verification_no_website(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Al Barsha Barber",
        "city": "Dubai",
        "website_url": None
    })

    agent = WebsiteVerificationAgent()
    verif = agent.verify_business_website(db_session, biz)
    assert verif.status == "NO_WEBSITE_FOUND"
    assert verif.evidence["google_places_has_website"] is False


def test_classification_category_a(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Downtown Bakery",
        "city": "Dubai",
        "website_url": None
    })
    verif_agent = WebsiteVerificationAgent()
    verif = verif_agent.verify_business_website(db_session, biz)

    class_agent = BusinessClassificationAgent()
    res = class_agent.classify_business(biz, verif)

    assert res["classification_category"] == BusinessClassificationAgent.CATEGORY_A
    assert len(res["suggested_services"]) > 0
    assert "Website Design & Development" in res["suggested_services"]


def test_classification_category_b(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Global Logistics LLC",
        "city": "Dubai",
        "website_url": "https://example.com"
    })
    class_agent = BusinessClassificationAgent()
    res = class_agent.classify_business(biz)

    assert res["classification_category"] == BusinessClassificationAgent.CATEGORY_B
    assert "Core Web Vitals & Speed Optimization" in res["suggested_services"]
