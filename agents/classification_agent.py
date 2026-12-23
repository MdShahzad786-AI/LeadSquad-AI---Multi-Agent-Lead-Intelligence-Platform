"""
Business Classification Agent (Agent 3)
Categorizes businesses into:
  - Category A: Businesses Without Websites (Prime Web Design/Dev prospects)
  - Category B: Businesses With Existing Websites (Audit / Redesign / SEO prospects)
  - Category C: Businesses With Insufficient Evidence (Requires manual review)
"""
from typing import Dict, Any, List, Optional
import logging
from sqlalchemy.orm import Session
from database.models import Business, WebsiteVerification

logger = logging.getLogger(__name__)


class BusinessClassificationAgent:
    """
    Agent 3: Segregates businesses based on verified digital presence,
    mapping appropriate digital agency services.
    """

    CATEGORY_A = "Category A: Businesses Without Websites"
    CATEGORY_B = "Category B: Businesses With Existing Websites"
    CATEGORY_C = "Category C: Businesses With Insufficient Evidence"

    SERVICES_FOR_NO_WEBSITE = [
        "Website Design & Development",
        "Online Booking & Reservation System",
        "Local SEO & Google Maps Optimization",
        "Mobile-First Landing Page",
        "Professional Business Email Setup"
    ]

    SERVICES_FOR_EXISTING_WEBSITE = [
        "Website Redesign & Modernization",
        "Core Web Vitals & Speed Optimization",
        "Technical & On-Page SEO",
        "Mobile Usability & UX Overhaul",
        "Conversion Rate Optimization (CRO)",
        "Google Ads / PPC Campaign Management"
    ]

    def classify_business(
        self,
        business: Business,
        verification: Optional[WebsiteVerification] = None
    ) -> Dict[str, Any]:
        """
        Classifies a business into Category A, B, or C, and suggests high-impact services.
        """
        # Obtain status from verification record or business website_url
        status = verification.status if verification else (
            "WEBSITE_AVAILABLE" if business.website_url else "NO_WEBSITE_FOUND"
        )

        if status == "NO_WEBSITE_FOUND":
            category = self.CATEGORY_A
            suggested_services = self.SERVICES_FOR_NO_WEBSITE
            rationale = (
                f"Business '{business.name}' has no verified official website. "
                "Immediate high-converting opportunity for complete web design and development."
            )
            confidence = 0.95
        elif status == "WEBSITE_AVAILABLE":
            category = self.CATEGORY_B
            suggested_services = self.SERVICES_FOR_EXISTING_WEBSITE
            rationale = (
                f"Business '{business.name}' possesses an active website. "
                "Eligible for technical audit, performance tuning, SEO, and redesign pitches."
            )
            confidence = 0.90
        else:
            category = self.CATEGORY_C
            suggested_services = ["Manual Digital Presence Verification"]
            rationale = (
                f"Website for '{business.name}' was unreachable or returned errors ({status}). "
                "Requires manual verification before automated outreach."
            )
            confidence = 0.50

        return {
            "business_id": business.id,
            "business_name": business.name,
            "classification_category": category,
            "verification_status": status,
            "suggested_services": suggested_services,
            "rationale": rationale,
            "confidence": confidence
        }
