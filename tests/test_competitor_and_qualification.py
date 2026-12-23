"""
Unit tests for AI Lead Qualification Agent.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.repositories import BusinessRepository, VerificationRepository, AuditRepository
from agents.qualification_agent import AIQualificationAgent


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


def test_ai_qualification_no_website(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Downtown Orthodontics",
        "category": "Dentist",
        "city": "Dubai",
        "rating": 4.8,
        "review_count": 82,
        "website_url": None
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {"status": "NO_WEBSITE_FOUND"})

    agent = AIQualificationAgent()
    res = agent.qualify_lead(
        db=db_session,
        business=biz,
        agency_service="Website Design & Development",
        verification=verif
    )

    assert res["is_qualified"] is True
    assert res["confidence_level"] >= 0.90
    assert len(res["potential_services"]) > 0
    assert "Website Design" in res["qualification_reason"]
    assert len(res["evidence_references"]) >= 2


def test_ai_qualification_existing_website_seo(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Marina Legal Associates",
        "category": "Law Firm",
        "city": "Dubai",
        "rating": 4.3,
        "review_count": 28,
        "website_url": "https://marinalegal.example.com"
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {
        "status": "WEBSITE_AVAILABLE",
        "verified_url": "https://marinalegal.example.com"
    })
    audit = AuditRepository.record_audit(db_session, biz.id, {
        "performance_score": 45.0,
        "seo_score": 50.0,
        "top_problems": [
            "Missing search engine meta description.",
            "Missing Schema.org local business structured data.",
            "Slow mobile page load."
        ]
    })

    agent = AIQualificationAgent()
    res = agent.qualify_lead(
        db=db_session,
        business=biz,
        agency_service="Technical SEO Services",
        verification=verif,
        audit=audit
    )

    assert res["is_qualified"] is True
    assert "Technical SEO" in " ".join(res["potential_services"]) or "SEO" in res["qualification_reason"]
    assert len(res["evidence_references"]) > 0
