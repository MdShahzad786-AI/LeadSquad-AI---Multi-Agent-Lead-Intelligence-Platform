"""
Unit tests for SCOUT Database Layer and Repositories.
Uses an in-memory SQLite database for isolated, fast, and repeatable testing.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.repositories import (
    BusinessRepository, VerificationRepository, AuditRepository,
    LeadRepository, EmailRepository, ApiUsageRepository
)


@pytest.fixture
def db_session():
    """Provides a fresh in-memory database session for each test."""
    test_engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_business_upsert_and_deduplication(db_session):
    # 1. Insert new business
    biz1 = BusinessRepository.upsert_business(db_session, {
        "place_id": "ChIJ_test_123",
        "name": "Al Barsha Bistro",
        "category": "Restaurant",
        "city": "Dubai",
        "country": "UAE",
        "phone": "+971 4 123 4567",
        "rating": 4.5,
        "review_count": 85
    })
    assert biz1.id is not None
    assert biz1.name == "Al Barsha Bistro"

    # 2. Upsert same business with updated rating and review count
    biz2 = BusinessRepository.upsert_business(db_session, {
        "place_id": "ChIJ_test_123",
        "name": "Al Barsha Bistro Updated",
        "city": "Dubai",
        "rating": 4.8,
        "review_count": 92
    })
    # Should update existing record, not create duplicate
    assert biz2.id == biz1.id
    assert biz2.rating == 4.8
    assert biz2.review_count == 92

    # 3. Test name + city deduplication when place_id is absent
    biz3 = BusinessRepository.upsert_business(db_session, {
        "name": "Downtown Dental Clinic",
        "city": "Dubai",
        "country": "UAE"
    })
    biz4 = BusinessRepository.upsert_business(db_session, {
        "name": "Downtown Dental Clinic",
        "city": "Dubai",
        "phone": "+971 4 999 8888"
    })
    assert biz3.id == biz4.id
    assert biz4.phone == "+971 4 999 8888"


def test_verification_repository(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Jumeirah Luxury Spa",
        "city": "Dubai"
    })
    verif = VerificationRepository.record_verification(db_session, biz.id, {
        "status": "NO_WEBSITE_FOUND",
        "verified_url": None,
        "evidence": {"search_queries": ["Jumeirah Luxury Spa Dubai"], "match_found": False}
    })
    assert verif.id is not None
    assert verif.status == "NO_WEBSITE_FOUND"
    assert verif.business_id == biz.id


def test_audit_repository(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Marina Motors",
        "city": "Dubai",
        "website_url": "https://marinamotors.example.com"
    })
    audit = AuditRepository.record_audit(db_session, biz.id, {
        "performance_score": 38.0,
        "seo_score": 62.0,
        "mobile_friendly": False,
        "has_ssl": True,
        "top_problems": [
            "Missing meta descriptions",
            "Images missing alt text",
            "Slow mobile loading (LCP > 4.5s)"
        ],
        "core_web_vitals": {"lcp": 4.6, "cls": 0.25}
    })
    assert audit.id is not None
    assert audit.performance_score == 38.0
    assert len(audit.top_problems) == 3


def test_lead_lifecycle_and_filtering(db_session):
    biz = BusinessRepository.upsert_business(db_session, {
        "name": "Palm Fitness Club",
        "city": "Dubai",
        "category": "Gym"
    })
    lead = LeadRepository.upsert_lead(db_session, biz.id, "Website Design", {
        "classification_category": "Category A: No Website",
        "lead_score": 88.0,
        "priority": "High Priority",
        "score_breakdown": {
            "service_relevance": 25,
            "technical_opportunity": 25,
            "profile_quality": 15,
            "activity_signals": 13,
            "contactability": 10
        },
        "qualification_reason": "High-rated local gym with 120 reviews but no official website."
    })
    assert lead.id is not None
    assert lead.lead_score == 88.0
    assert lead.priority == "High Priority"

    # Status update
    updated_lead = LeadRepository.update_status(db_session, lead.id, "Qualified")
    assert updated_lead.lead_status == "Qualified"

    # Filtering
    high_priority_leads = LeadRepository.list_leads(db_session, priority="High Priority", min_score=80)
    assert len(high_priority_leads) == 1
    assert high_priority_leads[0].business.name == "Palm Fitness Club"


def test_email_repository_and_api_logging(db_session):
    biz = BusinessRepository.upsert_business(db_session, {"name": "Dubai Auto Glass", "city": "Dubai"})
    lead = LeadRepository.upsert_lead(db_session, biz.id, "Website Development", {"lead_score": 75.0})

    draft = EmailRepository.save_draft(db_session, lead.id, biz.id, {
        "recipient_email": "info@dubaiautoglass.example.com",
        "subject": "Website opportunity for Dubai Auto Glass",
        "body_text": "Hi Team, we noticed you don't have a website..."
    })
    assert draft.id is not None
    assert draft.subject == "Website opportunity for Dubai Auto Glass"

    # API Logging
    ApiUsageRepository.log(db_session, "google_places", "/places/nearby", units=1)
    ApiUsageRepository.log(db_session, "google_places", "/places/textsearch", units=1)
    stats = ApiUsageRepository.get_stats(db_session)
    assert stats["google_places"] == 2
