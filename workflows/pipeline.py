"""
SCOUT MVP Orchestration Pipeline
Coordinates Discovery -> Verification -> Classification -> Audit -> Scoring -> Email Draft generation.
"""
from typing import List, Dict, Any, Optional, Callable
import logging
from sqlalchemy.orm import Session
from database.db import get_db, init_db
from database.models import Business, Lead
from agents.discovery_agent import LeadDiscoveryAgent
from agents.website_verification_agent import WebsiteVerificationAgent
from agents.classification_agent import BusinessClassificationAgent
from agents.website_audit_agent import WebsiteAuditAgent
from agents.qualification_agent import AIQualificationAgent
from agents.scoring_agent import LeadScoringAgent
from agents.email_agent import PersonalizedEmailAgent
from agents.followup_agent import FollowUpAgent

logger = logging.getLogger(__name__)


class ScoutPipeline:
    """
    Main Autonomous Pipeline orchestrating all agents to deliver
    qualified leads, verified technical audits, and tailored email outreach drafts.
    """

    def __init__(self):
        self.discovery_agent = LeadDiscoveryAgent()
        self.verification_agent = WebsiteVerificationAgent()
        self.classification_agent = BusinessClassificationAgent()
        self.audit_agent = WebsiteAuditAgent()
        self.qualification_agent = AIQualificationAgent()
        self.scoring_agent = LeadScoringAgent()
        self.email_agent = PersonalizedEmailAgent()
        self.followup_agent = FollowUpAgent()
        init_db()

    def run_pipeline(
        self,
        db: Session,
        location: str,
        agency_service: str,
        categories: Optional[List[str]] = None,
        total_limit: int = 10,
        min_rating: Optional[float] = None,
        min_reviews: Optional[int] = None,
        website_status_filter: Optional[str] = None,
        auto_draft: bool = False,
        progress_callback: Optional[Callable[[str, float], None]] = None,
        use_free_search: bool = False,
        places_api_key: Optional[str] = None,
        search_radius_km: float = 10.0,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Executes end-to-end pipeline with real-time progress updates and website status filtering.
        """
        def update_progress(msg: str, pct: float):
            if progress_callback:
                progress_callback(msg, pct)
            logger.info(f"[{int(pct * 100)}%] {msg}")

        # ---------------------------------------------------------
        # Step 1: Discover Businesses (Google Places / Sandbox)
        # ---------------------------------------------------------
        fetch_limit = total_limit
        if website_status_filter and website_status_filter not in ("All Leads", "All"):
            fetch_limit = max(total_limit * 2, 20)

        update_progress(f"Discovering local businesses in '{location}'...", 0.15)
        discovery_result = self.discovery_agent.discover_leads(
            db=db,
            location=location,
            agency_service=agency_service,
            categories=categories,
            total_limit=fetch_limit,
            min_rating=min_rating,
            min_reviews=min_reviews,
            search_radius_km=search_radius_km,
            use_free_search=use_free_search,
            places_api_key=places_api_key,
            user_id=user_id,
        )
        businesses: List[Business] = discovery_result.get("businesses", [])

        if not businesses:
            update_progress("No businesses found matching criteria.", 1.0)
            return {
                "status": "empty",
                "message": "No businesses found for the specified location and category filters.",
                "leads": []
            }

        total_biz = len(businesses)
        processed_leads: List[Lead] = []

        # ---------------------------------------------------------
        # Step 2 to 6: Per-business processing loop
        # ---------------------------------------------------------
        for idx, biz in enumerate(businesses):
            base_progress = 0.25 + (0.70 * (idx / total_biz))
            
            # Step 2: Website Verification
            update_progress(f"Verifying online presence: {biz.name} ({idx+1}/{total_biz})", base_progress)
            verification = self.verification_agent.verify_business_website(db, biz)

            # Step 3: Classification
            classification = self.classification_agent.classify_business(biz, verification)

            # Step 4: Technical Website Audit (Only for reachable websites)
            audit = None
            if verification.status == "WEBSITE_AVAILABLE" and biz.website_url:
                update_progress(f"Auditing website performance & SEO: {biz.name}", base_progress + 0.04)
                audit = self.audit_agent.audit_business_website(db, biz)
                if audit:
                    audit.user_id = user_id

            # Evaluate website status category
            is_no_website = bool(verification.status == "NO_WEBSITE_FOUND" or not biz.website_url)
            has_technical_issues = False
            is_modern_website = False

            if not is_no_website:
                if verification.status == "WEBSITE_UNREACHABLE":
                    has_technical_issues = True
                elif audit:
                    has_problems = len(audit.top_problems or []) > 0
                    perf_low = (audit.performance_score or 100) < 75
                    seo_low = (audit.seo_score or 100) < 75
                    missing_ssl = not getattr(audit, "has_ssl", True)
                    missing_viewport = not getattr(audit, "has_viewport", True)
                    if has_problems or perf_low or seo_low or missing_ssl or missing_viewport:
                        has_technical_issues = True
                    else:
                        is_modern_website = True
                else:
                    has_technical_issues = True

            # Apply Website Status Filter if specified
            if website_status_filter and website_status_filter not in ("All Leads", "All"):
                if website_status_filter == "No Website" and not is_no_website:
                    continue
                elif website_status_filter == "Website with Technical Issues" and not has_technical_issues:
                    continue
                elif website_status_filter == "Modern Website" and not is_modern_website:
                    continue

            # Step 5: Deep AI Lead Qualification
            update_progress(f"Evaluating lead qualification for {biz.name}", base_progress + 0.06)
            qualification = self.qualification_agent.qualify_lead(
                db=db,
                business=biz,
                agency_service=agency_service,
                verification=verification,
                audit=audit
            )

            # Step 6: Explainable Lead Scoring (0-100)
            update_progress(f"Calculating lead score for {biz.name}", base_progress + 0.08)
            lead = self.scoring_agent.score_lead(
                db=db,
                business=biz,
                agency_service=agency_service,
                verification=verification,
                audit=audit
            )
            # Ensure business relationship and owner are explicitly bound
            lead.user_id = user_id
            lead.business = biz

            # Step 7: Personalized Email Draft (Deferred to Human Approval in CRM unless auto_draft is explicitly True)
            if auto_draft:
                update_progress(f"Drafting tailored outreach email for {biz.name}", base_progress + 0.10)
                self.email_agent.generate_draft(db, lead)

            processed_leads.append(lead)
            if len(processed_leads) >= total_limit:
                break

        update_progress("Lead discovery & qualification complete!", 1.0)
        return {
            "status": "success",
            "location": location,
            "agency_service": agency_service,
            "data_source_mode": discovery_result.get("data_source_mode", "sandbox"),
            "website_status_filter": website_status_filter or "All Leads",
            "total_discovered": len(businesses),
            "total_qualified": sum(1 for l in processed_leads if l.lead_score >= 60.0),
            "high_priority_count": sum(1 for l in processed_leads if l.priority == "High Priority"),
            "no_website_count": sum(1 for l in processed_leads if "Without Websites" in (l.classification_category or "") or "Category A" in (l.classification_category or "")),
            "leads": processed_leads
        }
