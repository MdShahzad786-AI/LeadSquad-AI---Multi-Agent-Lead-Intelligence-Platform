"""
SCOUT FastAPI Backend Application
Provides RESTful endpoints for autonomous lead discovery, audits, lead CRM, and statistics.
"""
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc
from config.settings import settings
from database.db import get_db, init_db, seed_demo_data_if_empty
from database.models import (
    Business, Lead, WebsiteVerification, WebsiteAudit, EmailDraft, Campaign, CRMNote, User
)
from api.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user_optional, get_current_user_required
)
from database.repositories import (
    LeadRepository, BusinessRepository, AuditRepository,
    EmailRepository, ApiUsageRepository, CampaignRepository, CRMNoteRepository
)
from workflows.pipeline import ScoutPipeline
from agents.email_agent import PersonalizedEmailAgent
from agents.followup_agent import FollowUpAgent
from agents.website_audit_agent import WebsiteAuditAgent

# Initialize DB and seed Demo Mode sample records if fresh database
init_db()
seed_demo_data_if_empty()

app = FastAPI(
    title="SCOUT AI Lead Generation Platform",
    description="Autonomous lead discovery, website technical audits, lead scoring, and CRM pipeline API.",
    version="1.0.0"
)

# Enable CORS for modern web frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DiscoveryRequest(BaseModel):
    location: str = Field(..., json_schema_extra={"example": "Dubai, UAE"})
    agency_service: str = Field(..., json_schema_extra={"example": "Website Design & Development"})
    categories: Optional[List[str]] = Field(default=None, json_schema_extra={"example": ["Restaurants", "Dentists and Clinics"]})
    total_limit: int = Field(default=10, ge=1, le=50)
    min_rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    min_reviews: Optional[int] = Field(default=None, ge=0)
    website_status_filter: Optional[str] = Field(default=None, json_schema_extra={"example": "No Website"})
    search_radius_km: Optional[float] = Field(default=None, ge=1.0, le=100.0)
    mode: Optional[str] = Field(default="auto")  # "auto" | "demo" | "live"


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    agency_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class UserKeysRequest(BaseModel):
    agency_name: Optional[str] = None
    google_places_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    google_pagespeed_api_key: Optional[str] = None


class StatusUpdateRequest(BaseModel):
    new_status: str = Field(..., json_schema_extra={"example": "Qualified"})


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "online",
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": "connected"
    }


