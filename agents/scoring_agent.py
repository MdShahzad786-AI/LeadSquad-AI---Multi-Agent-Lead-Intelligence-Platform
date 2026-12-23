"""
Intelligent Lead Scoring Agent (Agent 8)
Calculates a transparent, explainable 0-100 score tailored to the selected agency service.
Assigns priority tiers: High (80-100), Medium (60-79), Low (40-59), Not Qualified (0-39).
"""
from typing import Dict, Any, Optional
import logging
from sqlalchemy.orm import Session
from database.repositories import LeadRepository
from database.models import Business, WebsiteVerification, WebsiteAudit, Lead

logger = logging.getLogger(__name__)


class LeadScoringAgent:
    """
    Agent 8: Multi-factor, service-adaptive scoring engine.
    Ensures every point is traceable to verified business evidence.
    """

    def score_lead(
        self,
        db: Session,
        business: Business,
        agency_service: str,
        verification: Optional[WebsiteVerification] = None,
        audit: Optional[WebsiteAudit] = None
    ) -> Lead:
        """
        Computes 0-100 score, priority tier, and stores the Lead record.
        """
        service_lower = agency_service.lower()
        has_website = bool(business.website_url)
        v_status = verification.status if verification else ("WEBSITE_AVAILABLE" if has_website else "NO_WEBSITE_FOUND")

        # -------------------------------------------------------------
        # 1. Service Relevance (Max 25 pts)
        # -------------------------------------------------------------
        srv_points = 0.0
        srv_rationale = ""

        if any(term in service_lower for term in ["design", "develop", "creation"]):
            if v_status == "NO_WEBSITE_FOUND":
                srv_points = 25.0
                srv_rationale = "No website found; prime candidate for full website design & development."
            elif audit and (audit.performance_score or 100) < 50:
                srv_points = 22.0
                srv_rationale = f"Existing website has low performance score ({audit.performance_score}/100); needs redesign."
            elif not has_website:
                srv_points = 25.0
                srv_rationale = "No website listed in profile."
            else:
                srv_points = 12.0
                srv_rationale = "Business already operates an active website."

        elif "seo" in service_lower:
            if v_status == "WEBSITE_AVAILABLE" and audit:
                unoptimized_tags = (not audit.has_meta_description) + (not audit.has_h1) + (audit.images_missing_alt > 0)
                if unoptimized_tags >= 2 or (audit.seo_score and audit.seo_score < 70):
                    srv_points = 25.0
                    srv_rationale = "Active website exhibits multiple verified technical SEO deficiencies."
                else:
                    srv_points = 15.0
                    srv_rationale = "Active website with basic SEO tags in place."
            elif v_status == "NO_WEBSITE_FOUND":
                srv_points = 10.0
                srv_rationale = "No website currently exists; must build website before technical SEO can commence."
            else:
                srv_points = 12.0
                srv_rationale = "General SEO prospect."

        else:  # Digital marketing, PPC, Google Ads, General
            if business.review_count >= 50 and v_status == "WEBSITE_AVAILABLE":
                srv_points = 25.0
                srv_rationale = "High customer review volume and active online traffic indicate strong budget for PPC/marketing."
            elif business.review_count >= 20:
                srv_points = 18.0
                srv_rationale = "Moderate customer volume suitable for local digital marketing."
            else:
                srv_points = 12.0
                srv_rationale = "Emerging local business profile."

        # -------------------------------------------------------------
        # 2. Website or Technical Opportunity (Max 25 pts)
        # -------------------------------------------------------------
        tech_points = 0.0
        tech_rationale = ""

        if v_status == "NO_WEBSITE_FOUND":
            tech_points = 25.0
            tech_rationale = "Highest technical opportunity: 100% absence of digital web presence."
        elif audit:
            issues_count = len(audit.top_problems or [])
            if issues_count >= 4:
                tech_points = 24.0
                tech_rationale = f"Detected {issues_count} critical technical & performance bottlenecks."
            elif issues_count >= 2:
                tech_points = 18.0
                tech_rationale = f"Detected {issues_count} technical issues (e.g. meta tags, viewport, or speed)."
            else:
                tech_points = 10.0
                tech_rationale = "Website is technically healthy with few minor optimization spots."
        elif v_status == "WEBSITE_UNREACHABLE":
            tech_points = 20.0
            tech_rationale = "Website link returns server errors/unreachable; urgent technical recovery needed."
        else:
            tech_points = 12.0
            tech_rationale = "Standard website presence."

        # -------------------------------------------------------------
        # 3. Business Profile Quality (Max 15 pts)
        # -------------------------------------------------------------
        profile_points = 0.0
        rating = business.rating or 0.0
        if rating >= 4.5:
            profile_points += 10.0
        elif rating >= 4.0:
            profile_points += 8.0
        elif rating > 0.0:
            profile_points += 5.0
        else:
            profile_points += 3.0

        if business.address and business.business_status == "OPERATIONAL":
            profile_points += 5.0

        # -------------------------------------------------------------
        # 4. Business Activity Signals (Max 15 pts)
        # -------------------------------------------------------------
        activity_points = 0.0
        reviews = business.review_count or 0
        if reviews >= 100:
            activity_points = 15.0
        elif reviews >= 40:
            activity_points = 12.0
        elif reviews >= 15:
            activity_points = 8.0
        elif reviews >= 1:
            activity_points = 5.0
        else:
            activity_points = 2.0

        # -------------------------------------------------------------
        # 5. Contactability (Max 10 pts)
        # -------------------------------------------------------------
        contact_points = 0.0
        if business.phone:
            contact_points += 6.0
        if business.address or business.maps_url:
            contact_points += 4.0

        # -------------------------------------------------------------
        # 6. Evidence Confidence (Max 10 pts)
        # -------------------------------------------------------------
        conf_points = 10.0 if (verification and verification.status != "WEBSITE_UNVERIFIED") else 5.0

        # Total Calculation
        total_score = round(srv_points + tech_points + profile_points + activity_points + contact_points + conf_points, 1)
        total_score = min(100.0, max(0.0, total_score))

        # Assign Priority
        if total_score >= 80.0:
            priority = "High Priority"
        elif total_score >= 60.0:
            priority = "Medium Priority"
        elif total_score >= 40.0:
            priority = "Low Priority"
        else:
            priority = "Not Qualified"

        # Determine Category
        if v_status == "NO_WEBSITE_FOUND":
            classification = "Category A: Businesses Without Websites"
        elif v_status == "WEBSITE_AVAILABLE":
            classification = "Category B: Businesses With Existing Websites"
        else:
            classification = "Category C: Businesses With Insufficient Evidence"

        score_breakdown = {
            "service_relevance": {"points": srv_points, "max": 25, "reason": srv_rationale},
            "technical_opportunity": {"points": tech_points, "max": 25, "reason": tech_rationale},
            "profile_quality": {"points": profile_points, "max": 15, "reason": f"Google Rating {rating} with operational profile."},
            "activity_signals": {"points": activity_points, "max": 15, "reason": f"{reviews} verified Google reviews."},
            "contactability": {"points": contact_points, "max": 10, "reason": "Phone and address available for outreach."},
            "evidence_confidence": {"points": conf_points, "max": 10, "reason": "Verified through direct probes and profile data."}
        }

        qualification_reason = (
            f"Rated {priority} ({total_score}/100) for '{agency_service}'. "
            f"{srv_rationale} {tech_rationale}"
        )

        lead_record = LeadRepository.upsert_lead(
            db=db,
            business_id=business.id,
            agency_service=agency_service,
            data={
                "classification_category": classification,
                "lead_score": total_score,
                "priority": priority,
                "score_breakdown": score_breakdown,
                "qualification_reason": qualification_reason,
                "confidence_level": 0.9 if conf_points == 10.0 else 0.6,
                "lead_status": "Qualified" if total_score >= 60.0 else "New"
            }
        )
        db.commit()
        return lead_record
