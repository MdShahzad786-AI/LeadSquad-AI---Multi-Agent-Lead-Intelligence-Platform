"""
SCOUT Database Models
Defines relational models for businesses, verifications, audits, leads, emails, campaigns, and logs.
"""
from datetime import datetime, timezone

def utc_now():
    return datetime.now(timezone.utc)
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from database.db import Base


class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    place_id = Column(String(255), index=True, nullable=True)
    name = Column(String(255), nullable=False, index=True)
    category = Column(String(100), index=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), index=True)
    state = Column(String(100), nullable=True)
    country = Column(String(100), index=True)
    postal_code = Column(String(30), nullable=True)
    phone = Column(String(50), nullable=True)
    website_url = Column(String(500), nullable=True)
    maps_url = Column(String(500), nullable=True)
    rating = Column(Float, nullable=True)
    review_count = Column(Integer, default=0)
    business_status = Column(String(50), default="OPERATIONAL")
    price_level = Column(Integer, nullable=True)
    discovery_source = Column(String(50), default="google_places")
    raw_discovery_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    verifications = relationship("WebsiteVerification", back_populates="business", cascade="all, delete-orphan")
    audits = relationship("WebsiteAudit", back_populates="business", cascade="all, delete-orphan")
    leads = relationship("Lead", back_populates="business", cascade="all, delete-orphan")
    reports = relationship("AuditReportRecord", back_populates="business", cascade="all, delete-orphan")
    profile_intelligence = relationship("BusinessProfileIntelligence", back_populates="business", uselist=False, cascade="all, delete-orphan")
    competitors = relationship("CompetitorComparison", back_populates="business", cascade="all, delete-orphan")


class WebsiteVerification(Base):
    __tablename__ = "website_verifications"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="WEBSITE_UNVERIFIED")  # NO_WEBSITE_FOUND, WEBSITE_AVAILABLE, WEBSITE_UNREACHABLE, WEBSITE_UNVERIFIED
    verified_url = Column(String(500), nullable=True)
    http_status_code = Column(Integer, nullable=True)
    final_redirect_url = Column(String(500), nullable=True)
    ssl_valid = Column(Boolean, default=False)
    response_time_ms = Column(Float, nullable=True)
    verification_source = Column(String(100), default="direct_probe")
    evidence = Column(JSON, nullable=True)
    verified_at = Column(DateTime, default=utc_now)

    business = relationship("Business", back_populates="verifications")


class WebsiteAudit(Base):
    __tablename__ = "website_audits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    website_status = Column(String(50), default="AVAILABLE")
    
    # Lighthouse / Performance Scores (0-100)
    performance_score = Column(Float, nullable=True)
    seo_score = Column(Float, nullable=True)
    accessibility_score = Column(Float, nullable=True)
    best_practices_score = Column(Float, nullable=True)

    # Technical Checks
    mobile_friendly = Column(Boolean, default=False)
    has_ssl = Column(Boolean, default=False)
    has_meta_title = Column(Boolean, default=False)
    meta_title = Column(Text, nullable=True)
    has_meta_description = Column(Boolean, default=False)
    meta_description = Column(Text, nullable=True)
    has_h1 = Column(Boolean, default=False)
    h1_content = Column(Text, nullable=True)
    has_viewport = Column(Boolean, default=False)
    has_schema_markup = Column(Boolean, default=False)
    has_sitemap = Column(Boolean, default=False)
    has_robots_txt = Column(Boolean, default=False)
    has_opengraph = Column(Boolean, default=False)
    images_count = Column(Integer, default=0)
    images_missing_alt = Column(Integer, default=0)
    
    # UX / Conversion Signals
    has_contact_form = Column(Boolean, default=False)
    has_phone_cta = Column(Boolean, default=False)
    has_booking_cta = Column(Boolean, default=False)
    has_social_links = Column(Boolean, default=False)

    # Core Web Vitals (LCP, CLS, FCP, INP)
    core_web_vitals = Column(JSON, nullable=True)
    
    # Top 5 Verified Problems
    top_problems = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    audit_evidence = Column(JSON, nullable=True)
    raw_data = Column(JSON, nullable=True)
    tested_device = Column(String(20), default="mobile")
    audited_at = Column(DateTime, default=utc_now)

    business = relationship("Business", back_populates="audits")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    agency_service = Column(String(100), nullable=False)
    classification_category = Column(String(100), default="Category A: No Website")
    
    # Scoring 0 - 100
    lead_score = Column(Float, default=0.0)
    priority = Column(String(50), default="Low Priority")  # High Priority, Medium Priority, Low Priority, Not Qualified
    score_breakdown = Column(JSON, nullable=True)  # breakdown of points
    
    # AI Qualification rationale
    qualification_reason = Column(Text, nullable=True)
    disqualification_reason = Column(Text, nullable=True)
    potential_services = Column(JSON, nullable=True)
    confidence_level = Column(Float, default=0.8)
    
    # CRM Lead Status
    lead_status = Column(String(50), default="New", index=True)
    # Statuses: New, Audited, Qualified, Draft Created, Approved, Contacted, Replied, Interested, Meeting Scheduled, Won, Lost, Not Interested, Unsubscribed

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    business = relationship("Business", back_populates="leads", lazy="joined")
    email_drafts = relationship("EmailDraft", back_populates="lead", cascade="all, delete-orphan")
    notes = relationship("CRMNote", back_populates="lead", cascade="all, delete-orphan")


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_email = Column(String(255), nullable=True)
    subject = Column(String(500), nullable=False)
    body_text = Column(Text, nullable=False)
    body_html = Column(Text, nullable=True)
    draft_status = Column(String(50), default="Draft")  # Draft, Approved, Sent, Failed, Rejected
    sent_at = Column(DateTime, nullable=True)
    gmail_message_id = Column(String(255), nullable=True)
    gmail_thread_id = Column(String(255), nullable=True)
    follow_up_suggested_date = Column(DateTime, nullable=True)
    follow_up_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    lead = relationship("Lead", back_populates="email_drafts")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    target_location = Column(String(255), nullable=False)
    agency_service = Column(String(100), nullable=False)
    categories = Column(JSON, nullable=True)
    search_radius_km = Column(Float, default=10.0)
    target_lead_count = Column(Integer, default=20)
    leads_discovered = Column(Integer, default=0)
    leads_qualified = Column(Integer, default=0)
    status = Column(String(50), default="Completed")
    created_at = Column(DateTime, default=utc_now)


