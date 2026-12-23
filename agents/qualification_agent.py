"""
AI Lead Qualification Agent (Agent 7)
Conducts deep AI qualification of business leads based on verified audit findings,
Google profile intelligence, competitor gaps, and agency service relevance.
"""
from typing import Dict, Any, List, Optional
import json
import logging
from sqlalchemy.orm import Session
from config.settings import settings
from database.models import Business, WebsiteVerification, WebsiteAudit, BusinessProfileIntelligence, CompetitorComparison, Lead
from database.repositories import LeadRepository

logger = logging.getLogger(__name__)


class AIQualificationAgent:
    """
    Agent 7: Evaluates lead suitability with grounded evidence.
    Generates structured qualification rationale, services to offer, and confidence scores.
    """

    def __init__(self):
        self.openai_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL

    def qualify_lead(
        self,
        db: Session,
        business: Business,
        agency_service: str,
        verification: Optional[WebsiteVerification] = None,
        audit: Optional[WebsiteAudit] = None,
        profile_intel: Optional[BusinessProfileIntelligence] = None,
        competitors: Optional[List[CompetitorComparison]] = None
    ) -> Dict[str, Any]:
        """
        Executes deep qualification and updates the Lead record.
        """
        if self.openai_key and not self.openai_key.startswith("your_"):
            qualification_data = self._qualify_with_llm(
                business, agency_service, verification, audit, profile_intel, competitors
            )
        else:
            qualification_data = self._qualify_with_heuristics(
                business, agency_service, verification, audit, profile_intel, competitors
            )

        # Update or create Lead record
        lead = LeadRepository.upsert_lead(
            db=db,
            business_id=business.id,
            agency_service=agency_service,
            data={
                "qualification_reason": qualification_data.get("qualification_reason"),
                "disqualification_reason": qualification_data.get("disqualification_reason"),
                "potential_services": qualification_data.get("potential_services", []),
                "confidence_level": qualification_data.get("confidence_level", 0.85),
                "classification_category": qualification_data.get("classification_category")
            }
        )
        db.commit()

        return {
            "lead_id": lead.id,
            "business_name": business.name,
            "is_qualified": qualification_data.get("is_qualified", True),
            "qualification_reason": qualification_data.get("qualification_reason"),
            "disqualification_reason": qualification_data.get("disqualification_reason"),
            "potential_services": qualification_data.get("potential_services", []),
            "confidence_level": qualification_data.get("confidence_level", 0.85),
            "evidence_references": qualification_data.get("evidence_references", [])
        }

    def _qualify_with_heuristics(
        self,
        business: Business,
        agency_service: str,
        verification: Optional[WebsiteVerification],
        audit: Optional[WebsiteAudit],
        profile_intel: Optional[BusinessProfileIntelligence],
        competitors: Optional[List[CompetitorComparison]]
    ) -> Dict[str, Any]:
        """Grounded heuristic qualification engine."""
        v_status = verification.status if verification else ("WEBSITE_AVAILABLE" if business.website_url else "NO_WEBSITE_FOUND")
        srv_lower = agency_service.lower()
        has_web = bool(business.website_url)

        potential_services: List[str] = []
        evidence: List[str] = []
        is_qualified = True
        disqual_reason = None

        if v_status == "NO_WEBSITE_FOUND":
            category = "Category A: Businesses Without Websites"
            potential_services = [
                "Full Custom Website Design & Development",
                "Mobile-Optimized Booking & Lead Capture Landing Page",
                "Google Maps & Local Search Optimization"
            ]
            evidence.append(f"Google Places profile does not list an official website.")
            evidence.append(f"Business has {business.review_count} customer reviews and an active rating of {business.rating or 'N/A'}.")

            qual_reason = (
                f"High-potential lead for '{agency_service}'. Business '{business.name}' has established local demand "
                f"({business.review_count} reviews) but zero official web presence. "
                "Building an official website provides immediate client acquisition and booking benefits."
            )
            confidence = 0.95

        elif v_status == "WEBSITE_AVAILABLE":
            category = "Category B: Businesses With Existing Websites"
            problems = audit.top_problems if audit and audit.top_problems else []
            perf = audit.performance_score if audit else 70.0
            seo = audit.seo_score if audit else 70.0

            if any(term in srv_lower for term in ["seo", "search"]):
                potential_services = [
                    "Technical SEO Remediation & Meta Tag Optimization",
                    "Schema.org Local Business Structured Data Implementation",
                    "Core Web Vitals & Speed Optimization"
                ]
            else:
                potential_services = [
                    "Website Redesign & Conversion Rate Optimization",
                    "Mobile Usability & Speed Enhancement",
                    "Click-to-Call & Online Booking Integration"
                ]

            evidence.append(f"Active website at: {business.website_url}")
            if problems:
                evidence.append(f"Technical audit revealed {len(problems)} specific opportunities: {', '.join(problems[:3])}")
            if perf < 60:
                evidence.append(f"Mobile performance score is {perf}/100.")

            qual_reason = (
                f"Qualified for '{agency_service}'. Active website verified with identifiable technical bottlenecks "
                f"({len(problems)} detected issues, performance {perf}/100). "
                "Concrete improvement opportunities exist to enhance visitor conversion and search rankings."
            )
            confidence = 0.90

        else:
            category = "Category C: Businesses With Insufficient Evidence"
            is_qualified = False
            disqual_reason = f"Website was unreachable or returned errors ({v_status}). Requires manual verification."
            qual_reason = "Pending manual verification."
            evidence.append(f"Probe error or unreachable domain for {business.website_url}")
            confidence = 0.50

        # Incorporate competitor context if available
        if competitors and len(competitors) > 0:
            top_comp = competitors[0]
            if top_comp.competitor_review_count > (business.review_count or 0):
                evidence.append(f"Local competitor '{top_comp.competitor_name}' leads with {top_comp.competitor_review_count} reviews.")

        return {
            "is_qualified": is_qualified,
            "classification_category": category,
            "qualification_reason": qual_reason,
            "disqualification_reason": disqual_reason,
            "potential_services": potential_services,
            "confidence_level": confidence,
            "evidence_references": evidence
        }

    def _qualify_with_llm(
        self,
        business: Business,
        agency_service: str,
        verification: Optional[WebsiteVerification],
        audit: Optional[WebsiteAudit],
        profile_intel: Optional[BusinessProfileIntelligence],
        competitors: Optional[List[CompetitorComparison]]
    ) -> Dict[str, Any]:
        """Calls OpenAI for nuanced contextual qualification."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.openai_key)

            context = {
                "business_name": business.name,
                "category": business.category,
                "city": business.city,
                "rating": business.rating,
                "review_count": business.review_count,
                "website_url": business.website_url,
                "verification_status": verification.status if verification else "UNKNOWN",
                "agency_service": agency_service,
                "audit_problems": audit.top_problems if audit else [],
                "perf_score": audit.performance_score if audit else None,
                "seo_score": audit.seo_score if audit else None,
                "profile_completeness": profile_intel.completeness_score if profile_intel else None,
                "competitor_count": len(competitors) if competitors else 0
            }

            prompt = f"""
You are a Senior AI Sales Engineer qualifying local businesses for an agency offering '{agency_service}'.
Evaluate the business based on the following verified data:
{json.dumps(context, indent=2)}

Return a valid JSON object matching this schema:
{{
  "is_qualified": boolean,
  "classification_category": "Category A: Businesses Without Websites" | "Category B: Businesses With Existing Websites" | "Category C: Businesses With Insufficient Evidence",
  "qualification_reason": string,
  "disqualification_reason": string or null,
  "potential_services": [string],
  "confidence_level": float between 0.0 and 1.0,
  "evidence_references": [string]
}}
Do not fabricate claims. Ground every statement in the provided data.
"""
            resp = client.chat.completions.create(
                model=self.openai_model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            return json.loads(resp.choices[0].message.content or "{}")
        except Exception as e:
            logger.warning(f"OpenAI lead qualification failed, using heuristic engine: {e}")
            return self._qualify_with_heuristics(
                business, agency_service, verification, audit, profile_intel, competitors
            )