def _serialize_lead(l: Lead, include_details: bool = False, db: Optional[Session] = None) -> Dict[str, Any]:
    b = l.business
    audit = AuditRepository.get_by_business_id(db, b.id) if (db and b) else None
    verif = (
        db.query(WebsiteVerification)
        .filter(WebsiteVerification.business_id == b.id)
        .order_by(desc(WebsiteVerification.verified_at))
        .first()
        if (db and b) else None
    )
    has_website = bool(b and b.website_url)
    cat_str = l.classification_category or ""
    if not has_website or "Without Websites" in cat_str or "Category A" in cat_str:
        website_status = "No Website Found"
    elif verif and verif.status == "WEBSITE_UNREACHABLE":
        website_status = "Website Needs Improvement"
    elif audit and (
        (audit.top_problems and len(audit.top_problems) > 0)
        or (audit.performance_score is not None and audit.performance_score < 75)
        or (audit.seo_score is not None and audit.seo_score < 75)
        or (audit.has_ssl is False)
        or (audit.has_viewport is False)
    ):
        website_status = "Website Needs Improvement"
    elif has_website and (audit or (verif and verif.status == "WEBSITE_AVAILABLE")):
        website_status = "Existing Website"
    elif has_website:
        website_status = "Existing Website"
    else:
        website_status = "Website Status Unknown"

    base: Dict[str, Any] = {
        "lead_id": l.id,
        "business_id": b.id if b else None,
        "business_name": b.name if b else "Unknown",
        "category": b.category if b else "",
        "city": b.city if b else "",
        "country": b.country if b else "",
        "address": b.address if b else None,
        "phone": b.phone if b else None,
        "website_url": b.website_url if b else None,
        "maps_url": b.maps_url if b else None,
        "rating": b.rating if b else None,
        "review_count": b.review_count if b else 0,
        "discovery_source": b.discovery_source if b else None,
        "lead_score": l.lead_score,
        "priority": l.priority,
        "score_breakdown": l.score_breakdown,
        "classification_category": l.classification_category,
        "website_status": website_status,
        "agency_service": l.agency_service,
        "lead_status": l.lead_status,
        "qualification_reason": l.qualification_reason,
        "potential_services": l.potential_services or [],
        "confidence_level": l.confidence_level,
        "has_audit": audit is not None,
        "has_draft": bool(l.email_drafts),
        "created_at": l.created_at.isoformat() if l.created_at else None,
        "updated_at": l.updated_at.isoformat() if l.updated_at else None,
    }
    if include_details and db:
        base["verification"] = {
            "status": verif.status,
            "verified_url": verif.verified_url,
            "http_status_code": verif.http_status_code,
            "ssl_valid": verif.ssl_valid,
            "response_time_ms": verif.response_time_ms,
            "verification_source": verif.verification_source,
            "evidence": verif.evidence,
            "verified_at": verif.verified_at.isoformat() if verif.verified_at else None,
        } if verif else None
        base["audit"] = _serialize_audit(audit, b) if audit else None
        base["drafts"] = [_serialize_draft(d, b, l) for d in l.email_drafts]
        base["notes"] = [
            {
                "id": n.id,
                "note_text": n.note_text,
                "author": n.author,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in CRMNoteRepository.get_notes_for_lead(db, l.id)
        ]
    return base


def _serialize_audit(a: WebsiteAudit, b: Optional[Business]) -> Dict[str, Any]:
    return {
        "id": a.id,
        "business_id": a.business_id,
        "business_name": b.name if b else "Unknown",
        "category": b.category if b else "",
        "city": b.city if b else "",
        "website_url": b.website_url if b else None,
        "website_status": a.website_status,
        "performance_score": a.performance_score,
        "seo_score": a.seo_score,
        "accessibility_score": a.accessibility_score,
        "best_practices_score": a.best_practices_score,
        "mobile_friendly": a.mobile_friendly,
        "has_ssl": a.has_ssl,
        "has_meta_title": a.has_meta_title,
        "meta_title": a.meta_title,
        "has_meta_description": a.has_meta_description,
        "meta_description": a.meta_description,
        "has_h1": a.has_h1,
        "has_viewport": a.has_viewport,
        "has_schema_markup": a.has_schema_markup,
        "has_sitemap": a.has_sitemap,
        "has_robots_txt": a.has_robots_txt,
        "has_opengraph": a.has_opengraph,
        "images_count": a.images_count,
        "images_missing_alt": a.images_missing_alt,
        "has_contact_form": a.has_contact_form,
        "has_phone_cta": a.has_phone_cta,
        "has_booking_cta": a.has_booking_cta,
        "has_social_links": a.has_social_links,
        "core_web_vitals": a.core_web_vitals,
        "top_problems": a.top_problems or [],
        "recommendations": a.recommendations or [],
        "tested_device": a.tested_device,
        "audited_at": a.audited_at.isoformat() if a.audited_at else None,
    }


def _serialize_draft(d: EmailDraft, b: Optional[Business], l: Optional[Lead]) -> Dict[str, Any]:
    return {
        "id": d.id,
        "lead_id": d.lead_id,
        "business_id": d.business_id,
        "business_name": b.name if b else "Unknown",
        "category": b.category if b else "",
        "city": b.city if b else "",
        "agency_service": l.agency_service if l else "",
        "lead_status": l.lead_status if l else "",
        "classification_category": l.classification_category if l else "",
        "recipient_email": d.recipient_email,
        "subject": d.subject,
        "body_text": d.body_text,
        "draft_status": d.draft_status,
        "sent_at": d.sent_at.isoformat() if d.sent_at else None,
        "gmail_message_id": d.gmail_message_id,
        "follow_up_count": d.follow_up_count or 0,
        "follow_up_suggested_date": d.follow_up_suggested_date.isoformat() if d.follow_up_suggested_date else None,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
    }


class DraftUpdateRequest(BaseModel):
    recipient_email: Optional[str] = None
    subject: Optional[str] = None
    body_text: Optional[str] = None
    draft_status: Optional[str] = None


@app.post("/api/auth/register", tags=["Auth"])
def register_user(req: RegisterRequest, db: Session = Depends(get_db)):
    email_norm = req.email.strip().lower()
    if "@" not in email_norm:
        raise HTTPException(status_code=400, detail="Please provide a valid email address.")
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        full_name=req.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(req.password),
        agency_name=(req.agency_name or "").strip() or settings.AGENCY_NAME,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "agency_name": user.agency_name,
            "has_places_key": bool(user.google_places_api_key),
            "has_openai_key": bool(user.openai_api_key),
            "has_pagespeed_key": bool(user.google_pagespeed_api_key),
        },
    }