class AuditReportRecord(Base):
    __tablename__ = "audit_report_records"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=True)
    report_type = Column(String(50), default="website_audit")  # website_audit, no_website_opportunity
    pdf_path = Column(String(500), nullable=True)
    html_path = Column(String(500), nullable=True)
    generated_at = Column(DateTime, default=utc_now)

    business = relationship("Business", back_populates="reports")


class CRMNote(Base):
    __tablename__ = "crm_notes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    note_text = Column(Text, nullable=False)
    author = Column(String(100), default="Agent")
    created_at = Column(DateTime, default=utc_now)

    lead = relationship("Lead", back_populates="notes")


class ApiUsageLog(Base):
    __tablename__ = "api_usage_logs"

    id = Column(Integer, primary_key=True, index=True)
    api_name = Column(String(50), nullable=False)  # google_places, pagespeed, openai, gmail
    endpoint = Column(String(255), nullable=True)
    units_consumed = Column(Integer, default=1)
    status_code = Column(Integer, default=200)
    timestamp = Column(DateTime, default=utc_now)


class BusinessProfileIntelligence(Base):
    __tablename__ = "business_profile_intelligence"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    completeness_score = Column(Float, default=0.0)  # 0 to 100%
    has_phone = Column(Boolean, default=False)
    has_website = Column(Boolean, default=False)
    has_address = Column(Boolean, default=False)
    has_hours = Column(Boolean, default=False)
    has_description = Column(Boolean, default=False)
    rating = Column(Float, nullable=True)
    review_count = Column(Integer, default=0)
    review_activity_tier = Column(String(50), default="Emerging")
    rating_sentiment = Column(String(50), default="Good")
    identified_opportunities = Column(JSON, nullable=True)
    observations = Column(JSON, nullable=True)
    analyzed_at = Column(DateTime, default=utc_now)

    business = relationship("Business", back_populates="profile_intelligence")


class CompetitorComparison(Base):
    __tablename__ = "competitor_comparisons"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    competitor_name = Column(String(255), nullable=False)
    competitor_place_id = Column(String(255), nullable=True)
    competitor_website = Column(String(500), nullable=True)
    competitor_rating = Column(Float, nullable=True)
    competitor_review_count = Column(Integer, default=0)
    comparison_metrics = Column(JSON, nullable=True)
    gap_opportunities = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    business = relationship("Business", back_populates="competitors")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    agency_name = Column(String(255), nullable=True)
    google_places_api_key = Column(String(255), nullable=True)
    openai_api_key = Column(String(255), nullable=True)
    google_pagespeed_api_key = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
