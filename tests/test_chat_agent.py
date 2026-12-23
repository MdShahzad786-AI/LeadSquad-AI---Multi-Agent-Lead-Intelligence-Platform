"""
Unit and Integration Tests for SCOUT AI Natural Language Chat Assistant Agent
Tests command parsing, action safety gates (human confirmation), database queries,
report generation, and CSV exports.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.models import Base, Business, Lead, WebsiteAudit, EmailDraft
from database.repositories import BusinessRepository, LeadRepository, EmailRepository, AuditRepository
from agents.chat_agent import ChatAssistantAgent


@pytest.fixture
def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    # Seed sample businesses and leads
    b1 = BusinessRepository.upsert_business(db, {
        "place_id": "chat_test_01",
        "name": "Dr Smile Dental",
        "category": "dentists",
        "city": "Dubai",
        "phone": "+9714000111",
        "website_url": None,
        "rating": 4.8,
        "review_count": 45
    })

    b2 = BusinessRepository.upsert_business(db, {
        "place_id": "chat_test_02",
        "name": "Gourmet Bistro",
        "category": "restaurants",
        "city": "New York",
        "phone": "+1212000222",
        "website_url": "https://gourmetbistro.com",
        "rating": 4.2,
        "review_count": 120
    })

    l1 = LeadRepository.upsert_lead(db, b1.id, "Web Design", {
        "classification_category": "Category A: Businesses Without Websites",
        "lead_score": 88.5,
        "priority": "High Priority",
        "lead_status": "New"
    })

    l2 = LeadRepository.upsert_lead(db, b2.id, "SEO Services", {
        "classification_category": "Category B: Poor Technical SEO",
        "lead_score": 62.0,
        "priority": "Medium Priority",
        "lead_status": "New"
    })

    EmailRepository.save_draft(db, l1.id, b1.id, {
        "recipient_email": "drsmile@example.com",
        "subject": "Web Design for Dr Smile Dental",
        "body_text": "Hello Dr Smile team, we noticed your clinic has no website...",
        "draft_status": "Draft"
    })

    db.commit()
    yield db
    db.close()


def test_chat_agent_general_qa(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "How does the lead scoring work?")
    assert resp["action_type"] == "info"
    assert "0–100 Scale" in resp["response"]
    assert resp["requires_confirmation"] is False


def test_chat_agent_query_leads_by_score(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "Show me leads with score > 70")
    assert resp["action_type"] == "query_result"
    assert "Dr Smile Dental" in resp["response"]
    assert "88.5" in resp["response"]


def test_chat_agent_query_leads_no_match(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "Show me leads with score > 95")
    assert resp["action_type"] == "query_result"
    assert "No leads matched" in resp["response"]


def test_chat_agent_status_summary(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "What is the system status and overview?")
    assert resp["action_type"] == "status_summary"
    assert "Total Businesses Discovered" in resp["response"]
    assert "Total Qualified Leads in CRM" in resp["response"]


def test_chat_agent_export_csv(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "Export all leads to CSV")
    assert resp["action_type"] == "csv_exported"
    assert "CSV Export Ready" in resp["response"]
    assert "path" in resp["action_data"]


def test_chat_agent_report_generation(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "Generate report for lead #1")
    assert resp["action_type"] == "info"
    assert "disabled" in resp["response"]


def test_chat_agent_send_email_confirmation_gate(test_db):
    agent = ChatAssistantAgent()
    
    # Step 1: User says to send email -> triggers confirmation gate
    step1 = agent.handle_message(test_db, "Send email to lead #1")
    assert step1["requires_confirmation"] is True
    assert step1["action_type"] == "confirm_needed"
    assert step1["pending_action"] is not None
    assert step1["pending_action"]["lead_id"] == 1
    assert "Confirmation" in step1["response"]

    # Step 2A: User cancels
    cancelled = agent.handle_message(test_db, "Cancel please", pending_action=step1["pending_action"])
    assert cancelled["action_type"] == "cancelled"
    assert "Action Cancelled" in cancelled["response"]
    assert cancelled["pending_action"] is None

    # Step 2B: User confirms
    step1_again = agent.handle_message(test_db, "Send email to lead #1")
    confirmed = agent.handle_message(test_db, "Yes confirm send", pending_action=step1_again["pending_action"])
    assert confirmed["action_type"] == "email_sent"
    assert "Email Outreach Executed Successfully" in confirmed["response"]
    assert confirmed["pending_action"] is None

    # Verify lead status was updated in DB
    lead = LeadRepository.get_lead_by_id(test_db, 1)
    assert lead.lead_status == "Contacted"


def test_chat_agent_discovery_execution(test_db):
    agent = ChatAssistantAgent()
    resp = agent.handle_message(test_db, "Find 5 dentists in Dubai without a website")
    assert resp["action_type"] == "discovery_completed"
    assert "Autonomous Discovery Completed" in resp["response"]
    assert "Dentists" in resp["response"]
