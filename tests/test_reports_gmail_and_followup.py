"""
Unit tests for Gmail Outreach Tool and Follow-up Agent.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.models import Business, Lead, EmailDraft
from database.repositories import BusinessRepository, LeadRepository, EmailRepository
from tools.gmail import GmailClient
from agents.followup_agent import FollowUpAgent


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


def test_gmail_tool_and_suppression():
    client = GmailClient()
    client.add_to_suppression_list("optout@example.com")
    client.add_to_suppression_list("@blockedcompany.com")

    assert client.is_suppressed("optout@example.com") is True
    assert client.is_suppressed("OPTOUT@EXAMPLE.COM") is True
    assert client.is_suppressed("ceo@blockedcompany.com") is True
    assert client.is_suppressed("hello@legitprospect.com") is False

    # Blocked email should not draft
    res_blocked = client.create_gmail_draft("optout@example.com", "Subject", "Body")
    assert res_blocked["success"] is False
    assert res_blocked["error"] == "RECIPIENT_SUPPRESSED"

    # Permitted draft creation
    res_ok = client.create_gmail_draft("hello@legitprospect.com", "Website Proposal", "Hi Team...")
    assert res_ok["success"] is True
    assert "draft_id" in res_ok


def test_followup_agent_lifecycle(db_session):
    biz = BusinessRepository.upsert_business(db_session, {"name": "Marina Fitness Hub", "city": "Dubai"})
    lead = LeadRepository.upsert_lead(db_session, biz.id, "Website Development", {"lead_score": 85.0})
    draft = EmailRepository.save_draft(db_session, lead.id, biz.id, {
        "subject": "Initial Website Inquiry",
        "body_text": "Hi Team, we noticed..."
    })

    followup_agent = FollowUpAgent()
    assert followup_agent.should_follow_up(lead) is True

    # Generate Follow-up 1
    f1 = followup_agent.generate_followup_message(db_session, lead)
    assert f1 is not None
    assert f1.follow_up_count == 1
    assert "follow-up" in f1.subject.lower()

    # Generate Follow-up 2 (final)
    f2 = followup_agent.generate_followup_message(db_session, lead)
    assert f2.follow_up_count == 2
    assert "closing the loop" in f2.subject.lower()

    # After 2 follow-ups, should cease
    assert followup_agent.should_follow_up(lead) is False
    assert followup_agent.generate_followup_message(db_session, lead) is None

    # Terminal Status stop test
    LeadRepository.update_status(db_session, lead.id, "Replied")
    assert followup_agent.should_follow_up(lead) is False
