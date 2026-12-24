"""
SCOUT Database Repositories
Data access layer implementing deduplication, CRUD queries, filtering, and API usage tracking.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timezone, timedelta

def utc_now():
    return datetime.now(timezone.utc)
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func
from database.models import (
    Business, WebsiteVerification, WebsiteAudit, Lead,
    EmailDraft, Campaign, AuditReportRecord, CRMNote, ApiUsageLog,
    BusinessProfileIntelligence, CompetitorComparison
)

__all__ = [
    "BusinessRepository",
    "VerificationRepository",
    "AuditRepository",
    "LeadRepository",
    "EmailRepository",
    "ApiUsageRepository",
    "ProfileIntelligenceRepository",
    "CompetitorRepository",
    "CRMNoteRepository",
    "CampaignRepository",
]


class BusinessRepository:
    @staticmethod
    def get_by_id(db: Session, business_id: int) -> Optional[Business]:
        return db.query(Business).filter(Business.id == business_id).first()

    @staticmethod
    def get_by_place_id(db: Session, place_id: str) -> Optional[Business]:
        if not place_id:
            return None
        return db.query(Business).filter(Business.place_id == place_id).first()

    @staticmethod
    def find_duplicate(db: Session, name: str, city: Optional[str] = None, address: Optional[str] = None) -> Optional[Business]:
        """Checks for existing business by exact/similar name within the same city."""
        query = db.query(Business).filter(func.lower(Business.name) == name.strip().lower())
        if city:
            query = query.filter(func.lower(Business.city) == city.strip().lower())
        return query.first()

    @staticmethod
    def upsert_business(db: Session, data: Dict[str, Any]) -> Business:
        """
        Creates or updates a business, preventing duplicates using place_id or name+city within the same workspace owner.
        """
        user_id = data.get("user_id")
        existing = None
        if data.get("place_id"):
            q = db.query(Business).filter(Business.place_id == data["place_id"])
            if user_id is not None:
                q = q.filter(Business.user_id == user_id)
            else:
                q = q.filter(Business.user_id.is_(None))
            existing = q.first()

        if not existing and data.get("name"):
            q = db.query(Business).filter(func.lower(Business.name) == data["name"].strip().lower())
            if data.get("city"):
                q = q.filter(func.lower(Business.city) == data["city"].strip().lower())
            if user_id is not None:
                q = q.filter(Business.user_id == user_id)
            else:
                q = q.filter(Business.user_id.is_(None))
            existing = q.first()

        if existing:
            # Update fields while preserving ID and creation timestamp
            for field in [
                "phone", "website_url", "rating", "review_count", 
                "business_status", "price_level", "address", "maps_url"
            ]:
                if data.get(field) is not None:
                    setattr(existing, field, data[field])
            existing.updated_at = utc_now()
            db.flush()
            return existing
        else:
            new_biz = Business(
                user_id=user_id,
                place_id=data.get("place_id"),
                name=data.get("name", "Unknown Business"),
                category=data.get("category"),
                address=data.get("address"),
                city=data.get("city"),
                state=data.get("state"),
                country=data.get("country"),
                postal_code=data.get("postal_code"),
                phone=data.get("phone"),
                website_url=data.get("website_url"),
                maps_url=data.get("maps_url"),
                rating=data.get("rating"),
                review_count=data.get("review_count", 0),
                business_status=data.get("business_status", "OPERATIONAL"),
                price_level=data.get("price_level"),
                discovery_source=data.get("discovery_source", "google_places"),
                raw_discovery_data=data.get("raw_discovery_data")
            )
            db.add(new_biz)
            db.flush()
            return new_biz

    @staticmethod
    def list_all(db: Session, limit: int = 100, offset: int = 0, filter_owner: bool = False, user_id: Optional[int] = None) -> List[Business]:
        q = db.query(Business)
        if filter_owner:
            q = q.filter(Business.user_id == user_id) if user_id is not None else q.filter(Business.user_id.is_(None))
        return q.order_by(desc(Business.created_at)).offset(offset).limit(limit).all()

    @staticmethod
    def get_distinct_cities(db: Session, filter_owner: bool = False, user_id: Optional[int] = None) -> List[str]:
        q = db.query(Business.city).filter(Business.city.isnot(None), Business.city != "")
        if filter_owner:
            q = q.filter(Business.user_id == user_id) if user_id is not None else q.filter(Business.user_id.is_(None))
        results = q.distinct().all()
        return sorted([r[0] for r in results if r[0]])

    @staticmethod
    def get_distinct_categories(db: Session, filter_owner: bool = False, user_id: Optional[int] = None) -> List[str]:
        q = db.query(Business.category).filter(Business.category.isnot(None), Business.category != "")
        if filter_owner:
            q = q.filter(Business.user_id == user_id) if user_id is not None else q.filter(Business.user_id.is_(None))
        results = q.distinct().all()
        return sorted([r[0] for r in results if r[0]])


class VerificationRepository:
    @staticmethod
    def record_verification(db: Session, business_id: int, data: Dict[str, Any]) -> WebsiteVerification:
        # Check if already verified
        existing = db.query(WebsiteVerification).filter(WebsiteVerification.business_id == business_id).first()
        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            existing.verified_at = utc_now()
            db.flush()
            return existing
        
        verification = WebsiteVerification(
            business_id=business_id,
            status=data.get("status", "WEBSITE_UNVERIFIED"),
            verified_url=data.get("verified_url"),
            http_status_code=data.get("http_status_code"),
            final_redirect_url=data.get("final_redirect_url"),
            ssl_valid=data.get("ssl_valid", False),
            response_time_ms=data.get("response_time_ms"),
            verification_source=data.get("verification_source", "direct_probe"),
            evidence=data.get("evidence", {})
        )
        db.add(verification)
        db.flush()
        return verification


class AuditRepository:
    @staticmethod
    def record_audit(db: Session, business_id: int, data: Dict[str, Any]) -> WebsiteAudit:
        existing = db.query(WebsiteAudit).filter(WebsiteAudit.business_id == business_id).first()
        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            existing.audited_at = utc_now()
            db.flush()
            return existing

        audit = WebsiteAudit(
            business_id=business_id,
            website_status=data.get("website_status", "AVAILABLE"),
            performance_score=data.get("performance_score"),
            seo_score=data.get("seo_score"),
            accessibility_score=data.get("accessibility_score"),
            best_practices_score=data.get("best_practices_score"),
            mobile_friendly=data.get("mobile_friendly", False),
            has_ssl=data.get("has_ssl", False),
            has_meta_title=data.get("has_meta_title", False),
            meta_title=data.get("meta_title"),
            has_meta_description=data.get("has_meta_description", False),
            meta_description=data.get("meta_description"),
            has_h1=data.get("has_h1", False),
            h1_content=data.get("h1_content"),
            has_viewport=data.get("has_viewport", False),
            has_schema_markup=data.get("has_schema_markup", False),
            has_sitemap=data.get("has_sitemap", False),
            has_robots_txt=data.get("has_robots_txt", False),
            has_opengraph=data.get("has_opengraph", False),
            images_count=data.get("images_count", 0),
            images_missing_alt=data.get("images_missing_alt", 0),
            has_contact_form=data.get("has_contact_form", False),
            has_phone_cta=data.get("has_phone_cta", False),
            has_booking_cta=data.get("has_booking_cta", False),
            has_social_links=data.get("has_social_links", False),
            core_web_vitals=data.get("core_web_vitals"),
            top_problems=data.get("top_problems"),
            recommendations=data.get("recommendations"),
            audit_evidence=data.get("audit_evidence"),
            raw_data=data.get("raw_data"),
            tested_device=data.get("tested_device", "mobile")
        )
        db.add(audit)
        db.flush()
        return audit

    @staticmethod
    def get_by_business_id(db: Session, business_id: int) -> Optional[WebsiteAudit]:
        return db.query(WebsiteAudit).filter(WebsiteAudit.business_id == business_id).first()


class LeadRepository:
    @staticmethod
    def upsert_lead(db: Session, business_id: int, agency_service: str, data: Dict[str, Any]) -> Lead:
        existing = db.query(Lead).filter(
            Lead.business_id == business_id,
            Lead.agency_service == agency_service
        ).first()

        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            existing.updated_at = utc_now()
            db.flush()
            return existing

        lead = Lead(
            user_id=data.get("user_id"),
            business_id=business_id,
            agency_service=agency_service,
            classification_category=data.get("classification_category", "Category A: No Website"),
            lead_score=data.get("lead_score", 0.0),
            priority=data.get("priority", "Low Priority"),
            score_breakdown=data.get("score_breakdown", {}),
            qualification_reason=data.get("qualification_reason"),
            disqualification_reason=data.get("disqualification_reason"),
            potential_services=data.get("potential_services", []),
            confidence_level=data.get("confidence_level", 0.8),
            lead_status=data.get("lead_status", "New")
        )
        db.add(lead)
        db.flush()
        return lead

    @staticmethod
    def get_lead_by_id(db: Session, lead_id: int) -> Optional[Lead]:
        return db.query(Lead).options(
            joinedload(Lead.business),
            joinedload(Lead.email_drafts),
            joinedload(Lead.notes)
        ).filter(Lead.id == lead_id).first()

    @staticmethod
    def list_leads(
        db: Session,
        service: Optional[str] = None,
        city: Optional[str] = None,
        category: Optional[str] = None,
        min_score: Optional[float] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        since_hours: Optional[int] = None,
        target_date: Optional[Any] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
        filter_owner: bool = False,
        user_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Lead]:
        query = db.query(Lead).join(Business)

        if filter_owner:
            query = query.filter(Lead.user_id == user_id) if user_id is not None else query.filter(Lead.user_id.is_(None))

        if service:
            query = query.filter(Lead.agency_service.ilike(f"%{service}%"))
        if city:
            query = query.filter(Business.city.ilike(f"%{city}%"))
        if category:
            query = query.filter(Business.category.ilike(f"%{category}%"))
        if min_score is not None:
            query = query.filter(Lead.lead_score >= min_score)
        if priority:
            query = query.filter(Lead.priority == priority)
        if status:
            query = query.filter(Lead.lead_status == status)

        # Date Filtering
        if target_date is not None:
            if isinstance(target_date, str):
                target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
            elif isinstance(target_date, datetime):
                target_date = target_date.date()
            start_dt = datetime.combine(target_date, datetime.min.time())
            end_dt = datetime.combine(target_date, datetime.max.time())
            query = query.filter(Lead.created_at >= start_dt, Lead.created_at <= end_dt)
        elif start_date is not None or end_date is not None:
            if start_date is not None:
                if isinstance(start_date, (date,)):
                    start_date = datetime.combine(start_date, datetime.min.time())
                query = query.filter(Lead.created_at >= start_date)
            if end_date is not None:
                if isinstance(end_date, (date,)):
                    end_date = datetime.combine(end_date, datetime.max.time())
                query = query.filter(Lead.created_at <= end_date)
        elif since_hours is not None:
            cutoff = utc_now() - timedelta(hours=since_hours)
            query = query.filter(Lead.created_at >= cutoff)

        return query.options(
            joinedload(Lead.business),
            joinedload(Lead.email_drafts)
        ).order_by(desc(Lead.created_at), desc(Lead.lead_score)).offset(offset).limit(limit).all()

    @staticmethod
    def update_status(db: Session, lead_id: int, new_status: str) -> Optional[Lead]:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if lead:
            lead.lead_status = new_status
            lead.updated_at = utc_now()
            db.flush()
        return lead


class EmailRepository:
    @staticmethod
    def save_draft(db: Session, lead_id: int, business_id: int, data: Dict[str, Any]) -> EmailDraft:
        existing = db.query(EmailDraft).filter(EmailDraft.lead_id == lead_id).first()
        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            existing.updated_at = utc_now()
            db.flush()
            return existing

        draft = EmailDraft(
            user_id=data.get("user_id"),
            lead_id=lead_id,
            business_id=business_id,
            recipient_email=data.get("recipient_email"),
            subject=data.get("subject", ""),
            body_text=data.get("body_text", ""),
            body_html=data.get("body_html"),
            draft_status=data.get("draft_status", "Draft"),
            follow_up_suggested_date=data.get("follow_up_suggested_date")
        )
        db.add(draft)
        db.flush()
        return draft

    @staticmethod
    def get_by_lead_id(db: Session, lead_id: int) -> Optional[EmailDraft]:
        return db.query(EmailDraft).filter(EmailDraft.lead_id == lead_id).first()

    @staticmethod
    def list_drafts(db: Session, status: Optional[str] = None, only_approved_leads: bool = True, filter_owner: bool = False, user_id: Optional[int] = None, limit: int = 50) -> List[EmailDraft]:
        query = db.query(EmailDraft).join(Lead)
        if filter_owner:
            query = query.filter(Lead.user_id == user_id) if user_id is not None else query.filter(Lead.user_id.is_(None))
        if only_approved_leads:
            query = query.filter(Lead.lead_status.in_(["Approved", "Draft Created", "Contacted", "Won"]))
        if status:
            query = query.filter(EmailDraft.draft_status == status)
        return query.order_by(desc(EmailDraft.created_at)).limit(limit).all()


class ApiUsageRepository:
    @staticmethod
    def log(db: Session, api_name: str, endpoint: str = "", units: int = 1, status_code: int = 200) -> ApiUsageLog:
        log_entry = ApiUsageLog(
            api_name=api_name,
            endpoint=endpoint,
            units_consumed=units,
            status_code=status_code
        )
        db.add(log_entry)
        db.flush()
        return log_entry

    @staticmethod
    def get_stats(db: Session) -> Dict[str, int]:
        results = db.query(
            ApiUsageLog.api_name,
            func.sum(ApiUsageLog.units_consumed)
        ).group_by(ApiUsageLog.api_name).all()
        return {r[0]: int(r[1] or 0) for r in results}


class ProfileIntelligenceRepository:
    @staticmethod
    def upsert_intelligence(db: Session, business_id: int, data: Dict[str, Any]) -> BusinessProfileIntelligence:
        existing = db.query(BusinessProfileIntelligence).filter(
            BusinessProfileIntelligence.business_id == business_id
        ).first()

        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            existing.analyzed_at = utc_now()
            db.flush()
            return existing

        intel = BusinessProfileIntelligence(
            business_id=business_id,
            completeness_score=data.get("completeness_score", 0.0),
            has_phone=data.get("has_phone", False),
            has_website=data.get("has_website", False),
            has_address=data.get("has_address", False),
            has_hours=data.get("has_hours", False),
            has_description=data.get("has_description", False),
            rating=data.get("rating"),
            review_count=data.get("review_count", 0),
            review_activity_tier=data.get("review_activity_tier", "Emerging"),
            rating_sentiment=data.get("rating_sentiment", "Good"),
            identified_opportunities=data.get("identified_opportunities", []),
            observations=data.get("observations", {})
        )
        db.add(intel)
        db.flush()
        return intel

    @staticmethod
    def get_by_business_id(db: Session, business_id: int) -> Optional[BusinessProfileIntelligence]:
        return db.query(BusinessProfileIntelligence).filter(
            BusinessProfileIntelligence.business_id == business_id
        ).first()


class CompetitorRepository:
    @staticmethod
    def record_competitor(db: Session, business_id: int, data: Dict[str, Any]) -> CompetitorComparison:
        existing = db.query(CompetitorComparison).filter(
            CompetitorComparison.business_id == business_id,
            CompetitorComparison.competitor_name == data.get("competitor_name")
        ).first()

        if existing:
            for k, v in data.items():
                if hasattr(existing, k) and v is not None:
                    setattr(existing, k, v)
            db.flush()
            return existing

        comp = CompetitorComparison(
            business_id=business_id,
            competitor_name=data.get("competitor_name", "Unknown Competitor"),
            competitor_place_id=data.get("competitor_place_id"),
            competitor_website=data.get("competitor_website"),
            competitor_rating=data.get("competitor_rating"),
            competitor_review_count=data.get("competitor_review_count", 0),
            comparison_metrics=data.get("comparison_metrics", {}),
            gap_opportunities=data.get("gap_opportunities", [])
        )
        db.add(comp)
        db.flush()
        return comp

    @staticmethod
    def get_competitors(db: Session, business_id: int) -> List[CompetitorComparison]:
        return db.query(CompetitorComparison).filter(
            CompetitorComparison.business_id == business_id
        ).all()


class CRMNoteRepository:
    @staticmethod
    def add_note(db: Session, lead_id: int, note_text: str, author: str = "Agent") -> CRMNote:
        note = CRMNote(lead_id=lead_id, note_text=note_text, author=author)
        db.add(note)
        db.flush()
        return note

    @staticmethod
    def get_notes_for_lead(db: Session, lead_id: int) -> List[CRMNote]:
        return db.query(CRMNote).filter(CRMNote.lead_id == lead_id).order_by(desc(CRMNote.created_at)).all()


class CampaignRepository:
    @staticmethod
    def create_campaign(db: Session, data: Dict[str, Any]) -> Campaign:
        camp = Campaign(
            user_id=data.get("user_id"),
            name=data.get("name", "Target Discovery Run"),
            target_location=data.get("target_location", "Global"),
            agency_service=data.get("agency_service", "Web Design"),
            categories=data.get("categories", []),
            search_radius_km=data.get("search_radius_km", 10.0),
            target_lead_count=data.get("target_lead_count", 20),
            leads_discovered=data.get("leads_discovered", 0),
            leads_qualified=data.get("leads_qualified", 0),
            status=data.get("status", "Completed")
        )
        db.add(camp)
        db.flush()
        return camp

    @staticmethod
    def get_latest_campaign(db: Session) -> Optional[Campaign]:
        return db.query(Campaign).order_by(desc(Campaign.created_at)).first()

    @staticmethod
    def list_campaigns(db: Session, limit: int = 10, filter_owner: bool = False, user_id: Optional[int] = None) -> List[Campaign]:
        q = db.query(Campaign)
        if filter_owner:
            q = q.filter(Campaign.user_id == user_id) if user_id is not None else q.filter(Campaign.user_id.is_(None))
        return q.order_by(desc(Campaign.created_at)).limit(limit).all()