@app.post("/api/auth/login", tags=["Auth"])
def login_user(req: LoginRequest, db: Session = Depends(get_db)):
    email_norm = req.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(user.id, user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "agency_name": user.agency_name,
            "has_places_key": bool(user.google_places_api_key),
            "has_openai_key": bool(user.openai_api_key),
            "has_pagespeed_key": bool(user.google_pagespeed_api_key),
        },
    }


@app.get("/api/auth/me", tags=["Auth"])
def get_me(user: User = Depends(get_current_user_required)):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "agency_name": user.agency_name,
        "has_places_key": bool(user.google_places_api_key),
        "has_openai_key": bool(user.openai_api_key),
        "has_pagespeed_key": bool(user.google_pagespeed_api_key),
    }


@app.put("/api/settings/keys", tags=["System"])
def save_user_keys(
    req: UserKeysRequest,
    user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
):
    if req.agency_name is not None:
        user.agency_name = req.agency_name.strip() or user.agency_name
    if req.google_places_api_key is not None:
        user.google_places_api_key = req.google_places_api_key.strip() or None
    if req.openai_api_key is not None:
        user.openai_api_key = req.openai_api_key.strip() or None
    if req.google_pagespeed_api_key is not None:
        user.google_pagespeed_api_key = req.google_pagespeed_api_key.strip() or None
    db.commit()
    return {
        "status": "success",
        "message": "Workspace API configuration updated.",
        "has_places_key": bool(user.google_places_api_key),
        "has_openai_key": bool(user.openai_api_key),
        "has_pagespeed_key": bool(user.google_pagespeed_api_key),
        "agency_name": user.agency_name,
    }


