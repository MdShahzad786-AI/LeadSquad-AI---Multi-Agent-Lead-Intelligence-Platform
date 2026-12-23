"""
Unit tests for Website Audit Agent, Lead Scoring Agent, and Personalized Email Agent.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.repositories import BusinessRepository, VerificationRepository, AuditRepository
from agents.scoring_agent import LeadScoringAgent
from agents.email_agent import PersonalizedEmailAgent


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


def test_scoring_no_website_business(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Dubai Marina Yacht Rentals",
        "city": "Dubai",
        "category": "Boat Rental",
        "rating": 4.8,
        "review_count": 95,
        "phone": "+971 4 888 7766",
        "website_url": None
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {
        "status": "NO_WEBSITE_FOUND",
        "evidence": {"source": "profile"}
    })

    scoring_agent = LeadScoringAgent()
    lead = scoring_agent.score_lead(
        db=db_session,
        business=biz,
        agency_service="Website Design & Development",
        verification=verif
    )

    assert lead.lead_score >= 80.0
    assert lead.priority == "High Priority"
    assert lead.classification_category == "Category A: Businesses Without Websites"
    assert "service_relevance" in lead.score_breakdown
    assert lead.score_breakdown["service_relevance"]["points"] == 25.0


def test_scoring_existing_website_with_issues(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Al Quoz Car Care",
        "city": "Dubai",
        "rating": 4.2,
        "review_count": 35,
        "phone": "+971 4 222 3344",
        "website_url": "https://example.com/autocare"
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {
        "status": "WEBSITE_AVAILABLE",
        "verified_url": "https://example.com/autocare"
    })
    audit = AuditRepository.record_audit(db_session, biz.id, {
        "performance_score": 42.0,
        "seo_score": 55.0,
        "top_problems": [
            "Missing meta descriptions",
            "Images missing alt attributes",
            "Slow mobile page load"
        ]
    })

    scoring_agent = LeadScoringAgent()
    lead = scoring_agent.score_lead(
        db=db_session,
        business=biz,
        agency_service="SEO Services",
        verification=verif,
        audit=audit
    )

    assert lead.lead_score >= 60.0
    assert lead.priority in ("Medium Priority", "High Priority")
    assert lead.classification_category == "Category B: Businesses Without Websites".replace("Without", "With Existing")


def test_personalized_email_draft_no_website(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Al Safa Dental Studio",
        "city": "Dubai",
        "category": "Dental Clinic",
        "rating": 4.9,
        "review_count": 68,
        "website_url": None
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {"status": "NO_WEBSITE_FOUND"})
    scoring_agent = LeadScoringAgent()
    lead = scoring_agent.score_lead(db_session, biz, "Website Design", verification=verif)

    email_agent = PersonalizedEmailAgent()
    draft = email_agent.generate_draft(db_session, lead)

    assert draft.id is not None
    assert "Al Safa Dental Studio" in draft.subject
    assert "official website" in draft.body_text
    assert "Apex Digital Growth" in draft.body_text
    assert draft.draft_status == "Draft"