@app.post("/api/leads/discover", tags=["Leads"])
def trigger_discovery(
    req: DiscoveryRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_places_key = current_user.google_places_api_key if current_user else None
    env_places_key = settings.GOOGLE_PLACES_API_KEY if (settings.GOOGLE_PLACES_API_KEY and not settings.GOOGLE_PLACES_API_KEY.startswith("your_")) else None
    effective_places_key = None if req.mode == "demo" else (user_places_key or env_places_key)
    use_free_search = (req.mode == "demo") or (effective_places_key is None)

    owner_id = current_user.id if current_user else None
    pipeline = ScoutPipeline()
    result = pipeline.run_pipeline(
        db=db,
        location=req.location,
        agency_service=req.agency_service,
        categories=req.categories,
        total_limit=req.total_limit,
        min_rating=req.min_rating,
        min_reviews=req.min_reviews,
        website_status_filter=req.website_status_filter,
        use_free_search=use_free_search,
        places_api_key=effective_places_key,
        search_radius_km=req.search_radius_km or 10.0,
        user_id=owner_id,
    )
    # Persist discovery run in Campaign history
    try:
        CampaignRepository.create_campaign(db, {
            "user_id": owner_id,
            "name": f"{', '.join(req.categories or ['General'])} — {req.location}",
            "target_location": req.location,
            "agency_service": req.agency_service,
            "categories": req.categories or [],
            "search_radius_km": req.search_radius_km or 10.0,
            "target_lead_count": req.total_limit,
            "leads_discovered": result.get("total_discovered", 0),
            "leads_qualified": result.get("total_qualified", 0),
            "status": "Completed" if result.get("status") == "success" else "Empty"
        })
    except Exception:
        pass
    leads_out = [_serialize_lead(l, include_details=False, db=db) for l in result.get("leads", [])]
    return {
        "status": result["status"],
        "location": result["location"],
        "agency_service": result["agency_service"],
        "data_source_mode": result.get("data_source_mode", "free_public_search"),
        "total_discovered": result["total_discovered"],
        "total_qualified": result["total_qualified"],
        "high_priority_count": result["high_priority_count"],
        "no_website_count": result["no_website_count"],
        "leads": leads_out
    }


@app.get("/api/leads", tags=["Leads"])
def list_leads(
    service: Optional[str] = None,
    city: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[float] = None,
    since_hours: Optional[int] = None,
    target_date: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    leads = LeadRepository.list_leads(
        db=db,
        service=service,
        city=city,
        category=category,
        priority=priority,
        status=status,
        min_score=min_score,
        since_hours=since_hours,
        target_date=target_date,
        filter_owner=True,
        user_id=owner_id,
        limit=limit
    )
    output = [_serialize_lead(l, include_details=False, db=db) for l in leads]
    return {"total": len(output), "leads": output}


@app.get("/api/leads/{lead_id}", tags=["Leads"])
def get_lead_detail(lead_id: int, db: Session = Depends(get_db)):
    lead = LeadRepository.get_lead_by_id(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return _serialize_lead(lead, include_details=True, db=db)


@app.post("/api/leads/{lead_id}/audit", tags=["Audits"])
def run_lead_audit(lead_id: int, db: Session = Depends(get_db)):
    lead = LeadRepository.get_lead_by_id(db, lead_id)
    if not lead or not lead.business:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.business.website_url:
        raise HTTPException(status_code=400, detail="No website URL available for this business to audit.")
    audit_agent = WebsiteAuditAgent()
    audit = audit_agent.audit_business_website(db, lead.business)
    if audit:
        audit.user_id = lead.user_id
        db.commit()
    return {"status": "success", "audit": _serialize_audit(audit, lead.business)}


@app.get("/api/audits", tags=["Audits"])
def list_audits(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    q = db.query(WebsiteAudit)
    q = q.filter(WebsiteAudit.user_id == owner_id) if owner_id is not None else q.filter(WebsiteAudit.user_id.is_(None))
    audits = q.order_by(desc(WebsiteAudit.audited_at)).limit(limit).all()
    output = []
    for a in audits:
        b = BusinessRepository.get_by_id(db, a.business_id)
        output.append(_serialize_audit(a, b))
    return {"total": len(output), "audits": output}


@app.get("/api/drafts", tags=["Outreach"])
def list_drafts(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    drafts = EmailRepository.list_drafts(db, status=status, only_approved_leads=True, filter_owner=True, user_id=owner_id, limit=limit)
    output = []
    for d in drafts:
        b = BusinessRepository.get_by_id(db, d.business_id)
        l = LeadRepository.get_lead_by_id(db, d.lead_id)
        output.append(_serialize_draft(d, b, l))
    return {"total": len(output), "drafts": output}


@app.patch("/api/drafts/{draft_id}", tags=["Outreach"])
def update_draft(draft_id: int, req: DraftUpdateRequest, db: Session = Depends(get_db)):
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    if req.recipient_email is not None:
        draft.recipient_email = req.recipient_email
    if req.subject is not None:
        draft.subject = req.subject
    if req.body_text is not None:
        draft.body_text = req.body_text
    if req.draft_status is not None:
        draft.draft_status = req.draft_status
        if req.draft_status == "Approved":
            lead = LeadRepository.get_lead_by_id(db, draft.lead_id)
            if lead:
                lead.lead_status = "Approved"
    db.commit()
    b = BusinessRepository.get_by_id(db, draft.business_id)
    l = LeadRepository.get_lead_by_id(db, draft.lead_id)
    return {"status": "success", "draft": _serialize_draft(draft, b, l)}


@app.post("/api/drafts/{draft_id}/gmail-draft", tags=["Outreach"])
def sync_draft_to_gmail(
    draft_id: int,
    user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
):
    """Agency Mode: Saves the approved outreach draft to the logged-in agency's Gmail Drafts (or returns Gmail compose URL)."""
    from tools.gmail import GmailClient
    import urllib.parse

    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    gmail = GmailClient()
    res = gmail.create_gmail_draft(
        to_email=draft.recipient_email,
        subject=draft.subject,
        body_text=draft.body_text,
        body_html=draft.body_html,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Could not create Gmail draft"))

    if res.get("is_live_gmail"):
        draft.gmail_message_id = res.get("draft_id")
        db.commit()

    compose_url = (
        "https://mail.google.com/mail/?view=cm&fs=1"
        + f"&to={urllib.parse.quote(draft.recipient_email or '')}"
        + f"&su={urllib.parse.quote(draft.subject or '')}"
        + f"&body={urllib.parse.quote(draft.body_text or '')}"
    )

    return {
        "status": "success",
        "is_live_gmail": bool(res.get("is_live_gmail")),
        "gmail_draft_id": res.get("draft_id"),
        "agency_email": user.email,
        "gmail_compose_url": compose_url,
        "message": (
            f"Saved directly to {user.email} Gmail Drafts."
            if res.get("is_live_gmail")
            else f"Staged for {user.email}. Connect Gmail OAuth token.json to auto-sync, or open directly in Gmail."
        ),
    }


@app.post("/api/drafts/{draft_id}/send", tags=["Outreach"])
def send_or_simulate_draft(
    draft_id: int,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Sends via Gmail OAuth if authenticated and connected, otherwise simulates realistic Demo Mode delivery."""
    from tools.gmail import GmailClient

    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    lead = LeadRepository.get_lead_by_id(db, draft.lead_id)
    gmail = GmailClient()
    now = datetime.now(timezone.utc)

    if user and gmail.is_authenticated and draft.recipient_email:
        res = gmail.create_gmail_draft(
            to_email=draft.recipient_email,
            subject=draft.subject,
            body_text=draft.body_text,
            body_html=draft.body_html,
        )
        draft.gmail_message_id = res.get("draft_id")
        draft.draft_status = "Sent"
        draft.sent_at = now
        if lead:
            lead.lead_status = "Contacted"
        db.commit()
        b = BusinessRepository.get_by_id(db, draft.business_id)
        return {
            "status": "success",
            "mode": "live_gmail",
            "message": f"Outreach processed for {draft.recipient_email} via {user.email}.",
            "draft": _serialize_draft(draft, b, lead),
        }

    # Demo Mode simulation (or when OAuth / recipient email is not configured)
    draft.draft_status = "Sent (Demo)"
    draft.sent_at = now
    if lead:
        lead.lead_status = "Contacted"
    db.commit()
    b = BusinessRepository.get_by_id(db, draft.business_id)
    return {
        "status": "success",
        "mode": "demo_simulated",
        "message": "Demo Mode: Outreach delivery simulated locally (no real email transmitted).",
        "draft": _serialize_draft(draft, b, lead),
    }


@app.post("/api/leads/{lead_id}/draft/regenerate", tags=["Outreach"])
def regenerate_draft(lead_id: int, db: Session = Depends(get_db)):
    lead = LeadRepository.get_lead_by_id(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if lead.lead_status not in ("Draft Created", "Approved", "Contacted", "Qualified"):
        raise HTTPException(status_code=400, detail="Lead must be approved before generating outreach drafts.")
    email_agent = PersonalizedEmailAgent()
    draft = email_agent.generate_draft(db, lead)
    b = lead.business
    return {"status": "success", "draft": _serialize_draft(draft, b, lead)}


@app.get("/api/followups", tags=["Outreach"])
def list_followups(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    q = db.query(Lead).filter(
        Lead.lead_status.in_(["Approved", "Contacted", "Draft Created"])
    )
    q = q.filter(Lead.user_id == owner_id) if owner_id is not None else q.filter(Lead.user_id.is_(None))
    leads = q.order_by(desc(Lead.updated_at)).all()
    agent = FollowUpAgent()
    items = []
    for l in leads:
        draft = l.email_drafts[0] if l.email_drafts else None
        b = l.business
        items.append({
            "lead_id": l.id,
            "draft_id": draft.id if draft else None,
            "business_name": b.name if b else "Unknown",
            "phone": b.phone if b else None,
            "city": b.city if b else "",
            "agency_service": l.agency_service,
            "lead_status": l.lead_status,
            "recipient_email": draft.recipient_email if draft else None,
            "subject": draft.subject if draft else "",
            "body_text": draft.body_text if draft else "",
            "draft_status": draft.draft_status if draft else None,
            "sent_at": draft.sent_at.isoformat() if (draft and draft.sent_at) else None,
            "follow_up_count": (draft.follow_up_count or 0) if draft else 0,
            "suggested_date": draft.follow_up_suggested_date.isoformat() if (draft and draft.follow_up_suggested_date) else None,
            "can_follow_up": agent.should_follow_up(l),
        })
    return {"total": len(items), "items": items}


@app.post("/api/leads/{lead_id}/followup", tags=["Outreach"])
def draft_followup(lead_id: int, db: Session = Depends(get_db)):
    lead = LeadRepository.get_lead_by_id(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    agent = FollowUpAgent()
    if not agent.should_follow_up(lead):
        raise HTTPException(status_code=400, detail="Lead is not eligible for further follow-ups.")
    draft = agent.generate_followup_message(db, lead)
    if not draft:
        raise HTTPException(status_code=400, detail="Could not generate follow-up message.")
    return {"status": "success", "draft": _serialize_draft(draft, lead.business, lead)}


@app.get("/api/campaigns", tags=["History"])
def list_campaigns(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    campaigns = CampaignRepository.list_campaigns(db, limit=limit, filter_owner=True, user_id=owner_id)
    return {
        "total": len(campaigns),
        "campaigns": [
            {
                "id": c.id,
                "name": c.name,
                "target_location": c.target_location,
                "agency_service": c.agency_service,
                "categories": c.categories or [],
                "target_lead_count": c.target_lead_count,
                "leads_discovered": c.leads_discovered,
                "leads_qualified": c.leads_qualified,
                "status": c.status,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in campaigns
        ]
    }


@app.get("/api/overview", tags=["System"])
def get_overview(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    owner_id = current_user.id if current_user else None
    all_businesses = BusinessRepository.list_all(db, limit=1000, filter_owner=True, user_id=owner_id)
    all_leads = LeadRepository.list_leads(db, limit=1000, filter_owner=True, user_id=owner_id)
    audit_q = db.query(WebsiteAudit)
    audit_q = audit_q.filter(WebsiteAudit.user_id == owner_id) if owner_id is not None else audit_q.filter(WebsiteAudit.user_id.is_(None))
    all_audits = audit_q.all()
    all_drafts = EmailRepository.list_drafts(db, only_approved_leads=True, filter_owner=True, user_id=owner_id, limit=1000)
    api_stats = ApiUsageRepository.get_stats(db)
    campaigns = CampaignRepository.list_campaigns(db, limit=5, filter_owner=True, user_id=owner_id)

    serialized_leads = [_serialize_lead(l, include_details=False, db=db) for l in all_leads[:8]]
    no_web_count = sum(
        1 for l in all_leads
        if not (l.business and l.business.website_url)
        or "Without Websites" in (l.classification_category or "")
        or "Category A" in (l.classification_category or "")
    )
    existing_web_count = len(all_leads) - no_web_count
    qualified_count = sum(1 for l in all_leads if (l.lead_score or 0) >= 60.0)
    high_priority_count = sum(1 for l in all_leads if l.priority == "High Priority")
    needs_improvement_count = sum(1 for a in all_audits if a.top_problems and len(a.top_problems) > 0)

    return {
        "metrics": {
            "total_businesses": len(all_businesses),
            "total_leads": len(all_leads),
            "qualified_leads": qualified_count,
            "high_priority_leads": high_priority_count,
            "no_website_leads": no_web_count,
            "existing_website_leads": existing_web_count,
            "needs_improvement_leads": needs_improvement_count,
            "audit_reports": len(all_audits),
            "outreach_drafts": len(all_drafts),
        },
        "api_usage": api_stats,
        "cities": BusinessRepository.get_distinct_cities(db, filter_owner=True, user_id=owner_id),
        "categories": BusinessRepository.get_distinct_categories(db, filter_owner=True, user_id=owner_id),
        "recent_leads": serialized_leads,
        "recent_campaigns": [
            {
                "id": c.id,
                "name": c.name,
                "target_location": c.target_location,
                "agency_service": c.agency_service,
                "leads_discovered": c.leads_discovered,
                "leads_qualified": c.leads_qualified,
                "status": c.status,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in campaigns
        ],
    }


@app.get("/api/settings", tags=["System"])
def get_settings_status(current_user: Optional[User] = Depends(get_current_user_optional)):
    user_places = bool(current_user and current_user.google_places_api_key)
    user_pagespeed = bool(current_user and current_user.google_pagespeed_api_key)
    user_openai = bool(current_user and current_user.openai_api_key)

    places_configured = user_places or bool(settings.GOOGLE_PLACES_API_KEY and not settings.GOOGLE_PLACES_API_KEY.startswith("your_"))
    pagespeed_configured = user_pagespeed or bool(settings.GOOGLE_PAGESPEED_API_KEY and not settings.GOOGLE_PAGESPEED_API_KEY.startswith("your_"))
    openai_configured = user_openai or bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("your_"))
    return {
        "app_name": "LeadSquad AI",
        "authenticated": bool(current_user),
        "active_mode": "Live Agency API" if places_configured else "Free Public Demo (OpenStreetMap + Web Search)",
        "agency_name": (current_user.agency_name if current_user and current_user.agency_name else settings.AGENCY_NAME),
        "agency_website": settings.AGENCY_WEBSITE,
        "sender_name": (current_user.full_name if current_user else settings.SENDER_NAME),
        "sender_email": (current_user.email if current_user else settings.SENDER_EMAIL),
        "database_url": settings.DATABASE_URL,
        "integrations": {
            "google_places": {
                "label": "Google Places API",
                "configured": places_configured,
                "mode": "Live API Key" if places_configured else "Free Public Search (Demo)",
            },
            "google_pagespeed": {
                "label": "Google PageSpeed Insights",
                "configured": pagespeed_configured,
                "mode": "API Key Active" if pagespeed_configured else "Free Public Tier",
            },
            "openai": {
                "label": "OpenAI LLM",
                "configured": openai_configured,
                "mode": f"Live ({settings.OPENAI_MODEL})" if openai_configured else "Evidence-Grounded Templates",
            },
        },
        "agents": [
            {"id": "discovery", "name": "Lead Discovery Agent", "file": "agents/discovery_agent.py", "role": "Discovers local businesses matching target niche, location, and optional rating/review filters."},
            {"id": "verification", "name": "Website Verification Agent", "file": "agents/website_verification_agent.py", "role": "Verifies HTTP availability, redirects, SSL status, and response times for discovered websites."},
            {"id": "classification", "name": "Business Classification Agent", "file": "agents/classification_agent.py", "role": "Categorizes prospects into No Website (Category A), Needs Improvement (Category B), or Insufficient Evidence (Category C)."},
            {"id": "audit", "name": "Website Audit Agent", "file": "agents/website_audit_agent.py", "role": "Runs PageSpeed and on-page HTML checks for mobile usability, SEO tags, schema, SSL, and conversion signals."},
            {"id": "qualification", "name": "AI Qualification Agent", "file": "agents/qualification_agent.py", "role": "Evaluates service fit, identifies actionable opportunities, and produces evidence-grounded qualification reasons."},
            {"id": "scoring", "name": "Lead Scoring Agent", "file": "agents/scoring_agent.py", "role": "Assigns explainable 0–100 lead scores and priority tiers based on verified opportunity signals."},
            {"id": "email", "name": "Personalized Email Agent", "file": "agents/email_agent.py", "role": "Drafts tailored outreach emails only after human lead approval, referencing real findings."},
            {"id": "followup", "name": "Follow-up Management Agent", "file": "agents/followup_agent.py", "role": "Schedules up to 2 contextual follow-ups and stops automatically upon replies or opt-outs."},
            {"id": "chat", "name": "AI Operator Assistant", "file": "agents/chat_agent.py", "role": "Executes natural-language CRM queries, discovery runs, exports, and confirmation-gated actions."},
        ],
    }


@app.patch("/api/leads/{lead_id}/status", tags=["Leads"])
def update_lead_status(lead_id: int, req: StatusUpdateRequest, db: Session = Depends(get_db)):
    updated = LeadRepository.update_status(db, lead_id, req.new_status)
    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"status": "success", "lead_id": lead_id, "new_status": updated.lead_status}


@app.post("/api/leads/{lead_id}/approve", tags=["Leads"])
def approve_lead_and_generate_draft(lead_id: int, db: Session = Depends(get_db)):
    lead = LeadRepository.get_lead_by_id(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Generate tailored email draft via Email Outreach Agent
    email_agent = PersonalizedEmailAgent()
    draft = email_agent.generate_draft(db, lead)
    LeadRepository.update_status(db, lead_id, "Draft Created")
    return {
        "status": "success",
        "message": f"Lead {lead_id} approved. Outreach email draft generated.",
        "lead_status": "Draft Created",
        "draft_id": draft.id,
        "subject": draft.subject
    }


@app.post("/api/leads/{lead_id}/reject", tags=["Leads"])
def reject_lead(lead_id: int, db: Session = Depends(get_db)):
    updated = LeadRepository.update_status(db, lead_id, "Lost")
    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"status": "success", "lead_id": lead_id, "new_status": "Lost"}


@app.get("/api/stats", tags=["System"])
def get_api_statistics(db: Session = Depends(get_db)):
    return {
        "api_usage": ApiUsageRepository.get_stats(db),
        "total_businesses": len(BusinessRepository.list_all(db, limit=10000))
    }


class ChatRequest(BaseModel):
    message: str = Field(..., json_schema_extra={"example": "Show me leads with score > 80"})
    pending_action: Optional[Dict[str, Any]] = Field(default=None)


@app.post("/api/chat", tags=["AI Assistant"])
def chat_with_agent(req: ChatRequest, db: Session = Depends(get_db)):
    from agents.chat_agent import ChatAssistantAgent
    agent = ChatAssistantAgent()
    return agent.handle_message(db, req.message, pending_action=req.pending_action)


# -------------------------------------------------------------
# Production Single-URL Static Serving (React Build)
# -------------------------------------------------------------
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/", include_in_schema=False)
def serve_spa_root():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "LeadSquad AI API is running. Visit /docs for Swagger UI."}


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa_fallback(full_path: str):
    if full_path.startswith(("api/", "docs", "redoc", "openapi.json", "health")):
        raise HTTPException(status_code=404, detail="Not found")
    candidate = FRONTEND_DIST / full_path
    if candidate.is_file():
        return FileResponse(str(candidate))
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    raise HTTPException(status_code=404, detail="Frontend build not found")
